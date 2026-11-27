# AI-first Go 웹개발 표준(00~09) 리뷰 보고서

리뷰 페르소나 패널: `personas/persona-go-backend-standard-realist.md`(수렴), `personas/persona-go-web-security-baseline-auditor.md`(수렴), `personas/persona-go-test-gate-engineer.md`(수렴), `personas/persona-ai-agent-first-reader-rethinker.md`(발산)
리뷰 대상: `docs/architecture/go-ai-first/00-README.md` ~ `09-roadmap-and-checklist.md` (10개)
근거 대조: `docs/analysis/go-survey/SYNTHESIS.md` + 저장소 보고서 8개 + 실물 저장소 8개(`/Users/hopegiver/workspace/<저장소>`, 읽기 전용 — sed/grep/git log/git show만 실행, 수정 0건)
리스크 범주: 전역 배포 예정 스킬의 원천(AI 에이전트가 따를 코딩 규칙) — 인증·권한·테넌트 격리·마이그레이션 규칙 포함
target_id: `go-ai-first-docs-20261127` (최초 리뷰, 풀패널)
리뷰 일자: 2026-11-27
종합 판정: 🟡 **Amber** — Critical 0, Major 14, Minor 19, Nit 4, Rethink 4

## 요약 (2분 규칙)
근거 표기·서비스형/장비형 분리 의도·`(제안)`/`미확인` 구분은 대체로 정직하고, 코드 인용 표본 30건 중 22건이 실물과 일치했다. 그러나 **AI가 그대로 복사할 핵심 예제·규칙 두 개가 실물과 어긋난다** — `malgn.Tx` 예제 시그니처가 틀렸고(03 §2), DB 드라이버 소유 테스트(02 §4)는 선례 저장소 3곳을 모두 실패시킨다. 이에 더해 장비형 "기동 시 자동 마이그레이션"은 4곳 중 2곳만 맞고, 서비스형 테넌트 규칙은 malgn-go를 쓰는 실제 앱(single·schema 모드)에는 적용되지 않는다. 미결로 둔 항목 일부가 체크리스트에서는 이미 결론 난 상태이고, 보안 헤더·세션 수명·관리자 MFA·백업복구 규칙이 빠져 있다. 스킬로 옮기기 전에 Major 14건을 고쳐야 한다.

## 페르소나 재사용 판정 (산출물 게이트)
착수 전 `docs/reviewer/personas/INDEX.md` 42행의 역할개념 열을 전부 확인했다. 겹치는 역할개념이 없어 4명 모두 신규로 만들었고, INDEX에 4행을 추가했다.

| 페르소나 | 판정 | 사유(INDEX 대조) |
|---|---|---|
| persona-go-backend-standard-realist | 신규 | 가장 가까운 `spec-implementation-conformance-auditor`는 "명세 조항↔커밋 1:1 대조"다. 이번 표면은 "규칙을 선례 저장소에 적용하면 통과하는가, 예제가 프레임워크 API와 맞는가"이고, Go/PG/SQLite 실무 판단이 필요하다 |
| persona-go-web-security-baseline-auditor | 신규 | 보안 계열 기존 행은 `mcp-oauth-security-auditor`(OAuth/PKCE 전용)와 `privacy-leakage-auditor`(공유 시 유출)뿐이다. 웹 백엔드 보안 기본값 누락을 보는 행은 없다 |
| persona-go-test-gate-engineer | 신규 | `enforcement-gap-auditor`는 "에이전트 MD 원칙 문장 ↔ 체크리스트·영속 필드"를 본다. 이번 표면은 Go 테스트·게이트 구현 가능성(regex/parser, 워크트리 오탐, 판정 주체)이라 리스크 표면이 다르다 |
| persona-ai-agent-first-reader-rethinker (발산) | 신규 | 발산형 기존 행 중 `skill-library-scale-challenger`는 스킬 개수·접두어, `zero-based-redesigner`는 훅+스킬 조합을 본다. `scaffold-new-project-onboarder`는 수렴형이다. "코딩 표준을 처음 받는 AI에게 서사형 문서라는 형태가 맞는가"를 묻는 행은 없다 |

