**종합 판정: 조건부 확정 — 구조(폴더·호출 방향·대상 헬퍼, PostgreSQL 한정 `DB[Q]`)는 확정해도 되지만, 공개 API 동결(v0.1 태그)과 여러 프로젝트 배포는 Critical 4건과 맨 끝 "공개 API 목록"을 고치기 전에는 불가.**

# malgngo-core P1 독립 감사 (fable, 2026-11-30)

대상: `~/workspace/malgngo-core`(커밋 8fbc587, 태그 없음), `~/workspace/malgngo-sample`. 기준: `go-ai-first/DESIGN.md`.
방법: 전 소스 정독 + 스크래치 사본(`…/scratchpad/audit/`)에서 실행. 원본 두 저장소와 DESIGN.md 는 수정하지 않았다. DB 는 `malgngo_test` 만 사용했다.
기준선(직접 실행): core·sample `go test -race -count=1 ./...` 전부 통과, `go vet`·`gofmt -l` 깨끗, `t.Skip` 0건.
표기: **[실행]** = 스크래치에서 탐침 테스트·변이로 직접 본 결과, **[정독]** = 코드로만 확인, **미확인** = 확인 못 함.

## 0. 핵심 원칙 4개 대비 판정

| # | 원칙 | 판정 | 핵심 근거 |
|---|---|---|---|
| ① | 단순·명료·보안 | **부분 충족** | 업무 코드가 보는 표면(`me.Router`·`Handler`·`errs`·`dbx.Tx`)은 작고 읽기 쉽다. 그러나 보안 조립이 프로젝트 `main` 에 있어 끌 수 있고(C4), 검증 태그 `min` 이 0 을 통과시키며(C3), 12장 기본값의 절반이 없다(M4). |
| ② | AI 의 속도·완성도·효율 | **부분 충족** | 엔드포인트 1개 = 손 파일 4개·약 37줄(archive 실물: `archive.go` 19줄 + `routes.go` 1줄 + model 13줄 + SQL 4줄), 등록 오류 문구가 고칠 방향을 말한다 [실행]. 그러나 "새 테이블" 절차 문서가 없고, 코어에 README·사용 안내가 없으며, 잘못 만든 것이 검사기를 그냥 통과하는 경로가 여럿이다(M1·M2). |
| ③ | 유지보수·확장성 | **미충족** | 공개 시그니처가 pgx 타입에 묶여 있고(C1), 라우터 메서드에 옵션 자리가 없어 admin·감사·본문 상한 상향을 넣으면 호환이 깨진다(C2). 버전 태그·호환 정책 문서가 없다. |
| ④ | 프로젝트 간 일관성(최우선) | **부분 충족** | 폴더↔URL, 정책 인자, 태그, 에러 봉투, 쿼리 이름 접두어는 기계가 고정한다. 그러나 `main` 조립·테스트 하네스·목록 파라미터·이름 어휘·상태 코드·에러 생성 방식·트랜잭션 경계가 문서 규칙이거나 자유다(6절). 샘플을 복사하지 않으면 프로젝트마다 달라진다. |

③이 미충족이고 ④가 최우선이므로 지금 그대로 퍼뜨리는 것은 권하지 않는다. PostgreSQL 범위에서 반증된 구조 가정은 없다.

## 1. Critical

**C1. [dbx/dbx.go:21-25, 35, 82, 87 · auth/auth.go:39 · migrate/migrate.go:82, 146 · server/server.go:32] 공개 시그니처가 pgx 에 묶여 있고, 실행기 감싸기는 `database/sql` 로 옮겨지지 않는다.**
- 근거 [정독]: `dbx.DBTX` 는 `pgconn.CommandTag`·`pgx.Rows`·`pgx.Row` 를 쓰고, `dbx.Connect` 는 `*pgxpool.Pool` 을 반환하며, `DB.Pool()`, `auth.NewManager(pool *pgxpool.Pool…)`, `migrate.Up/Version(…pool *pgxpool.Pool…)`, `server.Options.Pool` 이 모두 pgx 구체 타입이다. 프로젝트 `main`·테스트가 이 전부를 직접 부른다(`malgngo-sample/cmd/sample/main.go:66-124`).
- 근거 [실행]: sqlc v1.31.1 로 `engine: sqlite` 를 생성해 보니 `DBTX.QueryRowContext(...) *sql.Row` 이고 생성 코드는 `row.Scan(...)` 을 부른다. `*sql.Row` 는 구체 타입이라 감쌀 수 없으므로 `Scan` 의 `sql.ErrNoRows` 를 `errs.NotFound` 로 바꿀 자리가 없다. 즉 DESIGN 10장의 "`model` 은 트랜잭션 안에서도 `errors.Is(err, errs.NotFound)`" 는 MySQL·SQLite 에서 현재 방식으로 성립하지 않는다(15장 가정 1 의 `database/sql` 쪽은 **반증에 가깝다**; 실DB 실행은 미확인).
- 권고: ① 엔진 중립 패키지 `dbx`(`DB[Q]`·`Tx[Q]`·`Page` 없음)와 엔진 패키지 `dbx/pg`(`pg.Open(cfg) → *dbx.DB[Q]`, `pg.DBTX`)로 지금 나눈다. ② `auth`·`migrate`·`server` 는 풀 대신 코어 내부 인터페이스(엔진 패키지가 구현)를 받는다. ③ `Pool()` 을 공개 API 에서 뺀다. ④ `database/sql` 엔진의 NotFound 판별 방식(예: `dbx.IsNotFound`, 또는 sqlc `:one` 을 감싸는 얇은 생성 후처리)을 설계 문서에 정하고 SQLite 로 먼저 시험한다.

