# Go 저장소 조사 — malgn-go

> 읽기 전용 조사(2026-11-27, HEAD `e88a1b9`). 코드 무수정. 근거는 `파일:줄`·명령 출력. 실행한 것은 `go test ./...`(DSN 없음)뿐이다.

## 1. 개요
- 규모: go 파일 75(testdata 포함, 9,373줄), `func Test` 118개, 커밋 12. Playwright e2e 31건(`e2e/tests/*.ts`).
- 용도: 멀티테넌트 웹/WAS **라이브러리+개발도구**. 앱은 별도 저장소(`CLAUDE.md` "저장소 역할").
- 배포: 앱이 단일 바이너리로 systemd·컨테이너(스캐폴드 `internal/scaffold/template/deploy`). TLS는 앞단 ALB/nginx.
- DB: PostgreSQL 전용, pgx v5 네이티브. 프런트: Nuxt 4 CSR을 앱이 `go:embed` → `WithFrontend`(`api/app.go:67-69`).

## 2. 디렉터리·계층 구조
- `api/`(공개 패키지 `malgn`, 조립·DB·세션·응답) · `malgntest/`(공개 테스트 헬퍼) · `internal/{config,dbpool,tenant,tenantmigrate,router,middleware,server,static,httpx,testpg,check,scaffold}` · `cmd/malgn`(new·check·serve) · `examples/hello`(sqlc 앱 예제) · `e2e/`(Playwright).
- 계층 규칙은 핸들러→서비스→저장소가 아니라 **"핸들러 → sqlc Queries → `malgn.DB`/`malgn.Tx`"** 2단(`docs/APP-GUIDE.md` §3, `CLAUDE.md` "DB 접근은 둘뿐").
- 패키지 의존 방향 표가 있다(`docs/ARCHITECTURE.md:166-185`). 앱이 `internal/`을 못 쓰는 건 Go 컴파일러의 internal 규칙이 막는다. **모듈 내부 의존 방향을 검사하는 테스트·린트는 없다**(`internal/check/gocheck.go`에 internal import 규칙 없음, `.golangci*`·`.github/` 부재).

## 3. 핵심 스택·라이브러리
- Go 1.27(`go.mod:3`), 직접 의존 2개뿐: `pgx/v5 v5.12.0`, `x/crypto v0.58.0`(`go.mod:8-11`).
- 라우터: 표준 `http.ServeMux` 패턴(`api/app.go:171`). 미들웨어 자체 구현(`internal/middleware`).
- DB: sqlc v1.31.1 `pgx/v5`(`examples/hello/db/db.go:3`, `sqlc.yaml`). 마이그레이션: 자체(`internal/tenantmigrate`).
- 설정: `server.json` + 엄격 검증(`internal/config/config.go:97-150`). 로깅: `slog` JSON stdout(`api/app.go:370-376`). 검증 라이브러리 없음. 인증: argon2id 자체 구현(`api/password.go:14-45`), 세션 자체 구현(scs 기각 사유 `ARCHITECTURE.md` 결정 15). OTel 미도입(`go.mod:5-6`).

## 4. DB 접근 패턴
- 접근점 둘: `DB(ctx)` 단발·`Tx(ctx, fn)`(`api/db.go:39-56`). 테넌트 없으면 fail-closed `ErrNoTenant`(`internal/dbpool/dbpool.go:93-108`).
- multi: `set_config('app.tenant_id')` + 쿼리를 한 배치로 1왕복(`dbpool.go:155-180`). schema: `set_config('role')`·`search_path`(`dbpool.go:38`). 이 때문에 `QueryExecModeExec` 강제(`dbpool.go:67-70`, 이유 주석 있음).
- RLS 자동화: `tenant_id` 컬럼이 있는 테이블에 ENABLE+FORCE RLS와 정책을 마이그레이션 후 자동 부착(`internal/tenantmigrate/tenantmigrate.go:148-195`). 쿼리에 `tenant_id` 쓰기 금지(`R-SQL-TENANT`).
- 마이그레이션: 전진 전용 `NNNN_name.up.sql`, down 없음. 파일당 트랜잭션, sha256 체크섬 변경 시 거부(`tenantmigrate.go:117-133`), advisory lock으로 노드 직렬화(`:102-105`), schema 모드는 스키마별 락·4병렬(`:223-231`, `api/app.go:322`). `schema_migrations` 이력 테이블 있음.
- 타임아웃: 풀 획득 `acquire_timeout` 초과 → `ErrPoolBusy`→503(`dbpool.go:111-120`). 요청 컨텍스트 데드라인(`middleware.go:174-182`).
- N+1·페이징: 프레임워크 차원 헬퍼 없음(미확인 — 앱 몫).

