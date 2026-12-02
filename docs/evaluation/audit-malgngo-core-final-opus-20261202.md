# malgngo-core 최종 독립 감사 (공개 API 동결 직전) — opus, 2026-12-02

- 대상: malgngo-core HEAD 854927b (check/ 별도 모듈 포함), malgngo-sample HEAD d8419d7, DESIGN.md(go-ai-first)
- 방법: 스크래치 복제본에서 실행 재현. DB 는 PostgreSQL malgngo_test(localhost:5432)·SQLite 임시 파일. MySQL 미접속(코드 리뷰만).
- 재현 입력·시험: `audit-malgngo-core-final-opus-20261202/` (이 파일과 같은 이름의 폴더)
- 기존 보고서(docs/stage*·P1, evaluation/ 의 감사·QA)는 자기 결함 목록을 만든 뒤에 읽고 대조했다.

## 결함 목록 (찾는 즉시 추가)

기준 실행: 코어 `MALGNGO_TEST_ENGINES=pg,sqlite go test -race -p 1 -count=1 ./... ./check/...` → 전부 ok(EXIT 0, `core-fulltest-pg-sqlite.log`).

### O-01 [Critical] Unscoped 호출 제한이 deps 의 함수 값 필드로 우회된다 — check·routetest 모두 통과, 남의 행을 읽음 (원칙 ①④)
- 위치: `check/internal/checks/typed.go:255-297`(`Unscoped`: 검사 층이 api·model·flow 뿐이고 `*types.Func` 의 이름만 본다), `imports.go:111`(deps 는 model 을 import 가능)
- 재현(실행, 샘플 복제본, PostgreSQL): `O-01/repro.diff`
  1. 쿼리 `MemosGetUnscoped`(소유 조건 없음, 이름 면제) → model `Memos.GetUnscoped(ctx, id) (title, body string, err)` (이름 전파 규칙 준수)
  2. `deps.Deps` 에 `MemoSource func(ctx, id) (title, body string, err error)` 필드, `deps.New` 에서 `MemoSource: m.Memos.GetUnscoped` (deps 층은 Unscoped 검사 대상이 아님)
  3. `api/me/memos/copy.go`: `d.MemoSource(ctx, in.SourceID)` 로 원본을 읽어 내 메모로 복사 (호출 지점은 `*types.Var` 필드라 이름 검사에 안 걸림)
  - 결과: `TestProjectChecks` PASS(위반 0), `TestStandardSuite`(routetest.Run) PASS, 도메인 시험에서 사용자 2 가 `POST /me/memos/copy {"source_id":<사용자1의 id>}` → 201 + 사용자 1 의 본문(`pw=hunter2`) 반환.
  - 참고: 같은 시도를 model 패키지 변수 `var getAny = (*sqlc.Queries).MemosGetUnscoped` 로 하면 `tx-statements`("q·tx 를 분석할 수 없는 호출에 넘김")가 우연히 막는다 — 막는 것은 Unscoped 검사가 아니라 문장 수 검사다.
- 왜 routetest 가 못 잡나: `OthersObject404` 는 경로 변수가 있는 라우트만, `ListIsolation` 은 GET·200 POST 만 본다. 본문·쿼리로 받은 다른 객체 id 를 쓰는 쓰기 라우트(복사·첨부·이동·공유 등 흔한 모양)는 격리 시험 대상이 아니다.
- 권고: (a) Unscoped·ByCredential 의 "값"(메서드 값·함수 값으로 꺼내는 것)을 model·flow 밖으로 내보내는 것을 금지 — `*types.Func` 의 Uses 를 call 뿐 아니라 selector 값 사용까지 모든 층(deps·cmd·other 포함)에서 검사하고, model·flow 밖에서 Unscoped 이름을 참조하는 것은 admin·worker·webhooks 패키지만 허용. (b) deps 의 필드 타입을 model·flow 의 포인터·구조체로 제한(함수 타입 필드 금지). (c) routetest 에 "본문·쿼리의 *_id 필드에 남의 객체 id 를 넣은 요청이 404/400" 시험을 Bodies 기반으로 추가하거나, 적어도 한계를 Suite 문서에 적는다.
- 알려진 결함 여부: **새로 찾음**(Unscoped 검사의 deps·함수 값 우회는 기존 보고서·단계 보고서에 없음). 시험 쪽 한계(경로 변수·GET 밖은 격리 시험 대상 아님)는 DESIGN 15장 ListIsolation 한계·routetest 문서에 부분적으로 적혀 있음 — **알려졌지만 미해결**.

