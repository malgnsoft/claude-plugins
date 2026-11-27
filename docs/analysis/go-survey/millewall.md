# Go 저장소 조사 — millewall

> 읽기 전용 조사(2026-11-27, main 기준). 코드 수정 없음. 근거는 `파일:줄` 또는 명령 출력. 못 본 것은 "미확인".

## 1. 개요
- 규모: 디스크상 `*.go` 7,874개 중 **추적 파일은 423개**(`git ls-files '*.go'`) — 나머지 약 7,450개는 `.claude/worktrees/` 33개 워크트리 사본(12G, `.gitignore` 대상). 자체 코드 약 97k줄, 그중 테스트 238파일·63k줄, `func Test` 1,284개. 커밋 451(2026-11-12~11-27).
- 용도: 경량 WAF + 리버스 프록시 **장비**(Caddy+Coraza+OWASP CRS). deb·systemd로 출고(`Makefile:90-104`).
- DB: SQLite(WAL) 두 개 `config.db`·`events.db`(`internal/storage/store.go:41-43`). 단일 테넌트.
- 프런트: Nuxt 4 CSR 정적 산출물을 Go embed(`CLAUDE.md` Tech Stack, `Makefile:54-59`).
- 외부/생성 코드: vendor 없음, `Code generated` 파일 0. `third_party/crs`는 CRS 룰(비 Go). 모듈은 루트·`modules/caddy`·`test/browser` 3개.

## 2. 디렉터리·계층 구조
```
cmd/      millewall-{manager,helper,proxy-launcher,updater,connect}
internal/ api(HTTP) auth(세션·RBAC·MFA) proxycontrol(정책→Caddy 적용) storage(SQLite·마이그레이션)
          events retention backup firewall helper/helperclient policy jsonstrict ... (24개)
modules/caddy  커스텀 Caddy 빌드(별도 go.mod)
test/     integration security browser(chromedp, 별도 go.mod) systemd uiembed mutation(py) qa
platform/ packaging/ scripts/ ui/
```
- 계층: `api`(핸들러) → 도메인 서비스(`auth.Service`, `proxycontrol.Service`) → 저장소 인터페이스(`proxycontrol/service.go:28-32` `Load/Save/Version/Commit/Snapshot`) → `SQLPolicyStore`(`sqlstore.go:16`). 서비스가 저장소를 인터페이스로 받는다.
- 경계 강제 장치: `test/security/modgraph_test.go:11-16` 루트 모듈에 caddyserver/corazawaf 의존이 없음을 단언(데이터 평면/제어 평면 분리). `nocgo_test.go`로 cgo 금지. 일반 import 방향 린트(depguard 등)는 없음(`.golangci*` 없음).

## 3. 핵심 스택·라이브러리
- Go 1.27.4 고정, `GOTOOLCHAIN=local`(`Makefile:2-3`, `toolchain.mk`).
- 라우터 chi v5.5.0, DB `database/sql` + `modernc.org/sqlite` v1.62.0(pure Go, cgo 없음)(`go.mod`). ORM·sqlx·sqlc 없음.
- 마이그레이션: 자체 러너(`internal/storage/migrate.go`), SQL 파일 embed(`store.go:23-27`).
- 로깅 `log/slog`(16개 비테스트 파일, `cmd/millewall-manager/main.go:47`). Caddy 쪽은 zap(`modules/caddy/go.mod`).
- 인증: 자체 구현(세션 쿠키·TOTP·복구코드, `internal/auth/*`), `x/crypto`. 검증 라이브러리 없음 — `DisallowUnknownFields` + 자체 `jsonstrict`.
- 루트 직접 의존 4개뿐(`go.mod`).

