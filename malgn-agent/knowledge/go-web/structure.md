# Go 웹개발 표준 — 디렉터리·계층·import 경계

> owner: trainer

규칙 ID·강제 표시·적용 범위 태그의 뜻은 플러그인 루트 기준 `knowledge/go-web/principles.md` "표기" 절을 따른다.

## 1. 디렉터리·명칭
- **GO-ST-01 [서비스]** (규율) 디렉터리는 아래 구조로 둔다. 선례: `cmd/` 아래 서브커맨드 바이너리, `db/queries`·계약 디렉터리, sqlc 생성물을 쓰는 서비스형 저장소들.
  ```
  cmd/<app>/main.go          조립만. 서브커맨드 serve/worker/admin
  internal/<도메인>/          routes.go · <엔드포인트>.go · service.go · limits.go
  db/queries/<모델>.sql → db/ sqlc 생성물 (-- name: 으로 한 파일에 여러 쿼리)
  migrations/NNNN_name.up.sql
  api/openapi.yaml           계약 정본 (GO-API-03)
  ```
  - 서브커맨드 구성만 따라 하고 루트에 package main 파일을 수십 개 두는 구조는 GO-ST-04 위반이다.
- **GO-ST-02 [장비]** (강제: 바이너리별 import·링크 금지 검사) 바이너리는 신뢰 경계(OS 사용자·권한)마다 나눌 수 있다.
  - 선례: 바이너리별 금지 import 표를 검사하는 `importcheck`, `go list -deps`로 링크된 패키지를 단언하는 테스트. 장비형 저장소의 분할 수는 3~11개다.
  - DB를 여는 패키지는 하나만 둔다.
- **GO-ST-10 [공통]** (제안) (외부 자료, 미검증) 업무 명칭을 하나로 통일한다. 경로·파일·테이블·프런트 feature·컴포넌트가 같은 용어를 쓴다.
  - 예: `courses/list.go`·`GET /api/courses`·`courses` 테이블.
- **GO-ST-11 [공통]** (제안) (외부 자료, 미검증) 메서드+경로 하나에 대표 구현 파일을 하나 둔다. 여러 엔드포인트를 handler 파일 하나에 모으지 않는다.
  - 이유(사내 사례): handler 파일 하나가 1,200줄을 넘고, `main` 단일 패키지에 모든 것이 들어가고, 서비스 패키지가 1~2만 줄이 된다.

## 2. 계층
- **GO-ST-03 [공통]** (규율, 미결 5) 계층은 `handler → service → 저장소` 3단으로 나눈다.
  - 저장소는 서비스형이면 sqlc `Queries`, 장비형이면 store 함수다.
  - 기계 강제는 연결 소유 규칙(GO-ST-05 — [서비스]는 R-DB-DRIVER, [장비]는 소유 테스트를 둔 저장소만)뿐이다.
  - handler: 디코드·형식 검증·응답을 맡는다.
  - service: 규칙과 Tx 경계를 맡는다. 순수 판정 로직(권한 판정·위험도 계산 등)은 DB에 의존하지 않는 패키지로 분리한다.
  - 이유: 경계가 없으면 코드가 한곳으로 쏠린다 — `main` 한 패키지에 핸들러·CLI·워커가 섞이고, 핸들러가 SQL을 직접 쓰며 1,200줄이 되고, 서비스가 1~2만 줄이 된다. 3단 경계가 실제로 돌아가는 곳은 handler→service→sqlc 구조의 서비스형 저장소와 서비스→저장소 인터페이스 구조의 장비형 저장소다.
- **미결 5 절충안** (외부 자료, 미검증): 수직 모듈 + 엔드포인트 파일 구조를 쓰고, 서비스는 필요할 때만 추출한다.
  - 단순 CRUD는 엔드포인트 파일에서 검증·권한·sqlc 호출까지 처리한다. 복잡한 업무만 HTTP와 독립된 함수로 뽑는다.
  - 핸들러가 sqlc를 직접 호출하는 구조로 동작하는 서비스형 저장소가 있다.
  - GO-ST-11과 함께 쓸 수 있다.

## 3. 금지·경계
- **GO-ST-04 [공통]** (제안: 아키텍처 테스트) `package main`은 `cmd/` 아래에만 둔다.
  - 기존 저장소는 래칫(GO-TST-17, 제안)으로 이행한다.
