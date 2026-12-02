# 02. 디렉터리·계층·import 경계

GO-ST-01·03·10·11·15·17~20과 10의 GO-QRY-*는 AIF-10의 구조 규칙이다. 이 구조 전체를 쓴 사내 저장소가 없어 (제안)이며 시험 후 확정한다.

## 1. 디렉터리·명칭
- **GO-ST-01 [서비스]** (제안) 서버 디렉터리의 기본 틀은 아래와 같다.
  ```
  cmd/<실행파일>/main.go       조립만 (package main은 여기만, GO-ST-04)
  internal/<자원>/             routes.go · <동작>.go · admin_<동작>.go · <table>.go(GO-QRY-08) · limits.go
  internal/platform/<이름>/    인프라 (GO-ST-19)
  internal/worker/<작업>/      엔드포인트 아닌 백그라운드 작업 (GO-ST-19)
  db/queries/<table>.sql · db/migrations/ · db/<table>.sql.go (GO-QRY-01)
  contract/openapi.yaml (GO-API-03) · config/ · deploy/
  ```
  - 선례(참고, 변경 대상 아님): kc — 최상위 실행 단위 분리(`server`·`web`·`admin`·`e2e`·`ops-mcp`), `internal/<업무 용어>` = `.sql` = 쿼리 접두어, `contract/`·`config/`·`deploy/`. `server/` 루트 package main에 테스트·CLI·개발용이 섞인 것은 GO-ST-04가 막는 사례다.
- **GO-ST-02 [장비]** (강제: 바이너리별 import·링크 금지 검사) 바이너리는 신뢰 경계(OS 사용자·권한)마다 나눌 수 있다(access `rules.go:35-50`, vault `main_test.go:79-126`). DB를 여는 패키지는 하나다(access `store/doc.go:3-4`).
- **GO-ST-10 [공통]** (제안) (외부 자료, 미검증) 한 대상에 이름 하나를 쓴다. 자원 패키지 = URL 자원(GO-ST-17), 테이블 = 쿼리 파일 = 쿼리 접두어 = 생성 파일(GO-QRY-01), 프런트 기능 폴더도 같은 단어다(`/api/v1/orders` · `internal/orders` · `orders.sql` · `OrdersGetForUser`).
- **GO-ST-11 [공통]** (제안) (외부 자료, 미검증) 엔드포인트(메서드+경로) 하나에 대표 구현 파일 하나를 둔다. 파일 이름은 동작이다(`GET /api/orders` → `internal/orders/list.go`).
  - 패키지마다 `routes.go` 하나가 모든 엔드포인트·정책을 보여준다(GO-API-02). 경로 → 패키지(GO-ST-17) → `routes.go` 한 줄 → 대표 파일로 기계적으로 따라간다.
  - 대표 파일은 디코드·형식 검증·sqlc 호출·응답, 공유 업무는 GO-ST-03 업무 함수. 모은 사례: access `console/api.go`.
- 쿼리 파일·테이블 배치는 10(GO-QRY-*)이 맡는다.
- **GO-ST-17 [서비스]** (제안, 강제 후보: 스펙 경로 ↔ 패키지 대조 테스트) 패키지 이름은 URL의 자원 이름이다. `/api/v1/orders/…`는 `internal/orders/`다. Go 패키지명에서는 하이픈을 뺀다.
  - 하위 자원(`/exams/{id}/attempts`)은 부모 패키지에 둔다. 최상위로 나뉜 자원(`exam-attempts`)과 이름 예외는 별칭 표(경로 자원 → 패키지, 사유)에 올린다.
  - 검사: OpenAPI 경로의 자원 세그먼트(대상을 뺀 첫 정적 세그먼트)가 `internal/` 패키지나 별칭 표에 있어야 한다. 메시지 `경로: [GO-ST-17] 자원 x에 패키지 없음 — 대신: internal/x를 만들거나 별칭 표에 사유를 올린다`. 자기시험(GO-TST-10) 동반.
  - 이유: 경로만 보고 위치가 정해진다. kc는 경로 자원과 같은 이름의 패키지가 일부뿐이다(실측 `docs/analysis/go-survey/k-campus.md` §4).
- **GO-ST-18 [서비스]** (제안) 대상(admin·me·public)은 폴더가 아니라 속성이다. 라우트 표 필수 정책(Public/Guarded, GO-API-01)이 대상을 나타내고, 패키지 안에서 파일 접두어로 구분한다(`admin_list.go`). 대상별 폴더는 한 자원을 흩어 놓는다.
- **GO-ST-19 [서비스]** (제안) 인프라(어댑터·공용 lib·HTTP 헬퍼·설정 로더)는 `internal/platform/`, 엔드포인트 아닌 백그라운드 작업은 `internal/worker/<작업>`에 둔다. 그래야 "`internal/<이름>` = 엔드포인트 자원"(GO-ST-17)이 성립한다. kc는 인프라와 업무 패키지가 한 폴더에 섞여 있다.
- **GO-ST-20 [서비스]** (제안, 강제 후보: import 방향 아키텍처 테스트) 자원 패키지는 서로 import하지 않고 공유 sqlc 패키지의 함수를 직접 부른다. 공유 규칙은 세 번째 중복에서(GO-ST-15) 소유 패키지의 업무 함수로 올리고(GO-ST-03), 그 import는 허용 쌍 표의 한 방향만 둔다. 표 밖 import·순환은 FAIL.

