# malgngo-core 최종 독립 감사 (공개 API 동결 전) — fable, 2026-12-02

- 대상: malgngo-core HEAD 854927b, malgngo-sample HEAD d8419d7, DESIGN.md(go-ai-first)
- 방법: 기존 단계 보고서·감사 보고서를 읽지 않고 코드·DESIGN·README·CLAUDE·TESTING·VERSIONING 에서 시작. 결함은 복제본에서 실행으로 재현. 재현 입력은 `audit-malgngo-core-final-fable-20261202/` 폴더.
- 상태: **완료**. 결함 4건(Critical 1 · Major 2 · Minor 1), 모두 실행 재현. 재현 입력: `audit-malgngo-core-final-fable-20261202/difftest_audit_probe_test.go`(F-01).

## 결함 목록

### F-01 [Critical] MySQL: `---` 뒤의 글을 검사기는 주석으로, MySQL 은 연산자로 읽는다 — 소유 조건 뒤에 `OR 1 = 1` 을 붙여도 통과 (원칙 1·4)
- 위치: `check/internal/checks/lexer.go:137`(줄 주석 판정 `c == '-' && at(i+1) == '-'`)과 `:147`(`--` 뒤 공백 요구의 예외 `next != '-'`). 세 번째 `-` 를 공백과 같게 취급한다.
- 사실: MySQL(과 sqlc 의 MySQL 파서)은 `--` 뒤가 공백·제어 문자일 때만 주석이다. `---1` 은 `- - -1` 이다. 검사기는 `---1 OR 1 = 1` 전체를 주석으로 지우고 소유 조건만 본다. sqlc 는 이 글을 생성 SQL 에 그대로 남기고, `generated` 대조도 같은 렉서를 쓰므로 통과한다.
- 재현(실행 확인, MySQL 8.4 실DB, `check/difftest` 파이프라인 = QueryFile+QueryConventions+GeneratedOwnership+GeneratedCoverage → 실제 `sqlc generate` → 실행): `difftest_audit_probe_test.go` 의 M1~M3.
  - `SELECT m.id, m.note FROM memos m WHERE m.user_id = sqlc.arg(user_id) ---1 OR 1 = 1⏎` → 위반 0, 생성 SQL `… WHERE m.user_id = ? ---1 OR 1 = 1`, 사용자 1 로 실행 시 `VICTIM-memo2`·`VICTIM-memo4` 가 읽힘.
  - `DELETE FROM memos WHERE user_id = sqlc.arg(user_id) ---1 OR 1 = 1⏎` → 위반 0, 사용자 2 의 memos 전부 삭제.
  - `UPDATE memos SET note = 'pwn' WHERE user_id = sqlc.arg(user_id) ---1 OR 1 = 1⏎` → 위반 0, 사용자 2 의 memos 가 `pwn` 으로 바뀜.
  - 같은 글은 PostgreSQL·SQLite 에서는 주석이라 새지 않는다(대조군 P1·S1).
- 권고: `--` 바로 뒤가 공백·탭·줄바꿈·파일 끝이 아니면(세 번째 `-` 포함) 모든 엔진에서 거부한다. 구분선 주석이 필요하면 `-- ---` 로 쓰게 안내한다. 공격 사례를 `attack_test.go`·difftest `TestMustReject` 에 넣고, 렉서 차이를 겨냥한 경계 시험(주석 시작 판정)을 세 엔진 실DB 로 더한다.
- 알려진 결함 여부: (자기 목록 작성 뒤 확인 — 아래 "기존 보고서 대조" 절)

