# Go 웹 서버 설계 (확정 — 구현 시험 중)

**상태**: 대표가 방향을 확정했고, 실제 저장소(`malgngo-core`, `malgngo-sample`)를 이 문서대로 만들어 시험한다. 코어는 로컬 태그 v0.1.4(관리자 포함) 이후로 관리자(직원 계정·등급)·감사 해시 체인·감사 조회·직원 2차 인증·작업 큐·파일 업로드·다운로드·대량 내보내기·메일·`aws` 모듈·관측·서비스 키·웹훅까지 구현돼 있고, 원격 공개 전이다(모듈 경로·공개 방식은 미정, 16장). 본문은 "지금 코드에서 참인 것"을 적고, 아직 만들지 않은 것은 **(구현 전)**으로 표시해 16장에 모은다. 시험에서 문서가 틀렸음이 드러나면 이 문서를 고치고 변경 사유를 시험 보고서에 남긴다. knowledge·스킬은 코어 시험이 안정된 뒤 개정한다(코어 v0.1.1 이후 사용자 승인으로 개정 착수).

여러 프로젝트에서 AI가 **같은 일을 같은 자리에, 같은 방식으로** 하도록 만드는 Go 웹 서버 표준이다. 대표와 논의한 결정과 독립 감사(`docs/evaluation/audit-go-design-v2-fable-20261130.md`, `audit-go-design-v2-opus-20261130.md`, `audit-malgngo-core-fable-20261130.md`, `audit-malgngo-core-opus-20261130.md`)의 지적을 한곳에 모았다. 이 문서가 확정되기 전에는 knowledge·스킬·다른 문서를 고치지 않는다. 같은 폴더의 00~10 문서와 어긋나는 곳은 이 문서가 기준이며, 확정 후 한 번에 정합시킨다.

**근거 수준**: 이 구조 전체를 그대로 쓴 사내 저장소는 없다. 부분 선례만 있고(k-campus의 OpenAPI·정책 매트릭스·결제 흐름, malgn-go의 보안 기본), 설계 전체가 `(제안)`이다. 뼈대 프로젝트 시험으로 확정하며, **현재까지 확인된 것은 PostgreSQL 17.10·SQLite(modernc) 실DB에서 같은 `model`·`api` 코드가 통과한다는 것이다**(15장). 구현되지 않은 항목은 16장에 모았다. `(미확인)`은 실행으로 확인하지 못한 사실이다. k-campus와 malgn-go는 **참고만 하며** 이 표준에 맞추려고 고치지 않는다.

## 1. 목적과 범위
- 목적: AI가 개발·테스트·유지보수를 같은 형태로 반복하게 한다. 판단 지점을 줄이고 규칙은 검사기가 강제한다.
- 대상: Go 웹 백엔드. 지원 엔진은 **PostgreSQL, SQLite** 둘이고 **같은 구조**를 쓴다(MySQL은 범위 밖이다. 16장). 엔진 차이는 `db/`(쿼리·마이그레이션·sqlc 설정), 코어의 엔진 구현(`internal/engine/{pg,sqlite}`과 공용 뼈대), 코어의 `core_` 테이블 SQL에만 모이고, `model` 이상은 엔진을 모른다(엔진 **타입**을 코드에 쓰지 않는다는 뜻이다. sqlc 생성물 자체는 엔진 드라이버를 import한다). 운영 중인 프로젝트의 DB 교체는 목표가 아니다. 엔진별 시험을 통과하기 전에는 그 엔진의 지원을 선언하지 않는다(15장). 두 엔진은 같은 `model`·`api` 코드로 시험을 통과했다.
- 제외(후속): 프런트(Nuxt) 내부 구조(생성된 `openapi.json`으로만 연결), 멀티테넌트(18장).

## 2. 원칙
1. **실제 항목 중심.** 위치와 이름은 테이블·엔드포인트·외부 업체 같은 실제 항목에서 나온다. 추상 계층(service·manager·utils)을 두지 않는다.
2. **AI 일관성이 기준이다.** 같은 일에 같은 자리가 정해져 있어야 한다. 판단 지점이 적을수록 좋고, 테스트 용이성은 그다음이다.
3. **인프라는 중앙에서 기계가 강제하고, 우회할 표면은 공개하지 않는다.** 인증·정책·트랜잭션·에러·검증은 공유 모듈이 맡고, 업무 코드는 구체적으로 쓴다. 프로젝트가 정책·검사를 건너뛸 수 있는 함수(엔진, 핸들러 조립, 원시 SQL 실행기, 개별 검사기)는 코어 밖에서 컴파일되지 않으며, 프로젝트가 import하는 식별자는 적을수록 좋다.
4. **규칙은 AI에게 부탁하지 않고 검사기에 둔다.** 위반하면 컴파일·기동·테스트가 실패하고 메시지가 고칠 방향을 알려 준다.

**판정 기준** — 구조·규칙·검사기가 놓이는 자리를 정할 때, 후보가 갈리면 다음 네 가지로 판정한다. ① 단순·명료·보안: 더 단순하고 읽기 쉬우며 안전한 쪽. ② AI의 속도·완성도·효율: AI가 더 빨리, 더 빠짐없이, 더 적은 시도로 맞게 만드는 쪽. ③ 유지보수·확장성: 나중에 고치거나 엔진·대상을 늘릴 때 호환을 덜 깨는 쪽. ④ 프로젝트 간 일관성(**최우선**): 어느 프로젝트에서 누가 만들어도 같은 모양이 되는 쪽. 기준은 "AI가 매번 판단해야 하는 지점을 줄이는가"이고, 판단 지점이 남으면 문서·타입·검사기 중 하나로 닫는다.

## 3. 저장소 구성
- **`malgngo-core`** (공유 모듈, 버전 태그로 관리): 이 문서의 `platform` 전체. 테넌트 없음. 프로젝트는 import해서 쓰고 **고치지 않는다**. 없는 기능은 모듈에 추가한다. 패키지는 세 부류다(10장). 검사기 `check`와 AWS 호출용 `aws`만 자체 `go.mod`와 태그를 가진 **별도 모듈**이다.
  - **프로젝트가 import하는 공개 패키지**: `app`(조립 진입점·`Spec`)·`route`(`route/me`·`route/public`·`route/admin`·`route/service`·`route/webhooks`)·`jobs`(작업 처리기 등록)·`page`·`errs`·`dbx`·`clock`·`config`(프로젝트 자신의 설정·시크릿: `Loader`·`Secret`·`Keys`. 서버 설정 `APP_*`은 프로젝트가 읽거나 바꾸지 않는다)·`obs`(컨텍스트 로거 `obs.Logger`)·`adapters`·`mail`(외부 HTTP·메일 발송기, 어댑터 층 전용). 이것이 동결 대상의 전부이고(골든 `internal/apisurface`) 나머지는 Go의 `internal/` 규칙으로 프로젝트가 import할 수 없다(컴파일 오류, `check`도 거부). `dbx`의 공개 식별자는 `DB[Q]`·`Tx[Q]`(`Q`·`Audit`·`Event`·`Enqueue`·`RemoveFile`·`Export`)·`TxOptions`·`Isolation`·`AuditEntry`·`Event`·`Job`·`IsNotFound`·`IsConflict`뿐이다(재시도는 `DB`가 알아서 하고 식별자는 10장). 세션은 `me.Session`·`public.Session`·`admin.Session`·`service.Session` 별칭으로만 보고 사용자 ID 종류는 `app.UserInt64`·`app.UserString`이다.
  - **별도 모듈 `aws`**: `aws`·`aws/ses`·`aws/kms`·`aws/s3`(시험 전용 `aws/awstest`). 외부 의존성 0이고 SDK 없이 SigV4를 직접 서명하며 네트워크는 코어 `adapters.Client`로만 간다(SDK를 쓰면 의존성·자체 HTTP 클라이언트·인스턴스 메타데이터 자격 증명 체인이 `adapters` 보호를 돌아간다). 루트 `go.work`에 포함되고 공개 표면 골든은 `aws/internal/surface`, 태그 규칙은 `aws/vX.Y.Z`(제안, `docs/VERSIONING.md`). 표준 sqlc 설정은 샘플의 복사본이다(원본은 `internal/sqlcstd`).
  - **검사기**: `check`(별도 모듈, `Run`·`Options`·`Violation`·`Format`·`Errors`). 프로젝트 코드가 아니라 개발·CI 도구다.
  - **시험 전용**: `app/apptest`(`New`·`WithClock`, 앱의 `Account`·`Staff`·`Audit`·`ServiceKey`·`Webhook`·`RunJobs`)·`route/routetest`(`Run`·`Suite`·`NewClient`, 클라이언트의 `Admin`·`Service`)·`dbx/dbxtest`(`New`, 감사 줄 읽기 `Audit`·`AuditRow`)·`adapters/adapterstest`·`mail/mailtest`. 운영 코드(비시험 파일)에서 import하면 검사 실패다.
  - **코어 내부**(프로젝트가 import하지 않는다): 모듈 루트 `internal/` 아래 `auth`(세션 관리)·`accounts`(사용자·직원 계정)·`passwd`·`ratelimit`·`audit`·`keyring`·`totp`·`svckey`·`hooks`·`hookout`·`jobq`·`jobrun`·`files`·`filemeta`·`csvsafe`·`metrics`·`trace`·`netguard`·`coresql`·`applog`·`migrate`·`server`·`spi`(엔진 SPI)·`sqlcstd`·`engine/{pg,sqlite}`(엔진)·`engine/{retry,stdsql,stmtguard,txscope,enginetest,zonefixture}`(엔진 공용 뼈대·적합성 시험)·`wire`·`engineof`·`reqpath`·`dbval`·`sqltext`·`dsnparam`·`apisurface`·`srvcfg`(서버 설정)·`cfgwire`·`apidoc`·`testdb`(코어 시험의 격리 DB), 그리고 `route/internal/engine`, `route/internal/authroutes`(코어 소유 라우트), `app/internal/assemble`, `check/internal/checks`. 모듈 루트 `internal/`은 같은 경로 접두어의 `check` 모듈과 시험 보조 패키지도 쓸 수 있어서 코어 안 어느 디렉터리의 협력 패키지든 옮길 수 있다. 공개 표면의 골든(`internal/apisurface`)이 공개 패키지의 식별자 목록을 고정한다.
- **프로젝트 저장소**: `api`, `model`, `flow`, `adapters`, `db`, `worker`, `deps`, `cmd`만 가진다.
- 첫 구현 범위는 `malgngo-core` 하나다(참조 프로젝트 `malgngo-sample`로 시험한다). **규칙·절차·이름·어휘 문서(코어 가이드)는 코어의 `docs/guide/` 한 곳에만 있고**, 정답 코드는 읽기 전용 참조 프로젝트 `malgngo-sample`에 있다. 새 프로젝트는 `docs/guide/new-project.sh`가 참조 프로젝트를 복사해 이름을 바꾸고 예제 도메인을 걷어 내므로 프로젝트에는 예제 코드도 가이드 사본도 남지 않고, 프로젝트의 CLAUDE.md는 짧은 틀이다(가이드를 읽는다). 가이드가 가리키는 정답 코드 경로는 참조 프로젝트의 시험(`guide_test.go`)이 확인한다.

## 4. 프로젝트 폴더 구조
```
server/
  cmd/<실행파일>/main.go          app.Main 호출 한 줄 (Spec·sqlc.New·deps.New·api.Register를 넘김)
  internal/
    api/
      spec.go                      앱 선언 Spec 한 곳 (사용자 ID 종류 등; main·시험·OpenAPI 생성이 공유)
      routes.go                    Register(reg, d): 자원별 Routes 호출 한 곳 (main·시험·OpenAPI 생성이 공유)
      <대상>/<자원>/               HTTP 전용: routes.go + types.go(공유 응답 타입·변환) + <동작>.go
        대상 = admin | me | public | service | webhooks
    model/                         테이블 규칙·업무 흐름·DB 접근 형태(Read·Write·Tx): model.go + <table>.go
    flow/<흐름>.go                 외부 호출이 낀 순서 (model + adapters를 엮음)
    adapters/<업체>/               업체 클라이언트 (코어의 틀로만 만듦)
    deps/deps.go                   Deps{Model, Flow} 묶음 — 핸들러·worker가 받는 의존성
    db/
      queries/<table>.sql          직접 작성 (테이블마다 하나)
      sqlc/                        sqlc 생성물만, 패키지 이름 sqlc — 수정 금지
      migrations/                  NNNN_이름.up.sql + embed.go
      ownership.yaml               테이블별 소유 선언
    worker/<작업>/                 백그라운드 작업: 폴더 이름 = 작업 종류(소문자·숫자), Jobs(r jobs.Router, d)를 api.Register가 부름
  config/  deploy/
```
- `main.go`는 10~20줄이다. 조립(설정 로드, DB 엔진 열기, 스키마 범위 확인, 라우트 등록, 기동)은 코어의 `app`이 소유하고, 프로젝트는 선언(`Spec`)과 생성자(`sqlc.New`, `deps.New`)와 등록 함수(`api.Register`)만 넘긴다. 새 프로젝트에서 처음 손대는 조립 파일은 `main`·`spec`·`routes` 셋이다.
- 같은 이름이 세 곳에 이어진다: `db/queries/orders.sql` ↔ `model/orders.go` ↔ `api/me/orders/`.
- URL에 하이픈이 있으면 Go 패키지 이름은 하이픈을 지운다(`exam-attempts` → `examattempts`). 같은 이름의 패키지(`api/me/orders`·`api/admin/orders`)를 `api/routes.go`에서 쓸 때는 `<대상><자원>` 별칭을 쓴다(`meorders`).

## 5. 호출 방향과 import 규칙
```
api, worker ──▶ flow ──▶ model ──▶ sqlc
   │            └───────▶ adapters
   └───────────────────▶ model          (외부 호출이 없는 요청)
```
| 대상 | 허용 | 금지 |
|---|---|---|
| `api` | `model`, `flow`, `platform/route`(+ **자기 대상의** `route/<대상>`만: `api/admin`이 `route/me`를 쓰는 식으로 직원·사용자 세션을 섞지 않는다)·`errs`·`page`·`obs`, `deps`, `sqlc` **타입 자리** | `sqlc` 호출(함수·메서드·패키지 변수·상수, 타입 `Queries`·`DBTX`), 코어의 `internal/` 패키지, `dbx` 전체, DB 드라이버(`pgx`·`database/sql` 등), `adapters`, `api`끼리, 시험 전용 패키지 |
| `worker` | `model`, `flow`, `platform`, `deps`, `sqlc` 타입 자리 | `sqlc` 호출, `adapters`, `api`, 시험 전용 패키지 |
| `flow` | `model`, `adapters`, `platform/errs·clock·obs` | `net/http`, `sqlc`, `api` |
| `adapters` | `platform/adapters`(코어의 보호된 클라이언트)·`mail`(메일 발송기)·`aws`(별도 모듈)·`errs`·`clock`·`config`·`obs`, 외부 모듈, `net/http`는 요청 값을 만드는 데만(클라이언트는 코어가 만든 것으로만) | `model`, `sqlc`, `api` |
| `model` | `sqlc`, `platform/errs·dbx·clock·page·obs` | `net/http`, `api`, `flow`, `adapters`, 코어의 `internal/` 패키지, `pgx`·`pgtype`, `database/sql` 및 모든 DB 드라이버, 시험 전용 패키지 |
| `api` 루트(`routes.go`·`spec.go`) | `api`의 자원 패키지, `worker`(작업 등록), `deps`, `db`, `platform/route`·`app`·`config`·`jobs` | `model`, `sqlc` |
| `deps` | `model`, `flow`, `platform/clock·dbx·errs·page·config·obs` | `api`, `adapters`, `sqlc` |
| `cmd`와 표에 없는 층 | `adapters`를 뺀 프로젝트 층, 코어(시험 전용·내부 패키지 제외), 외부 모듈 | `adapters`, DB 드라이버 |
| `platform` | — | 프로젝트 코드 |

- 외부 호출(결제·메일·저장소·LLM 등)은 **항상** `flow`에서만 한다. `api`와 `worker`는 `adapters`를 직접 import하지 못하므로 "DB 콜백(`Read`·`Write`·`Tx`) 안 외부 호출"과 "핸들러 여기저기에 흩어진 외부 호출"이 구조로 막힌다.
- `http.Client` 타입이 나오는 모든 자리(리터럴·변수·필드·매개변수)와 `http.DefaultClient`·`http.Get`·`Transport`, 그리고 `net.Dial*`·`net.Dialer`·`tls.Dial*`·`net/smtp`·`net/rpc`·`httputil.ReverseProxy`는 프로젝트 전체에서 금지다(`http-usage`·`net-usage`). 클라이언트는 코어 `adapters.New`가 돌려주는 불투명 `*adapters.Client`(`Do`·`JSON`)로만 만든다(10장). 메일은 코어 `mail` 발송기(`net/smtp`는 코어 안에서만 쓰고 연결은 코어의 연결 시점 IP 검사를 거친다), AWS는 별도 모듈 `aws`(네트워크는 `adapters.Client`)로만 부른다. 코어 `adapters`·`mail`·`aws`(외부 연결 코어 패키지)는 `internal/adapters/<업체>`만 import하고, 그 값은 `flow` 밖에서 쓰지 못한다(import 없이 `flow`의 공개 필드로 닿는 길과 `flow`가 `model`에 어댑터를 넘기는 길도 `adapters-layer`가 막는다).
- `api`가 응답 타입에서 sqlc enum 상수가 필요하면 문자열로 변환해 응답 타입에 담는다(sqlc 상수·enum 메서드 직접 사용 금지).
- 표는 **허용 목록**이다. 제한 층(`api`·`api` 루트·`worker`·`flow`·`model`·`deps`)은 표에 없는 프로젝트 층(`internal/util` 같은 `other`)과 외부 패키지를 import하면 위반이고, 필요한 외부 모듈은 검사 옵션 `AllowExternal`에 등록한다. `api`·`model`이 기타 층이나 외부 패키지를 거쳐 DB 드라이버에 닿는 전이 경로도 위반이다. 어느 층도 코어의 `internal/` 패키지를 import하지 못한다(컴파일 오류이고 `import-direction`도 거부, 하위 모듈의 `aws/internal/sigv4`처럼 경로 중간의 `/internal/`도 같다). DB 드라이버는 `sqlc` 생성물만 import한다. `Unscoped` 참조를 이름 없이 만들 수 있는 `reflect`·`text/template`·`html/template`·`plugin`은 `sqlc` 생성물을 뺀 모든 층에서 import 금지다(9장 소유권 규칙 3). 검사기가 강제하고, 구현 현황은 14장.

## 6. api
**대상 5종** (인증 정책이 곧 대상이다)
| 대상 | 인증 | 비고 |
|---|---|---|
| `admin` | 직원 세션(코어 표 `core_staff`, 세션 kind `staff`·쿠키 `staff_sid`) + 코어 고정 등급 | 모든 쓰기 요청과 `Audited` 옵션을 지정한 조회는 감사 기록 자동. `app.Spec.Admin`(직원 로그인 ID 종류) 선언 필수, 직원 관리는 코어 라우트 `/api/v1/admin/{auth,staff}…` |
| `me` | 로그인 + 본인 소유 | 로그인이 필요한 사용자 기능은 모두 여기 |
| `public` | 로그인 불필요 | 로그인·가입(`public/auth`) 포함 |
| `service` | 서비스 키(`Authorization: Bearer` 하나) + 범위 `<자원>:read\|write` | 장비·에이전트·외부 시스템의 기계 인증. 키 관리는 직원 콘솔이라 `Spec.Admin` 필수 |
| `webhooks` | 외부 서명 검증 | 원문 본문 제공, 배달 ID 멱등(같은 트랜잭션) |

- URL: `/api/v1/<대상>/<자원>/…`. 폴더는 `api/<대상>/<자원>/`으로 **기계적으로 1:1**이다. 하위 자원(경로 아래의 테이블)은 부모 폴더에 두고 이름은 아래 이름 어휘의 한 모양이다.
- `dev` 전용 경로는 `//go:build dev` 파일에 두고, 운영 빌드에 없음은 기동 때 검사한다: 운영 프로필은 `-tags dev`로 만든 실행 파일을 거부한다(13장). `healthz`·`readyz`는 `/api` 밖이고 세션 미들웨어 밖이다.
- 핸들러가 받는 세션 타입은 `me.Session`·`public.Session`이다(같은 코어 내부 세션 타입의 별칭이라 프로젝트는 세션 패키지를 import하지 않는다. `LoggedIn()`·`UserInt64()`·`UserID`를 가진다). `admin.Session`은 직원 세션, `service.Session`은 키 주체(`KeyID`)의 별칭이다.

