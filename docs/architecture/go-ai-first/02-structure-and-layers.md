# 02. 디렉터리·계층·import 경계

## 1. 디렉터리·명칭
- **GO-ST-01 [서비스]** 디렉터리 구성은 아래와 같다. 근거: scan(`cmd/` 7개), kc(`db/queries`·`contract/`), cloud(sqlc).
  ```
  cmd/<app>/main.go          조립만. 서브커맨드 serve/worker/admin
  internal/<도메인>/          routes.go · <엔드포인트>.go · service.go · limits.go
  db/queries/<모델>.sql → db/ sqlc 생성물 (-- name: 으로 한 파일에 여러 쿼리)
  migrations/NNNN_name.up.sql
  api/openapi.yaml           계약 정본 (GO-API-03)
  ```
  - kc는 서브커맨드 구성(`main.go:3-7`)에만 선례로 쓴다. kc는 `server/` 루트 package main에 74개 파일을 두고 있어 GO-ST-04를 어긴다.
- **GO-ST-02 [장비]** 신뢰 경계(OS 사용자·권한)마다 바이너리를 분리해도 된다. vpn은 3개, vault는 10개, access는 11개로 나눴다. DB를 여는 패키지는 하나뿐이어야 한다(access `store/doc.go:3-4`).
- **GO-ST-10 [공통] (제안)** 업무 명칭을 하나로 맞춘다. 경로·파일·테이블·프런트 feature·컴포넌트가 같은 용어를 쓴다(예: `courses/list.go`·`GET /api/courses`·`courses` 테이블·`features/courses`). 출처는 외부 자료이며 미검증이다. 우리 저장소에는 근거가 없다.
- **GO-ST-11 [공통] (제안)** 메서드+경로 하나마다 대표 구현 파일을 하나 둔다. 여러 엔드포인트를 handler 파일 하나에 모으지 않는다.
  - 출처는 외부 자료이며 미검증이다.
  - 우리 저장소의 쏠림 사례가 근거다: access `api.go` 1,222줄, cloud `main` 단일 패키지, vpn·scan 서비스 패키지 1~2만 줄.

## 2. 계층
- **GO-ST-03 [공통]** 계층은 3단이다: `handler → service → 저장소`. 저장소는 서비스형이면 sqlc `Queries`, 장비형이면 store 함수다.
  - 기계 강제는 GO-ST-05(연결 소유)뿐이다. 계층을 건너뛰는 것은 **규율**로 막는다.
  - handler는 디코드·형식 검증·응답만 맡는다(kc `checkout/service.go:3`).
  - service는 업무 규칙과 Tx 경계를 맡는다. 순수 판정 로직은 DB에 의존하지 않는 패키지로 뺀다(scan `authorization`·`risk`).
- **대안 A (권고 채택 여부 미정, 00 미결 5)**: 수직 모듈 + 엔드포인트 파일 + 필요할 때만 서비스 추출. 출처는 외부 자료다.
  - 단순 CRUD는 엔드포인트 파일에서 검증·권한·sqlc 호출까지 끝낸다.
  - 복잡한 업무만 HTTP와 독립된 함수로 추출한다.
  - Repository 계층은 만들지 않는다.
  - 3단에 불리한 근거, 즉 평평한 구조가 실제로 감당한 사례가 있다. cloud는 핸들러가 sqlc를 직접 호출하지만 파일 78개로 동작한다.
  - 대안 A에 불리한 근거, 즉 경계가 없을 때 쏠린 사례가 더 많다. cloud는 `main` 한 패키지에 핸들러·CLI·워커가 섞였다. access 핸들러는 SQL을 직접 쓰다 1,222줄이 됐다. vpn·scan은 서비스가 2만·1.2만 줄이다.
  - 3단 경계로 운영되는 사례: kc(handler→service→sqlc), wall(서비스→저장소 인터페이스).
  - 대안 A의 엔드포인트별 파일 분할은 GO-ST-11과 양립한다. 정해야 할 쟁점은 "서비스 계층을 의무로 둘지"뿐이다.