### F-02 [Major] `unscoped` 검사가 `deps` 층을 보지 않는다 — Unscoped model 메서드를 `deps` 의 평범한 이름 메서드로 감싸면 `api/me` 가 부를 수 있다 (원칙 1·4)
- 위치: `check/internal/checks/typed.go` `Unscoped()` — 전파 규칙은 `layer == LModel || layer == LFlow` 에만, 호출 금지는 `api/me`·`api/public` 의 **직접** 호출에만 적용. `deps`(api 가 import 할 수 있고 model 을 import 할 수 있는 층), `cmd`, 기타 층은 규칙이 없다.
- 재현(실행 확인, 샘플 복제본 PostgreSQL): `MemosGetUnscoped` 쿼리 + `model.Memos.GetUnscoped` + `deps` 에 `func (d *Deps) MemoByID(ctx, id) (model.Memo, error) { return d.Model.Memos.GetUnscoped(ctx, id) }` + `api/me/memos` 핸들러가 `d.MemoByID` 호출 → `go run ./cmd/sample check` 위반 0(exit 0). 같은 호출을 핸들러가 직접 하면 `unscoped` 위반이 난다(검사기 자기시험).
- 권고: 표지(Unscoped·ByCredential) 전파를 `sqlc`·`db` 를 뺀 **모든 층**의 함수에 적용하고(deps·cmd·기타 포함), `deps` 는 메서드를 가질 수 없게(구조체 + `New` 만) 닫는 편이 단순하다. 패키지 수준 변수에 메서드 값을 담는 모양(`var f = Memos.GetUnscoped`, FuncDecl 밖이라 `eachFunc` 가 보지 않음 — **추측, 미실행**)도 같이 시험에 넣는다.

### F-03 [Major] 표준 시험 묶음의 격리 시험은 경로 변수만 본다 — 본문·쿼리 문자열로 받는 객체 ID 는 어떤 시험도 검사하지 않는다 (원칙 1·4)
- 위치: `route/routetest/suite.go` `OthersObject404`(`len(ri.PathVars) == 0` 이면 건너뜀), `isolation.go`(GET, 또는 200 + 배열 응답인 POST 만 대상). DESIGN 9장 소유권 규칙 4 도 "경로 파라미터가 있는 me 라우트" 로만 정의한다.
- 사실: `POST /memos/archive-many {"ids":[…]}`·`POST /x/move {"id":…}` 같은 라우트는 OthersObject404(경로 변수 없음)·ListIsolation(목록 응답 아님) 어느 쪽에도 들지 않는다. DESIGN 은 이 시험을 "최종 방어"라고 하고 검사기는 model 이 소유 인자에 넣는 값을 모른다고 적는다. 따라서 이 모양의 라우트에서 소유 인자를 세션이 아닌 값으로 넘기거나(F-02 같은 우회 포함) 하면 검사기·표준 묶음이 모두 통과한다. ID 를 경로로만 받으라는 규칙은 문서·검사기 어디에도 없다.
- 재현(실행 확인 범위): 코드 확인 + 샘플 복제본에서 경로 변수 없는 `GET /memos/peek?id=` 라우트를 넣었을 때 OthersObject404 가 이 라우트를 실행하지 않음을 확인(실패는 ResponseSchema·ListIsolation 의 "소유자 요청이 404" 뿐). 본문 ID 의 전 구간 통과 재현은 하지 않았다.
- 권고: ① `me` 라우트의 요청 타입에서 객체 ID 는 `path` 태그로만 받게 등록 시 강제하거나(예: `id`·`*_id` 이름의 json·query 필드 거부 또는 명시 선언), ② `Suite` 에 "본문·쿼리의 ID 필드" 선언을 두어 남의 ID 로 404/무변경을 확인한다. 최소한 DESIGN 15장 한계 목록에 적는다.

### F-04 [Minor] 필수 쿼리 문자열이 있는 GET 라우트는 표준 묶음을 통과시킬 방법이 없다 (원칙 2·4)
- 위치: `route/routetest/suite.go` — `Client.Do(user, method, path, body)` 와 `Suite.Bodies` 뿐이고 쿼리 문자열을 줄 자리가 없다.
- 재현(실행 확인): 샘플 복제본에 `ID int64 \`query:"id"\`` 를 받는 `GET /memos/peek` 추가 → `ListIsolation`: "사용자 1 의 요청이 404 (200 여야 격리를 확인할 수 있음)", `ResponseSchema`: "Suite.Bodies[\"GET /memos/peek\"] 에 유효한 본문이 필요할 수 있음"(GET 은 본문을 받지 않으므로 안내가 틀렸다).
- 권고: `Suite.Queries["GET /경로"]` 를 추가하거나, "me 의 GET 은 쿼리 없이 200 이어야 한다"를 규칙으로 문서화하고 메시지를 고친다.

