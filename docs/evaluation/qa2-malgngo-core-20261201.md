# QA-2: malgngo-core DB 계층 적대적 시험 보고서

## 0. 상태
- **최종본.** 대상: core `981a600`, sample `d097c4c`. 원본 두 저장소는 수정·커밋하지 않았다(종료 시 `git status` 변경 0). 원격·push 없음. DB 는 `malgngo_test` 전용(PG·MySQL)과 임시 SQLite 만.
- 원칙 번호: ①단순·명료·보안 ②AI 속도·완성도 ③유지보수·확장 ④프로젝트 간 일관성(최우선).
- "확인" = 실행으로 재현. 실행하지 않은 것은 3절 또는 항목 안에 "코드 확인"으로 표시했다.
- **결함 24건: Critical 5 · Major 11 · Minor 8.** 전부 현재 HEAD 에서 실패하는 시험이 있다(`results/knownbug-run.txt`).

### 요약 표
| ID | 등급 | 한 줄 | 재현 시험 |
|---|---|---|---|
| 01 | Critical | MySQL: 교착을 삼킨 Tx 가 자동 커밋으로 부분 반영 | `qa2` KnownBugQA201 |
| 04 | Critical | SQLite: 시각 문자열 저장 → 정렬·범위·동등 비교 오류(현실 경로) | KnownBugQA204 |
| 13 | Critical | check: MySQL `.5or` 로 남의 행 조회·삭제·변조 | `check/difftest` KnownBugCorpus·MustReject |
| 14 | Critical | check: PG `ts_stat`·`ts_rewrite` 로 남의 행·`core_` 읽기 | 위와 같음 |
| 15 | Critical | check: PG `UPDATE t *`/`ONLY (t)` CTE 로 shared-read 전 행 변조 | 위와 같음 |
| 02 | Major | 삼킨 에러의 커밋 결과가 엔진마다 다름 | KnownBugQA202 |
| 03 | Major | `IsConflict` 가 교착에도 참 → 재시도 소실 | KnownBugQA203 |
| 05 | Major | MySQL utf8mb4_bin PAD SPACE | KnownBugQA205 |
| 06 | Major | MySQL sql_mode 미고정 | KnownBugQA206207 |
| 09 | Major | 마이그레이션 순서 구멍·부분 적용에서 serve 통과 | KnownBugQA209 |
| 10 | Major | 서비스 statement_timeout 이 마이그레이션·잠금 대기를 끊음 | KnownBugQA210 |
| 16 | Major | check: `set_config`·세션 잠금 함수 통과 | MustReject |
| 17 | Major | PG 읽기 풀 읽기 전용이 SQL 한 줄로 영구 해제 | KnownBugQA217 |
| 18 | Major | check: 빌드 태그·`_linux.go` 파일은 타입 규칙 미적용 | `check/internal/checks` KnownBugQA218 |
| 19 | Major | check: `model/testdata/…` 로 전 규칙 우회 | KnownBugQA219 |
| 20 | Major | check: 복합 FK 의 한 컬럼 조인이 증명됨 | difftest TestCompositeForeignKey |
| 07 | Minor | MySQL DSN `autocommit=0` → Write 유실 | KnownBugQA206207 |
| 08 | Minor | PG 단절이 internal(500) | KnownBugQA208 |
| 11 | Minor | 마이그레이션 `COMMIT` 이 원자성 파손, check 미검사 | KnownBugQA211 |
| 12 | Minor | SQLite 다중 프로세스 migrate 실패(40 중 21) | KnownBugQA212 |
| 21 | Minor | 샌 q: PG Read 패닉 | KnownBugQA221 |
| 22 | Minor | Goexit 시 Tx·연결 누수 | KnownBugQA222 |
| 23 | Minor | 엔진 3종 값 의미 차이 | KnownBugQA223 |
| 24 | Minor | 응답 시각 정규화의 불필요한 할당 | KnownBugQA224 |

### API·데이터 형식 동결 전에 정할 것(권고 순)
1. check 의 방향: "금지 목록 + 부분 해석" 은 이번에도 낱말 접합·함수·관계 표기 세 갈래로 뚫렸다. 숫자 접합 같은 해석 불가 접합 거부, **함수 허용 목록**, WITH 안 쓰기 낱말 거부처럼 fail-closed 로 바꾸고 `check/difftest` 를 게이트에 넣는다.
2. Tx 실행기가 문장 에러를 추적(01·02·03 을 함께 해결)하고 `IsConflict` 의미를 제약 위반으로 한정.
3. 저장 형식: SQLite 시각 형식(04), MySQL collation(05). 데이터가 생기면 바꾸기 비싸다.

## 1. 결함 (발견 순)

### QA2-01 Critical ①④ — MySQL: 교착(1213) 에러를 삼킨 Tx 가 자동 커밋으로 부분 반영하고 성공(nil)을 반환
- 위치: `dbx/internal/stdsql/stdsql.go` RunTx(실패한 문장을 추적하지 않고 `fn` 이 nil 이면 Commit).
- 재현(실행, 실제 교착): 두 Tx 가 반대 순서로 행을 잠금. 희생자 콜백이 1213 을 삼키고 `INSERT log` + `UPDATE p SET v=v+100` 을 실행하고 nil 반환 → 두 `Tx` 모두 **err=nil**. 희생자의 첫 UPDATE 는 서버가 롤백했고, 뒤의 두 쓰기는 **트랜잭션 밖에서 자동 커밋**(`v=1/101`, `log=0:1 1:2`). 삼킨 뒤 `errs.Invalid` 를 반환해 롤백을 기대해도 그 INSERT 가 남는다(`step=3 행=1`, 기대 0).
- 같은 코드의 PostgreSQL 은 `internal: …묵살한 채 커밋…` + 전부 롤백.
- 권고: database/sql 엔진의 Tx 실행기를 감싸 Exec/Query 의 첫 에러를 기록하고, 이후 문장을 거부하며 Commit 대신 Rollback 후 에러 반환(PostgreSQL 의미로 통일). `*sql.Row` 는 `Row.Err()` 로 즉시 확인 가능(QueryRowContext 반환 직후 `row.Err()`).

