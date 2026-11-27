# Go 저장소 조사 — millevault

> 읽기 전용 조사(2026-11-27, HEAD `9f623eb`). 코드는 고치지 않았다. 근거는 `파일:줄` 또는 명령 출력. 못 본 것은 "미확인".

## 1. 개요
- 규모: 본 트리 go 파일 **328**개(테스트 파일 155, `func Test` 973개). 위임문의 "984"는 `.claude/worktrees/`(s3d-datagw·s3d-x86) 사본 656개가 포함된 수치다. 커밋 287개, 2026-11-13~11-27 집중(11-15 하루 112).
- 용도: 1U 백업 장비. 고객 Linux 파일·PG를 Restic/pgBackRest로 백업하고 "검증된 복구"를 한다(CLAUDE.md:17).
- 배포 형태: **장비형**(장비 1대 = 고객 1곳), systemd 유닛·sysusers·tmpfiles(`deploy/`). 이미지 빌드는 예정.
- DB: 장비 메타 DB = **SQLite**(modernc, cgo 없음), 단일 테넌트(CLAUDE.md:25). 프런트: Nuxt 4 CSR 예정, `web/` 없음(미구현).

## 2. 디렉터리·계층 구조
- `cmd/` 10개 바이너리(mv-app·mv-maint·mvctl·agent·pgbridge·pgexpire·pgsftpkeys·datagw·restgate·mvrecover), `internal/` 최상위 43개·패키지 49개, `migrations/`, `api/openapi.yaml`, `deploy/`, `test/e2e`(CLAUDE.md:34).
- 계층은 3계층이 아니라 **신뢰 경계(OS 사용자) 단위 바이너리 분할**이다. mv-app(UI·Agent API·스케줄러)과 mv-maint(retention·KEK)를 유닉스 소켓 IPC(`maintipc`, SO_PEERCRED)로 잇는다(CLAUDE.md:35).
- 패키지 안은 얇다: `uiapi`가 `auth.Service`를, `jobs.Queue`가 SQL을 직접 쓴다. DAO 계층 없음.
- **경계 강제 장치(이 저장소의 핵심)**: `go list -deps`로 링크 금지 패키지를 시험한다. `cmd/server/main_test.go:79-91`(mv-app은 maintenroll·casealed 등을 링크하면 안 된다), `:98-126`(`internal/engines*`·`internal/pg*` 접두어는 전부 금지, 아직 없는 패키지명도 미리 금지). 바이너리 전체 표는 `internal/binaryboundaries`가 갖는다. 린트(golangci 등)는 없다(`.golangci*` 없음).
- 아무 내용 없는 자리표시 패키지가 있다: `restore`·`verification`·`audit`·`policies`는 `doc.go` 3줄뿐이다(wc 출력).

## 3. 핵심 스택·라이브러리
- go 1.27, 직접 의존성 3개뿐: `modernc.org/sqlite v1.62.0`, `golang.org/x/crypto v0.59.0`, `golang.org/x/term v0.48.0`(go.mod).
- 라우터: 표준 `net/http` ServeMux(`uiapi/server.go:131-150`). DB: `database/sql` + 수기 SQL(ORM·sqlc·sqlx 없음).
- 마이그레이션: 자체 구현(`internal/database/migrate.go`). 로깅: `log/slog`(9개 파일). 검증·인증 라이브러리 없음. argon2id(`auth/password.go:45-56`)와 TOTP를 RFC 기준으로 직접 작성했다(`auth/doc.go:6-7`, "No malgn-go code was copied").
- 설정 로더 라이브러리: 미확인(YAML 의존성은 go.mod에 없다).

