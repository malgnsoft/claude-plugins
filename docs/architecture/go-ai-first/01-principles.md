# 01. AI-first 원칙

각 원칙은 **규칙 / 위반 시 생긴 일 / 기계 강제 수단** 순서로 적는다. 원칙 ID는 `AIF-nn`이다. 세부 규칙 ID는 02~08에 있다.

## AIF-01. 규칙은 검사기에 둔다. 위반 메시지는 "대신·이유"까지 알려 준다
- 규칙:
  - 금지 규칙마다 ID를 붙인다.
  - 위반은 `파일:줄: [ID] 설명 — 대신: 할 일` 형식으로 출력한다.
  - 문서와 검사기는 같은 ID를 쓴다(GO-WF-07).
- 위반 시: cloud의 "폴더 이동 시 6곳 동시 수정"은 사람 기억에 맡긴 문서 규칙이다. deploy_test가 이 중 일부만 검사한다.
- 강제 수단:
  - go `malgn check`는 11개 규칙을 AST(`gocheck.go` 규칙 함수, 예 `:170-180`)와 정규식(`sqlcheck.go:10-14`)으로 검사한다.
  - access `patterncheck`는 예외를 `allow.txt`에 검토 ID와 함께 기록하게 한다.

## AIF-02. 기능을 끼울 자리는 하나로 고정한다
- 규칙: 라우트는 표 한 곳에 등록한다. 쓰기는 관문 함수 하나를 거친다.
- 위반 시: 경계를 강제하지 않자 서비스 패키지 하나에 기능이 계속 쌓였다(vpn `internal/admin`, scan `internal/service`). 크기는 적지 않고 `wc -l`로 잰다(AIF-06).
- 강제 수단:
  - **등록**: 헬퍼 밖 등록은 panic과 대조 테스트가 잡는다(GO-API-01·03).
  - **쓰기 관문 우회**: 현재 기계 강제가 없다(**규율**). vpn `admin`은 `*sql.Tx`에 직접 SQL을 쓴다. import 테스트로는 관문 우회를 탐지할 수 없다.
  - 후보: `BeginTx`·`*sql.Tx` 호출 위치를 정해 둔 소유 테스트. scan `dao_rule_test`가 `*Pool` 메서드를 동결하는 방식이다. **(제안)**

## AIF-03. 누락이 구조적으로 불가능하게 만든다
- 규칙: 정책 인자 없이 라우트를 등록하는 경로를 두지 않는다. 인자가 비면 기동할 때 panic한다.
- 위반 시: 리뷰 라운드마다 보안 Major가 실제로 나왔다(scan·wall·vault·access·vpn).
- 강제 수단:
  - wall `auth.go:62-67`, access `server.go:131-147`은 권한 인자가 비면 panic한다.
  - vault `server.go:131-150`은 인증 정책이 비면 panic한다. Perm이 비면 `PermSelf`로 채운다.

## AIF-04. 검사기가 헛돌지 않는지도 검사한다
- 규칙: 규칙을 추가할 때 위반 샘플도 함께 둔다. 검사기가 샘플을 FAIL로 판정하지 못하면 검사기 자체를 FAIL로 처리한다.
- 위반 시: vpn depguard에 존재하지 않는 `internal/proxy`·`internal/authz`를 가리키는 죽은 규칙이 남아 있었다.
- 강제 수단: kc `routes_test.go:172`, access `ci.sh:227-228`, vpn `check-no-devauth.sh:22-30`.

## AIF-05. 실행하지 않은 것은 통과가 아니다
- 규칙: 게이트에서 skip은 0이어야 한다. 실행 결과에는 커밋·dirty 여부·해시 메타를 붙인다.
- 위반 시:
  - vpn: 배포 검증 스크립트에 결정적으로 FAIL하는 단언이 3건 있었다. x86 실기에서 실행하지 않았기 때문이다.
  - access: T-203 판정 정정이 11차까지 이어졌다.
  - go·cloud: DSN이 없으면 테스트를 skip한다.
- 강제 수단:
  - kc `check-contract.sh`는 Skip이 1개라도 있으면 실패한다.
  - scan `noskip_test.go`가 있다. 세부 동작은 미확인이다.
  - 결과 메타 판정기는 아직 없다(GO-TST-14).

## AIF-06. 값마다 정본은 한 곳에 둔다. 여러 곳에 있으면 대조 테스트를 둔다
- 규칙: 한계값은 패키지당 `limits.go`에 둔다. 단일 정본이 불가능한 값은 대조 테스트로 묶는다. 구조 수치는 문서에 적지 않는다.
- 위반 시:
  - vault는 CLAUDE.md의 구조 수치를 고치는 커밋을 반복했다.
  - kc의 CLAUDE.md에는 "코드 없음"이 방치됐다.
  - scan의 docs 지도는 실물과 어긋났다.
