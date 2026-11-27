# Go 저장소 조사 — millescan

> 읽기 전용 조사(테스트는 실행하지 않음 — 실DB·Podman 필요). 근거는 `파일:줄`·명령 출력. 조사일 2026-11-27.

## 1. 개요
- 규모: 본 트리 go 311개(테스트 파일 175, `func Test` 942개, `TestE2E*` 32개). 625개라는 수치는 `.claude/worktrees/step4-4`(314개)를 포함한 값. 커밋 254개, 전부 2026-11-13~11-27(2주).
- 용도: 소유권이 확인된 자산만 Nuclei/Trivy/TLS로 점검하는 취약점 관리(CLAUDE.md "Project Overview"). SaaS/자체 설치형.
- 프로세스: `cmd/server`(API·scheduler·DB) / `cmd/runner`(+gateway·wrap, DB 접근 없음) / agent(설계상, 디렉터리는 미확인).
- DB: PostgreSQL 17 + pgx v5(`go.mod`). 프런트: 설계는 Nuxt 4 CSR(`docs/architecture.md:91`)이지만 `web/` 디렉터리와 `nuxt.config*`가 없다 — 프런트는 아직 없음.

## 2. 디렉터리·계층 구조
- `cmd/`(7개 바이너리) · `internal/`(32개 패키지) · `migrations/`(0001~0041 + `embed.go`) · `api/openapi.yaml`(677줄) · `scripts/`(dev-db.sh, e2e-under-load.sh) · `spikes/`.
- 계층: `httpapi`(파싱·라우트 가드) → `service`(비즈니스 + SQL 직접 작성) → `database`(트랜잭션 헬퍼). 저장소(DAO) 계층은 **없다**(`docs/step2-ac-map.md:84` "DAO 계층이 없어"). 규칙은 `internal/service/service.go:1-3`, `internal/httpapi/server.go:1-3`에 명시.
- 순수 판정 패키지 분리: `authorization`·`findings`·`risk`는 pgx를 import하지 않고 `apierr/ids/safety/egress` 등만 import(grep 결과). 판정 로직은 한 번만 구현 규칙(CLAUDE.md "Architecture").
- `service` 쏠림: 비테스트 12,263줄, 최대 파일 `scheduler.go` 1,330줄.
- 경계 강제 장치: golangci 설정 파일 없음(`.golangci.yml`은 `docs/architecture.md:785`에만 언급, 실물 없음). 대신 **go test 정적 검사 2종**으로 강제 — `TestPgxPoolConfinedToDatabasePackage`(`internal/database/helper_test.go:157`, **정규식**으로 파일 원문에서 `pgxpool` import·`pgx.Connect`·`sql.Open`·`database/sql`을 database·dbtool 밖에서 금지 `:163`, `.git`·`node_modules`·`.claude` 제외 `:170`. pgx 타입 import는 막지 않음), `TestAC118_PoolEntryPointsAreFrozenAndOrgShaped`(`internal/database/dao_rule_test.go:21-32,68`, **go/parser**(`:47`)로 `*Pool` 공개 메서드 집합 동결).

## 3. 핵심 스택·라이브러리
- Go 1.27, 라우터 stdlib `net/http` ServeMux 패턴(`server.go:90-94`). 외부 의존은 pgx v5.13.0, x/crypto v0.59.0(argon2), x/net, yaml.v3 4개뿐(`go.mod`).
- 마이그레이션: 자체 구현 `internal/database/migrate`(SHA-256 체크섬·연번 검사·advisory lock, `migrate.go:1-5,69-77`). 설정: env + 0400 키 파일(`internal/config/config.go:1-3`). 로깅: `log/slog` JSON(`cmd/server/main.go:59`). 검증 라이브러리 없음(수동). 인증: 자체(argon2id `internal/auth/auth.go:119-126`, HMAC+pepper `:93`).

## 4. DB 접근 패턴
- 쿼리: service 안 raw SQL 문자열 + `$n` 파라미터, 컬럼 상수 결합(`internal/service/assets.go:80-81,102-103`). 코드 생성(sqlc 등) 없음.
- 트랜잭션: 모든 테넌트 쿼리는 `WithOrgTx`가 `set_config('app.org_id',$1,true)`로 tx-local 바인딩(`internal/database/database.go:113-128`). nil org는 `ErrOrgRequired`로 fail-closed(`:119`). org 무관 tx는 worker 역할 전용(`:132-137`). 롤백은 `WithoutCancel`+5s 타임아웃(`:150`, `timeouts.go:5`).
- 역할 검증: `Open`이 superuser·BYPASSRLS·테이블 소유 역할 접속을 거부(`database.go:75-99`). 역할 3분리 owner/app/worker.
- 타임아웃: 역할 세션에 `idle_in_transaction_session_timeout 10s`·`transaction_timeout 120s`·`lock_timeout 10s`(`timeouts.go:17-21`), 변경 시 함께 바꿀 문서 명시(`:16`).
- 멀티테넌시: `org_id` + RLS FORCE(`migrations/0007_rls_grants.sql:24-40`), 정책 29개. 서비스 쿼리도 `WHERE org_id = $1`을 중복 명시(`assets.go:102,133`).
- 마이그레이션 규칙: 적용 파일 수정 금지(체크섬 거부), 전진 전용(down 없음 — `migrate.go`에 down 구현 없음). 리뷰 라운드가 `_r1/_r2` 신규 파일로 누적(`0013_review_r2`~`0029_step3_templates_r3`).
- 페이징: UUIDv7 keyset 커서, limit 기본 50·최대 200, `limit+1` 조회(`service.go:263-276`, `assets.go:102-103`). 큐는 `FOR UPDATE SKIP LOCKED`(`service/risk.go:155`, `database/orgswitch.go:16`).