### O-02 [Critical] `ByCredential` 은 이름만으로 소유 증명을 면제받고 public 에서 호출 가능 — 익명 사용자가 전체 행을 읽는 공개 라우트가 check·routetest 를 통과 (원칙 ①④)
- 위치: `check/internal/checks/ownership.go:285`(`strings.Contains(st.Name, "ByCredential")` 이면 증명 생략), `typed.go:281`(public 은 ByCredential 호출 허용), `route/routetest/isolation.go`(공개 라우트는 격리 검사 없음, `PublicSnapshot` 은 집합만 비교)
- 재현(실행, PostgreSQL): `O-02_03/repro.diff`
  - 쿼리 `MemosListByCredential :many SELECT * FROM memos WHERE deleted_at IS NULL ORDER BY id DESC LIMIT sqlc.arg(row_limit)::int;` (자격 증명 조건이 전혀 없음) → model `FeedByCredential(ctx)` → `api/public/feed` `GET /public/feed`, Suite.Public 에 한 줄 추가.
  - 결과: check PASS, `TestStandardSuite` PASS, 익명 `GET /api/v1/public/feed` → 200 `{"items":[{"title":"private","body":"pw=hunter2"}]}`.
- 판단: "ByCredential = 이메일·토큰으로 사용자를 찾는 인증 조회"라는 뜻이 문서에만 있고 검사기는 모양을 보지 않는다. AI 가 공개 조회에 소유 증명을 피하려고 이름을 붙이는 것이 가장 짧은 길이다(검사기 메시지도 "이름에 Unscoped" 를 안내한다). 공개 API 동결 뒤에는 이 이름 규약이 프로젝트 코드 전반에 퍼져 바꾸기 비싸다.
- 권고: ByCredential 문장의 모양을 닫는다 — `:one`, 단일 테이블, WHERE 최상위 AND 항에 `<유일 제약 컬럼> = sqlc.arg(...)`(마이그레이션의 UNIQUE/PK 로 확인), 소유 테이블이 아닌 "주체 테이블"(ownership.yaml 에 `credential` 같은 별도 종류로 선언)만. 그 밖은 위반. public 이 부르는 model 메서드 반환에 다른 소유 테이블 행이 섞이지 않게 하는 것은 같은 증명으로 해결된다.
- 알려진 결함 여부: **부분적으로 알려짐·미해결**: stageF-report 10장 "Unscoped·ByCredential 문장은 소유를 보지 않는다(호출 제한은 이름 기반)"로 한계는 적혀 있으나, 문장 모양을 닫지 않아 public 전체 누출이 되는 경로와 그 재현은 새로 찾음.

### O-03 [Major] 소유 인자에 넣는 값의 출처(세션)를 아무도 강제하지 않는다 — 쿼리 문자열의 owner_id 로 남의 집계를 읽는 me 라우트가 통과 (원칙 ①④)
- 위치: DESIGN 14장 "검사의 한계: model 이 소유 인자에 넣는 값은 실행 시험 몫", `route/routetest/isolation.go`(빈 쿼리 문자열로만 호출), `suite.go` OthersObject404(경로 변수만)
- 재현(실행): 같은 `O-02_03/repro.diff` — `CountRequest{OwnerID int64 query:"owner_id"}`, 0 이면 `s.UserInt64()` 로 대체, `GET /me/memos/count`. check PASS, `TestStandardSuite`(ListIsolation 포함) PASS, 사용자 2 의 `GET /api/v1/me/memos/count?owner_id=1` → 200 `{"count":1}`.
- 판단: "실행 시험 몫"이라고 넘긴 몫을 routetest 가 받지 않는다(쿼리·본문 필드는 픽스처 값으로만 채워지고 소유자 값을 바꿔 보지 않는다). 샘플 문서(add-endpoint.md)의 "소유자는 s.UserInt64() 로만 얻는다"는 문장 하나가 유일한 방어다.
- 권고(동결 전 결정 필요): 타입으로 닫는다 — `me.Session` 이 불투명한 소유자 타입(`auth.Owner` 등, 프로젝트가 만들 수 없는 값)을 내고 model 공개 메서드의 소유자 인자를 그 타입으로 강제(check model-signature), sqlc 인자로 바꾸는 곳은 model 하나. 지금 `UserInt64() int64`·`UserID string` 을 동결하면 이 방법은 호환을 깨야만 들어온다. 최소한 check 가 api 요청 타입에 소유 컬럼 이름(`user_id`·`owner_id`·`author_id`…, ownership.yaml 에서 얻음)과 같은 필드를 금지할 것.
- 알려진 결함 여부: **알려진 한계·미해결**: stageF-report 10장 "model 이 소유 인자에 어떤 값을 넣는지는 모른다(routetest 몫)", DESIGN 14장. 새로 보탠 것: routetest 가 그 몫을 받지 못한다는 실행 재현(쿼리 문자열 owner_id).