**C2. [route/me/me.go:47-51, route/public/public.go:46-60, route/route.go:36-48, 102-113] 라우터 메서드에 라우트별 옵션 자리가 없다.**
- 근거 [정독]: `r.GET[Req,Resp](path, h)` / `(path, h, p Policy)` 가 전부다. DESIGN 이 요구하는 라우트별 본문 상한 상향(12장), `admin.Audited()`, 속도 제한, 다운로드·업로드 기한 상향, 비생성 POST 의 200 을 넣을 인자가 없다. Go 는 인자를 호환되게 추가할 수 없으므로 모든 프로젝트의 `routes.go` 가 깨진다. `RouteInfo.Policy` 는 `"login"|"open"` 문자열이라 `admin.Roles(...)` 를 담지 못해 역할×경로 매트릭스 생성에 쓸 수 없다. 엔진 `route.Handle` 의 `authn func(*http.Request)(S,string,error)` 는 webhooks(원문 본문 서명 검증)와 admin(결과와 무관한 감사 = 응답 후 훅)을 수용하지 못한다.
- 근거 [실행]: POST 는 응답이 있으면 항상 201(`route.go:137-144`), 구현자 보고서도 "수단 없음"으로 인정.
- 권고: 동결 전에 ① 마지막 인자를 `...route.Option`(정책은 계속 필수 위치 인자, 옵션만 가변)으로 넣거나 `r.POST(path, h).Body(5<<20).Status(200)` 같은 반환값 체인을 정한다. ② `RouteInfo.Policy` 를 구조체(`Kind`, `Roles []string`, `Audited`)로 바꾼다. ③ `route.Handle`·`Spec`·`Registry.Fail` 을 `route/internal/engine` 으로 내린다(`route/me`·`route/public` 은 `route/internal` 을 import 할 수 있다). 엔진 훅은 `before(req)`·`after(result)` 형태로 admin·webhooks 를 먼저 원형으로 붙여 본 뒤 동결한다.

**C3. [route/decode.go:342-353] 검증 규칙이 0 값에서 건너뛰어 `min`·`len`·`oneof`·`email`·`uuid` 가 빈 값·0 을 통과시킨다.**
- 근거 [실행]: `N int validate:"min=1"` 에 `{"n":0}` → **201**, `S string validate:"min=3"` 에 `""` → 통과, 쿼리 `n=0`(min=1) → 200, 포인터 `p=0`(min=5) → 통과. `n=-1` 은 400. 같은 타입의 OpenAPI 에는 `minimum: 1` 이 나가므로 계약과 실행이 다르다(`openapi.go:246-252`). 수량·금액 하한에 `min=1` 을 쓰는 순간 모든 프로젝트에 같은 구멍이 생긴다.
- 원인: `if zero { continue }` — "선택 항목은 비어도 된다"와 "0 은 값이다"를 구분하지 않는다.
- 권고: 숫자·불리언은 0 값도 검증한다. "없어도 됨"은 포인터(nil)로만 표현한다. 문자열의 빈 값 정책(`min` 이 `""` 를 거부하는지)을 한 줄로 문서에 박고 표 기반 테스트를 추가한다. 동결 뒤에는 의미 변경이 곧 호환 파괴다.

**C4. [route/route.go:85-93 · server/server.go:27-34, 51-53 · config/config.go:141-146 · malgngo-sample/cmd/sample/main.go:112-124] "프로젝트가 끌 수 없는" 보안 기본값이 프로젝트 조립 코드에 달려 있다.**
- 근거 [정독]: `Registry.Handler()` 는 공개 `http.Handler` 다. `server.New` 를 거치지 않고 서빙하면 CSRF·보안 헤더·세션·접근 로그가 전부 빠진다. `server.Options.Auth == nil` 은 조용히 허용되고(전부 401 이 되어 닫히긴 한다), `Schemas` 를 비우면 스키마 버전 검사가 없다. 요청 기한은 `route.Config.RequestTimeout` 인데 샘플은 `cfg.RequestTimeout` 을 넘기지 않아 `APP_REQUEST_TIMEOUT` 이 **효과가 없다**(`internal/api/routes.go:24-28`). `ForbiddenPkgs` 를 빼면 응답 타입 검사도 꺼진다.
- 근거 [실행]: `APP_READ_TIMEOUT=0s`, `APP_WRITE_TIMEOUT=-5s`, `APP_REQUEST_TIMEOUT=999h` 로 `LoadServer` → 오류 0건(`APP_ENV=prod`). 서버 타임아웃이 꺼진 채 기동한다(12장 "타임아웃 필수" 위반).
- 권고: 코어가 조립을 소유한다. 예: `app.Run(ctx, app.Spec{Register, Migrations, NewQueries})` 하나가 설정 로드→DB→스키마 범위→라우트→서버를 묶고, `Registry.Handler()` 는 비공개(테스트용은 `routetest`)로 한다. 타임아웃은 `> 0` 과 `RequestTimeout < WriteTimeout` 을 검증한다.

## 2. Major

**M1. [route/typecheck.go:43-50] 응답 타입 검사가 두 방식으로 우회된다.** [실행]
- `type row = fake.Row; type Resp struct{ row; X int }` → 등록 오류 없음, 응답 본문 `{"ID":77,"x":1}`. 비공개 임베딩 필드를 `IsExported()` 로 건너뛰지만 `encoding/json` 은 그 필드를 내보낸다.
- `type Resp fake.Row`(변환) → 등록 통과, `{"ID":88}`. reflect 로는 원래 못 잡는다.
- `func`·`chan` 필드는 등록 통과 후 런타임 500.
- 권고: 임베딩 필드는 공개 여부와 무관하게 훑는다. 변환 우회는 `check` 의 `go/types` 검사(api 의 타입 선언·변환식에서 sqlc 타입을 기반으로 삼는 것 금지)로 막는다. 응답 타입의 모든 필드에 `json` 태그를 요구하면(등록 시) sqlc 구조체(태그 없음)는 자동으로 걸린다. `func`·`chan`·`complex` 는 등록 시 거부.

