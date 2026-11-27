# Go 저장소 조사 — milleaccess

> 읽기 전용 조사(2026-11-27). 코드 무수정. 근거는 `파일:줄`·명령 출력. 못 본 것은 "미확인".

## 1. 개요
- 규모: go 533개(spikes 15 포함), `_test.go` 217개·`func Test` 1,177개(spikes 제외 grep), 커밋 579(11-13~11-27, 11-14 하루 313).
- 용도: OpenVPN(2차 인증)+신원·역할 정책으로 SSH 접근을 통제·감사하는 올인원 어플라이언스(ISMS 대응) — `CLAUDE.md:17`.
- 배포: 물리 장비 1대(IDC 1U·8GB), 바이너리 11개(`cmd/`), AlmaLinux 9 이미지·SELinux(`deploy/`). DB = SQLite 단일 테넌트(`CLAUDE.md:20-21`). 프런트 = Nuxt4 CSR을 Go에 embed(`STATUS.md` 불변 줄, `internal/console/uibundle.go`).

## 2. 디렉터리·계층 구조
- `cmd/`(mille-control·signer·helper·agent·vpnctl·tui·diag·update·migrate·tc2-verify·audit) / `internal/` 37패키지(store·migrate·console·auth·rbac·audit·signer…) / `migrations/`(0001~0007 + embed.go) / `tools/`(importcheck·patterncheck·secretscan·devseed·tuf-ceremony) / `test/{e2e,vm}` / `web/` / `spikes/`(별도 go.mod, 버리는 코드 `CLAUDE.md:32`).
- 계층은 "핸들러→서비스→저장소"가 아니라 **프로세스 경계**가 축이다: DB를 여는 프로세스는 control 하나(`internal/store/doc.go:3-4`). console 핸들러가 `store.Tx`에 SQL을 직접 쓴다(`internal/console/api.go:427-457`) — 별도 repository 계층 없음.
- 경계 강제는 도구로 한다: `tools/importcheck/rules.go:35-50` 바이너리별 Direct/Linked 금지(signer·helper는 net/http·store·sqlite 금지, tc2-verify는 표준 라이브러리만), `:76-84` 패키지 소유 규칙(`database/sql`·sqlite 드라이버는 store·migrate만 import), `:57-63` chi는 control 전용, `:27-32` 출시 빌드에 dev 패키지 링크 금지. ci.sh 4단계에서 실행(`scripts/ci.sh:436`).

## 3. 핵심 스택·라이브러리 (`go.mod`)
Go 1.27.4 · 라우터 chi v5.5.0(코어만, middleware 하위 미사용 `deps-allowlist.txt:10`) · DB `modernc.org/sqlite` v1.62.0(cgo 없음)+표준 `database/sql`(sqlx·sqlc·ORM 없음) · 마이그레이션 자체 구현(`internal/migrate`) · 로깅 `log/slog`(`internal/console/server.go:78-81`) · 검증 라이브러리 없음(수기) · 암호 `x/crypto`(SSH 인증서·argon2id `internal/auth/password.go:15-18`), `filippo.io/age`, go-tuf v2. 직접 의존 6개뿐. 설정 로딩 방식은 미확인.

## 4. DB 접근 패턴
- 쿼리: 손으로 쓴 SQL 문자열 + `?` 바인딩(`api.go:200,427-454`). LIKE는 `likeEscape`(`api.go:269`).
- 트랜잭션: `Store.Write(ctx, fn)` 하나 — 쓰기 연결 1개를 goroutine 1개가 채널로 직렬화, 항상 BEGIN IMMEDIATE, 시작 직후 foreign_keys 재확인(`store/doc.go:10-14`, `store.go:231,295-316`). 읽기는 `Read`(query_only·mode=ro). Tx/Reader가 PRAGMA·ATTACH·트랜잭션 제어·다중문·DDL을 텍스트 가드+SQLite authorizer 두 겹으로 거부(`store/doc.go:16-27`, `guard.go`, `policy.go`). 연결 PRAGMA를 열 때 되읽어 대조, 다르면 fail-closed(`doc.go:7-9`).
- ctx: 대기 중 Write는 ctx 취소로 즉시 반환, BEGIN/COMMIT은 `context.WithoutCancel`로 분리(`store.go:244,302`).
- 마이그레이션: 전진 전용 SQL + `schema_migrations`(version·name·checksum·app_version, `migrate/db.go:107-114`, `migrate.go:295`). 적용 전 백업 5개 보존(`migrate.go:22`), 옛 이미지가 새 스키마를 만나면 백업으로 복원 후 감사 이벤트(`migrate.go:347-349`). down 스크립트 없음.
- 테넌시: 단일 테넌트를 CI가 강제(PG·MySQL 드라이버·테넌트 패키지 금지 `tools/importcheck/main.go:6`). 소유권은 WHERE로(`replay_api.go:225-232` — 전체 권한 없으면 `s.user_id = ?`).
- 페이징: cursor+limit(상한 200, cursor 64자 `api.go:179-195`). N+1 대책은 미확인(`labelsOf` 행별 호출 형태 `api.go:197`).