## 5. API·에러·검증
- spec-first `api/openapi.yaml` 수기 작성, 코드 생성 없음. 대신 `TestOpenAPIMatchesRegisteredRoutes`가 라우트·공개여부·MinRole·TokenScope를 양방향 대조(`internal/httpapi/openapi_test.go:102-129`), 에러 enum·안전 상한도 대조(`:246,:262`).
- 라우트는 선언형 `Route{Method,Path,MinRole,TokenScope,Public}`(`server.go:38-45`), 제네릭 어댑터 `mutate[In]`가 리소스 조회 **전에** strict 디코드(`routes.go:27-46`). `DisallowUnknownFields`·trailing data 거부(`server.go:323-326`), 본문 1MiB(`:31,149`).
- 에러: `apierr` 패키지가 code/reason_code 어휘의 코드 정본(`internal/apierr`, 상수 `:16-71`). 봉투 `{"error":{code,reason_code,message,request_id,details}}`(`server.go:283-313`), 비-API 에러는 원인 로그·응답은 일반화(`:302-305`). 미지 경로·타 조직 id는 일관 404(`:160-162`, `assets.go:134`).
- 프런트 계약: 프런트 부재로 미확인.

## 6. 인증·권한·보안
- 전역 인증 게이트 1곳 + `PublicPaths` 3개 고정(`server.go:48-52,151-159`), 핸들러 래퍼가 principal 부재 시 재차 fail-closed(`:239-244`). 세션 쿠키 또는 Bearer API 토큰, 세션 변경 요청은 CSRF 토큰(`:250`). 역할 최소치·토큰 scope 판정(`:265-279`). CORS 헤더 미발행(`:142`), 보안 헤더 일괄(`:137-141`).
- 로그인 제한: IP 30회/15분, 계정 5회/15분(`server.go:80-85`).
- IDOR: org_id는 principal에서만(`service.go:1-3`) + RLS. 테스트 `TestAC113_CrossOrganizationIDMatrix`·`TestAC114`(`idor_test.go:98,170`), `TestAC119_RBACMatrix`(`rbac_test.go:63`), 로그 비밀 누출 `TestAC125`(`:391`).
- 감사: 조직별 해시 체인, 감사 실패 시 같은 tx의 행위도 실패(`internal/audit` 패키지 주석), DB는 append-only GRANT(`0007_rls_grants.sql:100`).
- 인젝션: 외부 프로세스는 인자 배열 `exec.CommandContext`(`cmd/nucleiscan/main.go:107`, `internal/trivyscan/entry.go:96`, `#nosec` 사유 주석). 시크릿은 0400 파일, `.gitignore`가 키류 차단.
- 결함·수정 이력: 리뷰가 Major를 반복 적발 — 예: 판정 입력이 app 역할로 쓰기 가능(RV-492, SEC-4-2-M2), KEV 스냅숏 seq를 DB가 부여하지 않음(SEC-4-3-4)(git log 4-2/4-3 fix 커밋). DB 트리거 `findings_guard`·컬럼 GRANT로 이중 방어 추가(git log "feat(db): 4-2 ... findings_guard").

## 7. 테스트
- 942 테스트 함수 / e2e 32. 단위·통합 구분 디렉터리는 없고 파일명 접미(`_r1`·`_r2`·`acmap_*`·`step3_*`)로 라운드별 누적(`ls internal/service`).
- **실DB 필수·스킵 금지**: `dbtest`가 마이그레이션된 격리 DB(`millescan_t_<hex>`)를 만들고 서버 부재 시 실패(`internal/database/dbtest/dbtest.go:1-9`), 고아 DB 스윕(`:40-55`). `noskip_test.go`로 스킵 금지 강제(파일 존재, 세부 미확인).
- 실행: `scripts/dev-db.sh up`(Podman PG17 :54329 일반, :54330 runner e2e 전용 — 클러스터 전역 xmin 간섭 때문, `scripts/dev-db.sh:1-7`) → `go test ./... -timeout 30m`(STATUS.md). e2e만 `go test -count=1 -run TestE2E -v ./internal/runner`(약 4분, `docs/dev-runner-e2e.md:13`). `-race`는 AC 요구(`docs/acceptance.md:304`).
- AC 추적: `docs/step*-ac-map.md`의 AC↔테스트명 표를 `checkStageACMap`이 대조(`internal/service/acmap_step4_test.go`, 와일드카드 거부 — git log "acmap checker rejects wildcards").
- 커버리지 기준·CI: CI 없음(`.github` 없음, git hook 없음). 게이트는 사람/에이전트가 병합 전 전체 `go test` exit 0 확인(STATUS.md "최근 완료"). 전체 실행 시간 미확인.