**M2. [check/ownership.go:164, 180-189 · check/queries.go:60 · check/imports.go:97-123, 202-207] 검사기가 통과시키는 위반.** [실행]
- 소유권 WHERE: `WHERE id=$1 OR user_id=$2`, `(user_id=$2 OR true) AND id=$1`, `AND NOT (user_id=$2)`, 서브쿼리 안에만 있는 `o.user_id=$2`, `DELETE … WHERE id=$1 OR user_id=$2` → 모두 위반 0. `via`·`shared-read` 는 검사 없음, `Unscoped` 전파·`ByCredential` 한정 미구현.
- 쓰기 대상: `UPDATE orders o SET …`(AS 없는 별칭), `UPDATE ONLY orders SET …` 을 `memos.sql` 에 넣어도 위반 0. 반대로 `core_score` 컬럼은 `core_` 접근으로 오탐, `public."orders"` 는 테이블 이름을 `public.` 으로 잘못 읽는다.
- import 방향: `worker→adapters`, `flow→net/http`, `flow→sqlc`, `adapters→model`, `api→pgx`, `api→net/http`, `api→bcrypt` 모두 위반 0(표의 api·model 행 일부만 구현).
- `os.Getenv`: `import o "os"`·`syscall.Getenv`·`os.ExpandEnv` 미검출. 공개 `config.Getenv` 자체가 합법 우회로다.
- 권고: 소유 조건은 "WHERE 최상위 AND 항"이어야 통과하도록 파서(pg_query_go 등, 미확인)나 최소한 `or`·`not` 존재 시 실패로 바꾼다. import·env 는 `go/types` 기반으로 옮긴다(`sqlcuse.go` 가 이미 그 방식이다). 미구현 행은 `check.Run` 이 "미구현" 경고로 출력해 통과로 오해되지 않게 한다.

**M3. 에러 정규화·봉투의 빈틈.**
- [dbx/dbx.go:173-174] `23502`(NOT NULL)·`23514`·`22P02` 등을 `errs.Invalid`(400)로 바꾼다. 대부분 서버 버그인데 400 으로 나가고, `route.go:307` 이 5xx 만 기록하므로 **로그에 남지 않는다** [실행: kind=invalid]. → 500 + 로그로 두고, 사용자 입력 탓임을 아는 곳(model)에서만 Invalid 로 바꾼다.
- [route/route.go:287-297] `context.DeadlineExceeded`·`Canceled` → 500 `internal` [실행]. 요청 기한 초과와 클라이언트 끊김이 서버 오류로 집계된다. → 503/504 와 499 상당(로그 레벨 info)로 구분.
- [errs/errs.go:10] `Kind` 가 열린 문자열 타입이라 `errs.Kind("teapot")` 을 만들 수 있다. 결과는 `kindStatus` 조회 0 → `WriteHeader(0)` 패닉 → 복구 → 500 [실행: 500]. → `Kind` 를 비공개 필드 구조체나 정수로 닫는다.
- [errs/errs.go:53-56, 75-85] `Wrap(Unavailable,…, NotFound에러)` 는 `errors.Is` 가 NotFound·Unavailable 둘 다 참, `KindOf` 는 Unavailable [실행]. model 분기와 HTTP 상태가 어긋날 수 있다. → 종류 있는 에러를 다시 Wrap 하면 안쪽 종류를 가리도록 `Is` 를 고치거나 금지한다.
- [auth/auth.go:138-142] 세션 조회 DB 오류의 503 은 원인을 `ReqInfo.Err` 에 싣지 않아 접근 로그가 `level=INFO status=503` 한 줄뿐이다 [실행]. 또 미들웨어가 mux 앞에 있어 **쿠키가 붙은 `/healthz` 가 DB 장애 시 503** 이다 [실행] (13장 "healthz 는 프로세스 생존" 위반).
- [route/route.go:89] 메서드 불일치·OPTIONS 가 405 가 아니라 404 [실행]. `Handler()` 를 두 번 부르면 패닉 [실행].
- [route/route.go:171-174] 패닉 복구가 스택을 남기지 않고 `http.ErrAbortHandler` 도 삼킨다 [실행].

**M4. DESIGN 12장 보안 기본값 대비 빠진 것** (구현자가 "미구현"으로 적은 것 포함 — 확정 판단에는 포함해야 한다).

| 12장 항목 | 실제 |
|---|---|
| 직원·사용자 세션 분리 | `core_sessions.kind` 컬럼만 있고 코드가 쓰지 않는다(`auth.go:68`). 쿠키 이름 하나. |
| 로그인 시 ID 재발급·폐기 | `Issue` 는 새 ID 를 주지만 기존 세션을 폐기하지 않는다. `Login(ctx, w, …)` 은 `Raw` 핸들러가 없어 **어떤 라우트에서도 부를 수 없다**. 로그아웃(쿠키 삭제) 헬퍼 없음. 만료 세션 청소 없음(접근 시에만 삭제). |
| 비밀번호 해시·시도 제한·속도 제한 | 없음 |
| CORS | `config.Server.CORSOrigins` 필드만 있고 로드·미들웨어가 없다. preflight → 405 [실행]. (닫힌 쪽이라 구멍은 아니다) |
| 클라이언트 IP(신뢰 프록시) | 없음 |
| 로그 마스킹 | `log` 패키지에 마스킹 없음. 5xx 는 `err.Error()` 전문을 기록한다(`log.go:83`). |
| 타임아웃 필수 | 0·음수 허용(C4). `StatementTimeout` 은 프로젝트가 넘겨야 켜진다(`dbx.go:43`). |
| 본문 상한 라우트별 상향 | 수단 없음(C2) |
| 감사·웹훅·외부 호출·업로드 | 없음(범위 밖 선언) |

