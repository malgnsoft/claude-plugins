# 06. 테스트와 게이트

## 1. 실DB와 테스트 대역
- **GO-TST-01 [공통]** DB는 목으로 대체하지 않는다. sqlmock 같은 DB 목은 금지다. 8곳 모두 실DB로 테스트한다.
- **GO-TST-02 [공통]** 외부 시스템 경계(결제·IdP·WG·메일)에는 fake를 써도 된다. 대신 계약 테스트나 녹화한 응답으로 fake가 실제와 같은지 검증한다.
  - 선례: vpn 가짜 IdP(JWKS 서빙)·mock WG·mock transport, kc 어댑터 fake와 `buildOpts` 교체.
- **GO-TST-03 [공통]** 게이트에서는 **DB가 없으면 실패**한다. skip을 허용하지 않는다. skip을 허용하면 "통과"가 실제로는 "미실행"이다.
  - 위반 사례: go·cloud는 `MALGN_TEST_ADMIN_DSN`이 없으면 skip한다(`testpg.go:37-40`).
  - 강제 사례: kc `check-contract.sh`(Skip 1개면 FAIL), scan `noskip_test.go`(세부 미확인).
- **GO-TST-04 [공통]** 테스트마다 일회용 DB를 쓴다.
  - [서비스] 랜덤 이름으로 PG DB와 role을 만들고 끝나면 정리한다. 문서에 있는 DBA SQL을 그대로 실행한다(go `testpg.go:1-4`). 고아 DB는 주기적으로 쓸어 낸다(scan `dbtest.go:40-55`).
  - [장비] `t.TempDir()` 안에 SQLite를 만들고 마이그레이션까지 적용한다(vault `dbtest`, vpn `apitest`).
- **GO-TST-05 [공통] (제안)** 시험 값은 example.com과 RFC 5737 대역만 쓴다(vpn 1곳). 정책을 바꿀 때 픽스처도 함께 점검한다. scan에서는 TEST-NET 픽스처가 정책 변경 뒤 ALWAYS_DENY로 바뀐 일이 있다.
- **GO-TST-06 [공통]** 시계는 주입한다(kc `routes.go:136`, vault `dbtest.Clock`). scan에서는 호스트 시계가 어긋나 e2e가 막힌 일이 있다.
  - 포트는 `:0`으로 받는다 **(제안)**. wall에서 포트 경합으로 테스트가 간헐적으로 실패했다.

## 2. 골든·매트릭스
- **GO-TST-07 [공통]** 출력 바이트 자체가 계약인 경우 `testdata` 골든 파일로 고정한다(wall `render_test.go:18-59`). 갱신은 `-update` 플래그로만 한다 **(제안)**.
- **GO-TST-08 [공통]** 전 라우트 × 전 역할 매트릭스를 테스트한다. 라우트 목록은 **라우트 표(GO-API-01)에서 읽는다**.
  - 거부 응답에서는 상태 코드, **DB 불변**, 감사 기록을 함께 확인한다.
  - 강제 사례: vpn `TestRBACMatrix`(`rbac_test.go:120-168`), kc `admin_role_matrix_test`, scan `TestAC119`.
  - 허용 경로는 응답 코드만 보지 말고 업무 결과까지 확인한다.
- **GO-TST-09 [서비스]** 교차 테넌트·교차 사용자 IDOR 매트릭스를 둔다(GO-SEC-12, scan `TestAC113`).

## 3. 검사기 품질
- **GO-TST-10 [공통]** 검사기는 스스로를 시험한다.
  - 위반 샘플을 넣었을 때 탐지하지 못하면 검사기를 FAIL로 처리한다.
  - 검사 대상이 0개여도 FAIL이다.
  - 선례: access ci 0단계(`ci.sh:227-228`), kc `routes_test.go:172`, vpn `--self-test`, wall 게이트 뮤테이션.
  - 억제 원장(suppression 목록)과 코드의 `#nosec`은 양쪽 방향으로 대조한다(wall).
- **GO-TST-11 [공통]** 리뷰에서 지적된 항목은 회귀 테스트로 남긴다(vault `review_fixes_test.go`, vpn `p1audit_test.go`). 파일 이름은 라운드명(`_r1`)이 아니라 주제로 짓는다 **(제안)**.
- **GO-TST-17 [공통]** 구조 검사 출력과 도입 방식.
  - 출력은 `경로:줄: [규칙ID] 측정값 (허용값) — 대신: …` 형식이다. 이 형식은 외부 자료(미검증)의 `FAIL courses/publish.go: 382 lines (max 300)`에 우리 "대신:" 형식(AIF-01)을 합친 것이다.
  - 신규 저장소: 처음부터 강제한다.
  - 기존 대규모 저장소: **래칫**으로 도입한다. 먼저 위반 목록을 `arch-baseline.txt`로 기록한다. 그 뒤 새로 생기거나 늘어난 위반만 FAIL로 처리하고, 기존 위반이 줄면 목록도 함께 줄인다.
  - 래칫 방식의 출처는 외부 자료(미검증)다. 우리 쪽 실적은 없다. **(제안)**