## 기존 보고서 대조 (자기 결함 목록 작성 뒤 확인)
읽은 것: `audit-malgngo-core-{fable,opus}-20261130.md`, `qa1-malgngo-core-20261201.md`, `qa2-malgngo-core-20261201.md`, core `docs/stageF-report.md`. (동시 진행 중인 다른 감사자의 `*-20261202` 파일은 독립성을 위해 읽지 않음.)

- **F-01(`---` MySQL 주석 분기)**: **새 결함**. 같은 계열의 알려진 결함(QA1-20 "검사기가 `--` 주석을 먼저 지움", QA2-13 "`.5or` 토큰 접합")은 렉서를 상태 기계 + 허용 목록으로 다시 써서 닫혔고(difftest corpus 통과로 확인), 그 과정에서 `--x`(공백 없는 주석)도 거부하게 됐다. 그러나 `--` 뒤 세 번째 `-` 를 공백과 같게 취급하는 예외(`lexer.go:147` 의 `next != '-'`, 가로줄 주석 `----` 허용 목적)가 MySQL 분기를 다시 연다. 렉서 테스트(`lexer_test.go`)에 `----` 사례가 있으나 전부 PG 엔진뿐이라 분기를 놓쳤다.
- **F-02(deps 층 Unscoped 세탁)**: **새 결함**. Unscoped 전파·호출 제한은 20261130 감사 때 "미구현"이었고 그 뒤 구현됐다(model·flow·api/me·api/public). 내 결함은 **구현된 검사의 적용 범위 공백**(deps·cmd·기타 층 미적용)이다. qa1/qa2 에는 없다.
- **F-03(경로 변수 아닌 ID 는 격리 시험 밖)**: **새 결함(구조적)**. DESIGN 9장 규칙 4·15장이 격리 시험을 "경로 파라미터가 있는 me 라우트"로만 정의한다. 알려진 QA1-31(목록 격리 미검출)은 `ListIsolation` 추가로 닫혔으나, 본문·쿼리 ID 라우트는 OthersObject404·ListIsolation 어디에도 안 든다.
- **F-04(쿼리 문자열 GET 은 표준 묶음 통과 불가)**: **새 결함(Minor, 도구)**. 선례 없음.
- **대조로 확인한, 이미 닫힌 것(이번 감사에서 재현 실패 = 해결 확인)**: QA2 Critical 5건(교착 부분커밋·SQLite 시각저장·`.5or`·`ts_stat`·`UPDATE t *` CTE) 전부 difftest corpus/MustReject 통과로 닫힘. QA1 Major 다수(QA1-15 CSRF 봉투, QA1-22 Origin 스킴, QA1-24 키워드 DSN 기본 비밀번호, QA1-25 `0.0.0.0/0`, QA1-34 자기 조인 전체 별칭, QA1-35 세션 조회 요청 기한, auth kind 분리)도 현재 HEAD 코드에서 수정 확인.
- **알려졌지만 미해결(수용된 한계로 남김)**: QA1-23/README 한계 = `net/http` 가 핸들러 전에 내는 400·431·501 은 에러 봉투·보안 헤더 없음(DESIGN 12장·16장에 명시). QA1-18/16장 = 표준 context 에러는 `errors.Is(errs.Unavailable)` 와 불일치(계약은 `errs.KindOf`). 둘 다 문서화된 수용 한계이고 동결에 지장 없다.

## 종합 판정

