**종합 판정: 보류.** 구조의 방향(대상별 헬퍼, 실행기 감싸기, 기동 시 검사, 라우트 표 기반 자동 시험)은 유지할 가치가 있다. 그러나 공개 API가 ① 정책·응답 검사를 우회하는 길을 그대로 열어 두고 있고 ② PostgreSQL(pgx) 타입이 거의 모든 공개 시그니처에 박혀 있다. 그래서 v0.1로 확정하면 두 가지 중 하나를 피할 수 없다. 나중에 호환을 깨거나, 우회로를 영구히 안고 가는 것이다. 아래 "확정 전에 반드시 바꿔야 할 공개 API" 목록을 반영한 뒤 다시 판정하기를 권한다.

감사자: Opus(독립). 대상: `~/workspace/malgngo-core`, `~/workspace/malgngo-sample`(P1). 기준: `go-ai-first/DESIGN.md`. 원본은 수정하지 않았다. 실험은 모두 스크래치 사본(`.../scratchpad/w/`)에서 했다. DB는 `malgngo_test`만 썼고 기존 하네스(테스트마다 스키마)를 그대로 썼다.
기준선 확인: 원본에서 `go vet ./...`와 `gofmt -l .`는 깨끗했다. `go test -race -count=1 ./...`는 core·sample 모두 통과했다(Go 1.27.3).

---

## 0. 핵심 원칙 4개 대비 판정

| # | 원칙 | 판정 | 근거 요약 |
|---|---|---|---|
| ④ | **프로젝트 간 일관성(최우선)** | **부분 충족** | 폴더·이름·정책 인자·상태 코드·에러 봉투는 기계가 강제한다. 다만 tags 실험에서 스스로 고른 지점이 18곳이었고, 그중 강제된 것은 5곳뿐이다(§1.3). 404·401 매트릭스 시험과 픽스처는 코어가 아니라 **프로젝트 시험 파일에** 있다. 라우트 등록 누락은 어디서도 잡히지 않는다(실행 확인). |
| ① | 단순·명료·보안 | **부분 충족** | 핸들러 모양은 단순하다(`func(ctx, s, in) (out, error)`). 하지만 "끌 수 없는 보안"은 성립하지 않는다. 공개 `route.Handle`로 무인증 me 라우트를 만들었고(실행: 401 대신 200), 정의 타입 `type TagRow sqlc.Tag`로 응답 검사를 통과해 `UserID`를 노출했다(실행). `route.Config.SkipLayoutCheck`와 `ForbiddenPkgs` 비어 있음은 꺼진 상태가 기본이다. prod에서도 서버 타임아웃 0이 통과한다(실행). |
| ② | AI의 속도·완성도·효율 | **부분 충족** | 엔드포인트 5개짜리 자원 하나를 비시험 손 파일 11개·약 270줄로 추가했다. 에러 메시지는 대부분 고칠 방향을 알려 줬다. 하지만 CLAUDE.md 절차만으로는 끝낼 수 없었다. ownership.yaml, `model.go` 조립, `api/routes.go` 등록, 시험 픽스처 2곳은 문서에 없고 실패하거나 memos를 복제해 보고서야 알았다(§1). |
| ③ | 유지보수·확장성 | **미충족** | `dbx.DBTX`(pgconn·pgx 타입), `dbx.Connect`/`DB.Pool()`(`*pgxpool.Pool`), `auth.NewManager`, `server.Options.Pool`, `migrate.Up/Version`이 모두 pgx 타입을 공개 시그니처에 담고 있다. DESIGN 1·10장의 MySQL·SQLite(`database/sql`)를 추가하면 이 시그니처가 모두 바뀐다. `route` 엔진 내부(`Spec.Skip`·`RouteInfo` 필드·`Rules`)와 `check`의 검사기 함수 20여 개도 공개돼 있어 호환 부담이 큰 표면이다. |

**종합 판정이 '보류'인 이유는 ③과 ①이다.** ③은 지금 바꾸지 않으면 반드시 호환을 깨게 된다. ①의 우회로는 공개 API를 줄여야 막힌다. ④와 ②는 문서와 코어 시험 도우미만 보강하면 크게 좋아진다.

---

## 1. 신입 AI 실험: `tags`(소유자 있음) me CRUD 추가

조건: 사본에서 샘플 `CLAUDE.md`(새 엔드포인트 절차 한 줄)와 `docs/README.md`(링크 3개)만 기준으로 삼았다. 막히면 기존 memos 코드를 참고했다. 이것이 실제 AI의 행동과 같기 때문이다.

### 1.1 만든 것과 줄 수 (실측 `wc -l`)
| 구분 | 파일 | 줄 |
|---|---|---|
| 손 | `db/migrations/0002_tags.up.sql` | 7 |
| 손 | `db/ownership.yaml` | +1 |
| 손 | `db/queries/tags.sql` | 14 |
| 손 | `model/tags.go` | 83 |
| 손 | `model/model.go`(필드·조립) | +2 |
| 손 | `api/me/tags/` routes·types·create·get·list·update·delete | 14+15+22+22+28+23+19 = 143 |
| 손 | `api/routes.go`(import·호출) | +2 |
| 시험 | `api/api_test.go` `ownedFixtures`·`validBodies` | +9 |
| 생성 | `db/sqlc/tags.sql.go` 124, `openapi.json` 재생성 | — |

memos 대비 비교: 파일 구성은 같다(동작당 파일 하나 + routes·types, archive만 없음). 함수 이름 패턴(`list/create/get/update/del`, `XxxRequest`, `toX`)과 쿼리 이름(`TagsInsert/Get/List/Update/Delete`)도 같다. 줄 수는 model 83 대 97(archive 제외 시 거의 같음), api 143 대 171(archive 19 제외 시 152)이다. **닮은 이유는 규칙이 아니라 복제다.** 쿼리 이름의 `Tags` 접두어만 검사기가 강제하고, `Insert` 대 `Create`, `Get` 대 `ByID`, `del` 같은 이름은 memos를 베꼈기 때문에 같아졌다.