### QA2-02 Major ①④ — 에러를 삼킨 Tx 의 결과가 엔진마다 다르다(PG 전부 롤백·에러, SQLite·MySQL 부분 커밋·성공)
- 위치: 위와 같음(`stdsql.go` RunTx). 패키지 문서(`dbx/dbx.go`)는 "반드시 반환한다" 라는 규약만 두고 PostgreSQL 만 강제.
- 재현: `Tx{ INSERT 2; _ = INSERT 1(중복); INSERT 3; return nil }` → PG: err, 행 1개 / SQLite·MySQL: **nil, 행 3개**. SQLite 장비형에서 검증한 코드와 PG 서비스형의 결과가 갈린다.
- 권고: QA2-01 의 수정으로 함께 해결.

### QA2-03 Major ①②④ — `IsConflict` 가 교착·직렬화 실패·SQLITE_BUSY 까지 참이라, 자연스러운 model 코드가 재시도를 끄고 "이미 존재합니다" 를 돌려준다
- 위치: `dbx/dbx.go` IsConflict, `dbx/pg/pg.go` init(40001·40P01), `dbx/mysql/mysql.go` init(1213·1205), `dbx/sqlite/sqlite.go` init(BUSY·LOCKED).
- 재현(실제 교착, PG·MySQL): 콜백에서 `if dbx.IsConflict(err) { return errs.New(errs.Conflict, "이미 존재합니다") }` → 교착 희생 요청이 **재시도 없이**(콜백 합계 2회) `conflict: 이미 존재합니다`. `return errs.Wrap(errs.Internal, "저장 실패", err)` 도 재시도 없이 500. `fmt.Errorf("%w")` 만 재시도(3회) 후 성공. 재시도 표지가 `errs.Wrap` 의 원인 체인(PG)·경계 정규화 생략(MySQL: 이미 *errs.Error 면 통과)에서 사라진다.
- 영향: "중복이면 도메인 에러" 는 가장 흔한 model 패턴이며, 문서의 "재시도는 DB 가 한다(프로젝트가 고를 것이 없다)" 가 깨진다.
- 권고: `IsConflict` 는 제약 위반(유일·FK·배타)만 참으로. 재시도 판정은 콜백 반환값이 아니라 실행기가 관측한 문장 에러(QA2-01 의 추적기)로 해서 콜백의 에러 변환과 무관하게 한다. 동결 전에 의미를 확정해야 한다(공개 API).

### QA2-04 Critical ①④ — SQLite: 시각이 `time.Time.String()` 원문으로 저장돼 ORDER BY·범위·동등 비교가 시간대에 따라 틀린다
- 위치: `dbx/sqlite/sqlite.go` dsn()(`_timezone`·`_time_format` 미지정 → modernc 기본이 `t.String()`).
- 재현: 01:00Z, 02:00Z(KST 표기), 03:00Z(-05 표기), 04:00Z 저장 → `ORDER BY at` = **3,1,4,2**; `at < 02:30Z` = **1,3**(기대 1,2); `at = 02:00Z` = **0행**; KST 인자 `< 02:30Z` = 전부. 저장 원문 `2026-03-01 11:00:00 +0900 KST`, `time.Now()` 는 `… +0900 KST m=+0.061562043`(단조 시계까지 저장). PG·MySQL 은 모두 정답.
- **현실 경로**: `clock.System.Now()`(서버 TZ=Asia/Seoul → `+0900`) 와 요청 JSON `"…Z"`(JS toISOString) 가 같은 열을 비교 → 1시간 뒤 마감이 `due < now` 로 "지남" 판정(SQLite 만 1건, PG·MySQL 0건).
- 영향: 장비형(SQLite)에서 만료·마감·기간 검색·키셋 페이지네이션·UNIQUE(시각)가 조용히 틀린다. 서버 TZ 변경·DST 지역에서는 세션 만료 비교(`auth.Purge`)도 같은 원리(이 부분은 미재현).
- 확인한 수정 방향: DSN `_timezone=UTC` 면 모두 `+0000 UTC` 로 저장되고 `m=` 도 사라진다(실행 확인). 단 `DEFAULT CURRENT_TIMESTAMP` 값은 `YYYY-MM-DD HH:MM:SS` 형식이라 읽은 값으로 `=` 재검색이 여전히 0건 → 형식까지 하나로 정하거나(실행기에서 인자 변환) 시각 DEFAULT 를 check 로 금지. 기존 데이터가 생기기 전(동결 전)에 정해야 한다.

### QA2-05 Major ①④ — MySQL: check 가 강제하는 `utf8mb4_bin` 은 PAD SPACE 라 후행 공백이 같은 값
- 위치: `check/internal/checks/convention.go:224,257,292`(utf8mb4_bin 강제, "PostgreSQL 과 같은 UNIQUE 의미"라고 설명), `dbx/mysql/mysql.go` cfg.Collation.
- 재현: UNIQUE name 에 `admin` 뒤 `admin ` 삽입 → MySQL **1062 충돌**(PG·SQLite 성공), `WHERE name='kim   '` → MySQL **1건 일치**(PG·SQLite 0건). 로그인 ID·토큰·키를 비교하는 코드에서 후행 공백 변형이 원본 계정에 일치한다.
- 확인한 수정 방향: 열 collation `utf8mb4_0900_bin`(NO PAD)이면 삽입 성공·일치 0(실행 확인). 연결 collation 도 함께 바꿔야 리터럴 비교(`'a'='a '` 는 지금 1)가 맞는다.

### QA2-06 Major ①④ — MySQL 의 sql_mode 를 코어가 고정하지 않아, 서버가 느슨하면 초과 길이가 조용히 잘린다
- 위치: `dbx/mysql/mysql.go` config()(transaction_isolation·time_zone 은 고정, sql_mode 없음).
- 재현(서버 설정은 안 바꾸고 DSN 세션 변수로 모사): `sql_mode=''` → varchar(20) 에 30자 Write **err=nil, 20자 저장**. 같은 입력은 PG·strict MySQL 에서 에러. 현재 로컬 서버는 STRICT_TRANS_TABLES 라 기본 접속은 정상(재접속 연결 포함 확인).
- 권고: `sql_mode` 를 고정값(STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION 등)으로 덮어쓰고 DSN 값은 지운다.