확인된 양호 항목 [실행·정독]: 쿠키 `HttpOnly`·`Secure`·`SameSite=Lax`·`__Host-` 접두어, 세션 ID 32바이트 난수 + SHA-256 해시 저장(PK 조회라 비교 타이밍 문제 없음), 유휴·절대 만료, DB 오류 시 fail-closed, 코어 SQL 전부 파라미터 바인딩(인젝션 경로 없음; `dbxtest` 의 `CREATE SCHEMA` 문자열 조립은 난수 hex 뿐), `CrossOriginProtection` 이 전 경로에 적용(`Origin` 만 다른 POST 도 403), 500 응답에 내부 문구 없음, `X-Request-ID` 는 서버 발급(수신 헤더 무시), 접속 문자열 파싱 오류 비노출.

**M5. [config/config.go:15-22] `Secret` 이 비공개 필드에 담기면 그대로 출력된다.** [실행] `struct{ Pub, priv Secret }` 를 `%+v` 로 찍으면 `{Pub:*** priv:PRIVSECRET}`. `string(s)` 변환으로 `Reveal` 없이 꺼낼 수도 있다. → `type Secret struct{ v *string }` 처럼 fmt 가 값을 따라가지 못하는 모양으로 바꾸고(포인터는 주소만 찍힌다), 이중 키(`Current`, `Previous`)를 같은 타입에 미리 넣는다. 동결 뒤에는 `Secret("x")` 변환을 쓰는 코드가 깨진다.

**M6. [dbx/page.go] 페이지·커서.**
- `Page[T]` 가 `dbx` 에 있어 `api` 가 `dbx` 를 import 한다(5장 표 위반, 검사기가 허용하도록 고쳐 둠 `imports.go:106`). api 가 `dbx.DB`·`Tx` 를 볼 수 있게 된다. → `Page`·`PageLimit`·커서를 엔진 중립 패키지(`page` 또는 `route`)로 옮긴다. 타입 이동은 전 프로젝트 파괴이므로 지금 해야 한다.
- `NewPage(rows, 0, …)` → `index out of range [-1]` 패닉 [실행].
- `NewPage` 의 `keyOf func(T) any` 와 `DecodeCursor[K]` 의 `K` 가 컴파일로 묶이지 않는다. → `NewPage[T, K]`.
- 커서 변조 [실행]: 깨진 값·타입 불일치는 `errs.Invalid`(400). 모르는 필드는 허용. 서명은 없지만 조회가 소유 조건을 갖는 한 위치만 바뀐다(설계상 수용 가능, 문서에 "커서는 신뢰하지 않는 입력" 한 줄 필요).

**M7. [route/me/me.go:21-25] `UserInt64()` 는 해석 실패 시 0 을 돌려준다.** [실행] `"abc"`→0, `"+5"`→5, `"007"`→7. "0 은 어떤 소유자도 아니다"는 프로젝트 데이터에 대한 가정이다. → 인증 단계에서 실패(401)시키거나, 프로젝트가 ID 타입을 한 번 선언하는 제네릭/설정으로 바꾼다. `me.Session`·`public.Session`·`auth.Session` 세 타입 중복도 함께 정리한다.

**M8. [dbx/dbx.go:107-143] 트랜잭션.**
- 양호 [실행]: 에러·패닉 시 롤백, 콜백이 에러를 삼키고 nil 반환 → `commit unexpectedly resulted in rollback` 에러로 드러남(조용한 성공 아님), 취소된 ctx 로 커밋 실패 시 행 없음, 실험 후 풀 `acquired=0`(누수 없음), 종료된 Tx 의 `Q()` 재사용 → `tx is closed`, 재시도 4회(초기 1 + 3)·약 0.1초 후 `Conflict`.
- 문제: ① 중첩 `db.Tx` 는 별도 연결로 **바깥이 실패해도 안쪽이 커밋된다** [실행]. 14장 "트랜잭션은 공개 메서드에서만" 검사가 없다. ② 격리 수준을 지정할 수 없다(직렬화가 필요한 흐름 미지원; 메서드 추가로 해결 가능). ③ `:copyfrom`·`:batch*` 를 쓰면 sqlc `DBTX` 에 `CopyFrom`·`SendBatch` 가 생겨 [실행: 생성물 확인] `dbx.DBTX` 로는 `sqlc.New(e)` 가 컴파일되지 않는다(메서드 집합 대조로 추론, 컴파일 미확인). 닫힌 쪽 실패지만 감싸기에 추가하고 `BatchResults` 에러도 정규화해야 한다. ④ `Normalize` 가 연결 오류(08xxx)·`55P03`·ctx 오류를 다루지 않는다.

**M9. [sqlcstd/sqlc.pg.yaml] 표준 sqlc 설정의 미결.** [실행] 같은 설정으로 `numeric` → `pgtype.Numeric`(pgtype 누출), `jsonb` → `[]byte`, `text[]` → `[]string`. `numeric` 금지(9장)를 `check` 가 마이그레이션에서 잡지 않는다.