### 1.2 진행 중 만난 신호
| 단계 | 일어난 일 | 메시지가 방향을 알려 줬나 |
|---|---|---|
| 검사기 | ownership 선언 누락 | 예: `[ownership] ownership.yaml: 마이그레이션의 테이블 tags 의 소유 선언이 없음`. 다만 파일 서식은 파일 첫 줄 주석으로만 알 수 있다. |
| 시험 | 404 픽스처 누락 | 예: `GET /tags/{id}: 남의 객체 404 테스트 픽스처가 없음(ownedFixtures["tags"])` |
| 시험 | openapi 불일치 | 예: 재생성 명령까지 알려 준다. |
| 시험 | 내 픽스처가 매 라우트마다 같은 이름으로 생성되어 UNIQUE 409 → id 0 | **아니오.** 메시지가 `남의 요청 뒤 소유자 객체가 변경됨(404)`라서 원인(픽스처 생성 실패)과 다른 곳을 가리킨다. 하네스가 픽스처 생성 실패를 검사하지 않는다(`api_test.go` `ownedFixtures` 사용부). |
| 없음 | `api/routes.go`에 `tags.Routes` 등록을 빠뜨림 | **아무것도 실패하지 않는다**(실행: build·검사기·시험 모두 ok). 패키지가 죽은 코드로 남는다. |

### 1.3 스스로 골라야 했던 지점 (원칙 ④ 근거)
| 지점 | 내가 고른 값 | 다른 선택지 | 강제 여부 |
|---|---|---|---|
| 마이그레이션 번호·이름 | `0002_tags` | — | 형식만 강제(`migrate.go:27`) |
| 컬럼 구성(updated_at·soft delete 여부) | updated_at·deleted_at 없음 | memos처럼 둘 다 | 없음 |
| 유니크 제약 | `UNIQUE(user_id,name)` | 없음 | 없음(→ 409 자동 매핑) |
| ownership 서식 | `tags: user_id` | `shared-read` 등 | 서식은 강제, 선택은 판단 |
| 쿼리 접미어 | Insert/Get/List/Update/Delete | Create/ByID/Find… | **접두어만** 강제(`queries.go:93`) |
| `RETURNING *` 대 컬럼 나열 | `*` | 명시 | 없음 |
| 커서 파라미터 이름 | `before_id`, `max_rows` | `after`, `lim` | 없음 |
| 수정 후 반환 | `:execrows` + 재조회 | `:one RETURNING` | 문서(8장)만, 검사 없음 |
| model 메서드 이름·인자 순서 | `Create(ctx,userID,…)` | `Add`, 구조체 인자 | 관례(9장 4)만 |
| 커서 해독 위치 | model | api | 없음 |
| 갱신 메서드 | PUT | PATCH | 없음 |
| 핸들러 함수 이름 | `del` | `remove`, `deleteTag` | 없음 |
| 요청·응답 타입 이름 | `CreateRequest`, `Tag`, `toTag` | `CreateTagReq` | 없음(문서 예시만) |
| 검증 수치 | `max=40`, `limit max=100`, 기본 20 | 임의 | 상한 존재만 강제(`dbx.MaxLimit` 500) |
| 사용자 ID 변환 | `s.UserInt64()` | `s.UserID` 파싱 | 없음(DESIGN 예시와 다름) |
| 상태 코드 | 자동(201/200/204) | — | **강제** |
| 에러 종류 | 0행 → `errs.NotFound` | Invalid 등 | 문서(8장)만 |
| 시험 배치 | api 픽스처만, model 시험 없음 | model 시험 추가 | **model 시험 필수 아님**(검사 없음) |

18곳 중 강제된 것은 상태 코드, 쿼리 접두어, ownership 서식, 마이그레이션 이름 형식, 404 픽스처 존재의 5곳이다. 나머지 13곳은 memos를 베끼면 같아지고, 베끼지 않으면 프로젝트마다 갈린다.

### 1.4 일부러 위반했을 때 어디서 잡히나 (실행 결과)
| 위반 | 컴파일 | 검사기(`TestProjectChecks`) | 기동(Registry) | 시험 |
|---|---|---|---|---|
| V1 api에서 `sqlc.New` 참조 | 통과 | **잡음** `[sqlc-usage] …get.go:17: sqlc 함수·메서드 호출 금지: New` | — | 통과 |
| V2 `TagsGet`에서 소유 조건 삭제 | **실패**(Params 타입 사라짐) | 잡음(인자에 user_id 없음) | — | — |
| V2b 소유 조건을 `id=$1 OR user_id=$2`로 | 통과 | **통과(미탐)** | 통과 | **잡음**: 404 시험 `남의 객체 요청이 200` |
| V3 응답에 `sqlc.Tag` 직접 사용 | 통과 | 통과 | **잡음**(메시지 우수: "응답용 타입을 api 에 따로 정의하고 toX 로 복사하세요") | 잡음 |
| V4 `type TagRow sqlc.Tag`로 반환 | 통과 | 통과 | **통과(미탐)** | openapi 재생성 후 **전부 통과**. openapi.json에 `"UserID"`가 나타남 = 소유자 ID 노출 |
| V5 api에서 `route.Handle` 직접 호출 + 가짜 authn(Skip=1) + `pgxpool` import | 통과 | **통과(미탐)** | 통과(Skip=2이면 layout 검사가 잡지만 Skip=1로 바로 우회) | **프로젝트의** `TestAllMeRoutesRequireLogin`만 잡음(`인증 없이 200`) |
| V6 model에서 `t.db.Pool().Exec("…'"+name+"'")` 문자열 조립 SQL | 통과 | **통과(미탐)** | 통과 | 통과 |
| V7 model에서 `config` import | 통과 | 잡음 | — | — |
| V8 라우트 등록 누락 | 통과 | 통과 | 통과 | 통과(침묵) |

