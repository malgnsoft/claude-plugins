---
name: domain-go-gates
description: malgngo-core를 쓰지 않는 기존 Go 웹 저장소의 테스트·게이트·완료 판정 체크리스트(GO-TST-*·GO-WF) — 실DB skip 0, 매트릭스, 검사기 자기시험, make gate, 실기 증빙. Go 웹 작업이면 먼저 domain-go-new-repo(적용 대상·코어 게이트·트랙 판정)를 거치고, 기존 저장소 트랙으로 판정되면 qa-engineer·devops·backend-dev가 사용한다.
---

# Go 테스트·게이트·완료 판정

**전제**: 같은 워크스페이스에 malgngo-core가 있을 때만 쓴다 — 먼저 Skill `domain-go-new-repo`의 적용 대상 판정·코어 가용성 게이트·트랙 판정을 거친다(코어가 없으면 그 게이트가 멈춤을 정하고, 이 스킬은 쓰지 않는다). 이 스킬은 **기존 저장소 트랙 전용**이다: malgngo-core 프로젝트면 이 스킬을 따르지 않고 `domain-go-new-repo`의 `core-track.md`를 따른다.

**원칙(AIF)**: 실행하지 않은 것은 통과가 아니다 — 게이트 skip은 0, 결과에는 커밋·dirty·해시 메타(AIF-05). 검사기가 헛돌지 않는지도 검사한다 — 위반 샘플을 못 잡으면 검사기가 FAIL(AIF-04).

규칙 본문·이유·선례는 knowledge에 있다. 이 체크리스트는 확인 항목 색인이다. 표시와 태그의 뜻은 `principles.md` "표기" 절이다.

## Read 지시
- 테스트·매트릭스·검사기·게이트·실기 증빙을 만지면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/testing-gates.md` (`make gate` 단계표 포함)
- 슬라이스 범위·완료 조건·리뷰 라운드를 판단할 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/ai-workflow.md`
- 매트릭스가 읽어 올 라우트 표·스펙 대조를 볼 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/api-contract.md`
- 미결 4(원격 CI)와 표기를 확인할 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/principles.md`
- 그 밖의 작업 유형은 `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/legacy-index.md`의 "go-web knowledge 지도"를 본다(지도의 파일은 모두 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/` 폴더에 있다).

## 절차
1. 슬라이스 범위를 확인한다: 수직 기능 하나, 라우트 1~3개·스펙·마이그레이션·매트릭스 포함 테스트를 한 브랜치·한 워크트리에(GO-WF-01).
2. 테스트를 쓴다: 실DB(목 금지), 외부 경계만 검증된 fake, 시계 주입, 매트릭스는 라우트 표에서 읽는다.
3. `make gate`를 원격·로컬 같은 명령으로 돌리고 `gate-result.json`을 남긴다.
4. 셸·systemd·배포 스크립트·커널 기능을 바꿨으면 대상 환경 실행 결과를 첨부한다([장비] x86 실기 필수).
5. 완료 보고는 DoD(GO-WF-02)로 — **실행하지 못한 검사는 성공으로 적지 않고 미실행·남은 위험으로 따로 적는다.**
6. 판정은 병합 주체가 병합 직전에 메타로 한다. 근거 파일을 건드리는 후속 커밋이 생기면 판정을 다시 받는다(GO-WF-05).

## 체크리스트 — 테스트 (`testing-gates.md`)
- [ ] GO-TST-01 DB는 목(sqlmock 등)으로 대신하지 않는다.
- [ ] GO-TST-02 외부 경계(결제·IdP·WG·메일)만 fake, fake는 계약 테스트·녹화 응답으로 검증.
- [ ] GO-TST-03 게이트에서 DB가 없으면 **실패**(skip 허용 금지).
- [ ] GO-TST-04 테스트마다 일회용 DB — [서비스] 랜덤 이름 PG DB·role 생성·정리·고아 DB 청소, [장비] `t.TempDir()` SQLite + 마이그레이션.
- [ ] GO-TST-06 시계 주입.
- [ ] GO-TST-07 출력 바이트가 계약이면 `testdata` 골든.
- [ ] GO-TST-08 전 라우트 × 전 역할 매트릭스, 라우트 목록은 라우트 표에서. 거부 시 상태 코드·**DB 불변**·감사, 허용 시 업무 결과.
- [ ] [서비스] GO-TST-09 교차 테넌트·교차 사용자 IDOR 매트릭스.
- [ ] GO-TST-10 검사기 자기시험 — 위반 샘플 미탐·대상 0개면 FAIL, 억제 원장↔`#nosec` 양방향 대조.
- [ ] GO-TST-11 리뷰 지적은 회귀 테스트로.

## 체크리스트 — 게이트·메타·실기 (`testing-gates.md`)
- [ ] GO-TST-12 원격·로컬 같은 `make gate` (미결 4): 자기시험 → 생성물 diff 0 → build(장비는 arm64·amd64) → vet·gofmt·staticcheck → `go test -race -count=1 ./...` → `malgn check`·아키텍처·의존 목록 → 정합 검사 → govulncheck·비밀 스캔 → [장비] 출시 심볼 검사.
- [ ] GO-TST-13 도구 버전 고정(`go run mod@ver`), 게이트 동시 실행 잠금.
- [ ] GO-TST-14 `gate-result.json`(커밋·dirty·게이트 파일 sha256·시각·단계별 결과). 병합 직전 `make verify-meta`(commit==HEAD, dirty=false, sha256 일치, 전 단계 PASS) — 판정기가 구현되기 전까지는 규율이다.
- [ ] GO-TST-15 실기 증빙 `RESULT <id> PASS|FAIL|PARTIAL` + 메타, sha256 핀. [장비] x86 실기 필수.

## 체크리스트 — 작업 단위·리뷰 (`ai-workflow.md`)
- [ ] GO-WF-01 슬라이스 = 수직 기능 하나. 라우트 표·관문 함수·`limits.go`·스펙 operation 밖의 새 진입점은 반려.
- [ ] GO-WF-02 DoD: 요구·오류 경로·테스트(매트릭스·IDOR), 명칭·경계, 인증·권한·테넌트·정합성, 스펙·생성물·모듈 문서, `make gate` exit 0 + 메타, 미실행 검사 별도 기재. 이 DoD 자체는 (외부 자료, 미검증) 표지가 붙은 규율이다.
- [ ] GO-WF-03 feat → reviewer + **security** r1 → fix → r2 → Green → merge. security 리뷰 생략 금지.
- [ ] GO-WF-04 지적 ID → fix 커밋에서 인용 → 회귀 테스트.
- [ ] GO-WF-05 판정 근거는 메타가 붙은 실행 결과만.

## 채택을 선언한 경우에만 (확정 규칙 아님)
- (제안) GO-TST-05 시험 값은 example.com·RFC 5737 대역 · GO-TST-16 수치 커버리지 임계 없이 구조 커버리지로 판정.
- (제안, 외부) GO-TST-17 구조 검사 출력 형식 + 래칫(`arch-baseline.txt`) · GO-TST-18 예외는 사람 승인, 통과 목적의 한도 완화·검사 수정·assertion 약화·테스트 삭제/skip 금지.
- GO-TST-06의 `:0` 포트, GO-TST-07의 `-update` 전용 갱신, GO-TST-11의 주제별 파일명, GO-TST-15의 [서비스] staging 대체, GO-WF-01의 슬라이스 분할 기준은 각 규칙 안의 (제안) 부분이다.
