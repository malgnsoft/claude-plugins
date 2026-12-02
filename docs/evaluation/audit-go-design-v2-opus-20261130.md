종합 판정: **조건부 승인** — 방향과 뼈대는 기본 설계 문서로 쓸 만하다. 다만 Critical 2건(프로젝트 전용 외부 클라이언트를 둘 자리가 없음, model의 import 금지와 sqlc 생성 타입·에러가 충돌)을 문장으로 확정하고, Major 항목을 15장 뼈대 시험의 합격 기준으로 넣어야 한다.

# 독립 감사 — Go 웹 서버 설계 확정판 초안 (DESIGN.md v2)

대상: `docs/architecture/go-ai-first/DESIGN.md`(아래 D:줄). 실물: k-campus `server/`(kc), malgn-go(mg), sqlc v1.31.1 모듈 소스(`~/go/pkg/mod/github.com/sqlc-dev/sqlc@v1.31.1`, sqlc:), 로컬 Go 1.27.3 컴파일 시험(스크래치 디렉터리, 저장소 밖).

## 0. 이전 감사(r1·r2) 지적의 현재 상태

| 이전 지적 | 현재 |
|---|---|
| r1 C1 공유 흐름의 자리 | **해소.** model이 단일 패키지이고 비공개 `<table>Xxx(ctx,q,…)` 함수를 쓰므로 웹훅과 me가 같은 흐름을 부른다(D:105-110). 외부 어댑터의 자리는 **새 형태로 다시 열림**(C1) |
| r1 M1 판단용 읽기가 Tx 밖 | 해소. 트랜잭션은 model이 소유한다(D:95, D:109) |
| r1 M2 자원 세그먼트 | 해소. `/api/v1/<대상>/<자원>`과 폴더가 1:1이다(D:61) |
| r1 M3 / r2 6 pgtype | **미해소**(C2) |
| r1 M4 Unscoped | 검사 목록에 들어갔다(D:191). 전파 규칙에 새 충돌이 있다(M3) |
| r1 M5 / r2 7 응답 허용 목록 | 해소 방향. 응답을 api 타입으로 강제한다(D:89). 구현 세부는 M6 |
| r1 M6 정책 우회 | 해소(D:64-71) |
| r1 M7 보안 표 | 대부분 해소(11장). 빠진 것은 M9 |

## 1. Critical

**C1. [3장 D:20, 9장 D:134, 11장 D:167] 프로젝트 전용 외부 클라이언트를 둘 자리가 없다.**
- 문제: 프로젝트 저장소에는 `api·model·db·worker·cmd`만 있다(D:20). `http.Client`는 core의 `adapters`에서만 쓸 수 있고(D:134, D:195), 없는 기능은 코어에 추가한다(D:19). 그러면 토스·PG·LLM·문자 발송 같은 업체 클라이언트를 전부 `malgngo-core`에 넣어야 한다. 시나리오 (b)(c)(f)가 여기서 막힌다.
- 근거: kc `internal/adapters/`에 업체 클라이언트가 9종 있다(r1 확인. 이번에는 디렉터리 존재만 다시 확인). kc 결제 완료는 `s.Provider.FetchStatus`를 부른다(internal/checkout/service.go:359).
- 권고: 두 층으로 나눈다. core `adapters`는 **틀**만 준다(SSRF 차단 Dialer, 호스트 허용 목록, 타임아웃, 응답 크기 상한, 재시도). 프로젝트에는 `internal/adapters/<업체>/`를 두고, 코어의 틀이 만든 클라이언트만 쓸 수 있게 한다. 검사는 "`net/http.Client{}` 리터럴 생성과 `http.DefaultClient` 사용 금지, 생성자는 core 함수만"으로 바꾼다. import 표(5장)에 `adapters`(프로젝트) 행을 넣는다. 허용 방향은 `api, worker → adapters`이고, `model ↛ adapters`는 그대로 둔다.