결론: 정상 경로의 실수(V1·V2·V3)는 잘 잡히고 메시지도 좋다. **의도치 않게 쓰기 쉬운 변형(V2b·V4·V6·V8)과 공개 API를 통한 우회(V5)는 코어 장치로 잡히지 않는다.** 404·401 시험이 최종 방어지만, 그 시험은 코어가 아니라 프로젝트가 복제한 파일에 있다.

---

## 2. Critical

**C1. 정책 필수 원칙을 공개 API로 우회할 수 있다** [`route/route.go:102-113`, `route/route.go:31`, `route/route.go:324`]
- 근거: V5(§1.4). api 패키지가 `route.Handle(reg, route.Spec{Target:"me", Policy:"login", Skip:1}, 가짜authn, h)`를 호출했다. 검사기, layout 검사, Registry 검사를 모두 통과했고, 무인증 `GET /api/v1/me/tags/evil`이 200을 돌려줬다. 라우트 표에는 `Policy:"login"`으로 기록돼 OpenAPI·매트릭스가 거짓 정보를 갖는다. `Config.SkipLayoutCheck`도 공개 필드라 프로젝트가 켤 수 있다. `Registry.Fail`·`Spec.Skip`도 내부 장치인데 공개돼 있다.
- 권고: 엔진을 `route/internal/engine`으로 옮기고, 대상 패키지(me·public·admin·webhooks)만 그것을 쓴다. 프로젝트가 import할 수 있는 것은 `route.Registry`(생성·Handler·OpenAPI·읽기 전용 라우트 표)와 `NoContent`뿐이어야 한다. `SkipLayoutCheck`는 코어 내부 시험 옵션(비공개 생성자)으로 바꾼다. 검사기에도 "api가 `route` 엔진 심볼을 참조하면 위반"을 추가한다.

**C2. 응답 타입 검사가 정의 타입 한 줄로 뚫리고, 기본값이 fail-open이다** [`route/typecheck.go:19-31`, `route/route.go:29`]
- 근거: V4. `type TagRow sqlc.Tag`는 PkgPath가 api라서 통과한다. sqlc의 `emit_json_tags:false` 때문에 필드 이름 그대로 `UserID`가 응답·OpenAPI에 나간다. `SqlcUsage`는 타입 사용을 허용하므로 검사기도 통과한다. `ForbiddenPkgs`의 기본값은 빈 목록이라 설정을 빠뜨리면 검사 자체가 꺼진다(코드 확인: 루프 대상이 없음). `json.Marshaler`를 구현한 타입이나 `json.RawMessage`도 내용을 검사하지 못한다(코드 확인, 미실행).
- 권고: (a) 구조체 타입이면 `t.Field(i)` 집합이 금지 패키지 구조체의 필드 집합과 같은지, 또는 `ConvertibleTo(금지 타입)`인지 본다. 금지 패키지의 모든 이름 있는 타입을 미리 모아(검사기가 go/types로) 변환 가능성을 비교한다. (b) `SqlcUsage`에 "sqlc 타입을 underlying으로 하는 타입 선언 금지"와 "sqlc 타입으로의/로부터의 변환 금지"를 추가한다. (c) `ForbiddenPkgs`의 기본값을 표준 접미어 `/internal/db/sqlc`로 둔다. (d) `MarshalJSON`을 가진 응답 타입은 등록을 거부한다(`any` 금지와 같은 이유).

**C3. 엔진 중립이어야 할 공개 시그니처가 pgx에 묶여 있다** [`dbx/dbx.go:21-25,35,82,87`, `auth/auth.go:34,39`, `server/server.go:32`, `migrate/migrate.go:82,146`]
- 근거: `DBTX`는 `pgconn.CommandTag`와 `pgx.Rows`를 반환한다. `Connect`와 `DB.Pool()`은 `*pgxpool.Pool`을 반환한다. `NewManager`, `server.Options.Pool`, `migrate.Up/Version`은 `*pgxpool.Pool`을 받는다. `database/sql` sqlc의 DBTX는 `ExecContext/PrepareContext/QueryContext/QueryRowContext`라서 같은 `dbx.DBTX`·`New[Q]` 시그니처로는 수용할 수 없다. DESIGN 10장 "엔진별 구현 pg·mysql·sqlite"를 지금 구조에 더하면 이 공개 이름들이 모두 바뀐다.
- 권고: 지금 결정한다. 제안은 `dbx/pg`(현 구현)와 앞으로의 `dbx/mysql`, `dbx/sqlite`에 엔진 구현을 두고, 코어의 다른 패키지(auth·server·migrate)는 `dbx.Engine` 같은 좁은 인터페이스를 받는 것이다(Ping, 스키마 버전, 코어 SQL 실행기, Tx 시작). 프로젝트 쪽 `dbx.DB[Q]`·`Tx[Q]`·`Page[T]`는 엔진 중립 패키지에 남긴다. `DB.Pool()`은 공개에서 뺀다(C4).

**C4. `dbx` 밖 직접 실행과 SQL 문자열 조립이 모든 관문을 통과한다** [`dbx/dbx.go:87`, `check/imports.go:98-107`]
- 근거: V6에서 model이 `t.db.Pool().Exec("DELETE … '"+name+"'")`를 했는데 검사기·시험을 모두 통과했다. pgx를 import하지 않아도 메서드 반환값으로 쓸 수 있다. V5에서는 api의 `pgxpool` import도 통과했다. api 행에는 DB 드라이버 금지가 없다. DESIGN 12장 "문자열 조립 금지, `dbx` 밖 직접 실행 금지"와 14장 "SQL 문자열 조립 금지" 검사기는 구현돼 있지 않다.
- 권고: `Pool()`을 없애고 readyz·migrate에는 코어 내부 경로로 넘긴다. api·worker·flow 행에도 `dbDrivers` 금지를 적용한다. 프로젝트 전체에서 `Exec/Query/QueryRow`의 첫 SQL 인자가 상수가 아닌 경우를 찾는 검사기를 추가한다(`go/types`의 상수 여부로 판정 가능).