### O-04 [Major] 좁은 정수 타입의 소유 컬럼 + Go 의 축소 변환으로 사용자 ID 가 겹친다 — check·routetest 통과, 사용자 2^32+1 이 사용자 1 의 행을 읽음 (원칙 ①④)
- 위치: `check/internal/checks/grammar.go:87-88`(SQL 쪽은 `ownerCastTypes` 로 길이 있는 cast 를 막는다), 그러나 마이그레이션의 소유 컬럼 타입(`coltypes.go`)과 model 의 Go 변환은 보지 않는다.
- 재현(실행, PostgreSQL): `O-04/repro.diff` — 샘플 마이그레이션의 `user_id bigint` 를 `integer` 로(PG 에서 흔한 선택) → sqlc 가 `UserID int32` 를 만든다 → 컴파일 에러를 고치는 가장 짧은 길인 `UserID: int32(userID)` 로 바꿈. check PASS, `TestStandardSuite` PASS, 사용자 4294967297 의 `GET /me/memos/{사용자1의 id}` → 200 + 사용자 1 의 본문.
- 판단: 세션 ID 는 `int64`(`UserInt64`) 인데 소유 컬럼이 int32·smallint 면 컴파일러가 변환을 요구하고, AI 는 변환을 넣는다. 스노플레이크·무작위 64비트 ID 를 쓰는 프로젝트에서는 실제 충돌이 난다. SQL 에서 같은 위험(`::int` 축소)을 막은 이유와 정확히 같은데 Go 쪽 경로는 열려 있다.
- 권고: check 가 ownership.yaml 의 소유 컬럼(과 via 사슬의 FK·부모 키) 타입을 `Spec.UserID` 와 맞는 타입(정수 ID 면 bigint, 문자열 ID 면 text/varchar 무제한)으로 강제하거나, model 에서 소유 인자 필드에 들어가는 값의 변환식을 금지. 오류 메시지는 "소유 컬럼은 bigint" 처럼 고칠 방향을 준다.
- 알려진 결함 여부: **새로 찾음**(기존 감사·QA 에 소유 컬럼 타입 폭·Go 축소 변환 언급 없음).

- 추가 탐침(`O-04/probe_migrations_test.go`, check 내부 패키지 시험으로 실행): 소유 컬럼 `user_id` 의 타입이 PG `integer`·`smallint`·`numeric(5,0)`·`real`·`double precision`, SQLite `real`, MySQL `int` 이어도, `ALTER COLUMN user_id TYPE integer` 로 뒤에서 좁혀도, `RENAME COLUMN` 으로 다른 컬럼을 `user_id` 로 바꿔 넣어도 위반 0. 

### O-05 [Major] SQLite 소유 컬럼의 `COLLATE NOCASE` 를 허용 — 문자열 사용자 ID 앱에서 대소문자만 다른 사용자가 남의 행을 읽음, 세 엔진 결과가 갈림 (원칙 ①④)
- 위치: `check/internal/checks/convention.go:171-215`(collation 제한은 MySQL 에만), `coltypes.go:70`(`collate` 는 컬럼 정의의 정지어로만 취급)
- 재현(실행): 위 탐침에서 `CREATE TABLE memos (… user_id text NOT NULL COLLATE NOCASE …)` 와 `CREATE UNIQUE INDEX … (user_id COLLATE NOCASE, note)` 모두 위반 0. 실제 SQLite: `INSERT … ('alice','secret of alice'); SELECT note FROM memos WHERE user_id = 'ALICE'` → `secret of alice`. 쿼리 쪽은 `COLLATE` 를 금지(grammar.go hints)하므로 같은 비교가 마이그레이션 선언 한 줄로 들어온다. PostgreSQL·MySQL(utf8mb4_0900_bin 강제)에서는 같은 model 코드가 다르게 동작한다.
- 권고: SQLite 마이그레이션에서 `COLLATE` 를 BINARY 외 금지(최소 소유 컬럼·via FK·부모 키), PG 도 `COLLATE` 를 허용 목록(없음 또는 "C")으로.
- 알려진 결함 여부: **새로 찾음**(QA-2 04·05 는 MySQL collation 만 다룸. SQLite·PG 소유 컬럼 collation 은 언급 없음).