**라우트 등록** — 대상별 헬퍼로만 가능하다. **정책은 필수 위치 인자**이고, **옵션은 마지막 가변 인자 `...route.Option`**이다.
```go
func Routes(r me.Router, d *deps.Deps) {
    r.GET("/orders", list(d))
    r.POST("/orders/{id}/complete", complete(d), route.Status(200))
    r.POST("/orders/{id}/receipt", upload(d), route.MaxBody(5<<20))
}                                       // 헬퍼가 /api/v1/me 접두어를 붙임
// me: 로그인 정책 내장 / public: r.GET(path, h, public.Open(), opts...) 명시 필수
// admin: r.GET(path, h, admin.Min(admin.Operator), opts...) 또는 admin.Only(admin.Auditor)
// service: r.GET(path, h, service.Scopes("memos:read"), opts...) / webhooks: r.POST(path, h, webhooks.Signed("<비밀 이름>", webhooks.HMAC))
```
- **admin 등급은 코어가 고정한다**(프로젝트가 만들거나 이름을 바꾸지 않는다): 서열 `viewer < operator < manager < super`와 서열 밖 `auditor`(감사 기록 조회 전용) 다섯이다. 라우트는 `admin.Min(등급)`(그 등급 이상)이나 `admin.Only(admin.Auditor)`(auditor만, super도 통과하지 못한다)로 선언하고, 선언 없음·`Min(Auditor)`·`Only(서열 등급)`·모르는 이름은 등록과 `check`(`admin-policy`)가 거부한다. 한 직원은 등급 하나이고 등급은 요청마다 조회한다. 프로젝트 루트에 등급×경로 매트릭스 `admin-matrix.txt`(하위 명령 `admin-matrix`)를 커밋하고 표준 시험이 코드와 대조한다.
- **service 범위**: 라우트는 자기 자원의 범위 `<첫 경로 마디>:<read|write>`를 반드시 포함한다(`check` `service-policy`). 키의 범위 어휘는 라우트가 선언한 범위뿐이고 매트릭스는 `service-matrix`(`service-matrix.txt`)다.
- **webhooks 서명**: `webhooks.Signed(비밀 이름, 검증기)` 두 인자가 필수다(`check` `webhook-policy`). 비밀은 설정 `APP_WEBHOOK_<이름>_SECRET`(회전 중 `_PREVIOUS`)이고, OpenAPI 생성이 `deps` 없이 등록을 돌리므로 비밀을 라우트 줄의 이름으로 묶는다. 기본 검증기는 `webhooks.HMAC`(Standard Webhooks)이고, 공급자 형식 검증기는 그 폴더의 `routes.go`에 `Signed` 바로 옆에 둔다(동작 파일은 핸들러 생성자 하나 규칙).
- 옵션은 `route.MaxBody(n)`(본문 상한 올림·내림), `route.Status(code)`(성공 코드 200·201·202), `route.Audited()`(admin GET 전용 열람 감사: 다른 대상·쓰기 라우트에 쓰면 등록 거부), `route.Accept(확장자…)`(업로드 라우트 필수, 허용 확장자)이다. `route.Timeout`은 구현 전이다(16장). 옵션은 코어 밖에서 임의로 만들 수 없다.
- 정책이 없거나 대상과 맞지 않으면 컴파일 또는 기동이 실패한다. 라우트 엔진(`Handle`·`Spec`·`Rules` 등)과 `Registry`에서 `http.Handler`를 꺼내는 공개 API는 **없다**(프로젝트는 등록만 하고, 시험은 `apptest`·`routetest`). 헬퍼가 등록한 패키지 경로가 `api/<대상>/<자원>`과 같은지 등록 시 확인한다. 라우트 경로는 `/`로 시작하는 정규 경로만 등록된다(빈 마디·`.`·`..`·끝 슬래시 금지).
- 헬퍼가 공통으로 처리한다: 접두어, 정책, 요청 해석·검증, 본문 크기 상한, 응답 쓰기와 캐시 금지 헤더, 에러 봉투, 패닉 복구, 요청 기한(컨텍스트 데드라인). CSRF(Go 표준 `http.CrossOriginProtection` 기반)·보안 헤더·세션·서버 전체 요청 기한은 서버 조립이 모든 요청에 건다. 이 기본값(타임아웃·요청 기한·CSRF·보안 헤더·세션·공개 라우트 IP 속도 제한·응답 타입 금지 목록)은 `app`이 무조건 적용하며 프로젝트가 끌 수 없다. 공개 라우트(`/api/v1/public/` 아래 전부)에는 클라이언트 IP 별 속도 제한(기본 1분 300회)이 걸리고, 넘으면 429와 `Retry-After`다. admin의 모든 쓰기와 `Audited` 조회는 라우트 엔진이 자동으로 감사 기록에 남긴다(12장 "감사").

**엔드포인트** — 요청 타입과 함수는 동작 파일에, 여러 엔드포인트가 함께 쓰는 응답 타입과 `toX` 변환은 `types.go`에 둔다.
```go
// create.go
type CreateRequest struct {
    CourseCode string `json:"course_code" validate:"required,max=40"`
}
func create(d *deps.Deps) me.Handler[CreateRequest, Order] {
    return func(ctx context.Context, s me.Session, in CreateRequest) (Order, error) {
        o, err := d.Model.Orders.Create(ctx, s.UserInt64(), in.CourseCode)   // model에는 값만 풀어서 전달
        if err != nil { return Order{}, err }
        return toOrder(o), nil                                              // sqlc 행 → 응답 타입, 보여 줄 필드만 복사
    }
}
```
- **사용자 ID 종류**: 앱이 `app.Spec.UserID`(`app.UserInt64` | `app.UserString`)로 한 번 선언한다(미선언이면 기동 거부). Int64 앱에서 세션 ID가 정수로 해석되지 않으면(부호·공백·선행 0·비숫자) `me`는 핸들러에 닿기 전에 401이다. 핸들러는 정수 앱에서 `s.UserInt64()`, 문자열 앱에서 `s.UserID`를 쓰고, 선언과 다른 쪽을 부르면 패닉(복구되어 500 + 로그)이다. 조용히 0을 돌려주지 않는다.
- **생성자 규칙**: 핸들러 생성자(`list(d)`)는 `d`를 클로저로만 잡고 생성 시점에 `d`의 필드를 읽지 않는다. OpenAPI 생성은 `d == nil`로 등록을 실행한다.
- **이름 어휘**(검사기가 강제): 쿼리 이름은 `<Table>(Insert|Get|List|Update|Delete|<동사>)`이고, 표준 동작의 동의어(`Create`·`Fetch`·`Find`·`Select`·`Read`·`Query`·`Remove`·`Modify`·`Edit`·`Save`·`Add`)로 시작하면 위반이다. 동작 파일 이름 = 핸들러 생성자 이름이다(Go 내장 이름과 겹치는 `delete.go`만 생성자 `del`). 요청 타입은 `<동작>Request`이고 목록은 `type ListRequest = page.Query` 별칭을 쓴다. 동작 파일마다 생성자는 하나이고 그 생성자는 패키지의 `Routes`에서 쓰여야 한다. `model` 메서드 이름(`Create`·`Get`·`List`·`Update`·`Delete` 관례)과 응답 타입 이름은 검사하지 않는다. 다만 `Create`·`Update`의 입력(ctx·소유자·객체 id 제외)이 3개 이상이거나 선택 필드가 있으면 `<Table단수>Input` 구조체 하나로 받는다(`model-input`). **하위 자원은 한 모양이다**: 파일 `<하위자원>_<동작>.go`(하위자원 = 경로의 테이블 마디), 생성자 lowerCamelCase(`commentsList`), 요청 `CommentsListRequest`이고, 하위 자원 없는 동작 파일은 한 단어이며(두 단어 동사 파일 불가), Go 함수·타입 이름에 밑줄을 쓰지 않는다(`naming`). **요청·응답의 필드 이름과 열거 값은 공통 어휘표**(코어 가이드 `docs/guide/glossary.md`: 제목 `title`, 본문 `body`, 마감일 `due_date`, 우선순위 `low|normal|high` 등)의 영어 이름이고, 어휘표에 없는 개념은 영어 사전의 가장 일반적인 단어를 골라 프로젝트의 `docs/glossary.md`(추가분)에 더한다. 집계 응답의 개수 필드는 쿼리 열 이름이자 센 대상의 상태 값·조건 이름 그대로이고(`active`·`overdue`), 상태 조건은 `=`·`IN`만 쓴다. 어휘표의 금지 동의어(`content`·`medium` 등)는 `check`가 거부한다(`vocabulary`). 같은 표를 나타내는 응답 타입이 두 폴더에 있으면(하위 자원이 한 건 동작을 자기 폴더에 둘 때) 같은 이름·같은 필드로 복제하고 어긋나면 위반이다(`response-type`).
- **입력 태그**: 필드마다 `json:"…"`(본문), `path:"id"`(경로), `query:"limit"`(쿼리) 중 **정확히 하나**. 한 요청 타입에 섞어 쓸 수 있고 path·query 필드는 본문으로 받지 않는다. `me`·`admin` 라우트의 객체 ID는 `path`만 허용하고(등록 + `check` `object-id-input`), 예외는 소유 컬럼을 묶은 복합 외래 키가 보장하는 참조를 최상위 본문 필드에 `ref:"<표>"` 태그(`*int64`·`int64`, 여러 개는 `[]int64`)로 받는 것 하나다(9장 소유권 규칙 4). `me` 라우트의 첫 경로 변수 이름은 `{id}`다. path는 문자열·정수·bool 값 타입만이고(실수·포인터 등은 등록 시 거부), query는 그 포인터와 실수도 가능하다. 본문을 받지 않는 라우트에 본문이 오면 400이다.
- **입력 해석**: JSON 키는 대소문자를 구분하고 중복 키·모르는 필드를 거부한다(`webhooks`만 서명 검증 뒤 모르는 필드를 허용해 해석한다). 본문이 있으면 `Content-Type`은 `application/json`(charset은 utf-8만)이어야 하고 `Content-Encoding`이 있으면 415다. 본문은 JSON 객체여야 한다(빈 본문과 최상위 `null`은 `{}`로 본다). 배열 원소와 맵 값의 `null`은 400이다. 요청 타입은 재귀 타입, `any`, func·chan·complex, 비문자열 키 맵, `UnmarshalJSON`·`UnmarshalText` 구현 타입(`time.Time` 제외)을 가질 수 없고(우회·검증 건너뜀 방지), 중첩 구조체의 모든 필드에 json 이름이 있어야 하며, 같은 json 이름(대소문자 무시) 두 필드와 중첩 깊이 8 초과는 등록 시 거부한다. 본문 JSON 깊이 상한은 32다. 깨진 쿼리 문자열, 같은 파라미터 중복, 숫자 자리의 `NaN`·`Inf`는 400이고 모르는 쿼리 키는 무시한다. 문자열(본문·키·쿼리·경로·커서)은 NUL 없는 올바른 UTF-8이어야 하고 시각은 UTC 연도 0001~9999여야 하며 어기면 400이다(저장할 수 없는 값이라 두 엔진이 같게 거부한다).
- **상태 코드 규칙**: GET·PUT·PATCH·DELETE는 200, `route.NoContent` 응답은 204, POST는 201이다. 생성이 아닌 POST가 본문을 돌려주면 `route.Status(200)`이다. 상태 전이 동사 라우트는 200 + 갱신된 객체이고 이미 그 상태면 409다(8장). 헬퍼가 정한다.
- **검증 태그는 닫힌 목록**이다(OpenAPI에서 값 타입 숫자는 `min`이 0을 거부할 때 필수로 나간다): `required`, `min`, `max`, `len`, `oneof`, `email`, `uuid`, `date`(코어가 구현·문서화, 목록 밖은 사용 불가). **비포인터 값은 0·빈 문자열·false도 검증한다.** 생략 가능한 입력은 포인터로만 표현하고(nil은 `required` 외 규칙을 건너뜀), `required`는 문자열·슬라이스·맵·포인터에 쓰며 비포인터 숫자·불리언에는 쓰지 않는다(존재가 필수이면 포인터에 `required`). 원소별 규칙은 없다(원소를 검증하려면 원소를 구조체로 만들고 그 필드에 태그를 단다). 태그와 타입이 맞지 않는 조합(`email`·`date`를 문자열이 아닌 타입에, `min`을 bool에, `min>max`, 숫자 `oneof`에 비숫자 값, 음수 길이)은 등록 시 거부한다. 정수 필드의 `min`·`max`·`len` 값은 크기가 2^53 이하인 정수만 쓴다(JSON·OpenAPI가 정확히 표현하는 범위). 상태에 따른 판단은 `model`이 한다. **문자열 입력은 모두 닫힌다**: 요청의 `string`·`*string`(본문·쿼리, 중첩 구조체 포함)에는 `max`·`len`·`oneof`·`date`·`email`·`uuid` 중 하나가 있어야 한다(`request-field`; 기본값은 긴 글 10000·제목 100·이름 100~200). 문자열에 `min=1`은 쓰지 않는다(빈 문자열은 `required`가 거부하고 `min=1`은 OpenAPI `minLength`로 계약을 가르므로 한 모양은 `required,max=N`이며 `check`가 거부한다). **선택 입력은 한 규칙**이다: DB 열은 NULL 허용, 요청·`model` 입력·응답 모두 포인터(응답은 없으면 `null`)이고, 빈 문자열과 "없음"을 구분해야 하는 필드는 만들지 않는다. `PUT`은 전체 교체이고(생략한 선택 필드는 생성 때와 같은 기본값, 없으면 null) 부분 수정은 `PATCH`가 아니라 동사 라우트다. 열거형은 `text` 열 + 이름 붙은 `CHECK` + 요청 `oneof` + `model` 상수이고 목록은 같다.
- **날짜 입력**: `string` 필드에 `validate:"date"`를 단다. 0001-01-01~9999-12-31의 실제로 있는 `YYYY-MM-DD`만 받고(시각·공백이 붙으면 400) OpenAPI에는 `format: date`로 나간다. 판정은 DB 타입 `clock.Date`와 같은 코드라서, 통과한 값은 `model`이 `clock.Date(s)`로 넘겼을 때 다시 거부되지 않는다(0000년은 PostgreSQL에 없어 둘 다 거부한다).
- **응답 타입 검사(기동 시)**: 반환 타입을 재귀로 훑어(필드·원소·슬라이스·맵·제네릭 인자) `sqlc` 패키지의 타입이 하나라도 있으면 기동 실패다. 모든 공개 응답 필드에 snake_case `json` 태그가 있어야 한다(태그 없는 sqlc 구조체와 그 정의 타입 `type X sqlc.T`가 걸린다). 임베딩(비공개 포함), `MarshalJSON`·`MarshalText` 구현 타입(`time.Time` 제외), `any`·`interface{}`·func·chan·complex·unsafe, 재귀 타입, 같은 json 이름 중복은 금지다. map 키는 문자열이어야 하고, 날짜 DB 타입 `clock.Date`도 응답에 둘 수 없다(`string`으로 복사한다). 코어의 `page.Page[T]`는 허용한다. 금지 패키지 목록의 기본값(표준 sqlc 경로 `/internal/db/sqlc`)은 코어가 고정하고 프로젝트는 추가만 할 수 있다. 태그를 붙인 독립 구조체로 sqlc 행을 복사하는 **변환 우회**(`X(row)`)는 런타임 리플렉션으로 알 수 없어 `check`의 go/types 검사 몫이다(14장).
- **응답 모양**: nil 슬라이스는 `[]`, nil 맵은 `{}`, nil `[]byte`는 `""`로 나가고 nil 포인터만 `null`이다(OpenAPI에도 포인터만 nullable). 라우트 응답에는 항상 `Cache-Control: no-store`와 `Vary: Cookie`가 붙는다.
- **응답 시각**: 응답의 모든 시각은 **표시 시간대**(기본 `Asia/Seoul`, 설정 `APP_TIMEZONE`)로 직렬화하고 명시적 오프셋을 가진 RFC3339(`+09:00`)이다. 표시 시간대가 `UTC`면 `Z`다. 엔진과 서버 OS 시간대와 무관하게 같다. 저장과 `model`이 다루는 값은 UTC 순간값이고, route 응답 인코더가 한 곳에서 바꾼다(엔진이 돌려주는 `time.Time`의 Location은 엔진마다 다르다, 9장 표). 표시 시간대로 RFC3339에 정확히 쓸 수 없는 값(1908년 이전 서울의 초 단위 오프셋 등)은 같은 순간의 UTC 등 다른 오프셋으로 낸다. 어떤 오프셋으로도 쓸 수 없는 순간(연도 0000~9999 밖)만 경계값으로 바꾸고 로그에 남긴다. 업무 로직의 하루 경계는 표시 시간대 기준이다(`clock.StartOfDay`). 코어는 `time/tzdata`를 포함하고, 시간대 이름은 IANA 이름과 대소문자까지 같아야 하며 틀리면 기동을 거부한다.
- **응답 날짜**: 시간대 없는 달력 날짜(DB `date`)는 DB 쪽 타입이 `clock.Date`이고 응답 필드는 `string`(`YYYY-MM-DD`)이다. `toX`에서 `string(row.X)`로 복사한다. `clock.Date` 응답 필드는 등록과 `check`(`response-date`)가 거부하고, DB의 date 컬럼과 같은 이름의 `time.Time` 응답 필드도 `check`가 거부한다(한계는 14장).
- **파일 라우트**: 업로드는 라우터 메서드 `r.Upload(path, h, route.Accept(확장자…), …)`(처리기 타입 `UploadHandler`: 요청 값과 함께 `route.File`을 받는다), 내려받기는 `r.Download(path, h)`(처리기 타입 `DownloadHandler`: `route.FileID`를 돌려준다)이고 `me`·`admin` 라우터에 있다. 본문이 곧 파일이고 파일 이름은 쿼리 `name`이며, 저장·내용 판별·용량 예약·내려받기 헤더는 코어가 한다(7장·12장). 업로드는 하위 자원 생성이라 동작 파일은 `<하위자원>_create.go`(`/memos/{id}/attachments`), 내려받기는 평면 `/<하위자원>/{id}`의 `download.go`이고 `check`가 두 처리기 타입을 핸들러 생성자로 인정한다. OpenAPI에는 `x-malgngo-file: upload|download` 표지가 붙어 커밋된 `openapi.json`이 파일 라우트의 사용처 스냅샷이 된다. 많은 행의 CSV 내보내기는 라우트가 아니라 작업(11장)이다.
- **탈출구**: JSON 틀에 맞지 않는 응답(리다이렉트, 스트림)을 위해 `Raw` 핸들러를 둔다(구현 전, 16장: 사용처가 생길 때 정한다). 로그인·로그아웃은 `Raw`가 아니라 코어가 표준 인증 라우트로 제공한다(12장 "인증"). 정책은 똑같이 필수이고 OpenAPI 설명을 손으로 붙여야 하며, 사용처는 스냅샷으로 검사해 새 사용이 리뷰에서 드러난다. 세션 관리자는 코어 내부 `internal/auth`라 프로젝트가 직접 부르지 않고, 쿠키를 쓸 수 있는 것은 코어 소유 라우트뿐이다(핸들러는 `ResponseWriter`를 받지 않는다).
- **코어 소유 라우트와 예약 자원**: 인증(`/api/v1/{public,me}/auth/…`) 외에 직원 인증·2차 인증·직원 관리(`/api/v1/admin/auth/…`·`/api/v1/admin/staff…`), auditor 전용 감사 조회(`/api/v1/admin/audit/{logs,logs/{id},verify,export}`), 내보내기 상태·파일(`/api/v1/{me,admin}/exports/{id}[/file]`), 서비스 키 관리(`/api/v1/admin/service-keys…`), 웹훅 발신 엔드포인트 관리(`/api/v1/admin/webhook-endpoints…`·`/api/v1/admin/webhook-deliveries/{id}/retry`)를 코어가 제공한다. 자원 이름 `auth`·`exports`·`staff`·`service-keys`·`webhook-endpoints`·`webhook-deliveries`는 예약어다.
- **에러**: 함수는 `model`이 돌려준 종류 있는 에러를 그대로 반환한다. 종류는 **닫힌 집합**이다: `NotFound`, `Conflict`, `Invalid`(필드 정보 포함), `Forbidden`, `Unauthenticated`, `RateLimited`, `Unavailable`(외부 장애, 503), `Canceled`(499), `Internal`. 알 수 없는 값은 모두 `Internal`이다. 컨텍스트 기한 초과는 503, 클라이언트 취소는 499(서버 오류로 기록하지 않음)다. 종류 판별은 `errs.KindOf`로 한다. 413 `payload_too_large`, 415 `unsupported_media_type`, 405 `method_not_allowed`는 종류가 아니라 route 엔진이 만드는 전송 계층 HTTP 조건이다(`model`이 만들 수 없다). 헬퍼가 상태 코드와 에러 봉투 `{code, message, details?}`(입력 오류는 `details.fields[]{field,rule,message}`)로 바꾸고, 알 수 없는 에러는 500과 일반 문구만 내보낸다. 정규형이 아닌 요청 경로(`//`·`/./`·`/../`)는 리다이렉트하지 않고 404 봉투다. **모든 5xx(503 포함)는 `details.request_id`를 싣는다.** DB의 NOT NULL·CHECK·길이·형식 위반은 400이 아니라 500 + 로그이고, 입력 탓임을 아는 `model`만 `errs.Invalid`로 바꾼다. CHECK는 입력 검증을 대신하지 않는 마지막 방어다(허용 값은 `oneof`가 먼저 400으로 거른다).
- **OpenAPI는 빌드 때 라우트 표와 요청·응답 타입에서 자동 생성**하고 `openapi.json`을 커밋한다(코어 생성기). 스키마는 실제 응답 모양과 같아야 한다: 포인터만 nullable, 검증 태그는 그 필드에만 적용, 이름이 같고 모양이 다른 타입은 다른 컴포넌트 이름을 받는다. 재생성 결과가 커밋과 같은지는 표준 시험 묶음이 검사한다. 프런트는 이 파일에서 타입을 만든다. 생성은 라우트 등록을 실행하므로 `deps`를 비운 채 등록이 되어야 한다(하위 명령 `openapi`).
- **목록은 커서 방식 하나다**: 요청은 코어 타입 `page.Query`(`limit`·`cursor`, 생략 시 기본 20, 상한 100, 둘 다 코어 상수), 응답은 `page.Page[T]{Items, NextCursor}`다. 커서는 `page.New[T,K]`와 `page.DecodeCursor[K]`로 키 타입이 컴파일로 묶인다. `page`는 의존성이 없어 `api`·`model` 모두 import한다. **커서는 신뢰하지 않는 입력**이라 서버가 만든 모양과 바이트가 같지 않거나 길이(512)를 넘으면 400(`cursor` 필드)이고, 소유·필터 정보를 담지 않으며 순서 키만 담는다. `page.New`는 limit<1이면 패닉이 아니라 Internal 에러를 돌려준다. `limit`이 0이면 기본값이고 100을 넘으면 400이다. 프로젝트는 요청 타입에 `limit`·`cursor`를 따로 선언하지 않는다: 이름이 `limit`·`cursor`(대소문자 무시)인 `query` 필드는 `page.Query`의 것(그대로 또는 임베딩)이 아니면 등록 시 거부한다. 페이지와 무관한 값은 다른 이름을 쓴다. 본문(`json`) 필드의 같은 이름은 제한하지 않는다.