## 5. API·에러·검증
- 응답 봉투 `{ok,data}` / `{ok:false,error:{code,message}}` 일원화(`server.go:357-369`). 도메인 오류 → HTTP 매핑 함수 `fail`(`api.go:129-141`).
- 본문 검증: `decode`가 4KiB 상한·unknown field 거부·후행 데이터 거부(`server.go:374-393`). `MaxBytesReader` 대신 LimitReader — Go 취약점 GO-2026-6859 회피 주석(`:376-377`). 상태 변경은 JSON Content-Type 강제(`jsonOnly :258`).
- OpenAPI·코드 생성 없음. 프런트 계약은 문서(`docs/ui/api-needs.md`, `docs/architecture/t2xx-*-contract.md`)와 Playwright e2e(`scripts/ci.sh:665`)로 맞춘다.

## 6. 인증·권한·보안
- 콘솔 세션 쿠키(저장은 sha256 digest `auth/session_digest.go:5-6`) + TOTP(`consoletotp.go`). 비밀번호 argon2id + 동시 해시 상한, 없는 계정도 더미 검증으로 타이밍 동일화(`limiter.go:20`). 고정 창 rate limiter(`limiter.go:8-13`).
- 권한 판정: 라우트 등록 API가 강제 — `Public`/`Guarded(method, pattern, perm)`만 있고 perm 빈 값·/api 밖 보호 라우트는 panic(`server.go:131-147`). 전역 `gate`가 공개 목록 밖 /api 전부 세션 요구, 인증 백엔드 오류는 503으로 닫힘(`:306-326`), 역할 판정 오류는 거부(`:329-352`). `chi.Walk`로 전 라우트가 게이트를 거치는지 시험(`console_test.go:204-221`).
- CSRF: 표준 `http.NewCrossOriginProtection`(`server.go:90`), Host 가드, X-Forwarded-* 무시(`:288`). 감사: 체인별 해시 사슬+트리거로 UPDATE/DELETE 거부, Verify로 우회 변조 탐지(`internal/audit/doc.go:3-9`); 권한 변경 핸들러는 같은 Tx 안에서 `auditPerm`(`api.go:218,457`).
- 시크릿: 서명키는 별도 프로세스 signer(net/http·DB 링크 금지), secretscan(ci 5단계), 출시 바이너리 심볼 검사로 dev 키·저비용 해셔 배제(`ci.sh:298-305`).
- 결함·수정 이력: `fix` 커밋 97건, 보안 리뷰 문서 다수(`docs/architecture/security-review-*`, `docs/security`+`docs/architecture` 합계 142항목). 예: `fix(trust): T-009 리뷰 지적 — 재실행 거부가 기존 산출물을 지우지 않음…`(git log).

## 7. 테스트
- 1,177 테스트 함수. 목 라이브러리(sqlmock·gomock·testify) 사용 0건 — 실 SQLite 파일(`store.Open(` 쓰는 시험 파일 19개). 감사 해시는 시험 벡터 고정(`audit/doc.go:5`).
- 통합·E2E: `test/e2e/s1.sh`(결과표 md 생성), `test/vm/`(VM 시나리오 하네스, 결과를 `test/vm/results/<UTC>-<시나리오>/`에 커밋), web Playwright e2e.
- CI는 로컬 스크립트 `scripts/ci.sh`(676줄, 원격 CI 없음): 0 자기시험(금지 규칙마다 위반 샘플이 FAIL하는지) → 1 linux/arm64·amd64 빌드 → 1b 출시 산출물 심볼 검사 → 2 `go test ./... -count=1 -race` → 3 gofmt·vet·staticcheck·govulncheck(버전 고정 `go run`) → 4 importcheck·patterncheck → 4b SELinux 컴파일·neverallow·정책 단언 → 5 비밀 스캔 → 5b 삭제 감지(경고) → 6 UI(`ci.sh:9,141-665`). 커버리지 기준·실행 시간은 미확인. 동시 실행 락(`ci.sh:38-40` "4개 트랙이 동시에 돌리면 -race 시험이 시간 초과").

## 8. 안정성·운영
- graceful shutdown: `signal.NotifyContext` + `hs.Shutdown`(`cmd/mille-control/serve.go:614,668`). http.Server 4종 타임아웃·MaxHeaderBytes 16KiB(`:623-624`).
- readiness: `internal/control/readiness.go`, `cmd/mille-control/ready.go`(내용 미확인). recoverer 미들웨어(`server.go:175`).
- 업데이트: TUF 서명(`tools/tuf-ceremony`, `cmd/mille-update`), 스키마 역전 시 자동 복원(4절). 이미지 빌드·VM 시험은 `test/vm/`. fast 배포 모드 류는 없음(장비형, 원격 push 금지 `docs/guides/shared-worktree-git-discipline.md:16`).