**C2. [5장 D:46, 7장 D:111] model이 `pgx`·`database/sql`을 import하지 못하는데, sqlc 생성 타입과 에러 판별에는 그 패키지가 필요하다.**
- 문제 1(타입): pgx/v5에서는 `timestamptz`가 NOT NULL이어도 `pgtype.Timestamptz`로 생성된다(sqlc:internal/codegen/golang/postgresql_type.go:252-255). `numeric`은 `pgtype.Numeric`이다(:144-146). `emit_pointers_for_null_types`를 켜도 timestamptz는 바뀌지 않는다(같은 파일 :41, :253). model이 시각 인자 하나를 만들려 해도 `pgx/v5/pgtype`를 import해야 한다. SQLite(database/sql)는 nullable이면 `sql.NullString` 등이 생성된다(sqlite_type.go:27-92). 다만 이쪽은 `emit_pointers_for_null_types`로 포인터 타입을 쓸 수 있다(sqlite_type.go:16).
- 문제 2(에러): 읽기→판단→쓰기 흐름에서는 Tx 안에서 "행 없음"으로 분기해야 한다. kc `applyEvent`는 Tx 안에서 `errors.Is(err, pgx.ErrNoRows)`로 분기한다(service.go:404-411, :421-424). D의 에러 정규화는 dbx에 있고(D:146), 쿼리는 감싸지 않는다(D:142). 그래서 정규화는 Tx 콜백이 돌아온 **뒤**에만 일어나고, model은 Tx 안에서 분기할 수단이 없다.
- 권고: (1) model 허용 import에 `github.com/jackc/pgx/v5/pgtype`(값 타입만)을 넣거나, timestamptz·numeric override를 sqlc 표준 설정으로 고정한다. 둘 중 하나로 정하고 15장 가정 3을 그 결정의 검증으로 바꾼다. (2) dbx가 sqlc에 넘기는 DBTX를 감싸서 `Exec/Query/QueryRow`(pgx)와 `*Context`(stdlib)의 에러를 그 자리에서 `errs`로 바꾼다. 그러면 model은 `errors.Is(err, errs.NotFound)`만 쓴다. "쿼리는 감싸지 않는다"를 "쿼리 함수는 감싸지 않고 DBTX만 감싼다"로 고친다. pgx의 `Row.Scan` 지연 에러도 감싸야 한다.

## 2. Major

**M1. [6장 D:87, 시나리오 a] 여러 엔드포인트가 함께 쓰는 응답 타입과 변환 함수의 자리가 정해지지 않았다.** "요청·응답 타입은 해당 엔드포인트 파일에"(D:87)라고 했지만, `Memo` 응답은 list·get·create·update 네 파일이 함께 쓴다. AI마다 놓는 자리가 갈리는 판단 지점이다. 권고: `api/<대상>/<자원>/types.go`에 공유 응답 타입과 `toX` 변환을 두고, 요청 타입만 동작 파일에 둔다.

**M2. [6장 D:76-92] 경로·쿼리 파라미터 바인딩과 본문 없는 응답이 정의되지 않았다.** 예시 요청 타입에는 `json` 태그뿐이다. `GET /memos/{id}`의 id, 목록의 `limit`·`cursor`, DELETE의 204를 어떻게 표현하는지 없다. 이게 정해지지 않으면 OpenAPI 생성(D:91)과 "남의 객체 404" 자동 생성(D:202)도 성립하지 않는다(경로 파라미터를 알아야 한다). 권고: `path:"id"`·`query:"limit"` 태그와 core의 `route.NoContent` 타입을 고정 집합에 넣는다. OpenAPI 컴포넌트 이름 충돌도 규칙으로 정한다. `CreateRequest`가 모든 패키지에 있으므로 대상·자원 접두어를 붙인다.

