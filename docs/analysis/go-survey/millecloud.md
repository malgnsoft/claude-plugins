# Go 저장소 조사 — millecloud

> 읽기 전용 조사(2026-11-27). 경로는 `/Users/hopegiver/workspace/millecloud` 기준. 못 본 것은 "미확인".

## 1. 개요
- Go 파일 78개(테스트 31개, `func Test` 179개), 커밋 71개(2026-11-11~14, 4일).
- 용도: MilleGuard Cloud 중앙 제어 평면 — 고객 콘솔 + 장비 API(mTLS) + 웹훅 + 운영자 CLI(CLAUDE.md Project Overview).
- 배포: 서비스형. 바이너리 하나를 `-group console`/`-group device` 두 프로세스로 띄움(main.go:3-8, deploy/Dockerfile:3-4). 테스트 서버는 EC2 arm64(STATUS.md).
- DB: PostgreSQL, 고객별 스키마 격리(CLAUDE.md "확정된 결정"). 프런트: Nuxt 4 CSR, `go:embed all:web`으로 바이너리에 포함(main.go:33-36).

## 2. 디렉터리·계층 구조
- `api/*.go` 루트 패키지 `main` 하나에 핸들러·라우트 그룹·CLI·워커가 평평하게 있음(admins.go, console.go, enroll.go, webhook_*.go, trend_worker.go 등). `api/internal/{albmtls,pki,secretbox,totp}`, `api/db/`(sqlc 산출물), `api/migrations/`, `api/devtools/albsim`.
- 계층: 핸들러가 `db.New(malgn.DB(ctx))`로 sqlc 질의를 직접 호출(console.go:97, 561-567). 별도 서비스·저장소 계층 없음.
- 라우트는 그룹별 등록 함수(registerConsole console.go:49, enroll.go:50, groups.go:52-57 `routesFor`).
- 패키지 경계 강제 장치(린트·arch 테스트): 미확인(`.golangci*` 없음, `.github/` 없음).

## 3. 핵심 스택·라이브러리
- Go 1.27(api/go.mod:3). 라우터: 표준 `http.ServeMux` 패턴 라우트(`"GET /api/..."`, console.go:61).
- 프레임워크: `github.com/hopegiver/malgn-go/api` — import 48회, 테스트 헬퍼 `malgntest` 8회(grep 집계).
- DB: pgx/v5(import 17+23+5) + sqlc v2(api/sqlc.yaml, `sql_package: pgx/v5`).
- 마이그레이션: 자체 도구 없음, `malgn.WithMigrations(embed)`로 프레임워크가 적용(main.go:30-31, 186-193).
- 그 외 직접 의존은 `go-webauthn/webauthn v0.18.2` 하나(api/go.mod:5). 로깅 `log/slog`, 설정 `config/server.json`(malgn 설정 형식).
- 검증 라이브러리 없음 — 길이·형식 검사를 상수와 함수로 수작업(console.go:24-36, 119).

## 4. DB 접근 패턴
- 쿼리: `db/queries/*.sql` 8개 → sqlc 생성. 단건은 `malgn.DB(ctx)`, 트랜잭션은 `malgn.Tx(ctx, fn)`(사용 32회). 둘 다 요청의 테넌트로 묶임(malgn-go/api/db.go:39-57, "fn 안에서는 DB 작업만").
- 멀티테넌시: 스키마 단위. 프레임워크가 `SET LOCAL search_path`(malgn-go/api/tenantadmin.go:251)와 고객 role `SET LOCAL ROLE`을 건다. 앱 질의에 `tenant_id` 필터 없음(0002_devices.up.sql에 tenant 컬럼 없음). CLAUDE.md는 role 전환을 "앱 버그 방어용 2차 방어선, SQL 인젝션 방어 아님"으로 명시.
- 쿼리 모드는 SimpleProtocol/Exec 고정(CacheStatement는 새 연결 첫 배치 실패, CLAUDE.md).
- 마이그레이션: `.up.sql`만 19개, 롤백 파일 없음. 번호 0011~0013 공백(git 이력에도 없음, `git log --all -- api/migrations/0011*` 빈 출력). 안전 규칙 문서: 미확인(malgn-go APP-GUIDE 미열람).
- 타임아웃: `request_timeout 30s`, `db.acquire_timeout 1s`(api/config/server.json).
- 페이징: `ORDER BY d.id LIMIT @page_limit`(db/queries/console.sql:77-78), 기본 50·최대 200(console.go:32-33). 상세에서 장비 1건+인증서 목록 2쿼리(console.go:562-567) — N+1 아님.