**webhooks 대상** (받기)
```go
func Routes(r webhooks.Router, d *deps.Deps) {
    r.POST("/payments", receive(d), webhooks.Signed("PAY", webhooks.HMAC))   // 비밀 APP_WEBHOOK_PAY_SECRET
}
func receive(d *deps.Deps) webhooks.Handler[PaymentEvent] {
    return func(ctx context.Context, ev webhooks.Event[PaymentEvent]) error {
        return d.Model.Orders.ApplyPaymentUnscoped(ctx, ev.Payload.OrderID, ev.Payload.Type)   // db.Tx 하나
    }
}
```
- 헬퍼가 본문을 상한 안에서 읽고 **해석하기 전에** 서명을 검증하며 배달 ID를 뽑는다(결제사마다 다르므로 검증기가 원문과 함께 돌려준다. ID가 없는 알림은 합성 규칙을 검증기가 정한다). 서명 실패는 사유와 무관하게 같은 401이다.
- **배달 기록은 업무 반영과 같은 트랜잭션에서 코어가 자동으로 한다**: 처리기 안의 쓰기 트랜잭션(`db.Tx`)의 첫 문장으로 `dbx`가 배달 기록(`core_webhook_events`)을 넣는다. 이미 처리된 배달의 재전송은 롤백 후 204로 끝내고 처리기 결과를 반영하지 않는다. 처리 중 실패하면 배달 기록도 함께 롤백되고 **5xx**를 돌려 결제사가 다시 보내게 한다. 처리기 안의 `db.Write`와 둘째 쓰기 트랜잭션은 거부한다(쓰기를 한 `db.Tx`에 모으고 외부 호출은 `tx.Enqueue`로 작업에 넘긴다). 처리기가 쓰기 없이 끝나면 코어가 기록만 남긴다.
- 처리 결과가 중복·무시이면 2xx(204), 실패이면 비2xx다. 받은 알림에는 사용자 소유가 없어 `Unscoped` model 메서드를 부를 수 있다(9장 규칙 3).

**웹훅 보내기**: 앱이 `app.Spec.Events`로 사건 종류를 선언하고 model이 `tx.Event(ctx, dbx.Event{Type, Payload})`로 업무 변경과 같은 트랜잭션에 넣는다(outbox → 코어 작업 `core.webhook_fanout`·`core.webhook_send`). 구독 엔드포인트는 코어 admin 라우트로 관리한다. 전송은 SSRF를 막는다: https·443 고정·공인 주소만, 등록 때와 연결 시점에 다시 검사, 리다이렉트를 따르지 않는다. 배달마다 최대 8번 시도(지수 백오프)하고 엔드포인트의 연속 실패가 10번이면 회로 차단(자동 비활성)이며 배달 기록에 본문은 남기지 않는다.

## 7. flow
층의 import 규칙은 검사기가 강제한다. 코어의 어댑터 틀(`adapters`·`mail`·`aws`)과 작업 틀(`jobs`)은 구현됐다.
- 위치 `flow/<흐름>.go`. **외부 호출이 있으면 항상 `flow`다**(판단 지점 없음). 외부 호출이 없는 요청은 `api → model`로 바로 간다.
- 외부 호출이 낀 흐름의 표준 순서(결제, 업로드 등):
  1. `model`이 중간 상태와 멱등 키를 기록한다(쓰기 호출 1).
  2. `adapters`가 외부를 호출한다(DB 콜백 밖, 멱등 키 전달, 타임아웃 필수).
  3. `model`이 결과를 반영한다(쓰기 호출 2, 멱등). 이 단계는 클라이언트가 끊어도 끝나도록 `context.WithoutCancel`로 실행한다.
  4. 호출 뒤 반영 전에 중단된 건은 `worker`가 중간 상태를 회수한다(대사).
- 같은 순서를 사용자 엔드포인트, 웹훅, 대사 worker가 모두 `flow`로 공유한다. `flow`는 DB를 직접 호출하지 않고 `model` 공개 메서드만 쓴다.
- 업로드는 이 순서의 예외다: 파일 메타데이터는 코어 표(`core_files`)라 **코어가** `pending` 기록 → 저장소 쓰기(해시·내용 판별·소유자 용량 예약) → `ready` 표시를 하고, 처리기는 `ready` 파일 ID를 자기 표의 줄에 저장한다(처리기가 실패하면 코어가 파일을 지운다). 고아 파일(오래된 `pending`, 쓰이지 않는 파일)은 코어 주기 작업 `core.files_gc`가 정리한다. 파일 지우기는 `tx.RemoveFile`이다.
- 메일은 `adapters` 층의 업체 어댑터가 코어 `mail` 발송기로 보낸다(동기·재시도 없음: 일시 장애 `Unavailable`, 영구 실패 `Internal`). 프로젝트가 코어 계정의 로그인 이메일을 읽는 공개 길은 없으므로 사용자에게 보내는 메일은 프로젝트 표에 주소가 있어야 한다.
- 외부 장애는 `errs.Unavailable`로 돌려준다.

## 8. model
- 위치 `model/<table>.go`, 테이블당 파일 하나. 업무 규칙, 읽기→판단→쓰기 흐름, **DB 접근 형태의 선택과 트랜잭션을 모두 소유한다.** 단순 CRUD도 예외 없이 `model`을 거친다.
- 테이블마다 타입 하나, `Model`이 조립한다.
```go
type Orders struct{ db *dbx.DB[*sqlc.Queries] }
type Model struct { Orders Orders; Enrollments Enrollments }     // model.go: 새 테이블이면 필드 추가

// 읽기 쿼리만: Read (BEGIN 없음, 읽기 전용 연결)
func (o Orders) Get(ctx context.Context, userID, id int64) (sqlc.Order, error) {
    var out sqlc.Order
    err := o.db.Read(ctx, func(ctx context.Context, q *sqlc.Queries) error {
        var err error
        out, err = q.OrdersGet(ctx, sqlc.OrdersGetParams{UserID: userID, ID: id})
        if dbx.IsNotFound(err) { return errs.NotFound }
        return err
    })
    return out, err
}

// 쓰기 문장 정확히 1개: Write (자동 커밋)
func (o Orders) Cancel(ctx context.Context, userID, id int64) error {
    return o.db.Write(ctx, func(ctx context.Context, q *sqlc.Queries) error {
        n, err := q.OrdersCancel(ctx, sqlc.OrdersCancelParams{UserID: userID, ID: id})   // :execrows
        if err != nil { return err }
        if n == 0 { return errs.NotFound }
        return nil
    })
}

// 삽입은 ID만 돌려받고 같은 Tx 안에서 다시 읽는다 (쿼리 2개 + 쓰기 1개: Tx)
func (o Orders) Create(ctx context.Context, userID int64, courseCode string) (sqlc.Order, error) {
    var out sqlc.Order
    err := o.db.Tx(ctx, func(ctx context.Context, tx dbx.Tx[*sqlc.Queries]) error {
        q := tx.Q()
        id, err := q.OrdersInsert(ctx, sqlc.OrdersInsertParams{UserID: userID, CourseCode: courseCode})
        if err != nil { return err }
        out, err = q.OrdersGet(ctx, sqlc.OrdersGetParams{UserID: userID, ID: id})
        return err
    })
    return out, err
}

func (o Orders) Complete(ctx context.Context, userID, id int64) error {
    return o.db.Tx(ctx, func(ctx context.Context, tx dbx.Tx[*sqlc.Queries]) error {
        q := tx.Q()
        ...                                                      // 읽기 → 판단 → 쓰기
        if err := enrollmentsGrant(ctx, q, userID, courseID); err != nil { return err }   // 비공개 함수는 DB 접근을 열지 않는다
        return tx.Audit(ctx, dbx.AuditEntry{Action: "enrollment.grant", Target: "enrollment", TargetID: id}) // 같이 성공해야 하는 감사
    })
}
```
- **DB 접근 형태는 문장 수가 정한다**(판단 지점 없음, `check`의 `tx-statements`가 강제하고 위반 메시지가 써야 할 메서드를 알려 준다). `ReadTx`는 없다.
| 메서드 | 콜백 | 문장 수 | 동작 |
|---|---|---|---|
| `db.Read` | `func(ctx, q)` | 읽기 1개 이상, 쓰기 0 | BEGIN 없음, 읽기 전용 연결 |
| `db.Write` | `func(ctx, q)` | 쓰기 정확히 1개, 쿼리 총 1개 | 자동 커밋(단일 문장이라 원자적) |
| `db.Tx` | `func(ctx, tx)` | 쿼리 2개 이상, 쓰기 1개 이상 | 기본 격리 트랜잭션 |
| `db.TxWith(ctx, dbx.TxOptions{…}, fn)` | `func(ctx, tx)` | 읽기 전용(`ReadOnly`+`IsoRepeatableRead`·`IsoSerializable`): 읽기 2개 이상, 쓰기 0 / 쓰기: 기본이 아닌 `Isolation` + 쓰기 1개 이상 | 문장 간 일관성 또는 격리 수준 지정 |
  - 쓰기로 세는 문장: 쓰기 대상이 있는 문장, `RETURNING`이 있는 쓰기, 잠금 읽기(`FOR UPDATE|SHARE|NO KEY UPDATE|KEY SHARE`), `INSERT IGNORE`·`REPLACE INTO`(둘 다 쿼리 파일에서는 금지), SQLite `INSERT OR REPLACE`. 판정은 `db/queries/*.sql`의 문장 종류로 한다. `TxWith`의 옵션은 `dbx.TxOptions{…}` 리터럴이고 모든 콜백은 함수 리터럴이어야 한다(셀 수 있게).
  - **`Read`의 격리 의미**: 기본 격리(READ COMMITTED 동등)에서 `BEGIN READ ONLY`는 문장 간 일관성을 주지 않으므로 `Read`는 트랜잭션을 열지 않는다. `Read` 안의 문장들은 서로 다른 시점의 커밋을 볼 수 있다. **읽기 쿼리가 2개 이상일 때 문장 간 일관성이 필요한지는 사람이 판단하는 지점**이고(목록과 총계처럼 필요하면 `TxWith(ReadOnly, RepeatableRead)`를 명시한다), 기계는 이를 판정하지 않는다.
  - **이중 방어**: `Write`의 둘째 문장은 실행되기 전에 런타임에서도 거부되고(콜백이 에러를 삼켜도 위반이 드러난다), `Read`의 쓰기는 읽기 전용 연결이 거부한다. `Read`·`Write`·`Tx`·`TxWith` 어느 조합이든 콜백 안에서 다시 여는 것(중첩)은 에러이고 `check`도 직접·함수 경유 중첩을 잡는다. 콜백이 받은 `q`는 문장을 한 번에 하나만 실행하고(읽기는 `SELECT`·`WITH`·`VALUES`·`SHOW`, 쓰기 콜백은 `INSERT`·`UPDATE`·`DELETE`·`REPLACE` 추가) 트랜잭션 제어문·`SET`·`PRAGMA`는 거부하며, 콜백이 끝난 뒤에 쓰면 에러(`Internal`)다.
  - 분기(`if`·`switch`) 안의 호출은 모두 더해 세므로(보수적) 분기마다 쓰기가 하나씩인 흐름은 `Write`가 아니라 `Tx`이거나 메서드를 나눈다. 한계는 14장.
- **테이블 사슬**: 마이그레이션의 테이블마다 `queries/<table>.sql`, `model/<table>.go`, `Model` 필드가 있어야 한다(`check`의 `table-chain`).
- **파일 간 호출**은 `<table>Xxx(ctx, q, …)` 비공개 함수이고 이 함수는 DB 접근을 열지 않는다(콜백 안에서만 부른다). 문장 수는 비공개 함수 안의 호출까지 따라가며 센다. 같은 로직을 단독으로 부를 일이 있으면 공개 메서드가 비공개 함수를 감싼다.
- **콜백 규칙**: **콜백이 받은 ctx를 쓴다**(바깥 ctx를 쓰면 중첩 감지가 안 된다). 콜백은 재시도(교착·직렬화 실패·잠금 충돌·`SQLITE_BUSY`)로 **다시 실행될 수 있다**: 콜백 밖 변수에 값을 누적하거나 외부 부수 효과를 두지 않는다(위 예시처럼 결과를 덮어쓰는 대입은 허용). `q`·`tx`를 콜백 밖 변수·필드·고루틴·채널로 내보내지 않는다. `Tx` 안에서 실패한 문장(DB·드라이버가 에러를 돌려준 것, 행 없음은 아님)이 하나라도 있으면 두 엔진 모두 뒤 문장을 DB에 보내지 않고, 콜백이 에러를 묵살하고 nil을 반환해도 커밋하지 않고 롤백해 Internal 에러가 된다. 그래서 유니크 위반 뒤에 같은 트랜잭션을 이어갈 수 없다(SAVEPOINT는 구현 전, 16장). `Write`는 문장이 하나라 에러 처리가 콜백 몫이다("중복이면 그대로" 허용). 다만 재시도 대상 실패는 삼켜도 다시 실행한다.
- **삽입 규약**: 삽입 쿼리는 ID만 돌려주고(9장) `model`이 같은 `Tx` 안에서 다시 읽는다. 따라서 삽입 후 행이 필요한 메서드는 `Tx`다.
- **에러 판별**: 쿼리는 감싸지 않는다. pgx 엔진은 실행기에서, `database/sql` 엔진(SQLite)은 `Read`·`Write`·`Tx` 경계에서 엔진 에러를 `errs`로 바꾼다. `database/sql`의 sqlc `:one`은 감쌀 수 없는 `*sql.Row`를 쓰므로 콜백 안에서는 `errors.Is(err, errs.NotFound)` 대신 **`dbx.IsNotFound(err)`·`dbx.IsConflict(err)`**로 판별한다. `IsNotFound`는 감싸서 `errs` 종류가 된 에러와 엔진 원본(`pgx.ErrNoRows`, `sql.ErrNoRows`) 모두에 참이다. `IsConflict`는 **제약 위반**(유일·기본 키·외래 키·배타)에만 참이다: 직렬화 실패·교착 같은 재시도 대상 충돌과 `model`이 만든 `errs.Conflict`에는 거짓이다(그건 `errors.Is`). 실패한 쿼리의 에러는 반드시 반환한다. `model`은 `pgx`·`database/sql`을 import하지 않는다.
- 여러 테이블에 걸친 흐름은 **상태가 바뀌는 첫 테이블**의 파일에 둔다(읽기만 하면 결과가 나타내는 중심 테이블). 집계 조회는 `model/report_<용도>.go`(타입 `Reports`, 메서드 `Reports.<용도>(ctx, userID)`, `Model.Reports` 필드)에 두고 쓰기를 하지 않는다. 쿼리 `queries/report_<용도>.sql`마다 이 셋이 있어야 하고(`table-chain`), 한 문장이면 `Read`이며 반환은 sqlc Row 그대로이고 응답은 평면 구조체다.
- **상태 전이**는 한 모양이다: 현재 상태 조건이 붙은 `UPDATE … WHERE id AND 소유 AND status = '<from>'`(`:execrows`, 상태 값은 리터럴이고 CHECK·`oneof`·상수와 같은 목록)을 `Tx` 안에서 실행하고, 0행이면 같은 `Tx`에서 `Get`(없음·남의 것은 `NotFound` 전파) 뒤 `errs.Conflict`를 돌려주며 1행이면 갱신된 객체를 돌려준다. 읽고 검사한 뒤 조건 없이 갱신하면 같은 요청이 동시에 와서 둘 다 성공한다. 동시 요청 시험(같은 요청 N개 중 하나만 성공)이 짝이다.
- 수정·삭제 쿼리는 `:execrows`를 쓰고 0행이면 `errs.NotFound`로 돌려준다(보통 `Write` 하나다). 영향 행 수는 변경된 행이 아니라 **일치한 행**이다.
- **소유자 없는 조회(`Unscoped`)는 진입 공개 메서드에서만 하고** 거기서 소유자 id를 얻는다. 여러 메서드가 함께 쓰는 비공개 함수는 소유 컬럼이 있는 쿼리만 부른다.
- 반환은 sqlc가 만든 타입(테이블 행, 쿼리별 행), 슬라이스, `page.Page[T]`다. 공개 메서드 시그니처에 `any`·`map`은 금지한다. 응답에 필요한 모양이 다르면 쿼리를 하나 더 쓴다. 현재 시각은 `clock`에서 읽는다.
- 에러를 다시 기록하지 않는다. 에러는 경계(헬퍼·worker)에서 한 번만 기록한다. 업무 사건 로그가 필요하면 `obs.Logger(ctx)`로만 쓴다(요청 ID·트레이스 ID가 자동으로 붙고 민감한 키는 가려진다. `api`·`flow`·`adapters`·`deps`도 같다).
- **같은 트랜잭션에서 감사를 기록해야 하는 변경 목록**(고정): 권한·역할 변경, 결제·환불, 계정 삭제, 개인정보 내보내기, 소유자 데이터의 삭제. `tx.Audit`은 `Tx` 콜백의 `tx`에만 있고(`Write`·`Read` 콜백은 감사를 붙일 수 없다) `check`가 쓰기 1개로 센다. 인증 사건은 코어가 자동으로 기록한다. 그 밖은 `admin` 라우트의 자동 감사로 충분하다(admin 처리기가 부르는 model에는 `tx.Audit`을 쓰지 않는다). 사건 이름은 `영역.사건` 소문자이고 코어 전용 접두어 `auth.`·`admin.`·`jobs.`·`exports.`·`audit.`·`service.`·`webhooks.`로 시작하면 `Internal` 에러다(프로젝트가 코어 사건을 위조하지 못한다).
- **`tx`의 다른 문장**: `tx.Enqueue(ctx, dbx.Job{…})`(작업 넣기, 11장), `tx.Event(ctx, dbx.Event{…})`(웹훅 발신, 6장), `tx.RemoveFile(ctx, id)`(파일 지우기), `tx.Export(ctx, 종류, 조건)`(대량 내보내기 요청, 11장). 모두 호출자 트랜잭션에 묶여 업무 변경과 함께 커밋·롤백되고, `check`는 `tx.Audit`·`tx.Enqueue`·`tx.Event`를 쓰기 1개로 센다. 이 목록에 해당하는지는 기계가 판정하지 못해 문서와 리뷰가 맡는다.
- 크기 상한과 함수 이름 규칙은 실측 후 정한다.