### O-06 [Major] 운영 안전 검사가 `APP_ENV=prod` 일 때만 켜지고 기본값은 `dev` — 변수 하나 빠뜨리면 모든 prod 거부가 조용히 꺼진다 (원칙 ①)
- 위치: `config/config.go:209`(`ServerDefaults().Env = "dev"`), `:268`(`l.String("APP_ENV", d.Env)`), `:311-321`(prod 전용 검사), `:105`(기본 시크릿 검사도 `l.prod` 일 때만)
- 재현(실행, `O-06/config_env_default_test.go`): `APP_DATABASE_URL=postgres://app:changeme@db/app`, `APP_TRUSTED_PROXIES=0.0.0.0/0`, `APP_COOKIE_SECURE=false` 를 APP_ENV 없이 → 에러 0, Env="dev". 같은 값에 `APP_ENV=prod` → 세 가지 모두 거부. 운영 배포에서 APP_ENV 를 빠뜨리면 `-tags dev` 실행 파일, 평문 쿠키, XFF 위조(접근 로그 IP), `changeme` 비밀번호가 전부 통과한다.
- 판단: "보안 기본값은 프로젝트가 끌 수 없다"는 주장과 반대로 기본값이 덜 안전한 쪽이다(fail-open). 운영자의 실수(변수 누락)가 경고 없이 보안 수준을 낮춘다.
- 권고: `APP_ENV` 를 필수로(없으면 기동 거부), 또는 기본을 prod 로 두고 dev·test 를 명시적으로 고르게. 최소한 dev 로 기동할 때 경고 로그. 동결 전에 정해야 한다(기본값 변경은 운영 동작을 바꾸는 비호환 변경).
- 알려진 결함 여부: **알려졌지만 미해결**: stageE-report "한계 ② APP_ENV 를 주지 않으면 기본이 dev 라 거부하지 않는다". 결함으로 분류·권고한 기존 보고서는 없음.

### O-07 [Major] 내부 협력 패키지(`migrate`·`dbx/spi`·`server`)를 `internal/` 로 옮길 수 없다는 VERSIONING 3-1 의 근거가 사실이 아니다 — 동결하면 불필요한 공개 표면·우회 표면이 굳는다 (원칙 ①③⑤)
- 위치: `docs/VERSIONING.md` 3-1절("`migrate`·`dbx/spi` 는 코어의 서로 다른 최상위 디렉터리가 쓰므로 `internal/` 로 옮길 수 없고 check 로 막는다"), `internal/apisurface/testdata/api/{server,migrate,dbx__spi,applog,dbx__pg,dbx__sqlite,dbx__mysql}.txt`
- 재현(실행): 스크래치 복제본에서 `migrate`·`dbx/spi`·`server`·`dbx/internal/retry` 를 모듈 루트의 `internal/x/` 아래로 옮기고 import 경로만 치환 → `go build ./...`·`go vet ./...` 통과, `MALGNGO_TEST_ENGINES=pg,sqlite go test ./app/... ./internal/x/... ./auth/... ./dbx/dbxtest/...` 전부 ok. 모듈 루트 `internal/` 은 모듈 안 모든 패키지(다른 최상위 디렉터리·시험 보조 `dbxtest` 포함, 이미 `dbxtest` 가 `internal/` 을 import 한다)와 경로가 같은 접두어인 `check` 모듈에서 import 할 수 있다.
- 영향: 지금 `server.New(server.Options{API: <임의 http.Handler>, Engine: <프로젝트가 구현한 spi.Engine>})` 처럼 route 정책·라우트 검사를 거치지 않는 서버를 컴파일러가 허용하고, 막는 것은 check 의 import 목록 하나다(`route/bypass_test.go` 의 "컴파일되지 않음" 보증 범위 밖). `auth` 도 `NewManager`·`WithSession`·`Session.BindID` 같은 프로젝트에 필요 없는 식별자를 공개한다. 동결하면 이 식별자들이 "제외"라는 문서 한 줄로만 비공개다.
- 권고: 동결 전에 `migrate`·`dbx/spi`·`server`·`applog`·엔진 패키지(`dbx/pg|sqlite|mysql`, 시험 보조가 쓰는 부분은 root internal 로)를 루트 `internal/` 로 옮기고, `auth` 의 공개 식별자를 `Session`(과 그 메서드) 으로 줄인다. 로그인 라우트(구현 전)가 쓸 API 는 그때 route 쪽 Raw 핸들러로 설계한다.
- 알려진 결함 여부: **알려졌지만 미해결**: QA-1 보고서(apisurface 절)가 "server·applog 는 Go 수준에서 여전히 공개 패키지"라고 지적. 새로 보탠 것: VERSIONING 3-1 의 "internal 로 옮길 수 없다"는 근거가 틀렸다는 실행 증명.