## 5. API·에러·검증
- 에러: `HTTPError{Status,Message}` + `WriteError` 단일 매핑(ErrPoolBusy→503+Retry-After, ErrNoRows→404, Deadline→504, Canceled→무응답, 그 외 500·상세는 로그만)(`api/respond.go:36-60`). 응답 포맷 `{"error": "..."}`.
- 검증: `DecodeJSON`이 unknown field 거부·단일 값·본문 상한·내부 타입 미노출(`respond.go:64-87`). 필드 단위 검증은 핸들러 수동.
- 코드 생성: DB는 sqlc. **OpenAPI 등 API 계약 생성 없음.** 프런트와의 계약은 `/api/tenant/config`(ETag·304)뿐(`api/app.go:197-215`).

## 6. 인증·권한·보안
- 세션: 32B 랜덤 토큰, DB엔 sha256만 저장, 로그인 시 기존 세션 삭제(고정화 방지)(`api/session.go:30-50`). idle 30m/absolute 12h(`internal/config/config.go:36-37`). 쿠키 host-only·HttpOnly·Lax·Secure(`session.go:153-160`). `RequireSession` 401(`:95`).
- CSRF: Go 표준 `http.NewCrossOriginProtection`(`middleware.go:254-259`) — Origin/Sec-Fetch-Site 없는 비브라우저 요청은 통과.
- 헤더: CSP(인라인 스크립트는 해시만), nosniff, HSTS(https), `/api/*` no-store(`middleware.go:227-251`). 경로 `..`·NUL 거부(`:186`).
- 프록시: `X-Forwarded-*`는 `trusted_proxies`에서만 신뢰(`b21c60a`), 직접 읽기 금지(`R-HEADER`).
- 속도 제한: 테넌트+IP 토큰버킷, **프로세스 로컬이라 N노드면 N배**(`api/ratelimit.go:15-18`). 동시성·본문 상한은 테넌트별(`middleware.go:136-163`).
- 권한(역할·소유권) 판정: 프레임워크 범위 밖. IDOR 방지는 테넌트 격리(RLS/role)까지만, 테넌트 내 행 소유권은 앱 몫. 감사 로그 없음.
- 시크릿: DSN은 env 이름만(`R-SECRET`), DSN 비노출(`dbpool.go:60-62`).
- 수정 이력: `d00f6c6` DecodeJSON 오류 메시지 일반화·argon2 파싱 상한, `44dbf2a` TOTP용 sha1 오탐 제외.

## 7. 테스트
- 단위 118개(`func Test`), DB 통합 테스트 10개 파일이 `testpg`/`malgntest.NewDB` 사용 — `MALGN_TEST_ADMIN_DSN` 없으면 skip(`internal/testpg/testpg.go:37-40`). 임시 DB·role을 랜덤명으로 만들고 정리.
- 실DB: 예. testpg가 APP-GUIDE의 DBA SQL 블록을 그대로 실행(단일 출처, `testpg.go:1-4`).
- E2E: `go test -tags e2e ./examples/hello`(`examples/hello/e2e_test.go:1-4`, Playwright 필요).
- 문서-코드 정합 테스트: APP-GUIDE의 코드 블록이 실제 템플릿·예제에서 인용된 것인지 검사(`internal/scaffold/guide_test.go` `TestGuideQuotesRealFiles`).
- 실측: `go test ./...`(DSN 없음) 전 패키지 ok, 14.7s. DSN 있는 통합·E2E 결과는 STATUS 주장만 있고 **이번에 미확인**.
- CI·커버리지 기준: 없음(`.github/` 부재). 골든/스냅샷 없음.

## 8. 안정성·운영
- 종료: SIGTERM → `/readyz` 실패 → drain 15s → `shutdown_timeout` 30s(`api/app.go:221-277`, `config.go:33-34`). SIGHUP·폴링·`POST /admin/reload`로 테넌트 재적재(`app.go:236-257, 280-295`).
- 헬스: `/livez`·`/readyz`, 앱 라우트와 충돌 시 기동 실패(`app.go:176-180`). admin은 루프백만(`config.go:142-150`).
- 서버 타임아웃: `ReadHeaderTimeout 10s`·`IdleTimeout`만(`internal/server/server.go:39-40`). **`ReadTimeout`·`WriteTimeout`은 없고** 요청 ctx 데드라인에 의존.
- 재시도·멱등: 프레임워크 헬퍼 없음. schema 마이그레이션 실패는 다음 reload에서 재시도(`app.go:313`).
- 설정 검증: 기동 시 엄격(모드·DSN env·loopback admin 등). 배포: systemd 유닛·Dockerfile 스캐폴드 + 일관성 테스트(`internal/scaffold/deploy_test.go`). 실제 systemd·ALB 롤링은 미검증(STATUS.md "열린 이슈").