## 3. 금지·경계
- **GO-ST-04 [공통] (권고 채택)** `package main`은 `cmd/` 아래에만 둔다. 이 규칙을 어기는 곳은 cloud와 kc이고, 이행 방법은 09 §2에 있다. 강제 수단(아키텍처 테스트)은 **(제안)**이다.
- **GO-ST-05 [공통]** DB **연결·풀 생성 API**는 저장 계층만 쓴다. pgx **타입**(`pgx.Tx`·`pgx.ErrNoRows`·`pgtype.*`)은 어느 계층에서나 쓸 수 있다. `malgn.Tx`가 fn에 `pgx.Tx`를 넘기기 때문이다. kc는 db 밖 비테스트 파일 75개가 pgx를 import한다.
  - [서비스] 강제: `malgn check` **R-DB-DRIVER**(`gocheck.go:106-110,153-154`).
    - 금지: `database/sql`·`lib/pq`·`pgxpool` import, `pgx.Connect` 호출. 테스트 파일은 제외한다.
    - 위반 메시지의 "대신:": `malgn.DB`/`malgn.Tx`를 `db.New`에 넘긴다.
  - scan(malgn-go 미사용) 강제: `helper_test.go:157`이 **정규식**으로 `pgxpool`·`pgx.Connect`·`sql.Open`·`database/sql`을 찾는다(`:163`).
    - 정규식은 주석·문자열에서도 오탐한다.
    - go/parser 방식은 import와 선언만 보므로 이런 오탐이 없다. scan `dao_rule_test.go:47`이 이 방식으로 `*Pool` 메서드 집합을 동결한다.
  - [장비] 강제: access `importcheck`(`rules.go:76-84`). `database/sql`·sqlite 드라이버는 store·migrate만 쓴다. store는 `ErrNoRows` 같은 에러를 자체 이름으로 다시 내보낸다(`:77`).
- **GO-ST-06 [공통] (제안)** 외부 의존은 허용 목록에 있을 때만 쓴다. 목록에는 사유 1줄을 적고, 의존 추가와 같은 커밋에서 갱신한다. 강제: access `importcheck`(`check.go:154-170`). 선례는 1곳뿐이다.

장비형 소유 테스트의 의사코드다. 그대로는 컴파일되지 않는다.
```go
// [장비] database/sql·sqlite 드라이버는 internal/store만 (access 방식)
var owners = map[string][]string{"database/sql": {"internal/store"}, "modernc.org/sqlite": {"internal/store"}}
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
- `.claude`를 제외하지 않으면 워크트리 사본까지 검사한다(wall 약 7,450 파일). `go test ./...`는 점 디렉터리를 건너뛰지만, 직접 WalkDir로 순회할 때는 건너뛰지 않는다.
- depguard는 보조로만 쓴다. vpn에 대상이 사라진 죽은 규칙이 남아 있었다.

## 4. 크기·복잡도 (제안 — 수치는 실측 후 조정)
- **GO-ST-07 [공통] (제안)** 크기·복잡도 한도는 아래 표를 기준으로 한다. 경고와 실패 2단계로 둔다.

| 항목 | 우리 제안(경고/실패) | 외부 자료(미검증) |
|---|---|---|
| 비테스트 파일 줄 수 | 800 / 1,200 | 200 / 300 |
| 패키지 비테스트 합계 | — / 5,000줄 | 모듈 직접 파일 15 / 25개 |
| 함수 길이·매개변수·중첩·순환복잡도 | 없음 | 30/60줄 · 3/5개 · 2/3단 · 7/10 |
- 우리 저장소에는 수치 근거가 없다. 있는 것은 쏠림 사례뿐이다: vpn `admin` 20,723줄, scan `service` 12,263줄·`scheduler.go` 1,330줄. 두 열 모두 시작값이고, 실측 뒤 조정한다.
- 신규 저장소는 처음부터 강제한다. 기존 저장소는 래칫으로 적용한다(GO-TST-17).
- 생성 코드·마이그레이션·외부 코드는 검사에서 제외한다.
- 의미 없는 분할(`utils.go`·`misc.go`), 코드 압축, 이름 축약으로 한도를 피하지 않는다.
- 예외 처리 절차는 GO-TST-18을 따른다.

## 5. 조립·모듈
- **GO-ST-08 [공통]** DI 컨테이너를 쓰지 않는다. 필드 주입을 쓰고, 외부 의존은 옵션 묶음으로 받아 테스트에서 교체한다(kc `routes.go:126-155,157-233`). **규율**. 코드 주석에는 결정 ID를 단다(wall·vault·access·vpn).
- **GO-ST-09 [공통]** 버전 고정 규칙(**규율**):
  - 프레임워크는 태그 버전으로 require한다. kc는 의사 버전, cloud는 go.work 전용으로 쓰고 있어 맞지 않는다(09 §3).
  - `go.mod`의 `toolchain` 지시어로 툴체인 버전을 고정한다.
  - 검사 도구는 `go run mod@ver`로 버전을 고정해 실행한다(access ci.sh 3단계).