## 9. db
- `db/queries/<table>.sql` 테이블당 하나. 쿼리 이름은 **테이블 이름 그대로 PascalCase 접두어**를 쓴다(`OrdersInsert`, `CategoriesGet`, 동작 어휘는 6장). 쓰기 문장은 **한 문장에 한 테이블**이고 그 테이블 파일에만 둔다. `WITH`(CTE)는 문법에 없다. 읽기 조인은 중심 테이블 파일에 둔다. 중심이 없는 집계는 `report_<용도>.sql`(쓰기 문장 0)로 둔다.
- `<table>.sql.go`가 곧 데이터 접근 계층이다(`db/sqlc/`). 래핑 DAO는 두지 않는다.
- **표준 sqlc 설정**: 코어(`internal/sqlcstd`)가 엔진별 `sqlc.yaml` 둘(`sqlc.pg.yaml`·`sqlc.sqlite.yaml`)을 갖고, 샘플의 `sqlc.yaml`·`engines/`가 그 복사본이다. 프로젝트는 자기 엔진의 것을 쓰고(`new-project.sh --engine`이 옮긴다) 경로 3줄(`queries`·`schema`·`out`)만 바꾸며, `check`가 프로젝트 `sqlc.yaml`의 `engine:`으로 표준을 골라 나머지가 같은지 대조한다. 공통: 시간은 `time.Time`(NULL 허용은 포인터), 달력 날짜 `date`는 `clock.Date`(문자열 `YYYY-MM-DD`, NULL 허용은 포인터, 응답 규칙은 6장), ID는 `int64` 또는 문자열(uuid), `LIMIT` 파라미터 `row_limit`은 필드 `Limit`이 된다. 엔진별: PostgreSQL은 `numeric`·`money`를 `string`으로, `timestamp`(tz 없음)와 `timestamptz`를 `time.Time`으로 매핑하고(금액은 **정수 최소 단위**가 원칙), SQLite는 `int`→`int32`·`integer`→`int64`(PostgreSQL과 같은 크기)로, NULL 허용 컬럼은 `*string`·`*int32` 같은 포인터로 통일한다(`sql.Null*` 방지). 이 설정으로 `model` 코드가 엔진의 드라이버 타입(`pgtype`, `sql.Null*`)을 보지 않는다.
- **두 엔진 공통 쿼리 규약**(`check`의 `query-convention`이 SQL 토큰 분석으로 강제): ① 삽입은 ID만 돌려준다(`RETURNING id`+`:one`). ID를 직접 넣거나 id 컬럼이 없는 표의 삽입은 `:exec`이고 `RETURNING`이 없다. `model`이 같은 `Tx` 안에서 다시 읽는다(8장). ② `LIMIT` 파라미터는 `sqlc.arg(row_limit)::int`(SQLite `CAST(… AS int)`)이고 필드는 `Limit int32`다. ③ NULL 허용 시각(순간값) 컬럼에 쓰는 시각 파라미터는 캐스트한다(PostgreSQL `sqlc.arg(now)::timestamptz`, NULL을 넣을 수 있는 입력이면 `sqlc.narg`; 캐스트가 없으면 NULL 허용 컬럼과 섞여 포인터로 추론된다). 달력 날짜(`date`) 컬럼의 입력은 캐스트가 필요 없다(두 엔진 모두 `*clock.Date`). date 열과 비교하는 파라미터도 캐스트 없이 `due_date < sqlc.arg(today)` 한 모양이다(열이 NULL 허용이면 두 엔진 모두 `*clock.Date`, NOT NULL이면 `clock.Date`). `CAST(… AS date)`·`::date`는 SQLite에서 날짜를 연도 숫자로 만들고 PostgreSQL에서만 되어 필드 타입이 엔진마다 갈리므로 `check`가 거부한다. ④ 목록의 선택 필터는 `AND (sqlc.narg(f)::T IS NULL OR 열 = sqlc.narg(f)::T)` 한 모양이고 필터마다 쿼리를 늘리지 않는다(소유 조건은 최상위 AND 항이라 괄호 안의 `OR`와 무관하다). ⑤ sqlc가 타입을 정하지 못해 `interface{}`로 만든 **쿼리 인자**는 위반이다(`check`의 `generated`; 행(`…Row`) 필드는 위반이 아니다: `max(시각 열)` 같은 집계 결과를 막지 않는다): 날짜 선택 필터는 필수 인자 하나와 극단값(`0001-01-01`·`9999-12-31`)으로, 그 밖은 인자를 캐스트해 쓴다.
- **엔진별 컬럼 타입 허용 목록**: 마이그레이션의 컬럼 타입은 실제 `sqlc generate`로 `interface{}`·`sql.Null*`·`pgtype`이 나오지 않음을 확인한 목록만 쓸 수 있고(`check`가 대조, 두 엔진 전수 생성 시험), 목록 밖이면 위반이다. 제외: PostgreSQL `time`·`timetz`·`interval`·`bit`·`varbit`·range·`xml`·`point`·`tsvector`·`oid`·`bpchar`·도메인·모르는 타입(같은 마이그레이션의 enum은 허용) / SQLite `char`(`interface{}`)·`numeric`·`decimal`(float64 손실).
- **`core_`는 코어의 예약 접두어다.** 프로젝트 쿼리는 `core_`로 시작하는 이름을 어느 자리(테이블·컬럼·별칭·파라미터)에도 쓸 수 없다(문자열·주석 안은 상관없다). 테이블 위치를 해석해서 막으면 놓치는 모양이 생기므로 이름 전체를 막는다.
- **쿼리 파일은 허용 목록이다**(`Unscoped`·`report_` 문장을 포함한 **모든 문장**에 적용). 정본은 코어 `check`의 문법 표(`grammar.go`)이고, 표에 없는 문법·함수·cast 타입은 위반이며 메시지가 대신할 방법을 알려 준다. 문장은 `SELECT`·`INSERT … VALUES|SELECT`·`UPDATE`·`DELETE`뿐이고(`WITH`·`UNION`·윈도 없음) 조인은 `[INNER|LEFT] JOIN … ON`, 인자는 `sqlc.arg`·`narg`·`slice`만, `LIKE`의 이스케이프는 `ESCAPE '!'`, 문자열 연결은 `concat`, 현재 시각 함수는 없다(`sqlc.arg(now)`). 테이블·컬럼 이름은 마이그레이션 스키마와 대조하고 따옴표·스키마 접두어 없는 소문자 비예약어만 쓴다. 두 엔진에서 뜻이 갈리거나 읽는 쪽마다 해석이 갈리는 문법(`#`, 중첩 주석, 붙여 쓴 `--`, `E'…'`, dollar quote, 문자열 속 역슬래시, 문자열·주석 밖의 비 ASCII 등)과 문자열 속 SQL·파일을 실행하는 함수는 표에 없으므로 거부 목록이 아니라 허용 목록이다. SQLite는 sqlc 결함 때문에 추가 제한이 있다(`BETWEEN`·`ORDER BY`·`ON CONFLICT DO UPDATE` 안의 인자 없음 등, 코어 README). **표를 넓히는 것은 PM 결정**이고 순서는 공격 사례 → 표 등록 → 차분 시험의 정상 사례(없으면 시험 실패) → 두 DB 문서로 함수가 자기 인자만 읽는지 확인 → 차분 게이트(15장)다.
- 생성물(`db/sqlc/`)은 수정 금지이고 재생성 결과가 커밋과 같은지 검사한다. 마이그레이션 embed용 손 파일은 `db/migrations/embed.go`로 고정한다.
- **마이그레이션**: `NNNN_이름.up.sql`. 서버가 자동 실행하지 않고 하위 명령 `migrate up`으로 배포 단계에서 돌린다(코어 테이블 마이그레이션이 먼저, 프로젝트가 다음). 이력과 파일이 어긋나면(적용한 파일의 내용 수정(체크섬)·이름 변경, DB에만 있는 버전, 적용된 최대보다 작은 번호의 미적용 파일, 하위 폴더 SQL) `migrate up`은 아무것도 적용하지 않고 실패한다. 코어 마이그레이션은 엔진마다 따로 있고 번호·이름은 두 엔진이 같다(시험으로 고정). 코어 번호는 기능별 대역이라 연번이 아니다: `0001`~`0005` 기반(세션·속도 제한·계정·감사·직원), `0006`~`0007` 감사 체인·직원 2차 인증, `0020` 작업 큐, `0030` 파일, `0040` 서비스 키, `0050` 웹훅(정본은 코어 가이드 `rules.md` "마이그레이션 번호"). 코어 줄의 최소 호환 버전 `migrate.CoreMinCompatible`은 파일 수가 아니라 가장 큰 번호(지금 50)이고, 새 코어 마이그레이션이 생기면 옛 DB는 `migrate up` 전까지 새 바이너리의 기동을 거부한다. `Up`을 동시에 여러 개 돌려도 한 번만 적용된다(PostgreSQL advisory 잠금은 서버 범위, SQLite는 파일마다 `BEGIN IMMEDIATE` 트랜잭션 안에서 이력을 다시 읽어 프로세스 간에도 한 번). 마이그레이션 연결에는 서비스 문장 기한을 걸지 않는다. 트랜잭션 제어문(`BEGIN`·`COMMIT`·`SAVEPOINT`·`SET autocommit` 등)은 실행기가 실행 전에 거부하고, 트랜잭션 밖이어야 하는 문장(`CREATE INDEX CONCURRENTLY`)도 쓸 수 없다. **마이그레이션 문장도 허용 목록이다**: `CREATE TABLE·INDEX·TYPE … AS ENUM`, `ALTER`, `DROP`, `RENAME`, `COMMENT ON`, 데이터 문장(쿼리 파일과 같은 문법, 인자 없음)만 받는다. 뷰·함수·프로시저·트리거·스키마·도메인·확장(`CREATE EXTENSION`)·임시 객체·`UNLOGGED`·권한·`core_` 객체, `CREATE TABLE … AS|LIKE|INHERITS`, `ON CONFLICT REPLACE` 제약, 세션·pragma 설정은 위반이고, DDL 식에서 쓸 수 있는 함수는 쿼리 허용 함수와 `gen_random_uuid()`·`now()`뿐이다. SQLite의 기동 시 자동 실행 옵션은 구현 전이며, 만들더라도 단일 인스턴스에만 허용한다.
- **ID 재사용 방어(SQLite)**: `integer PRIMARY KEY`는 가장 큰 id의 행을 지우면 같은 id를 다시 준다. 외래 키 없이 사용자 id를 들고 있는 값(소유 컬럼, `core_sessions.user_id`)은 새 행의 것이 된다. 그래서 `check`는 SQLite 마이그레이션에서 **DB가 만드는 정수 기본 키**에 `AUTOINCREMENT`를 요구한다. 구분은 선언 모양이다: 타입이 정확히 `integer`인 한 컬럼 기본 키(표 제약 `PRIMARY KEY (id AUTOINCREMENT)` 포함, `WITHOUT ROWID` 표 제외)만 DB가 값을 만든다(rowid 별칭). 값을 직접 넣는 자연 키는 `bigint NOT NULL PRIMARY KEY`·복합 키·텍스트 키로 선언하면 해당하지 않는다. 쿼리 규약은 바꾸지 않으므로 두 엔진이 같은 `model` 코드를 쓴다. **남는 한계**: 값을 직접 넣는 INSERT로 지운 id를 다시 쓰는 길은 두 엔진 모두에 있고 막을 수 없다(PostgreSQL identity는 지운 id를 다시 주지 않는다. 문서 지식, 미확인).
- **스키마 호환 규칙**: 배포 N의 마이그레이션은 N−1 앱이 계속 동작하는 상태로만 DB를 바꾼다(**확장**: 테이블·컬럼 추가, NULL 허용·기본값 있는 컬럼, 인덱스). 이전 앱과 호환되지 않는 **수축**(컬럼 삭제·이름 변경·타입 축소·NOT NULL 추가)은 모든 인스턴스가 N 이상이 된 뒤 N+1에서 하고, 그 배포의 `MinCompatible`을 올린다(확장 → 전환 → 수축). 프로젝트는 `app.Spec{Migrations, MinCompatible}`로 선언하고 앱이 아는 최대 버전은 코어가 마이그레이션 파일에서 계산한다. 서버는 DB 스키마 버전이 **`MinCompatible` 이상**이면 기동한다. 앱이 아는 최대 버전보다 높아도 기동하고(롤백 이미지) 기동 로그에 `schema_ahead` 경고를 남긴다. `MinCompatible`보다 낮으면 기동을 거부한다(`migrate up` 필요). `MinCompatible`이 앱의 최대 버전보다 크면 설정 오류다.

**엔진 차이** (db/·dbx에 갇힌다. PostgreSQL 17.10·SQLite(modernc) 실DB 시험으로 확인한 값이다)
| 항목 | PostgreSQL | SQLite |
|---|---|---|
| sqlc 엔진·드라이버 | `postgresql`, pgx | `sqlite`, `database/sql`(modernc) |
| 삽입 후 행 | `RETURNING id` + `:one` 후 재조회 | `RETURNING id` + `:one` 후 재조회 |
| UPDATE 영향 행 | 일치한 행 | 일치한 행 |
| 행 잠금 | `FOR UPDATE [SKIP LOCKED]` | 없음 → 조건부 `UPDATE` 한 문장 |
| DDL | 트랜잭션으로 되돌려짐 | 트랜잭션으로 되돌려짐 |
| 시각 정밀도 | µs로 절사 | 보존 → 코어가 시각 인자의 µs 아래를 버려 두 엔진을 같게 한다 |
| 돌려주는 시각의 Location | 서버 로컬 시간대(pgx) | UTC → 응답 인코더가 표시 시간대로 직렬화(6장) |
| 문자열 비교 | 대소문자 구분 | 구분(`case_sensitive_like` 고정) |
| 재시도 대상 | 직렬화 실패 `40001`·교착 `40P01`·잠금 대기 초과 `55P03` | `SQLITE_BUSY`·`LOCKED` |
| 유니크 위반 | `23505` | constraint 코드 |
| 쓰기 잠금 | 행 단위 | `BEGIN IMMEDIATE`(`_txlock=immediate`), 쓰기 연결 1개 |
| 읽기 연결 | 읽기 풀, `default_transaction_read_only=on`(쓰기 시 `25006`) | 읽기 풀, `query_only` |
| 마이그레이션 잠금 | advisory 잠금(서버 범위) | 프로세스 안 + 파일마다 `BEGIN IMMEDIATE`로 프로세스 간에도 한 번 |
| `:one` 행 없음 | `pgx.ErrNoRows`(실행기 감싸기 가능) | `sql.ErrNoRows`(`*sql.Row`라 감쌀 수 없음) |
| SQL 시각 함수의 시간대 | UTC(세션 고정) | UTC |
| 남은 차이(문서화) | 문자열 `ORDER BY`는 DB 로캘, `1/0`은 에러 | `LIMIT -1`은 전체, `lower()`는 ASCII만, `1/0`은 NULL |

**소유권 규칙**
1. `db/ownership.yaml`에 마이그레이션의 **모든 테이블**의 소유 방식을 선언한다. 서식은 한 줄 `<테이블>: <값>`이다.
   ```yaml
   memos: user_id                 # 컬럼명: 본인 소유 컬럼
   order_items: via: orders       # 부모 테이블을 거쳐 소유
   categories: shared-read: user_id     # 읽기는 열려 있고 쓰기만 소유 조건 — 소유 컬럼을 함께 지정
   profiles: user_id              # 사용자당 한 행인 프로필(user_id 가 기본 키). 로그인·비밀번호는 코어 계정이 소유한다(10장)
   countries: none: 공용 코드표     # 소유 없음 — 사유 한 줄 필수
   ```
   값은 네 가지다: `컬럼명`, `via: <부모테이블>`, `shared-read: <소유컬럼>`, `none: <사유>`. 빠지면 검사 실패다. `credential:`은 없다(코어가 로그인·계정을 제공하므로 쓰면 그 안내와 함께 위반이다).
2. **검사기는 증명하지 못하면 위반으로 본다(fail-closed).** 파일의 테이블이 무엇이든(`none`·`report_` 파일 포함), 문장이 읽거나 쓰는 **모든 소유 테이블의 모든 별칭**(자기 조인 포함)을 증명해야 한다. 면제는 이름에 `Unscoped`(소유자 없는 조회·쓰기)가 있는 문장뿐이고, 면제된 문장은 증명 대신 규칙 3의 층 제한을 받는다. 이메일·비밀번호로 사용자를 찾는 인증 조회는 프로젝트에 없다(코어가 로그인을 제공하며 `ByCredential` 이름은 거부된다).
   - 기본: WHERE의 **최상위 AND 항**에 `별칭.소유컬럼 = 인자`가 있어야 하고, sqlc 생성 함수의 인자에도 소유 컬럼이 있어야 한다. `OR`·`NOT` 안의 조건은 인정하지 않는다. 한 문장의 소유 조건은 같은 인자 하나를 쓴다(인자는 이름 있는 `sqlc.arg`만 쓴다). LEFT JOIN은 **오른쪽 별칭의 ON의 최상위 AND 항**에 소유 조건(`오른쪽.소유컬럼 = 인자`)을 둔 한 모양만 오른쪽 소유 표를 증명한다(LEFT JOIN은 ON을 만족하는 오른쪽 행만 붙이고 없으면 NULL이라 오른쪽 열은 내 행이거나 NULL이다). 왼쪽 별칭은 여전히 WHERE의 증명이 필요하고, 내부 JOIN의 ON·왼쪽 별칭의 ON·`OR`·`NOT`·부등호·서브쿼리 안의 조건은 인정하지 않으며 RIGHT·FULL JOIN은 문법에 없다.
   - 소유 테이블은 최상위 FROM·JOIN에만 둔다. **서브쿼리·`EXISTS` 안의 소유 테이블은 증명하지 않는다**(JOIN으로 다시 쓴다. CTE·`UNION`은 문법에 없다). 유일한 예외는 아래 `via`의 수정·삭제 부모 서브쿼리다.
   - `via`: 마이그레이션이 **선언한** 외래 키(`REFERENCES`)로만 이어진다. 컬럼 이름으로 추정하지 않고, 같은 부모를 가리키는 외래 키가 하나이며 부모 기본 키 전체를 자식의 모든 컬럼으로 가리켜야 한다. 조회는 증명된 부모 별칭과의 JOIN, 삽입은 `INSERT … SELECT 부모.키 … FROM 부모 WHERE 소유 조건`(아래), **수정·삭제는 부모 서브쿼리 한 모양**이고 두 엔진이 같다: `대상.외래키 IN (SELECT 부모.키 FROM 부모 [JOIN 조부모 …] WHERE 뿌리.소유컬럼 = sqlc.arg(소유컬럼))`가 WHERE의 최상위 AND 항이어야 하며 서브쿼리에는 소유 조건 하나뿐이다(추가 조건·`NOT IN`·`OR`·복합 외래 키 불가: 필요하면 자식에 소유 컬럼을 둔다). 외래 키 컬럼은 SET하지 않는다(부모 옮기기는 `Tx`에서 새 부모 아래 `INSERT … SELECT` 후 `DELETE`). `UPDATE`·`DELETE`의 표는 대상 하나다(`UPDATE … FROM`·`DELETE … USING`·`UPDATE … JOIN` 없음, 다른 표의 값은 `Tx`의 SELECT로 읽는다). 순환이나 `none`으로 끝나는 사슬은 선언 단계에서 거부한다.
   - INSERT: 소유 컬럼 값이 그 인자여야 한다(`INSERT … SELECT`는 증명된 참조의 소유 컬럼을 옮겨도 된다). `via` 테이블은 `INSERT … SELECT 부모.키 … FROM 부모 WHERE 소유 조건` 모양만 된다.
   - upsert: `DO NOTHING`, 충돌 대상에 소유 컬럼, 또는 `DO UPDATE … WHERE 소유 조건`만 된다. 소유 컬럼은 SET하지 못한다. 충돌 절은 하나만 쓴다. `REPLACE`와 `via` 테이블의 갱신 upsert, `INSERT IGNORE`는 남의 행을 바꿀 수 있어 금지다.
   - UPDATE는 소유 컬럼이나 부모를 가리키는 FK를 바꾸지 못한다.
   - **DB가 소유 값을 스스로 바꾸는 선언은 위반이다**: 소유를 정하는 컬럼(소유 컬럼, `via` 부모를 가리키는 외래 키·부모 키)의 생성 컬럼, 소유 컬럼·`via` 외래 키의 `SET DEFAULT`(`ON DELETE`·`ON UPDATE`), `via` 자신의 부모 외래 키 밖의 `ON UPDATE CASCADE`. 자기 행만 고치는 통과한 문장이 외래 키 동작으로 행을 남의 소유로 옮길 수 있기 때문이다(두 엔진 실DB로 확인). `ON DELETE CASCADE`·`SET NULL`·`RESTRICT`는 된다. 이름 없는 제약은 뒤 마이그레이션에서 지워도 검사기가 확인하지 못하니 제약에 이름을 붙인다.
   - **소유를 정하는 컬럼의 타입**은 `bigint`(SQLite는 `integer`도)·`text`·`varchar`·`uuid`뿐이고 `COLLATE`를 붙일 수 없다. 좁은 정수(`integer`·`smallint`)·실수·`numeric`은 `int32(userID)` 같은 변환으로 다른 사용자의 ID와 겹치고, collation은 같음의 뜻을 바꾼다(최종 스키마 기준으로 판정).
   - **소유 표가 다른 소유 표(`column`·`shared-read`)를 가리키는 외래 키**는 소유 컬럼을 함께 묶는 복합 외래 키(`FOREIGN KEY (project_id, user_id) REFERENCES projects (id, user_id)`, 부모에 `UNIQUE (id, user_id)`)여야 한다. 단일 컬럼 FK는 남의 부모에 붙여 삭제를 막거나 `CASCADE`로 남의 행을 지울 수 있고 존재 여부도 새게 한다. `credential` 표를 가리키는 FK와 `shared-read` 부모(`NO ACTION`·`RESTRICT`만)는 묶지 않아도 된다. `via` 표는 `via` 부모 밖의 소유 표를 가리킬 수 없고, `column` 표는 `via` 표를 가리킬 수 없다.
   - **소유 구조 고르는 기준**: 자식 표를 사용자 전체로 집계·검색해야 하면 소유 컬럼 + 복합 외래 키, 부모를 통해서만 접근하면 `via`다(애매하면 소유 컬럼 + 복합 외래 키).
   - **`none`**은 사유 한 줄이 필수이고, 소유 컬럼 이름의 컬럼이나 소유 표를 가리키는 외래 키가 있는 표는 `none`일 수 없다(공용 표만). 그래서 `none` 표와 소유 표를 조인해도 남의 행이 섞이지 않는다.
   - `shared-read`는 읽기를 면제하고 쓰기만 위 규칙으로 검사한다.
   - `ownership.yaml`에 없는 테이블(뷰·카탈로그 포함)을 읽는 문장도 위반이다.
3. **면제된 문장은 층으로 닫는다.** `Unscoped`는 `api/admin`(직원 등급이 접근을 정한다)·`api/service`(서비스 키 범위가 정한다)·`api/webhooks`(서명 검증이 정한다)·`worker`(시스템 행위자)에서만 **참조**할 수 있다(호출뿐 아니라 메서드 값·함수 값 필드·패키지 변수·인터페이스로 꺼내는 것까지). `model`·`flow`는 같은 표지를 이름에 가진 최상위 함수 안에서만 참조한다(전파: 표지 없는 함수·패키지 수준 초기화·그 안의 클로저는 위반). 그 밖의 층(`api/me`·`api/public`·`deps`·`cmd`·`adapters`·`api` 루트·기타)은 참조 자체가 금지다(`unscoped`). admin·service·webhooks 대상은 소유 증명 대신 등급(`admin-policy`)·키 범위(`service-policy`)·서명(`webhook-policy`)이 접근을 정한다. 이름 없는 동적 호출 경로는 `reflect`·템플릿·`plugin` import 금지로 막는다(5장). 가입(새 사용자 INSERT)은 프로젝트 쿼리가 아니라 코어가 계정 표에 직접 한다.
4. **`me`의 객체 ID는 경로 변수로만 받는다**(예외 하나, `admin`도 같은 규칙과 같은 `ref` 예외를 따른다: `check` `object-id-input`): 요청 타입의 `id`·`ids`·`*_id`·`*_ids`(camelCase `*Id`·`*ID` 포함)는 `path` 태그만 허용하고, 본문·쿼리·중첩 구조체 안이면 라우트 등록이 거부한다(하위 자원 경로로 옮기라고 안내). **예외**: 부모가 아닌 내 객체를 가리키는 선택·필수 참조가 **소유 컬럼을 묶은 복합 외래 키**로 보장되면 최상위 본문 필드에 `ref:"<표>"` 태그를 달아(`*int64`·`int64`, json 이름은 `<이름>_id`; 여러 개를 붙이는 다대다는 `[]int64`, json 이름은 `<이름>_ids`이고 원소 수 상한 `max=`가 필수, 원소는 1 이상·서로 다름) 받을 수 있다. 목록 안의 구조체(`[{product_id, qty}]`)는 받지 않고 하위 자원 라우트로 한다. 이름만 보고 판정하지 않고 태그로 선언한다(이름 추측은 프로젝트마다 갈린다). 등록은 태그의 모양만 보고, `check`(`ref-field`)가 그 필드의 이름과 같은 열을 가진 모든 소유 표가 그 표를 가리키는 복합 외래 키(`SET NULL` 없음)를 가졌는지(목록이면 그 표가 부모 쪽 복합 외래 키도 가진 연결 표인지) 대조하며, 표준 시험이 이 필드도 실행한다(15장). 복합 외래 키가 없는 참조(via·shared-read 표를 가리키는 값, 단일 컬럼 외래 키)는 경로 변수로만 받는다. model은 쓰기 전에 참조 대상을 소유자 조건의 `Get`으로 먼저 읽어 남의 id와 없는 id가 같은 404가 되게 하고, 외래 키는 그 뒤의 안전망이다. 경로 변수가 있는 `me` 라우트마다 "다른 사용자의 id → **404**" 테스트가, 본문 참조마다 "남의 id·없는 id → 같은 404(목록이면 내 id 사이에 섞여도 같다), 내 id → 성공" 테스트가 모든 객체 입력을 덮는다. ID를 받지 않는 목록·검색은 목록 격리 시험(15장)이 맡는다. 이 시험들이 **최종 방어**이고 위 SQL 검사는 보조다. 표준 시험 묶음 `routetest.Run`이 라우트 표에서 이 테스트를 만들고(`OthersObject404`·`OthersRef404`, 자원마다 `Suite.Owned` 픽스처 필요) `check`는 프로젝트 시험이 `routetest.Run`을 호출하는지 본다(15장).
5. **소유 값은 세션에서 이름이 같은 매개변수로만 흐른다**(`owner-source`): 소유 인자는 소유 컬럼에서 유도한 이름이다(`user_id` → 매개변수 `userID`, `author_id` → `authorID`; 자격 증명 표의 소유 컬럼 `id`는 제외). `api/me`가 `model`·`flow`의 소유 매개변수에 넘기는 인자는 세션 접근자(`s.UserInt64()`·`s.UserID`)를 그 자리에 바로 쓴 식뿐이고(지역 변수·계산한 값·요청 값 금지), `model`·`flow` 안에서는 소유 매개변수·sqlc 소유 필드·sqlc 소유 인자에 이름이 같은 매개변수 식별자만 넘긴다. 소유 인자를 받는 함수를 호출 식 밖(값)으로 쓰거나 다중 값을 펼쳐 부르는 것도 거부한다. `model` 메서드는 `ctx` 다음에 소유자 id를 받는 것이 관례다.

