# Go 저장소 조사 — malgn-vpn

> 읽기 전용 조사(2026-11-27, HEAD `9c06ec1`). 근거는 `파일:줄` 또는 명령 출력이고, 확인하지 못한 것은 "미확인"으로 적었다.

## 1. 개요
- 규모: go 파일 407개(`_test.go` 194개), `func Test` 881개·Fuzz 11개·Benchmark 6개, 커밋 102개(11-18~11-23, 6일).
- 용도: WireGuard 사용자만 고객 LMS 관리자 경로에 접근시키는 HTTPS 게이트웨이. SNI L4 프록시와 ACL 판정으로 동작한다(`CLAUDE.md:22`).
- 배포: 단일 서버 장비형이다(systemd, amd64 기본·arm64 지원).
- DB: SQLite(modernc, WAL), 단일 테넌트.
- 프런트: Nuxt 4 CSR(`web/`). Go 바이너리에 임베드된다.

## 2. 디렉터리·계층 구조
- `cmd/{malgn-vpn,wg-helper,sni-proxy}`는 권한별로 나눈 바이너리 3개다(`CLAUDE.md:30`). `internal/` 아래 패키지는 33개다.
- 계층: `api`(인증·역할·CSRF·JSON) → `admin`(규칙·트랜잭션·감사)(`internal/api/server.go:1-2`, `internal/admin/service.go:1-2`).
  - DAO 계층은 없다. `admin`이 `*sql.Tx`에 SQL을 직접 쓴다(`devices.go:559`).
  - `admin` 한 패키지가 57파일·비테스트 20,723줄이다. `api`는 2,657줄, `storage/sqlite`는 421줄이다.
- 경계는 depguard로 강제한다(`.golangci.yml`).
  - helper와 proxy에서는 `os/exec`·storage·api·geoip import를 금지한다.
  - MMDB 라이브러리는 geoip 패키지에서만 쓸 수 있다.
  - 죽은 규칙이 있다. `exec-only-proxy`·`authz-no-db-write`가 존재하지 않는 `internal/proxy`·`internal/authz`를 가리키고, `build-tags: caddy`는 A안의 흔적이다.

## 3. 핵심 스택 (`go.mod`)
- Go 1.27.4. 라우터는 표준 `net/http` ServeMux다(`server.go:79-87`).
- DB는 `database/sql`과 `modernc.org/sqlite v1.62.0` 조합이다. sqlx·sqlc·ORM은 없다.
- 마이그레이션 러너는 자체 구현이다(`storage/sqlite/migrate.go`). 로깅은 `slog` JSON이다(`cmd/malgn-vpn/main.go:176`).
- 검증 라이브러리 없이 손으로 검증한다. JWT도 자체 RS256+JWKS 구현이다(`internal/auth/jwt.go:128-201`).

## 4. DB 접근 패턴
- 쓰기 핸들과 읽기 핸들을 나눈다(`sqlite.go:22-27,64-84`).
  - 쓰기: 1커넥션, `_txlock=immediate`.
  - 읽기: `query_only(1)`, 4커넥션.
  - DSN에 공통으로 `foreign_keys`·`busy_timeout(5000)`·`secure_delete(ON)`을 건다.
- 모든 변경은 `Service.mutate` 하나를 거친다(`service.go:251-310`). 순서는 다음과 같다.
  1. BEGIN IMMEDIATE.
  2. tx 안에서 행위자 재인가(`:314`).
  3. fn(tx) 실행.
  4. 같은 tx에 감사 기록.
  5. Commit.
  6. 분리된 ctx(10s)로 ACL 스냅샷을 재빌드한다. 실패하면 invalidate해 Fail Closed로 막는다(`:221-238`).
  - 비즈니스 거부는 별도 감사 행으로 남긴다.
- BUSY는 지수 백오프로 3회 재시도한다(`:350-372`). DB 에러는 문자열 `Contains`로 매핑한다(`errors.go:81-93`).
- 쿼리는 모두 `?` 바인딩이다. 페이징은 키셋 커서(`id < ?` + `LIMIT lim+1`, `devices.go:131-138`)다. N+1을 고친 이력이 있다(커밋 `5470879`).
- 마이그레이션 규칙
  - forward-only이고 체크섬을 쓴다. 드리프트가 있거나 DB가 바이너리를 앞서면 기동을 거부한다(`migrate.go:20-28`).
  - 번호가 1부터 연속인지 검사한다(`:68-72`). 파일마다 단일 tx로 적용하고 끝나면 `foreign_key_check`를 돈다.
  - 테이블을 재구성할 때는 첫 줄 지시어 `-- malgn:migrate foreign_keys=off`를 쓴다(`0016...sql:1`).
  - 파일 16개 가운데 9개에 전용 시험이 있다. 롤백 스크립트는 없다.
- 감사 로그 append-only를 트리거로 강제한다(`migrations/0001_init.sql:278-286`).
- 멀티테넌시: 단일 테넌트라 tenant 필터가 없다.