## 5. API·에러·검증
- 검증 위치: 핸들러 안. `malgn.DecodeJSON` 후 수작업 검사.
- 에러: `malgn.NewHTTPError(status, msg)` 센티널(console.go:38-43) + `malgn.WriteError`(206회). `pgx.ErrNoRows`를 프레임워크가 404로 변환(console.go:564 주석). 본문 `{"error": "..."}`(frontend/app/composables/useApi.ts:1).
- 코드 생성(OpenAPI): 없음(grep 무검출). 프런트 계약은 손으로 쓴 `useApi.ts` fetch 래퍼(동일 출처 `/api/`만 허용, :17-19)와 `docs/*-api.md` 문서. `frontend/app/types/`는 비어 있음.

## 6. 인증·권한·보안
- 콘솔: 서버 세션(HttpOnly 쿠키, host-only로 서브도메인 격리) — `malgn.RequireSession` 위에 `consoleRequireAdmin`이 DB 재조회·active 확인(console.go:89-110). MFA: TOTP·passkey(mfa.go, passkey.go).
- 테넌트 판별: Host 서브도메인(CLAUDE.md). 장비: mTLS, SAN `urn:millecloud:tenant:<tid>:device:<did>`, 인증서 테넌트=Host 테넌트 검사를 device 그룹 미들웨어 한 곳에서.
- 로그인 보호: 5회 실패 15분 잠금, 타이밍 균등용 더미 해시(console.go:25-26, 45-46), 라우트별 `malgn.RateLimit`(14회).
- 시크릿: 웹훅 비밀 등은 AES-256-GCM 키링, AAD=`tenant|table|row`(internal/secretbox/secretbox.go:8, 84). DSN·CA는 실행 시 env(Dockerfile:30-31 주석).
- SSRF: 사설 대역 차단 + 연결 시점 dial 검사로 DNS rebinding 방지(webhook_net.go:55-120), 리다이렉트 불추종(:228). 테스트 webhook_ssrf_test.go.
- 감사 로그: `writeAudit`(audit.go:33), 콘솔 `/audit` 조회.
- 실제 결함 수정: 28ec1be — device 그룹이 신뢰 프록시가 아닌 직접 연결의 mTLS 헤더도 읽던 인증 우회를 차단, 회귀 테스트 추가. XSS는 e2e/tests/xss.spec.ts와 e2e_test.go:16-17 페이로드로 검증.

## 7. 테스트
- Go 단위·통합: 31파일/179개. 실DB 사용 — `malgntest.NewDB(t)`·`ConfigSchema`(consoletest_helpers_test.go:74), `MALGN_TEST_ADMIN_DSN` 없으면 스킵, 전체 약 200초(STATUS.md).
- 헬퍼: `*test_helpers_test.go` 3개(console/device/webhook), 테스트 CA 생성, `malgntest.FromProxy`.
- 배포 정합 테스트: deploy_test.go가 `../deploy` 설정을 읽어 대조·기동(:82, :170).
- E2E: Playwright 12 spec(e2e/tests). 실서버는 `go test -tags e2e -count=1 -v .`(e2e_test.go:3), 목 모드 79개 통과(STATUS.md).
- 커버리지 기준·CI 게이트: 없음(`.github/` 없음). 골든/스냅샷: 미확인.