**M3. [8장 D:125] `Unscoped` 전파가 공유 비공개 함수와 충돌한다(시나리오 b).** 웹훅은 PG 참조로 주문을 찾는다. 이 쿼리는 소유 컬럼이 없으므로 Unscoped다. 공유 비공개 함수가 `OrderLock(id)`처럼 소유 컬럼 없는 쿼리를 하나라도 부르면, 전파 규칙 때문에 그 함수를 부르는 me 공개 메서드 이름에도 `Unscoped`가 붙는다. 그러면 me가 호출할 수 없다. kc 구조가 바로 이 모양이다. `Complete`(me)가 `applyEvent`를 부르고(service.go:371), `applyEvent`는 참조로 찾고 id로 잠근다(:398-401).
- 권고: 패턴을 문장으로 박는다. "Unscoped 조회는 진입 공개 메서드에서만 하고 소유자 id를 얻는다. 공유 비공개 함수는 소유 컬럼이 있는 쿼리만 쓴다." 전파 검사는 직접 호출만 보는지 call graph를 전이적으로 보는지 명시한다. 함수 값·인터페이스 경유 호출은 정적 분석에서 놓칠 수 있다(미확인).
- 소유권 판정의 빈틈 3가지:
  - 인자 이름 검사는 소유 컬럼이 WHERE가 아니라 `SET user_id = $2`에 쓰인 경우(소유권 이전)도 통과시킨다.
  - `order_items`처럼 부모를 거쳐 소유되는 자식 테이블을 표현할 수 없다. `none`으로 적으면 me에서 IDOR가 생긴다.
  - `users` 테이블의 로그인 조회(`UserGetByEmail`)는 소유 컬럼(`id`)이 없어서 Unscoped가 된다. 그러면 `public/auth`가 호출할 수 없다.
- 권고: ownership.yaml에 `via: orders.user_id` 형태의 부모 소유를 넣는다. 인자 검사는 생성 코드 인자에 더해 SQL의 WHERE 절 포함 여부를 함께 본다. 인증 조회는 `core/auth` 소관으로 빼거나 public 허용 목록에 넣는다.

**M4. [6장 D:59, 11장 D:169] 웹훅의 이벤트 ID 멱등 처리가 헬퍼(트랜잭션 밖)에 있다.** 업무 반영과 같은 트랜잭션이 아니면 결과가 둘 중 하나다. 먼저 기록하면, 핸들러가 실패할 때 이벤트가 영구히 유실된다. 나중에 기록하면, 그 사이에 크래시가 나면 중복 반영된다. kc는 주문 잠금 아래에서 이벤트 행을 같은 Tx로 넣고 UQ로 중복을 막는다(service.go:388-391 주석, :413-424). 결제 완료 엔드포인트도 `fetch_`+참조로 같은 테이블에 기록한다(:368-370). → 7절 제안 2에서 대안을 낸다.

**M5. [5장 D:50, 시나리오 f] 외부 호출이 있는 흐름의 순서 결정을 api 핸들러가 떠안는다.** "model 읽기 → PG 호출 → model 반영 / 실패 시 model 실패 반영"이라는 순서와 분기가 api에 생긴다. 같은 흐름을 재시도 worker도 써야 하지만 `api`끼리, `worker→api` import가 금지라 복제된다. 중간 상태(예: `confirming`)와 멱등 키, 멈춘 상태를 회수하는 worker 규칙도 없다. r2 4가 요구한 내용인데 아직 반영되지 않았다.
- 권고: 표준 흐름을 문장으로 고정한다. "① model이 중간 상태 + 멱등 키 기록(Tx) → ② adapters 호출(Tx 밖, 멱등 키 전달) → ③ model 반영(멱등). 실패나 중단은 worker가 중간 상태를 회수한다."
- 외부 호출이 섞인 흐름을 둘 자리를 하나 정한다. 후보는 프로젝트 `internal/flows/<흐름>/`이다(api·worker에서 import 가능, `→ model, adapters`). 이 패키지에서 DB 직접 호출은 금지한다. 판단 지점이 늘어나는 비용과 복제 위험을 비교해 정한다.

**M6. [6장 D:89, 13장 D:188] 응답 타입 검사의 두 문장이 다르고, 제네릭 타입에서 문장 그대로는 실패한다.** 6장은 "api 안에서 정의된 타입이어야"(허용 목록), 13장은 "db 타입이면 기동 실패"(거부 목록)라고 한다. 실측: `Handler[In, Page[api.Order]]`의 Out을 reflect로 보면 `PkgPath()`가 core 패키지이고 `Name()`이 `Page[gt/api.Order]`다(스크래치 컴파일 시험). 그래서 6장 문장대로면 `Page[T]`가 거부된다. 권고: 거부 목록 방식(재귀로 필드·원소·타입 인자를 훑고 db 패키지 타입이 있으면 거부)으로 통일한다. `any`·`interface` 필드는 금지한다.