- **GO-ST-05 [공통]** (강제(부분): [서비스] `malgn check` R-DB-DRIVER / [장비] 규율 — 강제 후보: 드라이버 import 소유 테스트) **DB 연결·풀 생성 API**는 저장 계층만 쓴다.
  - pgx **타입**(`pgx.Tx`, `pgx.ErrNoRows`, `pgtype.*`)은 어느 계층에서나 쓸 수 있다. `malgn.Tx`가 fn에 `pgx.Tx`를 넘기기 때문이다.
  - R-DB-DRIVER:
    - 금지: `database/sql`·`lib/pq`·`pgxpool` import, `pgx.Connect`·`ConnectConfig` 호출. 테스트 파일은 제외한다.
    - "대신:" 안내: `malgn.DB`/`malgn.Tx`를 `db.New`에 넘긴다.
  - malgn-go를 쓰지 않는 코드의 선례: 정규식으로 `pgxpool`·`pgx.Connect`·`sql.Open`·`database/sql`을 찾는 테스트.
    - 정규식은 주석·문자열에서도 오탐한다.
    - go/parser는 import·선언만 본다. 선례: `*Pool` 메서드 동결 테스트.
  - [장비] (규율) sqlite 드라이버 import는 저장 패키지(store·migrate·백업처럼 DB 파일을 직접 여는 곳)만 한다. 사내 장비형 대부분이 이렇다.
  - [장비] (제안) `database/sql` import까지 store·migrate로 좁히는 것은 선례 1곳이다 — 채택한 저장소만 건다. 이때 store는 `ErrNoRows` 같은 에러를 자기 이름으로 다시 내보낸다.
- **GO-ST-06 [공통]** (제안) 외부 의존은 허용 목록에 있어야 한다.
  - 목록에는 의존마다 사유 1줄을 적고, 의존을 추가한 커밋에서 함께 갱신한다.
  - 선례: `importcheck` 1곳. `// indirect` 표기로 우회하는 것까지 잡는다.

장비형 소유 테스트 의사코드(그대로는 컴파일되지 않음):
```go
// [장비] sqlite 드라이버는 저장 패키지만(규율). "database/sql" 항목은 (제안)을 채택했을 때만 넣는다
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
- `.claude`를 제외하지 않으면 워크트리 사본까지 검사한다(수천 파일). `go test ./...`는 점(.) 디렉터리를 건너뛰지만, 직접 WalkDir로 순회하면 건너뛰지 않는다.
- depguard는 보조 수단이다. 대상 경로가 사라져도 규칙이 경고 없이 남는다.

## 4. 크기·복잡도
- **GO-ST-07 [공통]** (제안) 크기·복잡도는 경고/실패 2단계로 검사한다. 수치는 실측한 뒤 조정한다.

| 항목 | 사내 제안 | (외부 자료, 미검증) |
|---|---|---|
| 비테스트 파일 줄 수 | 800 / 1,200 | 200 / 300 |
| 패키지·모듈 | 비테스트 합 5,000줄 실패 | 직접 파일 15 / 25개 |
| 함수 길이·매개변수·중첩·순환복잡도 | 없음 | 30/60줄 · 3/5개 · 2/3단 · 7/10 |
- 사내 저장소에는 수치 근거가 없고, 쏠림 사례만 있다: 2만 줄짜리 서비스 패키지, 1,300줄짜리 스케줄러 파일.
- 적용 범위: 코어를 쓰지 않기로 결정한 새 저장소는 처음부터 강제한다. 기존 저장소는 래칫으로 적용한다(GO-TST-17).
- 생성 코드·마이그레이션·외부 코드는 검사에서 제외한다.
- 한도를 피하려고 의미 없이 분할(`utils.go`·`misc.go`)하거나, 코드를 압축하거나, 이름을 축약하지 않는다. 예외는 GO-TST-18을 따른다.

## 5. 조립·모듈
- **GO-ST-08 [공통]** (규율) DI 컨테이너를 쓰지 않는다.
  - 필드 주입을 쓰고, 외부 의존은 옵션 묶음으로 받아 테스트에서 교체한다.
  - 코드 주석에는 결정 ID를 단다.
- **GO-ST-09 [공통]** (규율) 버전을 고정한다.
  - 프레임워크는 태그 버전으로 require한다(malgn-go에 아직 태그가 없다 — `principles.md` "malgn-go 현재 공백" 1).
  - 툴체인은 `go.mod`의 `toolchain` 지시어로 고정한다.
  - 검사 도구는 `go run mod@ver`로 실행한다.