**M10. JSON 본문 해석.** [실행] 대소문자 다른 키(`{"N":5}`) 수용, 중복 키는 마지막 값, `Content-Type: application/jsonx` 통과(`HasPrefix`), 같은 `json` 이름 두 필드는 등록 통과 후 모든 요청이 `unknown_field` 400. 모르는 필드 판별이 에러 문자열 접두어(`"json: unknown field "`)에 의존한다(`decode.go:185`; `encoding/json/v2` 전환 시 문구 변화 여부 미확인). map 값 안의 구조체는 태그 검사·검증을 하지 않는다(모르는 태그 `bogus` 등록 통과).

**M11. [route/route.go:116, me.go:44] `runtime.Caller(Skip:3)` 폴더 검사.** 래퍼가 한 겹 늘면 틀린 위치를 본다(닫힌 쪽 실패, 다만 메시지가 원인을 말하지 않음). `reflect.StructOf`(`decode.go:94`)는 등록 시 1회라 메모리 문제는 없고, 요청 타입 자체의 `UnmarshalJSON` 은 무시된다.

## 3. 테스트 품질 (변이 시험)

스크래치 사본에서 코드를 한 곳씩 망가뜨리고 core 해당 패키지 + sample 전체 테스트를 돌렸다.

변이 42건 중 **검출 20건, 생존 22건** [실행].

| 영역 | 생존(테스트가 못 잡음) | 검출 |
|---|---|---|
| dbx | 재시도 대상에서 `40P01` 제거 / 재시도 횟수 한도 제거 / 모든 에러 재시도 / `Normalize` 의 Invalid·57014 매핑 제거 / `PageLimit` 상한 제거 | 롤백 제거(테스트가 멈춤 — 약 7분 뒤 수동 중단, 실패 문구 없음) / `ReadTx` 읽기 전용 해제 |
| server | HSTS·CSP·Referrer 헤더 제거 / 서버 타임아웃 4종 제거 / `Run` 의 스키마 검사 무시 | 스키마 Max 검사 제거 / CSRF 제거 |
| auth | `RevokeUser` 가 전 사용자 세션 삭제 / 세션 ID 4바이트 | 해시 미저장 / 쿠키 Path·MaxAge / `__Host-` / fail-open |
| route | 요청 기한 제거 / 에러 `no-store` 제거 / 폴더 검사의 경로 마디·대상 대조 제거 / `uuid`·`len` 무력화 / 중첩 구조체 검증 제거 / 5xx 원인 미기록 | POST 201 / 본문 없는 라우트의 본문 / 뒤따르는 데이터 / `Open()` 검사 / me 인증 / 구조체 필드 재귀 |
| log·config·migrate | 접근 로그 상태 항상 200 / 에러 미기록 / `Secret` 의 `LogValue`·`MarshalText` 누출 / advisory lock 제거 / 버전 중복 허용 | prod 쿠키 검사 / 기본 문구 |
| check | — | 소유권 WHERE 검사 제거 |

주의할 점: `min` 무력화, 응답 타입의 슬라이스·맵 재귀 제거, public 익명 세션 변이는 **core 테스트는 통과하고 sample 테스트만** 잡았다. 코어가 자기 계약을 자기 테스트로 지키지 못한다는 뜻이다. `TestRegistrationViolations` 의 "슬라이스·맵·제네릭 안" 사례는 타입 이름 문자열 대조(`typecheck.go:27-31`)로 먼저 걸려 재귀 경로를 시험하지 않는다.

그 밖에 비어 있는 영역 [정독]: `server.Run`(종료 순서), 진짜 직렬화 충돌·교착, `log`·`clock`(테스트 파일 없음), 마이그레이션 동시 실행, 0 값 의미. 테스트에 죽은 코드가 있다(`_ = pgx.ErrNoRows` dbx_test.go:165, `_ = io.Discard` route_test.go:362). `TestConcurrentTx` 는 서로 다른 키 40건 삽입이라 경합을 만들지 않는다.

## 4. 설계 부합표 (DESIGN 4~14장)

| 장 | 규칙 | 실제 | 판정 |
|---|---|---|---|
| 4 | 폴더 구조 | `internal/api/routes.go` 추가(문서에 없음, 타당) | 문서 개정 필요 |
| 5 | import 표 전체 | api·model 행 일부만(M2). api→dbx 허용 | 어긋남 |
| 5 | `http.Client` 직접 사용 금지 | 검사 없음 | 미구현 |
| 6 | 대상 4종 | me·public 만 | 미구현 |
| 6 | 정책 필수 위치 인자, 컴파일/기동 실패 | 기동 실패로 구현 [실행] | 부합 |
| 6 | `Handle`·`HandleFunc` 는 헬퍼 파일에서만 | 검사 없음. `route.Handle` 이 공개라 프로젝트가 직접 부를 수 있음 | 어긋남 |
| 6 | 헬퍼 공통 처리(감사·속도 제한·CSRF·헤더) | CSRF·헤더는 `server` 에 있고 헬퍼가 아님(C4), 감사·속도 제한 없음 | 부분 |
| 6 | 입력 태그 혼용 | 필드당 정확히 하나로 강화 | 부합(문서 개정) |
| 6 | 상태 코드 | 비생성 POST 수단 없음, 413·415 추가 | 부분 |
| 6 | 검증 태그 닫힌 목록 | 목록은 닫힘, 의미 결함(C3) | 부분 |
| 6 | 모르는 필드 거부 | 본문만. 쿼리 모르는 키는 무시 [실행] | 부분 |
| 6 | 응답 타입 검사 | 우회 2종(M1) | 부분 |
| 6 | Raw·Download·Upload | 없음 | 미구현 |
| 6 | 에러 8종 + 봉투 | 구현, 빈틈(M3) | 부분 |
| 6 | OpenAPI 자동 생성·커밋 일치 | 구현, 결정적 [실행]. 일치 검사는 샘플 테스트에만 있음 | 부합 |
| 6 | 목록 커서 하나, limit 상한 필수 | 상한은 프로젝트가 `validate` 로 써야 함(강제 없음) | 부분 |
| 8 | 공개 메서드 = 트랜잭션 경계 | 검사 없음, 중첩 가능(M8) | 문서 규칙뿐 |
| 8 | `tx.Audit`·`tx.Event` | 없음(구조체라 메서드 추가는 호환) | 미구현 |
| 9 | 표준 sqlc 3벌 | pg 1벌, `numeric` 누출(M9) | 부분 |
| 9 | 마이그레이션 두 줄·버전 범위 기동 | 구현 [실행], 범위는 프로젝트가 넘김 | 부분 |
| 9 | 소유권 4규칙 | 1 구현, 2 우회 가능, 3 미구현, 4 는 샘플 테스트 | 부분 |
| 10 | 코어 테이블 6종 | `core_sessions` 만 | 미구현 |
| 10 | "내 세션 목록·폐기" 코어 책임 | `Revoke(id)` 에 소유자 조건 없음, 목록 없음 | 미구현 |
| 12 | 보안 기본값 | M4 표 | 부분 |
| 13 | 설정 일괄 검증·prod 안전 검사 | 쿠키만 검사. 타임아웃·CORS 미검증(C4) | 부분 |
| 13 | 요청 로그 한 줄 | 구현. `/healthz`·404 는 route·target 빈 값 | 부합 |
| 13 | 종료 순서(worker·DB 닫기) | HTTP 종료만 | 부분 |
| 14 | 검사기 12행 | 구현 5(부분 포함): import 일부·쿼리 파일·소유권 일부·설정(getenv)·응답 타입. 나머지 미구현 | 부분 |

