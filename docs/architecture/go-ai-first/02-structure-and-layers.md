# 02. 디렉터리·계층·import 경계

## 1. 디렉터리·명칭
- **GO-ST-01 [서비스]** (규율) 디렉터리는 아래 구조로 둔다. 선례: scan(`cmd/` 7개), kc(`db/queries`·`contract/`), cloud(sqlc).
  ```
  cmd/<app>/main.go          조립만. 서브커맨드 serve/worker/admin
  internal/<도메인>/          routes.go · <엔드포인트>.go · service.go · limits.go
  db/queries/<모델>.sql → db/ sqlc 생성물 (-- name: 으로 한 파일에 여러 쿼리)
  migrations/NNNN_name.up.sql
  api/openapi.yaml           계약 정본 (GO-API-03)
  ```
  - kc는 서브커맨드 구성(`main.go:3-7`)만 선례로 삼는다. kc는 `server/` 루트의 package main에 파일 74개를 두어 GO-ST-04를 어긴다.
- **GO-ST-02 [장비]** (강제: 바이너리별 import·링크 금지 검사) 바이너리는 신뢰 경계(OS 사용자·권한)마다 나눌 수 있다.
  - 선례: access `importcheck`(`rules.go:35-50`), vault `go list -deps`(`main_test.go:79-126`). 분할 수는 vpn 3개, vault 10개, access 11개.
  - DB를 여는 패키지는 하나만 둔다(access `store/doc.go:3-4`).
- **GO-ST-10 [공통]** (제안) (외부 자료, 미검증) 업무 명칭을 하나로 통일한다. 경로·파일·테이블·프런트 feature·컴포넌트가 같은 용어를 쓴다.
  - 예: `courses/list.go`·`GET /api/courses`·`courses` 테이블.
- **GO-ST-11 [공통]** (제안) (외부 자료, 미검증) 메서드+경로 하나에 대표 구현 파일을 하나 둔다. 여러 엔드포인트를 handler 파일 하나에 모으지 않는다.
  - 이유(우리 저장소 사례): access `api.go`가 1,222줄이다. cloud는 `main` 단일 패키지다. vpn·scan은 서비스 패키지가 1~2만 줄이다.

## 2. 계층
- **GO-ST-03 [공통]** (규율, 미결 5) 계층은 `handler → service → 저장소` 3단으로 나눈다.
  - 저장소는 서비스형이면 sqlc `Queries`, 장비형이면 store 함수다.
  - 기계 강제는 연결 소유 규칙(GO-ST-05 — [서비스]는 R-DB-DRIVER, [장비]는 소유 테스트를 둔 저장소만)뿐이다.
  - handler: 디코드·형식 검증·응답을 맡는다(kc `checkout/service.go:3`).
  - service: 규칙과 Tx 경계를 맡는다. 순수 판정 로직은 DB에 의존하지 않는 패키지로 분리한다(scan `authorization`·`risk`).
  - 이유: 경계가 없으면 코드가 한곳으로 쏠린다.
    - cloud: `main` 한 패키지에 핸들러·CLI·워커가 섞였다.
    - access: 핸들러가 SQL을 직접 쓰고 1,222줄이 됐다.
    - vpn·scan: 서비스가 각각 2만 줄·1.2만 줄이다.
    - 3단 경계가 실제로 돌아가는 곳은 kc(handler→service→sqlc)와 wall(서비스→저장소 인터페이스)다.
- **미결 5 절충안** (외부 자료, 미검증): 수직 모듈 + 엔드포인트 파일 구조를 쓰고, 서비스는 필요할 때만 추출한다.
  - 단순 CRUD는 엔드포인트 파일에서 검증·권한·sqlc 호출까지 처리한다. 복잡한 업무만 HTTP와 독립된 함수로 뽑는다.
  - cloud(파일 78개)는 핸들러가 sqlc를 직접 호출하는 구조로 동작하고 있다.
  - GO-ST-11과 함께 쓸 수 있다.

## 3. 금지·경계
- **GO-ST-04 [공통]** (제안: 아키텍처 테스트) `package main`은 `cmd/` 아래에만 둔다.
  - 현재 어기는 곳은 cloud·kc이고, 이행 계획은 09 §2에 있다.