## 인용 대조 결과 (필수 1 — 표본 30건)
| # | 문서 위치 | 인용 | 실물 확인(명령) | 결과 |
|---|---|---|---|---|
| 1 | 01:40, 05:53 | millecloud `28ec1be` 인증 우회 | `git show --stat 28ec1be` → "device 그룹이 직전 연결이 신뢰된 프록시일 때만 mTLS 헤더를 읽는다", 테스트 3파일 포함 | 일치 |
| 2 | 01:40, 03:58 | millescan RV-492 | `git log` → `90677ec fix(step4-2): r1 review - judgement inputs not app-writable (RV-492)`, `cf2b3f3 … findings_guard` | 일치 |
| 3 | 01:42, 03:51 | malgn-go `dbpool.go:93-108` ErrNoTenant | `scope()`: multi/schema에서 빈 tenant면 `ErrNoTenant`. **single은 `"", nil, nil`** | 일치(single 예외는 M5 참조) |
| 4 | 02:43, 03:70 | access `importcheck/rules.go:76-84`, `main.go:6` | Owner 규칙 `database/sql`·sqlite → store·migrate만 | 일치 |
| 5 | 01:18, 04:6 | access `server.go:131-147` | `Guarded`: perm 빈 값 panic, `/api/` 밖 panic | 일치 |
| 6 | 01:18, 04:6 | vault `uiapi/server.go:131-150` | **`Auth` 빈 값에서 panic하고, `Perm`이 비면 `PermSelf`로 채운다** | 줄 일치, 의미 부분 불일치(m2) |
| 7 | 01:13, 03:21 | vpn `service.go:251-310`, `:314` | `mutate` 시작 251, 재인가 `actorStillAuthorized` ~307-316 | 일치(fail-open 분기는 m3) |
| 8 | 07:20-21 | kc `checkout/service.go:392`, `:445-491` | `applyEvent` 392, `decide` 445 이후 unknown order → `outNotFound` | 일치 |
| 9 | 02 §1, kc 보고서 | kc `routes.go:67` 헬퍼 등록 | 67은 struct 필드, 헬퍼 규칙 주석은 70-73 | 근사(n3) |
| 10 | 00:6, 01:18 | wall `auth.go:62-67` | `Guard.Handle` perm 빈 값 panic | 일치 |
| 11 | **00:6, 02:42** | **millescan `helper_test.go:156` "go/parser 아키텍처 테스트"** | 함수는 157에 있다. **`regexp.MustCompile`로 파일 원문 바이트를 검사한다(:163, :186). go/parser는 쓰지 않는다** | **불일치(M3)** |
| 12 | 01:56, 05:61 | wall `0008_retention.sql:15` | `audit_days … CHECK (audit_days >= 365)` | 일치 |
| 13 | **03:43-46** | **malgn-go `malgn.Tx(ctx, func(ctx context.Context) error {…})`** | `api/db.go:50` `func Tx(ctx context.Context, fn func(tx pgx.Tx) error) error` | **불일치(M1)** |
| 14 | 07:6, 09:55 | malgn-go `internal/server/server.go:39-40` | ReadHeaderTimeout 10s·IdleTimeout·MaxHeaderBytes만 있음(41-44) | 일치 |
| 15 | 05:20 | malgn-go `middleware.go:254-259` | `http.NewCrossOriginProtection()` | 일치 |
| 16 | 04:45 | vpn `errors.go:81-93` 문자열 매핑 | `mapDBError` → `msg := err.Error()` | 일치 |
| 17 | 01:44, 03:77-78 | vpn `migrate.go:20-28`, `:68-72` | 드리프트 에러·연번 검사 일치. too-new 에러 이름은 `ErrUnknownMigration`이다(`ErrSchemaTooNew` 아님) | 부분(m4) |
| 18 | 03:56, 03:60 | scan `database.go:75-99`, `timeouts.go:17-21` | `verifyRole`(rolsuper·rolbypassrls·owned), 3개 타임아웃 값 | 일치 |
| 19 | 05:47 | cloud `secretbox.go:84` | `AAD(tenantID, table, rowID)` → `tenant|table|row` | 일치 |
| 20 | 01:23, 04:28-39 | kc `routes_test.go:161,172,219` | `TestRoutesMatchOpenAPI`·`TestRouteTableCheckIsNotVacuous`·`TestErrorCodesMatchSpec` | 일치 |
| 21 | 07:8 | kc `limits.go:37,53,405` | LLM 90s·TTS 20s·Payment 10s (파일 408줄) | 일치 |
| 22 | **02:6** | **kc `main.go:3-7`를 `cmd/<app>/main.go 조립만`의 선례로 인용** | 서브커맨드 주석은 일치. 그런데 kc는 `cmd/`가 없고 `server/` 루트에 package main `.go` 74개(routes·cli·dev_*)가 있다 | **선례 부적합(M6)** |
| 23 | 04:56 | access `server.go:376-377` GO-2026-6859 | 주석 일치. 같은 주석이 "수정 go1.27.4"라고 적고 있고 access는 1.27.4를 쓴다 | 일치(m5) |
| 24 | 03:33 | vault `tx.go:16-51` | `WithImmediateTx`, 롤백 실패 시 연결 폐기, "NEVER call anything external"은 주석 | 일치 |
| 25 | 03:67 | vault `database.go:143-166` | `verifyPragmas` WAL 재조회 | 일치 |
| 26 | 01:13 | wall `router.go:69` "guard.Handle로만" | 69행 주석 | 일치 |
| 27 | 03:67 | wall `store.go:145` WAL 거부 | `ErrNotWAL` | 일치 |
| 28 | 05:11 | scan `server.go:48-52` PublicPaths 3개 | login·`/healthz`·`/readyz` | 일치(경로명은 m11 참조) |
| 29 | 03:65 | vpn `sqlite.go:22-27` 쓰기/읽기 분리 | `DB{Write, Read}` | 일치 |
| 30 | **00:48, 09:32** | **장비형 "기동 시 자동 마이그레이션"** | vpn `cmd/malgn-vpn/main.go:202-205` "스키마는 serve 가 바꾸지 않는다", access `cmd/mille-control/serve.go:166-176` "적용은 mille-migrate.service 몫"(dev만 자동). wall `store.go:89`·vault `appsrv.go:260`은 자동 적용 | **4곳 중 2곳만 맞음(M4)** |

집계: 일치 22 · 근사/부분 4 · 불일치·선례 부적합 4. 00:9에 "코드 인용은 보고서에서 옮겼고 코드를 다시 열지 않았다"고 정직하게 적혀 있다. 불일치 중 #11·#30은 **원천 보고서(millescan.md:16, millewall.md:87, SYNTHESIS:121)의 오류가 그대로 옮겨진 것**이다.