## 4. DB 접근 패턴
- 연결: WAL·foreign_keys·busy_timeout pragma를 걸고 **실제 값을 재조회해 다르면 기동 거부**(`database/database.go:69-83,143-166`). 파일 0077 비트·디렉터리 비0700도 거부(`:95-141`).
- 트랜잭션: `WithImmediateTx` 하나로 통일했다. 전용 Conn에서 `BEGIN IMMEDIATE`를 잡고, ROLLBACK이 실패하면 그 연결을 `ErrBadConn`으로 버린다. "안에서 외부 호출 금지"는 주석 규칙이다(`database/tx.go:16-51`).
- 쿼리: `?` 파라미터를 쓴다. 동적 IN 절은 호출자 문자열이 아니라 고정 목록에서 만든다(`jobs/jobs.go:594`의 "no caller string reaches SQL"). claim은 조건부 `UPDATE … WHERE id=(SELECT … LIMIT 1) AND status='QUEUED' RETURNING`으로 lease를 잡는다. 저장소별 fencing epoch를 둔다(`jobs/jobs.go:637-680`).
- 마이그레이션: 전진 전용이다. 파일명 `NNNN_name.sql`이 연속인지 검사하고, sha256을 `schema_migrations`에 기록한다. 체크섬이 다르거나 DB가 바이너리보다 앞서 있으면 기동을 거부한다(`database/migrate.go:17-24,58-63,74-113`). 별도로 `migrations/frozen.sha256` + `frozen_test.go`가 동결 파일 수정을 CI 시점에 잡는다. 동결 정책은 파일 주석에 있다(0001~0003 동결, 0004 이후는 영속 DB가 생기기 전까지만 수정 가능).
- 불변량을 **SQLite 트리거**로 강제: audit UPDATE/DELETE 차단·해시 체인(`0001_init.sql:377-384`), 복구 승인 직무 분리(`:264`), VERIFIED는 job 필수(`:317-323`).
- 테넌시 없음. 소유권은 `agent_id`, 타 호스트 리소스는 404(`agentapi/server.go:497`). 페이징·N+1: 미확인.

## 5. API·에러·검증
- 라우트마다 `Policy{Auth, Perm, StepUp, Window}`를 반드시 선언한다. Auth가 비어 있거나, 세션 스코프 라우트에 강한 권한이 붙으면 등록 시점에 **panic**한다(`uiapi/server.go:131-150`).
- 계약: `api/openapi.yaml`(269줄, 14개 operation)을 손으로 쓴다. 코드 생성은 없다. 대신 `uiapi/openapi_test.go:13-60`이 YAML을 줄 단위로 파싱해 `x-mv-auth/permission/step-up` 확장값과 실제 등록 라우트·정책이 정확히 일치하는지 대조한다.
- 에러 봉투: `{"error":{"code","message"},"request_id"}`를 `writeErr` 하나로 낸다. 500은 상세를 slog에만 남긴다(`uiapi/middleware.go:320-357`). 본문 상한은 16KB이고(`server.go:26`), unsafe 메서드는 JSON Content-Type을 강제한다(`middleware.go:246,285`).
- 프런트 계약: 프런트 미구현이라 미확인.

## 6. 인증·권한·보안
- UI: `__Host-` 세션 쿠키, CSRF 헤더, TOTP 필수, 작업별 step-up(`fresh` = 요청마다 새 TOTP)(`uiapi/server.go:16-46`). Host allowlist는 비어 있으면 생성을 거부한다(`:93-95`, DNS rebinding 방어). 게이트 순서는 `middleware.go:237-305`.
- Agent API: 별도 리스너, mTLS 필수, 신원은 인증서에서만 도출한다(CLAUDE.md:36). 데이터 채널은 SPKI 지문을 저장소 사용자로 매핑한다(`agentident`).
- 비밀: 디스크 평문 예외를 E1~E4 **닫힌 목록**으로 문서화했다. "목록 밖 평문 비밀 = 결함"이다(CLAUDE.md:37). 엔진 실행은 고정 빌더만 쓰고, 셸 없이 인자 배열로 exec하며, env를 상속하지 않는다.
- 감사: 트리거와 해시 체인으로 변경을 **탐지**한다(변조 방지가 아니라고 명시, CLAUDE.md:43).
- 결함 수정 이력: 보안 점검 문서 27개, 리뷰 문서 33개. fix 커밋이 지적 ID를 인용한다(예: `857a8e3 fix(restgate) … (review MJ-1 …, security M-1 L-1 L-4)`). revert 0건.

