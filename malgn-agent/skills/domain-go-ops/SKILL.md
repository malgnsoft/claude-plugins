---
name: domain-go-ops
description: malgngo-core를 쓰지 않는 기존 Go 웹 저장소의 운영 안정성 체크리스트(GO-OPS-*) — 타임아웃, 워커 분리, 종료 순서, 멱등·재시도, 헬스, 설정 검증, 로그, 배포·롤백·백업. Go 웹 작업이면 먼저 domain-go-new-repo(적용 대상·코어 게이트·트랙 판정)를 거치고, 기존 저장소 트랙으로 판정되면 devops·backend-dev·architect가 사용한다.
---

# Go 운영·안정성 작업

**전제**: 같은 워크스페이스에 malgngo-core가 있을 때만 쓴다 — 먼저 Skill `domain-go-new-repo`의 적용 대상 판정·코어 가용성 게이트·트랙 판정을 거친다(코어가 없으면 그 게이트가 멈춤을 정하고, 이 스킬은 쓰지 않는다). 이 스킬은 **기존 저장소 트랙 전용**이다: malgngo-core 프로젝트면 이 스킬을 따르지 않고 `domain-go-new-repo`의 `core-track.md`를 따른다.

**원칙(AIF)**: 설정 오류·의존 nil·스키마 드리프트면 기동을 거부한다(AIF-07). 한계값은 값마다 정본 한 곳(`limits.go`)에 두고, 여러 곳이면 대조 테스트로 묶는다(AIF-06).

규칙 본문·선례 값은 knowledge에 있다. 이 체크리스트는 확인 항목 색인이다. 표시와 태그의 뜻은 `principles.md` "표기" 절이다.

