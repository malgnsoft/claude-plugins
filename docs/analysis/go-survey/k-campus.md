# Go 저장소 조사 — k-campus

> 읽기 전용 조사(2026-11-27, main `22b8ae8`). 코드 실행은 하지 않음 — `go test` 실행 시간·통과 여부는 미확인.

## 1. 개요
- 규모: 저장소 본체 Go 파일 **373개**(`server/` 밖 0). 요청서의 "1,819"는 `.claude/worktrees/` 4개 워크트리 사본 1,446개가 포함된 값. `_test.go` 117개, `func Test` 800개. 커밋 472(2026-11-19~11-27, 9일).
- 용도: 해외 학습자용 한국어 LMS+반복훈련(B2C). 배포: 단일 VM 서비스(systemd `kcampus-serve/worker.service`, `server/deploy/`), 앞단 Cloudflare.
- DB: PostgreSQL(pgx/v5 + sqlc). 프런트: Nuxt 4 `web/`(학습자)·`admin/`(관리자, Vue 파일 합 151), 별도 정적 배포. `ops-mcp/`(TS)는 운영용 MCP.

## 2. 디렉터리·계층 구조
- `server/`: `main.go`·`routes*.go`·`cli*.go`(package main) / `internal/` 28개 도메인 패키지(adapters 54파일, exam 47, authoring 25, httpkit 19, identity 18 …) / `db/`(sqlc 생성물 + `db/queries/*.sql`) / `migrations/` 33파일 / `contract/`(OpenAPI+생성 타입) / `seeds/`·`deploy/`.
- 계층: `handlers.go`(요청·응답만) → `service.go`(규칙) → `db.Queries`(sqlc). 근거 `internal/checkout/service.go:3` "money-moving rules are all in this file; handlers.go only reads requests and writes responses". 별도 repository 계층 없음 — 서비스가 sqlc를 직접 호출.
- 조립: `routes.go:157-233` `newRouter`가 모든 Service를 생성(DI 컨테이너 없음, 구조체 필드 주입). 외부 의존은 `buildOpts`(routes.go:126-155)로 테스트가 교체.
- 경계 장치: 패키지 의존 린트 없음(미발견). 대신 **라우트 등록은 헬퍼(public/learner/admin/adminAuth/adminOpen/adminOps)로만** 하고 표 `entries`에 기록(routes.go:67-70) → `routes_test.go:161 TestRoutesMatchOpenAPI`가 스펙과 대조.

## 3. 핵심 스택·라이브러리 (`server/go.mod`)
- go 1.27(toolchain 1.27.4), 사내 프레임워크 `hopegiver/malgn-go`(single 모드, 의사버전 `e88a1b9`).
- 라우터: 표준 `net/http.ServeMux`(호스트 패턴) + 프레임워크 `malgn.App`. DB: `pgx/v5` + **sqlc**(`sqlc.yaml`, uuid·jsonb 오버라이드). 마이그레이션: 프레임워크 러너(앱 시작 시 `*.up.sql` 자동 적용, `main.go:39` embed).
- 계약: `kin-openapi`(요청 검증) + `oapi-codegen`(go tool로 타입 생성, `contract/generate.go:6`), 프런트는 `openapi-typescript`+`openapi-fetch`(web/package.json:14,19).
- 인증: 프레임워크 세션·argon2id·CSRF(Fetch Metadata), `go-oidc`·`x/oauth2`(소셜), `go-jose`(Cloudflare Access JWT). 로깅 `log/slog`. 설정: `config/server.json`(프레임워크 strict) + `KC_*` 환경변수(`internal/appconfig`).