## 10. platform = malgngo-core
```
app/       조립 소유: app.Main(spec, newQ, newDeps, register), Spec(사용자 ID 종류). newDeps는 `(D, error)`를 돌려준다(어댑터·설정 오류는 panic이 아니라 오류). Spec에 직원 로그인(`Admin`)·발신 사건 종류(`Events`). 하위 명령 serve(기본)·migrate up·openapi·check·worker·config check [--db]·account …·staff …(mfa-reset 포함)·admin-matrix·service-matrix·audit verify|head|prune
  apptest/   (시험 전용) 같은 조립으로 시험 하네스를 만듦
  internal/assemble/  app·apptest 공용 조립 (비공개)
route/     Registry(메서드 없음: 만들기·읽기·OpenAPI는 코어 내부), NoContent, File·FileID(파일 라우트), Option(MaxBody·Status·Audited·Accept) — 프로젝트 표면
  me/ public/ admin/ service/ webhooks/  대상별 라우터 헬퍼(admin: 등급 상수 다섯·Min·Only, service: Scopes, webhooks: Signed·HMAC; me·admin 라우터에 Upload·Download)
  internal/authroutes/  코어 소유 라우트(인증·직원·2차 인증·감사 조회·내보내기·서비스 키·웹훅 엔드포인트) (비공개)
  internal/engine/  라우트 엔진: 요청 해석·검증, 응답 인코더(시각을 표시 시간대로 직렬화)·에러 봉투, OpenAPI 생성, 정책 (비공개)
  routetest/ (시험 전용) 표준 시험 묶음 routetest.Run(t, spec, newQ, newDeps, register, Suite{Root, APIDir, Owned, Bodies, Queries, SharedLists, Public, Options})
page/      Page[T], page.Query, 커서 인코딩·디코딩 (의존성 없음)
errs/      종류 있는 에러(닫힌 집합)
dbx/       프로젝트 표면(엔진 중립): DB[Q](Read·Write·Tx·TxWith), Tx[Q](Q·Audit·Event·Enqueue·RemoveFile·Export), TxOptions, Isolation, AuditEntry·Event·Job, IsNotFound·IsConflict
             재시도 식별자는 여기 없다(Read·Write·Tx가 알아서 재실행한다)
  dbxtest/  (시험 전용) New: 프로젝트 시험 DB 격리(엔진 선택은 MALGNGO_TEST_ENGINES), Audit·AuditRow: 감사 줄 읽기
config/    프로젝트 자신의 설정·시크릿 로드(Loader: 오류를 모아 한 번에 보고), Secret 타입(불투명, 이중 키 수용). 서버 설정(Server·APP_* 읽기·기동 검증)은 internal/srvcfg
clock/     시간 주입 (System.Now()는 µs로 절사), 표시 시간대(Zone·StartOfDay), 날짜 타입 Date
check/     별도 모듈(check/go.mod, 서버 바이너리에 링크되지 않음): check.Run·Options(Engine 포함)·Violation·Format·Errors만 공개. 개별 검사기는 check/internal/checks, 실행 파일은 check/cmd/malgngo-check. 차분 게이트 `check/difftest`는 DB 드라이버를 쓰는 또 하나의 별도 모듈(15장)
internal/  (모듈 루트의 비공개 패키지, 프로젝트는 import할 수 없다)
  auth/      Session, 대상(kind)별 Manager(서버 저장 세션·쿠키), 직원 등급 정본(서열 viewer<operator<manager<super, 서열 밖 auditor)
  accounts/  사용자·직원 계정 처리(로그인·세션 회전·직원 관리 부여 규칙·마지막 활성 super 보호·직원 2차 인증 흐름·감사 조회)
  audit/     감사 칸 규칙·해시 체인(쓰기 지점 `audit.Insert` 하나, 반드시 트랜잭션 안)·조회·보존 정리. keyring/ 키 묶음(용도 audit·mfa·webhook, 이전 키)·totp/ RFC 6238
  svckey/    서비스 키(형식 `mgsk_<id>_<비밀>`, SHA-256 해시만 저장·상수 시간 비교·범위·허용 IP)
  hooks/ hookout/  웹훅 받기 서명·배달 기록 / 보내기(퍼뜨리기·전송·SSRF 검사·회로 차단)
  jobq/ jobrun/  작업 큐 넣기·작업 표 / 실행기(임대·하트비트·백오프·주기 작업·정상 종료)
  files/ filemeta/ csvsafe/  파일 저장소 인터페이스 Store(Create·Open·Remove, 로컬 디스크 Disk = os.Root, 시험 Mem)·업로드·내려받기·내보내기 / 호출자 Tx 문장 / CSV 수식 방어
  metrics/ trace/  지표(외부 의존 없음, 계열 상한)·W3C traceparent
  netguard/  연결 시점 IP 검사(adapters·mail이 쓴다)
  passwd/    비밀번호 해시(argon2id PHC·엄격한 해시 문자열 파서·동시 해시 수 제한·없는 계정용 더미 검증)와 비밀번호 정책(길이·NFC·로그인 ID 포함·흔한 비밀번호 목록). 코어의 인증 라우트(12장 "인증")와 `account` 하위 명령이 쓴다
  ratelimit/ 고정 창 속도 제한(서비스형 PostgreSQL은 `core_rate_limits` 표의 한 문장 UPSERT, 장비형 SQLite는 프로세스 메모리). 종류·한도·설정 계약은 하위 `limits/`(설정이 읽는 잎 패키지)
  spi/       엔진 SPI: Engine·Core·Row·Rows·Session·Runner·New·Option·WithRetry·RetryPolicy·MarkRetryable·RegisterErrorMatchers
  engine/pg·sqlite/  엔진 패키지: 각 Open(ctx, url, opts, sqlc.New). sqlite/sqlitetest 는 시험 보조
  engine/retry/      재시도 정책·표지(dbx·spi·엔진 시험만)
  engine/stdsql/     database/sql 엔진(sqlite) 공용 뼈대: Runner·Core·$n 변환·문장 수 래퍼
  engine/stmtguard/  Write 둘째 문장의 런타임 거부
  engine/txscope/    시도마다 첫 실패한 문장 기록(뒤 문장 차단), 콜백이 끝난 q 거부
  engine/enginetest/ 엔진 적합성 시험 한 벌 (두 엔진 패키지가 호출)
  server/    서버 타임아웃, 서버 전체 요청 기한, 정상 종료, healthz·readyz, 스키마 범위 검사, CSRF·보안 헤더·공개 라우트 IP 속도 제한, 메트릭 관리 리스너(`APP_METRICS_ADDR`, 기본 `127.0.0.1:9464`; 공개 리스너의 `/metrics`는 404)
  migrate/   엔진별 러너, 코어·프로젝트 두 버전 줄, Core(eng)가 엔진의 코어 마이그레이션을 줌
  applog/    구조화 로그, 상관 ID, 마스킹, 클라이언트 IP (표준 log와 이름이 겹치지 않게 applog). 받은 요청 ID·`traceparent`는 신뢰 프록시 연결 + 형식 검증 + 헤더 하나일 때만 채택하고, 응답 헤더 `X-Request-ID`·5xx 봉투·접근 로그·감사 줄·`obs.Logger`가 같은 값을 쓴다
  sqlcstd/   엔진별 표준 sqlc.yaml 셋 (샘플이 복사해 쓰고 check가 대조)
  wire/ engineof/ reqpath/ dbval/ sqltext/ dsnparam/  코어 패키지끼리의 연결 고리·DB에서 엔진 꺼내기·정규 경로 판정·값 규칙·SQL 낱말 훑개·접속 문자열 파라미터 판정
  srvcfg/    서버 설정 Server(APP_* 읽기·검증·시간대): 프로젝트는 읽거나 바꾸지 않는다. cfgwire/ 는 config.Loader 의 비공개 상태에 srvcfg 가 닿는 연결
  apidoc/    Registry 만들기·OpenAPI 생성(app 의 openapi 하위 명령과 routetest 의 커밋 문서 대조가 같은 경로를 쓴다)
  testdb/    코어 시험의 격리 DB·엔진 선택(Engine·Schema·Main 등. 프로젝트에는 dbxtest.New 만 공개)
  apisurface/  공개 패키지의 식별자 목록 골든(시험)
adapters/  외부 호출 틀 (불투명 Client: https만·연결 시점 IP 검사·호스트 허용 목록·리다이렉트 재검증·타임아웃·응답 크기 상한·멱등 재시도, 시험 도우미 adapterstest)
jobs/      작업 처리기 등록 Router(Handle·Every·Export), 옵션 MaxAttempts·Timeout, 내보내기 CSV 작성기 (실행은 internal/jobq·jobrun, 표 core_jobs)
mail/      SMTP 발송기(STARTTLS 기본·다운그레이드 거부, 사설·루프백 릴레이는 PrivateRelay 한 곳, 헤더는 코어가 조립하고 입력은 거부만, 시험 도우미 mailtest)
obs/       컨텍스트 로거 obs.Logger(ctx) (요청 ID·트레이스 ID 자동, 민감 키 가림)
aws/       별도 모듈(aws/go.mod, 외부 의존성 0): ses·kms·s3(presigned GET·POST), SigV4 직접 서명(aws/internal/sigv4), 네트워크는 adapters.Client 위, 시험 도우미 aws/awstest
```
- **조립은 코어가 소유한다.** `app.Main`이 기동 전체를 묶는다(순서는 13장). 프로젝트는 `Registry`에서 핸들러를 꺼내거나 DB 풀에 닿을 수 없다. `internal/{auth,migrate,server}`는 `spi.Engine`·`spi.Core`만 받는다. `internal/wire`는 `dbx`·`route`의 `init`이 채우는 연결 고리이고, `app/internal/assemble`을 거치는 빌드에서는 항상 채워진다(조립 시작 때 `wire.Ready()`로 확인해 비면 설명하는 에러를 낸다).
- **공개 표면 구분**: 프로젝트 import 표면, 시험 전용, 코어 내부(3장). 코어 내부는 모듈 루트 `internal/` 아래라 프로젝트가 import하면 컴파일 오류이고(`route/bypass_test.go`가 증명), `check`가 같은 사유로 거부한다. 시험 전용 패키지(`apptest`·`routetest`·`dbxtest`·`adapterstest`·`mailtest`·`awstest`)는 Go가 `_test.go` 전용 import를 강제하지 못하므로 비시험 코드의 import를 `check`가 막는다. 공개 시그니처가 내부 타입을 돌려주는 곳은 프로젝트가 그 타입을 이름으로 부를 수 없다(`me.Session`·`route.Registry`는 내부 타입의 별칭이다. `Registry`는 메서드가 없고 만들기·읽기·OpenAPI는 코어 내부 함수다. `app.Spec.UserID`의 타입은 내부 ID 종류지만 값은 `app.UserInt64`·`app.UserString`으로만 쓴다). 프로젝트 운영 코드가 실제로 쓰는 코어 식별자는 적다(`app.Main`·`app.Spec`·`app.UserInt64`·`route.NoContent`·`route.Registry`·`page.*`·`me.*`·`public.*`·`dbx.DB`·`dbx.Tx`·`dbx.IsNotFound`·`errs.NotFound`·`clock.Clock`·`clock.Date` 등).
- **엔진 선택**: `APP_DATABASE_URL`의 스킴이 정한다. `postgres://`·`postgresql://`는 PostgreSQL, `sqlite://경로`와 스킴 없는 파일 경로는 SQLite(`:memory:`는 풀이 둘이라 거부)이고, 모르는 스킴은 거부한다. `mysql://`는 "MySQL은 정식 지원 엔진이 아닙니다"라는 메시지로 기동을 거부한다(접속 문자열 원문은 에러에 싣지 않는다). **접속 문자열의 파라미터는 엔진별 허용 목록**이다: 코어는 적힌 설정을 조용히 버리거나 덮어쓰지 않으므로 목록 밖(서버 설정으로 전달되는 `options`·`statement_timeout`·`timezone`, SQLite의 `_pragma` 등)이면 기동을 거부하고 값 없이 이유만 알린다. SQLite는 파일 경로만 받는다(`?파라미터`·`file:` 거부). 목록은 코어 README 표이고 넓히면 같이 고친다. 프로젝트의 sqlc 설정(`engine:`)이 같은 엔진의 것이어야 한다. `app`이 두 엔진 패키지를 모두 링크하므로 서버 바이너리가 PostgreSQL 전용일 때보다 커진다(16장).
- **`check`는 서버에 링크되지 않는다.** 하위 명령 `check`는 `go run github.com/hopegiver/malgngo-core/check/cmd/malgngo-check . <모듈>`로 위임하므로 Go 툴체인과 `check` 모듈이 필요하다(개발·CI용, 운영용 아님). 두 모듈은 태그를 따로 관리한다(`check/vX.Y.Z`).

**`dbx.DB[Q]`** (Q = 프로젝트의 `*sqlc.Queries`). 엔진 패키지가 `DB[Q]`를 만든다(`pg.Open(ctx, url, opts, sqlc.New)`, SQLite도 같은 모양). `dbx.DB[Q]`는 호출마다 `newQ(감싼 실행기)`로 `Q`를 새로 만들며 sqlc `WithTx`는 쓰지 않는다. 엔진이 `sqlc.New`가 요구하는 실행기(pgx는 `CopyFrom`·`SendBatch` 포함)를 만족하는지는 열 때 런타임으로 단언한다. 쿼리는 감싸지 않고 엔진 에러는 정규화 위치(아래 표)에서 `errs`로 바뀐다. `*sql.Row`는 감쌀 수 없으므로 콜백 안의 판별은 `dbx.IsNotFound`·`IsConflict`로 한다(8장).
| 기능 | 내용 |
|---|---|
| 접근 형태 | `Read`(읽기 전용 연결, BEGIN 없음)·`Write`(자동 커밋, 쓰기 1)·`Tx`·`TxWith(TxOptions{Isolation, ReadOnly})`. `Read`·`Write` 콜백은 `func(ctx, q)`, `Tx` 콜백은 `func(ctx, tx)`와 `tx.Q()`, `tx.Audit(ctx, dbx.AuditEntry{Action, Target, TargetID})`(행위자·IP·요청 ID는 코어가 채움), `tx.Enqueue`(작업)·`tx.Event`(웹훅 발신 outbox)·`tx.RemoveFile`·`tx.Export`(8장). 웹훅 받기 처리기 안의 쓰기 `Tx`는 첫 문장으로 배달 기록이 들어가고 `Write`·둘째 쓰기 `Tx`는 거부한다(6장). 세 메서드가 같은 재시도 정책을 쓰고, 어느 조합이든 중첩은 에러다. `IsoDefault`는 READ COMMITTED 동등이다 |
| 에러 정규화 | 행 없음·유니크·외래키 위반·교착·잠금 대기 초과·연결 오류를 `errs` 종류로(원인 보존, 로그에는 SQLSTATE·제약·테이블·컬럼만 남기고 입력값이 든 메시지는 남기지 않음). pgx 엔진은 실행기에서, `database/sql` 엔진은 `Read`·`Write`·`Tx` 경계에서 바꾼다. `CopyFrom`·배치 결과도 정규화. 재시도를 소진하면(교착·직렬화 실패·잠금 대기 초과) 두 엔진 모두 `Unavailable`(503), 연결 단절도 `Unavailable`(재시도하지 않음) |
| 재시도 | 직렬화 실패·교착·잠금 대기 초과·`SQLITE_BUSY`를 제한 횟수로(콜백 재실행). 판정은 콜백 반환값이 아니라 **실행기가 본** 문장·커밋 에러이고, 커밋 결과를 모르는 연결 단절은 재시도하지 않는다 |
| 연결 풀 | 합계 `APP_DB_MAX_CONNS`(기본 10)를 읽기 몫 `APP_DB_READ_CONNS`와 쓰기 몫으로 나눈다. 읽기 몫 기본은 합계의 절반 올림(기본 10 → 읽기 5·쓰기 5), 0은 자동, 1 이상이면 합계 미만이어야 하고 합계 1이면 읽기·쓰기 각 1이다. 연결 수 예산은 그대로이고 쓰기 동시성이 절반이 된다. SQLite는 쓰기 연결 1개 + 읽기 풀(기본 4) |
| 엔진별 연결 설정 | PostgreSQL: 읽기 풀은 `default_transaction_read_only=on`. SQLite: WAL·busy timeout(기본 5s, `app`은 요청 기한보다 길지 않게 잡는다)·`foreign_keys`·`synchronous(NORMAL)`, 쓰기 풀은 `_txlock=immediate`, 읽기 풀은 `query_only`. DB 문장 타임아웃은 `APP_DB_STATEMENT_TIMEOUT` |
| 세션 고정 | 서버·역할 설정을 따르지 않는다. PostgreSQL: 시작 파라미터 `TimeZone=UTC`·`default_transaction_isolation=read committed`·`DateStyle`·`client_encoding`·`standard_conforming_strings`, 읽기 풀에서 세션을 바꿀 수 없다고 말할 수 없는 문장을 실행한 연결은 반납 전에 초기화.  SQLite: pragma(`foreign_keys`·`case_sensitive_like` 포함). 그래서 SQL의 시각 함수(`to_char`·`date_trunc`·`strftime`)는 두 엔진 모두 UTC로 계산한다 |
| 값 | 시각은 UTC 순간값이고 연도 0001~9999, µs 아래는 버린다(요청 400, DB 인자 `Invalid`). 문자열은 NUL 없는 UTF-8. 응답 직렬화만 표시 시간대(6장). SQLite는 시각을 UTC 단일 형식(`YYYY-MM-DD HH:MM:SS[.ffffff]`)으로 저장하고, 러너가 모든 표에 만드는 값 보호 트리거(`core_guard_*`)가 선언 타입에 맞지 않는 값(정수 넘침·`varchar` 길이·다른 형식의 시각·날짜·JSON 아닌 글)을 거부한다 |
| 마이그레이션 | `migrate`: 엔진별 러너, 코어·프로젝트 두 버전 줄, 적용 파일 체크섬 대조 |
| 백업 | SQLite 온라인 백업(`VACUUM INTO` 또는 백업 API) 제공 (구현 전) |

**코어 소유 테이블** — `core_` 접두어: `core_sessions`(구현됨, 대상 `kind` 컬럼 포함), `core_accounts`(구현됨: 로그인 계정 — 사용자 ID `uid`(Int64 앱은 id 의 십진 문자열, String 앱은 uuid v4)·`kind`·정규화한 로그인 ID `login`·`password_hash`(PHC)·`disabled_at`·`created_at`·`password_changed_at`, `UNIQUE(kind, login)`. 프로젝트가 읽거나 바꿀 수 없다: 프로젝트 표는 사용자 ID 를 소유 컬럼으로만 쓰고 이 표로 외래 키를 걸 수 없다), `core_rate_limits`(구현됨: 서비스형이 쓰고, SQLite에도 같은 표가 있으나 장비형은 메모리를 써서 쓰이지 않는다. 로그인 시도 횟수도 이 표의 키로 센다), `core_audit_log`(구현됨: 감사 기록 — 사건·행위자·대상·결과·IP·요청 ID·시각·짧은 `키=코드` 상세, 칸마다 길이 상한과 CHECK, 추가만, 해시 체인 칸 `seq`·`prev_hash`·`hash`·`key_id`)와 `core_audit_head`·`core_audit_checkpoints`·`core_audit_prune_permits`(체인 선두·정리 지점·정리 허가), `core_staff`(직원 계정: 사용자 계정과 표·ID 공간을 나눈다 — uuid v4 ID·등급 칸과 CHECK, 세션 표는 kind로 공유)·`core_staff_mfa`·`core_staff_recovery_codes`, `core_jobs`(작업 큐), `core_files`·`core_file_usage`·`core_exports`(파일·소유자별 용량·내보내기), `core_service_keys`, `core_webhook_events`(받은 배달 기록)·`core_webhook_endpoints`·`core_webhook_deliveries`(발신).
- 코어는 두 엔진의 SQL과 마이그레이션을 각각 가진다. `"sqlc 생성 쿼리만"` 규칙의 명시적 예외다.
- 사용자·행위자 ID는 **문자열**로 받는다(프로젝트의 ID 타입과 무관). 정수 ID 앱은 `Spec.UserID`로 변환 규칙을 선언한다(6장).
- 프로젝트 쿼리는 `core_` 테이블에 접근할 수 없다(`core_`는 예약 접두어, 9장). 조회는 코어가 제공하는 함수로만 한다. "내 세션 목록·폐기"의 범위 제한은 코어가 책임진다. `ownership.yaml` 완전성 검사에서 제외한다.
- 감사 기록은 **추가만** 한다: 코어에 수정 쿼리가 없고 삭제는 보존 정리 한 곳뿐이다(시험이 소스를 훑어 확인한다). 줄마다 **해시 체인**(HMAC-SHA256, 키 `APP_AUDIT_KEY`, 정규 직렬화 `malgngo-audit-v1`)을 이어 변조를 탐지하고(`audit verify|head`), 쓰기는 `audit.Insert` 한 지점이며 반드시 트랜잭션 안에서 체인 선두를 잡는다. DB 수준에서도 수정·삭제 거부 트리거를 둔다(코어 마이그레이션 `0006`, SQLite 트리거 본문은 코어 러너가 안다; 표 소유 계정은 여전히 우회할 수 있어 체인 검증이 탐지를 맡는다). 조회는 auditor 전용 코어 라우트(6장)이고, 보존 정리는 하위 명령 `audit prune`(보존 기간 `APP_AUDIT_RETENTION` 기본 2년·하한 1년, 서명한 정리 지점과 정리 허가 행으로만 지우고 체인에 문제가 있으면 거부)이다. 칸 규칙은 `internal/audit`가 지킨다: 길이 상한, 제어·방향 제어 문자 이스케이프, 상세는 `키=코드` 모양만(자유 본문 없음), 행위자·IP·요청 ID는 요청 컨텍스트에서 채움.

