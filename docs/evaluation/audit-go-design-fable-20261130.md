# 독립 감사 — Go 웹 서버 설계 초안 (DESIGN.md)

대상 `docs/architecture/go-ai-first/DESIGN.md`(D:줄). 실물은 k-campus `server/`(kc), malgn-go(mg).

## 판정: 조건부 — Critical 1 · Major 6

방향은 회사 철학에 맞고 인용 사실도 대부분 맞다. 다만 지금 문장대로는 결제·웹훅·워커가 있는 서비스를 끝까지 만들 수 없고, 핵심 보안 장치 셋(Unscoped, 응답 허용 목록, 모르는 필드 거부)이 검사기 없이 규율에 남아 있다. 아래 7건을 고치고 뼈대 시험(7절)을 통과하면 쓸 수 있다.

## 1. 확정 전 필수 수정

**C1. DB를 만지는 공유 흐름과 외부 어댑터가 놓일 자리가 없다.**
자원끼리 import 금지(D:48), model은 순수(D:66), platform은 업무 무관(D:30), service 금지(D:50)를 합치면 "여러 호출자가 같은 Tx 안에서 부르는 읽기→판단→쓰기 묶음"은 호출자마다 복제할 수밖에 없다. 유일한 선례 kc는 정반대로 돈다.
- `access.GrantEntitlement(ctx, q, g)`(internal/access/entitlements.go:50), `audit.WriteWith`(internal/audit/audit.go:47) 계열을 18개 파일이 부른다. `access`는 13개, `audit`은 11개 모듈이 import한다.
- 결제 확정 `applyEvent`(internal/checkout/service.go:392)는 완료 엔드포인트(:340)와 웹훅(:552)이 공유한다. D대로면 `orders`와 `webhooks` 패키지가 권한 부여·멱등 흐름을 각자 가진다. 한쪽만 고치면 결제·권한 사고다.
- 외부 클라이언트(kc `internal/adapters/` 9종)의 위치도 D에 없다.
- 미결 2(D:103)는 워커·CLI의 중복만 다룬다.
요구: DB를 받는 공유 업무 함수의 자리, 그 import 방향, 외부 어댑터의 자리를 정한다.

**M1. 판단에 쓰는 읽기가 Tx 밖이다(D:56-58).** 읽기(3)→판단(4) 뒤에 쓰기(5)만 Tx다. 재고 차감·중복 등록·상태 전이가 경합에 뚫린다. kc `decide`는 Tx의 `q`를 받아 판단한다(service.go:444). 외부 호출 단계의 자리도 없다(mg `R-TX-EXTERNAL`, internal/check/gocheck.go:177은 Tx 안 외부 호출을 금지). 요구: 판단용 읽기는 같은 Tx(필요 시 잠금), 외부 호출은 Tx 앞뒤라는 순서를 5장에 넣는다.

**M2. '자원 세그먼트'가 정의되지 않았다(D:38, D:91).** 예시는 `/api/v1/orders`뿐이다. kc 계약은 213개 경로 중 163개(77%)가 `/admin/`(125)·`/me/`(38)로 시작한다. 대상 세그먼트를 건너뛰는지, `/auth/signup`·`/webhooks/payments`·`/admin/ops/summary`의 자원이 무엇인지 결정할 수 없다. 같은 방식으로 세면 kc는 자원 48개(1경로짜리 18개)다. 대상별 호스트·가드를 URL 접두어로 대조하는 kc 검사(routes_test.go:172-)를 대체할 규칙도 없다.

**M3. model 규칙이 성립하지 않는다.**
- model은 패키지 하나인데(D:65) "model끼리 import하지 않는다"(D:48, D:94). 검사할 대상이 없고, 파일 간 호출 제한이라면 문장이 다르다.
- pgx import 금지(D:66)인데 sqlc 행 구조체는 `pgtype` 필드를 쓴다(kc db/models.go, 268곳). 시각·nullable 값을 만드는 판단 함수는 `pgx/v5/pgtype`를 import해야 한다. 허용 목록에 넣거나 sqlc override로 표준 타입을 쓰게 정해야 한다. `db` import만으로 pgx가 전이 의존에 들어오므로(db/db.go:10-11) 검사 기준은 직접 import임을 명시한다.

**M4. Unscoped·객체 소유권이 강제 목록에 없다(D:76 대 D:89-98).**
- 10장에 Unscoped 검사와 객체 단위 IDOR 검사가 없다(역할×경로만).
- mg는 쿼리의 `tenant_id`를 금지한다(internal/check/sqlcheck.go:25). 즉 모든 쿼리가 '테넌트 조건 없음'이어서 D:76 문구가 기반 프레임워크와 충돌한다.
- 무엇이 소유 컬럼인지의 판정 기준이 없다. 사내 8개 저장소에 `Unscoped` 사용은 0건이다.
- D:55는 소유권 확인을 읽기 전에 둔다. 조건절(`WHERE id AND user_id`)인지 읽은 뒤 비교인지 정해야 한다.