## 5. 원칙별 상세

**① 단순·명료·보안.** 업무 코드가 쓰는 표면은 작다: 샘플 api·model 이 참조하는 코어 식별자는 약 15개(`me.Router`·`Handler`·`Session`, `public.*`, `route.NoContent`, `errs.NotFound`, `dbx.Tx`·`Page`·`PageLimit`·`NewPage`·`DecodeCursor`, `clock.Clock`). 반면 `main`·테스트 하네스는 7개 패키지 20여 개 식별자를 직접 조립한다(샘플 `main.go` 126줄, `api_test.go:47-64`). 잘못 쓰기 쉬운 곳: `min` 의 0 값(C3), `UserInt64`(M7), `ForbiddenPkgs` 누락, `RequestTimeout` 미배선, `Secret`(M5). 안전한 쪽 기본값은 `CookieSecure=true`, 모르는 필드 거부, fail-closed 로 잘 잡혀 있다.

**② AI 의 속도·완성도.** 강점: 등록 오류가 한국어로 원인과 고칠 방향을 준다(예: "응답용 타입을 api 에 따로 정의하고 toX 로 복사하세요", "경로 변수 {id} 에 대응하는 path 태그 필드가 요청 타입에 없습니다") [실행]. 자동 404·401 테스트가 새 라우트를 수정 없이 덮는다. 약점: ① 코어에 README·패키지 사용 예가 없어 AI 는 샘플 복사에 의존한다. ② 샘플 CLAUDE.md 의 절차는 엔드포인트 한 줄뿐이고 **새 테이블**(마이그레이션 → `ownership.yaml` → `model.go` 필드 → `ownedFixtures` → `validBodies`) 절차가 없다. ③ 잡히는 시점이 늦거나 없다: 소유 조건 누락(OR)·응답 우회·`min=1` 은 어디서도 안 잡힌다. ④ 판단 지점(상태 코드, `sqlc.arg(now)::timestamptz`, 소프트 삭제 조건)이 구현자 보고서에도 미해결로 남아 있다.

**③ 유지보수·확장성.** C1·C2 가 핵심이다. 그 밖에: `Tx[Q]` 는 비공개 필드 구조체라 `Audit`·`Event` 추가가 호환된다(양호). `jobs`·`adapters` 는 새 패키지라 영향 없음. `check` 가 `x/tools` 를, `route` 가 `kin-openapi` 를 끌고 와 서버 바이너리 모듈 그래프에 들어간다 — `check` 는 별도 모듈(`malgngo-core/check` 자체 go.mod)로 떼면 코어 런타임 의존성이 pgx + kin-openapi 로 줄어든다. 버전 정책(태그·CHANGELOG·폐기 절차)과 `go.work` 없는 배포 시험이 없다(구현자도 미확인으로 적음).

**④ 프로젝트 간 일관성.** 6절 참조.

## 6. 일관성 정적 분석 — 고정된 것과 자유가 남은 것

분류: **A** 검사기·타입·헬퍼가 강제 / **B** 문서(DESIGN·CLAUDE.md) 규칙뿐 / **C** 규칙 없음(자유).