---

## 3. Major

**M1. 검증 태그 의미가 이름과 다르다(0값이면 min·oneof를 건너뜀)** [`route/decode.go:342-353`]
- 근거(실행): `Qty int validate:"min=1,max=10"`에 `{"qty":0}`, `oneof=a b`에 `""`, `min=3`에 `""`가 모두 201로 통과했다. go-playground/validator의 의미(0도 min 검사, `omitempty`가 있을 때만 건너뜀)와 다르고 OpenAPI(`minimum:1`)와도 어긋난다. 같은 실험에서 `{"QTY":5,"NAME":"abc"}`(대소문자 무시)도 통과했고, 중복 키 `{"qty":5,"qty":0}`는 마지막 값이 채택됐다. `Content-Type: application/jsonfoo`도 통과했다(`HasPrefix`, `decode.go:179`).
- 권고: 0값에도 min/max/len/oneof를 적용하고, 선택 필드는 포인터로 표현하게 한다(태그 목록은 닫힌 채 유지). JSON 키는 대소문자를 구분하고 중복 키를 거부한다(`encoding/json/v2`의 기본 동작 또는 사전 토큰 검사, Go 1.27의 v2 가용성은 미확인). media type은 `mime.ParseMediaType`으로 정확히 비교한다. 태그와 타입이 맞지 않는 조합(`email`을 int에)은 등록 시 거부한다(`checkRules`는 현재 타입을 보지 않는다).

**M2. 재귀 요청 타입이면 등록 단계에서 프로세스가 죽는다** [`route/decode.go:301-319`]
- 근거(실행): `type Node struct{ Children []Node }`를 본문에 두고 등록했더니 51초 뒤 `signal: killed`가 났다. `checkRules`에 방문 집합이 없다(`checkResponse`에는 있다). 응답 쪽 openapi3gen의 재귀 처리는 미확인이다.
- 권고: `seen` 집합을 넣거나 재귀 타입을 명시적으로 거부한다. 중첩 깊이·원소 수 상한도 정한다(본문 1MiB 안에서도 깊은 중첩은 CPU를 쓴다).

**M3. prod 안전 검사가 타임아웃·CORS·기본 시크릿을 보지 않는다** [`config/config.go:131,141-147,151-166`]
- 근거(실행): `APP_ENV=prod`에 `APP_HEADER_TIMEOUT=0s`, `APP_READ_TIMEOUT=0s`, `APP_WRITE_TIMEOUT=-1s`, `APP_REQUEST_TIMEOUT=0s`, `APP_CORS_ORIGINS=*`를 줬는데 `Err()=nil`이었다. 0은 net/http에서 "제한 없음"이라 slowloris가 열린다. `CORSOrigins`는 읽는 코드가 없어 `*` 검사가 죽은 코드다. 샘플은 `cfg.RequestTimeout`을 Registry에 넘기지 않는다(`malgngo-sample/cmd/sample/main.go:112`, `internal/api/routes.go:25-28`). 그래서 `APP_REQUEST_TIMEOUT`은 효과가 없다. `MaxHeaderBytes`는 설정되지 않아 기본 1MB다(`server.go:57-61`).
- 권고: 모든 타임아웃에 하한(>0)과 상한을 두고 prod에서는 기본값 미만을 거부한다. CORS를 실제로 로드·적용하든지 필드를 삭제한다. `route.Config`는 `config.Server`에서 만들어지게 한다(값이 두 군데서 정해지지 않도록). `MaxHeaderBytes`를 기본값으로 명시한다.

**M4. 에러 종류 집합이 열려 있어 상태 0 패닉이 날 수 있다** [`errs/errs.go:10`, `route/route.go:270-273,297,316`]
- 근거(실행): `route.WriteError(w, r, errs.New(errs.Kind("teapot"), ""))`가 `invalid WriteHeader code 0`으로 패닉했다. 라우트 안에서는 패닉 복구가 다시 500을 써서 가려진다.
- 권고: `kindStatus`에 없는 종류는 Internal로 바꾼다. `Kind`를 비공개 필드를 가진 구조체 등으로 바꿔 코어 밖에서 만들 수 없게 할지 지금 결정한다(나중에 바꾸면 호환이 깨진다). 413·415는 `statusErr`가 아니라 종류 집합 또는 `route` 내부 종류로 문서화한다.

**M5. 소유권 규칙 3과 규칙 2 일부가 비어 있다** [`check/ownership.go:164-190`, `check/run.go`]
- 근거: `Unscoped` 전파와 "me·public은 Unscoped 호출 금지", "public은 ByCredential만"이 미구현이다(구현자도 인정, 코드에도 없음). WHERE 검사는 `소유컬럼 = 인자`가 어딘가에 있으면 통과라서 `OR`로 우회된다(V2b, 실행). `LastIndex(" where ")`라서 서브쿼리가 끼면 틀린다.
- 권고: 규칙 3은 go/types로 model 메서드 이름과 호출 패키지를 대조하면 구현할 수 있다. WHERE는 최상위 `AND` 연결 안에 있는지까지 본다(괄호 깊이 0, `or` 없음 조건). 실패 시 404 시험이 최종 방어라는 문서 내용은 유지한다.