## 11. worker
작업 틀은 공개 `jobs`(등록)와 코어 내부 `jobq`·`jobrun`(큐·실행기), 코어 표 `core_jobs` 하나다.
- `internal/worker/<작업>/`, 폴더 이름 = 작업 종류(소문자·숫자). 등록 함수 `Jobs(r jobs.Router, d)`를 `api.Register`가 부르고(라우트와 같은 모양) 등록 위반은 기동 거부다. `worker → flow, model`, `sqlc` 직접 호출과 `adapters`·`api` import 금지. `Unscoped` 호출 허용. 행위자 표기는 `system:<작업>`이다.
- 넣기는 model의 `tx.Enqueue(ctx, dbx.Job{Kind, Key, Payload, RunAt, Priority})`로 **호출자 트랜잭션** 안에서 한다(업무 변경과 함께 커밋·롤백). 멱등 키는 `UNIQUE(kind, dedup_key)`이고 같은 키의 두 번째 넣기는 무시된다. 페이로드에는 비밀을 넣지 않는다.
- 처리기는 `jobs.Router`의 `Handle`(`func(ctx, jobs.Job[P]) error`)·`Every`(정기 실행: 칸 시각을 멱등 키로 써서 **여러 인스턴스에서도 칸마다 한 번만** 실행, 두 엔진 공통)·`Export`(내보내기)로 등록하고 최대 시도 수·기한은 등록 옵션(`jobs.MaxAttempts`·`jobs.Timeout`)이 정한다. 프로젝트는 큐 마이그레이션을 쓰지 않는다. cron 식은 없다("매일 03:00"은 `Every` 처리기 안에서 시각을 보고 고른다).
- 실행기: 임대 토큰 펜싱(PostgreSQL은 `FOR UPDATE SKIP LOCKED`)·하트비트·지수 백오프·시도를 다 쓰면 dead·정상 종료 때 되돌리기, 실행 결과는 감사 `jobs.run`으로 같은 트랜잭션에 남는다. 전달은 적어도 한 번이라 처리기는 멱등이어야 한다(외부 호출은 `flow`, DB 콜백 밖·타임아웃 필수 → 결과 반영은 model, 멱등). 배치 작업은 공개 메서드를 0건이 될 때까지 반복해서 부른다. 코어 주기 작업(`core.files_gc`·`core.webhooks_purge` 등)도 같은 실행기에서 돈다.
- **대량 내보내기의 표준**: model이 `tx.Export(ctx, 종류, 조건)`로 요청하고(응답은 내보내기 ID, 202) worker의 `jobs.Router.Export` 처리기가 CSV를 쓴다(`jobs.CSV`: 수식 방어·100만 줄·100 MiB 상한·BOM). 사용자는 코어 라우트 `/api/v1/{me,admin}/exports/{id}`(상태)·`/file`(내려받기, 요청자만, 요청·내려받기 감사, 24시간 뒤 만료)로 받는다. 관리자의 즉시 내려받기는 이미 있는 파일 하나를 내주는 `r.Download`뿐이고 요청 안에서 많은 행을 만들어 내려주는 라우트는 두지 않는다.
- 실행 위치는 같은 실행 파일의 `serve` 안이 기본이다(`APP_WORKER=serve`, 서비스형·장비형 공통). 나눠 띄울 때는 `APP_WORKER=off`인 serve와 하위 명령 `<실행파일> worker`를 함께 쓴다(여러 개 띄워도 임대로 한 작업은 한 번에 하나만 실행). 두 번째 `main`·조립 경로를 만들지 않는 이유는 등록·설정 검사가 갈리지 않게 하기 위해서다.
- 시험은 `apptest.App.RunJobs`로 지금 실행할 작업을 돌린다. 그 수에는 코어 주기 작업의 지금 칸도 들어가므로 시계를 고정하고 먼저 한 번 불러 비운 뒤 센다.

## 12. 보안 기본값 (core가 강제, 프로젝트는 끌 수 없음)
타임아웃·요청 기한·CSRF·보안 헤더·세션 미들웨어·공개 라우트 속도 제한·응답 타입 금지 목록은 `app`이 무조건 적용한다. `/healthz`·`/readyz`는 세션 미들웨어 밖이다(쿠키가 있고 DB가 죽어도 `/healthz`는 200). 표에서 (구현 전)은 정해 둔 기본값이고 아직 코드가 없다.
| 영역 | 기본 |
|---|---|
| 세션 | 서버 저장 세션(불투명 ID 쿠키, DB에는 해시만) `HttpOnly`·`Secure`·`SameSite=Lax`(Secure이면 `__Host-` 접두어), 폐기 가능. **대상(kind)별 세션 관리자(`internal/auth`)와 쿠키 이름을 분리**한다(직원 세션 ID는 사용자 관리자에서 해석되지 않고 `Resolve`·`Revoke`가 kind로 거른다. `app`이 만드는 것은 사용자(쿠키 `sid`)·직원(kind `staff`, 쿠키 `staff_sid`)·직원 2차 인증 대기(kind `staff_mfa`, 쿠키 `staff_mfa`) 관리자다). 로그인은 이전 세션을 폐기하고 새 ID를 발급하는 `Rotate`, 로그아웃은 서버 세션을 폐기하는 `Logout`(둘 다 코어 인증 라우트 안에서만 불리고 세션 발급 함수는 공개하지 않는다), 만료 행은 `Purge`가 정리한다(`app`이 주기 실행). 세션 조회 DB 오류는 503(fail-closed)이다(바로 실패한 연결 오류만 다시 조회). 유휴·절대 만료를 둔다(유휴 시각 갱신을 줄이므로 실제 유휴 만료는 설정의 90~100%). 직원 2차 인증(TOTP, RFC 6238)은 **prod에서 필수**이고 dev·test에서는 선택이다(끌 수 없다. prod에서 미등록 직원 세션은 요청마다 401): 비밀은 AES-256-GCM 암호문(`APP_MFA_KEY`, AAD 직원 ID, 키 ID 저장), 복구 코드는 HMAC만 저장, 같은 코드 재사용 방지, 실패만 세는 한도, 기기 분실은 상급 직원 라우트나 `staff mfa-reset`. JWT 세션은 쓰지 않는다 |
| 비밀번호 | 코어의 해시(argon2id, m=19 MiB·t=2·p=1, PHC 문자열)만 사용(직접 해시 금지). 해시는 동시에 CPU 수만큼만 계산하고(argon2 한 번이 약 19 MiB) 대기 중 요청 기한이 끝나면 에러다. 입력은 해시 전에 거른다(256바이트 초과·제어 문자·잘못된 UTF-8). NFC로 정규화한 뒤 해시하고, 정책은 길이 10~128자(조합 규칙 없음)·로그인 ID와 같거나 포함하면 거부·흔한 비밀번호 목록 거부다. 로그인 응답은 이유(없는 계정·틀린 비밀번호·비활성 계정)와 무관하게 상태·본문·헤더가 같은 401이고 세 경우 모두 해시 검증을 한 번 한다. **가입은 이메일 인증이 없어 계정 존재를 숨기지 못한다**: 이미 있으면 409이고 가입 IP 한도(시간당 10회)가 열거를 늦춘다(이메일 인증이 들어오면 응답을 바꾸는 선택값을 더한다). 인증 응답은 `Cache-Control: no-store` |
| 인증 | **코어가 로그인·가입·로그아웃·비밀번호 변경을 표준 라우트로 제공**한다: `POST /api/v1/public/auth/{login,signup,logout}`·`POST /api/v1/me/auth/{logout-all,password}`·`GET /api/v1/me/auth/session`(성공 204, `session`만 200). 프로젝트는 `app.Spec.Auth`(`Login: app.LoginEmail|app.LoginName`, `Signup`)만 선언하고, `me` 라우트가 있는데 `Login`이 비면 기동을 거부한다(fail-closed). 로그인 ID는 ASCII 소문자로 정규화한다(공백·유니코드는 400). 계정·해시·사용자 ID는 코어 소유 표 `core_accounts`다. 세션 고정 방지(로그인·가입·비밀번호 변경이 요청 쿠키의 이전 세션을 폐기하고 새 ID 발급), 비밀번호 변경은 한 트랜잭션에서 그 사용자의 모든 세션을 폐기하고 새 세션 발급, 비활성화는 세션을 즉시 모두 폐기한다. 가입이 없는 앱의 첫 계정·잠긴 사용자 구제는 `account add|set-password|disable|enable <로그인 ID>` 하위 명령(비밀번호는 표준 입력 한 줄, 인자·환경 변수·로그에 남지 않는다; 사건은 `auth.account.*` 로그 한 줄). 표준 인증 라우트의 자원 이름 `auth`는 예약어다 |
| CSRF·CORS | 쿠키 인증 쓰기 요청은 `http.CrossOriginProtection`. `Sec-Fetch-Site`가 없는 요청은 `Origin`의 스킴까지 본다(TLS이거나 Secure 쿠키면 https). 거부도 403 에러 봉투다. CORS는 지원하지 않는다(기본 닫힘, 설정으로 열 수 없다) |
| 클라이언트 IP | 신뢰 프록시 목록(`APP_TRUSTED_PROXIES`, IP·CIDR)에서 온 직접 연결의 `X-Forwarded-For`만 오른쪽부터 읽어 처음 나오는 비신뢰 주소를 클라이언트로 본다. 목록 밖의 값과 형식이 틀린 값(존이 붙은 주소 포함)은 믿지 않는다. 운영 프로필은 접두 길이 7 미만의 넓은 대역을 거부한다. 접근 로그와 속도 제한이 이 값을 쓴다(IPv6는 /64로 묶는다). 감사 줄의 `ip` 칸과 서비스 키의 허용 IP 비교도 이 값이다 |
| 헤더 | HSTS, `nosniff`, 프레임 금지, 기본 CSP, `Referrer-Policy: no-referrer`. 라우트 응답은 `no-store` + `Vary: Cookie` |
| 입력 | 본문 상한(라우트별 명시 상향), 목록 `limit` 상한, 모르는 필드·중복 키 거부 |
| 타임아웃 | 서버 읽기·쓰기·유휴·헤더 필수(모두 0 초과 상한 이하), `RequestTimeout < WriteTimeout`, `HeaderTimeout ≤ ReadTimeout`. 요청 기한(설정에서만 파생)은 세션 조회를 포함한 모든 처리에 걸린다. DB 문장 타임아웃(`APP_DB_STATEMENT_TIMEOUT`). 컨텍스트를 받지 않는 DB 호출(`database/sql`의 커밋·롤백)에도 엔진이 기한을 건다. 업로드 읽기 기한은 `30초 + 상한 ÷ 64 KiB/s`(최대 1시간, 넘으면 400), 내려받기 쓰기 기한은 `30초 + 크기 ÷ 256 KiB/s`다. 라우트별 기한 옵션 `route.Timeout`은 구현 전 |
| SQL | sqlc 생성 쿼리만(코어의 `core_` SQL은 예외). 문자열 조립 금지, `dbx` 밖 직접 실행 금지, 검사기가 해석할 수 있는 모양만(9장) |
| 외부 호출 | 코어 `adapters.Client`만(`http.Client`·`net.Dial` 직접 사용은 `check`가 금지). https만, 호스트 허용 목록 필수, **연결 시점** IP 검사(루프백·사설·링크 로컬·메타데이터·IPv6 변형), 리다이렉트 매번 재검증과 다른 출처로 인증 헤더 미전송, 총 시간·응답 크기 상한(넘으면 에러), 환경 변수 프록시 무시, 멱등 요청만 재시도(POST는 멱등 키가 있을 때만), 에러·로그에 비밀 없음, 외부 호출에 `traceparent` 전파. 메일은 코어 `mail`(헤더는 코어가 조립하고 제어 문자·방향 재정렬 문자·비ASCII 주소 등 입력은 거부만, 수신자 50·본문 1 MiB 상한, DATA 점 이스케이프, STARTTLS 기본·다운그레이드 거부). AWS는 `aws` 모듈(엔드포인트는 입력이 아니라 리전 허용 목록에서 계산, 서명할 값은 정규화하지 않고 거부, 재시도 없음, 자격 증명은 정적 키 + 세션 토큰) |
| 업로드·내려받기 | 클라이언트 `Content-Type`을 믿지 않고 확장자 허용 목록(`route.Accept`) ∧ 내용 판별, 무작위 저장 이름(26자 ID), 저장 경로는 `os.Root`로 저장 폴더(`APP_FILES_DIR`) 안에 한정, 소유자별 용량(`APP_FILES_QUOTA`)을 한 문장으로 예약. 내려받기는 코어가 소유를 다시 확인하고 `Content-Disposition: attachment` + `nosniff` + `sandbox` CSP로 내준다. **Range는 받지 않는다**(항상 200 전체). admin 파일 라우트는 모두 자동 감사. S3 서명 URL은 `aws/s3` presign(GET·POST, 정책 조건 고정)이 있으나 파일 저장소(`files.Store`)에는 연결하지 않았다 |
| 웹훅 | 받기: 해석 전 서명 검증, 시각 허용 오차 ±5분, 배달 ID 멱등(같은 트랜잭션, 30일 보존), 실패는 같은 401과 IP별 실패 한도. 보내기: https·443·공인 주소만(등록 때와 연결 시점 재검사), 리다이렉트 안 따름, 엔드포인트 비밀은 `APP_WEBHOOK_KEY`에서 계산하고 회전 중에는 이중 서명 |
| 서비스 키 | 해시(SHA-256)만 저장, 상수 시간 비교(형식 오류·없는 키도 같은 조회·비교), `Authorization: Bearer` 헤더 하나만 받고 쿼리·본문의 키 모양은 거부, 실패 사유는 감사에만, 실패 IP 한도·키별 한도, 허용 IP, 만료·회전·즉시 폐기. 쓰기 범위 키는 super만 발급·회전하고 manager는 읽기 범위 키만, 폐기는 manager 누구나 |
| 지표 | Prometheus 텍스트를 관리 리스너에서만 내보내고 라벨은 닫힌 집합. 루프백 밖에 열면 토큰(`APP_METRICS_TOKEN`) 또는 허용 대역(`APP_METRICS_ALLOW`)이 필수이고 없으면 **모든 프로필에서** 기동을 거부한다 |
| 시크릿 | 환경 변수로만, 기동 시 필수 검증, `config.Secret`은 불투명 타입(`%v`·`%+v`·JSON·slog 모두 `***`, 값은 `Reveal()`). 로테이션이 필요한 시크릿(웹훅 서명 비밀, 암호화 키)은 `Keys{Current, Previous}`로 **새 키와 이전 키를 동시에 받는다**. 코어 키는 키 묶음(`internal/keyring`, 용도 audit·mfa·webhook: `APP_AUDIT_KEY`·`APP_MFA_KEY`·`APP_WEBHOOK_KEY`와 각 `_PREVIOUS`)이 관리하고 prod에서 필수이며 공개 개발 키를 거부하고 용도마다 서로 다른 값이어야 한다. 암호문(직원 2차 인증 비밀)과 감사 줄에는 키 ID를 넣는다. 운영 프로필에서 알려진 기본·예시 시크릿은 거부한다 |
| 에러·로그 | 내부 문구·스택 응답 금지, 패닉은 복구해 500(스택 기록, `http.ErrAbortHandler`는 삼키지 않음). 구조화 로그는 키에 `password·token·secret·cookie·authorization·email` 등이 들어 있으면 `***`로 마스킹한다. 5xx 원인 로그에는 입력값이 든 DB 메시지를 남기지 않는다. 예외: Go `net/http`가 요청을 해석하다 내는 400·431·501은 어떤 핸들러도 거치지 않아 에러 봉투·보안 헤더가 없다(알려진 한계) |
| 감사 | 모든 `admin` 쓰기 요청은 **결과와 무관하게**(403·검증 실패·서버 오류 포함) 행위자·경로·대상 ID·결과를 자동 기록하고, `Audited` 옵션을 지정한 조회(개인정보 열람·내보내기)도 기록한다(사건 `admin.<메서드>`, 행위자 `staff:<id>`). 결과 줄은 항상 남고, 핸들러가 불리는 요청은 핸들러 직전에 시작 줄(`phase=start`)도 남기며 시작 줄을 쓰지 못하면 핸들러를 부르지 않고 503이다(가용성보다 감사 보장). 직원 세션이 없는 401은 행위자가 없어 감사에 남기지 않는다(접근 로그에는 남는다). 감사 쓰기는 모두 트랜잭션 안의 `audit.Insert` 한 지점이다. 본문은 저장하지 않는다. 같은 트랜잭션 감사는 8장 목록(`tx.Audit`, 구현됨; 시각은 앱 조립이 주입한 시계라 시험의 가짜 시계를 따르고 인증 사건과 같다). 인증 사건(로그인 성공·실패와 사유 코드, 가입, 로그아웃, 비밀번호 변경, `account` 하위 명령, 속도 제한 초과)은 코어가 자동으로 기록한다(접근을 주거나 바꾸는 사건은 감사 쓰기가 실패하면 요청이 503으로 실패하고, 거부 사건은 응답을 바꾸지 않는다). 작업 실행 결과(`jobs.run`)·내보내기(`exports.*`)·서비스 키(`service.*`)·웹훅(`webhooks.*`)·감사 내보내기와 정리(`audit.*`)도 코어가 기록한다. 감사 줄은 해시 체인으로 이어지고 조회는 auditor만 한다(10장) |
| 속도 제한 | 고정 창. 키는 종류와 주체(IP·계정)의 SHA-256이라 평문을 저장하지 않는다. **공개 라우트 전체는 IP 당 1분 300회가 자동**(`APP_RATE_PUBLIC_PER_MIN`). 넘으면 429 + `Retry-After`(창 끝까지 남은 초, 올림) + 에러 봉투이고 로그에는 제한 종류만 남는다. 로그인·가입·비밀번호 변경은 코어 인증 라우트가 자동으로 건다(`APP_RATE_LOGIN_IP_PER_MIN`·`APP_RATE_LOGIN_FAIL_PER_15MIN`·`APP_RATE_LOGIN_ACCT_PER_HOUR`·`APP_RATE_SIGNUP_IP_PER_HOUR`·`APP_RATE_PASSWORD_PER_15MIN`): 로그인은 시도 전에 IP·계정+IP·계정 키를 세고 **성공하면 되돌려** 센 것은 실패한 시도뿐이다(NAT 뒤 다수 사용자의 오탐 방지), 계정 키는 정규화한 로그인 ID이며 영구 잠금은 없다(창이 지나면 풀린다). 직원 2차 인증(`APP_RATE_MFA_IP_PER_MIN`·`APP_RATE_MFA_FAIL_PER_15MIN`, 실패만 센다), 서비스 키(`APP_RATE_SERVICE_KEY_PER_MIN` 키별·`APP_RATE_SERVICE_FAIL_IP_PER_MIN` 실패 IP), 웹훅 받기 서명 실패(`APP_RATE_WEBHOOK_FAIL_IP_PER_MIN`)도 코어가 자동으로 건다. 모든 한도는 하한·상한 범위가 있어 끌 수 없다(0·음수·사실상 무제한 거부). 서비스형은 `core_rate_limits` 표의 한 문장 UPSERT라 인스턴스가 여러 대여도 한도가 하나이고, 장비형은 프로세스 메모리라 재시작하면 창이 초기화된다(키 10만 개 상한). 저장소(DB) 오류 때 공개 라우트 전체 한도는 **열린다**(경고 로그, 저장소 대기는 1초와 요청 기한 이내): DB 장애가 모든 공개 페이지를 막는 것이 더 큰 피해이기 때문이다. 로그인·가입·비밀번호 변경 키는 닫힌다(저장소 오류면 503: 제한을 못 세는 동안 대입을 받지 않는다). 끝난 창은 세션 정리와 같은 주기 작업이 지운다 |
| 의존성 | 취약점 스캔(`govulncheck`)은 게이트 스크립트(`docs/gate/vuln.sh`, 코어·check·difftest·aws·참조 프로젝트 다섯 모듈)가 한다. 취약점 DB를 내려받기만 하고 소스·모듈 목록을 보내지 않으며, DB에 닿지 못하면 통과가 아니라 "미실행"으로 실패한다. 필요한 Go는 1.27.4 이상이다(모듈의 `go 1.27.4`) |