## 8. 안정성·운영
- graceful shutdown: `signal.NotifyContext(SIGINT,SIGTERM)` + `hs.Shutdown`(`cmd/server/main.go:65,121`). http.Server 타임아웃 4종·헤더 32KiB(`:99-100`), 요청 30s 컨텍스트(`server.go:33,144`). panic recover(`:130-135`).
- 헬스체크 `/healthz`, `/readyz`(DB 확인 시 503)(`routes.go:59-72`).
- 큐 lease_token fencing, lease 만료=LEASE_LOST, 이전 runner 종료 확인 전 재디스패치 금지(CLAUDE.md). 안전 수치 코드 정본 `internal/safety/limits.go`, OpenAPI 상한과 테스트 대조(`openapi_test.go:262`).
- 배포·릴리스: 아직 실가동 전, `docs/security-plan.md` C-1~C-43 통과가 조건(STATUS.md). 배포 스크립트 미확인(없음).

## 9. AI 개발 적합성 관찰
- 구조: CLAUDE.md 5.0KB(규칙·금지구역), STATUS.md 2.8KB(3KB 상한), malgnai-hub 연동. `docs/README.md`는 존재하지 않는 `vision/ architecture/ guides/ history/` 폴더를 안내 — 실제 docs는 평면 구조라 지도가 어긋남.
- 문서 비대: architecture 260KB · security-plan 495KB · acceptance 203KB · scan-safety 237KB = 1.19MB(`wc -c`). AI가 통독 불가, AC/RV/SEC 번호 체계로 핀포인트 참조하는 방식.
- 작업 리듬: 조각마다 feat → reviewer+security r1(Amber) → fix → r2 → r3 Green → merge(git log 상위 40건). 커밋 254 중 merge 32. 매 라운드 Major가 실제로 잡힘 → AI 단독 구현의 보안 누락이 리뷰로 반복 발견되는 구조.
- AI가 틀린/사고 지점: 판정 입력 쓰기 권한 누락(RV-492), DB 시각 대신 앱 시각 사용(4-3 r1 "DB clock"), lock 순서(git log 3-3d-2b r2 "lock order authz -> job/schedule -> audit head"), 테스트 픽스처 TEST-NET 주소가 정책 변경 후 ALWAYS_DENY(git log). 호스트 시계 이탈로 e2e 차단(STATUS.md).
- 기계적 강제: 정적 테스트(§2 — 정규식 1·go/parser 1), OpenAPI↔라우트 대조, AC 맵 대조, 마이그레이션 체크섬, `Open` 역할 검증, dbtest 무스킵. 린트·CI는 없음.

## 10. 특이점·표준 후보·제외할 것
**표준 후보**
1. `*Pool` 비공개 풀 + `WithOrgTx`(tx-local `set_config`) + RLS FORCE + 접속 역할 검증(`database.go:50-128`) — 테넌트 격리를 컴파일러·DB 두 겹으로.
2. 아키텍처 규칙을 go test 정적 검사로 강제(`dao_rule_test.go` go/parser, `helper_test.go:157` 정규식) — 린트 설정 없이 `go test`만으로 경계 고정, AI가 위반하면 즉시 실패.
3. 선언형 Route + spec↔라우트 양방향 테스트(`openapi_test.go:102`) — 코드젠 없이 계약 드리프트 차단.
4. strict 디코드를 조회 전에(`routes.go:27-46`), 단일 에러 봉투 + `apierr` 어휘 정본.
5. 실DB 테스트·스킵 금지·고아 DB 스윕(`dbtest.go`), 체크섬 기반 전진 전용 마이그레이션(`migrate.go`).
6. 역할 세션 타임아웃 + "같이 바꿀 문서" 주석(`timeouts.go:16-21`).
7. 순수 판정 패키지(DB 무의존) 분리 → 테이블 테스트 용이.

**제외할 것(고유 사정)**
- egress gateway·nftables·Podman 격리·Trivy DB 서명 반입·5지점 정책 집행 — 스캐너 도메인 전용.
- 문서 1.2MB·AC/RV/SEC 수천 번호 체계·r1~r3 리뷰마다 마이그레이션 파일 증설 — 보안 제품 수준의 과정이라 일반 웹에는 과중.
- 감사 해시 체인, runner e2e 전용 PG 인스턴스.

**관찰된 공백(표준에서 보완할 점)**: CI·린트 설정 부재, DAO 없는 12K줄 service 단일 패키지, 테스트 파일이 라운드명으로 누적, docs 지도 불일치.