## 7. 테스트
- 실행: `go test -count=1 ./...` — 실측 macOS 전체 PASS, **1분 4.6초**(최장 agentexec 59.9s·appsrv 45.2s·binaryboundaries 41.9s). 테스트 없음: 빈 패키지 4개, peercred(리눅스 전용 테스트).
- 실DB: `internal/database/dbtest`가 `t.TempDir()` 안에 SQLite 파일을 만들고 마이그레이션까지 적용해 준다. 수동 진행 시계(`dbtest.Clock`)도 있다. 공용 PG는 금지이고, 고객 PG 시험은 `initdb` 임시 클러스터로 한다(CLAUDE.md:31).
- 성격: 리뷰 지적 회귀 테스트를 파일로 남긴다(`jobs/review_fixes_test.go`, `rereview_test.go`). 바이너리 경계 테스트, OpenAPI 정합 테스트, 마이그레이션 동결 테스트가 있다.
- E2E: `test/e2e/run.sh`가 x86 리눅스에서 rootless podman 컨테이너로 실제 uid를 만들고 `RESULT <id> PASS|FAIL|PARTIAL`을 낸다. gates 단계 = `go build/vet/test -race ./...`(`run.sh:4-5`). 고정 버전은 `pins.env` sha256, 불일치 시 중단.
- CI: `.github` 없음. 게이트는 로컬과 x86 수동 실행이다. 커버리지 기준: 미확인(설정 없음).

## 8. 안정성·운영
- graceful shutdown: `signal.NotifyContext(SIGINT,SIGTERM)`(`cmd/server/main.go:64`), 리스너 3개를 각각 `Shutdown`한다(`appsrv/appsrv.go:407-409`).
- 타임아웃: `ReadHeaderTimeout 10s / Read 30s / Write 30s`(`appsrv.go:360`), busy_timeout 기본 5초(`database.go:51-53`).
- 멱등·재시도: lease 토큰은 해시로 저장한다. 결과 미보고·lease 만료는 `UNKNOWN`으로 두고 hold로 같은 저장소를 보호한다. 재시도에는 백오프가 있다(`jobs.go:306,1241,1322`). Agent 오프라인은 실패율과 분리한다(CLAUDE.md:40).
- 설정 검증: `Config.Validate`(`jobs.go:253`)와 생성자에서 fail-closed한다(`uiapi/server.go:90-98`). PG 경로는 root 소유 무장 스위치가 **기본 닫힘**이다(`jobs.go:597-618`, STATUS.md:22).
- 헬스체크: `healthz`가 PUBLIC 경로에 있다(`uiapi/server.go:33`). 배포 스크립트·fast 모드는 없고, 장비 이미지는 예정이다.