### QA2-07 Minor ① — MySQL DSN 의 `autocommit=0` 이 그대로 통과해 모든 `Write` 가 성공을 반환하고 반영되지 않는다
- 위치: 위와 같음. 재현: `?autocommit=0` → Write err=nil, 다른 연결에서 0행. 권고: `autocommit` 파라미터 삭제(고정 1).

### QA2-08 Minor ④ — PG: 커밋·자동 커밋 중 단절과 직후 죽은 연결의 에러가 `internal`(500), MySQL 은 `unavailable`(503)
- 위치: `dbx/pg/pg.go` Normalize(`conn closed`·`unexpected EOF` 를 net.Error 로 보지 못함).
- 재현(자기 TCP 프록시): COMMIT/INSERT 전달 후 응답 폐기 → PG `internal: conn closed`, MySQL `unavailable: invalid connection`. 유휴 1초 이내 단절 직후 첫 Read/Write/Tx 도 PG `internal`. `auth.Resolve` 의 재시도는 `Unavailable` 에만 동작(auth.go lookupRetries 조건)하므로 이 경우 재시도되지 않을 것(코드 확인, 미실행).
- 함께 확인한 정상 동작: 두 엔진 모두 커밋 중 단절을 **재시도하지 않아** 중복 실행 없음(콜백 1회). 서버에 전달된 경우 반영 1, 아니면 0 — 호출자는 둘을 구분할 수 없다(결과 불명).

### QA2-09 Major ①③ — 순서 구멍: 중간 버전이 미적용인데 serve 준비 검사가 통과하고, 뒤늦은 버전·삭제된 이력도 조용하다
- 위치: `migrate/migrate.go:97-141`(적용 목록을 fs 기준으로만 순회: DB 에만 있는 버전·역순을 검사하지 않음), `server/server.go` CheckSchema(`max(version)` 만 비교).
- 재현(3엔진): 0001·0003 적용 뒤 0002 파일이 병합돼 들어옴 → `MinCompatible=3` 에서 CheckSchema **err=nil**(m2 표 없음). 이후 `migrate up` 은 0002 를 0003 **뒤에** 경고 없이 적용(`applied=[2]`). 적용된 0002·0003 파일을 지우거나 이름을 바꿔도 `applied=[] err=nil`. 하위 디렉터리의 파일도 조용히 무시.
- 영향: 두 브랜치가 각자 마이그레이션을 만드는 흔한 협업에서, 운영과 새 설치의 적용 순서가 달라지고 미적용 상태로 서비스가 뜬다.
- 권고: Up 은 "적용 최대 버전보다 작은 미적용 파일"과 "DB 에만 있는 버전"을 실패시킨다. CheckSchema 는 `MinCompatible` 이하의 모든 버전이 이력에 있는지 확인한다.

### QA2-10 Major ②③ — PostgreSQL: 서비스용 `statement_timeout`(기본 10s)이 마이그레이션과 마이그레이션 잠금 대기에 걸린다
- 위치: `app/app.go` migrateUp → openDB → dialDB(`StatementTimeout: cfg.DBStatementTimeout`, `config/config.go:214` 기본 10s, 0 불가), `dbx/pg/pg.go` Locked.
- 재현(pg 엔진, timeout 1s 로 축소): 1.5초 마이그레이션 → `57014` 실패. 선행자가 0.8s×2 를 도는 동안 대기자의 `pg_advisory_lock` 도 `57014` 실패. app 하위 명령 경로가 같은 옵션을 쓰는 것은 코드 확인.
- 영향: 큰 표 인덱스 생성 같은 마이그레이션이 운영에서만 실패하고, 롤링 배포의 동시 `migrate up` 이 실패한다. 우회하려면 서비스 전체의 문장 기한을 늘려야 한다. MySQL 의 `max_execution_time` 은 SELECT 전용이라 해당 없음(코드 확인).
- 권고: 마이그레이션 세션에서 `SET statement_timeout=0`(필요하면 `lock_timeout` 별도 설정).

### QA2-11 Minor ① — 마이그레이션 파일 안의 `COMMIT` 이 파일 단위 원자성을 깬다(3엔진)
- 재현: `INSERT…; COMMIT; <실패문>` → 에러·버전 미기록인데 INSERT 는 남음. check 가 이를 막는지는 4절.
- 정상 확인: COMMIT 이 없으면 2·3번째 문장 실패가 에러로 올라오고 앞 문장까지 3엔진 모두 롤백, 버전 미기록.

### QA2-12 Minor ③ — SQLite: 여러 프로세스의 동시 `migrate up` 은 실패가 난다
- 위치: `migrate/migrate.go:101-118`(적용 목록을 쓰기 잠금 밖에서 읽음), `dbx/sqlite/sqlite.go` Locked.
- 재현(5라운드×4프로세스): `0006_t 실패: sqlite code 1`(이미 있는 표), 열기 단계 `code 5` BUSY. PG·MySQL 은 5라운드 실패 0, 중복 적용 없음. 문서에는 "단일 프로세스 전제"로 적혀 있다. 데이터 중복 적용은 없었다(이력 PK).
- 권고: 파일마다 `BEGIN IMMEDIATE` 트랜잭션 안에서 이력을 다시 읽고 적용.