## 5. API·에러·검증
- 라우트는 선언형 표 하나에 모은다(`internal/api/routes.go`). 줄마다 최소 역할이 붙고, 핸들러 안에서 역할을 재분기하지 않는다(`:9-11`).
- 디스패치 순서: 405 → 역할 → CSRF(메서드로 자동 판정) → 쿼리 검사 → 핸들러(`server.go:121-171`). 쿼리 검사는 세미콜론·중복 키를 400으로 거부한다.
- 본문 디코딩은 엄격하다. 크기 상한을 두고, 알 수 없는 필드와 다중 JSON 값을 거부한다(`respond.go` `decode`).
- 에러 체계
  - `admin.Error{Kind,Code,Fields,Details,RetryAfter}`의 Kind를 HTTP 상태로 매핑한다.
  - 봉투 형식은 `{"error":{code,message,request_id,fields,details}}`다.
  - 내부 에러는 500 `internal_error`로만 내보낸다(`respond.go:47-80`).
- 코드 생성(OpenAPI)은 없다. 명세는 `docs/architecture/API.md` 문서뿐이다.
- 프런트 계약
  - TS 타입은 `web/app/types/api.ts`에 손으로 쓴다.
  - Go↔TS 자동 동기화 장치는 미확인이다(찾지 못함). Go 계약 시험(`m2a_contract_test.go`)과 web vitest, mock transport로 보완한다.

## 6. 인증·권한·보안
- 인증은 Cloudflare Access JWT 헤더 하나다(`authenticator.go:15`).
  - 검증 항목: RS256 고정, kid, iss 일치, aud, exp/iat, 수명 상한(`jwt.go:142-192`).
  - 예외 경로는 0이다. SPA 정적 파일도 인증 뒤에 둔다(`server.go:88`).
- 개발용 가짜 IdP는 빌드 태그 `devauth`로 분리한다. `scripts/check-no-devauth.sh`가 산출물 심볼을 검사하고, devauth 빌드에서 심볼이 보이는지도 확인해 검사가 헛돌지 않게 한다(`:22-30`). 이 검사 때문에 `-s` 스트립을 금지한다(`Makefile`).
- 권한 판정
  - 라우트 표가 1차로 판정하고, 요청 내용에 따른 상승은 서비스 계층이 판정한다.
  - 거부는 감사로 남기되 같은 거부는 묶어 기록한다(`server.go:173-193`).
- 시험: `TestRoutesHaveRoles`(`rbac_test.go:58`)가 역할·스펙 누락을 잡고, `TestRBACMatrix`(`:120-168`)가 전 라우트 × 3역할을 돌며 거부 시 DB 불변과 감사 기록을 단언한다.
- 시크릿
  - SES 자격증명은 systemd `LoadCredential`로 넘긴다. `/proc` environ 노출을 없애려는 조치다(`deploy/systemd/malgn-vpn.service:22`).
  - 클라이언트 개인키는 서버에 저장하지 않는다(`CLAUDE.md:33`).
- 감사 후속 조치를 시험 파일로 고정했다(`internal/api/p1audit_test.go`, `p2audit_test.go`, `p4audit_test.go`).

## 7. 테스트
- 시험 종류(집계 기준: `go:build` 태그)

  | 종류 | 수량 | 위치·조건 |
  |---|---|---|
  | 기본 단위·통합 | 다수 | 기본 태그 |
  | Linux 커널 실기 | 15파일 | `tests/integration`, 태그 `linux && linuxwg` |
  | bench | 10파일 | `tests/bench` |
  | qa | 6파일 | `tests/qa` |
  | security | 2파일 | `tests/security` |

- 실DB를 쓴다. `internal/apitest`가 임시 SQLite, mock WG, httptest로 JWKS를 서빙하는 가짜 IdP를 묶어 제공한다. 시험 값은 example.com과 RFC 5737 대역만 쓴다.
- `t.Parallel` 사용은 0건이다.
- 실행 명령
  - `go test -race -count=1 -timeout 30m ./...`
  - `make linuxwg-x86`: 공용 x86 호스트에서 실행
- 게이트는 `make gate` 하나다. web-embed → build → vet → test → webgate → lint → cross → 정합 검사 7종 → govulncheck 순이다.
- CI는 없다(`.github` 없음).
- 커버리지 기준과 실행 시간은 미확인이다.

## 8. 안정성·운영
- graceful shutdown: 바이너리 3개 모두 `signal.NotifyContext(SIGTERM)`을 쓰고 `Shutdown(shutdownCtx)`을 호출한다(`main.go:177,358-360`).
- 타임아웃
  - 관리 HTTP 서버: ReadHeader 5s, Read 30s, Write 60s, Idle 60s, MaxHeader 64KiB(`main.go:311-312`).
  - 요청 ctx: `server.go:239`.
  - unix 소켓 서버: `unixsock/server.go:81-84`.
- 상수의 정본은 `internal/config/limits.go`다.
- 멱등·재조정
  - 원스텝 등록은 `request_id`로 멱등을 보장한다.
  - WG 반영 실패는 `wg_apply_state=failed`로 남겨 재조정기가 재시도한다. 차단은 커밋 시점에 확정된다(`service.go:4-10`).