### O-08 [Major] 소유 컬럼 테이블의 외래 키 값(다른 소유 테이블을 가리킴)을 증명하지 않는다 — 남의 부모에 붙여 삭제를 막고, 존재를 탐지하고, CASCADE 면 남의 행을 지운다 (원칙 ①)
- 위치: `check/internal/checks/prove.go:224-247`(`insertTarget` 은 소유 컬럼 값만 본다), `:417-431`(UPDATE 는 소유 컬럼만 고정), README "`ON DELETE CASCADE`·`RESTRICT`·`SET NULL` 은 된다"
- 재현(실행): `O-08/probe_fk_test.go` — `projects: user_id`, `tasks: user_id` + `tasks.project_id REFERENCES projects (id)`. `INSERT INTO tasks (user_id, project_id, title) VALUES (sqlc.arg(user_id), sqlc.arg(project_id), …)` 와 `UPDATE tasks SET project_id = sqlc.arg(project_id) WHERE id = … AND user_id = …` 모두 위반 0. 실제 PostgreSQL(임시 스키마): 사용자 2 의 통과한 INSERT 가 사용자 1 의 project 1 에 붙음 → 사용자 1 의 통과한 `DELETE FROM projects WHERE id = 1 AND user_id = 1` 이 FK 위반(→ 409)으로 막힘; 없는 id 는 FK 위반, 있는 id 는 성공이라 남의 id 존재 여부가 드러남. `ON DELETE CASCADE` 로 선언하면 사용자 1 의 자기 행 DELETE 가 사용자 2 의 tasks 를 지운다(소유 컬럼 테이블은 via 와 달리 부모 소유자의 것이 아니다).
- 판단: via 는 "부모가 요청자의 것"을 INSERT 에서 증명하는데, 같은 외래 키라도 자식이 소유 컬럼을 가진 테이블이면 아무것도 증명하지 않는다. AI 가 `tasks` 에 user_id 를 두고(검사기가 via 의 복합 FK 대안으로 권하는 모양) project_id 를 본문에서 받으면 그대로 통과한다.
- 권고: 소유 테이블 A 가 다른 소유 테이블 B 를 FK 로 가리키면, A 에 FK 값을 넣거나 바꾸는 문장은 `INSERT … SELECT b.id … FROM b WHERE b.user_id = sqlc.arg(user_id)` 모양(via INSERT 와 같은 증명)만 허용하거나, 마이그레이션에서 FK 를 `(project_id, user_id) REFERENCES projects (id, user_id)` 복합 FK 로 요구(DB 가 같은 소유자를 강제). CASCADE 허용 조건도 "자식이 via 일 때"로 좁힌다.
- 알려진 결함 여부: **새로 찾음**(기존 보고서의 FK 항목은 복합 FK(QA2-20)·via·FK 동작(F-4)뿐, 소유 컬럼 표의 FK 값 증명은 없음).

### O-09 [Major] 하위 자원(중첩 라우트)의 파일·생성자·요청 타입 이름과 목록 모양이 규칙으로 닫혀 있지 않다 — 같은 요구가 여러 모양으로 통과 (원칙 ④②)
- 위치: `check/internal/checks/typed.go:300-316, 425-452`(동작 파일 이름 = 생성자 이름, `pascal(파일)Request` 만 본다), 샘플 `docs/naming.md`·`docs/add-endpoint.md`(하위 자원 예가 없음), DESIGN 4장 "하위 자원은 부모 폴더에 둔다" 한 줄
- 재현(실행): 샘플 복제본에 `comments: via: memos` 표 + `/memos/{id}/comments` 목록·생성·삭제를 추가(`O-09/add-comments-feature.diff`). 한 패키지 안에서 `list_comments.go`(생성자 `list_comments`, `ListCommentsRequest`), `comments_create.go`(`comments_create`, `CommentsCreateRequest`), `uncomment.go`(`uncomment`) 세 가지 다른 명명이 모두 check 통과 — 밑줄 있는 Go 함수 이름(`list_comments`)도 통과한다. 최종 `check`·`go test ./...` 모두 ok.
- 같은 작업에서 문서에 없어 시행착오로만 알게 된 것: ① 목록의 `limit`·`cursor` 를 직접 선언하면 거부되고 `page.Query` 임베딩만 된다(오류 메시지가 방법을 알려 줌 — 좋음) ② `OthersObject404` 가 남의 메모의 댓글 목록에 `200 {"items":[]}` 대신 404 를 요구 → via JOIN 으로 이미 격리된 목록에 부모 확인 읽기(`MemosGet`)를 하나 더 넣어야 한다. 이때 `db.Read` 에 읽기 2개를 넣어도 `TxWith(ReadOnly, RepeatableRead)` 로 해도 모두 통과(README 가 "기계가 판정하지 못하는 판단"으로 남긴 지점이 실제 분기점) ③ 픽스처는 첫 경로 마디(`memos`) 하나에 묶여 중첩 경로 변수(`comment_id`)까지 한 함수가 만들어야 한다(Suite 문서에 없음).
- 권고: 하위 자원의 이름 규칙을 하나로 고정(예: 파일 `<하위자원>_<동작>.go`, 생성자 lowerCamel `commentsList`, 요청 `CommentsListRequest`)하고 check 가 그 하나만 받게 한다. Go 식별자 밑줄 금지. add-endpoint.md 에 중첩 자원 한 벌(라우트·픽스처·부모 확인 읽기의 Read/TxWith 선택)을 정답 하나로 적는다.
- 알려진 결함 여부: **새로 찾음**(이름 어휘 규칙의 하위 자원 빈칸).