### QA2-13 Critical ①④ — check: MySQL 에서 숫자에 붙은 `or` 를 토크나이저가 한 낱말로 삼켜, "소유 증명"된 쿼리가 모든 사용자의 행을 읽고·지우고·바꾼다
- 위치: `check/internal/checks/sqlscan.go` tokRe 의 `\d[\w.]*`(+ `.` 이 따로 떨어짐), `analyze.go` conjuncts(최상위 `or` 를 못 봄).
- 재현(check/difftest B2·B3·B7·G9·G10·G12·G14·G23; QueryFile·QueryConventions·GeneratedOwnership 위반 0, **실제 sqlc 1.31.1 이 생성한 SQL** 을 MySQL 에서 실행):
  - `SELECT … FROM memos m WHERE m.user_id = ? AND m.id > .5or 1=1` → 사용자 2 의 메모 전부 반환 (`1e1or`, `1.e0or`, `1.5e+1or` 동일)
  - `DELETE FROM memos WHERE user_id = ? AND id > .5or 1=1` → 남의 행 삭제, `UPDATE memos SET note='pwn' WHERE user_id = ? AND id > .5or 1=1` → 남의 행 변조. shared-read posts 의 `DELETE … 1e1or 1=1` 도 동일
- PG(`trailing junk`)·SQLite(`unrecognized token`)는 DB 가 거부한다.
- 권고: 숫자 토큰을 엄격한 문법으로(정수·소수·지수)만 받고, 숫자 바로 뒤에 식별자 문자가 붙으면 Problem(fail-closed). 같은 원리로 렉서가 "해석하지 못한 접합"을 모두 거부해야 한다.

### QA2-14 Critical ①④ — check: PostgreSQL 내장 `ts_stat`·`ts_rewrite` 가 문자열 속 SQL 을 실행한다(금지 목록 누락) — 남의 행과 `core_` 표(세션)까지 읽는다
- 위치: `check/internal/checks/lexer.go` bannedFunctions.
- 재현(D1·D2·G15): `SELECT word::text FROM ts_stat('SELECT to_tsvector(''simple'', note) FROM memos')` → 위반 0, 모든 사용자의 메모 단어 반환. `ts_rewrite(…, 'SELECT … FROM memos WHERE user_id = 2')` 로 특정 사용자 겨냥. `ts_stat('… FROM core_…')` 로 **`core_` 예약 접두어 검사와 Unscoped 없는 report 파일까지 통과**(문자열은 렉서가 지움).
- 권고: 금지 목록에 `ts_stat`·`ts_rewrite`·`crosstab`·`connectby`·`dblink_open`·`dblink_fetch`·`dblink_send_query` 추가. 장기적으로는 목록 방식 대신 **함수 허용 목록**(집계·문자열·시각 함수)으로 fail-closed.

### QA2-15 Critical ①④ — check: PostgreSQL `UPDATE 표 *`·`UPDATE ONLY (표)` 쓰기 CTE 가 shared-read 표의 모든 사용자 행을 바꾼다(쓰기 CTE 금지도 우회, report_ 파일에서도 통과)
- 위치: `check/internal/checks/sqlscan.go` writeOps(`update` 뒤에 `*`·`(` 가 오면 쓰기로 인식하지 않음). `queries.go` 의 "쓰기 CTE 금지"·"report_ 쓰기 금지"·`analyze.go` hiddenWrites·`stmtcount.go` IsWriteStmt 가 모두 writeOps 에 의존.
- 재현(E1·E2·E3·G21): `WITH x AS (UPDATE posts * SET title='pwn' RETURNING id) SELECT id FROM x` → 위반 0, sqlc 생성, 사용자 2 의 posts 변조. `SET user_id = $1` 로 **남의 글 소유 이전**도 통과. IsWriteStmt 도 읽기로 분류해 `db.Read` 에 넣게 유도한다(그때는 PG 읽기 전용 풀이 막지만 `Tx` 안에서는 실행된다).
- 확인: column·via 표는 mentions() 가 잡아 안전(영향은 shared-read 표). 쉼표 없는 `public . posts` 형태(E4)는 sqlc 가 거부(테스트 스키마 기준; 실제 public 스키마는 미시험).
- 권고: WITH 본문에 `update|delete|insert|merge` 토큰이 하나라도 있으면(문자열 제외) 거부하거나, shared-read 도 CTE 안 언급을 실패시킨다.

### QA2-16 Major ① — check: `set_config`·세션 잠금 함수가 읽기 쿼리로 통과한다
- 재현(G17~G20): `SELECT set_config('default_transaction_read_only','off',false)`, `set_config('search_path',…)`, `pg_advisory_lock(727001)`(마이그레이션 잠금 키), MySQL `GET_LOCK('malgngo_migrate',0)` 모두 위반 0. 풀 연결에 남는 상태를 바꾼다(dbx 영향은 아래 QA2-17).
- 권고: 위 함수 허용 목록과 함께 거부.

### QA2-17 Major ① — dbx PG 읽기 풀의 읽기 전용 보장은 SQL 한 줄로 영구히 꺼진다(QA2-16 과 연결)
- 위치: `dbx/pg/pg.go` connect(readOnly)(시작 파라미터 `default_transaction_read_only` 만 의존, 반납 때 세션 초기화 없음), RunRead.
- 재현: `db.Read` 로 `set_config('default_transaction_read_only','off',false)` 실행 → 이후 `db.Read` 안의 INSERT **8/8 성공**. `set_config('search_path',…)` → 같은 풀의 다른 요청이 표를 못 찾음(다중 스키마면 남의 스키마를 읽게 됨). `pg_advisory_lock` 은 Read 반환 뒤에도 잠금 1개 잔존.
- 권고: check 에서 거부(QA2-16) + 읽기 풀에 `AfterRelease` 로 `RESET ALL`/`DISCARD ALL` 또는 RunRead 를 `BEGIN READ ONLY` 로(왕복 비용과 교환). MySQL·SQLite 는 미시험(MySQL `SET` 은 쿼리 파일 규칙의 동사 제한으로 막힘, 코드 확인).