## 지적 사항 (통합)
| # | 심각도 | 관점 | 위치 | 확인방법 | 문제 | 개선안 |
|---|---|---|---|---|---|---|
| M1 | 🟠 | 백엔드 | 03-database:39-47 | `sed -n 39,56p malgn-go/api/db.go` | 예제가 `malgn.Tx(ctx, func(ctx context.Context) error { q := db.New(malgn.DB(ctx)) …})`인데 실제 시그니처는 `fn func(tx pgx.Tx) error`다. 그대로 쓰면 컴파일 오류가 나고, AI가 시그니처만 맞추고 `db.New(malgn.DB(ctx))`를 남기면 **쓰기가 트랜잭션 밖 단발 핸들로 새는데 컴파일은 통과한다**(원자성 상실) | `func(tx pgx.Tx) error { q := db.New(tx); … }`로 고치고 "fn 안에서는 `tx`만 쓴다, `malgn.DB(ctx)` 금지"를 규칙으로 둔다. 가능하면 `malgn check` 규칙 후보로 올린다 |
| M2 | 🟠 | 백엔드·테스트 | 02-structure:47-63, 04:45 | kc 비-db·비테스트 파일 중 pgx/v5 import `grep -rln` → **80개**(pgtype.Timestamptz 722회, pgx.ErrNoRows 235회, pgx.Tx 176회). cloud 19개. scan `internal/httpapi/routes.go`도 import한다 | `ARCH-DB-OWNER` 예제는 `github.com/jackc/pgx/v5`를 db 계층만 쓰게 한다. 이 규칙이면 선례 3곳이 모두 실패하고, malgn.Tx 자체가 fn에 `pgx.Tx`를 넘기므로 sqlc+pgx 서비스는 따를 수 없다. 04 §3의 "드라이버 에러 코드로 판정"도 서비스 계층이 드라이버를 import해야 가능해 같은 규칙과 충돌한다. 선례(scan)는 `pgxpool`·`pgx.Connect`·`sql.Open`·`database/sql`만 금지한다(helper_test.go:163) | 소유 대상을 "연결·풀 생성 API(pgxpool, pgx.Connect, sql.Open, 드라이버 패키지)"로 좁히고 pgx 타입(pgtype·ErrNoRows·pgx.Tx)은 허용한다. 장비형은 access 방식(store가 `ErrNoRows` 등을 다시 내보냄, rules.go:77 주석)을 명시한다. 드라이버 에러 매핑은 저장 계층에 둔다고 정한다 |
| M3 | 🟠 | 테스트 | 00-README:6, 02:42 | `sed -n 150,190p millescan/internal/database/helper_test.go` | 대표 사례로 든 "go/parser 아키텍처 테스트(helper_test.go:156)"는 실제로 정규식 원문 매칭이다. go/parser는 `dao_rule_test.go:47`에 있다. 02 §4 본문은 "go/parser로 import만 파싱"을 권하는데, 근거로 든 선례는 그 방식이 아니다 | 인용을 `dao_rule_test.go`(parser)와 `helper_test.go`(regex)로 나눠 정정하고, 원천 보고서 millescan.md:16도 같이 고친다. 두 방식의 장단(regex는 주석·문자열 오탐, parser는 import만 정확)을 한 줄 적는다 |
| M4 | 🟠 | 백엔드 | 00:48, 09:32 (근거 SYNTHESIS:121) | vpn `main.go:202-205`, access `serve.go:166-176`, wall `store.go:89`, vault `appsrv.go:260` | "장비형: 기동 시 자동 적용"은 4곳이 수렴한 규약이 아니다. vpn·access는 serve가 **검사만** 하고 적용은 특권 별도 명령·유닛(`malgn-vpn migrate`, `mille-migrate.service`)이 맡는다. 권한 분리가 더 엄격한 쪽을 표준이 뒤집는다 | 장비형 규칙을 "serve는 검증만 하고 드리프트·미적용이면 거부, 적용은 (a) 특권 migrate 단계 또는 (b) 기동 시 자동 중 하나를 저장소마다 명시, 어느 쪽이든 적용 전 백업"으로 바꾼다. 권고는 (a)다(근거 2곳, 권한 분리) |
| M5 | 🟠 | 백엔드·발산 | 00:41, 03:49-58, 09:27 | `grep '"mode"' millecloud/api/config/server.json k-campus/server/config/server.json` → `schema`, `single` | 00은 kc를 "PostgreSQL 멀티테넌트"로 분류했는데 kc는 single(테넌트 없음)이다. cloud는 schema 모드라 `tenant_id` 컬럼이 없고 RLS 자동 부착이 적용되지 않는다(millecloud.md:27). 서비스형 테넌트 규칙(RLS FORCE·`set_config`·R-SQL-TENANT·접속 역할 검증)은 **malgn-go multi 모드 전용인데, 이 모드를 쓰는 앱이 없다.** malgn-go 보고서도 "single 모드면 테넌트 규칙 다수는 무관"이라 적었다(malgn-go.md:89) | 서비스형을 single/schema/multi 3개 하위 프로필로 나누고 규칙마다 적용 모드를 표시한다. multi 모드는 근거가 프레임워크 코드와 scan(독자 구현)뿐이라고 적는다. schema 모드의 격리 수단(`SET LOCAL ROLE`·`search_path`)과 그 한계(CLAUDE.md "SQL 인젝션 방어 아님")를 함께 적는다 |
| M6 | 🟠 | 백엔드 | 02:6, 02:35, 09:6, 09:41 | `ls k-campus/server/*.go \| wc -l` → 74. `cmd/` 없음 | `cmd/<app>/main.go 조립만`의 선례로 kc를 들었지만, kc는 server 루트 package main에 routes·cli·dev 파일 74개를 두어 02 §3 금지("package main은 cmd/ 아래만")를 스스로 어긴다. 09 §2 kc P0에도 이 항목이 없다. 이대로면 AI가 kc를 모범으로 삼아 규칙과 반대 구조를 만든다 | 선례 표기를 "서브커맨드 구성(kc)"으로 좁히고, 디렉터리 선례는 실제로 지키는 저장소(scan `cmd/` 7개, vault)로 바꾼다. 09 §2 kc 행에 "루트 package main 분할(P1)"을 추가하거나 규칙을 "package main 파일 수 상한"으로 완화한다 |
| M7 | 🟠 | 발산·백엔드 | 00:13-20 ↔ 00:41·48·49, 09:8·13·18 | 원문 대조(SYNTHESIS:119-120, :136) | 미결로 둔 항목이 본문·체크리스트에서는 이미 결론 나 있다. (a) 연번: 00 미결 2인데 00 지도 "공통 코어: 연번", 09 공통 체크리스트 "전진 전용, 연번, sha256"에는 조건이 없다. (b) OpenAPI 대조 P0를 공통 코어로 뒀지만 SYNTHESIS 분리안은 #12를 서비스형에 넣었다. (c) "malgn-go를 코어로 강제한다"는 SYNTHESIS §8-2에서 결정 필요 항목인데 00 미결 목록에 없다. (d) 00:13 제목은 "임의로 결론 내리지 않음"인데 미결 1·3은 표준의 선택(sqlc 기본·구조화 봉투)을 정해 버렸다. sqlc 기본은 대표의 sqlx 지향과도 반대다. (e) 02 §5 `(제안)` 크기 상한이 09:8에서는 필수 체크 항목이 됐다 | 미결 항목은 체크리스트에서 "(미결 N — 결정 전 임시값: …)"로 표시한다. 00 미결에 malgn-go 강제와 OpenAPI 적용 범위를 추가한다. 미결 1·3은 "임시 기본값 + 대표 결정 필요"로 문구를 바꾼다. 스킬 전환은 대표 결정 뒤에 한다 |
| M8 | 🟠 | 테스트 | 01:13, 00:47, 09:15 | 보고서·실물 대조(vpn admin이 `*sql.Tx`에 직접 SQL — malgn-vpn.md:15. vault `tx.go:18-19` 주석 규칙) | (a) "끼울 자리 밖에서 등록하거나 쓰는 것은 02의 import 경계 테스트가 실패시킨다"는 사실이 아니다. import 테스트는 관문 함수를 우회한 쓰기를 탐지할 수 없고, 보고서 어디에도 그런 장치가 없다. (b) "Tx 안 외부 호출 금지" 검사를 공통 체크리스트에 넣었지만, 검사기 R-TX-EXTERNAL은 malgn-go(PG) 전용이다. 장비형에는 검사기가 없다(vault는 주석 규칙) | (a) 문장을 "등록은 헬퍼 panic이 막는다. 쓰기 관문 우회는 현재 기계 강제가 없다(규율). 후보: `*sql.Tx`·`BeginTx` 호출 위치 소유 테스트(scan `dao_rule_test` 방식)"로 고친다. (b) 장비형 행에 "(규율 — 검사기 없음)"을 붙이거나 Tx 콜백 안의 `net/http`·`os/exec` 호출을 찾는 parser 테스트를 제안으로 둔다 |
| M9 | 🟠 | 테스트·백엔드 | 06-testing:4 | k-campus.md:44 "어댑터는 mock·fake", malgn-vpn.md:89 "mock WG", :62 "mock transport" | "목(sqlmock·gomock)을 쓰지 않는다. 8곳 모두 실DB"는 DB에 대해서만 참이다. 외부 경계(결제·WG·IdP)는 선례도 fake·mock을 쓴다. 문장 그대로면 AI가 결제 어댑터 테스트를 실제 제공자에 붙이거나 테스트를 포기한다 | "DB 목 금지(실DB). 외부 시스템 경계는 fake 허용, 단 계약 테스트 또는 녹화 응답으로 검증"으로 범위를 정한다. 선례: vpn 가짜 IdP(JWKS 서빙), kc `buildOpts` 교체 |
| M10 | 🟠 | 테스트 | 06:51-54, 08:28-30 | 문서 내부 대조(판정 주체 부재) | "병합은 그 메타가 HEAD와 일치할 때만 한다", "후속 커밋이 근거 파일을 건드리면 판정이 자동으로 무효가 된다"는 규칙인데, 누가 어떻게 판정하는지가 없다. 유일한 선례(wall `local-ci.py` 2,189줄)는 같은 문단에서 가져오지 말라고 한다. 원격 CI 0곳, 브랜치 보호 없음이라 AI가 지킬 수단이 없다 | 최소 판정 스크립트의 계약(입력: 메타 파일, 검사: commit==HEAD·dirty=false·gate sha256 일치, 출력: exit code)을 정하고 `make gate`가 마지막에 메타를 쓰고 `make verify-meta`가 병합 전에 읽게 한다. 그 전까지는 "(규율)"로 표시한다 |
| M11 | 🟠 | 보안 | 05-security 전체, 09 §1 | `grep -nE 'CSP\|HSTS\|nosniff\|frame\|MFA\|TOTP\|CORS\|idle\|absolute' go-ai-first/*.md` → 보안 관련 0건(03:60 DB 타임아웃만). 실물: CSP/HSTS가 malgn-go `middleware.go`·scan `server.go`·wall `router.go`에 4회 | 3곳 이상에 있는 보안 기본값이 05에 없다. ① 보안 헤더(CSP·HSTS·nosniff·frame-ancestors, `/api` no-store — go·scan·wall), ② 세션 idle/absolute 수명(go `config.go:36-37` 30m/12h), ③ 관리자 MFA(TOTP — wall·vault·cloud·kc·access 5곳), ④ CORS 정책(scan 미발행). 장비형 새 저장소는 프레임워크 기본값이 없으므로 이 문서만 따르면 클릭재킹·세션 영구화에 노출된다 | 05에 "브라우저·세션 기본값" 절을 추가하고 09 공통 체크리스트에 1줄 넣는다. 헤더 집합은 malgn-go 미들웨어를 정본으로 인용하고, 장비형은 같은 집합을 테스트로 단언한다 |
| M12 | 🟠 | 보안 | 07 §7, 09 §1 | `grep -nE '백업\|복구\|복원\|restore\|PITR' go-ai-first/*.md` → 마이그레이션 전 백업(장비형)·kc deploy 단계 언급뿐 | DB 백업 주기·보존·**복구 리허설** 규칙이 없고 "공백"으로도 표시되지 않았다. 서비스형은 PG 백업·PITR 언급이 0이다. 근거 보고서에도 없으므로 규칙화가 아니라 **공백 명시**가 필요하다(SYNTHESIS §7에도 빠져 있음) | 07에 "백업·복구(공백)" 절을 만들어 근거 없음을 밝히고, 최소 요구(정기 백업·복구 시험 1회/릴리스·RPO/RTO 선언)를 `(제안)`으로 둔다. 09 서비스형 체크리스트에 "백업·복구 절차와 복구 시험 결과" 항목을 넣는다 |
| M13 | 🟠 | 발산·테스트 | 09-roadmap:64-71 | 표의 "원천" 열 대조 | 스킬 분할안이 07 §1-2만 `domain-go-test-gates`에 넣었다. **07 §3~§7(멱등·재시도, 분산 속도제한, 헬스, 설정 검증, 배포·릴리스)은 어느 스킬에도 배정되지 않아** 스킬로 옮기면 사라진다 | `domain-go-ops`(또는 bootstrap 스킬)에 07 §3-7을 배정하고, 표에 "원천 ↔ 절" 대조 열을 둔다. 문서 절이 스킬에 빠짐없이 매핑되는지 대조 테스트를 둔다 |
| M14 | 🟠 | 테스트·발산 | 01:6, 08:51-56 vs 전 문서 | `grep -ohE '\[?[A-Z]+(-[A-Z0-9]+)+\]?' *.md` → 표준 자체 ID는 `ROUTE-PERM`·`ARCH-DB-OWNER` 2개, malgn-go 규칙 4개 | P1은 "금지 규칙마다 ID를 붙이고 문서와 검사기가 같은 ID를 쓴다", 08 §4는 "CLAUDE.md 규칙 ID = 검사기 ID"를 요구한다. 그런데 이 표준의 규칙 약 150개 중 ID가 붙은 것은 6개뿐이다. AI는 어떤 규칙에 검사기가 있고 어떤 것이 규율인지 판정할 수 없고, 08 §4 형식으로 CLAUDE.md를 만들 수도 없다 | 규칙마다 ID·강도(MUST/SHOULD/제안)·강제수단(검사기 ID 또는 "규율")을 붙인다. 구조 대안은 R1 |
| m1 | 🟡 | 백엔드 | 00:18, 04:34-35 | 보고서 대조: millescan.md:34, millevault.md:35, millewall.md:43 | 봉투 `{code,message,request_id,fields}`를 "vpn·scan 계열"이라 했지만 scan은 `reason_code`·`details`이고 `fields`가 없다. vault는 `request_id`가 error 밖에 있다. 정확히 맞는 곳은 vpn 하나다 | "vpn 형식 채택, scan·vault는 필드 이름 이행 필요"로 고친다 |
| m2 | 🟡 | 보안 | 04:5-6, 04:11-18 | vault `server.go:132-137` | vault는 `Auth`가 비면 panic하고 `Perm`이 비면 `PermSelf`로 기본값을 채운다. 예제처럼 Perm 빈 값 panic의 근거가 아니다 | 근거를 "인증 정책 필수(vault)·권한 필수(wall·access)"로 나눠 적는다 |
| m3 | 🟡 | 보안 | 03:28, 05:25 | vpn `service.go:~307-316` | 재인가 선례가 관리자 행이 없거나 **읽기 오류가 나면 `return nil`(통과)**한다. 주석으로 이유를 달았지만 그대로 복사하면 fail-open이다 | "재인가는 행 없음·오류 시 거부(P7). vpn의 통과 분기는 물리삭제 금지 트리거가 있다는 전제에서만 성립"을 덧붙인다 |
| m4 | 🟡 | 백엔드 | 03:78 | vpn `migrate.go:24` | "vpn·wall `ErrSchemaTooNew`" — vpn의 이름은 `ErrUnknownMigration`이다 | 개념명("DB가 더 새 버전")으로 적고 이름은 저장소별로 표기한다 |
| m5 | 🟡 | 백엔드 | 04:56, 02:83 | access `server.go:375-376` 주석 "수정 go1.27.4" | LimitReader 우회를 모범으로 들었지만 그 취약점은 1.27.4에서 수정됐고 표준은 툴체인 고정을 요구한다. wall은 `MaxBytesReader`를 쓴다 | "툴체인 ≥1.27.4 고정 + `MaxBytesReader`"를 기본으로 하고, 우회 주석 관행만 예시로 남긴다 |
| m6 | 🟡 | 보안·백엔드 | 01:35, 05:57-61 | wall `0008_retention.sql:4-6`, `0001_core_schema.sql:109-117` | (a) "wall은 365일이 3곳"을 위반 사례로 들었지만, wall은 단일 정본이 불가능한 이유를 적고 `TestAuditFloorMatchesTrigger`로 대조한다. P6의 "적으면 검사로 대조"를 지킨 사례다. (b) 감사 DELETE 거부 트리거와 보존 정리가 어떻게 공존하는지(wall은 하한 이전만 지우는 delete guard로 교체)가 없다 | (a) 위반 사례에서 빼고 준수 사례로 옮긴다. (b) "보존 정리는 하한보다 오래된 행만 허용하는 guard 트리거로 한다"를 추가한다 |
| m7 | 🟡 | 백엔드 | 01:34, 07:9 | scan `timeouts.go`·`safety/limits.go` 2파일, wall `events/limits.go` 도메인별 | "한계값은 limits.go 파일 하나"인데 선례는 파일이 둘이거나 도메인별이다 | "값마다 정본 1곳 + 대조 테스트"로 완화하거나 "패키지당 limits.go 1개"로 정한다 |
| m8 | 🟡 | 백엔드 | 07:7-8 | kc `limits.go:37`(LLM 90s) vs 07:7 요청 ctx 30s, 07:5 WriteTimeout 30~60s | 외부 호출 90s가 요청 데드라인 30s·WriteTimeout보다 길다. 타임아웃 계층 규칙이 없어 AI가 동기 LLM 엔드포인트를 만들면 항상 잘린다 | "외부 호출 타임아웃 < 요청 데드라인 < WriteTimeout. 넘는 작업은 워커·202 job"을 명시한다 |
| m9 | 🟡 | 테스트 | 06:45, 06:56-63 | k-campus.md:48 명령에 -race 없음 | 게이트 4단계 `-race` 근거에 kc가 들어 있으나 보고서에 근거가 없다. 06 §6 실기 증빙이 공통인지 장비형 전용인지 06과 00·09가 다르게 적었다 | kc를 근거에서 빼고, 06 §6에 적용 범위(장비형 필수, 서비스형 배포 스크립트는 staging 실행 결과)를 적는다 |
| m10 | 🟡 | 백엔드 | 02:83 | millewall.md:107 제외 목록 "`GOTOOLCHAIN=local` 홈 툴체인" | 원천 보고서가 장비 고유로 제외한 항목을 공통 근거로 들었다 | `toolchain` 지시어 + 저장소 고정 버전으로 근거를 바꾼다 |
| m11 | 🟡 | 백엔드 | 07:37 | scan `server.go:50` `/healthz` | `/livez` 근거에 scan을 넣었지만 scan은 `/healthz`다 | 근거를 go로 한정하거나 경로명 통일을 규칙으로 쓴다 |
| m12 | 🟡 | 보안 | 07 전체 | `grep -nE 'slog\|로그' 07*.md` → CLI stderr 1줄 | slog는 8곳 공통(SYNTHESIS:27)인데 로그 규칙(구조화 필드, request_id 생성·전파, 비밀·PII 마스킹, 감사 로그와 앱 로그 구분)이 없다 | 07에 "로그" 절을 추가한다. 비밀 누출 테스트(05 §5)와 연결한다 |
| m13 | 🟡 | 보안 | 03 §4 | 문서 내부 | 운영 DB 마이그레이션 안전(DDL `lock_timeout`, 대량 backfill 분할, 인덱스 `CONCURRENTLY`)이 없다. expand/contract만 `(제안)`으로 있다 | 서비스형 `(제안)`으로 3줄을 추가하고 근거 없음을 밝힌다 |
| m14 | 🟡 | 보안 | 05:66 | 문서 내부 | 계정 5회/15분 잠금은 공격자가 표적 계정을 잠그는 DoS가 된다. 트레이드오프가 적혀 있지 않다 | "계정 잠금은 지연 증가 방식 또는 IP+계정 조합 키"를 선택지로 적는다 |
| m15 | 🟡 | 발산 | 08:31-33 | reviewer 표준(`reviewer-persona-panel-standard` §5, 라운드별 보고서 파일) | "리뷰 보고서를 라운드마다 별도 파일로 쌓지 않는다(제안)"는 malgn-agent reviewer가 실제로 하는 방식과 충돌한다. 스킬로 옮기면 두 스킬이 반대로 지시한다 | 적용 범위를 "대상 Go 저장소 안"으로 한정하거나 reviewer 표준과 조율 메모를 남긴다(트레이드오프 T3) |
| m16 | 🟡 | 테스트 | 06:12 | malgn-vpn.md:89 (vpn 1곳) | "example.com과 RFC 5737만"은 근거 1곳인데 `(제안)` 표시 없이 규칙이 됐다 | `(제안)`을 붙이거나 근거를 보강한다 |
| m17 | 🟡 | 테스트 | 02:54, 08:36 | scan `helper_test.go:170` `.claude` SkipDir | 08 §3은 워크트리를 저장소 안 `.claude/worktrees/`에 두라고 하는데, 02 §4 예제 `goFiles(t,"./...")`에는 제외 규칙이 없다. 직접 WalkDir로 구현하면 워크트리 사본까지 검사한다(wall 사본 약 7,450개). 예제의 `owners[imp]`는 `*ast.ImportSpec`라 그대로는 컴파일되지 않는다 | 예제에 `.claude`·`.git`·`node_modules`·`testdata` 제외를 넣고, 의사코드라고 표시하거나 컴파일되는 코드로 바꾼다 |
| m18 | 🟡 | 발산 | 전 문서(커밋 해시·RV/T/M 번호·사설 저장소 경로) | claude-plugins `CLAUDE.md` 식별자 금지 규칙 | 09 §4가 "근거 인용을 줄인다"고만 적었다. 스킬 본문에 `28ec1be`·RV-492·`millewall auth.go:62` 같은 조회 불가 근거가 남으면 제품 본문 규칙 위반이다 | 09 §4에 "스킬 본문에는 해시·리뷰 번호·사설 경로를 넣지 않고 실패 양상을 현재형 문장으로 옮긴다"를 명시한다 |
| m19 | 🟡 | 테스트 | 01:31 vs 06:10 | 문서 내부 | 01 P5는 scan `noskip_test.go`를 강제 수단으로 들었고, 06은 "세부 미확인"이라 적었다 | 01에도 "(세부 미확인)"을 붙인다 |
| n1 | ⚪ | 백엔드 | 07:51 | 원문 | "9단계"라 했지만 나열은 8개다 | 개수를 맞춘다 |
| n2 | ⚪ | 발산 | 08:61 | 원문 | "이 저장소(claude-plugins)는 check-docs 방식"은 Go 표준과 무관하다 | 삭제 |
| n3 | ⚪ | 백엔드 | kc 인용 `routes.go:67` | `sed -n 63,72p` | 헬퍼 규칙 주석은 70-73이다 | 줄번호를 고친다 |
| n4 | ⚪ | 백엔드 | 07:3-5 | millevault.md:54 | "4종"이라 쓰고 필드는 5개(4 타임아웃 + MaxHeaderBytes)를 나열했다. 근거에 든 vault에는 IdleTimeout이 없다 | 제목을 "타임아웃 4종 + 헤더 상한"으로 하고 vault를 근거에서 뺀다 |

