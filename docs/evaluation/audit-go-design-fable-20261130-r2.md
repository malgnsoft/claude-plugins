# PM 권고 독립 검토 — Go 웹 서버 설계 (r2)

대상: r1 지적에 대한 PM 권고 12건. 판정은 절 제목에 있다(동의 6, 수정 5, 반대 1). 실물은 k-campus `server/`(kc), malgn-go(mg), sqlc v1.31.1 모듈 소스(sqlc:).

## 1. 공유 패키지 — 수정(방향 동의, 제약 추가)

- 이름만 바꾼 service인가: 아니다. 계층은 모든 요청이 지나가는 층이고, 이것은 호출자가 둘 이상일 때만 생기는 함수 묶음이다. kc 선례: `access.GrantEntitlement(ctx, q, g)`(internal/access/entitlements.go:50), `audit.WriteWith(ctx, q, e)`(internal/audit/audit.go:47). 문서에는 "공유 업무 함수"라고 적는다.
- 대안 비교: model에 DB 실행기를 허용하면 원칙 3(DB 없는 결정적 테스트)이 무너진다. kc식 도메인 패키지 인정은 실물이 반례다(`settings`가 11개 모듈을 import). PM 안이 셋 중 최선이다.
- 추가할 제약(모두 검사 가능):
  1. `q`를 인자로만 받는다. 스스로 Tx를 열지 않는다.
  2. `net/http`·`contract`·adapters를 import하지 않는다. adapters를 막아야 Tx 안 외부 호출(권고 4)이 구조로 막힌다.
  3. import하는 패키지가 2개 미만이면 실패. "두 번째 호출자" 조건을 사람 판단이 아니라 검사로 둔다.
  4. 금지 이름(common·util·shared·helper·service·core)과 파일 크기 상한. utils화 방지.
- 새 모순: 공유·자원 패키지가 같은 `internal/` 아래면 검사가 둘을 구분하지 못하고 이름이 겹친다(kc: `entitlements`, `audit`). 자원을 `internal/api/<자원>/`로 내리는 등 부모를 가른다.
- adapters: 동의. `http.Client`를 이 폴더에만 허용하면 SSRF·타임아웃 강제 지점이 하나가 된다.

## 2. 자원 정의 — 수정(URL 유도 대신 계약에 명시)

kc 213개 경로에 PM 규칙을 적용하면 남는 모호함:
- 권고문에서 `auth`가 건너뛸 목록과 자원 목록 양쪽에 있다.
- `ops`를 건너뛰면 `/admin/ops/inquiries`·`/me/inquiries`·`/admin/support/inquiries`가 `inquiries`와 `support`로 갈린다. 같은 테이블의 규칙이 URL 모양대로 흩어진다.
- `support/notices`, `community/articles`, `media/audio`는 첫 세그먼트가 자원이 아니라 묶음이다.
- `exam`(39경로)·`exams`·`exam-attempts` 등 exam 계열이 7개 패키지가 된다. 1경로짜리 패키지는 18개.
- tag 대안: kc는 tag를 이미 대상 표기로 쓴다(admin 130, me 48, public 28 등 8종). 그대로는 못 쓴다.
- URL을 `/api/v1/<자원>`으로 바꾸는 대안: 반대. kc는 접두어로 가드·호스트를 대조한다(routes_test.go:172-). 접두어를 버리면 그 검사가 사라진다.
- 권고 대안: 패키지 이름은 URL이 아니라 **중심 테이블 이름**으로 하고, 계약의 각 operation에 확장 필드로 적는다(kc `x-operator-scope`를 테스트가 대조하는 선례). 검사는 "선언한 패키지가 있고 그 패키지 routes가 등록한다" 하나다. 건너뛰기 목록과 별칭 표가 없어지고 패키지·쿼리 파일·model 파일 이름이 맞는다. 대상은 URL 접두어와 정책이 맡는다. 단점: 선언이 사람 선택이다.

## 3. 테이블마다 파일 하나 — 수정(동의, 기대 효과는 정정)

- `owns:`·편입 3질문·분리 상한은 없어진다. 없어지지 않는 것은 쓰기 문장의 대상 테이블 추출이다. 파일 이름과 비교할 값은 여전히 SQL에서 뽑아야 하므로 정규식(또는 파서)은 남는다. 대안은 실DB 테스트에서 쿼리마다 `EXPLAIN`의 수정 대상을 읽는 것이다(미확인 — 뼈대 시험 항목).
- 충돌: 리포트 파일은 테이블 이름이 아니다. `report_<용도>.sql` 접두어 예외와 "쓰기 문장 0"을 검사에 넣는다. 읽기 조인의 '중심 테이블'은 판단 규칙으로 남는다(검사 불가).
- 규칙은 "모든 파일 이름이 테이블(또는 report_)"로 둔다. 쿼리 없는 테이블에 빈 파일을 강제하지 않는다.
- 74개 규모: kc는 지금 28개 파일(최대 445줄)이다. `db/`에 약 150개가 놓이지만 이름으로 바로 찾으므로 불편은 작다(실측 안 함).