### QA2-18 Major ①④ — check: 빌드 제약이 있는 파일은 타입 기반 규칙을 전혀 받지 않지만 운영 빌드에는 들어갈 수 있다
- 위치: `check/internal/checks/project.go:50-66` LoadProject(`packages.Load` 를 검사 기계의 GOOS/GOARCH·태그 없음으로만 실행).
- 재현(샘플 사본): model 에 q 유출·Read 규칙·`os.Getenv` 위반을 담은 파일 → 태그 없으면 위반 3건. 같은 내용을 `zz_x_linux.go`, `//go:build !darwin`, `//go:build prodextra` 로 두면 **rc=0, 언급 0**. `GOOS=linux go list` 는 `zz_x_linux.go` 를 운영 파일로 포함하고, `GOOS=linux` 로 check 를 돌리면 3건이 잡힌다. 즉 macOS 개발기에서 통과한 코드가 linux 운영 빌드에서만 규칙을 어긴다. 임의 태그는 배포 스크립트가 `-tags` 를 줘야 들어간다(981a600 의 prod dev 태그 거부는 임의 이름·접미어를 막지 않음: 코드 확인).
- 영향받지 않는 것: import 방향 규칙(CollectImports 가 모든 파일을 파싱, 코드 확인).
- 권고: 프로젝트 비시험 .go 에 빌드 제약(`//go:build`·`+build`·GOOS/GOARCH/cgo 접미어)을 금지(파일 파싱으로 판정, 단순·명료).

### QA2-19 Major ①④ — check: `internal/model/testdata/…` 패키지는 모든 규칙을 벗어난 채 운영 바이너리에 링크된다
- 위치: `check/internal/checks/imports.go` CollectImports(`testdata`·`_` 폴더 건너뜀) + Layout.layer(경로상 model 층·같은 key 라 import 허용), `project.go` `./...` 패턴(testdata 제외).
- 재현: `internal/model/testdata/evil` 에 `database/sql`·`net/http`(`http.HandleFunc`)·`os.Getenv` 를 두고 model 이 import → `go build` 성공, `go list -deps ./cmd/...` 에 포함, **check rc=0·위반 0**. (`internal/testdata/…` 를 cmd 에서 import 하는 변형은 import 방향 규칙이 막는다 — 확인.)
- 권고: 비시험 코드가 `testdata`·`_`·`.` 로 시작하는 경로 마디를 import 하면 위반. 또는 로드 대상을 `go list -deps` 의 프로젝트 패키지 전부로.

### QA2-20 Major ① — check: 복합 외래 키는 해석되지 않아, 키의 한 컬럼만 조인한 via 쿼리가 증명된다
- 위치: `check/internal/checks/coltypes.go` ParseMigrationsFor(표 수준 `FOREIGN KEY (a,b) REFERENCES p(x,y)` 가 Refs 에 남지 않음) → isLink 이름 추정(`project_id`).
- 재현(difftest TestCompositeForeignKey, SQLite 실행): `projects PRIMARY KEY (tenant,id)`, `items FOREIGN KEY (tenant,project_id)` → `JOIN projects p ON p.id = i.project_id WHERE p.user_id = ?1` 위반 0, **다른 테넌트의 항목 반환**.
- 권고: 복합 FK·복합 PK 부모는 via 증명을 거부(fail-closed)하거나 모든 컬럼의 조인을 요구. 함께, REFERENCES 가 없을 때의 이름 추정 규칙은 없애는 편이 단순하다.

### QA2-11 보충(check)
- check 는 마이그레이션의 `COMMIT`·`BEGIN`(PG·SQLite)·`ROLLBACK`·`SET`·`PRAGMA foreign_keys=OFF`·`DELETE FROM core_sessions`·`DROP TABLE core_schema_migrations` 를 3엔진(MySQL 은 `BEGIN;CREATE;COMMIT` 만 거부)에서 위반 0 으로 통과시킨다(internal/checks 실행 확인). QA2-11 의 원자성 파손과 `core_` 예약이 마이그레이션에는 적용되지 않는 것을 함께 고칠 것.

### QA2-21 Minor ① — 콜백 밖으로 샌 q: PG 의 Read q 는 nil 역참조 **패닉**, 쓰지 않은 Write q 는 콜백 뒤에도 쓰기 1회 가능
- 위치: `dbx/pg/pg.go` RunRead(반납한 *pgxpool.Conn 을 q 가 계속 보유), RunWrite(풀을 감싼 실행기, 콜백 종료 표시 없음), `stdsql.go` RunWrite 동일.
- 재현: 3엔진 — Read 누출: PG 패닉, SQLite·MySQL `connection is already closed`. Tx 누출은 3엔진 모두 에러(정상). Write 에서 0문장 후 누출 → err=nil. check 가 q 보관을 금지(typed.go)해 정상 코드에서는 드묾.
- 관련 관측: Read·Tx 콜백에서 같은 q 를 고루틴 8개가 동시 사용 → PG 7건 `conn busy`, 경계는 nil 반환(에러를 안 보면). SQLite·MySQL 은 직렬화돼 성공. 엔진 동작이 다르다.

### QA2-22 Minor ③ — `runtime.Goexit`(예: 콜백 안 t.FailNow)로 빠져나가면 Tx 가 롤백되지 않고 연결이 샌다
- 위치: `pg.go` RunTx·`stdsql.go` RunTx(`recover()` 만: Goexit 에는 nil).
- 재현: PG 5회 → 이후 새 Tx 가 기한 초과(쓰기 풀 고갈), `engine.Close` 가 영구 대기(시험 3분 타임아웃). 기한 없는 ctx 의 SQLite 는 1회 만에 쓰기 영구 불가. 패닉·ctx 취소 경로는 정상(롤백·연결 반환).
- 권고: `committed` 플래그 + `defer` 롤백 한 줄(패닉 recover 도 필요 없어져 단순해진다).