**M6. 404·401 매트릭스 시험이 코어가 아니라 프로젝트 사본에 있다** [`malgngo-sample/internal/api/api_test.go` `ownedFixtures`·`TestOthersObjectIs404`·`objectPath`·`TestAllMeRoutesRequireLogin`]
- 근거: 프로젝트마다 약 100줄 하네스를 복제해야 한다. 복제본이 달라지면 최종 방어선도 달라진다. 실험에서 픽스처 생성 실패를 검사하지 않아 메시지가 원인을 가리키지 못했다(§1.2). 등록 누락도 못 잡는다(V8).
- 권고: `route/routetest`(또는 `apitest`)에 `OwnershipMatrix(t, reg, handler, fixtures)`와 `LoginRequired(t, reg, handler)`를 코어 공개 API로 둔다. 픽스처 실패를 즉시 Fatal로 처리한다. 검사기에는 "`internal/api/<대상>/<자원>` 패키지가 모두 `api.Register`에서 도달 가능한가"를 추가한다.

**M7. 세션: 직원/사용자 분리를 받을 자리가 공개 API에 없다** [`auth/auth.go:20-23,39,60-71,93`, `migrate/core/0001_core_sessions.up.sql:5`]
- 근거: `kind` 컬럼이 있지만 `Issue`가 쓰지 않고 `Resolve`도 거르지 않는다. 직원 세션을 같은 테이블에 넣으면 사용자 쿠키로도 해석된다(코드 확인). 그 밖에 `Login`이 기존 세션을 폐기하지 않는다. 로그아웃 쿠키 삭제 헬퍼가 없다. 만료 행 정리가 없다(`Resolve`가 마주친 것만 지운다). Auth 미들웨어가 `/healthz`까지 감싸서(`server/server.go:44-52`), 쿠키가 있고 DB가 장애면 생존 검사가 503이 된다(코드 확인, 미실행). 해시 저장(SHA-256), 32바이트 난수, `HttpOnly`/`Secure`/`SameSite=Lax`/`__Host-`, DB 오류 시 503(fail-closed)은 확인했고 변이 시험에서도 지켜졌다(§5).
- 권고: `NewManager`에 대상(kind)과 쿠키 이름을 받게 하고 `Resolve`는 `kind`로 거른다. `Logout(w, r)`과 `Rotate`(로그인 시 이전 ID 폐기)를 둔다. healthz·readyz는 Auth 미들웨어 밖에 둔다.

**M8. 스키마 범위 사용 예가 롤백 기동을 막는다** [`malgngo-sample/cmd/sample/main.go:118-123`]
- 근거: `Min=Max=Latest`다. 마이그레이션 뒤 이전 이미지는 `Max < DB 버전`이라 기동을 거부한다. DESIGN 9장의 확장→전환→수축과 15장 시나리오 ③에 정면으로 어긋난다. `migrate.Latest`의 에러도 버린다. 이 패턴은 AI가 그대로 복제한다.
- 권고: `server.Range`를 `{Line, FS, MinCompatible}`로 받고 Max는 FS에서 코어가 계산하게 한다. Min은 프로젝트가 명시하는 상수로 둔다. 이렇게 하면 "Max보다 큰 DB를 허용할지"를 한 줄 규칙(예: Max+N까지 허용, N은 마이그레이션 파일에 표시)으로 정할 수 있다. 시그니처를 확정하기 전에 정한다.

**M9. 로그: 마스킹·클라이언트 IP·패닉 스택이 없다** [`log/log.go` 전체, `route/route.go:171-173`]
- 근거: `slog.NewJSONHandler(w, nil)`에 `ReplaceAttr`가 없다. `ReqInfo`에 IP가 없고 신뢰 프록시 설정도 없다(12장 표). 패닉은 `panic: %v`만 남고 스택이 없다. `http.ErrAbortHandler`를 다시 던지지 않는다. 미들웨어에서 난 패닉은 접근 로그 줄이 남지 않는다. 5xx 원인으로 `err.Error()`를 그대로 기록한다. PgError의 Message에 입력값이 들어가는 경우(22P02 등)가 있다(pgx 동작 지식, 이번에 실행하지는 않았다).
- 권고: 키 기반 마스킹(`password`·`token`·`secret`·`cookie`·`authorization`·`email`)을 코어 로거 기본으로 둔다. `ClientIP(r)`와 신뢰 프록시 목록을 `config.Server`에 추가한다. 패닉 시 `debug.Stack()`을 같이 기록한다.

**M10. import·환경 변수 검사의 빈틈** [`check/imports.go:98-121,204`, `config/config.go:39`]
- 근거: api 행에 외부 패키지·드라이버 제한이 없다(V5 실행). `other` 층(`internal/util` 등)을 거치면 model이 pgx를 간접으로 쓸 수 있다(전이 검사 없음, 코드 확인). `EnvAccess`는 식별자가 `os`일 때만 보므로 `import o "os"`나 `syscall.Getenv`는 통과한다(코드 확인). 코어 공개 함수 `config.Getenv`는 어디서든 부를 수 있다. flow·adapters·worker 행과 `http.Client{}`·`http.DefaultClient` 금지는 미구현이다.
- 권고: `config.Getenv`를 `dbxtest` 내부로 옮긴다. `EnvAccess`는 go/types로 `os.Getenv` 객체를 판정한다. import 검사는 층별 허용 목록(화이트리스트)으로 바꾸고 `other`를 금지하거나 층을 명시하게 한다.