## 13. 설정·로그·상태·기동
- 설정: 타입 있는 구조체를 `core/config`로 로드하고 **기동 시 전체를 한 번에 검증**한다(오류는 모아서 한 번에 보고). `os.Getenv`는 `core/config` 밖에서 금지한다(코어 내부의 시험 보조 `testdb`·`sqlitetest`·`enginetest`만 예외). 모든 서버 타임아웃은 0 초과 상한 이하여야 하고, 본문·헤더 상한은 범위 안이어야 한다. **`APP_ENV`는 필수이고 기본값이 없다**(`dev`·`test`·`prod`만, 소문자 그대로): 서버·`migrate up`은 없거나 비었거나 모르는 값이면 DB에 닿기 전에 거부하고 `APP_ENV=prod`(운영)·`APP_ENV=dev`(개발)를 알려 준다. 운영 안전 검사가 `prod`에서만 켜지므로 기본값이 있으면 이 변수를 빠뜨린 운영이 검사 없이 뜬다(`openapi`·`check`는 서버를 띄우지 않아 필요 없고 `apptest`는 `test`로 스스로 정한다). 운영 프로필(`APP_ENV=prod`)에서 안전하지 않은 설정(쿠키 `Secure` 꺼짐, 너무 넓은 신뢰 프록시 대역, 기본·예시 시크릿)이면 기동을 거부한다. **시크릿은 환경 변수 값 또는 `<키>_FILE` 파일로 준다**(두 방식을 함께 주거나 빈 파일이면 거부, 끝 개행은 지운다). 운영에서는 환경 변수 값으로 직접 주면 거부하고 `_FILE`을 안내하며(환경 변수는 프로세스 정보·컨테이너 조회로 새기 쉽다) 그룹·타인이 접근할 수 있는 권한의 파일도 거부한다. 비밀번호가 없는 접속 문자열과 SQLite 경로는 시크릿이 아니라 영향이 없다. **코어도 프로젝트도 읽지 않은 `APP_` 환경 변수는 기동을 거부한다**(오타·폐기된 키 방지, 값은 출력하지 않는다; 프로젝트 설정을 읽기 전인 `migrate up`은 폐기된 키·오타로 보이는 것만 본다). 서버를 띄우지 않고 같은 검증으로 설정을 점검하는 `config check [--db]` 하위 명령이 있다(비밀은 가린다). `-tags dev`로 만든 실행 파일도 운영 프로필에서 기동을 거부한다(serve·`migrate up`). dev 전용 코드는 `//go:build dev` 파일에만 두며, 판정 대상은 이 태그 하나다(다른 태그 이름이나 실행 중 분기로 만든 dev 경로는 알지 못한다).
- DB·표시 설정 환경 변수: `APP_DATABASE_URL`(엔진 선택, 10장), `APP_DB_MAX_CONNS`·`APP_DB_READ_CONNS`·`APP_DB_STATEMENT_TIMEOUT`, `APP_TIMEZONE`(응답 표시 시간대, 기본 `Asia/Seoul`). 시간대 이름이 잘못되면 기동 시 설정 검증에서 거부한다. 속도 제한 한도 `APP_RATE_*` 열한 개(12장 속도 제한 행)는 범위 밖이면 거부한다. 기능 설정: `APP_AUDIT_KEY(_PREVIOUS)`·`APP_AUDIT_RETENTION`(감사), `APP_MFA_KEY(_PREVIOUS)`(직원 2차 인증), `APP_WORKER`(`serve`|`off`), `APP_FILES_DIR`(파일 기능이 있으면 필수)·`APP_FILES_QUOTA`, `APP_WEBHOOK_KEY(_PREVIOUS)`·`APP_WEBHOOK_HOSTS`·`APP_WEBHOOK_<이름>_SECRET(_PREVIOUS)`(웹훅), `APP_METRICS_ADDR`·`APP_METRICS_TOKEN`·`APP_METRICS_ALLOW`·`APP_SLOW_REQUEST`(관측). 전체 표는 코어 README "서버 설정"이다.
- 로그: `slog` JSON을 표준 출력으로(`applog`). 요청마다 한 줄(시각·요청 ID·`trace_id`·등록된 라우트 패턴·대상·행위자 종류 `actor_kind`·상태·바이트·소요·클라이언트 IP)이고 경로·쿼리·본문·헤더는 남기지 않는다. `APP_SLOW_REQUEST` 이상 걸린 요청은 WARN이다. 에러는 경계에서 한 번만 기록하고 다시 기록하지 않는다. 업무 사건 로그는 `obs.Logger(ctx)`로만 쓴다(8장).
- `/healthz`는 프로세스 생존, `/readyz`는 DB 연결과 스키마 버전 범위까지 확인한다. 내부 정보는 노출하지 않는다.
- 지표·트레이스: 지표는 Prometheus 텍스트를 관리 리스너(`APP_METRICS_ADDR`)에서만 내보낸다(요청 수·지연·DB 오류·풀 등, 라벨 닫힌 집합). 트레이스는 W3C `traceparent`를 신뢰 프록시에서만 받고 외부 호출에 전파하며 로그와 상관시킨다. 스팬 기록과 OTLP 내보내기는 구현 전이다(16장).
- 기동 순서: 설정 검증(읽지 않는 `APP_` 키 포함) → DB 접속·확인(10초 안에 끝나지 않으면 원인과 함께 실패) → 의존성 조립(`deps.New`; 오류를 돌려주면 `의존성 조립 실패(deps.New): …` 한 줄로 거부하고 종료 코드 1, 스택·비밀 없음) → 라우트 등록(정책·타입 검사)과 서버 조립 → 스키마 버전 확인(9장) → 수신. 서버 구성에 필요한 항목(`Logger`·`API`·`Engine`·`Auth`·`Schemas`)이 빠지거나 부적합하면 기동을 거부한다(fail-closed). 종료 순서: 새 요청 거부 → 진행 중 요청 마무리 → 유예(`APP_SHUTDOWN_GRACE`)를 넘기면 연결을 강제로 닫고 원인을 알림 → 주기 작업(세션·속도 제한 창 정리) 정지 → DB 닫기(최대 5초). 작업 실행기는 HTTP와 함께 새 작업 가져오기를 멈추고 진행 중 작업을 `APP_SHUTDOWN_GRACE` 동안 기다리며, 넘기면 끊고 시도 횟수에 넣지 않고 되돌린 뒤 DB를 닫는다. 두 번째 종료 신호는 프로세스를 바로 끝낸다.
- 운영 절차(시크릿 로테이션 절차, 백업·복구, 릴리스)는 별도 `OPS.md`에 두고 **첫 운영 배포 전**에 쓴다. 이 문서에는 코드 구조를 정하는 항목(스키마 호환 규칙, 이중 키 수용, SQLite 백업 기능)만 남긴다.

## 14. 기계 강제 검사 (core/check)
`check`는 개별 검사기를 공개하지 않고 `check.Run`(별도 모듈) 하나다(하위 명령 `<실행파일> check`). `Run`은 위반과 경고를 함께 돌려주고, 구현이 아닌 검사 행은 매번 `[경고 unimplemented]`로 출력한다(실패로 세지 않음).
표는 12행이고 행 이름·순서·현황은 코드(`check/internal/checks`의 `Rows`)와 같다. 괄호는 위반 출력에 나오는 검사 이름이다.
| 검사 | 현황 | 내용 |
|---|---|---|
| 폴더↔URL | 구현 | 등록 패키지 경로가 `api/<대상>/<자원>`과 같음(기동 시 확인). 동작 파일 이름·요청 타입 이름(`naming`) |
| import 방향 | 구현 | 5장 표 전체(허용 목록, 전이 경로 포함), 해시·KDF 라이브러리(`golang.org/x/crypto` 전체·`crypto/pbkdf2` 포함)·`unsafe` 금지(`import-direction`: 로그인·해시는 코어가 제공한다), `api/<대상>`은 자기 대상의 라우터만, `api` 루트는 `worker`·`jobs`도, 경로 중간의 `/internal/`도 금지, 외부 연결 코어 패키지(`adapters`·`mail`·`aws`)는 `internal/adapters/<업체>`에서만 import, `obs`는 api·flow·adapters·model·deps에서, `http.Client` 타입 사용 전부와 `net.Dial*`·`tls.Dial*`·`net/smtp`·`net/rpc`·`ReverseProxy` 직접 사용(`http-usage`·`net-usage`), 어댑터 값이 `flow` 밖에서 쓰이거나 `flow`가 `model`에 어댑터를 넘기는 것(`adapters-layer`). 빌드 제약은 `//go:build dev` 하나뿐이고 cgo·네이티브 소스·`testdata`·`_`·`.` 경로 import 금지(`build-constraint`), 링크되는 로컬 패키지가 검사에서 빠지면 위반(`check-coverage`). `net/http`의 라우트·서버·클라이언트 직접 사용 금지(`http-usage`). `api`·`worker`는 sqlc를 타입 자리에서만(`sqlc-usage`) |
| 라우트 등록 | 부분 | 정책은 필수 인자이고 대상과 맞아야 함. 엔진은 컴파일로 접근 불가. 모든 자원의 `Routes`가 `api.Register`에서 도달하고 모든 핸들러 생성자가 `Routes`에서 쓰임(`registration`, `UploadHandler`·`DownloadHandler`도 생성자로 인정). admin 등급 선언 모양(`admin-policy`), service 범위(`service-policy`), webhooks 서명(`webhook-policy`), 작업 등록은 기동 시 확인. 파일 라우트의 사용처 스냅샷은 커밋된 `openapi.json`의 `x-malgngo-file`이고, `Raw` 사용처 스냅샷은 `Raw`가 구현 전이라 없다 |
| 응답 타입 | 구현 | 기동 시 검사(6장). 변환 우회 `X(row)`·`type X sqlc.T`(`sqlc-conversion`), 날짜 응답 필드(`response-date`), 요청 문자열의 닫힌 형식과 `min=1` 금지(`request-field`), 공통 어휘의 금지 동의어·금지 접두어(`vocabulary`), 집계 열 이름의 `_count`·`_total`·`_sum` 접미사 금지(`query-convention`), 같은 표 응답 타입의 필드 일치(`response-type`) |
| model 시그니처 | 구현 | 첫 인자 `ctx`, 공개 메서드에 `any`·`map` 없음, `q`·`tx` 노출 금지(`model-signature`). DB 접근은 공개 메서드에서만, 콜백 ctx 사용, `q`·`tx` 보관 금지(`tx`). 문장 수로 `Read`·`Write`·`Tx`·`TxWith`를 강제하고 써야 할 메서드를 알려 줌(`tx.Audit`·`tx.Enqueue`·`tx.Event`는 쓰기 1로 셈), 중첩 검출(`tx-statements`, 8장). `Create`·`Update` 입력 구조체 규칙(`model-input`) |
| 쿼리 파일 | 구현 | 파일 이름이 테이블 또는 `report_`, 쓰기 대상 = 파일 이름, `report_`는 쓰기 0, `core_` 이름 금지, 이름 어휘, **허용 목록 밖의 문법·함수·cast 타입**과 스키마에 없는 이름, 생성된 쿼리를 검사기가 모두 읽었는지(`query-file`). 공통 규약(`query-convention`), 마이그레이션 문장 허용 목록·컬럼 타입·소유 값을 바꾸는 선언·SQLite `AUTOINCREMENT`(`migration-types`), 생성물의 `interface{}` 인자·행 필드(`generated`), 테이블 사슬(`table-chain`: `report_` 파일은 `Reports` 메서드까지) |
| 소유권 | 부분 | 선언 완전성·fail-closed 증명(`ownership`: column·via(선언한 외래 키의 전체 컬럼)·shared-read의 WHERE 증명, 소유 컬럼 타입·collation, 소유 표 간 복합 외래 키, `none` 사유; `credential:` 선언과 `ByCredential` 이름은 "코어가 로그인을 제공한다" 안내와 함께 위반), `Unscoped` 참조의 층 제한(`unscoped`: `api/admin`·`api/service`·`api/webhooks`·`worker`에서만, admin은 소유 증명 대신 직원 등급이, service는 키 범위가, webhooks는 서명이 접근을 정한다), 프로젝트 마이그레이션의 비밀번호·해시 열(`password`·`password_hash`·`passwd`·`pw_hash`·`hashed_password`·`pwd` 류, `credential-column`: 세션 토큰·API 키 같은 비슷한 비밀 열은 과잉 차단이라 막지 않는다), 예약 자원 폴더 `api/<대상>/auth`와 `api/admin/{staff,servicekeys,webhookendpoints,webhookdeliveries}`(`reserved-auth`), 소유 값의 출처 세션→`userID`→sqlc(`owner-source`). `via`의 수정·삭제 부모 서브쿼리만 서브쿼리 증명의 예외다. 소유 표의 LEFT JOIN은 오른쪽 별칭의 ON 소유 조건 한 모양만 인정한다. 객체 ID 입력은 `me`·`admin` 라우트가 경로 변수로만 받게 등록과 `object-id-input`이 거부하고(예외: 복합 외래 키가 보장하는 본문 `ref` 필드를 `ref-field`가 외래 키와 대조) "남의 객체 404"·"본문 참조 404" 시험이 덮는다 |
| 생성물 | 구현 | sqlc 재생성 대조(`generated`, sqlc 실행 파일이 없으면 "건너뜀" 경고), 엔진별 표준 `sqlc.yaml` 대조(`sqlc-config`), 복사본이 `Spec.Name`을 참조 프로젝트 이름 그대로 둠(`spec-name`), `gofmt` 불일치(`gofmt`), 프로젝트 문서의 `../…` 코드 포인터가 없는 경로이거나 복사 때 참조 프로젝트의 옛 이름(`malgngo-sample`·`cmd/sample`)이 남음(`doc-paths`), 컬럼 타입 허용 목록과 마이그레이션 DDL 제한(`migration-types`). `openapi.json` 대조는 `routetest.Run` |
| 역할×경로 매트릭스 | 구현 | `routetest.Run`이 로그인 라우트(코어 `me/auth/*` 포함) 401 전수와 공개 라우트 스냅샷(코어 인증 라우트는 코어가 시험하므로 자동 제외)을 돌리고 `AuthSmoke`가 인증 연결을 확인한다. admin 등급×경로 매트릭스 전수(`RoleMatrix`: 401·403 경계·허용, 직원 세션으로 `me` 401, 커밋된 `admin-matrix.txt` 일치)와 service 범위 매트릭스(`ServiceMatrix`·`service-matrix.txt`)도 같은 묶음이 돌리고, 등급 선언 모양은 `check` `admin-policy`가 본다 |
| 설정 | 부분 | `os`·`syscall`의 환경 변수 함수 금지(별칭 import·함수 값 포함, 코어에도 적용, 예외는 13장)(`env-access`). 시크릿 타입·운영 프로필은 `check`가 아니라 코어 설정 시험이 담당 |
| 보안 | 부분 | SQL 문자열 조립·직접 실행 금지(`sql-exec`). 의존성 취약점 스캔은 `check`가 아니라 게이트 스크립트 `docs/gate/vuln.sh`(취약점 DB 접속이 필요해 오프라인 `check`는 하지 않는다) |
| 실DB 테스트 | 구현 | `t.Skip*` 금지(호출·메서드 값 모두, `test-skip`), 프로젝트 시험이 `routetest.Run`을 `TestXxx`의 최상위 문장으로 호출(앞에는 선언·대입만, 빌드 제약·GOOS 접미어 파일 없음)하고 `TestMain`이 `m.Run()`을 부름(`test-suite`). 묶음이 실제로 도는지는 `go test -run TestStandardSuite -v`의 `--- PASS: TestStandardSuite/ListIsolation` 줄과 `go test -json`의 건너뜀 수로 확인(`-run` 필터 같은 프로세스 밖 조작은 정적으로 못 본다) |

**구현 8 · 부분 4**다. 부분 행은 실행할 때마다 `[경고 unimplemented] DESIGN 14장: <행 이름>: 부분 — <사유>`로 나오므로 `check` 통과가 부분 행의 보증은 아니다.

모든 검사기는 위반 샘플로 자기시험을 한다. SQL은 정규식이 아니라 **렉서(상태 기계)와 정해진 문법**으로 읽고, 해석하지 못하면 통과가 아니라 위반이다. SQL 파서가 아니라서 정상이지만 거부되는 모양이 있다(`WITH`·`UNION`, 서브쿼리 안의 소유 테이블, 소유 테이블과 같은 이름의 컬럼을 한정자 없이 쓰기, 여러 테이블 UPDATE·DELETE 등). 소유 검사가 받는 문법을 넓힐 때는 공격 시험을 먼저 더하고 실DB 차분 게이트를 다시 돌린다. 검사 이름과 `Options`는 호환 표면이다.

**검사의 한계**: 소유 인자에 넣는 값의 출처는 구문(세션 접근자 → 같은 이름의 매개변수)으로만 닫고 값 자체는 실행 시험 몫이다. `Unscoped`는 소유 증명 대신 층 제한(참조 금지)을 받는다. 함수·문법은 허용 목록이라 표 밖은 모두 거부한다(DB에 이미 있는 뷰·연산자 뒤에 숨은 함수는 검사기가 보지 못하지만 마이그레이션이 뷰·함수 생성을 막는다). DB 권한이나 RLS를 대신하지 않는다. `response-date`는 컬럼과 다른 이름의 필드에 `time.Time`으로 되돌린 값, date와 다른 타입이 같은 컬럼 이름을 쓰는 경우를 잡지 못한다.

**문장 수 규칙의 한계**(정적 계산): 분기 안의 호출은 모두 합산하므로 분기마다 쓰기가 하나씩인 코드는 `Write`가 아니라 `Tx`이거나 메서드를 나눈다. `for`·`range` 안의 호출은 2로 세어 `Write`는 불가이고 `Tx`·`Read`는 가능하다. 같은 함수를 두 번 부르면 두 번 세고, 재귀는 2로 센다. 콜백 안에서 만든 함수 리터럴을 여러 번 부르면 한 번으로 세는 과소 계산이 있다(코드 확인). 함수 값·인터페이스 호출에는 `q`·`tx`를 넘길 수 없다.

## 15. 테스트와 뼈대 시험
**테스트**: 실DB 기반이다(모든 `model` 메서드 테스트는 테스트 DB 풀로 `model.New`를 만든다). DB에 닿지 못하면 건너뛰지 않고 실패하며, 건너뛴 테스트는 0이다(`go test -json`으로 집계). **시험 대상 엔진은 환경 변수 `MALGNGO_TEST_ENGINES`(기본 `pg,sqlite`, 값은 쉼표로 구분)로 명시적으로 고른다.** 줄이는 것은 건너뛰기가 아니라 선택이고, 고른 엔진의 DB에 닿지 못하거나 모르는 이름(`mysql` 포함)이면 실패한다. 이 이름과 의미는 공개 동작이다. `dbxtest`와의 관계: 프로젝트가 쓰는 `dbxtest.New`는 프로젝트 sqlc 실행기 타입으로 엔진을 정한다. pgx면 `pg`가 선택돼 있어야 하고, `database/sql`이면 `sqlite`가 선택돼 있어야 한다(아니면 실패). 코어의 엔진 전용 시험 패키지는 `dbxtest.Main`으로 시작해, 그 엔진이 선택되지 않으면 패키지 시험을 실행하지 않고 그 사실을 출력한다(건너뜀이 아니다). 그래서 완전한 게이트는 기본 선택 이상으로 돌린다. 병렬 격리는 PostgreSQL은 테스트마다 별도 스키마(`dbxtest`, 이름 `t_<초 16진수>_<난수>`이고 시험 시작 때 30분이 지난 잔여 스키마를 지운다), SQLite는 임시 파일로 한다. 표준 시험 묶음은 코어의 `routetest.Run`이다: app.Main에 넘기는 같은 함수들로 앱을 조립하고 라우트 표에서 하위 시험을 만든다(`SuiteKeys`·`ListIsolation`·`Unauthenticated401`·`OthersObject404`·`OthersRef404`·`PublicSnapshot`·`OpenAPIMatchesCommitted`·`ResponseSchema`·`ResourcesRegistered`·`AuthSmoke`, admin은 `RoleMatrix`·`StaffOnMe401`·`AdminMatrixMatchesCommitted`·`AdminSmoke`, service는 `ServiceMatrix`·`ServiceMatrixMatchesCommitted`, webhooks는 `WebhooksRejectUnsigned`). 프로젝트는 픽스처(`Suite.Owned`)·본문(`Suite.Bodies`)·필수 쿼리 문자열(`Suite.Queries`, `"GET /경로": "q=hello"`)·공개 집합(`Suite.Public`)과, 필요할 때 공용 목록(`Suite.SharedLists`)만 쓰고, `check`가 `routetest.Run` 호출을 필수로 본다(도메인에 맞지 않는 프로젝트의 예외 절차는 없다, 16장). 응답이 스키마와 맞는지는 테스트에서 검사한다(런타임 검증은 하지 않는다). model 시험 DB(`dbxtest.New`)에는 `app.Spec`이 없으므로 `tx.Event`의 종류는 이름 규칙만 보고, 선언(`Spec.Events`) 대조는 `apptest`와 운영 조립이 한다.

**DB 런타임 계약 시험**: 실패한 문장·재시도·값·세션·마이그레이션 순서·콜백 이탈(패닉·취소)은 코어 `qa2/`의 계약·회귀 시험이 두 엔진에서 고정한다(단언을 약하게 만들지 않는다).

**검사기 차분 게이트**(상시): `check/difftest`(DB 드라이버를 쓰는 별도 모듈)가 검사기가 통과시킨 쿼리·마이그레이션을 두 엔진 실DB에서 실행해 남의 행이 보이거나 바뀌지 않는지, 허용 목록 항목마다 실DB로 확인한 정상 사례가 있는지, 소유 값을 바꾸는 선언이 실제로 행을 옮기는지 대조한다. `check`를 바꾸면 반드시 돌린다. `go test ./... ./check/...`에는 포함되지 않고, sqlc 실행 파일이 필요하다(외부 서버 환경 변수는 PostgreSQL 것 하나뿐이다).

**목록 격리(`ListIsolation`)**: 로그인 GET과 200으로 목록을 돌려주는 POST마다, 같은 픽스처를 다른 사용자로 다시 실행해도 내 응답이 바뀌지 않는지 본다. 목록은 그 사용자의 목록에 픽스처의 객체가 실제로 나타나야 확인한 것이다. **확인하지 못하면 실패다.** 그래서 목록이 있는 자원은 경로 변수가 없어도 픽스처가 필요하고, 픽스처는 받은 클라이언트로만 요청한다. 모든 사용자가 같은 것을 보는 라우트만 `Suite.SharedLists`에 `"METHOD 경로": "왜 모든 사용자에게 같은 목록인지"`로 적는다. **사유가 비면 실패**하고, 해당 라우트가 없는 항목도 실패한다. 여기 적으면 그 라우트의 격리 검사가 꺼지므로, 사유는 리뷰에서 확인하라고 코드에 남기는 것이다(사유의 옳고 그름은 기계가 판정하지 못한다). 한계: 목록이 아닌 응답(집계)은 내 응답의 변화만 보고, 픽스처가 만들지 않는 상태에서만 새는 필터, 쓰기 응답, 공개 라우트는 보지 않는다. 쿼리로 받는 객체 ID는 이 묶음이 실행하지 못하므로 등록이 거부하는 것으로 대신하고, 본문의 참조 ID(`ref` 태그)는 `OthersRef404`가 필드마다 남의 객체 id·없는 id(같은 404, 응답 본문도 같아야 한다)와 내 id(성공)를 실행한다. 참조 대상 자원의 픽스처가 없거나 본문이 JSON 객체가 아니어서 확인하지 못하면 통과가 아니라 실패다(9장 소유권 규칙 4). 경로 변수 없는 집계 자원(대시보드)은 다른 자원의 픽스처가 만든 객체가 집계에 나타나므로 자기 키가 필요 없다. **라우트별 픽스처** `Suite.OwnedFor["METHOD 경로"]`는 한 라우트의 시험(남의 객체 404·응답 스키마·읽기 라우트의 목록 격리)만 `Owned` 대신 쓰는 픽스처다. 자식이 있으면 부모 삭제가 409인 요구(하위 목록 격리는 자식이 필요하고 삭제 204는 자식이 없어야 한다)나 대기에서만 되는 전이처럼 한 픽스처로 동시에 만족되지 않는 경우의 공식 수단이며, 어떤 검사도 끄지 않는다(`SharedLists`와 다르다). `Suite`의 `Owned`·`OwnedFor`·`Bodies`·`Queries`에 라우트 표에 없는 키(오타·지운 라우트)가 있으면 실패하고 알 수 있는 키를 보여 준다.