## Read 지시
- 타임아웃·종료·멱등·큐·헬스·설정·로그·배포·백업을 만지면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/ops.md` (선례 타임아웃 값 포함)
- malgn-go 공백(서버 타임아웃·러너 too-new·버전 태그)을 확인할 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/principles.md`
- 배포 시 마이그레이션 적용 경로·러너 거부 조건을 볼 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/db-migrations.md`
- 배포 스크립트 변경의 실기 증빙·게이트 메타를 볼 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/testing-gates.md`
- 그 밖의 작업 유형은 `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/legacy-index.md`의 "go-web knowledge 지도"를 본다(지도의 파일은 모두 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/` 폴더에 있다). 컨테이너 하드닝·CI/CD 일반론은 Skill `domain-devops-deployment-patterns`, 배포 착수 전 로컬 검증은 Skill `domain-pre-deployment-verification-gate`.

## 절차
1. 형태를 확인한다 — 서비스형 배포 단계와 장비형 릴리스 규칙(GO-OPS-12)이 다르다.
2. 타임아웃 값을 `limits.go` 한 곳에 두고 관계식(GO-OPS-02)을 확인한다. 범위를 넘는 작업은 워커·202 job으로 보낸다.
3. 아래 체크리스트를 돌린다.
4. 셸·systemd·배포 스크립트를 바꿨으면 대상 환경 실행 결과를 첨부한다(GO-TST-15).
5. 백업·복구는 사내 표준에 규칙이 없는 **공백**이다. GO-OPS-13(제안)을 채택하지 않았으면 "백업·복구 리허설 없음"을 완료 보고의 남은 위험에 적는다.

## 체크리스트 — 타임아웃·종료
- [ ] GO-OPS-01 `http.Server`에 타임아웃 4종(`ReadHeaderTimeout`·`ReadTimeout`·`WriteTimeout`·`IdleTimeout`)과 `MaxHeaderBytes`를 모두 설정, 값은 `limits.go` 한 곳. 필드 누락 아키텍처 테스트는 강제 후보다(규칙 자체는 필수). [서비스] malgn-go가 서버를 내부에서 만들어 앱은 `ReadTimeout`·`WriteTimeout`을 채울 수 없다 — 우회하지 말고 "미충족(malgn-go 선결 과제)"으로 보고. 스트리밍 응답은 그 핸들러만 `http.ResponseController`로 데드라인 연장(제안).
- [ ] GO-OPS-02 [장비] `외부 호출 < 요청 데드라인 < WriteTimeout`, [서비스] `외부 호출 < 요청 데드라인(기본 30s)`. 넘으면 워커나 202 job으로(예: 90s LLM 호출을 30s 데드라인 요청 안에서 하지 않는다).
- [ ] GO-OPS-03 `signal.NotifyContext` → `/readyz` 실패 → drain 15s → `Shutdown` 30s. 워커는 새 claim 중단·진행분 대기, 끝나지 못한 job은 `interrupted`.
- [ ] GO-OPS-04 panic은 잡 단위와 HTTP 요청 단위에서 recover.

## 체크리스트 — 멱등·재시도
- [ ] GO-OPS-05 생성 요청은 `idempotency_key`(DB UNIQUE), 같은 키·다른 내용은 409, 웹훅 이벤트도 UNIQUE.
- [ ] GO-OPS-06 돈·권한 상태 전이는 단일 함수에서만. 불일치 재시도 입력은 지급하지 않고 audit + 200, 메일·푸시는 같은 Tx의 outbox, 외부 반영 실패는 상태 컬럼 + 재조정기.
- [ ] GO-OPS-07 큐는 lease — lease_token fencing, 만료 시 LEASE_LOST, 결과 불명은 UNKNOWN + hold, 재시도 백오프.

## 체크리스트 — 헬스·설정·로그
- [ ] GO-OPS-09 생존(`/livez`·`/healthz`)과 준비(`/readyz`, DB 확인, 실패 503) 분리, admin은 루프백만. [장비] 공개 헬스 경로는 공개 경로 집합(GO-SEC-01)에.
- [ ] GO-OPS-10 기동 시 설정 엄격 검증·오류면 중단, 의존 nil이면 기능 전체 거부, 위험 기능 무장 스위치 기본 닫힘, 배포 설정은 Go 테스트로 대조.
- [ ] GO-OPS-11 `slog` JSON, 서버 로그 stdout·CLI 로그 stderr, 모든 줄에 `request_id`(에러 봉투와 같은 값), 비밀 금지, 감사는 DB·앱 로그는 stdout.

## 체크리스트 — 배포·릴리스
- [ ] GO-OPS-12 [서비스] 빌드 → 업로드 → 백업 → 마이그레이트 → 전환 → 재시작 → readyz 게이트 → 자동 롤백, 운영 배포는 사람 승인 토큰·dirty 트리 거부, distroless nonroot + `--read-only --cap-drop=ALL`.
- [ ] GO-OPS-12 [장비] `-dirty` 빌드 거부, SHA256SUMS 대역 외 전달, `make repro` 재현 빌드.
- [ ] GO-OPS-12 [공통] 정식 릴리스 전 rc, 프레임워크는 태그 배포.

## 채택을 선언한 경우에만 (확정 규칙 아님)
- (제안) GO-OPS-08 [서비스] 속도 제한 방식 선언 — 프로세스 로컬 토큰버킷은 노드 N개면 한도 N배. (a) 단일 노드 선언·설정 검사 고정 또는 (b) 로그인·결제 버킷만 PG 공유 카운터.
- (제안) GO-OPS-13 백업·복구 공백 메우기 — 정기 백업·보존 기간·RPO/RTO 선언, 릴리스마다 복구 시험 1회 + 결과 메타. 채택하지 않으면 공백을 남은 위험으로 보고한다(절차 5).
- (제안) GO-OPS-14 정적 산출물만 바뀐 변경은 fast 배포 — Go 코드·마이그레이션 diff 0은 게이트가 판정, readyz 게이트·롤백은 유지.
- GO-OPS-11의 PII 마스킹, GO-OPS-12의 롤백 대상 이미지 스키마 버전 확인은 각 규칙 안의 (제안) 부분이다.