## 4·5. 동의(5는 그대로)

- 4: kc도 잠금 읽기를 48곳 쓴다(`FOR UPDATE` 계열). 보탤 것: 수량 차감은 읽고 판단하기보다 조건부 UPDATE(`… WHERE stock >= $n`, 영향 행 0이면 거절)가 더 단순하고 안전하다. "판단은 model"의 예외이므로 허용 범위를 적는다. 외부 호출을 Tx 밖에 두면 중간 상태와 멱등 키가 필요하다는 것도 넣는다.

## 6. sqlc override — 수정(pgtype 허용이 더 단순)

- 사실: pgx/v5에서는 NOT NULL이어도 timestamptz가 `pgtype.Timestamptz`로 나온다(sqlc:internal/codegen/golang/postgresql_type.go:252-255). override는 가능하다 — `db_type` + `go_type`, nullable은 `nullable: true`와 `pointer: true`(sqlc:docs/howto/overrides.md:92-93, kc sqlc.yaml의 uuid override가 같은 형식).
- 한계: kc models.go의 pgtype은 Timestamptz 154, Text 81, 그 밖 6종 32곳이다. 종류마다 override가 필요하고 Numeric은 표준 타입이 없다. nullable 포인터의 pgx 스캔은 미확인이고 nil 역참조 위험이 생긴다.
- 대안: model 허용 import에 `github.com/jackc/pgx/v5/pgtype` 한 줄을 넣는다. 값 타입뿐이라 DB 접근이 없고 kc·mg 스캐폴드 설정을 그대로 쓴다. override는 선택.

## 7. emit_json_tags 끄기 — 반대(r1의 내 제안도 정정)

태그가 없어도 Go는 내보낸 필드를 필드 이름으로 직렬화한다. `PasswordHash`는 키 이름만 바뀌어 그대로 나간다. 구조적 차단이 아니다. mg 스캐폴드도 생성 행을 그대로 응답에 쓴다(internal/scaffold/template/handlers.go.tmpl:68, :75).
대안: 응답 쓰기 함수 하나가 값의 **타입**을 리플렉션으로 한 번 훑어(타입별 캐시) `db` 패키지 타입이 섞여 있으면 거부한다. 임베드·슬라이스·맵까지 잡히고 정적 분석기보다 싸다. "응답 쓰기는 이 함수로만" 검사를 붙인다. `any` 필드 안의 값은 못 잡는다.

## 8. 소유권 — 수정(기계화 방법)

- 조건절 방식 동의. kc 쿼리에 `user_id = 파라미터` 줄이 143개 있다.
- 소유 컬럼 기준: 테이블→소유 컬럼 표를 한 곳에 선언한다(없으면 '소유 없음'으로 명시 선언).
- 식별: SQL 정규식보다 **생성 코드**를 본다. 소유 테이블의 쿼리 메서드는 인자에 소유 컬럼 필드가 있거나 이름에 `Unscoped`가 있어야 한다. `Unscoped` 호출처는 목록으로 제한한다.
- 최종 방어: 경로 파라미터가 있는 비공개 operation마다 "남의 객체 요청 → 404" 테스트가 있는지 계약과 대조한다.
- 테넌트 문구는 삭제한다(mg 모드가 격리, internal/check/sqlcheck.go:25).

## 9·10·11·12. 동의

- 9: 예외는 operation 확장 필드로 표시하고 lint가 그 필드가 있을 때만 `additionalProperties: true`를 허용한다. kc 웹훅이 선례다(openapi.yaml:718, 원문을 읽어 서명 검증 internal/checkout/handlers.go:145). 응답 스키마에도 같은 lint를 권한다.
- 10: 강제 지점은 셋이다. ① 헬퍼 시그니처가 정책을 필수 인자로 받는다(컴파일). ② 빈 정책이면 헬퍼가 에러를 돌려 `WithRoutes`(mg api/app.go:61)가 기동을 막는다. ③ `HandleFunc`/`Handle` 호출은 헬퍼 파일 하나에서만(AST 검사). kc는 이미 routes.go 한 파일뿐이다. 자원 routes.go에는 헬퍼만 넘긴다.
- 11·12: 그대로. 11의 mg 열에는 코드 줄을 단다.

## 합쳤을 때의 모순·위험

1. 1+2: 공유·자원 패키지 이름 충돌(1절).
2. 6·7·10은 mg 스캐폴드와 어긋난다. 같이 바꾸지 않으면 `malgn new`가 규칙 위반 저장소를 만든다.
3. 검사기가 8종에서 12종 안팎으로 는다. mg 공용 제공이 아니면 과하다.

## 우선순위

1(폴더 구조) → 2(패키지 이름) → 10 → 4·8 → 3·6·7(mg 스캐폴드와 함께) → 9·11·12. 1·2가 정해져야 (b)(d)(f)가 풀린다.