- 준수 사례: wall은 감사 하한 365일이 3곳에 있다. 단일 정본이 불가능하다는 사유를 적어 두었고, `TestAuditFloorMatchesTrigger`가 3곳의 값을 대조한다(`0008_retention.sql:4-6`).
- 강제 수단: scan의 상한↔OpenAPI 대조 테스트(`openapi_test.go:262`), go `TestGuideQuotesRealFiles`, vpn `check-env-docs.sh`.

## AIF-07. 불확실하면 닫힌 쪽으로 실패한다
- 규칙: 다음 경우에는 요청이나 기동을 거부한다.
  - 테넌트가 없다.
  - 설정이 잘못됐다.
  - 스키마가 드리프트했다.
  - 인증 백엔드에서 오류가 났다.
  - 재인가 조회에서 오류가 났다.
- 위반 시:
  - cloud는 직접 연결의 mTLS 헤더를 신뢰해 인증이 우회됐다(`28ec1be`).
  - scan은 판정 입력을 app 역할로 쓸 수 있었다(RV-492).
- 강제 수단:
  - go `ErrNoTenant`(`dbpool.go:93-108`). 이 거부는 multi·schema 모드에서만 일어난다.
  - scan은 접속 역할을 검증하고 거부한다(`database.go:75-99`).
  - vpn은 체크섬 드리프트가 있으면 기동을 거부한다(`migrate.go:20-28`).

## AIF-08. 맥락은 한 곳에서 끝내고 의존은 최소로 한다
- 규칙: 표준 라이브러리를 우선한다. 직접 의존은 허용 목록에 사유 한 줄과 함께 올린다(GO-ST-06).
- 근거: `go.mod` 직접 require 수는 go 2개, vault 3개, wall·scan 4개, access 6개, vpn 10개, kc 12개다.
- 강제 수단: access `deps-allowlist.txt`와 importcheck. 이 장치는 `// indirect` 표기로 우회하는 것까지 잡는다.
- 위반 사례는 미확인이다. 이 원칙 전체가 **(제안)**이다.

## AIF-09. 시각·순번·불변량은 DB가 정본이다
- 규칙:
  - 시각과 순번은 DB가 매긴다.
  - 앱의 시계는 주입받는다.
  - 불변량은 CHECK·트리거·GRANT로 지킨다.
- 위반 시:
  - scan: KEV seq를 DB가 매기지 않았고, 앱 시각을 썼다.
  - wall: 감사 보존을 연장했다가 다시 단축하는 왕복으로 보존이 우회됐다.
- 강제 수단: wall CHECK(`0008_retention.sql:15`), scan `findings_guard`, Clock 주입(kc `routes.go:136`, vault `dbtest.Clock`).

## AIF-10. 업무 코드는 실제 항목에 붙이고, 인프라는 중앙에서 기계가 강제한다
- 규칙 (제안 — 이 구조 전체를 쓴 사내 저장소는 아직 없다. 신규 저장소 1곳에서 시험한 뒤 확정한다):
  - 업무 코드의 이름과 위치는 테이블·엔드포인트 같은 실제 항목에 고정한다. 엔드포인트마다 파일 하나(GO-ST-11), 테이블마다 쿼리 파일 하나와 그 파일만 쓰는 쓰기(GO-QRY-01·04), 같은 이름(GO-ST-10).
  - 인증·테넌트 격리·트랜잭션·에러 봉투·권한 필수 등록은 업무 코드가 고르는 추상화로 두지 않는다. 중앙 한 곳이 기계로 강제한다(GO-API-01, GO-DB-05·09, GO-API-07).
  - 공통화는 같은 모듈에서 같은 코드가 세 번째로 나올 때만 한다. 이름은 업무 동사로 짓는다(GO-ST-15).
- 이유: AI는 "이 기능은 어디에 있나"를 이름으로 찾는다. 실제 항목 이름이면 검색 한 번으로 닿는다. 추상 계층 이름(service·manager·utils)은 무엇이든 들어갈 수 있어 한곳에 쌓인다.
- 근거:
  - 잘 작동한 쪽: 경로마다 정책을 한 줄로 적는 라우트 표. wall `auth.go:62-67`(`g.Handle(r, 메서드, 경로, 권한, h)`), vault `uiapi/server.go:160`, access `console/server.go:139`, vpn `api/routes.go:12-18`. 누락은 panic이 잡고, 사람과 AI는 한 줄만 읽으면 된다.
  - 비대해진 쪽: 추상 service 패키지(scan `internal/service`, vpn `internal/admin` — 각각 파일 수십 개)와 루트 `package main`(cloud `api/` — 핸들러·CLI·워커가 한 패키지).
- 강제 수단: 인프라 쪽은 위 규칙들의 강제 수단을 따른다. 업무 코드 배치는 아직 **규율**이다. 강제 후보는 `owns:` 정적 테스트(GO-QRY-07)·한 행 규칙 아키텍처 테스트(GO-QRY-08)·GO-DB-17 검사다.