## 4. DB 접근 패턴
- 쿼리: 손으로 쓴 SQL 상수 + `?` 바인딩. `Sprintf("SELECT|INSERT…`)` 비테스트 0건(grep). JSON 컬럼을 SQLite `json_extract`·`json_each`로 읽음(`sqlstore.go:201,229`).
- 연결: 쓰기 1연결(`SetMaxOpenConns(1)`) + 읽기 풀 4(`query_only`)(`store.go:58-63,84,98`). `_txlock=immediate`로 승격 교착 회피, `busy_timeout 5000`, `synchronous(FULL)`, `foreign_keys(1)`(`store.go:109-121`). WAL 아님이면 기동 거부(`store.go:145`).
- 트랜잭션: 원장 저장+스냅숏 한 트랜잭션(`sqlstore.go:144-180`). 컨텍스트는 전 인터페이스에 전달.
- 마이그레이션 규칙: forward-only, 1..N 연속, SHA-256 checksum·이름 대조로 변조 감지, **적용 전** too-new/변조/불연속 판정(`migrate.go:10-12,105-108,142-161`), 마이그레이션마다 자기 트랜잭션 + 잠금 안에서 재확인(`migrate.go:163-190`). 다운그레이드 없음(`ErrSchemaTooNew`).
- 무결성을 DB 제약으로: CHECK·트리거 다수. 감사 로그 UPDATE/DELETE 거부 트리거(`0001_core_schema.sql:107-116`), RemoteSupport는 만료 없이 생성 불가(`:119-128`), 보존 하한 365일 CHECK(`0008_retention.sql:15`).
- 동시성 제어: ETag/If-Match 낙관적 잠금, 없으면 428(`internal/api/firewall.go:151-164`, `proxycontrol/handler.go:27-33`).
- 멀티테넌시: 없음(`tenant` grep 0건). 페이징: 이벤트 검색 커서(`internal/events/edge_search.go:66`), 정리는 `LIMIT` 묶음 삭제(`events/purge.go:57-60`). N+1 점검 장치는 미확인.

## 5. API·에러·검증
- 검증 위치: 핸들러에서 `decodeJSON` — Content-Type 강제(415), `MaxBytesReader`, 미지 필드 거부, 후행 토큰 거부(`internal/api/auth.go:263-281`). 도메인 검증은 proxycontrol `check.go`(834줄).
- 에러 포맷 단일: `{"error":{"code","message"}}` + `no-store`(`router.go:113-118`). 미등록 /api 경로도 JSON 404/405(`router.go:72-85`). 내부 오류 원문은 응답에서 지움(`apply.go` `Public()`, "see the server log").
- 장기 작업: 정책 적용은 202 + job 리소스, 상태 머신 running/succeeded/failed/rolled_back/rollback_failed/interrupted(`proxycontrol/apply.go:18-31`).
- 코드 생성: OpenAPI 없음. 프런트 계약은 수기 TS 래퍼(`ui/app/utils/api.ts:1-24`, 오류 봉투·CSRF·If-Match를 주석으로 계약). 계약 일치는 browser 테스트(chromedp)로 확인.

## 6. 인증·권한·보안
- 전역 게이트: `/api/*` 전체 앞 `authGate`(`router.go:49`, `auth.go:188-231`) — 비안전 메서드 Origin 검사 → 공개 목록 → 세션 쿠키 → CSRF 상수시간 비교. 공개 목록 4개 고정(`auth.go:38-45`), `TestPublicRouteWhitelistExact`가 집합을 고정.
- 권한: 라우트 등록 함수가 권한을 필수 인자로 받고 비면 panic(`auth.go:62-67,77-82`). 위험 변경은 `HandleSensitive` = 권한 → 최근 재인증 순(`auth.go:74-82`). 5역할·`<자원>.<동작>` 권한(`internal/auth/rbac.go:11-40`).
- 쿠키: HttpOnly·SameSite=Strict·Secure 상수(`auth.go:252-256`). Host 허용목록이 게이트보다 앞(`router.go:48`). 보안 헤더 일괄(`router.go:93-104`). X-Forwarded-For 불신(`auth.go:249`).
- IDOR: 단일 테넌트라 소유권 필터 대신 RBAC + 자기 자신 라우트(`HandleSelf`, `auth.go:85-104`).
- 권한 분리: 방화벽 변경은 별도 `millewall-helper` 프로세스(UDS·peercred, `internal/helper/peercred_linux.go`), 웹 API에서 root shell 금지(`CLAUDE.md` Architecture).
- 파일 권한: DB 디렉터리 0700·파일 0600 아니면 chmod하지 않고 거부(`store.go:156-199`).
- 감사: `audit_logs` 추가 전용, 행위자 이름 스냅숏(FK 없음)(`0001_core_schema.sql:90-105`). CSRF 거부·권한 거부도 감사(`auth.go:98,223`).
- SAST: gosec 억제 원장 27줄(`scripts/gosec-suppressions.txt`) — 코드 `#nosec`과 양방향 일치를 게이트가 검사, 게이트 자체 뮤테이션 시험(`Makefile:105-106`). govulncheck·SBOM 잡(`.github/workflows/ci.yml:106-163`).
- 실제 결함 수정 이력: 커밋 `fix` 50건 대부분 reviewer/security 지적 반영 — 예: 감사 정리 연장→단축 왕복 우회 차단, KDF 읽기 상한 불일치, 412 재저장 필드 유실(`git log --format=%s | grep ^fix`).

## 7. 테스트
- 구성: 빌드 태그 없는 테스트 205파일, `integration` 27, `uie2e` 1, linux 전용 2(`//go:build` 집계). browser(chromedp) 20파일, Python 뮤테이션 스크립트 `test/mutation/*.py`·`test/qa/*.py`.
- 실DB: 목 없음(testify/sqlmock/gomock 0건). `t.TempDir()` 40파일, `storage.Open*` 직접 호출 32곳 — 실제 SQLite 파일로 시험.
- 골든: Caddy 설정 렌더 결과를 `proxycontrol/testdata/*.json` 골든으로 고정(`render_test.go:18-59`). 시험 고정 인증서를 상수로 둬 골든 바이트 안정화(`:33`).
- 통합: 실제 커스텀 Caddy 바이너리를 빌드해 127.0.0.1에서 실행(`Makefile:48-49`).
- 명령: `make toolchain` → `make test`(vet + `go test ./...`, 네트워크·Node 불필요, `Makefile:17-21`) / `make test-integration` / `make test-ui` / `make test-all`(`:75`).
- CI: GitHub Actions 11잡 + `ci-gate` 집계(`ci.yml`). Actions 사용 불가로 **로컬 CI 게이트** `scripts/local-ci.py`(2,189줄)가 대체, 게이트 민감 파일 지문·STALE-BASE 판정(`CLAUDE.md` Git). 실행 시간: x86 통합 462초(`STATUS.md`). 커버리지 기준: 미확인(Makefile에 cover 없음).

## 8. 안정성·운영
- graceful shutdown: `signal.NotifyContext`(`cmd/millewall-manager/main.go:33`) + HTTP Shutdown 뒤 202로 접수한 백그라운드 job까지 유예 대기(`shutdown.go:24-32`), 이벤트 수집기 묶음 커밋 후 종료(`events.go:96-105`).
- 서버 타임아웃 5/15/30/60초, 헤더 16KB(`internal/api/server.go:10-19`).
- 적용·롤백: 검증→저장→load→health→포인터 갱신, 실패 시 직전 설정 복귀, 결과를 "실행 중 설정이 무엇인가"로 정직하게 기록(`apply.go:20-31,44`). 재시작 중단 job은 `interrupted`로 표시.
- 헬스체크 `GET/HEAD /api/v1/health`(`router.go:52-53`). 재시도: WAL 전환 BUSY 짧은 재시도(`store.go:126-149`).
- 릴리스: 재현 빌드·deb·`make repro`(`Makefile:94-104`), CRS 입력 해시·서명 검증(`Makefile:38-45`).
- 설정 검증: UI 산출물 불완전하면 기동 거부(`router.go:31-35`).

## 9. AI 개발 적합성 관찰
- 문서 구조: `CLAUDE.md`(5.4KB)·`STATUS.md`(3.0KB, 6가지 갱신 트리거)·`docs/README.md` 지도. 결정은 `docs/decisions.md`(5,566줄, ADR + Part C 구현 결정) — 코드 주석이 결정 ID(C-xx·RV-xx·A-xx)로 근거를 단다(예: `store.go:3-4`, `migrate.go:3-8`).
- AI가 쉽게 일한 지점: 라우트 추가 규칙이 한 줄로 고정(`router.go:69` "guard.Handle로만"), 권한 누락은 panic이라 실수 즉시 드러남. 오류 봉투 단일. 실DB 테스트라 목 갱신 부담 없음.
- 반복 실수·사고 근거: reviewer 라운드 다회(r1~r3) 후 수정이 표준 흐름(`fix` 50, review 언급 커밋 146). `wip` 커밋 128건 다수가 "중단 시점 미커밋분 보존"(세션 중단 대비). 같은 값을 여러 곳에 두는 문제를 주석으로 관리 — 감사 하한 365일이 3곳에 존재(`0008_retention.sql:4`), 이벤트 한계 정본 위치 명시(`internal/events/limits.go:6`). 통합 시험 포트 경합 간헐 실패(`STATUS.md`).
- 기계 강제: 공개 경로 집합 고정 시험, 모듈 그래프 시험, nocgo 시험, gosec 억제 원장 양방향 대조, 뮤테이션 시험(QA가 변이 사살 수 보고), 로컬 CI 게이트 지문.
- 비용 신호: 워크트리 33개가 12G·약 7,450 go 파일을 남김 — 정리 자동화 미확인.

## 10. 특이점·표준 후보·제외할 것
**장비형(이 저장소)과 서비스형(Postgres 멀티테넌트)의 차이**
| 축 | millewall(장비) | 서비스형 표준에서 |
|---|---|---|
| DB | SQLite 파일 2개, 쓰기 1연결 직렬화, WAL·FULL | Postgres 풀, 행 잠금·격리수준 |
| 테넌시 | 없음, 소유권 필터 없음 | `tenant_id` 필터·RLS 필수 |
| 마이그레이션 | 바이너리 embed, 기동 시 자동 적용(이 저장소·vault. vpn·access는 serve가 검증만 하고 별도 migrate 명령이 적용), 다운그레이드 불가 | 배포 파이프라인 단계, 무중단 확장/축소 |
| 배포 | deb·systemd·재현 빌드·오프라인 | 컨테이너·롤링 |
| 권한 분리 | root helper 별도 프로세스(UDS) | 보통 불필요 |
| 파일 권한 | 0700/0600 아니면 기동 거부 | 해당 적음 |
| 쿠키 | Host 허용목록, 단일 장비 출처 | 다중 도메인 CORS |

**표준 후보(근거 있음)**
1. 전역 인증 게이트 + 공개 경로 정확 집합 시험(`auth.go:38-45,188-231`).
2. 권한을 필수 인자로 받는 라우트 등록 함수, 비면 panic(`auth.go:62-67`) — AI가 권한을 빼먹을 수 없다.
3. 오류 봉투 단일 함수 + 내부 원문 미노출(`router.go:113-118`, `apply.go` `Public()`).
4. `decodeJSON` 4중 검사(미디어 타입·크기·미지 필드·후행 토큰)(`auth.go:263-281`).
5. checksum 검증·적용 전 판정 마이그레이션 러너(`migrate.go`) — 엔진 무관하게 이식 가능.
6. 감사 로그 추가 전용을 DB 트리거로(Postgres에서도 동일 기법 가능).
7. 목 없이 실DB 시험 + 렌더 결과 골든 파일.
8. If-Match 필수(428) 낙관적 잠금 + 장기 작업 202·job 리소스·정직한 상태 머신.
9. SAST 억제 원장 양방향 대조(`scripts/gosec-suppressions.txt`).
10. 코드 주석에 결정 ID를 다는 추적성(단, 결정 문서가 5,566줄로 비대 — 검색 가능성 전제).

**표준에서 제외할 것(장비 고유)**
- SQLite 쓰기 1연결·`_txlock=immediate`·WAL 강제, 기동 시 자동 마이그레이션·다운그레이드 거부.
- root helper·peercred·nftables, 파일 권한 거부, deb·재현 빌드·CRS 해시 고정, `GOTOOLCHAIN=local` 홈 툴체인.
- 로컬 CI 게이트(`local-ci.py` 2,189줄): Actions 무료 플랜 소진이라는 임시 사정의 산물 — 그대로 표준화하면 과부하.
- 멀티테넌시 부재 — 서비스형 표준에서는 반대로 필수 항목.
- 병합 기록을 커밋 메시지에 장문(게이트 경로·run id)으로 남기는 방식 — 브랜치 보호 불가 대체 규율.