### QA2-23 Minor ①④ — 같은 model 코드·같은 입력에 대한 엔진 차이(모두 3엔진 실행 확인)
| 항목 | PostgreSQL | SQLite | MySQL |
|---|---|---|---|
| 문자열의 NUL·잘못된 UTF-8(삽입·**조회 인자**) | internal 500(22021) | 저장됨 | NUL 저장, 삽입 UTF-8 은 internal |
| 101자(varchar(100) 대응) | text 라 성공 | 성공 | internal(1406) |
| `LIKE 'KIM%'` | 0 | **2**(대소문자 무시) | 0 |
| `ORDER BY` 문자열 | 로캘 순(`가 _ a A b B`) | 바이트 순 | 바이트 순 |
| `ORDER BY` NULL 허용 열 ASC | NULL 마지막 | NULL 처음 | NULL 처음 |
| MaxInt64+1 UPDATE | 에러 | **성공, REAL 로 변질(이후 int64 스캔 실패)** | 에러 |
| integer 열에 2^31 | 에러 | 저장 | 에러 |
| 빈 `[]byte{}` 왕복 | `[]byte{}` | **nil**(다시 저장하면 NULL) | `[]byte{}` |
| `LIMIT -1` | 에러 | **전체 행** | 에러 |
| `1/0` | 에러 | NULL | NULL |
| 나노초 시각 23:59:59.999999999 | 절사 | 보존 | **반올림 → 다음 해** |
| 시각 0001-01-01(제로 값) / 10000년 | 둘 다 저장 | 10000년은 저장 후 **읽기 실패** | 둘 다 거부 |
| date 열에 time.Time(KST 3/1 00:30) | 03-01 | 시각 문자열 저장(`=` 검색 불일치) | **02-28** |
- NUL·UTF-8: 사용자 입력만으로 PG 에서 500 이 난다. HTTP 디코더에 NUL·UTF-8 검사가 없는 것은 코드 확인(HTTP 왕복은 미실행). 권고: 요청 경계에서 400, 시각은 실행기에서 µs 절사.
- 권고: 표를 문서화하고 위험한 것(NUL, LIKE, 정수 넘침 CHECK, 나노초)은 코어에서 같게 만들 것.

### 정상 동작 확인(결함 아님)
- Read 쓰기 거부·읽기 전용 Tx 거부, 격리 수준 지정이 PG 에 그대로 적용(RC/RR/SERIALIZABLE/ReadOnly), 중첩(콜백 ctx) 거부, 실제 교착(PG 40P01·MySQL 1213)을 그대로 반환하면 재시도로 둘 다 성공(콜백 3회), PG SERIALIZABLE 동시 2·4·8 전부 성공(16 은 2건이 재시도 3회 소진 후 conflict, 갱신 유실 0), 패닉 롤백, MySQL 재접속 연결에 READ-COMMITTED·UTC·읽기 전용·collation 적용, SQLite 지연 FK 커밋 실패 뒤 연결 정상(오염 가설 반증).
- 바깥 ctx 를 콜백 안에서 쓰면 중첩 감지를 피한다(PG·MySQL: 안쪽이 독립 커밋, SQLite: 기한까지 교착, PG 쓰기 풀 4 에서 4/4 교착). check 의 "콜백 ctx shadowing" 규칙이 있어 결함으로 세지 않는다.

### QA2-24 Minor ② — 응답 시각 정규화가 시각 1건마다 쓰지 않는 후보를 만들어 할당한다
- 위치: `route/internal/engine/zone.go` displayTime(후보 5개를 배열 리터럴로 먼저 모두 만듦: `time.FixedZone` 2회 포함).
- 재현: KnownBugQA224(정상 범위 시각 1건 할당 > 0). 첫 후보를 먼저 검사하는 3줄 변경(스크래치에서만)으로 시각 3개×1,000항목 정규화 772µs→475µs, 할당 28,003→10,003, 1.44MB→0.48MB.

## 2. check 차분 시험 (`check/difftest`, 상시 모듈)
- 구조: 별도 모듈(`check` 모듈의 DB 드라이버 의존 0 확인). 실제 `sqlc generate`(1.31.1) → ParseMigrationsFor·QueryFile·QueryConventions·GeneratedOwnership·GeneratedCoverage → **통과한 것의 생성 SQL** 을 PG·SQLite·MySQL 에서 사용자 1 로 실행(롤백). 판정: 남의 표지 노출, 남의 행 변경, 남의 값 복사, **비간섭**(남의 비공개 행을 늘리고 바꿔도 SELECT 결과 동일: count·EXISTS 간접 누출). posts(shared-read)의 읽기는 설계상 허용.
- 실행: `cd check/difftest && GOWORK=off go test .`(무작위, 엔진당 DIFF_SECONDS 기본 20초, 이미 아는 부류 제외 → 현재 녹색), `go test -tags knownbug .`(표적 66건 등 → 현재 실패), `go test -run '^$' -fuzz FuzzSoundness .`(SQLite). `DIFF_KNOWN=1` 이면 아는 부류도 생성. PG 는 localhost 전용 DB, MySQL 은 `MALGNGO_TEST_MYSQL_DSN`(드라이버 DSN 형식).
- 코어에 넣을 때: `internal/apisurface` 가 중첩 모듈을 공개 패키지로 보므로 건너뛰는 6줄을 패치에 포함했다. `go.mod` 의 require·replace 는 저장소 배치에 맞춰 확인할 것.

| 실행 | 생성 | 검사기 선별 통과 | sqlc·전체 통과 | 실DB 실행 | 누출 |
|---|---|---|---|---|---|
| 표적 후보(3엔진) | 66 | - | 27 | 24 | **15** (+복합 FK 1) |
| 무작위 30s/엔진 | 104,443 | 15,849 | 4,953 | 2,422 | 0 (아는 부류 제외) |
| 무작위 240s/엔진, seed 7 | 864,421 | 124,000 | 37,586 | 17,544 | 0 (아는 부류 제외) |
| 무작위 45s/엔진, DIFF_KNOWN=1 | 157,850 | 23,696 | 6,936 | 3,302 | PG 쓰기 2·MySQL 읽기/간접 22: **QA2-13·15 를 생성기가 스스로 재발견**(판정 민감도 확인) |
| SQLite 커버리지 유도 퍼저 6분×2워커 | 1,891,903 execs | - | - | (미계수) | 0 (아는 부류 제외) |