**M11. 컨텍스트 취소·기한이 500 Internal로 기록된다** [`dbx/dbx.go:155-182`]
- 근거(실행): 200ms 기한 중 `pg_sleep(2)`를 돌리자 `timeout: context deadline exceeded`, `kind=internal`이 나왔다. 클라이언트가 끊을 때마다 ERROR 로그와 500이 된다. 반대로 57014는 사용자 취소도 포함하는데 모두 Unavailable로 간다. 묵살한 Conflict 뒤 커밋은 `commit unexpectedly resulted in rollback`으로 Internal이 된다(실행). 동작은 안전하지만 원인을 알 수 없다.
- 권고: `context.Canceled`는 로그 수준을 낮춘 별도 처리(499류)로, `DeadlineExceeded`는 Unavailable(503)로 매핑한다. `ErrTxCommitRollback`은 "트랜잭션 안에서 실패를 묵살했다"는 메시지를 가진 Internal로 정규화한다. 문서에 SAVEPOINT 없이는 쓰기 오류 뒤 계속할 수 없다고 명시한다.

**M12. 설계에 있지만 구현되지 않은 보안 기본값 (12장 대조)**
로그인 시도 제한·잠금, 속도 제한, 감사(`admin` 자동·`tx.Audit`), 웹훅, Secret 이중 키, 기본 시크릿 거부, CORS, 클라이언트 IP, 업로드·내려받기, 외부 호출 생성자가 미구현이다. P1 범위 밖이라는 보고서 주장과 일치한다. 이것 자체는 결함이 아니다. 다만 **이 기능들이 붙을 자리가 지금의 공개 시그니처에 있는지**가 확정 판단의 대상이고, 그 판단은 §7에 정리했다.

---

## 4. Minor

- `dbx.NewPage(rows, 0, …)`가 `index out of range [-1]` 패닉을 낸다(실행) [`dbx/page.go:51-53`]. limit<1이면 거부해야 한다.
- 메서드가 다르면 405가 아니라 404가 나온다(실행: POST 전용 경로에 GET 요청). 캐치올 `/`가 가로챈다 [`route/route.go:89-91`]. `Handler()`를 두 번 부르면 `/` 중복 등록으로 패닉이 난다(코드 확인, 미실행).
- 커서는 서명이 없다. 변조한 `-1`이 그대로 받아들여졌다(실행). 소유 조건이 있어 무해하지만, 키에 소유자 외 값(정렬 키·필터)이 들어가면 위험하다. 서명 옵션을 두거나 "커서에는 순서 키만" 규칙을 문서화한다. `EncodeCursor`는 Marshal 에러를 버린다.
- `me.Session.UserInt64()`는 숫자가 아니면 조용히 0을 돌려준다 [`route/me/me.go:22-25`]. 읽기는 404가 되지만 `Create`는 소유자 0으로 행을 만든다. `(int64, error)` 또는 인증 단계 거부가 맞다.
- `statusErr` 메시지 폴백이 `err.Error()`라서 내부 문구가 나갈 수 있다 [`route/route.go:283-285`]. 지금 호출부는 안전한 문구뿐이다.
- Unavailable(503) 응답에는 request_id가 없다. Internal만 붙는다 [`route/route.go:302-305`].
- `migrate.Up`은 Scan 에러 시 rows를 닫지 않는다 [`migrate/migrate.go:104-109`]. pgx가 연결을 폐기하므로 누수는 없을 것으로 보지만 미확인이다. `CREATE INDEX CONCURRENTLY`는 트랜잭션 안이라 쓸 수 없다. 문서화가 필요하다.
- 닫지 않은 Rows가 있으면 커밋이 `conn busy`로 500이 되고 연결은 폐기된다(실행, 누수 없음). sqlc 생성물은 닫으므로 실해는 없다.
- `check.SqlcUsage`는 `./internal/api/...`만 본다(worker 추가 시 확장 필요).
- me와 public의 라우터 코드가 거의 같다(41줄·49줄, 메서드 5개×2). admin·webhooks까지 가면 4벌이 된다. 엔진 쪽 제네릭 빌더 하나와 대상별 정책 타입으로 줄인다.
- `route.Rules`/`Rule`은 같은 패키지의 OpenAPI만 쓰는데 공개돼 있다 [`route/decode.go:283-298`].
- `server.Run`은 `Logger==nil`이면 패닉이 난다(코드 확인). `Schemas`가 비면 스키마 검사가 통과한다(fail-open).
- `clock.System`은 대입 가능한 공개 변수다.

---

## 5. 테스트 품질 (스크래치 변이 시험, core·sample 시험을 함께 실행)

| 변이 | 잡힘 |
|---|---|
| 유휴 만료 제거, HttpOnly 끔, SameSite None, 절대 만료 제거, 해시 대신 원문 저장, DB 오류 시 503 대신 통과 | core 잡음(sample은 해시만) |
| CSRF 미들웨어 제거, interface 응답 허용, 본문 상한 제거, 모르는 필드 허용 | core·sample 모두 잡음 |
| 재시도 끔, FK 23503 매핑 제거, readyz 범위 검사 무력화, nosniff 제거, 패닉 복구 제거 | core 잡음 |
| **HSTS 헤더 제거** | **안 잡힘** |
| **CSP 헤더 제거** | **안 잡힘** |
| **Internal 문구 마스킹 줄 제거** | **안 잡힘**. `TestNoInternalLeak`은 문구 없는 일반 에러만 쓴다. `errs.New(errs.Internal,"내부 사유")`가 노출되는지는 검사하지 않는다. |
| **요청 기한(`WithTimeout`) 제거** | **안 잡힘** |

그 밖의 빈 곳: `log`, `route/me`, `route/public`에는 자체 시험이 없다(route 시험이 간접으로 다룬다). `server.Run`의 종료·에러 경로는 자동 시험이 없다. 진짜 40001·40P01 경합은 재현하지 않았다(`RAISE`로 흉내만 냄, 보고서와 일치). 재귀 타입·0값 min·대소문자 키·임의 Kind 같은 경계 입력은 시험이 없고, 실제로 모두 결함이었다(§3). 전체적으로 **주장한 보안 속성의 대부분은 변이에 민감하게 시험돼 있다.** 빈 곳은 헤더 2개, 마스킹, 기한, 경계 입력이다.