**M5. 응답 허용 목록과 '모르는 필드 거부'는 계약을 쓰는 규율에 달려 있다(D:79, D:82).**
- kin-openapi는 스키마에 `additionalProperties: false`가 있을 때만 모르는 필드를 거부한다(v0.153.0 openapi3/schema.go:1424). 스키마마다 적어야 하는데 10장에 계약 lint가 없다. 응답 쪽도 같아서 스키마 일치 검사가 여분 필드를 잡지 못한다.
- "행 구조체를 그대로 직렬화하지 않음" 검사는 응답 쓰기 인자가 `any`(mg api/respond.go:30)라 타입 분석이 필요하다. 임베드·슬라이스·맵 우회도 막아야 한다.
- kc는 sqlc `emit_json_tags: true`(sqlc.yaml)라 `PasswordHash`에 json 태그가 붙는다(db/models.go). 표준에서는 끄는 편이 구조적 차단이다.

**M6. 정책 필수 등록의 우회 차단이 정해지지 않았다(D:27, D:95).** mg는 `*http.ServeMux`를 그대로 넘긴다(api/app.go `WithRoutes`). kc는 중앙 routes.go의 도우미(:237-262)와 테스트로 막는다. 자원별 routes.go로 흩으면 생 mux 등록을 무엇이 막는지, '기동 실패'가 어디서 나는지 적어야 한다. kc 방식은 기동 실패가 아니라 테스트 실패다.

**M7. 이 문서가 기준인데 보안 항목 대부분이 빠져 있다(D:3).** CSRF·CORS·속도 제한·SSRF·업로드·감사 로그·시크릿·에러 노출·웹훅 예외가 본문에 없다. mg가 구조로 주는 것(교차 출처 차단 api/app.go:145, 세션 쿠키 속성 api/session.go:160, 본문 상한 internal/middleware/middleware.go:149, 500 상세 숨김 api/respond.go:60)과 저장소가 직접 해야 하는 것(감사 로그, 속도 제한 부착, 업로드 검증, SSRF, 웹훅 서명)을 표 하나로 구분하고, 05 문서 규칙이 유효한지 한 문장으로 밝혀야 한다. 그러지 않으면 knowledge 정합 때 규칙이 사라진다.

## 2. 시나리오 워크스루

| | 결정 가능 | 막히는 지점 |
|---|---|---|
| (a) 메모 CRUD | 가능 | `internal/memos/`(routes + 동작 5파일), `db/queries/memos.sql`, model 없음. 소유권 방식(M4)만 미정 |
| (b) 주문 생성 | 부분 | 재고 읽기의 Tx 위치(M1), 결제 클라이언트 위치(C1), 외부 호출 순서. 재고 차감 쿼리는 products 파일에 두고 orders가 직접 호출 — 가능 |
| (c) 관리자 통계 | 부분 | `/admin/reports/…`의 자원 판정(M2). 리포트 파일의 이름·`owns:` 표기가 D에 없음(10 문서에만 있음) |
| (d) 웹훅 | 불가 | 패키지가 `webhooks`인지 `payments`인지(M2). 주문 확정 흐름 공유 불가(C1). 서명 검증은 원문이 필요한데 계약 검증이 먼저 돌고, 외부 페이로드에는 '모르는 필드 거부'를 쓸 수 없음 — 예외 규정 없음 |
| (e) 업로드 | 부분 | 스토리지 어댑터 위치(C1). multipart 계약 검증의 동작·메모리는 미확인. 크기·종류 검증 위치 미정 |
| (f) 일일 작업 | 부분 | `internal/worker/<작업>/` 위치는 결정됨. (b)의 읽기→판단→쓰기는 복제(C1, 미결 2). 요청 없는 ctx의 DB 접근, 스케줄·중복 실행 방지는 언급 없음 |

## 3. 단순성

개념은 약 24개다(자원·동작 파일·routes.go·정책·대상·접두어·하위 자원·별칭 표·model·중심 엔티티·platform·contract·db·쿼리 파일·owns·편입 3질문·분리 상한·중심 테이블·리포트 파일·Unscoped·worker·검증 3겹·검사기 8종).
- 줄일 것: 편입·`owns:`·분리 상한(D:72-73). "테이블마다 파일 하나, 예외 없음"이면 파일 이름이 곧 소유다. 편입 3질문은 판단을 AI에게 맡겨 원칙 4와 어긋난다.
- '중심 엔티티'(D:67)와 '중심 테이블'(D:74)은 한 용어로 합친다.
- 테이블 3~5개 서비스에는 과하지 않다(폴더 7개, 자원당 파일 4~6개). 단 검사기 8종을 저장소마다 구현하면 과하므로 mg 공용 제공을 전제로 적는다.
- 큰 쪽: kc는 테이블 74개, 쿼리 파일 28개다. D대로면 `db/`에 파일 약 150개가 평탄하게 쌓인다. 상한(미결 5)에 폴더 단위도 넣는다.

## 4. 사실성 표본 (17건: 일치 12, 부분 3, 선례 아님 1, 조사 수치 재현 1)