### O-10 [Minor] check 의 table-chain 메시지가 가리키는 절차 단계 번호가 샘플 add-table.md 와 다르다 (원칙 ④)
- 위치: `check/internal/checks` table-chain 메시지 "새 테이블 절차의 5단계"(model 파일), "4단계"(model.go 필드)
- 재현(실행): 위 작업 중 `go run ./cmd/sample check` → `queries/comments.sql 에 대응하는 internal/model/comments.go 가 없음 — 새 테이블 절차의 5단계`, `Model 구조체에 필드 Comments 가 없음 — 새 테이블 절차의 4단계`. add-table.md 표는 model.go 필드가 5단계, model 파일이 6단계(4단계는 sqlc generate).
- 권고: 단계 번호 대신 파일 경로·문서 절 이름을 싣거나 표와 맞춘다(문서 표가 바뀌면 메시지도 같이 바뀌게 하나의 상수로).
- 알려진 결함 여부: **새로 찾음**.

### O-11 [Major] `test-suite`·`test-skip` 검사는 이름 모양만 본다 — 표준 시험 묶음(격리 시험)을 끄는 코드가 check 를 통과한다 (원칙 ①④⑦)
- 위치: `check/internal/checks/misc.go:39-85`(`routetest.Run` 호출식이 파일 어디에든 있으면 통과, `Skip`·`Skipf`·`SkipNow` 는 `x.Skip(...)` 호출 모양일 때만)
- 재현(실행, `O-11/repro.diff`): `TestStandardSuite` 첫머리에 `skip := t.SkipNow; if os.Getenv("FULL_SUITE") == "" { skip() }` → `go run ./cmd/sample check` 위반 0, `go test` 는 `--- SKIP: TestStandardSuite` 이고 패키지는 `ok`. 같은 효과를 `if os.Getenv(...) == "" { return }`, 호출되지 않는 비공개 함수 안의 `routetest.Run(...)`, `if false { … }` 로도 낼 수 있다(모두 같은 구문 검사라 통과 — return 형태는 코드 읽기로 확인, 실행은 SkipNow 형태만).
- 판단: 격리의 런타임 방어선(OthersObject404·ListIsolation)이 이 시험 하나에 달려 있는데, 시험이 실제로 도는지는 아무것도 확인하지 않는다. 시험 실패를 "고치려는" AI 가 가장 쉽게 택하는 길이 이 길이다.
- 권고: (a) `routetest.Run` 은 `func TestXxx(t *testing.T)` 의 최상위 문장이어야 하고 그 앞에 문장이 없어야 한다(AST 위치 검사), `t.Skip*` 는 호출뿐 아니라 메서드 값 참조도 금지. (b) 더 강하게: `routetest.Run` 이 실행되면 프로세스 밖 표지(예: `go test -json` 출력의 하위 시험 이름 `TestStandardSuite/ListIsolation` PASS)를 `<실행파일> check` 또는 게이트 스크립트가 확인.
- 알려진 결함 여부: **새로 찾음**(test-suite 가 "routetest.Run 호출 여부까지만"이라는 범위는 DESIGN 14장에 적혀 있으나, 실제로 끄는 우회와 그 재현은 없음).