## 9. AI 개발 적합성 관찰
- 문서: `CLAUDE.md`(규칙 한 줄씩) · `STATUS.md`(3KB 규율) · `docs/` 3개(README 지도, ARCHITECTURE 결정표, APP-GUIDE = **앱을 만드는 AI용 명령형 지시문**).
- 기계적 강제: `malgn check`가 AST(`gocheck.go:3-9`)+정규식(`sqlcheck.go:10-14`)으로 규칙 ID 11종(R-DB-DRIVER, R-SQL-TENANT, R-TX-EXTERNAL, R-OWNER, R-HEADER, R-CTX, R-LOGFILE, R-SECRET, R-RESPONSE, R-PASSWORD, R-PARSE) 검사, 출력 `파일:줄: [ID] … — 대신: …`(`APP-GUIDE.md` §7-8). 금지 목록마다 "대신"과 "이유"가 붙어 AI가 고칠 방향을 바로 안다.
- `malgn new`가 세 모드 앱 뼈대·앱용 CLAUDE.md를 생성(`APP-GUIDE.md` §9), 생성물이 build·vet·check·sqlc diff를 통과하는지 테스트(`ARCHITECTURE.md` "상태").
- 문서 드리프트 차단: 가이드 코드 블록 인용 검사, DBA SQL을 테스트가 직접 실행.
- 반복 실수 근거: git log상 사고 기록은 적다 — `44dbf2a`(검사 규칙 오탐 수정), `80bf21c`·`e88a1b9`(모듈 경로·공개 패키지 위치 2회 변경, 각각 34~43파일 일괄 수정). 그 외 사고 이력은 malgnai-hub에 있을 수 있으나 미확인.
- **공통 코어 여부(확인)**: 실제 재사용 중이다.
  - k-campus/server: `go.mod:16`에 pseudo-version `e88a1b9`(HEAD)로 고정, `malgn-go/api` import 133파일, single 모드(`k-campus/CLAUDE.md:33`, `server/CLAUDE.md:13`에 `malgn check` 완료 조건).
  - millecloud/api: `go.mod`에 require가 없고 `millecloud/go.work:5`의 `../malgn-go`로만 해석, import 49파일. go.work 없이 빌드되는지는 미확인.
  - 그 외 workspace Go 저장소 8개(millewall·millescan·millevault·milleaccess·milldeploy·malgn-guard·malgn-vpn·deploy-agent)는 참조 0건(`go.mod` grep). millewall은 의도적 제외(`CLAUDE.md` "저장소 역할").

## 10. 이 저장소만의 특이점·표준 후보·표준에서 제외할 것
**표준 후보(근거 있음)**
- 규칙 ID + "대신/이유" 금지 목록을 문서와 검사 도구가 공유하는 구조(APP-GUIDE §7 ↔ `internal/check`). AI-first 표준의 핵심 후보.
- DB 접근점 2개로 축소하고 테넌트 바인딩을 fail-closed로 프레임워크에 가둔 설계(`dbpool.go:93-108`) + RLS 자동 부착.
- 전진 전용 마이그레이션 + 체크섬 불변 + advisory lock(`tenantmigrate.go:102-133`).
- `WriteError`/`DecodeJSON` 단일 에러 매핑(내부 정보 미노출).
- 문서 코드 블록을 실물에서 인용했는지 테스트하는 장치, 테스트가 문서의 SQL을 그대로 실행하는 단일 출처 패턴.
- 의존성 최소화(직접 2개), 표준 라이브러리 우선(ServeMux, CrossOriginProtection, slog).

**보완이 필요한 점(관찰)**
- CI 없음 — `malgn check`·통합 테스트가 사람/AI의 수동 실행에 의존. 모듈 내부 의존 방향 검사 없음.
- HTTP 서버 Read/WriteTimeout 부재, 속도 제한 프로세스 로컬, 감사 로그·OpenAPI 계약 없음.
- 소비자 고정 방식이 제각각(pseudo-version vs go.work) — 버전 태그 없음(`git tag` 출력 0건).

**표준에서 제외할 것**
- PostgreSQL 전제(RLS·role·set_config): SQLite 단일 테넌트 장비(millewall)에는 적용 불가.
- schema 모드의 role/search_path 트릭·`QueryExecModeExec` 강제는 이 멀티테넌시 방식 고유 사정.
- Host 헤더 테넌트 판별·ALB 2노드 전제·Nuxt CSR embed는 배포 형태 고유.
- 소비자가 single 모드만 쓰는 경우(k-campus) 테넌트 관련 규칙 다수는 무관하다.