## 4. DB 접근 패턴
- 쿼리: 전부 sqlc 정적 SQL(`db/queries/*.sql` 29개 영역). 동적 SQL 문자열 조립 미발견.
- 트랜잭션: `malgn.Tx(ctx, fn)`만 사용, 규칙 "Tx 안에서 외부 HTTP 금지"(server/CLAUDE.md, 프레임워크 체크 `R-TX-EXTERNAL`). 실례: 결제 제공자 호출은 Tx 밖(checkout/service.go:292-301), 결과 반영은 별도 짧은 UPDATE.
- 동시성: 사용자 단위 `pg_advisory_xact_lock`(queries/checkout.sql:44), 주문 행 `FOR UPDATE`(:73), 워커 claim `FOR UPDATE SKIP LOCKED`(push.sql:166, exam_authoring.sql:210 등) + 리스(`next_attempt_at = @lease_until`, push.sql:230).
- 컨텍스트: 외부 호출마다 상수 타임아웃(`httpkit/limits.go` — LLM 90s:37, TTS 20s:53, 결제 10s:405 등)으로 `context.WithTimeout`.
- 마이그레이션: 전진 전용 실행(러너는 `.up.sql`만 embed). `.down.sql`은 0012부터 존재하나 러너 미사용 — 왕복 검증 스크립트용(`scripts/qa-gifts-migration-roundtrip.sh`). 번호 공백 0023~0029 허용(`docs/guides/checkout-dev-db.md:7`, 병렬 브랜치 충돌 회피로 추정 — 근거 문서 미확인). `schema_test.go:49,132,169` 신규 스키마·2회 적용 무해·시드 2회 무해 테스트.
- 쿼리 파일 단위(GO-QRY-01·02·04·07 근거): `db/queries/` 28파일은 테이블이 아니라 업무 도메인 단위이고, 쿼리 이름 접두어(`AccessGetProduct`)와 `internal/` 패키지 이름이 같다(모듈 단위 선례 1곳). `access.sql` 하나가 entitlements·products·courses·users·product_courses를 다룬다.
  - 쓰기 겹침(정규식 근사 — 주석, `FOR [NO KEY] UPDATE [SKIP LOCKED]`, `DO UPDATE SET` 제거 후 `INSERT INTO|UPDATE|DELETE FROM <식별자>`): 쓰기 대상 테이블 66개 중 20개를 2개 이상 파일이 쓴다. 그중 `account.sql`(탈퇴 등 계정 횡단)과 다른 파일의 겹침은 집계 방식에 따라 11~13개, 나머지는 exam_authoring↔exam_engine, authoring↔review, admin↔operator.
  - 다중 테이블 쓰기 문장(같은 정규식, `-- name:` 단위): kc 쿼리 638개 중 0개(쓰기 CTE 0). 대조로 millecloud `api/db/queries` 116개 중 3개(쓰기 CTE 4개).
  - cascade FK(마이그레이션 33파일, up 24 기준): 테이블 73개 중 41개가 cascade FK를 가진다. 정확히 하나만 가진 것 36개, 그중 21개가 `users`의 자식이다. 둘 이상은 5개(lesson_progress·course_completions·drill_attempts·review_queue·subtitle_cues). cascade가 탈퇴 정리 수단이라 "부모의 일부" 판정 기준이 될 수 없다는 근거다(GO-QRY-02). 복합 FK(`subtitle_cues`의 `(lesson_id, lang)`)는 단순 정규식이 놓치므로 집계 때 따로 확인한다.
- 경로·패키지 대응(GO-ST-17~19 근거, `contract/openapi.yaml` 경로 키 정규식 근사): 경로 213개, 형태는 `/api/v1/<대상>/<자원>`(대상 세그먼트 admin 125·me 39·auth 10 등). 대상을 걷어낸 자원 종류는 49~57개(어떤 세그먼트를 '대상'으로 볼지 휴리스틱에 따라 다름). `internal/` 패키지 28개 중 자원명과 같은 이름은 8개(exam·gifts·ops·placement·push·settings·support·waitlist). 인프라 패키지(adapters·lib·httpkit·appconfig·worker)가 업무 패키지와 같은 폴더에 있다. `server/` 루트 package main 파일은 74개(통합 테스트·CLI·개발용 혼재, GO-ST-04 사례).
- 테넌시: 없음(single). 소유권은 WHERE에 user_id(`CheckoutGetOrderForUser`, service.go:249 — 남의 주문도 404). 페이징 방식은 미확인.

## 5. API·에러·검증
- **OpenAPI 우선**: `contract/openapi.yaml` 10,172줄이 정본. 요청 검증은 미들웨어에서 스펙 대조(`httpkit/validate.go:17-64`, 위반 → 400 `VALIDATION_FAILED:<field>`, 필드명은 `[A-Za-z0-9_.-]`만 — :78). 응답 적합성은 테스트에서만 검증(:19).
- 에러: 코드 30종 상수(`httpkit/errs.go:13-42`), 형식 `{"error":"CODE:detail"}`(프레임워크 문자열 1개에 앱 규약 얹음, :56-63). `TestErrorCodesMatchSpec`(routes_test.go:219)가 enum과 대조, 프런트 i18n 키도 같은 enum으로 검사(check-contract.sh 주석 4).
- 생성물 최신성: `pnpm check:contract`(scripts/check-contract.sh)가 go generate·sqlc·TS 생성을 재실행해 diff.