(Major 14 = M1~M14, Minor 19 = m1~m19, Nit 4 = n1~n4.)

## 기각된 지적
| 관점 | 지적 요지 | 처리 | 사유 |
|---|---|---|---|
| 보안 | 05 §1 CSRF: `CrossOriginProtection`이 비브라우저 요청을 통과시키므로 Critical | 기각 | 05:20에 "Bearer 경로는 따로 인증한다"는 보완 규칙이 이미 있다. 원문을 다시 읽어 확인했다 |
| 백엔드 | 03 §3 RLS가 schema 모드에서 동작하지 않아 cloud 테넌트 격리 구멍(🔴) | 강등 → M5에 병합 | cloud는 `search_path`+`SET LOCAL ROLE`로 격리하고 있다(millecloud.md:27). 구멍이 아니라 규칙 적용 범위의 오류다. 실제 격리 실패 재현 경로가 없다 |
| 테스트 | 워크트리가 저장소 안에 있으면 `go test ./...`가 사본까지 돈다(🟠) | 기각(일부는 m17로 남김) | Go 도구는 `.`으로 시작하는 디렉터리를 `./...`에서 제외한다. 직접 WalkDir를 쓰는 커스텀 검사만 해당하므로 m17로 좁혔다 |
| 발산 | 07 §7 fast 모드는 대표 메모리에서 온 것이라 표준에서 빼야 한다 | 기각 | 07:57에 "8개 보고서에는 근거가 없다"와 `(제안)`이 정직하게 표시돼 있다. 넣을지는 판단의 문제이지 결함이 아니다 |
| 보안 | access fix 97건을 "매 라운드 보안 Major"의 근거로 쓰는 것은 과장(🟠) | 강등 → 생략(⚪ 수준) | 08:23의 수치 자체는 보고서(milleaccess.md:36)와 일치한다. 근거로서 약하다는 것은 서술 문제라 별도 항목으로 올리지 않았다 |

