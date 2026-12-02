# 설계 조사: 방식 B(소유 테이블 SQL 을 선언에서 생성)의 실현성 — 2026-12-02

> 읽기 전용 조사. 코어·sample·실험 저장소는 수정하지 않았다. 코어·sample 은 `mktemp -d` 폴더에 복제해 `mysql-included-g6`(core a40c7e7, sample d5a91a3)을 체크아웃해 읽었다. 스파이크(생성기·sqlc·check 실행)는 그 임시 폴더에서만 했다. 실험 구현물 9개(`malgngo-exp{,2,3}-{a,b,c}`)는 원본을 읽기만 했다.
> 표기: **[확인]** = 파일·명령으로 본 것, **[추정]** = 근거를 적은 계산·판단.

## 0. 결론 요약
- **실현성: 조건부 예.** 관측한 소유 표 쿼리 198개 중 **183개(92.4%)** 가 "ownership.yaml + 마이그레이션 + 표당 몇 줄의 선언"으로 생성 가능한 모양이다 [분류는 확인, 생성 가능 판정은 스파이크로 일부 확인·나머지 추정]. 남는 15개(7.6%)는 전부 집계(report_)다.
- **스파이크 [확인]**: 약 100줄짜리 생성기가 sample 의 memos·comments 쿼리 10개를 **PostgreSQL·SQLite 두 방언 모두 토큰 단위로 똑같이** 재현했고, sqlc 출력(Go 시그니처·필드)이 원본과 같았으며, 두 엔진에서 `check` 위반 0·`go test` 통과. 3차 ledger 의 `transactions` 9개 쿼리도 파라미터 이름·사소한 표기(캐스트 1곳·조건 순서)를 빼면 같은 구조를 냈다. 생성기에 소유 조건을 빠뜨리는 버그를 일부러 넣자 **기존 check 가 9건 모두 잡았다**(1단계 "생성 + 기존 검사기" 가능).
- **검사기 감소는 생각보다 작다 [추정]**: 집계를 직접 SQL 로 남기는 한 렉서·SELECT 파서·이름 해석은 남는다. SQL 문장 처리 핵심 2,913줄 → 약 1,650줄(−43%), check 비시험 전체 8,176줄 기준 −15% 정도. 대신 생성기·선언 검증 1,300~2,000줄이 새로 생긴다. **줄 수의 순감은 거의 없다.** 이득은 줄 수가 아니라 **"공격자가 고르는 무제한 입력(AI 가 쓴 SQL)을 해석하는 면"이 쓰기 문장에서 사라지고 SELECT 한 종류로 좁아진다는 것**이다.
- **결함 표면 [확인+추정]**: 지금까지 감사·QA 에서 나온 소유 관련 결함 약 25건 중 "SQL 문장을 읽는 방식" 계열은 11건이다. 그중 MySQL 2건은 MySQL 제외(A')로 이미 사라지고, 쓰기 문장 4건은 B 로 사라지며, 읽기 계열 5건은 집계 SQL 이 남는 한 남는다. **나머지 14건(마이그레이션·선언 해석, Go 층 값 출처·시험 범위)은 B 와 무관하고, 마이그레이션 해석 결함은 B 에서 오히려 더 중요해진다**(생성기가 그 해석을 믿고 `arg`/`narg` 를 고르므로).
- **일관성**: 1~3차의 쿼리 층 갈림(이름 16/20·19/24, 필터 모양, 전이 구현, 캐스트 시행착오)은 구조적으로 사라진다. 그러나 **가장 큰 갈림(집계 모양·이름)과 3차 막힘 G1·G2(라우트·시험 규칙)는 B 로 풀리지 않는다.** G3(LEFT JOIN 이름 읽기)는 단건·목록에서는 B 가 풀고, 집계 안에서는 못 푼다.
- **권고: 지금은 A'(MySQL 제외 + G3 소폭 확장) 유지, B 는 "1단계(생성기 + 기존 검사기 그대로)"를 4차 실험 결과를 보고 결정.** 판정 기준은 §8-③.

---

## 1. 실증 분류 (질문 1)

### 1.1 방법 [확인]
- 10개 저장소의 `internal/db/queries/*.sql` 에서 `-- name:` 228개를 추출(`extract.py`), 이름·SQL 모양 규칙으로 분류하고(`classify.py`) 결과를 사람이 검토했다. users(자격 증명 표, `credential: id`) 쿼리 30개는 소유 표가 아니라 따로 셌다(10개 저장소 모두 sample 과 글자까지 같은 3개 — 이미 사실상 템플릿).
- 표본 한계: 9개 구현물 + sample, **도메인 3개**(taskboard 2회·ledger 1회), 모두 Claude 계열, 1차 구현물의 memos 쿼리 6개×3 은 sample 복사본(개발자가 쓴 것이 아님), 2차는 sample 문서가 정답을 담고 있던 오염 회차다. 다대다·EXISTS·검색(LIKE)·자기 참조 같은 모양은 표본에 **한 번도 없다**.

### 1.2 분류 결과 (소유 표 쿼리 198개) [확인]

| 분류 | 정의 | 개수 | 비율 | 예 |
|---|---|---|---|---|
| (a) 표준 CRUD | Insert 28 · Get 28 · Update 22 · Delete 28 | 106 | 53.5% | `TasksGet`, `MemosUpdate` |
| (b) 목록 | 커서 + 정렬(내림 13 · 오름 id 3 · 오름 name 3) | 19 | 9.6% | `ProjectsList`, `CategoriesList`(name 커서) |
| (c) 필터 목록 | 선택 eq(narg) · 필수 eq(ListByStatus) · 필수 기간 + 복합 커서(transaction_date, id) | 10 | 5.1% | `TasksList`, `TransactionsList` |
| (d1) 상태 전이 | 조건부 UPDATE(from → to, 시각 찍기) | 22 | 11.1% | `TasksStart`, `TransactionsConfirm`, `MemosArchive` |
| (d2) 상태 가드 수정 | `status = 'pending'` 일 때만 수정·부분 수정 | 7 | 3.5% | `TransactionsUpdate`, `TransactionsCategorize` |
| (e) via 자식 | 부모 JOIN 조회·목록, INSERT…SELECT, 부모 서브쿼리 DELETE | 16 | 8.1% | `CommentsInsert`(exp2·sample) |
| (f) 집계 | count(CASE)·GROUP BY·sum(CASE)·coalesce | 14 | 7.1% | `ReportDashboardGet`, `ReportSummaryGet` |
| (f+g) 집계 + 조인 | 소유 표 INNER JOIN 으로 이름 읽기 | 1 | 0.5% | exp3-b `ReportSummaryList` |
| (g) 조인(집계 밖) | — | 0 | 0% | (exp3-c 가 시도했다가 check 거부로 포기, WORKLOG:14·52) |
| (h) 일괄 FK 해제 | 부모 삭제 전 `SET category_id = NULL WHERE category_id = ?` | 3 | 1.5% | `TransactionsClearCategory` |
| **합계** | | **198** | | |

저장소별(소유 표 쿼리 + users 3):

| 저장소 | a | b | c | d1 | d2 | e | f | f+g | h | users | 계 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| exp-a | 15 | 3 | 1 | 3 | 0 | 0 | 2 | 0 | 0 | 3 | 27 |
| exp-b | 15 | 4 | 1 | 3 | 0 | 0 | 2 | 0 | 0 | 3 | 28 |
| exp-c | 15 | 3 | 1 | 3 | 0 | 0 | 1 | 0 | 0 | 3 | 26 |
| exp2-a/b/c (각) | 8 | 1 | 1 | 2 | 0 | 4 | 1 | 0 | 0 | 3 | 20 |
| exp3-a | 11 | 2 | 1 | 2 | 2 | 0 | 2 | 0 | 1 | 3 | 24 |
| exp3-b | 11 | 2 | 1 | 2 | 2 | 0 | 1 | 1 | 1 | 3 | 24 |
| exp3-c | 11 | 2 | 1 | 2 | 3 | 0 | 2 | 0 | 1 | 3 | 25 |
| sample | 4 | 0 | 1 | 1 | 0 | 4 | 1 | 0 | 0 | 3 | 14 |

### 1.3 생성 가능 비율과 필요한 선언

| 분류 | 생성 가능 | 측정/추정 | 필요한 선언(ownership·마이그레이션 외) |
|---|---|---|---|
| a | 106/106 | 측정(모양) + 스파이크 확인(sample 6·ledger 4) | **수정 가능 컬럼 목록**(`update: [...]`: exp3 계좌 수정은 `name` 만, 초기 잔액 제외 — 마이그레이션으로 알 수 없음), **생성 시 초깃값**(`initial: {status: 'pending'}` — 8개 Insert 가 리터럴 사용), **소프트 삭제 열**(1차 memos 6개 `deleted_at IS NULL`). 삽입 컬럼은 규약으로 정함: "NOT NULL 이거나 수정 목록에 있는 NULL 허용 컬럼만"(스파이크에서 ledger 의 `confirmed_at`·`category_id` 를 정확히 뺐다) |
| b | 19/19 | 측정 + 스파이크 확인(comments 오름차순) | **정렬 키**(`order: [id, DESC]` 기본, 오름차순 6개·name 커서 3개만 선언) |
| c | 10/10 | 측정 + 스파이크 확인(ledger 복합 커서·선택 eq·필수 기간) | **필터 목록**(`eq?` 선택 / `scope` 필수 부모 / `range` 기간). 선택 기간은 **필수 인자 + model 극단값**(3차 3/3 이 수렴한 모양)으로만 생성 가능 — 아래 2.3 |
| d1 | 22/22 | 측정 + 스파이크 확인(Archive·Confirm·Cancel·다중 from) | **전이 표**(`이름: {column, from: [...], to, stamp: [...]}`) |
| d2 | 7/7 | 측정 + 스파이크 확인(Update 가드·SetCategory) | **가드**(`update_guard: ["status = 'pending'"]`)와 **부분 수정**(`partial: {SetCategory: [category_id]}`) |
| e | 16/16 | 측정 + 스파이크 확인(sample comments 4개 두 방언 동일) | 없음(via + 마이그레이션 FK) |
| h | 3/3 | 측정 + 스파이크 확인(ClearCategory) | **해제 관계**(`detach: category_id`). FK 의 `ON DELETE SET NULL` 로 대신할 수 없다: 복합 FK `(category_id, user_id)` 는 SET NULL 이 user_id 까지 지우고, 열 지정 `SET NULL (col)` 은 PG 15+ 만 되고 SQLite 는 안 된다[추정: 문법 지식, 실행 안 함] |
| f, f+g | 0/15 (선언 어휘 없이) | 측정 | 생성하려면 **집계 어휘**가 필요: 열거값별 count(10개가 이 모양: 상태별 개수 + 지연), 조건부 sum·기간·순액(exp3 6개), 그룹별 합계 + 이름(exp3 2개). 어휘로 만들 수 있는 것은 약 13/15[추정]지만 조건식이 들어가 **새 작은 언어**가 된다 |
| **계** | **183/198 = 92.4%** (집계 어휘 없이) | 모양 분류는 측정, "생성 가능"은 스파이크로 sample 10개 + ledger transactions 9개를 실제 생성해 확인한 것에서 일반화한 추정 | |

선언만 없으면(ownership + 마이그레이션 + 규약만) 생성 가능한 것은 Get·Delete 56, 내림차순 목록 13, via 16 등 **약 85~110개(43~56%)** 다[추정: Insert 초깃값·Update 컬럼을 규약으로 맞힐 수 있는지에 따라 범위]. 즉 **추가 선언 없이는 B 가 절반밖에 못 덮고, 6종의 선언 어휘(update·initial·order·filters·transitions·partial/detach)가 있어야 92% 에 닿는다.**

### 1.4 users(자격 증명) 30개
10개 저장소 모두 `UsersInsertUnscoped`·`UsersGetByCredential`·`UsersGet` 이 sample 과 글자까지 같다[확인]. 생성 대상으로 넣으면 `ByCredential` 문장 모양 증명(`proveCredential`, 36줄)도 생성으로 대체 가능하다.

---

## 2. 생성 방식 후보 비교 (질문 2)

### 2.1 후보
- **(i) `.sql` 생성 후 커밋 → sqlc → Go** : `malgngo gen` 이 `internal/db/queries/<표>.sql` 을 만들고(머리에 `GENERATED` 표지, ASCII), check 가 "재생성 결과 = 커밋본"을 대조. 직접 쓰는 SQL 은 다른 파일(예: `report_*.sql`, `custom_*.sql`).
- **(ii) Go 쿼리 빌더/템플릿(런타임 조립)** : sqlc 를 우회해 Go 코드가 SQL 을 만든다.
- **(iii) sqlc 플러그인·매크로** : sqlc 1.31.1 의 명령은 `compile·diff·generate·parse·vet·verify…` 뿐이고[확인: `sqlc --help`] 쿼리 매크로는 `sqlc.arg/narg/slice/embed` 외에 없다. 코드 생성 플러그인은 **이미 쓴 쿼리를 입력으로 받아** Go 를 내는 쪽이라 쿼리를 만들어 주지 못한다[추정: sqlc 플러그인 구조 지식, 이번에 플러그인을 실행하지는 않음]. 따라서 (iii)은 "쿼리 생성" 수단이 아니다. 다만 `sqlc parse --dialect postgresql|sqlite` 가 AST JSON 을 낸다[확인] — 직접 SQL 검사기의 파서를 sqlc 파서로 바꾸는 별도 안(A'')의 재료가 될 수 있다(PG 는 실제 PG 파서 계열, SQLite 는 sqlc 자체 문법이라 "DB 와 다르게 읽는" 위험이 남음 — 추정).

### 2.2 비교

| 기준 | (i) `.sql` 생성·커밋 | (ii) Go 빌더/템플릿 |
|---|---|---|
| sqlc 1.31.1 호환 | 그대로. 스파이크에서 PG·SQLite 모두 `sqlc generate` 성공 [확인] | sqlc 를 벗어남 → `dbx`·model·`stmtcount`(sqlc 메서드 호출 수로 Tx 규칙 판정)·`generated.go`·`ownership.go`(생성 코드 인자 검사)·routetest 전제가 전부 바뀜 |
| PG·SQLite 같은 model 코드 | **스파이크 확인**: memos·comments 의 Params 구조체·함수 시그니처가 두 방언에서 같음(`diff` 0). 방언 차이(`::text` vs `CAST`, `::int` vs `CAST … AS int`)는 생성기 한 곳에 들어감 | 빌더가 직접 보장해야 함(같은 일을 새로 만드는 것) |
| 인자·타입 규칙(`clock.Date`·`*string`·`Limit int32`) | sqlc 설정(sqlcstd)이 계속 정함. 생성기는 "어떤 모양을 쓰면 그 타입이 나오는지"만 지키면 됨 — 지금 가이드 40여 줄(add-table.md 104~146)의 캐스트 규칙이 생성기 한 곳으로 감 | 타입 규칙을 새로 구현 |
| AI 가 베끼는 대상 | 선언 몇 줄 + 생성된 `.sql`(읽기용). AI 는 SQL 을 쓰지 않음 | Go 빌더 호출 — 자유도가 커서 "같은 일 다른 모양"이 다시 생김 |
| 생성기 유지·시험 비용 | 입력이 닫힌 선언이라 골든 파일 + difftest(실DB 3종 → 2종) 로 전수 시험 가능 | 런타임 조립 코드의 SQL 주입·조합 폭발 시험이 필요 |
| 되돌리기 | **쉬움**: 생성물이 평범한 `.sql` 이라 생성기를 버려도 파일은 남고 A 로 바로 돌아감 | 어려움 |

**추천: (i).** 지금 구조(sqlc·check·routetest·Tx 규칙)를 하나도 깨지 않고 덧붙일 수 있고, 되돌리기 비용이 0 에 가깝다. (ii)는 B 의 이득에 비해 바뀌는 면이 너무 크다.

### 2.3 sqlc 의 기존 제약이 생성 SQL 의 모양을 제한하는 방식 [확인: 코어 문서 + 스파이크]
생성기는 아래를 **한 번만** 지키면 되고, 지금은 AI 가 매번 지켜야 한다(1차 D1·D2 에서 3/3 이 날짜 캐스트에서 막혔다 — analysis.md §3⑧).

| 제약(출처) | 생성 SQL 에 주는 제한 |
|---|---|
| SQLite 파일의 비 ASCII → 생성 SQL 훼손(stageF, `queries.go:93-97`) | 생성 파일 머리·주석은 ASCII 만(스파이크 머리말은 ASCII 로 씀) |
| SQLite `BETWEEN` 인자 누락(stageG:354, add-table:144) | 기간은 `>= AND <=` |
| SQLite `sqlc.slice` 인자 번호 밀림(stageF Critical) | 어휘에 slice 를 넣지 않거나 "마지막 인자 1개"로 고정 |
| SQLite UPDATE/DELETE 대상 별칭 불가, 바깥 `id` 모호성(stageF:396, add-table:63) | via 삭제는 `comments.id` 처럼 표 이름 한정, 대상 별칭 없음 — 스파이크가 이 모양 그대로 냄 |
| SQLite 의 `ORDER BY`·`ON CONFLICT DO UPDATE` 안 인자 미치환(stageF:22) | 정렬에 인자 금지, upsert 는 어휘에 넣지 않음 |
| date 캐스트(SQLite `CAST AS date` = 연도 숫자) | date 비교는 캐스트 없이. **스파이크 발견**: 선택 기간을 `(sqlc.narg(x) IS NULL OR col >= sqlc.narg(x))` 로 내면 **PG·SQLite 모두 `interface{}` 필드**가 나온다[확인]. 그래서 선택 기간은 필수 인자 + model 극단값 모양만 가능(이때 `*clock.Date`, 두 방언 동일[확인]). 이 모양은 **NULL 허용 열에 쓰면 NULL 행을 빼 버린다**(memos.due_date 로 시험한 모양이 그렇다) → 생성기는 기간 필터를 NOT NULL 열에만 허용해야 함 |
| 같은 `now` 를 NULL 허용·NOT NULL 시각 열에 같이 쓰면 모든 자리에 같은 캐스트(add-table:146, MySQL·SQLite 실측) | 전이의 `stamp` 가 있으면 `updated_at` 에도 같은 캐스트. 스파이크 생성기는 PG 에서만 확인했고 이 규칙을 아직 안 지킨다(SQLite 에서는 실패할 것 — **미확인**) |

부수 발견[확인]: 위 `interface{}` 필드가 생긴 생성물도 기존 `check` 는 PG·SQLite 모두 **위반 0** 으로 통과시켰다(model 이 그 필드를 안 쓰는 상태). model 이 그 필드를 쓰면 다른 검사에 걸리는지는 확인하지 않았다. A' 에서도 막아 둘 만한 작은 틈이다.

---

## 3. 검사기가 얼마나 줄어드는가 (질문 3)

### 3.1 현재 크기 [확인: `wc -l`, 비시험]
`check/internal/checks` 비시험 8,176줄(+ difftest 파이프라인 454줄 ≈ 8,630줄).

| 묶음 | 파일(줄) | 합계 |
|---|---|---|
| SQL 문장 처리 핵심 | lexer 294 · sqlscan 64 · parse 1,124 · grammar 174 · resolve 210 · prove 482 · viasub 140 · queries 143 · generated 282 | **2,913** |
| 쿼리 규약 + MySQL 마이그레이션 | convention 269(MySQL 관련 줄 24곳) | 269 |
| 소유 선언·생성 코드 대조 | ownership 388(ParseOwnership·OwnershipComplete·GeneratedOwnership·SqlcConfig) | 388 |
| 마이그레이션 해석·선언 규칙 | coltypes 1,026 · ownerschema 181 · dates 92 · engine 59 | 1,358 |
| Go 층(타입·이름·Tx·출처·문서·시험 파일) | typed 815 · contract 389 · misc 382 · stmtcount 307 · imports 282 · run 246 · project 213 · srcfiles 201 · ownersrc 198 · docpaths 114 · check 101 | 3,248 |
| 시험 | checks `_test` 4,768 · difftest 시험 3,147 | 7,915 |

### 3.2 B 에서의 변화 [추정, 함수 단위 줄 수 근거]
**(1) 완전히 불필요해지는 것** — 소유 표의 쓰기 문장을 전부 생성할 때:
- parse.go 쓰기 문장: `insert` 77 · `assignments` 14 · `returningClause` 11 · `joinsAnotherTable` 8 · `update` 21 · `deleteStmt` 21 · `checkSlices` 15 · `write` 20 ≈ **190**
- prove.go 쓰기 증명: `insertTarget` 27 · `copiesOwner` 10 · `viaInsert` 49 · `upsert` 32 · `prove` 의 UPDATE 분기 ≈ 30 · (users 도 생성하면) `proveCredential`+`uniqueColumn` 42 ≈ **190**
- viasub.go 전체 **140**
- generated.go 의 slice·인자 순서 대조 일부 ≈ 60, convention.go 의 쿼리 규약(RETURNING id·LIMIT·시각 캐스트) ≈ 80 → 생성기 규칙으로 이동
- 합계 **약 650줄**(SQL 핵심의 22%) + 관련 시험(attack·via_subquery·qa2_regress 쓰기 사례, difftest via·shaped·business 일부) 약 1,000~1,200줄.

**(2) 직접 쓰는 SQL 용으로 남는 것** — 집계(report_) 를 직접 SQL 로 둘 때:
- 그대로: lexer 294(엔진이 "다르게 읽는" 경계, 지금까지 최대 결함 원천), sqlscan 64, queries 143, generated(원문 = 생성 SQL 대조) ≈ 220.
- **허용 문법을 "SELECT 하나, 소유 표 하나 + 선언된 FK 조인만, 서브쿼리 없음, 함수 count·sum·coalesce·min·max, CASE·비교·IS NULL"로 좁히면**: parse ≈ 600(서브쿼리·EXISTS·IN SELECT·LIKE/ESCAPE·SQLite escape·upsert 제거), grammar ≈ 80, resolve ≈ 150, prove ≈ 120(최상위 AND 의 소유 항 + 조인 ON 의 소유 항) → **약 1,650줄**(지금 2,913 대비 −1,260, −43%).

**(3) 새로 필요한 것**:
- 생성기(Go, 두 방언, 6종 어휘, 메시지): 스파이크 Python 은 약 100줄로 6종을 냈지만 제품 수준(검증·에러 메시지·모든 컬럼 타입·이름 규칙·소유 3종 + 다단계 via)은 **1,000~1,500줄** + 골든·차분 시험 1,000줄 이상.
- 선언 검증(존재하는 컬럼·전이 값이 CHECK 열거와 같음·기간 필터는 NOT NULL date·정렬 키 인덱스 존재 등): **300~500줄**.
- 생성물 신선도(재생성 = 커밋본): 지금 `SqlcFresh` 와 같은 구조로 **50~100줄**.

**순 효과 [추정]**: 비시험 코드 −1,900(쓰기 650 + 문법 축소 1,260) + 1,350~2,100 = **−550 ~ +200줄, 사실상 같은 크기.** 다르게 말하면, B 는 "줄 수 감소"가 아니라 "적대적 입력을 해석하는 코드를, 닫힌 입력에서 고정된 출력을 내는 코드로 바꾸는 것"이다. 후자는 입력 공간이 유한해 골든 파일·실DB 차분으로 전수에 가깝게 시험할 수 있다.

### 3.3 직접 SQL 허용 범위 선택지

| 안 | 내용 | 안전성 논거 | AI 막힘 |
|---|---|---|---|
| B-0 (1단계) | 생성 + **기존 검사기 전체 유지**, 직접 SQL 은 지금처럼 | 생성기 버그도 검사기가 잡음(스파이크 확인). 결함 표면은 줄지 않음 | 지금과 같음 + 선언 학습. "같은 일을 두 방법"이 생김(AI 가 생성 가능한 CRUD 를 손으로 쓸 수 있음) |
| **B-1 (권장 2단계)** | 소유 표의 쓰기·단건·목록은 **생성만**(손으로 쓴 쓰기 문장은 거부), 직접 SQL 은 `report_` SELECT 만 + 좁힌 문법 + 도메인 시험 필수 | 쓰기 증명(upsert·via 서브쿼리·slice·INSERT…SELECT)이 통째로 사라짐. 남는 SELECT 문법은 작아 감사 범위가 줄어듦 | 표본 기준 막힘 0(모든 비집계 쿼리가 어휘 안). 다대다·검색·EXISTS 가 오면 어휘 확장 전까지 막힘(표본 밖이라 **미확인**) |
| B-2 (전면 금지) | 소유 표 직접 SQL 금지, 집계도 어휘로 | 렉서·파서가 소유 표에서 사라짐(가장 강함) | 집계 어휘가 새 작은 언어 = 새 판단 지점·새 파서. 표본 15개 중 약 13개만 덮을 수 있다고 추정 → 2개는 막힘. 새 요구마다 코어 릴리스 필요 |

### 3.4 3차 실험 막힘을 B 가 푸는가 [확인: analysis-round3 §3, exp3 WORKLOG]
| 막힘 | B 로 해소? | 근거 |
|---|---|---|
| G1 본문 객체 ID 금지(3/3 우회 라우트) | **아니오** | 라우트 입력 규칙(route·routetest)의 문제. 다만 B 의 생성기는 복합 FK 를 알므로 "복합 FK 로 보장된 참조만 본문 허용" 권고안과 잘 맞는다(Insert 에 FK 컬럼을 넣는 것은 지금도 DB 가 교차 소유를 막는다: ledger `transactions_category_id_user_id_fk`) |
| G2 삭제 가드 vs 표준 묶음 픽스처 | **아니오** | routetest 픽스처 구조 문제 |
| G3 소유 표 LEFT JOIN 이름 읽기 | **부분** | 단건·목록에서는 선언 `with: category.name` → `LEFT JOIN categories c ON c.id = t.category_id AND c.user_id = sqlc.arg(user_id)` 를 생성기가 소유 조건과 함께 냄(구조로 보장). exp3-c 는 거래 응답에도 이름을 원했다(WORKLOG:14). **집계 안의 LEFT JOIN 은 직접 SQL 이라 검사기 확장(~10줄)이 여전히 필요** |
| 요약 집계 모양·이름 갈림 | **아니오**(B-2 의 집계 어휘를 만들지 않는 한) | 3차에서 가장 크게 갈린 파일이 `report_summary.sql` |
| 상태 전이·가드 수정 | 이미 수렴(3자 같음) — B 는 이를 구조로 고정할 뿐 | |

---

## 4. AI 일관성에 미치는 영향 (질문 4)

### 4.1 구조적으로 사라지는 갈림 [확인: 분석 보고서 + 쿼리 원문]
- **쿼리 이름**: 1차 16/20, 3차 19/24 → 생성기가 이름을 정하므로 100%. 3차의 `SetCategory`/`Categorize`, `ClearCategory`/`Uncategorize`/`UncategorizeAll` 3종이 한 이름이 된다(이름을 열에서 파생: `Set<Col>`·`Clear<Col>` 규칙이면 선언에서도 이름을 안 고름).
- **필터 모양(C6)**: exp-b 의 `TasksListByStatus` 별도 쿼리 같은 변형이 생길 수 없다.
- **전이 구현(C5)**: exp-b 의 "조건 없는 UPDATE + model 선검사"는 생성기가 조건부 UPDATE 만 내므로 불가능. 파라미터 vs 리터럴(exp-a `from_status` 인자) 갈림도 사라짐.
- **파라미터 이름**: `before_date`·`start_date` 같은 이름이 규칙에서 나온다(스파이크는 `before_transaction_date`·`transaction_date_from`. 규칙은 정하기 나름).
- **캐스트·날짜 시행착오(D1·D2, 3/3 막힘)**: AI 가 캐스트를 쓰지 않는다.
- **PG·SQLite 두 벌 손작성**: sample 은 지금 같은 쿼리를 `internal/db/queries` 와 `engines/sqlite/queries` 에 두 번 쓴다[확인]. 생성기는 한 선언에서 둘 다 낸다(스파이크: 두 벌 모두 원본과 토큰 동일).

### 4.2 사라지지 않는 갈림
- **마이그레이션**(C1 NULL 정책, C7 CHECK, C10 제약 이름·파일 단위, C14 인덱스): B 는 마이그레이션을 입력으로 쓸 뿐 만들지 않는다. 오히려 NULL 정책이 갈리면 생성 쿼리(`arg`/`narg`)와 Go 타입까지 따라 갈린다. (덤: 생성기는 목록 정렬 키를 알므로 "정렬 키 인덱스가 있는가"는 검사할 수 있다.)
- **집계**(C4, 3차 report_summary): 그대로.
- **라우트·시험·어휘**(G1·G2·G4~G7): 그대로. 3차 openapi 갈림의 원인은 대부분 여기다.

### 4.3 선언이 새 판단 지점을 만드는가 [추정]
만든다. 새로 고를 것: 수정 가능 컬럼 목록, 초깃값, 정렬 키, 필터 종류(eq?/scope/range), 전이 이름·from 목록, 부분 수정·해제 이름. 다만 이 판단들은 **지금도 SQL 안에서 내리고 있고**(예: `status <> 'done'` vs `IN ('todo','in_progress')`), 선언은 그 판단을 **값 하나**로 줄인다(표기 갈림이 사라지고 의미 갈림만 남음). 위험은 어휘가 늘어날 때다: 어휘 하나가 늘 때마다 "어느 어휘로 표현할까"라는 새 갈림이 생긴다(B-2 의 집계 어휘가 그 예).

### 4.4 개발자가 쓰는 양: sample memos·comments [확인]
| | 지금(SQL) | B(선언) |
|---|---|---|
| PG 쿼리 | memos 14줄 + comments 12줄(주석 제외; 주석 포함 51줄) | `decl.json` 5줄(memos: 초깃값·수정 목록·정렬·필터 1·전이 1, comments: 0) |
| SQLite 쿼리 | 같은 26줄을 한 벌 더(참조 프로젝트만) | 0 |
| 지켜야 할 문서 규칙 | add-table.md 의 via(26~69)·쿼리(104~146) 약 85줄 + naming.md·rules.md 의 쿼리 규칙 | 선언 어휘 설명 약 30~40줄 [추정] |
| ledger transactions | 22줄(주석 제외) | `decl-e3.json` 8줄 |

---

## 5. 실현성 스파이크 (질문 5) [모두 확인, 임시 폴더]

### 5.1 무엇을 했나
- 생성기 `gen.py`(약 100줄): `ownership.yaml` 과 마이그레이션 `CREATE TABLE`(정규식 수준 해석)을 읽고, 표당 선언(JSON)에서 a·b·c·d1·d2·e·h 쿼리를 PG·SQLite 로 낸다. 소유 조건은 템플릿에 고정되어 있고 선언에는 그것을 끄는 항목이 없다.
- 선언(sample): `{"memos": {"initial": {"status": "'active'"}, "update": ["title","body","due_date"], "list": {"order": ["id","DESC"], "filters": [{"col":"status","kind":"eq?"}]}, "transitions": {"Archive": {"column":"status","from":["active"],"to":"archived"}}}, "comments": {}}`

### 5.2 결과
| 시험 | 결과 |
|---|---|
| 생성물 vs sample 손작성(주석·공백 정규화 후) | memos·comments × PG·SQLite **4/4 동일** |
| sqlc generate(PG) 후 Go 출력 비교 | 차이는 주석 줄뿐, 타입·필드·함수 시그니처 **동일**(model 무변경) |
| `go run ./cmd/sample check`(PG / SQLite 교체본) | 둘 다 **종료 0, 위반 0** |
| `go test ./internal/...`(PG `malgngo_test` / SQLite) | 둘 다 통과(skip 없음) |
| PG ↔ SQLite 생성 Go 시그니처 비교 | memos·comments **동일** |
| 확장: 선택 기간 필터 `narg` 모양 | PG·SQLite 모두 `DueDateFrom interface{}` (불가) — check 는 위반 0 으로 통과 |
| 확장: 필수 기간 + 다중 from 전이(`Reopen`) | 두 방언 모두 `*clock.Date`, check 위반 0 |
| ledger(exp3-a) `transactions` 9개 생성 | sqlc 성공, check 내부 함수(QueryFile·QueryConventions·GeneratedOwnership) 위반 0. exp3-a 원본과 파라미터 이름 3개를 맞추면 **6/9 토큰 동일**, 나머지 3개는 조건 순서 1·`updated_at` 캐스트 유무 1·끝 공백 1(의미 같음). 원본 model 은 파라미터 이름이 달라 그대로는 빌드 안 됨(예상대로) |
| **소유 조건 누락 버그를 넣은 생성기**(`SPIKE_DROP_OWNER=1`) | ① model 이 `UserID` 필드를 넘겨 **빌드 실패**(첫 방어) ② check 의 `GeneratedOwnership` 을 직접 돌리면 Get·List·Update·Delete·Archive·Comments 4개 **9건 모두 위반**("생성 코드 인자에 소유 컬럼 user_id 이(가) 없음") |

### 5.3 소유 조건이 빠진 생성물이 나올 수 있는 길 [추정]
1. 생성기 자체 버그 → 1단계에서는 기존 검사기·routetest 가 잡음(위 확인). 2단계에서 검사기를 줄이면 생성기 골든 시험 + difftest(실DB 누출 시험)가 대신해야 한다.
2. 선언이 소유를 끄는 경우: `none`·`shared-read`·`Unscoped` — 지금도 있는 길(O-12 "none 하나로 증명이 꺼짐")이고 B 가 바꾸지 않는다.
3. 마이그레이션 해석 오류 → 생성기가 잘못된 FK·NULL 여부를 믿음(QA1-33·QA1-39 계열). via 의 FK 를 잘못 읽으면 잘못된 조인이 생성된다. **B 에서 마이그레이션 해석은 보안 경계가 된다.**
4. 생성물 손수정 → 재생성 대조로 막음(신규 50~100줄).

---

## 6. 전환 비용과 위험 (질문 6)

### 6.1 변경 범위 [추정]
| 대상 | 1단계(생성 + 기존 검사기) | 2단계(B-1: 쓰기 생성 전용 + SELECT 축소 문법) |
|---|---|---|
| 코어 | 생성기 명령·선언 파서·검증·신선도 검사 추가. 기존 check 무변경 | 쓰기 문장 문법·증명 제거, SELECT 문법 축소, 시험 정리 |
| sample | `queries.decl` 추가, memos·comments 를 생성물로 교체(스파이크상 model 무변경), `engines/sqlite/queries` 의 생성 대상 삭제 | 변화 적음 |
| 가이드 | add-table.md 3단계를 "선언 → 생성"으로, via·캐스트 규칙 85줄을 선언 설명으로 교체 | rules.md·naming.md 의 쿼리 규칙 축소 |
| routetest | 무변경 | 무변경 |
| 기존 프로젝트 | 없음(실험 저장소는 대상 아님) | 없음 |

### 6.2 단계안과 일정(상대 크기)
- **0단계(지금, 작음)**: A' — MySQL 제외, G3(LEFT JOIN ON 소유 항 인정 ~10줄), 위 `interface{}` 틈.
- **1단계(중간, A' 의 약 2~3배)**: 생성기 + 선언 6종 + 신선도 검사 + 가이드·sample 교체. 검사기는 그대로라 보안 위험 증가 없음. 되돌리기 쉬움.
- **2단계(큼, 1단계와 비슷하거나 더 큼)**: 손으로 쓴 소유 표 쓰기 문장 거부, 직접 SQL 문법을 SELECT 로 축소, 감사 1회(fable 감사 GA 전 1회 원칙과 맞춰 GA 직전에).

### 6.3 새 위험
- **생성기 버그가 모든 프로젝트에 동시에 퍼진다**(지금은 AI 마다 다른 실수 → 지금보다 상관된 실패). 완화: 1단계 동안 검사기·difftest 유지.
- **선언 표현력 한계**: 표본 밖 모양(다대다 연결표, 검색 LIKE, EXISTS, 자기 참조 트리, 일괄 처리)이 오면 막힌다. 4차 실험이 이걸 처음으로 시험한다.
- **같은 일을 하는 두 방법**: 1단계에서 직접 SQL 도 열려 있으면 AI 가 생성 가능한 것을 손으로 쓸 수 있다(일관성 원칙 위반). 2단계(쓰기 손작성 거부)로 닫히지만 그 전까지는 문서 규칙에만 기댄다.
- **마이그레이션 해석이 보안 경계가 됨**(§5.3-3).
- **선언 어휘 증식**: 어휘가 늘수록 "어떻게 표현할까"가 새 갈림이 된다. 어휘 추가 기준(3개 이상 프로젝트에서 반복된 모양만)이 필요하다.

---

## 7. A'(검사기 유지·개선)와 비교 (질문 7)

### 7.1 지금까지 나온 소유 관련 결함의 분류 [확인: 각 보고서 제목, 분류는 판단]
| 계열 | 결함 | A'(MySQL 제외) | B-1 |
|---|---|---|---|
| SQL 문장 읽기 — MySQL | QA2-13(`.5or`), F-01(`---`) | 사라짐 | 사라짐 |
| SQL 문장 읽기 — 쓰기 | QA2-15(`UPDATE t *` CTE), stageF slice(Critical), SQLite upsert·ORDER BY 인자, QA1-34 의 UPDATE 쪽 | 남음(이미 고쳤지만 같은 계열 재발 가능) | **사라짐**(쓰기는 생성만) |
| SQL 문장 읽기 — 읽기 | QA1-20(주석), QA1-21, QA2-14(`ts_stat`), QA2-16(`set_config`), QA2-20(복합 FK 일부 조인), QA1-34 의 SELECT 쪽 | 남음 | 집계 SQL 에 대해 남음(문법을 좁히면 면이 작아짐) |
| 마이그레이션·선언 해석 | O-04(좁은 정수), O-05(COLLATE), O-08(FK 값 미증명), O-12(none), QA1-33·QA1-39(ALTER 해석) | 남음 | 남음, **중요도 증가** |
| Go 층·시험 범위 | O-01·O-02·O-03, F-02·F-03, O-11, QA2-18·QA2-19 | 남음 | 남음 |

즉 "검사기가 최대 결함 원천"이라는 진단은 맞지만, 그 원천 안에서도 **B 가 없애는 몫은 쓰기 문장 계열(4~5건)** 이고, MySQL 계열은 A' 로 이미 없어진다.

### 7.2 B 가 A' 보다 이득이 큰 조건
- 새 도메인에서도 소유 표 쿼리의 90% 이상이 어휘 안에 있다(4차로 확인 필요).
- 쿼리 층 갈림(이름·필터·전이·파라미터 이름)이 4차에서도 남는다.
- 장비형(SQLite)·서비스형(PG) 두 엔진을 같은 model 로 계속 지원해야 한다(두 벌 손작성 제거).
- 감사에서 **쓰기 문장** 쪽 우회가 계속 나온다.

### 7.3 B 가 A' 보다 이득이 작은 조건
- 4차의 새 요구(다대다·검색·집계 경로 변수 등)가 어휘 밖이라 직접 SQL 비율이 20% 이상.
- 갈림의 대부분이 라우트·시험·어휘·집계에 있다(3차가 그랬다: openapi 갈림은 G1·어휘가 원인).
- 감사 결함이 마이그레이션·Go 층에 몰린다(최종 감사 opus 12건 중 SQL 문장 읽기 계열은 0건, fable 4건 중 1건(MySQL) — 확인).

---

## 8. 판정 (질문 8)

### ① 실현 가능한가 — **조건부 예**
근거: 표본 쿼리의 92.4% 가 6종 선언으로 생성 가능한 모양이고, 스파이크에서 sample 쿼리를 두 방언 모두 원본과 같게 생성했으며 sqlc·check·시험이 그대로 통과했다. 조건: (a) 집계는 직접 SQL 로 남긴다(또는 별도 어휘), (b) 선택 기간 필터는 필수 인자 + 극단값 모양, NOT NULL 열 한정, (c) 시각 캐스트 일관 규칙 등 방언 규칙을 생성기가 전부 담는다(SQLite 쪽 일부 미확인), (d) 표본 밖 모양(다대다·검색)은 아직 모른다.

### ② 이득의 크기 — **중간**
- 검사기 감소: SQL 핵심 −43%(2단계), 비시험 전체 −15%. 생성기·검증이 비슷한 양을 더하므로 **순 코드량은 거의 같다**.
- 결함 표면: 쓰기 문장 계열이 사라지고 직접 SQL 이 SELECT 하나로 좁아진다. 마이그레이션·Go 층 결함(감사 결함의 과반)은 그대로.
- 일관성: 쿼리 층 갈림은 0 으로. 그러나 3차에서 일관성을 떨어뜨린 주원인(라우트 규칙·어휘·집계)은 그대로.

### ③ 권고 — **A' 유지, B 는 4차 결과로 1단계 여부 결정(보류에 가까운 조건부)**
- 지금 할 것: A'(MySQL 제외, G3 ~10줄, 생성 Params 의 `interface{}` 거부). G1·G2 는 B 와 무관하게 먼저 닫아야 4차가 의미 있다.
- 4차 실험 뒤 B 1단계로 가는 기준(모두 만족 시):
  1. 4차 구현물의 소유 표 쿼리 중 **어휘(a·b·c·d·e·h + 다대다 연결 Insert/Delete) 안 비율 ≥ 85%** — 이 조사와 같은 `classify.py` + 스파이크 생성기로 사후 측정(구현을 바꾸지 않고 잴 수 있다).
  2. 3자 사이 **쿼리 층 갈림이 2건 이상**(쿼리 이름 일치 < 100%, 또는 필터·전이·파라미터 이름 갈림) — 검사·문서로 닫지 못한 갈림이 남아 있다는 뜻.
  3. 4차 직후 감사(또는 GA 전 fable 1회)에서 **쓰기 문장 계열 검사기 우회가 1건 이상** 새로 나옴 — 없으면 B 의 보안 이득은 이론에 머문다.
- 반대로 다음이면 B 보류: 어휘 밖 쿼리 > 20%, 또는 쿼리 층 갈림 0~1건이면서 갈림이 라우트·집계·어휘에 몰림.
- 2단계(손작성 쓰기 거부·문법 축소)는 1단계를 프로젝트 하나 이상에서 실제로 쓴 뒤에만.

### ④ 확인하지 못한 것
- 표본 밖 모양(다대다·LIKE 검색·EXISTS·자기 참조·일괄 갱신)의 생성 가능성. 표본은 3개 도메인·Claude 계열뿐.
- SQLite 에서 전이 `stamp`(NULL 허용 시각 + `updated_at` 같은 `now`) 생성물 — 스파이크 생성기는 PG 에서만 돌렸고, 가이드 기록상 SQLite 는 캐스트를 양쪽에 붙여야 한다.
- 다단계 via(`replies: via: comments`)·shared-read·문자열 소유 ID 의 생성.
- 생성기의 제품 수준 크기(1,000~1,500줄)는 스파이크 100줄에서의 외삽이다.
- `sqlc` 플러그인 내부 구조는 문서 지식이며 실행해 보지 않았다. `sqlc parse` 를 직접 SQL 검사기 파서로 쓰는 안의 안전성은 조사하지 않았다.
- 생성 Params 의 `interface{}` 필드를 model 이 쓸 때 다른 check 가 잡는지.
- 감사 결함 분류는 보고서 제목·요약을 근거로 한 판단이며 각 결함을 재실행하지 않았다. 20261130 이전 감사는 대조하지 않았다.

## 부록: 재현
- 임시 폴더(세션 scratchpad 아래 `studygrIm/`): `work/extract.py`·`classify.py`(분류), `spike/gen.py`·`decl*.json`·`norm.py`(생성·비교), `sp-pg`·`sp-sq`·`sp2-*`·`sp3-*`·`spbad`·`e3proj`(sqlc·check 실행본). 코어 복제본에 임시로 넣었던 시험 파일(`zz_spike_test.go`)은 지웠다(`git status` 깨끗).
- 핵심 명령: `python3 gen.py pg ../sample decl.json out-pg`, `python3 norm.py out-pg/memos.sql ../sample/internal/db/queries/memos.sql`, `~/go/bin/sqlc generate`, `go run ./cmd/sample check`, `MALGNGO_TEST_ENGINES=pg|sqlite go test -count=1 -p 1 ./internal/...`.
- DB: PostgreSQL `malgngo_test`(sample 시험이 쓰는 기본 DSN)만, SQLite 는 시험 임시 파일. MySQL 미사용.