- **GO-ST-05 [공통]** (강제(부분): [서비스] `malgn check` R-DB-DRIVER / [장비] 규율 — 강제 후보: 드라이버 import 소유 테스트) **DB 연결·풀 생성 API**는 저장 계층만 쓴다.
  - pgx **타입**(`pgx.Tx`, `pgx.ErrNoRows`, `pgtype.*`)은 어느 계층에서나 쓸 수 있다. `malgn.Tx`가 fn에 `pgx.Tx`를 넘기기 때문이다. kc에서도 db 밖 비테스트 파일 다수가 pgx를 import한다.
  - R-DB-DRIVER(`gocheck.go:106-110,153-154`):
    - 금지: `database/sql`·`lib/pq`·`pgxpool` import, `pgx.Connect`·`ConnectConfig` 호출. 테스트 파일은 제외한다.
    - "대신:" 안내: `malgn.DB`/`malgn.Tx`를 `db.New`에 넘긴다.
  - scan(malgn-go 미사용) 선례: `helper_test.go:157`가 **정규식**으로 `pgxpool`·`pgx.Connect`·`sql.Open`·`database/sql`을 찾는다(`:163`).
    - 정규식은 주석·문자열에서도 오탐한다.
    - go/parser는 import·선언만 본다. 선례: `dao_rule_test.go:47`의 `*Pool` 메서드 동결.
  - [장비] (규율) sqlite 드라이버 import는 저장 패키지만 한다(access store·migrate, vault database, vpn storage/sqlite·backup). wall은 cmd·events·retention에도 있다.
  - [장비] (제안) `database/sql`까지 store·migrate로 좁히는 것은 access 1곳 선례다(`rules.go:76-84`). store는 `ErrNoRows` 같은 에러를 자기 이름으로 다시 내보낸다(`:77`). wall·vault·vpn은 `database/sql`을 여러 패키지가 import한다.
- **GO-ST-06 [공통]** (제안) 외부 의존은 허용 목록에 있어야 한다.
  - 목록에는 의존마다 사유 1줄을 적고, 의존을 추가한 커밋에서 함께 갱신한다.
  - 선례: access `importcheck`(`check.go:154-170`) 1곳.

장비형 소유 테스트 의사코드(그대로는 컴파일되지 않음):
```go
// [장비] sqlite 드라이버는 저장 패키지만(규율). "database/sql" 항목은 (제안)을 채택했을 때만 넣는다(access 방식)
var owners = map[string][]string{"modernc.org/sqlite": {"internal/store", "internal/migrate"}}
skip := map[string]bool{".git": true, ".claude": true, "node_modules": true, "testdata": true}
for _, f := range parseGoFiles(t, root, skip) {   // go/parser ImportsOnly, _test.go 제외
  for _, spec := range f.AST.Imports {
    p, _ := strconv.Unquote(spec.Path.Value)
    if dirs, ok := owners[p]; ok && !under(f.Dir, dirs) {
      t.Errorf("%s: [GO-ST-05] %s import 금지 — 대신: internal/store 함수를 호출하라", f.Pos(spec), p)
    }
  }
}
// + 위반 샘플 자기시험(GO-TST-10), 검사 대상 0개면 FAIL
```
- `.claude`를 제외하지 않으면 워크트리 사본까지 검사한다(wall 약 7,450 파일). `go test ./...`는 점(.) 디렉터리를 건너뛰지만, 직접 WalkDir로 순회하면 건너뛰지 않는다.
- depguard는 보조 수단이다. 대상 경로가 사라져도 규칙이 경고 없이 남는다(vpn).

## 4. 크기·복잡도
- **GO-ST-07 [공통]** (제안) 크기·복잡도는 경고/실패 2단계로 검사한다. 수치는 실측한 뒤 조정한다.

| 항목 | 우리 제안 | (외부 자료, 미검증) |
|---|---|---|
| 비테스트 파일 줄 수 | 800 / 1,200 | 200 / 300 |
| 패키지·모듈 | 비테스트 합 5,000줄 실패 | 직접 파일 15 / 25개 |
| 함수 길이·매개변수·중첩·순환복잡도 | 없음 | 30/60줄 · 3/5개 · 2/3단 · 7/10 |
- 우리 저장소에는 수치 근거가 없고, 쏠림 사례만 있다: vpn `admin` 20,723줄, scan `scheduler.go` 1,330줄.
- 적용 범위: 신규 저장소는 처음부터 강제한다. 기존 저장소는 래칫으로 적용한다(GO-TST-17).
- 생성 코드·마이그레이션·외부 코드는 검사에서 제외한다.
- 한도를 피하려고 의미 없이 분할(`utils.go`·`misc.go`)하거나, 코드를 압축하거나, 이름을 축약하지 않는다. 예외는 GO-TST-18을 따른다.

## 5. 조립·모듈
- **GO-ST-08 [공통]** (규율) DI 컨테이너를 쓰지 않는다.
  - 필드 주입을 쓰고, 외부 의존은 옵션 묶음으로 받아 테스트에서 교체한다(kc `routes.go:126-155,157-233`).
  - 코드 주석에는 결정 ID를 단다(wall·vault·access·vpn).
- **GO-ST-09 [공통]** (규율) 버전을 고정한다.
  - 프레임워크는 태그 버전으로 require한다(09 §3 선결 1).
  - 툴체인은 `go.mod`의 `toolchain` 지시어로 고정한다.
  - 검사 도구는 `go run mod@ver`로 실행한다(access ci.sh 3단계).