**엔진 적합성 시험**: 엔진 무관 코드 한 벌(`internal/engine/enginetest`, 하위 시험 16종: `ReadWriteTx`·`ReadRejectsWrites`·`WriteAllowsOneStatement`·`NestedRejected`·`RollbackAndPanic`·`NotFoundAndConflict`·`ErrorNormalization`·`AffectedRowsAreMatchedRows`·`TimeRoundTrip`·`DateRoundTrip`·`ResponseTimesInDisplayZone`·`ConcurrentWrites`·`ReadHasNoCrossStatementSnapshot`·`ContextErrors`·`CoreMigrationsAndSQL`·`ConcurrentMigrations`)을 두 엔진 패키지가 호출한다. **샘플 엔진 행렬**: 샘플의 `engines/sqlite/`는 SQL과 sqlc 설정만 있는 변형이고 `engines/matrix.sh`가 저장소를 임시 폴더로 복사해 엔진별 `db/` 파일만 바꿔 끼운 뒤 sqlc 재생성 → `go vet` → `go test -race` → `check` → 바이너리 빌드를 돌리고, 종단 간(migrate up → serve → `/readyz` → 공개 라우트 200)은 SQLite는 항상, PostgreSQL은 전용 접속 주소(`MALGNGO_E2E_PG_URL`)를 줄 때만 돌린다. `internal/model`·`internal/api`·`cmd`는 바꾸지 않는다. Go 코드 복사본은 저장소에 두지 않으며(시간이 지나면 갈라진다) `engines/`는 샘플에만 있고 새 프로젝트는 지운다. 코어의 `docs/stageE/e2e.sh`는 두 엔진에서 실제 바이너리로 로그인 요청의 사용자 격리까지 확인한다.

**뼈대 프로젝트로 확인할 가정** — 엔진별 시험을 통과해야 그 엔진의 지원을 선언한다. 확인은 PostgreSQL 17.10·SQLite(modernc) 실DB다.
1. 제네릭 `dbx.DB[Q]`와 실행기 감싸기가 pgx와 `database/sql`(SQLite) 양쪽에서 성립하고, 트랜잭션 안에서 에러 정규화가 동작하는가 → **두 엔진 확인**: 트랜잭션 안 행 없음·유니크·외래키·교착·잠금 대기 초과 정규화, 콜백 재실행, 읽기 전용 거부, 중첩 거부, `Write` 둘째 문장 거부, `Read`가 문장 간 스냅샷을 주지 않고 `TxWith(ReadOnly+RepeatableRead)`는 주는 것, 동시 마이그레이션 한 번 적용, `TimeRoundTrip`(시각 왕복과 대소문자 구분)이 같은 시험 코드로 통과했다. pgx는 진짜 직렬화 충돌·`CopyFrom`·배치 결과의 정규화도 확인했다. SAVEPOINT는 미구현.
2. 요청·응답 구조체와 라우트 표에서 OpenAPI 자동 생성 → **확인**: 코어 자체 생성기(`openapi3gen`은 쓰지 않는다)가 결정적인 문서를 만들고, 표준 시험 묶음이 실제 응답을 스키마와 대조한다. 재귀 타입은 등록에서 거부한다.
3. 표준 `sqlc.yaml`이 시간·ID·NULL을 표준 타입으로 내는가 → **두 엔진 확인**: 허용 컬럼 타입 전부(NOT NULL·NULL)를 실제 `sqlc generate`로 만들어 `interface{}`·`sql.Null*`·`pgtype`이 없음을 확인했다. 허용 목록 밖 타입은 `check`가 막는다(9장). 미확인: NULL을 쓰는 쓰기(`sqlc.narg`).
4. 쓰기 대상 추출과 소유권 검사 → **구현·시험됨, 한계 있음**(14장): 공격 시험·해석 결과 골든과, 검사기가 증명한 쿼리만 실DB에서 실행해 남의 행이 보이거나 바뀌지 않는지 보는 차분 게이트(위)로 확인했다. `sqlc` 사용 검사는 `go/packages`로 동작한다.
5. 서버 저장 세션, `http.CrossOriginProtection` → **확인**: 로그인은 `apptest`(`Account`: 계정 + 실제 로그인)와 바이너리 종단 간(`e2e.sh`, 두 엔진: 실제 가입·로그인 HTTP)으로 확인한다. 인증 공격 시험(`app/authattack`: 열거 방지·세션 고정·속도 제한·CSRF·비밀번호 변경·정규화·동시 가입 등 두 엔진)이 코어 소유 인증의 행동을 고정하고, 프로젝트의 표준 묶음은 `AuthSmoke`로 연결만 확인한다. 속도 제한은 같은 DB의 두 인스턴스가 한도를 공유함(PostgreSQL)과 공유하지 않음(SQLite 메모리)을 종단 간으로 확인했다.
6. 한 프로젝트 규모(테이블 약 30개, 엔드포인트 약 100개)에서 `model` 파일 크기와 `Model` 조립 (미확인, 샘플은 작은 규모).
7. 성능: PostgreSQL 17.10 로컬 TCP에서 단일 SELECT의 `Read`는 직접 호출과 같은 1 왕복이고 처리량이 같은 수준이며(동시 32에서 0.96~0.99배), `Tx`는 3 왕복에 직접 호출의 약 0.33~0.39배이고, `Write`는 1 왕복 자동 커밋이다(계수 프록시로 확인). 읽기 3쿼리 `Read`는 3 왕복, 읽기 전용 `TxWith(RepeatableRead)`는 5 왕복이다. 시험 중 다른 부하가 있어 **재현 가능한 결론은 왕복 수와 읽기 경로의 직접 호출 동등뿐**이다. 쓰기 처리량 비율은 측정마다 뒤집혀 해석하지 않는다. **미확인**: SQLite의 처리량과 SQLite 값 보호 트리거의 쓰기 비용(호출당 지연만 측정), 쓰기 `Tx` 3 왕복의 LAN 지연 영향, 조용한 환경의 쓰기 벤치, `Tx`의 BEGIN+첫 문장 파이프라인(3→2 왕복, 미구현), 태그된 모듈을 `go.work` 없이 받아 쓰는 환경.
8. 변이 시험: 검사기 판정 핵심 파일은 목표 90%를 넘고 12개 파일 전체는 목표에 못 미친다. DB 계층은 핵심 경로(범위 선언 `docs/stageF/core-scope.py`)만 변이하고 생존 전부를 한 건씩 판정했다(`docs/stageF/mutation-judgments.tsv`). `route`·`auth`·`app`은 변이하지 않았다. 수치는 코어 `docs/stageF-report.md`.
9. 크기·한도·재시도 횟수 같은 수치(외부 자료 미검증, 실측 후 조정).
**추가 시나리오 시험**: ① 공유 비공개 함수와 `Unscoped` 패턴(웹훅과 `me`가 같은 부여 흐름) ② 웹훅 처리 중 프로세스 종료 후 재전송 시 정확히 한 번 반영 ③ 마이그레이션 뒤 이전 이미지로 롤백 기동 ④ 결제 흐름 중 클라이언트 끊김 시 반영 ⑤ 업로드 저장 후 DB 실패 시 고아 정리. ③은 "DB가 앞서도 기동·`/readyz` 200"을 시험으로 확인했다. ②·⑤의 기능(webhooks, 업로드)은 구현됐고 가까운 공격 시험이 있다: 웹훅 중복 배달(코어 `app/webhookattack`), 처리기 실패·끊긴 업로드의 고아 정리(`TestUploadCleanupAndQuota`·`TestGCPendingAfterTTL`). 다만 시나리오 문장 그대로(처리 중 프로세스 종료 후 재전송, 저장 후 DB 실패)의 시험인지는 확인하지 않았다(16장). ①·④는 실시 기록이 없다.

## 16. 미결
**A. 대표 결정 대기** — 본문은 구현이 택한 가장 단순한 해석을 따른다. 아래가 바뀌면 본문을 고친다.
- 비포인터 숫자·불리언에 `required` 금지(go-playground 관례와 다름, 존재 필수는 포인터에 `required`).
- `page.Query`의 `limit=0`은 에러가 아니라 기본값(생략과 같음).
- 스키마 앞섬 상한: DB가 앱 최대 버전보다 몇 버전 앞서든 기동한다(경고만). `Max+N` 상한을 둘지 미정.
- 사용자 정의 해석 타입(`UnmarshalJSON`·`UnmarshalText`, `time.Time` 제외) 금지: enum·ID 래퍼 타입과 충돌할 수 있다.
- `routetest`·`dbxtest`·`apptest`가 공개 패키지다(비시험 import는 `check`가 잡지만 컴파일은 막지 못함). 시험 보조 `sqlitetest`는 코어 내부다.
- `public` 대상의 해석 불가 ID: Int64 앱에서 숫자가 아닌 세션 ID는 `me`는 401, `public`은 익명으로 본다.
- 에러 종류 `Canceled`(499)를 구현에서 추가했다(나머지 8종은 설계 그대로). 유지할지 확정 필요.
- 세션 관리자(`internal/auth`)는 코어 내부라 `api`가 import할 수 없고 쿠키를 쓰는 것은 코어 소유 라우트뿐이다. `api`가 허용하는 코어는 `route`·`errs`·`page`·`obs`이고 대상 라우터는 자기 대상 것만이다(5장).
- 직원 등급 이름 `manager`(대안 `admin`), 직원 세션 없는 401을 감사에 남기지 않음, 감사 시작 줄 실패 시 503(감사 DB 장애가 관리 콘솔의 모든 쓰기를 막는다), 하위 명령 `staff`에는 부여 규칙이 없음(서버 밖 운영자 = DB 권한, 마지막 super 보호만 같다), 새 프로젝트 틀에서 admin을 걷어 냄.
- 직원 2차 인증을 prod 필수로 둔 것, 메트릭 노출 거부를 prod 한정이 아니라 모든 프로필에 건 것.
- 서비스 키·웹훅 발신 모두 `Spec.Admin` 필수(장비형 단독 앱은 키 발급 CLI가 없다), 쓰기 범위 키는 super만 발급, 웹훅 처리기의 쓰기 트랜잭션 하나 규칙(런타임 거부, `check`는 정적으로 잡지 않는다), 발신 포트 443 고정·회로 차단 문턱 10·최대 시도 8(설정 불가).
- 서비스 키의 범위 어휘가 라우트가 선언한 범위뿐이라 범위가 하나인 앱에서는 "범위가 모자란 키 403"을 실제 키로 만들 수 없다(발급이 400). 표준 시험은 범위를 뺀 키를 시험 전용 길로 만든다.
- 프로젝트가 코어 계정의 로그인 이메일을 읽는 공개 길이 없다: 사용자에게 메일을 보내려면 프로젝트 표에 주소가 있어야 한다. 계정 이메일 조회 표면을 둘지 미정.
- `adapters`는 `flow`에서만 import하므로 `deps`가 어댑터를 구성할 수 없고 어댑터는 `flow` 생성자가 만든다(참조 프로젝트가 이 모양의 정답 한 벌을 가진다: 어댑터가 `config.FromEnv()`로 자기 설정을 읽는다). 실제 업체 어댑터 프로젝트에서 재검토한다(대안: `deps`도 허용하되 `api→deps→adapters` 우회를 `adapters-layer`로 막음).
- `routetest.Run` 호출이 필수이고 표준 묶음이 맞지 않는 프로젝트의 예외 절차가 없다. 필요해지면 코어에 옵션을 추가한다.
- 검사 하위 명령이 `go run`으로 `check` 모듈을 부른다. 대안은 Go `tool` 디렉티브(`go tool malgngo-check`)이고 태그 환경을 검증할 수 있을 때 정한다. 새 검사는 한 MINOR 동안 경고로 시작하는 정책(`docs/VERSIONING.md` 제안)은 실제 프로젝트가 생긴 뒤 승인한다.
- 서버 바이너리가 두 엔진 드라이버를 모두 링크한다(PostgreSQL 전용보다 바이너리가 커진다). 장비형(SQLite 전용) 빌드가 생기면 빌드 태그(`nosqlite`) 도입을 검토한다.
- 풀 분할 기본값(읽기 몫 = 합계의 절반 올림)이 적절한지는 읽기:쓰기 비율이 있는 실제 워크로드로 확인하고 `APP_DB_READ_CONNS`로 조정한다.
- 쓰기 `TxWith`는 기본이 아닌 `Isolation` + 쓰기 1개 이상이면 쿼리가 1개여도 허용한다(직렬화가 필요한 단일 문장 쓰기를 허용하려는 해석).
- **MySQL은 첫 정식 범위 밖이다**(결정): 정식 지원 엔진은 PostgreSQL·SQLite 둘이다. 마지막으로 MySQL을 포함해 검증한 상태는 코어·샘플 저장소의 태그 `mysql-included-g6`이고, 복원이 필요하면 그 상태를 기준으로 한다.
- `check`의 모든 실행이 미구현 행 경고를 출력해 소음이 크면 요약 한 줄로 줄일 수 있다.
- 모듈 경로(`github.com/hopegiver/...`, 개인 계정 경로이고 모든 import에 묶임)·라이선스·태그(코어와 `check/vX.Y.Z`·`aws/vX.Y.Z`): 태그 전에 확정한다. `go.work` 사용 시 프로젝트 `go.mod`에 코어 `require`를 넣으면 해석이 실패했다(로컬은 `go.work` + require 없음, 릴리스는 태그 + `go mod tidy`). 정식 모듈 배포 시험은 미확인.
- 공개 API 동결(v0.1 태그)과 호환 정책 문서(`dbxtest`의 엔진 선택 규칙 `MALGNGO_TEST_ENGINES`와 `check` 검사 이름 포함): 공개 표면 축소(3장)와 `APP_ENV` 필수화(13장)는 끝났다. 남은 것은 아래 E의 일관성 실험 반영, 정책 승인, 태그 전 재감사 1회다.

**B. 아직 구현되지 않은 것** — `Raw` 라우트 종류(사용처가 생길 때 정한다), `route.Timeout` 옵션, SAVEPOINT, 이메일 인증·비밀번호 재설정·계정 삭제·가입 훅(동결 후 `Spec.Auth` 의 선택 필드로 추가), SQLite 백업, SQLite 마이그레이션 자동 실행 옵션, `Tx`의 BEGIN+첫 문장 파이프라인(3→2 왕복), `deprecated-usage` 검사, `shared-read`의 실DB 시험. 그리고 구현된 기능의 후속 후보:
- 관리자·감사: 감사 보존 정리의 자동 주기 실행(지금은 `audit prune`을 운영자가 정기 실행), 직원 비밀번호 재설정 라우트(지금은 하위 명령 `staff set-password`), 직원 세션의 별도 만료 설정, 관리 콘솔 IP 허용 목록, 2차 인증 WebAuthn·패스키, 감사 체인 외부 전송(WORM·원격 로그)·자동 앵커, 큰 감사 표의 verify를 작업으로.
- 작업 큐: cron 식, dead 작업 조회·재실행 라우트, 작업 페이로드의 비밀 필드 정적 검사(`check` 후보).
- 파일: Range·이어 받기, S3 `files.Store` 구현(서명 URL 연결), presigned PUT(`aws/s3`), 업로드 목록 라우트, admin 소량 즉시 CSV.
- aws: 인스턴스 역할 자격 증명(IMDS), KMS GenerateMac. 실 AWS 첫 호출 확인은 미실시(사람 확인 절차 `aws-live-check.md`).
- 관측: 스팬 기록·OTLP 내보내기·샘플링, 관리 리스너 TLS, 외부 호출 지표, SLO 대시보드.
- 서비스 키·웹훅: mTLS·요청 서명(키 소지 증명), 서비스 키 발급 하위 명령, 객체 단위 키 권한, Ed25519 웹훅 서명, 발신 포트·문턱 설정, 발신 순서 보장 옵션, 웹훅 처리기 쓰기 트랜잭션 하나 규칙의 정적 검사.

**수용한 한계** (지금은 고치지 않는다)
- 서브쿼리·`EXISTS` 안의 소유 테이블(`via` 수정·삭제의 부모 서브쿼리 한 모양 제외)은 거부하고 CTE·`UNION`은 문법에 없다. 실제 프로젝트에서 자주 막히면 어느 모양을 증명 대상으로 넓힐지 다시 평가한다.
- Go 표준 라이브러리의 context 에러는 `errors.Is(err, errs.Unavailable)` 같은 비교에 맞지 않는다. 계약은 `errs.KindOf`다(`dbx`를 지난 에러는 두 방법이 같다).
- `net/http`가 요청 해석 단계에서 내는 400·431·501은 에러 봉투·보안 헤더가 없다(12장).
- 고정값: DB 접속·확인 10초(설정 불가), 운영 프로필의 신뢰 프록시 접두 길이는 7 이상, 정수 검증 값의 크기는 2^53 이하.
- 요청 본문 최상위의 `null`은 `{}`로 본다.
- 값을 직접 넣는 INSERT로 지운 id를 다시 쓰는 길은 두 엔진 모두에 있고 막을 수 없다(9장 ID 재사용 방어는 DB가 만드는 id에 한한다).
- PostgreSQL 시작 파라미터(`TimeZone` 등)가 `ALTER ROLE`·`ALTER DATABASE` 설정보다 우선한다는 것은 문서 지식이고 실서버 설정을 바꿔 확인하지 않았다(시험은 값이 코어가 보낸 것임만 본다). 시작 파라미터를 거부하는 PgBouncer 트랜잭션 모드 구성은 기동이 실패한다.
- PostgreSQL 14 미만은 시험하지 않았다(낡은 서버 거부는 중계기로 확인). 서로 다른 코어 버전의 동시 `migrate up`(롤링 배포)에서 PostgreSQL 잠금 키가 같은지도 확인하지 않았다.
- 공개 시그니처에 내부 타입이 나오는 곳이 남아 있다: `route.Registry`(엔진 타입의 별칭, 메서드 없음)·`me.Session`(`BindID`는 엔진이 부르는 메서드라 공개로 보인다)·`app.Spec.UserID`. 프로젝트가 정답 모양으로 쓰려면 이름을 불러야 하는 곳(`register func(*route.Registry, D)`)이라 남겼다. 원시 SQL 실행기와 서버 설정을 돌려주거나 받는 함수는 모두 내부로 옮겼다.
- `v0.1` 태그 전에는 CHANGELOG를 만들지 않는다.

**E. 일관성 실험 뒤 재평가할 결정** — 격리를 닫으려고 정상 업무를 막은 구조 선택이다. 실제 프로젝트에서 자주 막히면 아래 대안을 PM 결정으로 다시 평가한다(그 전에는 바꾸지 않는다).
- `me` 라우트의 쿼리 객체 ID(`?project_id=5` 필터)·일괄 `ids` 금지: 경로 변수나 한 건씩으로 바꿔야 하고 쿼리의 ID 목록은 표현할 수 없다. 본문의 참조 ID는 단일이든 다대다의 `[]int64`든 복합 외래 키가 보장하고 `ref` 태그로 선언하면 받는다(9장 규칙 4). 쿼리 필터와 `ids`는 시험 묶음이 남의 ID로 실행하는 방식이 필요하나 선언을 빠뜨리면 시험이 그 입력을 모르는 약점이 있어 택하지 않았다.
- 소유 값의 출처 구문(`owner-source`): `uid := s.UserInt64()` 후 `uid`로 넘기기, 계산한 소유자 값, `userID`가 아닌 이름의 매개변수는 거부한다(이름 규약에 기댐).
- 소유 표 간 외래 키: 복합 외래 키와 부모 `UNIQUE (id, user_id)`가 필요하고 `via` 표 밖 소유 표로의 FK, `column`→`via` FK는 불가하다.
- `none` 표: 사유 필수, 소유 컬럼 이름의 컬럼·소유 표로의 FK가 있으면 불가(공용 표만).
- 소유 컬럼의 타입 제한(`integer`·`smallint`·`numeric`·`real` 등 불가)과 `COLLATE` 금지.
- `Unscoped` 참조의 층 제한: `deps`·`cmd`·`api/me`에서 래퍼를 포함해 참조할 수 없고 `reflect`·템플릿·`plugin`을 import할 수 없다.
- 시험 파일의 모양 제한: `routetest.Run` 앞의 호출·조건, 빌드 제약·GOOS 접미어 파일, `Skip*` 값 참조 금지.
- 하위 자원 이름 한 모양: 두 단어 동사 파일(`mark_read.go`)·밑줄 Go 이름 불가(한 단어 동사나 하위 자원으로 모델링).

**C. 제안(일관성을 위해 문서·규칙으로 정할 후보)** — 에러 생성 방식 하나(`errs.NotFound` 값 또는 `errs.Invalid.Field(name, rule)`, 자유 문구 축소)·`:execrows` 0행 NotFound 헬퍼(`dbx.One` 류, 현재 샘플은 로컬 헬퍼)·쿼리 함정 린트(`deleted_at is null` 등).

**D. 기존 미결**
- 개인정보 접속기록 고시의 요구 범위(원문 대조 미확인). 감사 보존 기간은 `APP_AUDIT_RETENTION`(기본 2년·하한 1년)과 `audit prune`으로 정했고(10장), 정기 실행 절차는 OPS.md.
- 로컬 디스크 저장은 코어 내부 `internal/files`의 `Disk`(`os.Root`, `adapters` 아님)로, S3는 `aws/s3` presign(GET·POST)으로 정했다. `files.Store`의 S3 구현(내려받기 서명 URL 연결)은 후속(B).
- 웹훅 처리 중 종료 후 재전송·업로드 저장 후 DB 실패 시나리오(15장 ②·⑤)를 문장 그대로 시험할지.
- 로그인 주체(계정·사용자 ID)는 코어 소유 표 `core_accounts`가 가진다(프로젝트에 `users` 표가 없다). 사용자 삭제는 프로젝트 데이터 삭제와 같은 트랜잭션 감사 대상이라 가입 훅과 같은 확장 지점(동결 후)으로 둔다: 지금은 운영자가 `account disable` 로 막는다.
- 그 밖의 세부 수치(크기 상한, 커서 한도)는 뼈대 시험 후.

## 17. 참고만 하는 것
- malgn-go: 응답·세션·헤더 규칙·`malgn check`·스키마 격리 구현을 참고한다. 코드는 고치지 않고 `malgngo-core`를 새로 만든다.
- k-campus: URL 구조·OpenAPI 요청 검증·정책 매트릭스·결제 완료 흐름(웹훅과 사용자 경로 공유, 같은 트랜잭션 멱등)을 참고한다. 구조를 맞추려고 바꾸지 않는다.

## 18. 후속 (이번 범위 밖)
- **멀티테넌트**: `tenant_id` 컬럼 방식은 쓰지 않는다. 스키마 단위를 먼저 검토하고(요청의 테넌트로 `dbx`가 연결의 스키마를 묶으면 `model` 코드가 바뀌지 않는다, PostgreSQL 전제), DB 단위는 그다음이다. `malgngo-core`에 넣지 않고 선택 모듈로 얹는다.
- 프런트(Nuxt) 구조, 장비형 운영 세부, 기존 저장소 이전 계획, 운영 문서(OPS.md).
- 구현된 기능(관리자·감사·작업 큐·파일·aws·관측·서비스 키·웹훅)의 후속 후보는 16장 B에 모았다.