- 헬스: 관리 리스너에는 헬스 엔드포인트가 없다(`server.go:3`). 대신 watchdog 유닛과 `/system/status`가 있다.
- 배포·설정
  - 배포는 `deploy/prod/00~99` 셸 스크립트와 `99-verify`·`90-rollback`으로 한다.
  - 릴리스: `-dirty` 빌드를 거부하고, SHA256SUMS 다이제스트를 대역 외로 전달한다.
  - 설정은 서버 로컬 `/etc/malgn-vpn/*`에 둔다. `check-env-docs.sh`가 코드↔env↔문서 정합을 검사한다.

## 9. AI 개발 적합성 관찰
- 문서 구조
  - CLAUDE.md는 32줄·3.9KB, STATUS.md는 2.1KB(3KB 상한 준수)다.
  - `docs/README.md`가 지도 역할을 한다. ADR 46개, 리뷰 보고서 11개, 페르소나 12개가 있다.
- AI가 쉽게 일한 지점
  - 라우트 표 한 곳과 `mutate` 한 곳이라 새 기능을 끼울 자리가 고정돼 있다.
  - 함수 주석이 ADR·§ 번호로 근거를 가리킨다.
  - 6일·102커밋(fix 29, review 16) 만에 rc4.2에 도달했다.
- AI가 반복해서 틀린 지점
  - rc4.2 sni.sock 리뷰는 r1~r4까지 돌았다. r1에서 배포 검증 스크립트에 "결정적으로 FAIL하는 단언 3건"이 나왔고(`ss` 출력 순서 가정, `RemoveOnStop` 의미 오해, 보조 그룹 누락), 원인은 x86 실기 미실행 공백이었다(`docs/reviewer/review-2026-11-23-rc4.2-sni-socket-activation.md` M1~M4).
  - ADR "실패 0" 대 코드 5% 허용의 문서-코드 드리프트도 있었다(같은 문서 m3).
  - 셸·systemd처럼 로컬에서 재현되지 않는 영역에서 claimed와 verified의 차이가 반복된다.
- 기계적 강제 장치
  - depguard 권한 분리, RBAC 표·매트릭스 시험.
  - devauth 심볼 검사(자기검증 포함), 마이그레이션 체크섬·연속성 검사, 감사 트리거.
  - `check-doc-refs.sh --self-test`, `check-terms.sh`(화면 용어), `check-no-binaries.sh`.

## 10. 특이점·표준 후보·제외할 것
**표준 후보**
1. 라우트 표에 역할을 필수로 두고, 전 라우트 × 역할 매트릭스 시험(거부 시 DB 불변 단언)을 짝으로 둔다(`routes.go`, `rbac_test.go:120`).
2. 단일 `mutate` 관문. 변경과 감사를 같은 tx에 커밋하고, tx 안에서 행위자를 재인가하고, 거부도 감사한다(`service.go:251`).
3. 에러 봉투. Kind→HTTP 매핑, 안정된 `code`, 필드 오류 배열, request_id를 두고 내부 상세는 숨긴다.
4. 엄격 디코딩. 알 수 없는 필드와 중복 쿼리 키를 거부하고 크기 상한을 둔다.
5. forward-only + 체크섬 + 연속 번호 마이그레이션 러너. 드리프트가 있으면 기동을 거부하고, 마이그레이션별 시험을 둔다.
6. SQLite 쓰기 1커넥션 IMMEDIATE / 읽기 query_only 분리, BUSY 백오프.
7. 개발 전용 인증을 빌드 태그로 분리하고 산출물 심볼을 검사한다. 검사가 헛돌지 않는지도 확인한다.
8. depguard로 패키지 경계를 강제한다.
9. `make gate` 단일 진입점에 문서·env 정합 검사를 포함한다.
10. `apitest` 하네스: 실 SQLite + JWKS를 서빙하는 가짜 IdP.

**보완이 필요한 점**
- 서비스 패키지가 2만 줄이고 DAO가 없어 결합도가 크다.
- 에러 매핑이 문자열 `Contains`에 의존한다.
- TS 타입을 수기로 작성하고 동기화 장치가 없다. 표준에서는 OpenAPI 생성이나 계약 시험이 필요하다.
- CI가 없다. 표준에서는 CI 게이트가 필수다.
- 죽은 depguard 규칙이 남아 있다. 리팩터 뒤 린트 설정이 드리프트한 사례다.

**표준에서 제외할 것**(이 저장소 고유 사정)
- 바이너리 3개 권한 분리와 wgctrl/nftables. 네트워크 장비 고유 요건이다.
- 단일 테넌트·SQLite 전제. Postgres·멀티테넌트 웹 표준에 그대로 옮기지 않는다.
- Cloudflare Access 단일 인증과 자체 RS256 검증기.
- GeoIP 입구 방어, `.conf` 메일 발송, A안 제거 이력.
- 셸 번호 스크립트 배포와 공용 x86 실기 게이트.