## 6. 인증·권한·보안
- 표면 2개 호스트 분리(www/admin), 세션 subject 접두사 `u:`/`a:`/`m:`로 종류 구분(routes.go:45-52). 관리자: Cloudflare Access JWT 검증(`httpkit/access.go:206,305`) + 세션 + 역할 + TOTP. 관리자 계정은 HTTP 경로 없이 CLI로만 생성(`main.go:6`). 운영 MCP는 `/api/v1/admin/ops/` 전용 + 운영자 bearer 토큰·scope(routes.go:51,55, `x-operator-scope` 스펙 대조).
- fail-closed 기본: 설정 오류 시 기동 중단(main.go:68-73), Access 검증기 nil이면 관리자 요청 전부 거부(routes.go:128), 결제 제공자 미설정 시 주문 불가(checkout/service.go:68).
- 레이트리밋: 라우트군별 버킷 18종(routes.go:93-114), IPv6 /64 단위 키(`httpkit/ratelimit.go:12-22`). 프레임워크 인메모리 리미터 기반 → 다중 인스턴스 시 공유 안 됨(코드상 추론, 운영 영향 미확인).
- 결제 웹훅: SHA512 서명 상수시간 검증 후에도 본문 불신, 제공자 상태 재조회(`adapters/payment/midtrans.go:418-421`). 금액·통화 불일치·주문 불명·구성 불일치는 지급 없이 audit+200(service.go:445-491 — 재시도 폭주 방지).
- 보안 테스트: `host_isolation_test.go` H1~H11(쿠키 host-only·표면 결속·Access JWT), `token_leak_test.go`(URL·액세스로그에 비밀 없음), `admin_role_matrix_test.go`(역할 매트릭스 동결).
- 이력: 기능별 보안 점검 보고서 12건(`docs/security/`), 보안 반영 fix 커밋 다수(예: "P2-5 보안 점검 반영 — 유료 판정 Tx 전달(M1)…", "이메일 인증 보안 감사 M-01·L-03·L-04·L-07 수정"). Critical/High 잔존 보고는 미발견.

## 7. 테스트
- Go: 117파일·800 Test 함수. `server/` 루트 62파일(HTTP 통합, `malgntest.NewDB`로 **실 Postgres 일회용 DB**, `MALGN_TEST_ADMIN_DSN` 없으면 skip — app_test.go:54-64), `internal/` 55파일(단위, 어댑터는 mock·fake).
- 시계 주입(`Clock func() time.Time`이 모든 Service에, routes.go:136)으로 만료·한도 테스트.
- E2E: Playwright `e2e/tests` 24 spec, `e2e/run-all.sh`가 스택 기동→전체→종료. ops-mcp vitest 4파일. 프런트 vitest(`pnpm test`).
- 게이트: **CI 없음**(`.github` 부재). 로컬 `pnpm check:contract`가 build·vet·test + **Skip 0 강제**(check-contract.sh "Skip이 하나라도 있으면 실패") + `malgn check` ok. 커버리지 기준 없음(미발견). 실행 시간 미확인.
- 명령: `cd server && go build ./... && go vet ./... && go test ./...` / `pnpm check:contract` / `pnpm e2e:all`.

## 8. 안정성·운영
- 종료: `signal.NotifyContext(SIGINT,SIGTERM)` → `app.Run(ctx)`(main.go:48,94). 단일 바이너리 서브커맨드 serve/worker/seed/admin/push(main.go:3-7).
- 워커: DB 폴링, claim 1건씩 + 시도 상한 + **잡 단위 panic recover**(`internal/worker/loop.go:22,163`). 메일·푸시는 outbox(같은 Tx 적재).
- 멱등: 주문 생성 idempotency_key + 키 재사용 시 상품 다르면 409(service.go:168-171), 웹훅 이벤트 UQ로 중복 차단(:419-427), 모든 "paid" 경로 단일 함수 `applyEvent`(:392).
- 헬스: `/livez`·`/readyz`(프레임워크), `GET /api/health`(routes.go:327). `ops-check.sh`+systemd timer 경보.
- 배포: `scripts/deploy.sh` 9단계(빌드→업로드→백업→마이그레이트→전환→재시작→readyz 게이트→자동 롤백), 실 VM은 `KC_DEPLOY_APPROVED=G8-<env>` 사람 승인 토큰 필수(deploy.sh:19), dirty 트리 거부.