**M7. [7장 D:111 대 5장 D:46] `Page[T]`의 위치가 모순이다.** model이 `Page[T]`를 반환하는데, model이 import할 수 있는 platform 패키지는 `errs·dbx·clock`뿐이다. 9장에서 Page는 `route`(응답) 쪽에 있는 것으로 읽힌다(D:92 "코어 제공"). 커서 인코딩을 누가 하는지도 없다. 권고: `Page[T]`와 커서 인코딩·디코딩을 `dbx`(또는 새 `core/page`)에 두고 허용 목록에 넣는다.

**M8. [7장 D:113, 11장 D:172] 감사를 두 기제가 맡는다.** admin 쓰기의 자동 감사는 헬퍼(트랜잭션 밖)가 하고, "같은 트랜잭션 감사"는 model이 한다. 그런데 model이 core 감사 테이블에 쓸 수단이 없다(허용 import에 없고, core 테이블은 프로젝트 sqlc에도 없다). 둘 다 적용되는 요청이면 중복 기록 여부도 정해지지 않았다. → 7절 제안 3.

**M9. [11장] 보안 누락.**
- (1) **개인정보 조회·다운로드 감사**: 감사는 "쓰기"만 대상이다(D:172). 관리자가 대량으로 내보내는 경우(시나리오 d)가 남지 않는다. 개인정보 안전성 확보조치 기준의 접속기록 의무에 걸릴 수 있다(원문 대조는 이번에 하지 않음).
- (2) **클라이언트 IP 판정**: 신뢰 프록시 목록과 `X-Forwarded-For` 처리 규칙이 없다. 속도 제한과 감사 행위자 IP가 위조된다.
- (3) **속도 제한 저장소**: mg는 프로세스 로컬 토큰버킷이라 노드 N개면 한도가 N배가 된다(knowledge/go-web/ops.md:39). 서비스형의 공유 저장소 여부를 정해야 한다.
- (4) **CSRF 구현**: Go 표준에 `net/http.CrossOriginProtection`이 있다(Sec-Fetch-Site 기반에 Origin 대비 보조, 로컬 `go doc` 확인). 직접 구현하지 말고 이것을 쓰라고 적는다. 그러면 15장 가정 5의 상당 부분이 줄어든다.
- (5) 인증 응답에 `Cache-Control: no-store`, 계정 존재 여부 노출(로그인·가입·재설정 응답 동일화), panic 복구, 목록 `limit` 상한, DB 문장 타임아웃(statement_timeout/요청 ctx), 관리자 2단계 인증 여부, 최초 관리자 생성 절차.

**M10. [8장 D:120, 12장 D:179] 스키마 버전 "불일치 시 기동 거부"는 롤백을 막는다.** 마이그레이션이 up만 있고 버전이 정확히 같아야 하면, 마이그레이션 뒤 이전 이미지로 돌아갈 때 기동이 거부된다. 기존 knowledge도 이 공백을 적어 두었다(knowledge/go-web/ops.md:68). 권고: "DB 버전 ≥ 앱이 요구하는 최소 버전, 그리고 앱이 아는 최대 버전 이하(또는 확장-수축 규칙 준수)"로 정의하고, 마이그레이션은 이전 버전 앱과 호환되어야 한다(확장 먼저, 수축은 다음 릴리스)는 규칙을 넣는다. core 테이블이 생기면(제안 3) 버전 트랙이 둘이 된다.

**M11. [6장 D:87-92, 시나리오 c·d] JSON이 아닌 응답(파일 다운로드, CSV 내보내기, 스트림)이 `Handler[In,Out]` 틀에 맞지 않는다.** 서버 `WriteTimeout`을 필수로 두면(D:165) 긴 다운로드가 끊긴다. model 반환형이 슬라이스나 `Page[T]`뿐이라(D:111) 대량 행을 스트리밍할 수 없다. 권고: `route.Download`(파일·스트림) 헬퍼와 라우트별 쓰기 데드라인 상향(`http.ResponseController.SetWriteDeadline`)을 정하고, 대량 내보내기는 "worker가 파일 생성 → 다운로드 링크"를 표준으로 둔다.

## 3. Minor