| 지점 | 분류 | 근거 |
|---|---|---|
| URL 접두어·대상 | A | 헬퍼가 붙임 |
| 폴더 ↔ 경로 첫 마디 | A | `checkLayout` [실행] |
| 정책 인자 | A | me 내장, `public.Open()` |
| 요청 필드 태그(정확히 하나) | A | `buildPlan` |
| 검증 태그 어휘 | A | 닫힌 목록(조합·의미는 C) |
| 에러 봉투 모양 | A | `writeError` |
| 성공 상태 코드 | A(선택 불가) | 메서드로 결정. 비생성 POST 는 표현 불가 |
| 응답에 sqlc·any 금지 | A(우회 있음) | M1 |
| 쿼리 파일 = 테이블, 쿼리 이름 접두어 | A | `QueryFile` |
| 쿼리 이름의 동사 부분(`Get`/`Find`/`ByID`…) | C | 접두어만 검사 |
| sqlc 설정 | A | `SqlcConfig` |
| ownership 선언 완전성 | A | `OwnershipComplete` |
| `shared-read`·`via` 의 의미 | C | 서식만 있고 검사 없음 |
| api 의 sqlc 호출 금지 | A | `SqlcUsage` |
| model 의 드라이버·외부 패키지 금지 | A | `ImportDirection` |
| worker·flow·adapters 방향 | B | 검사 없음 |
| 동작 파일 이름(`<동작>.go`), 핸들러 생성자 이름 | B | 샘플 관례. `del`(예약어 회피) 같은 예외가 이미 있음 |
| 요청 타입 이름(`XxxRequest`), 빈 요청 타입 | C | 샘플 관례뿐 |
| `types.go` 분리 기준, `toX` | B | DESIGN 6장 문장 |
| 응답 필드 이름 표기(snake_case), 시간 형식 | C | 검사 없음 |
| `Routes(r, d)` 시그니처, `api/routes.go` `Register` | C | 샘플에만 있음(DESIGN 4장에 없음) |
| `main` 조립, 하위 명령 이름 | C | 샘플 126줄 복사 |
| model 메서드 이름·인자 순서(ctx, 소유자…) | B | "관례"로만 적힘 |
| 공개 메서드 = Tx 경계, Tx/ReadTx 선택 | B | 검사 없음 |
| `:execrows` 0행 → NotFound | B | 샘플에 같은 5줄이 3번 반복 |
| 에러 생성 방식 | C | `errs.NotFound`(값) / `New` / `Newf` / `Wrap` / `InvalidFields` 다섯 가지 |
| 에러 문구 언어·문체 | C | |
| 목록 파라미터 이름·기본값·상한 | C | `limit`·`cursor` 는 프로젝트가 선언, 기본 20·상한 100 은 샘플 값 |
| 커서 키 모양 | C | `any` |
| 사용자 ID 변환 | C | `UserInt64()` 또는 `UserID` |
| PUT vs PATCH, 하위 동작 경로(`/archive`) | C | |
| 소프트 삭제 조건, 시각 캐스트 | C | 구현자 보고서의 "판단 지점" |
| 테스트 배치·하네스·자동 생성 테스트 | C | 샘플 `api_test.go` 479줄 복사 |
| OpenAPI 커밋 일치 검사 | C | 샘플 테스트에만 |
| 게이트 명령(Makefile 등) | C | 없음 |

**강제하거나 한 줄로 못 박을 가치가 큰 상위 10개**

1. **조립을 코어로**: `app.Run(app.Spec{...})` + 표준 하위 명령(`serve`·`migrate up`·`openapi`·`check`). `main.go` 가 10줄 안팎이 되고 C4 도 함께 풀린다.
2. **표준 테스트 묶음을 코어로**: `routetest.Suite(reg, fixtures)` 가 401 전수·남의 객체 404·공개 라우트 스냅샷·OpenAPI 커밋 일치·응답 스키마 대조를 돌린다. 프로젝트는 픽스처만 쓴다.
3. **목록 요청을 코어 타입으로**: `page.Query`(limit·cursor, 기본값·상한을 코어 상수)와 `page.New[T,K]`. 요청 타입에 `limit` 을 직접 선언하지 못하게 등록 시 검사.
4. **이름 어휘를 닫는다**: 쿼리 `<Table>(Insert|Get|List|Update|Delete|<동사>)…`, 동작 파일명 = 핸들러 생성자명, 요청 타입 `<동작>Request`. `check` 가 AST 로 대조.
5. **상태 코드 규칙 한 줄 + 옵션**: "POST 는 201, 생성이 아니면 `route.Status(200)`". PUT/PATCH 선택 기준도 한 줄("전체 교체가 아니면 PATCH" 등 택일).
6. **에러 생성 방식 하나로**: model 은 `errs.NotFound` 같은 값 또는 `errs.Invalid.Field(name, rule)` 만. `New`·`Newf` 의 자유 문구를 줄이고 문구는 코어 기본값.
7. **`:execrows` 0행 헬퍼**: `dbx.One(n, err)`(0행이면 NotFound). 반복 5줄이 1줄이 되고 누락이 사라진다.
8. **model 시그니처 검사**: 첫 인자 `ctx`, 소유 테이블 메서드의 둘째 인자 소유자 ID, `any`·`map` 금지, `db.Tx` 호출은 공개 메서드 본문에서만(중첩 금지).
9. **응답 타입 규칙 검사(등록 시)**: 모든 필드에 `json` 태그 필수 + snake_case. M1 우회도 같이 막힌다.
10. **쿼리 함정 린트**: `deleted_at` 컬럼이 있는 테이블의 SELECT·UPDATE 는 `deleted_at is null` 또는 이름에 `WithDeleted`; 시각 인자는 `::timestamptz` 캐스트.

추가로 사용자 ID 타입을 프로젝트당 한 번 선언하게 하면(M7) `UserInt64()`/`UserID` 갈림도 없어진다.

## 7. Minor / 품질 참고