## 2. 계층
- **GO-ST-03 [공통]** (제안, 미결 5 — 시험 후 확정) `handler → (업무 함수) → 저장소`. 저장소는 [서비스] **sqlc 생성 패키지**(`<table>.sql.go`, GO-QRY-06), [장비] 저장 패키지 함수다.
  - 서비스 계층은 의무가 아니다. 테이블 하나면 대표 파일이 sqlc를 직접 부른다.
  - **테이블 여러 개에 걸친 업무**는 업무 동사 이름 함수(`PlaceOrder`)가 `malgn.Tx` 한 번 안에서 테이블별 sqlc 함수와 한 행 규칙 함수(GO-QRY-08)를 조합하고, 엔드포인트·워커·웹훅이 함께 부른다.
  - 선례: kc `checkout/service.go:390-410` `applyEvent`(Tx 하나에 주문 잠금·이벤트 기록). 강제는 GO-ST-05·GO-DB-07뿐.
  - 이유: 이름 없는 service 패키지는 비대해지고(AIF-10), handler가 SQL을 쓰면 경계가 사라진다(access). 저장소를 sqlc 생성물로 못 박아 둘 다 막는다.
- **GO-ST-15 [공통]** (제안, 강제 후보: 파일·패키지 이름 검사) `utils`·`helpers`·`common`·`misc` 이름의 파일·패키지를 두지 않는다(`_test.go` 제외. 사례: scan `service/misc.go`).
  - 공통화는 같은 모듈의 **세 번째 중복**에서 업무 동사 이름 함수로 그 모듈 안에 한다. 모듈을 넘는 건 인프라(인증·봉투·Tx)뿐.

## 3. 금지·경계
- **GO-ST-04 [공통]** (제안: 아키텍처 테스트) `package main`은 `cmd/` 아래에만 둔다. 어기는 곳은 cloud·kc다(이행은 09 §2).
- **GO-ST-05 [공통]** (강제(부분): [서비스] `malgn check` R-DB-DRIVER / [장비] 규율 — 강제 후보: 드라이버 import 소유 테스트) **DB 연결·풀 생성 API**는 저장 계층만 쓴다.
  - pgx **타입**(`pgx.Tx`·`pgx.ErrNoRows`·`pgtype.*`)은 한 행 규칙 파일(GO-QRY-08) 밖 어디서나 쓴다(`malgn.Tx`가 `pgx.Tx`를 넘긴다).
  - R-DB-DRIVER(`gocheck.go:106-110,153-154`): `database/sql`·`lib/pq`·`pgxpool` import, `pgx.Connect`·`ConnectConfig` 호출 금지(테스트 제외). 대신 `malgn.DB`/`malgn.Tx`를 `db.New`에.
  - scan 정규식 선례(`helper_test.go:157`)는 주석도 오탐한다. go/parser를 쓴다(`dao_rule_test.go:47`).
  - [장비] (규율) sqlite 드라이버 import는 저장 패키지만 한다(access·vault·vpn). wall은 cmd·events·retention에도 있다.
  - [장비] (제안) `database/sql`까지 store·migrate로 좁히기는 access 1곳 선례(`rules.go:76-84`, `ErrNoRows` 재수출).
- **GO-ST-06 [공통]** (제안) 외부 의존은 허용 목록에 있어야 한다. 의존마다 사유 1줄, 추가 커밋에서 함께 갱신. 선례: access `importcheck`(`check.go:154-170`).


[장비] GO-ST-05 소유 테스트 의사코드(그대로는 컴파일되지 않음). `database/sql`은 access 방식을 채택할 때만 넣는다:
```go
owners := map[string][]string{"modernc.org/sqlite": {"internal/store", "internal/migrate"}} // GO-ST-05
for _, f := range parseGoFiles(t, root, skip) { // ImportsOnly, _test.go·.claude·testdata 제외
  for _, spec := range f.AST.Imports {
    p, _ := strconv.Unquote(spec.Path.Value)
    if dirs, ok := owners[p]; ok && !under(f.Dir, dirs) {
      t.Errorf("%s: [GO-ST-05] %s 금지 — 대신: internal/store 함수", f.Pos(spec), p)
    }
  }
}
// + 위반 샘플 자기시험(GO-TST-10), 검사 대상 0개면 FAIL
```
- 직접 WalkDir는 `.claude`를 빼지 않으면 워크트리 사본까지 검사한다(wall). depguard는 보조다 — 대상 경로가 사라져도 규칙이 남는다(vpn).

## 4. 크기·복잡도
- **GO-ST-07 [공통]** (제안) 크기·복잡도는 경고/실패 2단계로 검사하고, 수치는 실측 후 조정한다.

| 항목 | 우리 제안 | (외부 자료, 미검증) |
|---|---|---|
| 비테스트 파일 줄 수 | 800 / 1,200 | 200 / 300 |
| 패키지·모듈 | 비테스트 합 5,000줄 실패 | 직접 파일 15 / 25개 |
| 함수 길이·매개변수·중첩·순환복잡도 | 없음 | 30/60줄 · 3/5개 · 2/3단 · 7/10 |
- 수치 근거는 없고 쏠림 사례만 있다(vpn `internal/admin`, scan `scheduler.go`).
- 신규는 처음부터, 기존은 래칫(GO-TST-17). 생성 코드·마이그레이션·외부 코드 제외.
- 한도를 피하려고 의미 없이 분할(GO-ST-15)·압축·축약하지 않는다. 예외는 GO-TST-18을 따른다.

## 5. 조립·모듈
- **GO-ST-08 [공통]** (규율) DI 컨테이너를 쓰지 않는다. 필드 주입, 외부 의존은 옵션 묶음으로 받아 테스트에서 교체한다(kc `routes.go:126-155,157-233`). 코드 주석에 결정 ID를 단다(wall·vault·access·vpn).
- **GO-ST-09 [공통]** (규율) 버전을 고정한다: 프레임워크는 태그 버전 require(09 §3 선결 1), 툴체인은 `go.mod` `toolchain`, 검사 도구는 `go run mod@ver`(access ci.sh 3단계).