- [4장 D:31 대 7장 D:98] 본문은 `db`, 코드는 `sqlc.Queries`다. 표기가 섞여 있다. 제안 1을 채택하면 해소된다.
- [7장 D:110] "주 테이블"의 판정 기준이 없다. 예시는 `Orders.Complete`가 orders.go에 있는데, 본문 예시는 "수강권 부여는 enrollments.go"다. "상태가 바뀌는 테이블 = 주 테이블"처럼 한 줄 기준을 둔다.
- [8장 D:117] "중심이 없는 집계"가 판단 지점이다. report 쿼리를 부르는 model 파일 이름(`model/report_<용도>.go`)도 정해지지 않았다.
- [9장 D:145] "컨텍스트로 격리 범위를 읽을 수 있는 자리"는 뜻이 불분명하다. database/sql의 `TxOptions`로는 SQLite `BEGIN IMMEDIATE`를 지정할 수 없다. 드라이버 DSN의 txlock 설정이나 쓰기 전용 연결 풀로 해야 한다(드라이버별 동작은 미확인). 그렇다면 `ReadTx`/`Tx`는 풀 두 개로 구현된다는 점을 적는다.
- [6장 D:66] 예시 `r.GET(..., admin.Roles(...))`의 정책 인자가 가변 인자면 생략해도 컴파일된다. "정책이 없으면 컴파일 실패"가 되려면 필수 위치 인자여야 한다. 제네릭 메서드는 Go 1.27부터 허용된다(로컬 컴파일러가 "generic method requires go1.27 or later"를 출력). Go 최소 버전을 문서에 고정한다.
- [13장 D:198] 쓰기 대상 테이블 추출: sqlc 플러그인 프로토콜은 `insert_into_table`만 넘기고(sqlc:protos/plugin/codegen.proto:113), UPDATE·DELETE 대상은 넘기지 않는다. 그래서 정규식이나 자체 파서가 필요하다는 판단은 맞다. PG는 pg_query 파서로 대체할 수 있다(미확인). "한 문장 한 테이블"을 지키려면 쓰기 CTE를 검출하는 항목이 필요하다.
- [14장] `model.New`가 테스트마다 실DB 풀을 쓰면 병렬 격리 방식(스키마별 또는 트랜잭션 롤백)이 필요한데 정해지지 않았다.
- 관측: 로그만 있고 지표(요청 수·지연·DB 풀)나 추적 규칙이 없다. OPS.md로 넘겨도 되지만 상관 ID와 trace ID의 관계는 여기서 정한다.

## 4. 기술 점검 결과

| 항목 | 결과 |
|---|---|
| `dbx.DB[Q]` + `WithTx`/`DBTX` (pg·sqlite) | **성립(엔진별 제약 필요).** pgx는 `WithTx(tx pgx.Tx)`(sqlc templates/pgx/dbCode.tmpl:31), stdlib은 `WithTx(tx *sql.Tx)`(stdlib/dbCode.tmpl:93)라 하나의 제약으로는 못 묶는다. `type stdTxer[Q] interface{ WithTx(*sql.Tx) Q }`와 `DB[Q stdTxer[Q]]` 형태가 컴파일되는 것을 확인했다(스크래치). pg용도 같은 방식으로 따로 둔다. 에러 정규화는 C2(2) 필요 |
| 구조체+라우트 표 → OpenAPI | 현실적이다. 제네릭 핸들러 값에서 `In/Out` 타입을 reflect로 꺼낼 수 있다(컴파일 확인). huma·swaggest 같은 기존 라이브러리가 같은 방식이라고 알고 있으나 이번에 소스로는 확인하지 않았다(**미확인**). 선결 조건은 M2(파라미터 태그)와 검증 태그를 스키마로 옮기는 표 |
| api의 db "타입 자리만" 참조 검사 | 구현 가능하다. go/types에서 `info.Uses`의 객체가 db 패키지의 `*types.TypeName`이면 허용, `Func`·`Var`·메서드 선택이면 거부한다. enum 상수(`db.OrderStatusPaid`)를 허용할지 정해야 한다 |
| 쿼리 파일명 = 테이블 | 가능하지만 근사다(정규식·파서). 위 Minor 참조 |
| 소유권(생성 코드 인자) | 부분적으로 현실적이다. 단일 인자는 매개변수 이름, 복수 인자는 `XxxParams` 필드로 볼 수 있다. `sqlc.arg(owner)`처럼 이름을 바꾸면 놓치고, SET 절 오탐도 있다(M3) |

