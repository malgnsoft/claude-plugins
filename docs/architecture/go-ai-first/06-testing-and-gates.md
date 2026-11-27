# 06. 테스트와 게이트

## 1. 실DB와 테스트 대역
- **GO-TST-01 [공통]** (규율) DB는 목(sqlmock 등)으로 대신하지 않는다. 근거: 8곳 모두 실DB로 테스트한다.
- **GO-TST-02 [공통]** (규율) 외부 시스템 경계(결제·IdP·WG·메일)는 fake로 대신해도 된다.
  - 단, 계약 테스트나 녹화한 응답으로 fake를 검증한다.
  - 선례: vpn 가짜 IdP(JWKS 서빙)·mock WG, kc 어댑터 fake와 `buildOpts` 교체.
- **GO-TST-03 [공통]** (강제: 게이트의 skip 0 검사) 게이트에서는 DB가 없으면 테스트가 **실패**해야 한다. skip이 허용되면 "통과"가 사실상 "미실행"이 된다. 선례: kc `check-contract.sh`, scan `noskip_test.go`(세부 미확인).
  - 반례: go·cloud는 DSN이 없으면 skip한다(`testpg.go:37-40`).
- **GO-TST-04 [공통]** (규율) 테스트마다 일회용 DB를 쓴다.
  - [서비스] PG DB와 role을 랜덤 이름으로 만들고 끝나면 정리한다. DBA SQL은 문서의 것을 그대로 실행한다(go `testpg.go:1-4`). 남은 고아 DB는 쓸어 낸다(scan `dbtest.go:40-55`).
  - [장비] `t.TempDir()` 안에 SQLite를 만들고 마이그레이션을 적용한다(vault `dbtest`, vpn `apitest`).
- **GO-TST-05 [공통]** (제안) 시험 값은 example.com과 RFC 5737 대역만 쓴다(vpn 1곳).
  - 정책을 바꾸면 픽스처도 함께 점검한다. scan에서는 TEST-NET 픽스처가 ALWAYS_DENY로 바뀐 사례가 있다.
- **GO-TST-06 [공통]** (규율) 시계를 주입한다(kc `routes.go:136`, vault `dbtest.Clock`). scan에서는 호스트 시계가 어긋나 e2e가 차단됐다.
  - 포트는 `:0`으로 받는다(제안). wall에서 포트 경합으로 간헐 실패가 있었다.

## 2. 골든·매트릭스
- **GO-TST-07 [공통]** (규율) 출력 바이트 자체가 계약인 것은 `testdata` 골든으로 고정한다(wall `render_test.go:18-59`). 골든 갱신은 `-update` 플래그로만 한다(제안).
- **GO-TST-08 [공통]** (강제: 매트릭스 테스트) 전 라우트 × 전 역할을 매트릭스로 검사한다. 라우트 목록은 **라우트 표(GO-API-01)에서 읽어 온다**.
  - 거부될 때는 상태 코드, **DB 불변**, 감사 기록을 단언한다.
  - 허용될 때는 업무 결과까지 확인한다.
  - 선례: vpn `TestRBACMatrix`(`rbac_test.go:120-168`), kc `admin_role_matrix_test`, scan `TestAC119`.
- **GO-TST-09 [서비스]** (강제: IDOR 매트릭스 테스트) 교차 테넌트·교차 사용자 IDOR 매트릭스를 둔다(scan `TestAC113`).

## 3. 검사기 품질
- **GO-TST-10 [공통]** (강제: 검사기 자기시험) 검사기에 위반 샘플을 넣어 돌린다.
  - 샘플을 잡아내지 못하면 FAIL이다. 검사 대상이 0개여도 FAIL이다.
  - 선례: access `ci.sh:227-228`, kc `routes_test.go:172`, vpn `--self-test`, wall 게이트 뮤테이션.
  - 억제 원장과 `#nosec`은 양방향으로 대조한다(wall).
- **GO-TST-11 [공통]** (규율) 리뷰에서 나온 지적은 회귀 테스트로 남긴다(vault `review_fixes_test.go`, vpn `p1audit_test.go`). 파일 이름은 라운드명이 아니라 주제로 짓는다(제안).
- **GO-TST-17 [공통]** (제안) (외부 자료, 미검증) 구조 검사의 출력 형식과 도입 방식.
  - 출력은 `경로:줄: [규칙ID] 측정값 (허용값) — 대신: …`이다. 외부 자료의 출력 형식에 AIF-01의 "대신:"을 합친 것이다.
  - 신규 저장소는 처음부터 강제한다.
  - 기존 저장소는 **래칫**으로 도입한다.
    1. 위반 목록을 `arch-baseline.txt`로 기록한다.
    2. 새로 생기거나 늘어난 위반만 FAIL로 처리한다.
    3. 위반이 줄면 목록도 함께 줄인다.
  - 우리 저장소에서 써 본 적은 없다.