## 페르소나별 관점
### Go 시니어 백엔드 표준 현실주의자 — 판정: 🟠 Amber
- 가장 큰 위험은 **복사될 코드 두 개**다. M1(`malgn.Tx` 시그니처)과 M2(pgx 소유 규칙)는 AI가 그대로 옮길 첫 코드이고, 둘 다 선례 실물과 맞지 않는다. M2는 kc 80개·cloud 19개 파일을 실패시킨다.
- 서비스형/장비형 2분류로는 부족하다. 서비스형 안에서 single·schema·multi가 갈리고(M5), 장비형 안에서 마이그레이션 적용 주체가 갈린다(M4).
- 선례 표기 정확도는 높다(30건 중 22건 일치). 다만 "선례가 그 규칙을 지키는가"까지는 검증하지 않았다(M6 kc).

### Go 웹 보안 기본값 감사관 — 판정: 🟠 Amber
- 적힌 규칙(공개 경로 정확 집합, 등록 panic, IDOR 매트릭스, SSRF dial 재검사, AAD 결합, 프록시 헤더, 감사 같은 tx)은 정확하고 근거도 맞다.
- 빠진 것이 문제다. 보안 헤더·세션 수명·관리자 MFA·CORS(M11), 백업·복구(M12), 로그 위생(m12), 운영 DDL 안전(m13)이 없다. 장비형은 프레임워크가 없으므로 이 누락이 그대로 결함이 된다.
- 선례 복사 위험: vpn 재인가의 fail-open 분기(m3), vault 정책 의미(m2).