## 9. AI 개발 적합성 관찰
- 문서 층: STATUS.md 2,526B(상한 준수), CLAUDE.md **21,038B / 46줄**(1,000자 초과 줄 4개, awk 실측). 문장마다 결정 ID(D·DR·H·V·G-x)가 얽혀 CLAUDE.md만으로 판단하기 어렵다. 정본은 docs/README.md 지도로 분산.
- AI가 쉽게 일한 지점: 의존성 3개·표준 라이브러리 중심이고, 규칙이 테스트로 고정돼 있다(경계·OpenAPI·동결). "지적 ID → fix 커밋 → 회귀 테스트" 루프가 git log에 일관되게 남아 있다.
- 반복 실패·마찰 근거: (1) CLAUDE.md 구조 수치(cmd·internal 개수)를 갱신하는 커밋이 반복된다. 예: `docs(claude-md): Architecture counts — cmd 8 … internal 36/41`. 지금 값은 cmd 10, internal 43/49로 이미 여러 번 바뀌었고, 이를 대조하는 자동 검사는 이 저장소에 없다. (2) 재리뷰(rereview) 커밋 11건. 한 기능이 리뷰 2~3회차까지 가는 일이 흔하다(`docs/reviewer/*-rereview2/3.md`). (3) "성립했다고 쓰지 말 것"류 서술 금지 규칙이 CLAUDE.md:19,21,26에 반복된다(계기가 된 사고 원문은 미확인).
- 기계 강제: `go list -deps` 경계 테스트, `TestOpenAPIMatchesRoutes`, `TestMigrationChecksumsFrozen`, 런타임 체크섬 거부, 라우트 정책 panic, e2e `pins.env` sha256.

## 10. 이 저장소만의 특이점·표준 후보·표준에서 제외할 것
**장비형 판정: 예, SQLite 확정.** 메타 DB는 SQLite(modernc, cgo 없음)이고 단일 테넌트로 `org_id`가 없다(`database/database.go:1-7`, CLAUDE.md:25,41). 작업 큐도 외부 큐 없이 SQLite lease로 돈다. 정본 지시서의 "PostgreSQL(pgx)"에서 벗어난 편차 G-1로 기록돼 있다.

표준 후보(다른 Go 저장소에도 쓸 만함):
1. **라우트 정책 선언 필수 + 미선언 시 panic**(`uiapi/server.go:131-150`). 인증 누락 라우트가 구조적으로 생길 수 없다.
2. **OpenAPI ↔ 등록 라우트·권한 대조 테스트**(`uiapi/openapi_test.go`). 코드 생성 없이도 계약 드리프트를 잡는다. 권한 확장 필드(`x-*-auth`)까지 대조하는 점이 핵심이다.
3. **마이그레이션 이중 잠금**: 런타임 `schema_migrations` sha256 거부 + 테스트 시점 `frozen.sha256`(`migrate.go:74-113`, `migrations/frozen_test.go`). DB 엔진과 상관없이 쓸 수 있다.
4. **연결 설정 사후 검증 fail-closed**(`database.go:143-166`). PG라면 `statement_timeout`·`search_path` 등을 같은 방식으로 확인할 수 있다.
5. **`go list -deps` 링크 경계 테스트**(`cmd/server/main_test.go:79-126`). 계층 의존 방향을 린트 없이 테스트로 고정한다. 웹 서비스라면 handler 패키지가 DB 드라이버를 import하지 않는지 확인하는 용도로 옮길 수 있다.
6. 단일 `WithImmediateTx` 헬퍼 + 롤백 실패 시 연결 폐기(`tx.go:21-51`), 단일 에러 봉투 + 500 상세는 로그로만(`middleware.go:327-342`), 리뷰 지적을 회귀 테스트 파일로 남기는 관행.

표준에서 제외할 것(이 저장소 고유 사정):
- SQLite 전제 전부: `BEGIN IMMEDIATE` 단일 작성자, WAL pragma, 파일 권한 0600/0700 검사, SQLite 트리거로 불변량 강제. 서비스형 PG 표준에는 그대로 옮길 수 없다.
- 단일 테넌트라 tenant 필터가 없는 점. 웹 SaaS 표준에서는 오히려 필수 항목이다.
- OS 사용자 단위 바이너리 10개 분할, E1~E4 평문 예외, mTLS·SPKI 매핑, x86 podman E2E. 장비 위협 모델 산물이라 일반 웹엔 과설계.
- 결정 ID가 빽빽한 21KB CLAUDE.md. 구조 수치를 손으로 갱신하는 부담이 반복되므로 자동 대조 없이 표준화하지 않는다.
- 빈 자리표시 패키지(`doc.go`만)는 진행 중 상태일 뿐 패턴이 아니다.