- **GO-TST-18 [공통]** (제안) (외부 자료, 미검증) 검사 예외 절차와 검사 약화 금지.
  - 예외에는 경로·규칙·사유·승인자·재검토일을 적고 **사람 승인**을 받는다. 우리 쪽 유사 선례: access `allow.txt`(검토 ID 기재, "변경은 security 검토 대상"), wall gosec 억제 원장.
  - AI가 통과만을 목적으로 다음을 하는 것은 금지다.
    - 한도·제외 목록·기준선 완화
    - 검사 스크립트 수정
    - assertion 약화
    - 테스트 삭제·skip
  - 강제 후보: 게이트 파일(검사기·기준선·예외 목록)의 지문을 결과 메타에 담는다. 지문이 바뀌면 사람 리뷰를 거친다. 판정기는 GO-TST-14의 `verify-meta`이고, 아직 없다. 선례로 wall `local-ci.py`의 민감 파일 지문이 있다.

## 4. 단일 게이트
- **GO-TST-12 [공통]** (규율, 미결 4) 원격과 로컬이 **같은 명령**(`make gate`)을 실행한다. 단계는 아래 순서다.

| 순서 | 단계 | 근거 |
|---|---|---|
| 0 | 검사기 자기시험 | access |
| 1 | 생성물 재생성 후 diff 0(sqlc·TS·embed) | kc |
| 2 | `go build`, 장비는 arm64·amd64 교차 빌드 | vpn·access |
| 3 | vet·gofmt·staticcheck | access |
| 4 | `go test -race -count=1 ./...`(실DB, skip 0) | vpn·access |
| 5 | `malgn check`·아키텍처 테스트·의존 허용 목록 | go·access |
| 6 | 정합 검사(문서·env·스펙) | vpn·go |
| 7 | govulncheck·비밀 스캔 | vpn·access |
| 8 | [장비] 출시 산출물 심볼 검사 | vpn·access |
- **GO-TST-13 [공통]** (규율) 도구 버전을 고정한다(`go run mod@ver`). 게이트가 동시에 돌지 않게 잠근다. access에서는 4개 트랙이 동시에 돌아 -race가 시간 초과됐다(`ci.sh:38-40`).
- **GO-TST-14 [공통]** (규율 — `verify-meta`가 구현되면 강제) 결과 메타를 남기고 판정 주체를 정한다.
  - `make gate`는 마지막에 `gate-result.json`을 쓴다. 담는 값: 커밋, dirty 여부, 게이트 파일 sha256, 시각, 단계별 결과.
  - **판정은 병합을 실행하는 주체(사람 또는 PM 에이전트)가 한다.** 병합 직전에 `make verify-meta`를 돌린다.
    - 검사: commit==병합 대상 HEAD, dirty=false, sha256 일치, 전 단계 PASS.
    - 결과는 exit code로 낸다.
  - 원격 CI가 막혔을 때의 대체 경로로도 쓴다. 선례: wall의 지문·STALE-BASE 판정.

## 5. 실기 증빙
- **GO-TST-15 [공통]** (규율 — `verify-meta`가 구현되면 강제) 셸·systemd·배포 스크립트·커널 기능을 바꾸면 대상 환경에서 실행한 결과를 첨부한다. 첨부가 없으면 리뷰를 통과하지 못한다.
  - 결과 형식: `RESULT <id> PASS|FAIL|PARTIAL` + GO-TST-14 메타(vault `run.sh`, access s09). 버전 고정은 sha256 핀으로 한다(vault `pins.env`).
  - 범위: [장비] x86 실기 실행은 필수다. [서비스] 배포 스크립트는 staging 실행으로 대신한다(제안).
  - 이 규칙의 근거가 된 사례: vpn rc4.2는 x86에서 돌려 보지 않아 FAIL 단언 3건이 나왔다. access T-203은 후속 커밋이 근거를 무효로 만들어 판정을 11차까지 다시 냈다.

## 6. 커버리지
- **GO-TST-16 [공통]** (제안) 수치 임계는 두지 않는다. 8곳 모두 기준이 없거나 확인되지 않았다.
  - `-coverprofile`은 보고용으로만 쓴다.
  - 실패 조건은 **구조 커버리지**다: 전 라우트가 매트릭스에 들어 있는가, 전 마이그레이션이 적용되는가, 전 code가 enum에 있는가.
  - 실행 시간은 vault만 실측했다(1분 4.6초).
