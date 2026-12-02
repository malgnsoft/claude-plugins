# 10. 쿼리 파일·테이블 규칙

AIF-10(실제 항목 중심)을 데이터 계층에 적용한 규칙이다. 모두 **(제안)**이다. 이 구조를 쓰는 사내 저장소는 0곳이고, 신규 저장소에서 시험해 확정한다.
- 선례: 모듈 단위 쿼리 파일 1곳(kc — `access.sql`·`checkout.sql`처럼 업무 도메인 단위, 쿼리 접두어 = `internal/` 패키지 이름), 테이블 단위 0곳. cloud도 기능 단위(`console.sql` 등)다. scan은 sqlc가 없다.
- 모듈 단위 파일을 가진 기존 저장소는 이행 필수 대상이 아니다(P2·선택, 09 §2).
- 근거 실측은 `docs/analysis/go-survey/k-campus.md` §4에 있다. 이 문서에는 구조 수치를 적지 않는다(AIF-06).

## 1. 파일 단위
- **GO-QRY-01 [서비스]** (제안) 테이블 하나에 `db/queries/<table>.sql` 하나를 둔다.
  - 쿼리 이름은 테이블 접두어 파스칼 케이스다(`orders` → `OrdersGetForUser`, `OrdersInsert`). sqlc 생성 파일은 `<table>.sql.go`가 된다.
  - 이유: AI가 "이 테이블을 누가 읽고 쓰나"를 파일 이름 하나로 찾는다. 도메인 단위 파일에서는 같은 테이블의 쿼리가 여러 파일에 흩어진다(kc에서 여러 파일이 같은 테이블을 쓰는 사례가 실재한다).
- **GO-QRY-02 [서비스]** (제안) 자식 테이블은 아래 세 질문이 **모두 예**일 때만 부모 파일에 편입한다. 판단이 서지 않으면 합치지 않는다(기본값은 별도 파일).
  1. 항상 부모 id로만 조회되는가.
  2. 독립 엔드포인트가 없는가.
  3. 부모의 업무 흐름 안에서만 쓰이는가.
  - 편입은 파일 머리 주석에 적는다: `-- owns: orders, order_items`. 편입하지 않은 파일도 `-- owns: <table>`을 적는다.
  - 컬럼 수 수치 기준은 두지 않는다(근거 없음).
  - FK `ON DELETE CASCADE`는 편입 기준이 아니다. 탈퇴 처리 때문에 사용자 소유 테이블 대부분이 `users`에 cascade로 걸려 있어, cascade는 "부모의 일부"를 뜻하지 않는다(kc 실측).
- **GO-QRY-03 [서비스]** (제안, 강제 후보: GO-QRY-07) 부모 파일이 크기 상한을 넘으면 자식을 `<child>.sql`로 **반드시** 분리한다. 상한 초과는 실패 조건이다.
  - 파일 상한은 GO-ST-07의 파일 줄 수 수치를 `.sql`에 적용한다(외부 자료, 미검증). 쿼리 수 상한은 아직 수치가 없다.
  - 분리해도 sqlc 함수 이름·시그니처는 바뀌지 않는다. 이름은 `-- name:`이 정하기 때문이다. 그래서 호출 코드는 그대로다.
- **GO-QRY-09 [장비]** (제안, 미확인) 장비형 4곳은 `.sql` 쿼리 파일 없이 수기 SQL을 Go에 둔다(GO-DB-03). sqlc에는 SQLite 엔진이 있다(sqlc v1.31.1 `internal/engine/sqlite`). 하지만 장비형에서 sqlc나 테이블별 파일을 쓴 곳은 없다. 적용할 때는 같은 단위로 저장 패키지에 `<table>.go`를 두는 형태를 시험한다.

## 2. 쓰기·읽기 배치
- **GO-QRY-04 [서비스]** (제안, 강제 후보: GO-QRY-07) 쓰기 쿼리는 **한 문장에 한 테이블**만 쓴다. 그 문장은 그 테이블을 `owns:`로 가진 파일에만 둔다.
  - 여러 테이블에 걸친 쓰기는 이름 있는 업무 함수가 한 `malgn.Tx` 안에서 테이블별 함수를 조합한다(GO-ST-03). SQL 한 문장으로 여러 테이블을 쓰지 않는다.
  - 트리거·cascade가 만드는 부수 쓰기는 이 검사의 범위 밖이다. 그 불변식은 DB 제약이 지킨다(AIF-09).
  - 불가피한 예외(쓰기 CTE 등)는 쿼리 이름과 사유를 예외 목록에 둔다. kc는 이 예외가 없고, cloud에는 있다.