## 9. AI 개발 적합성 관찰
- 문서 구조: 루트 `CLAUDE.md` 5.5KB·`STATUS.md` 2,994B(3,000B 규칙 경계) + `server/CLAUDE.md`(malgn-go 규칙·완료 조건 명령) + `docs/architecture/` 15개 1.16MB(08 67KB, README 96KB). `docs/` 전체 114MB(스크린샷 포함).
- 쉬웠던 지점: 규칙이 코드 주석에 "Rules that must not be weakened"로 박힘(checkout/service.go:5-12), 라우트·에러·스펙·생성물이 테스트로 상호 대조돼 AI가 한쪽만 고치면 즉시 실패. 프레임워크 부족분을 고치지 않고 `docs/architecture/malgn-go-requests.md`에 요청(M-01~M-14)+현재 우회로 기록.
- 사고·드리프트 근거: ① 루트 `CLAUDE.md` Architecture 절이 "코드 없음(기획 단계)"로 남아 실물(373 Go 파일)과 불일치. ② 첫날 스택이 "Hono + Workers"로 확정 기록 후 Go로 교체(커밋 `b425e98` 메시지 vs CLAUDE.md "확정(2026-11-19) … Go"). ③ 워크트리 `k-campus-p2-integ`가 저장소 밖 형제 폴더에 존재(`git worktree list`) — `.claude/worktrees/` 규칙 위반. ④ 커밋 성격 docs 151 > feat 118, fix 75, 리뷰/보안 반영 커밋 61건 — 문서 비중이 큼.
- 기계적 강제: `malgn check`(R-CTX·R-TX-EXTERNAL·R-SQL-TENANT·R-RESPONSE·R-SECRET 등 11규칙, malgn-go `cmd`/`internal/check`), `check-contract.sh`, `TestRoutesMatchOpenAPI`/`TestRouteTableCheckIsNotVacuous`(검사 자체가 공허하지 않음을 검사 — routes_test.go:172).

## 10. 특이점·표준 후보·제외할 것
**표준 후보**
1. OpenAPI 정본 + 런타임 요청검증 미들웨어 + Go/TS 타입 생성 + 생성물 diff 게이트(§5).
2. 라우트 등록 헬퍼 강제 + 라우트 표 ↔ 스펙 security/scope 대조 테스트 + 공허성 역테스트(routes.go:67, routes_test.go:161-172).
3. sqlc 정적 SQL + `Tx` 안 외부호출 금지 정적검사(R-TX-EXTERNAL).
4. 돈·권한 상태 전이는 단일 함수·행잠금·이벤트 UQ, 불일치는 "지급 안 함 + audit + 200"(checkout/service.go:392-491).
5. 타임아웃·리밋 상수 한 파일(`httpkit/limits.go`) + `buildOpts`·Clock 주입으로 테스트 교체.
6. 실 Postgres 일회용 DB 통합 테스트 + Skip 0 게이트.
7. 배포 스크립트의 사람 승인 토큰·readyz 게이트·자동 롤백.

**표준에서 제외할 것**
- 2호스트·Cloudflare Access·TOTP 3중 보호와 subject 접두사 체계 — 이 서비스의 관리자 위협모델 고유.
- `CODE:detail` 문자열 에러 규약 — 프레임워크 한계 우회(M-03), 구조화 에러가 생기면 폐기 대상.
- IPv6 /64 프로브 요청 리미터 래퍼 — 프레임워크 키 훅 부재 우회(M-10).
- 마이그레이션 번호 공백 허용·down 파일 비실행 — 관례로 굳히기 전 근거 확인 필요.
- docs 1.16MB 설계서 규모 — AI 컨텍스트 비용이 커서 그대로 표준화하기 어려움(단, 정본 분할 방식은 참고 가능).