### Go 테스트·게이트 엔지니어 — 판정: 🟠 Amber
- "강제:"로 적힌 수단 중 실재하지 않는 것이 있다(M8). 대표 사례의 구현 방식이 틀렸다(M3). 판정 주체가 없는 병합 규칙이 있다(M10).
- 목 금지 범위가 넓다(M9). 규칙 ID가 6개뿐이라 P1·08 §4를 표준 스스로 지키지 못한다(M14).
- 자기시험(P4)·skip 0(P5)·구조 커버리지(06 §7) 방향은 좋다. 수치 커버리지 임계를 근거 없이 두지 않은 판단도 맞다.

### 표준을 처음 받는 AI 에이전트(발산형) — 판정: 🔵 (RAG 미적용)
- "새 장비형 저장소" 시뮬레이션에서 막힌 지점: 마이그레이션을 serve에서 적용하는지(M4), OpenAPI가 장비형에도 P0인지(M7b), 크기 상한이 필수인지(M7e), Tx 외부 호출 검사를 무엇으로 만드는지(M8b).
- "schema 모드 서비스" 시뮬레이션에서 막힌 지점: RLS·R-SQL-TENANT가 해당하는지(M5), `malgn.Tx` 예제가 컴파일되지 않음(M1).
- 구조 제언은 아래 Rethink 4건이다.