**15장 가정 7개**

| 가정 | 상태 |
|---|---|
| 1 | 구조는 확인(위 표). 에러 정규화 지점은 반증(C2) |
| 2 | 가능성은 확인. 파라미터 바인딩이 미정이라 시험할 수 없다 |
| 3 | **부분 반증.** pgx/v5 timestamptz·numeric은 override 없이 표준 타입이 되지 않는다. SQLite는 포인터 옵션으로 가능하다 |
| 4 | 정규식이 필요하다는 판단은 확인(sqlc는 INSERT 대상만 노출) |
| 5 | CSRF는 표준 라이브러리로 대체할 수 있다(확인) |
| 6 | 미확인 |
| 7 | 미확인 |

## 5. 시나리오 6개

**(a) 메모 CRUD — 가능, 판단 지점 3개.** 필요한 파일: `db/queries/memos.sql`, `ownership.yaml`의 `memos: user_id`, `model/memos.go` + `model.go` 필드, `api/me/memos/{routes,list,get,create,update,delete}.go`, `cmd`에 Routes 등록. 막히는 곳: 공유 `Memo` 응답 타입의 자리(M1), `{id}`·커서 바인딩과 DELETE 응답(M2), PATCH 부분 수정(없는 값과 null 구분)의 표기. 남의 메모 → `MemoGet(id,user_id)`가 행 없음 → dbx 정규화 → 404 흐름은 성립한다.

**(b) 웹훅 + 사용자 완료가 같은 부여 흐름 — 구조는 가능, 규칙 충돌 2건.** 단일 model 패키지 덕분에 공유는 된다. 충돌은 다음 둘이다. Unscoped 전파 때문에 me 경로가 막히는 문제(M3). 이벤트 멱등을 헬퍼가 트랜잭션 밖에서 처리하는 문제(M4). 사용자 완료 경로에는 PG 조회가 끼어 있으므로 (f)의 문제도 함께 안고 간다.

**(c) 파일 업로드 — 불가(미결).** 시그니처가 미결이고(D:215), 저장소 클라이언트의 자리(C1), 다운로드 응답(M11), 라우트별 본문 상한 상향 API가 없다. 제안 2를 넣으면 대부분 풀린다(7절).

**(d) 관리자 대량 내보내기 — 부분.** 쿼리는 `report_<용도>.sql`, admin은 Unscoped를 허용하므로 쿼리 자리는 정해진다. 막히는 곳: report를 부르는 model 파일 이름(Minor), 스트리밍·장시간 응답(M11), 조회 감사 부재(M9-1). SQLite에서 긴 ReadTx는 WAL 체크포인트를 지연시킨다(일반 동작, 이번에 실측하지 않음).

**(e) 정기 만료 — 가능.** `worker/expire_enrollments` → `Enrollments.ExpireDueUnscoped(ctx, clock.Now())`, `jobs.Every`로 실행한다. 남은 것: 한 번만 실행을 보장하는 잠금 수단(PG advisory lock 또는 큐 테이블)과 그 테이블의 소유(제안 3의 core_), 대량 갱신의 배치 크기 규칙, worker 변경의 감사 행위자("system") 표기.

**(f) 외부 결제사 호출 후 DB 반영 — 부분.** 외부 호출을 Tx 밖에 두는 것은 구조로 강제된다(5장). 그러나 클라이언트의 자리(C1), 중간 상태·멱등 키·회수 규칙, 흐름을 둘 자리가 없다(M5). 이중 클릭을 하면 PG 호출이 두 번 나간다. 이를 막는 것이 PG의 멱등성뿐이다.

## 6. 기본 설계 문서 적합성

- 철학: 실제 항목 중심, 판단 지점 최소화, 검사기 강제라는 세 축이 일관된다. 이전 판보다 개념 수가 줄었다(편입 3질문·owns·별칭 표가 없어짐).
- AI 일관성: 남은 판단 지점은 공유 응답 타입 위치, 주 테이블, 중심 없는 집계, 외부 호출 흐름 위치, Unscoped 패턴이다. C1·M1·M5·Minor 2건을 정하면 대부분 사라진다.
- 근거 표기(D:5)는 정직하다. 다만 "엔진 차이는 db/와 dbx에만"(D:9, D:36)은 사실과 다르다. C2 때문에 model 코드도 엔진에 따라 달라진다(pgtype 대 포인터). "엔진에 따라 sqlc 생성 타입이 다르며, model은 프로젝트가 고른 엔진의 타입을 쓴다"로 고친다.