## 8. 안정성·운영
- graceful shutdown: `signal.NotifyContext`(main.go:39), 워커는 ctx 취소 후 신규 claim 중단·진행분 최대 10초(main.go:127-128), `shutdown_drain 5s/30s`(server.json; 운영은 15s+30s, Dockerfile:7).
- 웹훅 재시도·멱등: `FOR UPDATE SKIP LOCKED` + lease로 claim, 조건부 UPDATE로 전이 1회=이벤트 1개(webhook_worker.go:22, 36, 216).
- 헬스체크: `/api/health`(handlers.go:10) + 프레임워크 `/livez`·`/readyz`(Dockerfile:27 주석).
- 배포: distroless nonroot 이미지, `--read-only --cap-drop=ALL` 권고(Dockerfile:7-8), systemd 유닛 2개. 설정 검증은 deploy_test.go.
- 운영자 HTTP 없음 — 고객 생성·해지는 같은 바이너리 CLI(`scripts/mc.sh`, docs/operator-cli.md). CLI는 프레임워크 로그를 stderr로(main.go:178-180, 0b9f49d로 `--json` 오염 수정).

## 9. AI 개발 적합성 관찰
- 구조: CLAUDE.md(7.3KB, 확정 결정 나열) + STATUS.md(2.3KB) + docs/README.md 지도, malgnai-hub 연동, `.claude/settings.json`으로 malgn-agent 플러그인 활성.
- 쉬웠던 지점: 결정이 CLAUDE.md에 값으로 박혀 있어 재질문이 적다. sqlc라 쿼리 타입이 생성되고, 프레임워크가 테넌트 스코프를 걸어 핸들러가 격리를 신경 쓰지 않는다.
- 틀렸던 지점(git log 근거): mTLS 헤더 신뢰 범위(28ec1be), CLI stdout 오염(0b9f49d), 문서·UI 불일치(9385402), 해시 바이트 0x00으로 인한 불안정 테스트(28ec1be 본문). 커밋 다수가 `Co-Authored-By: Claude`.
- 기계적 강제: deploy_test.go(경로·설정 정합), 실DB 테스트, Playwright. 린트·CI 없음. "폴더 이동 시 6곳 동시 수정" 규칙은 사람·AI가 기억해야 하는 문서 규칙(CLAUDE.md Architecture)이며 deploy_test.go가 일부만 검사.
- **malgn-go 재사용: 한다.** 루트 go.work가 `use ./api, ../malgn-go`(go.work:3-6), import 48+8회. 단 `api/go.mod`에 malgn-go require가 없고(:5, Dockerfile:6 "의도적으로 require 없음") `go.work`는 .gitignore 대상 — 형제 디렉터리 없이는 빌드 불가. 이미지 빌드는 `--build-context malgn-go=../malgn-go` + 빌드 중 `go work init`(Dockerfile:2, 18).

## 10. 특이점·표준 후보·표준 제외
**표준 후보**
- 프레임워크가 요청 ctx로 테넌트 스코프 DB 핸들을 주는 `DB(ctx)`/`Tx(ctx,fn)` — 핸들러에서 격리 누락을 구조적으로 막음(malgn-go/api/db.go:39-57).
- sqlc + 질의 파일 분리, `ErrNoRows→404` 프레임워크 변환.
- 웹훅 SSRF: 등록 시 검사 + dial 시점 재검사 + 리다이렉트 금지(webhook_net.go:103-120).
- 비밀 암호화 AAD에 테넌트·테이블·행 결합(secretbox.go:84).
- 배포 설정을 Go 테스트로 검증(deploy_test.go), 운영자 기능은 HTTP 대신 CLI.
- 신뢰 프록시일 때만 프록시 헤더 신뢰(28ec1be) — 회귀 테스트 동반.

**표준에서 제외할 것(고유 사정)**
- 고객별 스키마 + Host 서브도메인 테넌트, `pg_dump` 금지·SimpleProtocol 강제(1,000 미만 고객 전제, CLAUDE.md). 장비형(millewall, SQLite 단일 테넌트)에는 맞지 않음.
- mTLS·자체 CA·SAN 형식, console/device 프로세스 분리.
- go.mod에 프레임워크 require 없이 go.work로만 잇는 방식 — malgn-go 태그 전 임시(Dockerfile:5-6). 재현 빌드 관점에서 표준 부적합.

**관찰된 공백(사실만)**: 루트 `main` 단일 패키지에 핸들러·CLI·워커 혼재, 계층 분리·린트·CI·커버리지 기준 없음, 마이그레이션 롤백 없음.