---

## 6. 설계 부합 (어긋난 곳만)

| DESIGN | 규칙 | 실제 | 판정 |
|---|---|---|---|
| 4장 | 폴더 구조 | `internal/api/routes.go`(패키지 api) 추가 | 문서 보강 필요(합리적) |
| 5장 api 행 | 허용: route·auth·errs, sqlc 타입 | `dbx` 허용 추가, **DB 드라이버·외부 패키지 무제한** | 어긋남(M10, C4) |
| 5장 flow·adapters·worker 행, `http.Client` 금지 | 검사 | 미구현 | 미구현 |
| 6장 | 정책 필수·헬퍼만 등록 | 공개 `route.Handle`로 우회 | 어긋남(C1) |
| 6장 | 검증 태그 의미 | 0값에서 min/oneof 건너뜀 | 어긋남(M1) |
| 6장 | 응답 타입 재귀 검사 | 정의 타입·Marshaler 미탐, 기본 꺼짐 | 어긋남(C2) |
| 6장 | 에러 종류 8개 | 413·415 별도 추가, 열린 Kind | 문서 보강·M4 |
| 6장 | Raw·Download·Upload, admin·webhooks | 미구현 | P2 |
| 8장 | `tx.Audit`·`tx.Event` | `Tx[Q]`에 자리만(주석) | P2, 시그니처는 수용 가능(§7) |
| 8장·14장 | 트랜잭션은 공개 메서드에서만, `q` 보관 금지 | 검사 없음 | 미구현 |
| 9장 규칙 3 | Unscoped 전파·ByCredential 한정 | 미구현 | 미구현(M5) |
| 9장 | 확장→전환→수축 | 샘플 Min=Max | 어긋남(M8) |
| 10장 | dbx 엔진별 구현 | pg 전용 공개 타입 | 어긋남(C3) |
| 12장 | 직원/사용자 쿠키 분리 | 미구현, `kind` 미사용 | M7 |
| 12장 | 타임아웃 필수 | prod에서도 0 허용 | 어긋남(M3) |
| 12장 | SQL 조립·dbx 밖 실행 금지 | `Pool()`로 가능, 검사 없음 | 어긋남(C4) |
| 12장 | 로그 마스킹, 클라이언트 IP | 없음 | M9 |
| 13장 | `os.Getenv`는 config 밖 금지 | `config.Getenv` 공개 | 어긋남(M10) |

부합하는 것: 실행기 감싸기에 의한 트랜잭션 안 NotFound·Conflict 판별(실DB 시험 확인), 재시도 시 콜백 재실행, 패닉 시 롤백, 상태 코드 규칙, 에러 봉투와 500 상관 ID, 본문 상한 413, 모르는 본문 필드 거부, OpenAPI 결정적 생성과 커밋 대조, 커서 페이지, 마이그레이션 두 줄·체크섬·advisory lock, readyz 범위 검사, Secret 출력 가림, CrossOriginProtection, 서버 저장 세션의 해시 저장.

---

## 7. 확장성 점검 (지금 바꾸지 않으면 호환이 깨지는 것)

- **엔진(MySQL·SQLite)**: C3. `DBTX`·`Connect`·`Pool()`·`NewManager`·`server.Options.Pool`·`migrate.*`가 모두 바뀐다. SQLite의 쓰기·읽기 풀 분리(10장)는 `DB[Q]`가 풀을 둘 가져야 한다는 뜻이다. 지금 `New(pool, newQ)` 시그니처로는 표현할 수 없다.
- **`tx.Audit`·`tx.Event`**: `Tx[Q]`가 구조체 값이므로 메서드는 추가할 수 있다(호환). 다만 감사에는 행위자·IP·경로가 필요하고 지금 model 호출에는 그 정보가 ctx에만 있다. "행위자를 ctx로 전달한다"를 지금 공개 계약으로 정해야 한다. 그렇지 않으면 나중에 model 메서드 시그니처가 바뀐다.
- **admin**: `Roles(...)` 정책 인자와 `admin.Session{Roles}`가 필요하다. 지금 `RouteInfo.Policy string`("login"|"open")은 역할 목록을 담지 못한다. 역할×경로 매트릭스(14장)를 위해서는 `Policy`를 구조체로 지금 바꾸는 편이 싸다.
- **webhooks**: 원문 본문·서명 검증·모르는 필드 허용이 필요하다. 지금 엔진은 본문을 `reflect.StructOf`로 즉시 해석한다. 원문 보존과 검증 전 해석 금지 경로가 따로 필요하다. 엔진이 내부라면 호환 문제가 없고, 공개 상태(C1)라면 바꿀 때마다 문제다.
- **Raw·Download·Upload**: 핸들러가 `http.ResponseWriter`를 받는 별도 등록 함수가 필요하다. 라우트별 본문 상한·기한 상향(12장)을 넣을 자리도 없다. 지금 `Handle`에는 라우트별 옵션 인자가 없고, 위치 인자 고정 원칙과 충돌하지 않는 옵션 구조를 미리 정해야 한다.
- **상태 코드 지정**: 본문이 있는 비생성 POST(200)를 표현할 수단이 없다(보고서도 지적). `route.OK[T]` 감싸기는 추가 가능(호환)하다.
- **jobs·adapters**: 아직 코드가 없어 평가 대상이 아니다(미확인).
- **Go 1.27 제네릭 메서드**: `r.GET[Req,Resp]`는 최신 언어 기능이다. 최소 Go 버전이 1.27로 고정되는 것이 확정되는지 문서로 정해야 한다.

---

## 8. 품질 참고 (원칙 판정 밖으로 옮긴 항목)