- **GO-QRY-05 [서비스]** (제안) 여러 테이블을 조인하는 SELECT는 **중심 테이블** 파일에 둔다.
  - 중심 테이블은 결과 행이 나타내는 엔티티의 테이블이다. 보통 FROM의 첫 테이블이다.
  - 중심이 없는 집계·대시보드는 용도 이름의 리포트 파일(`report_<용도>.sql`)에 둔다. 리포트 파일에는 쓰기 문장이 없고, `owns:`도 비어 있다.
  - 소유 조건(principal 컬럼)이 없는 읽기는 이름에 `Unscoped`를 붙인다(GO-DB-17). 테이블 접두어와 함께 쓴다(`OrdersLockUnscoped`).

## 3. 데이터 접근 계층과 한 행 규칙
- **GO-QRY-06 [서비스]** (제안, 강제 후보: GO-QRY-07) `<table>.sql.go`가 곧 데이터 접근 계층이다. 쿼리를 감싸기만 하는 DAO·Repository 계층은 두지 않는다.
  - 감싸면 시그니처가 두 벌이 된다. 그러면 생성물 diff 검증(GO-DB-01)이 래퍼 쪽 변경을 보지 못한다. 교체용 인터페이스도 두지 않는다(GO-TST-01).
  - sqlc는 `Queries` 구조체 하나를 전체에 만든다. 그래서 파일 배치는 컴파일러가 강제하지 않는 관례이고, `owns:` 검사가 이를 강제한다.
- **GO-QRY-08 [공통]** (제안, 강제 후보: 아키텍처 테스트) 테이블에 고유한 **한 행 규칙**(상태 전이·불변식·파생 값·API 변환)이 있을 때만 `internal/<자원>/<table>.go`에 순수 함수로 둔다. 규칙이 없으면 파일을 만들지 않는다.
  - 메서드가 아니라 함수로 쓴다. sqlc 생성 구조체에는 다른 패키지에서 메서드를 붙일 수 없기 때문이다: `func CanPublish(c db.Course) error`.
  - 생성 패키지는 **타입으로만** 참조한다(`db.Course`). 접근 수단(`db.New`·`Queries`·`DBTX`)은 쓰지 않는다. pgx(`pgtype` 포함)·`database/sql`·드라이버는 import하지 않는다. nullable 필드는 `.String`·`.Valid` 접근만 하면 import가 필요 없다.
  - 이렇게 두면 실DB 없이 결정적으로 단위 테스트할 수 있다. 실DB 의무(GO-TST-01)는 쿼리·Tx 테스트에 남는다.

```go
// arch_test.go — GO-QRY-08 (강제 후보). tables = 모든 owns: 목록의 합집합
for _, f := range parseGoFiles(t, "internal", skip) { // _test.go 제외
  if !tables[strings.TrimSuffix(filepath.Base(f.Name), ".go")] { continue }
  for _, s := range f.AST.Imports {
    if p, _ := strconv.Unquote(s.Path.Value); strings.HasPrefix(p, "github.com/jackc/pgx") || p == "database/sql" {
      t.Errorf("%s: [GO-QRY-08] %s import — 대신: 행 구조체를 인자로 받는 순수 함수", f.Pos(s), p)
    }
  }
  ast.Inspect(f.AST, func(n ast.Node) bool {
    if sel, ok := n.(*ast.SelectorExpr); ok && isPkg(sel.X, dbPath) && banned[sel.Sel.Name] { // New·Queries·DBTX
      t.Errorf("%s: [GO-QRY-08] db.%s — 대신: 호출자가 조회한 행을 넘긴다", f.Pos(sel), sel.Sel.Name)
    }
    return true
  })
}
```

## 4. 검사
- **GO-QRY-07 [서비스]** (제안, 강제 후보: `.sql` 정적 테스트) 아래 셋을 정적 테스트로 검사한다. 위반 샘플 자기시험(GO-TST-10)과 함께 둔다.
  1. 마이그레이션에 있는 모든 테이블이 **정확히 한 파일**의 `owns:`에 나온다.
  2. 쓰기 문장(`INSERT INTO`·`UPDATE`·`DELETE FROM`)의 대상은 그 파일이 소유한 테이블뿐이고, 한 문장에 한 테이블이다. 예외 목록(GO-QRY-04)은 통과시킨다.
  3. 파일 크기 상한(GO-QRY-03).
  - 한계: 쓰기 대상 추출은 정규식 근사다. 먼저 주석을 지운다. 그다음 `ON CONFLICT … DO UPDATE SET`과 `FOR [NO KEY] UPDATE [SKIP LOCKED]`를 지운다. 이를 지우지 않으면 쓰기로 오탐한다. CTE 안의 쓰기와 별칭은 놓칠 수 있다. 정확도가 필요하면 sqlc 파서 출력이나 PG 파서로 바꾼다.