- **GO-TST-18 [공통]** 검사 예외와 약화 금지.
  - 예외 항목에는 경로·규칙·사유·승인자·재검토일을 적고 **사람 승인**을 받는다. 출처는 외부 자료(미검증)다.
  - 우리 쪽 유사 실적: access `allow.txt`(검토 ID, "변경은 security 검토 대상"), wall gosec 억제 원장.
  - AI가 통과를 목적으로 다음을 하면 **금지**다.
    - 한도·제외 목록·기준선을 완화하는 것.
    - 검사 스크립트를 수정하는 것.
    - assertion을 약화하는 것.
    - 테스트를 삭제하거나 skip하는 것.
  - 강제: 게이트 파일(검사기·기준선·예외 목록)의 지문을 메타에 기록한다(GO-TST-14). 지문이 바뀐 변경은 사람 리뷰를 거쳐야 한다. wall `local-ci.py`의 게이트 민감 파일 지문이 선례다.

## 4. 단일 게이트
- **GO-TST-12 [공통]** 원격과 로컬이 **같은 명령**(`make gate`)을 실행한다.

| 순서 | 단계 | 근거 |
|---|---|---|
| 0 | 검사기 자기시험 | access |
| 1 | 생성물 재생성 + diff 0(sqlc·TS·embed) | kc |
| 2 | `go build`, 장비는 arm64·amd64 교차 빌드 | vpn·access |
| 3 | vet·gofmt·staticcheck | access |
| 4 | `go test -race -count=1 ./...`(실DB, skip 0) | vpn·access |
| 5 | `malgn check`·아키텍처 테스트·의존 허용 목록 | go·access |
| 6 | 정합 검사(문서·env·스펙) | vpn·go |
| 7 | govulncheck·비밀 스캔 | vpn·access |
| 8 | [장비] 출시 산출물 심볼 검사 | vpn·access |
- **GO-TST-13 [공통]** 도구는 버전을 고정해 실행한다(`go run mod@ver`). 게이트 동시 실행은 잠금으로 막는다. access에서는 4개 트랙이 동시에 돌아 -race 테스트가 시간 초과됐다(`ci.sh:38-40`).
- **GO-TST-14 [공통]** 결과 메타와 판정 주체.
  - `make gate`가 마지막 단계에서 `gate-result.json`을 쓴다. 담는 값: 커밋, dirty 여부, 게이트 파일 sha256, 시작·종료 시각, 단계별 결과.
  - **판정은 병합을 실행하는 주체(사람 또는 PM 에이전트)가 한다.** 병합 직전에 `make verify-meta`를 실행한다.
    - 검사 항목: commit==병합 대상 HEAD, dirty=false, 게이트 sha256 일치, 전 단계 PASS.
    - 결과는 exit code로 낸다.
  - 원격 CI가 막혔을 때도 이 절차가 대체 경로다(wall의 지문·STALE-BASE 판정이 선례). wall의 2,189줄 구현을 그대로 가져오지는 않는다.
  - `verify-meta`를 구현하기 전까지는 **규율**이다.

## 5. 실기 증빙
- **GO-TST-15** 셸·systemd·배포 스크립트·커널 기능을 바꾸면 실제 대상 환경에서 실행한 결과를 첨부한다. 첨부하지 않으면 리뷰를 통과시키지 않는다.
  - 결과 형식은 `RESULT <id> PASS|FAIL|PARTIAL`에 GO-TST-14 메타를 붙인 것이다(vault `run.sh`, access s09 보강). 고정 버전은 sha256 핀으로 확인한다(vault `pins.env`).
  - 적용 범위: [장비] 필수(x86 실기). [서비스] 배포 스크립트는 staging에서 실행한 결과로 대신한다 **(제안)**.
  - 사고 사례:
    - vpn rc4.2: x86 실기에서 돌려 보지 않아 FAIL 단언 3건이 남았다.
    - access T-203: 후속 커밋이 근거를 무효로 만들어 정정이 11차까지 이어졌다.
  - 메타 검증기가 생기기 전까지는 **규율**이다.

## 6. 커버리지
- **GO-TST-16 [공통] (제안)** 8곳 모두 커버리지 기준이 없거나 확인되지 않았다. 그래서 수치 임계는 두지 않는다.
  - `-coverprofile`은 보고용으로만 남긴다.
  - 실패 조건은 **구조 커버리지**로 정한다. 전 라우트가 매트릭스에 포함됐는지, 전 마이그레이션이 적용됐는지, 전 code가 enum에 있는지를 본다.
  - 실행 시간은 vault만 실측했다(1분 4.6초). 나머지는 미확인이다.