## 7. PM 제안 4건 판정 (16장 미결 대상, 문서 미반영)

### 제안 1. sqlc 생성물 분리(`internal/db/{queries,sqlc,migrations,ownership.yaml}`) — **채택**
- 타당성: 생성물만 있는 디렉터리라서 "재생성 결과가 커밋과 같은가" 검사와 "수정 금지" 검사가 디렉터리 단위로 단순해진다. 5장 import 규칙의 대상이 `internal/db/sqlc` 하나로 좁혀져 "타입 자리만" 검사도 명확해진다. 본문의 `db`와 코드의 `sqlc`가 섞인 문제(Minor)도 해소된다. sqlc의 `out`·`package` 설정으로 가능하다(kc sqlc.yaml이 `out: db`, `package: "db"`를 쓰는 같은 형식).
- 주의: migrations를 embed하려면 손으로 쓴 Go 파일 하나가 필요하다(예: `internal/db/migrations/embed.go`). 자리를 고정하지 않으면 AI가 `cmd/`나 `db/`에 제각각 둔다. 5장 표·13장 검사·4장 예시를 같은 라운드에서 함께 바꾼다.

### 제안 2. 웹훅 `webhooks.Handler[E]` / 업로드 `upload.File` — **방향 채택, 수정 3건**
- (웹훅-1) **중복 제거를 헬퍼가 트랜잭션 밖에서 끝내면 M4의 유실·중복이 그대로 남는다.** 대안 A: 헬퍼는 `core_webhook_events`에 `received`로 넣고(중복이면 2xx), 핸들러가 성공하면 `done`, 실패하면 행을 지우거나 `failed`로 두고 비2xx를 돌려 재전송을 받는다. 업무 반영은 자연 키로 멱등이어야 한다(예: `pending→paid` 조건부 UPDATE). 대안 B: dbx가 "현재 Tx에 core 이벤트 기록"을 제공해 model이 같은 Tx에서 기록한다(kc 방식, service.go:413-424). AI 일관성은 A가 낫고 정확성은 B가 낫다. 결제처럼 돈이 걸린 흐름은 B를 권한다.
- (웹훅-2) "응답은 최소 2xx"는 처리 실패도 2xx로 읽힐 수 있다. **실패는 비2xx(재전송 유도), 중복·무시는 2xx**로 문장을 고친다.
- (웹훅-3) 외부 페이로드는 업체가 필드를 계속 늘린다. `AllowUnknown()`을 opt-in으로 두면 모든 웹훅에 붙는 의례가 되고, 빠뜨리면 업체가 필드를 추가하는 날 장애가 난다. **webhooks 대상은 기본 허용, 나머지 대상은 기본 거부**로 정하는 편이 단순하다. me 결제 완료 경로(PG 조회)도 같은 이벤트 테이블로 멱등을 맞출지 정해야 한다(kc는 그렇게 한다, service.go:368-370).
- (업로드) 순서가 "외부 저장 → model 메타"이면 고아 파일은 저장소 목록을 훑어야만 찾을 수 있다. **"model이 `pending` 메타 기록 → Storage.Put → model이 `ready`로 표시"**로 바꾸면 고아는 DB에서 `pending` 장기 행으로 찾을 수 있고, worker 정리도 단순해진다. `upload.File`이 메모리인지 임시 파일인지와 상한, 다운로드 쪽(권한 확인 후 서명 URL 또는 `Content-Disposition: attachment` + `nosniff`)도 함께 정한다. `adapters.Storage`는 업체 무관이므로 core에 두는 것이 맞다(C1과 구분).