## 9. AI 개발 적합성 관찰
- 문서 구조: CLAUDE.md 3.5KB·STATUS.md 2.85KB(3,000B 규율 `CLAUDE.md:6`), docs 9.1MB — `docs/reviewer` 221파일, 리뷰·판정서가 라운드마다 누적(`r1`~`r69`). 커밋 유형 docs 169·test 161·fix 97·feat 70. 설계 정본을 한 문서로 지정(`CLAUDE.md:28` 14-appliance-v1)하고 나머지는 "근거·이력"으로 격하.
- **의존성 통제 `deps-allowlist.txt`의 의미**: go.mod 직접 의존과 모듈 안 패키지가 직접 import하는 외부 모듈은 모두 이 파일에 한 줄(사유 포함)로 있어야 하며 아니면 importcheck가 FAIL(`deps-allowlist.txt:1-5`, `tools/importcheck/check.go:154-170`). "후보라고 미리 적지 않는다 — 실제로 쓰기 시작할 때 추가"(`:5`), 추가는 같은 커밋에서. 즉 AI가 편의로 라이브러리를 끌어오는 것을 기계적으로 막고, 추가 시 승인 근거(설계 절·작업 ID)를 남기게 한다. `go.mod`의 `// indirect` 표기로 우회하는 것도 잡는다(`directimport_test.go:20`). web도 같은 구조(`web/deps-allowlist.txt`, `web/scripts/check-deps.mjs`, UI 컴포넌트 라이브러리·xterm·마크다운 금지).
- 기계 강제 장치: importcheck(프로세스 경계·DB 소유), patterncheck(store 밖 PRAGMA·deferred BEGIN·추상 소켓·helper 임의 exec, 예외는 `allow.txt`에 검토 ID와 함께 — "변경은 security 검토 대상" `allow.txt:2`), 각 검사기의 **자기시험**(규칙 추가 시 위반 샘플 없으면 FAIL `ci.sh:227-228`), 라우트 등록 API의 panic, milledesign 사본 drift 검사.
- AI가 반복해 틀린/사고 지점: ①공유 워킹트리 다중 트랙 충돌 — checkout/restore/stash/`add -A`로 다른 트랙 수정이 사라지는 위험을 금지표로 명문화(`shared-worktree-git-discipline.md:5-16`), "훅으로 막을 수 없다" 결론(`:41`)과 ci 5b 사후 감지. 조사 시점에도 미커밋 8건(`git status`). ②시험 근거 무효화 순환 — `docs(t203): 보충 판정 3' 정정 5(… deploy/selinux 467926e로 t203 근거 무효 — 재실행 필요)` 등 T-203 판정서 정정이 11차까지 이어짐(git log, `docs/reviewer/review-t203-judgment-correction11-*`). 결과에 빌드 커밋·dirty 여부·sha256 메타를 붙이는 하네스 보강은 그 대응(`test(vm): s09 계열 meta 출처 보강…`). ③STATUS 머리 "최종 갱신 2026-11-13"(`STATUS.md` 2행)이 본문의 라운드 68·11-27 내용과 어긋남 — 신선도 표기 드리프트.
- AI가 쉽게 일한 지점(관찰): 규칙 위반이 단계별 PASS/FAIL로 즉시 나오는 로컬 CI, 주석마다 설계 절 번호(`14 §6.2` 등) 역참조로 근거 추적 용이.

## 10. 특이점·표준 후보·표준 제외
**표준 후보**
- 직접 의존 허용 목록 + 같은 커밋 갱신 + 사유 1줄 + import 그래프 대조(9절). AI-first 표준의 1순위 후보.
- import 소유 규칙(`database/sql`은 저장 계층만)으로 계층 위반을 린트로 강제 — 문자열 패턴보다 우회 내성 높음(`rules.go:71-74` 주석).
- 라우트 등록 함수가 권한 인자를 강제 + 전 라우트 순회 시험(6절). 응답 봉투·`decode`(크기·unknown field) 일원화.
- 검사기 자기시험(위반 샘플 필수)과 예외 목록의 사유·검토 ID 의무.
- 출시 바이너리 심볼 검사로 dev/test 코드 배제, 도구 버전 고정 `go run mod@ver`.
- `schema_migrations` checksum + 적용 전 백업.

**제외할 것(이 저장소 고유)**
- 쓰기 단일 goroutine 직렬화·authorizer 두 겹 — SQLite 단일 장비 전제. Postgres 서비스에는 그대로 옮기지 않는다.
- 바이너리 11개·SELinux·TUF·VM 하네스 — 장비형 보안 제품 사정.
- 라운드마다 리뷰 문서를 별도 파일로 누적(docs 9.1MB, reviewer 221파일)하는 방식 — 근거 보존력은 높지만 정정 연쇄(T-203 11차)를 낳았다. 표준이라면 결과 메타(빌드 커밋·dirty·해시)를 먼저 강제하는 쪽이 낫다.
- 핸들러에서 SQL 직접 작성(서비스/저장소 계층 부재) — 장비 단일 프로세스엔 단순하나 웹 서비스 표준 근거로는 약함. 미확인: 대형 핸들러 파일(`api.go` 1,222줄)의 유지보수 비용 실측.