### ① 공개 API 를 동결해도 되는가 — 조건부 가(可)
공개 표면(`internal/apisurface` 골든)·에러 봉투·시험 엔진 선택 규칙·`check` 위반 이름은 잘 좁혀져 있고 pgx 타입 누출(1130 Critical)도 `dbx.DB[Q]` 제네릭 + SPI 로 해소됐다. 표면 동결 자체의 구조적 장애는 보이지 않는다. 다만 **격리(최우선 불변량)에 F-01(Critical)이 열려 있다. 동결은 F-01 수정 후**로 한다. F-01 의 수정은 공개 표면을 바꾸지 않으므로(렉서 내부) 동결 일정에 영향이 적다. F-02·F-03 은 표면이 아니라 검사 범위·시험 범위의 문제라 동결과 무관하게 고칠 수 있으나, "검사기가 격리를 지킨다"는 보증의 구멍이므로 같이 닫기를 강권한다.

### ② 4원칙별 평가
- **①단순·명료·보안**: 전반적으로 강함(허용 목록 fail-closed, 상태 기계 렉서, 세 엔진 실DB 차분 게이트). 그러나 격리 보증이 "검사기+routetest+런타임 삼중"인데 F-01 은 검사기를, F-02·F-03 은 routetest 를 각각 비껴간다 — 삼중 방어가 같은 공격에 동시에 뚫리는 지점이 남아 있다.
- **②AI 속도·완성도**: 에러 메시지가 고칠 방향을 주고 add-table·add-endpoint 절차가 기계적이다(강함). F-04 처럼 표준 묶음이 특정 라우트 모양을 통과시키지 못하면서 메시지가 틀린 방향(GET 에 Bodies 안내)을 주는 지점은 AI 를 헤매게 한다.
- **③유지보수·확장성**: 엔진 차이가 db/·dbx 에 갇히고 허용 목록 확장 절차가 문서화됨(강함). 미구현(admin·webhooks·worker·jobs·adapters·audit)이 많아 그 표면이 생길 때 동결 범위를 다시 정해야 한다(16장이 이미 인정).
- **④프로젝트 간 일관성(최우선)**: 가장 강한 축. 다만 F-02·F-03 은 "AI 가 같은 일을 다른 자리에서 하면" 검사가 못 잡는 지점(소유 조회를 deps 에 숨기거나 ID 를 본문으로 받기)이라, 일관성 강제의 빈틈이다.

### ③ 동결 전에 반드시 고칠 것
1. **F-01(Critical)**: `--` 뒤가 공백·탭·CR·LF·EOF 가 아니면(세 번째 `-` 포함) 모든 엔진에서 거부. 공격 사례(`---`·`----` + MySQL)를 `attack_test.go`·difftest `TestMustReject` 에, 엔진별 주석 시작 경계 사례를 `lexer_test.go` 에 추가.
2. **F-02(Major)**: Unscoped·ByCredential 전파·호출 제한을 sqlc·db 를 뺀 모든 층(deps·cmd·기타)에 적용. deps 는 메서드 금지로 닫는 편이 단순.
3. **F-03(Major)**: me 라우트의 객체 ID 를 경로로만 받게 강제하거나, 본문·쿼리 ID 를 격리 시험이 덮도록 Suite 를 확장. 최소한 DESIGN 15장 한계에 명시.

### ④ 확인하지 못한 것
- F-02 의 "패키지 변수에 담은 메서드 값"(`var f = Memos.GetUnscoped`) 변형은 추측만 하고 실행하지 않음.
- F-03 의 본문 ID 전 구간(check→sqlc→실DB) 통과는 F-02 와 결합해야 완성되므로 단독 실행 재현은 하지 않음(경로 변수 아님을 시험이 건너뜀만 확인).
- MySQL `SERIALIZABLE` 실동작, `InterpolateParams` 효과(16장 미확인 그대로), 성능(SQLite·MySQL 처리량), admin·webhooks·worker·adapters·audit·SAVEPOINT(전부 미구현) — 코드가 없어 감사 대상 아님.
- 모듈 경로·태그·라이선스(16장 결정 대기)는 코드 외 사항이라 판정하지 않음.
- `go test -race ./... ./check/...`(pg,sqlite,mysql) 및 difftest corpus/MustReject/AllowlistCovered 는 **통과 확인**. difftest 의 RandomDifferential·Fuzz 장시간 실행은 돌리지 않음.