### 제안 3. `core_audit_log` 및 core_ 소유 테이블 — **조건부 채택, 수정 5건**
- 타당성: 감사·세션·큐·웹훅 이벤트를 core가 소유하면 프로젝트마다 다시 구현하지 않아도 되고, 16장 미결 하나가 닫힌다. 본문을 저장하지 않는 것, 추가·조회만 허용하는 것은 맞다.
- (1) "**쓰기 성공 후**"만 기록하면 `결과` 필드가 늘 성공이다. 거부(403)·검증 실패·서버 오류도 기록해야 권한 남용 시도가 남는다. "admin 쓰기 요청은 결과와 무관하게 기록"으로 바꾼다.
- (2) **model이 같은 Tx에서 감사를 기록할 수단이 없다**(M8). model 허용 import에 없고, core SQL은 프로젝트 sqlc 밖에 있다. dbx Tx 콜백에서 쓸 수 있는 `dbx.Audit(ctx, entry)`(현재 Tx 사용)를 두고, 이렇게 기록한 요청은 헬퍼가 다시 기록하지 않게 ctx 표식을 둔다.
- (3) 추가 전용은 쿼리 부재만으로는 약하다. PG는 앱 계정에서 UPDATE·DELETE 권한을 빼고, SQLite는 트리거(RAISE)로 막는다. 보존 기간 경과분 삭제는 별도 운영 계정이나 명령으로 한다(OPS.md).
- (4) 조회 감사(M9-1)와 worker·webhook 상태 변경(결제 부여)의 감사 범위를 함께 정한다. 행위자는 `system:<작업>`, `webhook:<업체>`로 쓴다.
- (5) core_ 테이블의 결과: core가 **PG·SQLite 두 방언의 SQL과 마이그레이션**을 따로 가진다. 그러면 스키마 버전 트랙이 둘(core·프로젝트)이 되어 8·12장의 버전 확인과 `migrate up` 순서(core 먼저)를 다시 써야 한다(M10). 관리자 화면에서 감사·로그인 이력을 보려면 프로젝트가 core_ 테이블을 읽어야 한다. "프로젝트는 core_ 테이블을 core 제공 조회 함수로만 읽고 쓰기는 금지"를 명시한다. `users`(로그인 주체)가 core 소유인지 프로젝트 소유인지가 이 제안에서 가장 큰 미결이다. 세션·역할은 core에 있고 업무 FK는 users를 가리키기 때문이다. ownership.yaml에서 core_를 제외하는 것은 타당하다.

### 제안 4. 운영(로테이션·백업·릴리스) OPS.md 분리 — **채택, 단 DESIGN에 3가지를 남김**
- 타당성: 구조 문서와 절차 문서를 나누면 AI가 구조를 참조할 때 잡음이 준다.
- DESIGN에 남겨야 하는 설계 제약: (a) 스키마 호환 규칙과 기동 버전 확인 방식(M10). 코드의 기동 검사가 바뀌는 문제다. (b) 시크릿 이중 키 수용(제안대로). 필드 암호화를 쓴다면 암호문에 키 ID를 넣는 형식도 포함한다. (c) SQLite 장비형 백업 방식(온라인 백업 API 또는 `VACUUM INTO`). dbx 기능 목록에 들어가는 문제다.
- 주의: "기존 knowledge go-web 운영 규칙 기반"이라는데, ops.md는 malgn-go 전제를 품고 있다. 서버 필드를 여는 옵션이 없다는 공백(ops.md:10), malgn-go 종료 절차(:18), 프로세스 로컬 속도 제한(:39) 등이다. 그대로 가져오지 말고 `malgngo-core` 기준으로 다시 쓴다. ops.md:71이 적은 대로 백업·복구 리허설은 사내 근거가 없는 공백이므로 OPS.md에서는 `(제안)`으로 표시한다.

## 8. 확정 전 필수 조치 요약

1. C1(프로젝트 `internal/adapters/<업체>`)과 C2(pgtype 허용 또는 override 확정, DBTX 감싸기로 에러 정규화)를 문장으로 확정한다.
2. M1·M2·M7은 문장 수정만으로 닫힌다. M3·M4·M5·M8은 패턴을 문장으로 고정하고 뼈대 시험 (b)(f)로 확인한다.
3. 제안 1 채택. 제안 2·3은 위 수정을 반영해 채택한다. 제안 4는 3가지 설계 제약을 DESIGN에 남기고 분리한다.
4. 15장에 시험 3건을 추가한다: Unscoped 공유 함수 패턴, 웹훅 크래시 주입(처리 중 종료 → 재전송 시 정확히 한 번 반영), 이전 이미지 롤백 기동.