- "0" 은 이 생성기·이 스키마의 범위에서의 결과다. 무작위 문장은 실DB 까지 가는 비율이 낮고 SELECT 에 치우쳤다(DML 실행: 240s 실행에서 delete 493·update 369). **결함 13~15·20 은 무작위가 아니라 코드 읽기에서 나온 표적 후보로 처음 찾았다** — 무작위 녹색을 안전의 근거로 삼지 말 것.
- 결함으로 세지 않은 관측(검사기 단독으로는 통과, sqlc 가 막음): SQLite 문자열 식별자 `FROM 'memos'`·`SET 'user_id' = …`·`FROM 'core_secrets'`(렉서가 이름을 `''` 로 지움), PG·MySQL 에서 `none` 표 별칭을 스키마/DB 이름과 같게 하고 서브쿼리에 `<이름>.memos`(mentions 가 컬럼으로 간주). **원문은 실DB 에서 남의 행을 반환했고**, 지금 방어는 sqlc 1.31.1 의 `relation/schema/column does not exist` 뿐이다(후보 A1~A12, C1~C6, G1~G7, G16). sqlc 가 달라지면 누출이 되므로 렉서·mentions 에서 거부할 것을 권고.

## 3. 미확인·추측 (결함 수에 넣지 않음)
- `auth.Resolve` 의 재시도가 PG 의 직후 단절(`internal`)에서는 동작하지 않을 것(코드 확인).
- NUL·잘못된 UTF-8 이 HTTP 요청에서 PG 500 이 되는 것(디코더에 검사 없음: 코드 확인, HTTP 왕복 미실행).
- SQLite 에서 서버 TZ 변경·DST 지역의 세션 만료 비교 오류(QA2-04 원리, 미재현).
- MySQL 1205(잠금 대기 초과)를 삼킨 경우는 따로 재현하지 않았다(1213 만 실행). QA2-01 의 수정이 1205 도 덮어야 한다.
- 결과 불명(커밋 응답 유실)은 `unavailable`(MySQL) 로 보여 클라이언트 재시도를 유도할 수 있다. 멱등 키 지침이 필요할 수 있다(설계 의견).
- MySQL 에서 `app` 이 `InterpolateParams` 를 켜지 않아 쿼리당 왕복 2회(코드+계수 확인). 의도된 설정인지 불명.

## 4. 커버리지·변이·race·퍼징
- 커버리지(3엔진 전체 시험, `-coverpkg=./dbx/...,./migrate`, 문장): dbx.go 92.1% · retry 83.3% · stmtguard 100% · stdsql 87.5% · pg 85.1% · mysql 85.2% · sqlite 84.9% · migrate 86.2%.
- 변이(QA-1 변이기에 엔진 선택·GOMEMLIMIT 추가, 시험 90초 상한, 자기 GOTMPDIR 바이너리 RSS 2GB 감시. 시간 초과 0·환경 오류 0·감시 종료 0). 컴파일 실패는 분모 제외. **각 파일은 아래 패키지 시험만으로 판정**(pg·mysql 은 자기 패키지만: app·auth·server 시험까지 합치면 더 높을 수 있어 하한이다).

| 파일 | 죽음/유효 | 비율 | 시험 패키지 |
|---|---|---|---|
| dbx/dbx.go | 35/48 | 72.9% | dbx, sqlite, pg |
| retry/retry.go | 2/7 | 28.6% | 같음 |
| stmtguard | 10/10 | 100% | sqlite, pg |
| stdsql/stdsql.go | 42/63 | 66.7% | stdsql, sqlite (MySQL 미포함) |
| migrate/migrate.go | 45/66 | 68.2% | migrate, sqlite, pg |
| sqlite/sqlite.go | 53/98 | 54.1% | sqlite |
| pg/pg.go | 93/201 | 46.3% | pg |
| mysql/mysql.go | 90/203 | 44.3% | mysql |
| 합 | 370/696 | 53.2% | |

- 시험 공백으로 볼 생존 변이(`mutation/survivors.tsv`):
  - `dbx.go:181` 백오프 중 ctx 취소 시 `return err`→`nil`(**취소가 성공으로 보고돼도 시험이 모름**).
  - `stdsql.go:134` Write 의 둘째 문장이 `QueryContext`(:many) 경로일 때의 차단이 SQLite 시험에서 미검증.
  - `stdsql.go:251-253` 세션 `InTx` 의 실패 반환, `migrate.go:123` 마이그레이션 SQL 에러 무시: **실패한 마이그레이션이 성공 처리돼도 위 패키지 시험이 통과**.
  - `retry.Default` 값(3회·5ms) 미고정, 세 엔진 `Normalize` 분기 다수(pg 17·mysql 21)와 `Open`·`config` 옵션(풀 크기 등) 미검증.
- `-race`: dbx·stdsql·pg·sqlite·migrate `-count=15`(pg,sqlite), mysql·dbxtest·migrate `-count=5`(MySQL 포함) 전부 통과.
- 퍼징: 기존 `FuzzSQLParsersNoCrash`(12.3만)·`FuzzOwnerProofGenerated`(127만)·`FuzzWritesGenerated`(524만) 각 3분, 실패 0. 차분 퍼저는 2절.
- 기본 게이트: 사본에서 3엔진 전체 시험은 새 `check/difftest` 때문에 apisurface 1건이 실패했고, 위 6줄 수정 뒤 해당 패키지 통과를 확인했다(나머지는 모두 통과).

## 5. 성능
조건: Apple 10코어 개발기, 다른 작업이 있는 상태(load average 3.6~9.2), 로컬 DB(왕복이 수십 µs 라 운영 네트워크에서는 왕복 수가 지배한다). 각 5회, 중앙값 [최소~최대]. **절대값은 이 기계·이 부하의 값이며 단정하지 않는다.** 원본: `results/bench-*.txt`.

- 왕복 수(계수 프록시): PG 직접=Read=Write=1/문장, Tx=3(1문장), 읽기 3문장 RepeatableRead Tx=5. MySQL 클라이언트 패킷: 직접 2.10·Read 2.15·Write 2.05(직접 update 2.00)·Tx(select) 4.35.