## 구조적 제언 (Rethink) — 발산형 페르소나 🔵
| # | 현재 구조 | 제안 구조 | 왜 더 나은가 | 예상 비용/리스크 |
|---|---|---|---|---|
| R1 | 서사형 문서 10개. 규칙·근거·제안이 문장 안에 섞여 있고 ID가 거의 없다 | **규칙 레지스트리 1개**(표: ID / 규칙 한 줄 / 적용 프로필 / 강도 MUST·SHOULD·제안 / 강제수단 = 검사기 ID 또는 규율 / 근거 링크)를 정본으로 둔다. 01~08은 "이유" 문서로 내린다. 스킬 본문과 저장소 CLAUDE.md는 레지스트리에서 필터링해 만든다. "MUST인데 검사기도 규율 표시도 없는 행"은 0이어야 한다는 대조 테스트를 둔다 | P1·08 §4를 표준 스스로 지키게 되고(M14 해소), 미결 항목의 암묵적 결론(M7)이 강도 열에서 바로 보인다. AI는 "내 프로필의 MUST" 목록만 받는다 | 문서 재편 중간 비용. 근거: 현재 규칙 약 150개 수동 분류 필요(미확인 추정치) |
| R2 | 09 §1 체크리스트 17항목을 저장소마다 AI가 손으로 구현한다 | **실행 가능한 뼈대**로 준다. 서비스형은 `malgn new`가 라우트 헬퍼·매트릭스 틀·스펙 대조 테스트·`make gate`·결과 메타까지 생성한다(이미 생성물 build·vet·check·sqlc diff를 테스트하는 구조가 있다, malgn-go.md:63). 장비형은 "공통 lib 없음" 결정을 유지하되 **복사용 템플릿 저장소**(arch_test·route guard·마이그레이션 러너·gate.sh·자기시험 포함)를 둔다 | 같은 장치를 저장소마다 다르게 구현해 다음 리뷰에서 Major가 나는 패턴(05:3의 전제)을 구조로 막는다. 문서 체크리스트는 "뼈대가 이미 해 준 것 / 남은 것"으로 줄어든다 | 템플릿 유지 비용. lib가 아니므로 소비자 결합은 없다. 템플릿 drift 검사가 필요하다(access milledesign 사본 drift 검사가 선례) |
| R3 | 서비스형/장비형 2축뿐이다 | **적용 프로필 2축**: 형태(서비스-single / 서비스-schema / 서비스-multi / 장비) × 등급(최소 / 표준 / 규제). 최소 = gate·등록 panic·Tx 관문·실DB·에러 봉투. 규제 = 감사 해시 체인·x86 실기 증빙·deps 허용 목록·심볼 검사 | M5·M4가 축 부재에서 나왔다. 소규모 사내 도구에 17항목 + OpenAPI 양방향 + 감사 트리거를 강제하는 과잉(필수 5번)을 피한다 | 규칙마다 프로필 태깅 필요(R1과 함께 하면 추가 비용이 작다) |
| R4 | 09 §4 분할: 문서 단위로 스킬 5개를 묶는다 | **AI 작업 트리거 단위**로 묶는다: "새 저장소" / "라우트·핸들러 추가" / "스키마·마이그레이션 변경" / "배포·운영 변경" / "리뷰·게이트". 각 스킬은 R1 레지스트리의 해당 행만 담는다. 문서 절 ↔ 스킬 매핑 대조를 둔다 | 07 §3-7 누락(M13) 같은 매핑 구멍이 구조적으로 생기지 않는다. 트리거와 본문이 1:1이라 로드 판단이 쉽다 | 변경 동결 기간에는 신규 스킬 신설이 백로그 대상이다(09:76) |