- 패키지 doc 주석은 모든 패키지에 있다. 하지만 `NewRegistry`, `me.NewRouter`, `public.Router`, `server.Server`, `server.New`, `config.Loader`의 메서드 다수, `check`의 많은 함수에는 godoc이 없다. `Example` 함수는 0개다(grep 확인).
- 저장소에 README·LICENSE가 없다(`ls` 확인). 비공개 모듈이라도 사내 배포 전에 사용 예와 라이선스 표기가 필요하다. 의존성은 pgx, kin-openapi, x/tools(check 전용)로 가볍다. `govulncheck`는 이번에 실행하지 않았다(미확인. 보고서는 stdlib 1건이라 주장).
- 이름 일관성: `Handle`·`Handler`(함수 타입)·`Handler()`(메서드)가 같은 패키지 군에 섞여 있다. `Spec.Skip`은 의미가 드러나지 않는다. `dbx.Tx`(타입)와 `DB.Tx`(메서드)의 동명은 관용상 허용 범위다.
- 에러 메시지: 기동·검사 실패 메시지는 한국어로 고칠 방향까지 담고 있어 우수하다(§1.4 V3). 사용자 응답 문구도 일관된다.
- 주석 규율: 대체로 "이유" 주석이라 적절하다. `dbx.go:90`의 "P1 에서는 생략"처럼 단계를 언급하는 이력 주석이 섞여 있다.
- 파일 크기: `route/route.go` 324줄, `decode.go` 424줄이다. 엔진 내부화(C1) 때 분리하면 자연스럽다.
- 알려진 Go 웹 기반(chi·huma·ogen·go-playground/validator)과 비교하면 이렇다. 검증 의미(M1)와 405 처리, 미들웨어 패닉 복구가 표준 기대에 못 미친다. 반대로 OpenAPI 자동 생성과 기동 시 정책 검사는 그 이상이다(외부 프레임워크 세부 동작 비교는 이번에 실행하지 않아 미확인).

---

## 9. 확정 전에 반드시 바꿔야 할 공개 API 목록

1. **`route.Handle`·`route.Spec`·`Registry.Fail`·`Config.SkipLayoutCheck`·`route.Rules/Rule`을 비공개**(`route/internal/...`)로 옮긴다. 프로젝트 표면은 `NewRegistry`·`Handler`·`OpenAPI`·읽기 전용 라우트 표·`NoContent`(+추후 `OK[T]`)만 남긴다. (C1)
2. **`RouteInfo`**: `Policy string`을 구조체(대상·역할 목록·Audited)로 바꾼다. 내부 `reflect.Type` 필드를 노출할지 결정한다. 시험 하네스가 쓰는 필드만 안정 계약으로 둔다. (C1·§7)
3. **엔진 중립화**: `dbx.DBTX`·`dbx.Connect`·`DB.Pool()`·`auth.NewManager(pool…)`·`server.Options.Pool`·`migrate.Up/Version(pool…)`에서 `pgx`/`pgxpool` 타입을 없앤다. pg 구현은 `dbx/pg`로 분리하고 `DB.Pool()`은 제거한다. (C3·C4)
4. **`dbx.New`**: SQLite 읽기·쓰기 풀 분리를 표현할 수 있는 생성 시그니처로 바꾼다(엔진 구현이 만드는 형태). (C3)
5. **`Page[T]`·`PageLimit`·커서**를 api가 import해도 되는 중립 패키지로 옮기거나, 5장 표를 개정해 `dbx` 일부 허용을 공식화한다. `NewPage`는 limit<1을 거부한다. (§6, Minor)
6. **`errs.Kind`**: 닫힌 집합으로 할지(외부 생성 불가) 지금 결정한다. 413·415의 위치를 확정한다. 매핑이 없는 종류는 500으로 처리한다. (M4)
7. **`route.Config.ForbiddenPkgs`의 기본값을 표준 sqlc 경로로**(fail-closed) 바꾸고, `route.Config`는 `config.Server`에서 파생시킨다(RequestTimeout·MaxBody 이중 정의 제거). (C2·M3)
8. **`auth.Manager`**: 대상(kind)·쿠키 이름을 생성 인자로 받는다. `Logout`·이전 세션 폐기를 둔다. `Session` 구조에 역할을 넣을 자리를 만든다. (M7)
9. **`server.Range`**: Max를 FS에서 계산하고 Min만 명시하는 형태로 바꿔 롤백 기동을 기본으로 허용한다. (M8)
10. **`me.Session.UserInt64()`**: 실패를 드러내는 형태 `(int64, error)`로 바꾸거나, 대상 헬퍼에 ID 타입 매개변수를 둔다. (Minor)
11. **`config.Getenv` 제거**(시험 보조로 이동). `config.Server.CORSOrigins`는 실제로 로드·적용하든지 삭제한다. (M3·M10)
12. **`check` 패키지 표면 축소**: `Run`·`Options`·`Violation`·`Format`만 공개하고 개별 검사기는 `check/internal`로 옮긴다(시험은 내부 패키지에서 한다). (§2 축 4)
13. **코어 시험 도우미 공개**: `routetest.OwnershipMatrix`·`LoginRequired`를 코어 API로 제공해 프로젝트 복제를 없앤다(추가이므로 호환을 깨지 않지만, 확정 전에 넣어야 프로젝트마다 갈라진 사본이 생기지 않는다). (M6)

### 미확인으로 남긴 것
MySQL·SQLite 동작, 진짜 직렬화 충돌·교착 재시도, openapi3gen의 재귀 응답 타입 처리, `json.Marshaler` 응답 우회의 실제 동작, Go 1.27의 `encoding/json/v2` 가용성, healthz가 DB 장애 때 503이 되는지의 실행 확인, `migrate` Scan 에러 경로의 연결 처리, `govulncheck` 결과, 외부 프레임워크와의 세부 비교.