### O-12 [Major] `ownership.yaml` 의 `none` 선언 하나로 소유 증명이 통째로 꺼지고, 사유·근거를 요구하지 않는다 (원칙 ①④)
- 위치: `check/internal/checks/ownership.go`(ParseOwnership·OwnershipComplete 는 선언 존재만 본다), `prove.go:30-45`(`none` 은 증명 불필요)
- 재현(실행): 샘플 복제본에서 `memos: user_id` → `memos: none` 으로 바꾸고 `SELECT * FROM memos WHERE id = sqlc.arg(id)` 쿼리를 더한 뒤 sqlc generate → `go run ./cmd/sample check` 위반 0(경고만). `user_id` 컬럼을 가진 표를 `none` 으로 선언해도 아무 신호가 없다.
- 판단: 같은 성격의 탈출구인 `Suite.SharedLists` 는 빈 사유를 실패로 만드는데(리뷰 대상 표시), 훨씬 넓은 탈출구인 `none`·`shared-read` 는 사유 칸이 없다. 검사기 마찰을 받은 AI 가 고르기 쉬운 길이고, 런타임 방어(routetest)는 O-01·O-03 처럼 경로 변수·GET 밖을 보지 않는다.
- 권고: `none`·`shared-read` 에 사유를 필수로(`memos: none  # 사유` 가 아니라 구조화된 값), 그리고 `none` 표에 소유 컬럼 후보(다른 소유 표가 쓰는 소유 컬럼 이름과 같은 컬럼, 또는 사용자 표를 가리키는 FK)가 있으면 위반.
- 알려진 결함 여부: **부분적으로 알려짐·미해결**: stageF-report 10장 "none 표는 누구의 행인지 모른다", 설계 v2 감사(opus 20261130)가 "none 으로 적으면 IDOR"를 via 도입 근거로 지적. 잘못된 none 선언을 막는 장치는 여전히 없음.


## 확인했고 결함을 찾지 못한 것 (실행)
- 코어 전체 시험 `MALGNGO_TEST_ENGINES=pg,sqlite go test -race -p 1 -count=1 ./... ./check/...` EXIT 0. `go vet ./... ./check/...`·`gofmt -l .` 깨끗.
- 차분 게이트 `(cd check/difftest && GOWORK=off go test -count=1 -v .)`(MySQL DSN 없이): PostgreSQL·SQLite 하위 시험 전부 PASS(`TestAllowlistCovered`·`TestAllowlistBoundaries`·`TestDBRewritesOwnershipValues`·`TestRandomDifferential` 엔진당 20초·`TestGoldenCorpusOnRealDB`·`TestViaSubqueryOnRealDB`·`TestViaRejectedFormsLeakOnRealDB`), `TestBusinessQueries`·`TestMustReject`·`TestCompositeForeignKey`·`FuzzSoundness`(시드) PASS. MySQL 하위 시험과 MySQL 을 먼저 요구하는 `TestCorpus`·`TestOracleSensitivity` 는 DSN 이 없어 FAIL(실행 못 함). 로그: `difftest-no-mysql.log`.
- 런타임 CSRF·헤더(`runtime_csrf_headers_probe_test.go`, 샘플 apptest): 쿠키 있는 POST 에 Origin 다른 호스트·`null`·`Sec-Fetch-Site: cross-site`·`same-site` 모두 403 봉투, Origin 없는 `text/plain`·form 본문 415, 경로 404 응답에도 CSP·nosniff·no-store, 경로 변수 형식·넘침 400. 5xx 로그의 PG 원인은 SQLSTATE·제약·표 이름만 싣는다(`dbx/pg/pg.go:293-310`, 코드 확인).
- 렉서·파서(코드 읽기 + 기존 공격 시험 통과): 주석·문자열·접두 리터럴·연산자 덩어리·비 ASCII·제어 문자를 허용 목록으로 다룬다. 이번 감사에서 쿼리 문법 자체의 우회는 찾지 못했다 — 찾은 격리 결함은 모두 문법 밖(마이그레이션 선언·이름 면제·Go 코드 경로·시험 범위)이다.

## 종합 판정

### ① 공개 API 를 동결해도 되는가 — **아니오(조건부)**
지금 동결하면 고치기 비싼 것이 셋이다: (a) 소유자 값을 세션에서만 얻게 하는 타입(O-03) — `Session.UserInt64() int64`·`UserID string` 을 동결하면 불투명 소유자 타입은 호환을 깨야 들어온다. (b) 내부 협력 패키지가 공개 경로에 있다(O-07) — 동결 뒤 옮기면 깨짐. (c) `ownership.yaml` 의 값 문법(`none`·`shared-read`·`ByCredential` 이름 규약)이 사유·모양 없이 굳는다(O-02·O-12). 아래 "동결 전에 반드시 고칠 것"을 처리하면 나머지 표면(dbx·page·errs·clock·route/me·public·routetest.Suite)은 동결해도 될 만큼 작고 일관적이다.