- **문서·위생**: 코어에 README·LICENSE·CHANGELOG·태그·예제(`Example…`) 없음 [실행: `ls`]. 사내 비공개 전제라도 "가져다 쓰는 법"은 패키지 문서 수준으로 필요하다. godoc 누락: `route.NewRegistry`, `server.Server`·`New`, `me.Router`·`NewRouter`, `clock.Clock`·`NewFake`, `config.Loader` 메서드들. 패키지 주석은 모든 패키지에 있다(양호).
- **이름**: 패키지 `log` 가 표준 라이브러리와 겹쳐 사용처가 모두 `corelog` 별칭을 쓴다. 모듈 경로가 개인 계정(`github.com/hopegiver/…`)이다 — 태그 전에 정한다.
- **Go 관용구**: `dbx.itoa`(60-72줄)는 `strconv.FormatInt` 로 충분. `openapi.go:154-158` 의 `nullable` 은 계산 후 버려진다. `route.Rules`·`Rule` 은 같은 패키지 안에서만 쓰는데 공개돼 있고 `route.WriteError` 는 사용처가 없다 [실행: grep]. `Config.SkipLayoutCheck` 는 "코어 자체 테스트 전용"인데 공개 필드다. `Registry.Routes()` 는 잠금 없이 읽는다.
- **주석 규율**: 대체로 "이유가 필요한 곳"에만 있다(양호). 최대 파일은 `decode.go` 424줄로 해석·검증이 섞여 있다(`validate.go` 분리 권장). `me`·`public` 의 `add`+5개 메서드가 거의 같아 대상이 4개가 되면 4벌이 된다.
- **표준 라이브러리 활용**: `http.ServeMux` 패턴, `CrossOriginProtection`, `slog`, `errors.Join`, `MaxBytesReader` 를 쓴다(양호). 미들웨어 체인·라우트 그룹이 없는 점은 의도된 단순화로 보이나 라우트별 옵션 부재(C2)는 통상적인 Go 웹 기반보다 부족하다(개별 프로젝트와의 대조는 **미확인**).
- **의존성**: 직접 의존 pgx v5.13.0, kin-openapi v0.153.0, check 용 `x/tools`. `govulncheck` 는 실행하지 않았다(**미확인**).
- **기타**: `HEAD` 는 GET 핸들러로 처리된다 [실행]. 마이그레이션은 낮은 번호의 뒤늦은 파일을 그대로 적용하고, `CREATE INDEX CONCURRENTLY` 처럼 트랜잭션 밖이어야 하는 문장을 표현할 수 없다. `migrate.Up` 의 롤백은 취소된 ctx 를 그대로 쓴다(`migrate.go:129`). `readyz` 는 인증 없이 호출마다 DB 질의 3회.

## 8. 확정 전에 반드시 바꿔야 할 공개 API 목록

| # | 현재 | 바꿀 방향 | 근거 |
|---|---|---|---|
| 1 | `dbx.DBTX`, `dbx.Connect → *pgxpool.Pool`, `dbx.New(pool, newQ)`, `DB.Pool()`, `dbx.Normalize`·`Retryable` | 엔진 중립 `dbx` + `dbx/pg`. 풀 비노출 | C1 |
| 2 | `auth.NewManager(*pgxpool.Pool…)`, `migrate.Up/Version(…*pgxpool.Pool…)`, `server.Options.Pool` | 코어 내부 인터페이스 또는 `app.Run` 뒤로 | C1·C4 |
| 3 | `me.Router.GET(path, h)` 등 10개 메서드 | 라우트별 옵션 자리 확보 | C2 |
| 4 | `route.Handle`, `route.Spec`, `Registry.Fail`, `route.Rules`·`Rule`, `route.WriteError`, `Config.SkipLayoutCheck` | `route/internal` 로 내림 | C2·7절 |
| 5 | `RouteInfo.Policy string`, `RouteInfo.Req/Resp reflect.Type` | 정책 구조체. 테스트·검사기가 쓰는 필드만 공개 | C2 |
| 6 | `Registry.Handler()` 공개, `route.Config.ForbiddenPkgs`·`RequestTimeout` 수동 배선 | 코어 조립(`app`)이 소유 | C4 |
| 7 | `validate` 의 0 값 의미 | 동결 전 의미 확정 + 표 테스트 | C3 |
| 8 | `dbx.Page`·`PageLimit`·`NewPage(…func(T) any)`·`EncodeCursor(any)` | 중립 패키지로 이동, `NewPage[T,K]`, limit ≤ 0 방어 | M6 |
| 9 | `errs.Kind`(열린 string), `errs.Error` 의 공개 필드 4개, 생성자 5종 | 닫힌 종류, 불변 값, 생성 방식 축소. 413·415 같은 전송 계층 상태를 `errs` 밖 어디에 둘지 결정 | M3·6절 |
| 10 | `config.Secret`(string 기반), `config.Getenv` 공개 | 불투명 구조체 + 이중 키. `Getenv` 는 `dbxtest` 전용 내부로 | M5·M2 |
| 11 | `me.Session.UserInt64()`, 세션 타입 3벌, `auth.Session`·`Config`·`Issue(ctx, userID)` | ID 변환 방식 확정, 직원/사용자 종류를 시그니처에 반영 | M7·M4 |
| 12 | `server.Options`·`Range`, `config.Server` | `app` 뒤로 숨기거나 타임아웃 검증 포함해 재정의 | C4 |
| 13 | 패키지 이름 `log`, 모듈 경로, `check` 의 모듈 분리 여부 | 태그 전에 확정 | 7절 |
| 14 | `check` 의 공개 함수 15여 개(`ImportDirection`·`QueryFile`·`ParseStmts`·`Writes`…) | 공개는 `check.Run`·`Options`·`Violation` 만 | 표면 최소화 |

권고 순서: (1) C3·M1·M3 결함 수정 → (2) #1~#6·#8 패키지 경계 재배치 → (3) admin·webhooks·SQLite 를 원형으로 붙여 #1·#3·#5 의 모양 검증 → (4) 6절 상위 1~3 → (5) v0.1 태그와 호환 정책 문서, 재감사 1회.