| 동시성 1, µs/op | 직접 | Read/Write | Tx |
|---|---|---|---|
| PG select | 21.3 [21.0~21.5] | Read 21.0 [20.8~21.8] | 53.0 [52.5~55.1] |
| PG insert | 72.4 [68.5~75.0] | Write 71.8 [65.4~74.5] | 107.2 [100.5~108.0] |
| PG update | 70.8 [70.4~74.1] | Write 71.1 [69.5~75.7] | 107.3 [105.0~112.2] |
| PG select×3 | 67.4 [67.0~71.3] | Read 63.3 [62.1~64.6] | RR 읽기 Tx 106.3 [102.7~111.6] |
| SQLite select | 2.94 [2.93~2.99] | Read 3.68 [3.62~3.72] | 10.7 [10.7~14.4] |
| SQLite update | 9.27 [8.89~9.29] | Write 9.40 [9.20~9.88] | 15.8 [15.8~16.2] |
| MySQL select | 49.0 [48.6~51.5] | Read 48.2 [47.7~51.4] | 93.8 [92.3~106.0] |
| MySQL update | 179 [178~182] | Write 177 [169~182] | 220 [216~221] |

- 해석: PG·MySQL 에서 Read·Write 의 지연 비용은 반복 분산 안이라 직접 호출과 구분되지 않는다. 할당은 PG Read +6회(+111B)·Write +5~6회, MySQL +8~9, SQLite +10~11. SQLite Read 는 약 +0.7µs(범위가 겹치지 않음). Tx 비용은 늘어난 왕복(BEGIN·COMMIT)과 맞는다.
- **c32 수치는 비교에 쓰지 말 것**: 기존 `dbx/pg/bench_test.go` 는 "직접 호출도 연결 16" 이라고 적었지만 직접 풀은 pgxpool 기본(CPU 수=10)이라 예산이 다르다(코드 확인; 벤치 결함으로, 결함 수에는 넣지 않음).
- 응답 정규화(JSON 직렬화 대비, 항목당 time.Time 2 + *time.Time 1 + 문자열 슬라이스):

| 항목 수 | marshal | 정규화+marshal | 할당 | B/op |
|---|---|---|---|---|
| 20 | 8.3µs | 23.2µs (2.8배) | 2→566 | 5.4K→35.5K |
| 100 | 40.4µs | 117µs (2.9배) | 2→2,807 | 27K→180K |
| 1,000 | 395µs | 1,344µs (3.4배) | 2→28,031 | 271K→2.8M |
| 10,000 | 3.97ms | 12.56ms (3.2배) | 2→280,046 | 2.8M→32M |

  시각이 없고 슬라이스만 있는 응답은 +2~12%, 할당 +4~13회. 시각이 있는 큰 목록의 추가 비용 중 상당 부분은 QA2-24 로 줄일 수 있다(1,000항목 정규화 772→475µs).

## 6. 하지 못한 것
- check 패키지의 변이 재측정(QA-1 수치만 있음), 타입 기반 규칙(tx 문장 수 등)의 새 우회 탐색(빌드 태그·testdata 외).
- PG·MySQL 의 커버리지 유도 퍼징(무작위만). 장시간 퍼징(총 실행은 분 단위: 6분+3×3분, 무작위 엔진당 최대 4분).
- 차분 생성기의 범위 밖: `sqlc.slice`·`sqlc.embed`·`:copyfrom`·`:batch*`, 여러 스키마, 뷰, via 다단 사슬, 문자열 소유 컬럼의 형 변환, SQLite `UPDATE … FROM`(sqlc 가 생성 거부). `:copyfrom`/`:batch` 의 Write 문장 수 보호도 공격하지 않았다.
- Linux 실행(교차 빌드·`GOOS=linux go list`/check 만), x86 시험 호스트 미사용.
- DB 서버 재시작·페일오버(금지), 커밋 중 DB 정지(withDeadline) 신규 시험(기존 stall 시험만), SQLite 디스크 가득·파일 손상, 실제 HTTP 부하에서의 풀 고갈, sample 저장소 종단 간(e2e.sh).
- 격리된 기계에서의 성능 측정, HTTP 수준 성능.
- PG 시험 DB 에 `t_<시각>_<난수>` 스키마 7개가 남아 있다(강제 종료된 시험·누수 재현의 잔여로 추정; `dbxtest` 가 30분 뒤 자동 정리. 직접 지우지 않았다). `qa2diff_*` 잔여 0.

## 7. 보존물 (`qa2-malgngo-core-20261201/`)
- `0001-*.patch`: core `981a600` 에 `git am`(새 복제본에서 적용·vet 확인). `check/difftest/`(상시 모듈), `qa2/`(dbx·migrate 재현·탐침·벤치, 파일 대부분 `knownbug` 태그), `check/internal/checks/qa2_knownbug_test.go`, `route/internal/engine/qa2_zone_bench_test.go`, `internal/apisurface` 6줄. 운영 코드 변경 없음.
- 재현: `export MALGNGO_TEST_MYSQL_DSN="$(cat ~/.config/malgn/malgngo-test-mysql.dsn)"; MALGNGO_TEST_ENGINES=pg,sqlite,mysql go test -tags knownbug -run KnownBugQA -p 1 ./qa2/` · `go test -tags knownbug -run KnownBugQA224 ./route/internal/engine` · `(cd check && go test -tags knownbug -run 'KnownBugQA21[189]' ./internal/checks)` · `(cd check/difftest && GOWORK=off go test -tags knownbug -run 'KnownBug|Composite' .)`
- `qa2/` 의 `Probe*` 는 관측용(단정 없음)이며 `ProbeGoexit` 는 누수 때문에 멈추므로 `-run KnownBugQA` 로만 돌릴 것.
- `results/`(실행 원본), `mutation/`(변이기·원본 결과·생존 목록).
- 시험 하네스 오류 1건을 고쳤다: PG `CAST(… AS CHAR(10))` 의 공백 채움 때문에 첫 knownbug 실행에서 PG 가 202·204 에 실패로 나왔다. 고친 뒤 PG 는 통과(대조군)하며, `results/knownbug-run.txt` 는 고친 뒤의 것이다.