| # | 문서 주장 | 실물 | 결과 |
|---|---|---|---|
| 1~3 | `<query>.sql.go`·db.go·models.go, Queries 하나, 출력 위치 | kc db/(28+2, sqlc v1.31.1), db/db.go:24, sqlc.yaml `out: db` | 일치 |
| 4 | `db/migrations/` | kc는 `server/migrations` | 부분(설정 가능, 선례 아님. `cmd/`의 main은 embed 불가 → `db/`에 손으로 쓴 embed 파일 필요) |
| 6 | 다른 패키지에서 메서드 불가 | Go 규격(원문은 이번에 열지 않음) | 일치 |
| 7 | oapi-codegen 타입만 | kc contract/oapi.yaml `generate: models: true` | 일치 |
| 9 | kin-openapi 요청 검증 미들웨어 | kc internal/httpkit/validate.go:60, routes.go:303 | 일치 |
| 10 | 라우트↔스펙 대조 테스트 | kc routes_test.go:161, 자기시험 :172 | 일치 |
| 11 | 응답 검증은 테스트만 | validate.go:117-131 | 일치 |
| 12 | `malgn.Tx` 콜백 | mg api/db.go:51 | 일치 |
| 13 | mg 응답·세션·인증·헤더·check | api/respond.go, session.go, password.go, internal/check | 일치 |
| 14 | 구조화 에러 봉투 없음 | respond.go:43 `{"error": 문자열}` | 일치 |
| 15 | 서버 타임아웃 옵션 부재 | ReadHeaderTimeout 10s 고정(internal/server/server.go:39), idle·request_timeout 설정은 있음(internal/config/config.go:46-47), Read/Write는 없음 | 부분(문구 부정확) |
| 16 | 버전 태그 없음 | `git tag` 0건, kc go.mod 의사 버전 | 일치 |
| 18 | kc '모듈 폴더' 선례(D:5) | 도메인 이름 폴더, service.go 보유, 상호 import | 선례 아님(D 구조와 반대) |
| 19 | 여러 저장소의 정책 필수 등록 | kc만 확인, 나머지 미확인 | 부분 |
| 20 | (조사 문서) 쿼리 638개 중 다중 테이블 쓰기 0 | 재현: 638개, 쓰기 255, 다중 0 | 일치(D 본문에는 수치 없음) |

미확인: pgx 공식 문서, kin-openapi의 multipart·format 검증 범위, sqlc·oapi-codegen 공식 문서 원문(실물 설정과 생성물로 대신 확인).

## 5. 기계 강제 목록의 현실성

- 경로↔패키지: M2를 정하면 구현 가능.
- owns: 정규식은 CTE 안 쓰기를 놓친다. millecloud에 쓰기 CTE가 실재한다(api/db/queries/device.sql:18-46). 3절처럼 단순화하면 검사가 준다.
- model 순수성·import 방향: 직접 import 검사로 쉽다. "model끼리"는 불가(M3).
- 응답 타입: 타입 분석이 필요하다(M5). 10장에서 가장 비싼 항목.
- 엔드포인트의 업무 분기 금지(D:61)는 스스로 '규율'이라 적었다. 중심 규칙이 검사 밖이므로 리뷰 항목으로 명시한다.
- 빠진 검사: Unscoped, 계약 lint, 생 mux 등록 금지, 속도 제한 부착.

## 6. 기본 설계 문서 적합성

- 근거 표기(D:5)는 "전체가 제안"이라 정직하다. 다만 kc '모듈 폴더'를 부분 선례로 든 것은 과대다(표본 18). 자원=URL 폴더, service 없음, model 단일 패키지는 선례가 없다고 적어야 한다.
- 미결 누락: C1, M1, M2, 웹훅 예외, 작업 스케줄, 검사기를 mg에 둘지.
- 원천화 위험: 5장 순서가 스킬 체크리스트가 되면 M1 경합이 전 저장소에 복제된다.

## 7. 확정 전 뼈대 시험

1. 시나리오 (a)~(f)를 실제로 구현하고 C1·M1·M2의 결정을 코드로 확인한다.
2. 10장 검사기마다 위반 샘플을 넣어 실패를 본다. 특히 응답 타입 우회 3종과 생 mux 등록.
3. 계약에서 `additionalProperties`를 뺀 스키마로 모르는 필드가 통과하는지, multipart·format 검증이 어디까지 되는지 본다.
4. 동시 요청으로 (b)의 재고 경합을 재현한다.
5. model에서 `pgtype` 없이 판단 함수를 쓸 수 있는지, `cmd/` 구조에서 마이그레이션 embed와 `malgn check`가 통과하는지 확인한다.
6. 처음 보는 에이전트에게 D만 주고 (d)를 시켜 질문 횟수와 배치 일치를 잰다.

## 8. 확정 후 백로그

표본 15 문구 정정, 편입 규칙 단순화(3절), 별칭 표 형식, 테스트·에러 코드 위치, 폴더 단위 상한, 장비형·프런트 범위.