### ② 4원칙별 평가
- **① 단순·명료·보안**: 런타임 기본값(헤더·CSRF·기한·세션·에러 봉투)은 실행 확인에서 단단하다. 약점은 경계 밖: 기본 `APP_ENV=dev`(O-06, fail-open), 이름만으로 소유 증명을 면제하는 두 표지(O-01·O-02), 마이그레이션 선언으로 들어오는 의미 변화(O-04·O-05·O-08). 쿼리 문법 허용 목록 자체는 이번에 뚫지 못했다.
- **② AI 속도·완성도**: 오류 메시지 대부분이 고칠 방향을 준다(실제 작업에서 `required` on int64, `limit` 직접 선언, 경로-폴더 불일치 모두 메시지만으로 고침). 단계 번호 어긋남(O-10)과 하위 자원 절차 부재(O-09)가 시행착오를 만든다.
- **③ 유지보수·확장성**: 공개 표면 골든(apisurface)·VERSIONING 이 있다. 그러나 "공개지만 쓰지 말 것" 패키지가 많고 그 근거가 틀렸다(O-07). 로그인 라우트·Raw 핸들러 등 구현 전 기능이 auth 표면을 다시 바꿀 가능성이 크다.
- **④ 프로젝트 간 일관성(최우선)**: 표준 CRUD 는 거의 한 모양으로 닫혔다(파일·이름·트랜잭션 선택·응답 타입을 check 가 강제). 열린 곳: 하위 자원 명명(O-09, 세 모양 모두 통과), 읽기 2개의 Read/TxWith 선택(README 가 기계 판정 불가로 남김), 소유 컬럼 타입 폭(O-04), 그리고 결정적으로 "소유자 값은 세션에서"가 문서 한 문장에만 있다(O-03).

### ③ 동결 전에 반드시 고칠 것
1. O-01: Unscoped·ByCredential 함수 값을 model·flow 밖(특히 deps)으로 내보내는 경로 차단, deps 의 함수 타입 필드 금지.
2. O-02: ByCredential 문장 모양을 닫는다(:one, 유일 키 = 인자, 주체 표 한정) 또는 이름 면제 폐지.
3. O-03: 소유자 타입 결정(불투명 타입 + model 시그니처 강제) — 동결 뒤에는 깨짐.
4. O-07: `migrate`·`dbx/spi`·`server`·`applog`·엔진 패키지를 루트 `internal/` 로, `auth` 공개 식별자 축소.
5. O-06: `APP_ENV` 필수화(기본값 변경은 운영 동작 변경이라 동결 전).
6. O-04·O-05·O-08: 소유를 정하는 컬럼의 타입(세션 ID 와 같은 폭)·collation(BINARY)·다른 소유 표를 가리키는 FK(복합 FK 또는 INSERT…SELECT 증명)를 마이그레이션 검사에 넣는다.
7. O-11: 표준 시험 묶음이 실제로 도는지 확인(최소 AST 위치 검사 + 메서드 값 Skip 금지).
- 동결과 무관하게 고쳐도 되는 것: O-09·O-10·O-12(사유 필수는 ownership.yaml 문법이라 가능하면 동결 전).

### ④ 확인하지 못한 것
- MySQL 전부(접속 금지 지시): difftest 의 MySQL 하위 시험, `TestCorpus`·`TestOracleSensitivity`(MySQL 을 먼저 요구해 PG·SQLite 부분도 못 돌림), O-04·O-05 의 MySQL 쪽 동작(O-04 의 `int` 소유 컬럼 통과는 검사기 탐침으로만 확인), MySQL 오류 메시지의 값 노출.
- 장시간 퍼저(`FuzzSoundness -fuzztime`)·`RandomDiff` 장시간 실행, 변이 시험(`docs/stageF/mutate-db.sh`), 종단 간 `docs/stageE/e2e.sh`, 샘플 `engines/matrix.sh`.
- migrate 의 잠금·체크섬·순서, dbx 재시도·실패 문장 추적은 코어 시험 통과로만 확인했고 독립 탐침은 하지 않았다.
- O-11 의 `return`·호출되지 않는 함수 형태는 코드 읽기로만(실행은 SkipNow 메서드 값 형태).
- 로그인·Raw·admin·webhooks·worker 는 구현 전이라 감사 대상 밖.
- 동시 감사자(fable) 보고서는 읽지 않았다(독립성 유지).

## 개수
Critical 2(O-01·O-02) · Major 9(O-03·O-04·O-05·O-06·O-07·O-08·O-09·O-11·O-12) · Minor 1(O-10). 모두 실행 재현 있음(추측 항목 0).