## 트레이드오프 (페르소나 간 충돌)
- **T1 보안 감사관(공통 P0 확대: deps 허용 목록·감사 트리거·OpenAPI 양방향) vs AI 에이전트·백엔드(소규모 저장소 과잉).** 권고: R3 등급 프로필로 나눈다. 보안 헤더·세션 수명·등록 panic·IDOR는 "최소"에 넣고, 감사 해시 체인·심볼 검사·x86 증빙은 "규제"에 둔다.
- **T2 테스트 엔지니어(목 전면 금지, 실행 보장) vs 백엔드(외부 어댑터 fake 필요).** 권고: M9대로 "DB 목 금지, 외부 경계 fake + 계약 테스트".
- **T3 08 §2(라운드별 보고서 파일 금지 제안) vs malgn-agent reviewer 표준(라운드별 보고서 파일).** 권고: 대상 Go 저장소 안에서는 결과 메타·회귀 테스트를 정본으로 하고, 리뷰 보고서는 저장소 밖(또는 한 파일 갱신)에 둔다는 범위 한정을 명시한다. reviewer 스킬과의 조율은 PM이 결정한다.
- **T4 아키텍처 엄격성(드라이버 import 전면 금지) vs sqlc+pgx 실무(pgtype·ErrNoRows 필요).** 권고: M2대로 "연결·풀 생성 API만 소유 제한".

## 잘 된 점
- **정직한 근거 표기**: 00:9에서 "코드를 다시 열지 않았다"고 밝혔고, `(제안)`·`미확인`·"근거 1곳 → 규율 수준"(04:62) 구분이 대부분 지켜졌다. 07 §7 fast 모드는 "근거 없음"을 스스로 적었다.
- **인용 정확도**: 표본 30건 중 22건이 줄 단위까지 일치했다(28ec1be, RV-492, dbpool, Guarded, wall Guard.Handle, 0008 CHECK, kc applyEvent·limits, scan verifyRole·timeouts, secretbox AAD 등).
- **장비형 SQLite 규칙의 범위**: 쓰기 1연결 IMMEDIATE·pragma 되읽기·파일 권한 거부를 장비형에만 두고 서비스형으로 새지 않게 했다. malgn-go의 PG 전제도 장비형에 끌어오지 않았다.
- **"패닉은 누락, 매트릭스는 판정 오류"**(05:24)처럼 장치 둘의 역할 분담을 설명한 문장은 AI가 둘 다 넣어야 하는 이유를 정확히 준다.
- **수치 임계를 근거 없이 두지 않음**: 커버리지(06 §7)·크기 상한(02 §5)을 `(제안)`으로 둔 판단.
- **malgn-go 선결 3개**(09 §3)는 실물과 일치한다(server.go 타임아웃 2종만 있음 확인).

## 평가기준 충족 현황
| 기준 | 관점 | 중요도 | 충족 | 비고 |
|---|---|---|---|---|
| 코드 예제가 인용 API와 일치 | 백엔드 | 필수 | ✗ | M1 |
| 선례가 규칙을 충족 | 백엔드 | 필수 | ✗ | M2·M4·M6 |
| 서비스형/장비형 전제 분리 | 백엔드 | 필수 | △ | 대체로 지킴. 하위 모드 축 부재(M5), m10 |
| 인용 `파일:줄` 정확(표본 ≥12) | 전원 | 필수 | △ | 30건 중 22 일치, 불일치 4건 Major 반영 |
| 규칙 ↔ 근거 사실 일치, 제안 구분 | 테스트·발산 | 필수 | △ | M8·M9, m16·m19 |
| 미결의 암묵적 결론 없음 | 발산 | 필수 | ✗ | M7 |
| 3곳 이상 보안 기본값 포함 | 보안 | 필수 | ✗ | M11 |
| 백업·복구·마이그레이션 안전 명시 | 보안 | 필수 | ✗ | M12·m13 |
| MUST마다 강제수단 또는 규율 표시 | 테스트 | 필수 | ✗ | M10·M14 |
| 스킬 분할이 원천을 빠짐없이 덮음 | 발산 | 권장 | ✗ | M13 |
| 집계 | — | — | — | Critical 0 · Major 14 · Minor 19 · Nit 4 · Rethink 4 |

## 생략·한계
- `go test`·`make gate` 등 **실행은 하지 않았다**(읽기 전용 지시, 실DB·Podman 필요). 테스트 통과 여부는 미확인이다.
- 8개 저장소 보고서 중 실물 대조는 30건 표본뿐이다. 나머지 인용은 보고서와 문서 사이 대조만 했다.
- millescan·k-campus 워크트리 사본은 대조에서 제외했다(scan grep 결과에 사본 없음 확인).
- 화면 리뷰 대상이 아니라 스크린샷은 없다.
- 실행 액션: 대상 저장소 수정·커밋·push **0건**. 이 보고서·페르소나 4개·INDEX.md 4행 추가만 했다(claude-plugins 저장소에도 커밋하지 않았다).

## PM에게 권고
1. **스킬 전환 보류** — Major 14건 해소 전에는 옮기지 않는다. 특히 M1·M2(복사될 코드)·M4·M5(적용 범위 오류)가 먼저다.
2. **대표 결정 필요 항목을 분리해 올린다**: 미결 1(sqlx vs sqlc), malgn-go 강제(M7c), OpenAPI 장비형 적용 범위(M7b), 마이그레이션 연번(M7a), 장비형 마이그레이션 적용 주체(M4 a/b).
3. **원천 보고서도 정정한다**: millescan.md:16(go/parser → regex), millewall.md:87·SYNTHESIS:121(장비형 자동 적용), 00:41 kc 분류. 문서만 고치면 다음 라운드에 같은 오류가 다시 들어온다(이 저장소 변경이력 원칙).
4. **보안 보강(M11·M12)**은 근거가 있는 것(헤더·세션·MFA)은 규칙으로, 근거가 없는 것(백업·복구)은 공백+`(제안)`으로 넣는다.
5. Rethink R1(규칙 레지스트리)을 채택하면 M7·M13·M14를 한 번에 해소할 수 있다. R2·R4는 변경 동결 기간에는 백로그로 둔다.
6. 수정본은 동일 target_id `go-ai-first-docs-20261127`로 재검토를 위임한다(재검토 3요소: target_id·이 보고서 경로·리스크 범주).
