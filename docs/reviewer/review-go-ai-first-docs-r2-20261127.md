# AI-first Go 웹개발 표준(00~10) 2차 리뷰 보고서

리뷰 페르소나 패널(재사용 4명): `personas/persona-go-backend-standard-realist.md`(수렴), `personas/persona-go-web-security-baseline-auditor.md`(수렴), `personas/persona-go-test-gate-engineer.md`(수렴), `personas/persona-ai-agent-first-reader-rethinker.md`(발산)
리뷰 대상: `docs/architecture/go-ai-first/00-README.md` ~ `10-external-reference-review.md` (11개, 76KB)
직전 리뷰: `docs/reviewer/review-go-ai-first-docs-20261127.md` (Amber, Major 14)
근거 대조: 실물 저장소 8개(`/Users/hopegiver/workspace/<저장소>`. sed·grep·git grep만 실행했고 수정은 0건), 외부 자료 `/Users/hopegiver/Downloads/CLAUDE.md`(grep만 함), sqlc 공식 문서 2쪽(WebFetch)
target_id: `go-ai-first-docs-20261127` / 2차
모드 판정: 위임 메시지에는 재검토 3요소 중 직전 리뷰 경로만 있었고, target_id와 리스크 범주는 명시되지 않았다. 그래서 축소·증분 모드를 쓰지 않고 **풀패널**로 처리했다. target_id는 1차 보고서 7행에서 가져왔다.
리뷰 일자: 2026-11-27
종합 판정: 🟡 **Amber**: Critical 0, Major 4, Minor 8, Nit 6, Rethink 3

## 요약 (2분 규칙)
1차 Major 14건 가운데 13건은 실물로 해소를 확인했다. M1(`malgn.Tx`), M2(R-DB-DRIVER), M4, M5, M11은 지정된 줄을 직접 열어 일치를 확인했다. 남은 M14는 일부만 해소됐다. ID는 105개 규칙에 모두 붙었지만, 규칙 약 45개에 강제 표시가 없다. 이번 라운드에서 새로 나온 Major는 셋이다.
- `강제:` 표기가 실제 검사 범위보다 넓다. R-TX-EXTERNAL은 LLM·메일·exec와 인터페이스 경유 호출을 탐지하지 못하고, GO-TST-18은 아직 없는 판정기를 강제 수단으로 적었다.
- `[공통]` 마이그레이션 러너 규칙의 "DB가 더 새 버전이면 거부"를 malgn-go 러너가 하지 않는다. 서비스형 kc와 cloud에는 이 보호가 없다.
- 외부 자료에서 가져온 항목 일부가 09 체크리스트에서 "표기 없음 = 확정"으로 올라갔다.

규칙 ID 정의·참조는 중복 0, 끊긴 참조 0이다. 10의 sqlc 주장은 공식 문서 원문과 일치한다. 스킬로 옮기려면 Major 4건을 먼저 고쳐야 하고, bootstrap 스킬의 분량 배정도 다시 해야 한다(r2-m7).

## 페르소나 재사용 판정 (산출물 게이트)
착수 전에 `docs/reviewer/personas/INDEX.md` 52~55행(1차에서 만든 4행)의 역할개념 열을 확인했다. 이번 표면(1차 지적 해소 대조, 새 인용 표본 확인, ID·강제 표기 정합, 외부 자료 반영, 스킬 이관 실현성)은 4명의 역할개념 안에 모두 들어간다. 그래서 신규 페르소나는 0명이다. 각 파일의 "적용 이력"에 2차 항목을 덧붙였고 INDEX "최근 재사용" 열을 갱신했다. 6대 요소 본문은 수정하지 않았다.

| 페르소나 | 판정 | 사유 |
|---|---|---|
| persona-go-backend-standard-realist | 재사용 | 역할개념이 "예제·규칙을 선례에 적용하면 빌드·통과하는가"다. M1·M2·M4·M5·M6 재대조와 러너 too-new 확인이 그대로 이 범위다 |
| persona-go-web-security-baseline-auditor | 재사용 | M11 보강분(GO-SEC-04~08)의 근거 수가 실제와 맞는지 보는 일은 이 역할개념의 연장이다 |
| persona-go-test-gate-engineer | 재사용 | "판정 주체가 실재하는가"가 이번 강제 표기 과장·누락 점검과 같은 질문이다 |
| persona-ai-agent-first-reader-rethinker (발산) | 재사용 | 스킬 분할 실현성과 표기 체계 재설계는 이 페르소나의 R1·R4 연장이다 |

## 1. 1차 Major 14건 해소 대조 (필수 1)
| # | 해소 | 문서 위치(현재) | 실물 확인(명령·결과) |
|---|---|---|---|
| M1 malgn.Tx 예제 | ✅ | 03:17-20 GO-DB-06, 03:31-33 예제, 08:36 | `sed -n 40,60p malgn-go/api/db.go`. 50행이 `func Tx(ctx context.Context, fn func(tx pgx.Tx) error) error`다. 예제는 `func(tx pgx.Tx) error { q := db.New(tx) …}`이고 "malgn.DB(ctx) 금지 (규율)"이 붙어 있다. kc 실사용 형태(`waitlist.go:161-162`의 `malgn.Tx(ctx, func(tx pgx.Tx) error { q := db.New(tx)`)와도 같다 |
| M2 R-DB-DRIVER | ✅ | 02:35-42 GO-ST-05 | `sed -n 95,175p malgn-go/internal/check/gocheck.go`. 106-110행은 `database/sql`·`lib/pq`·`pgxpool` import를, 153-154행은 `pgx.Connect`/`ConnectConfig`를 금지한다. `case c.test:`로 테스트 파일은 제외된다. pgx 타입은 허용된다. 문서 서술과 일치한다(ConnectConfig는 문서에 없어 Nit 수준) |
| M3 go/parser vs 정규식 | ✅ | 00:9, 02:39-41 | `helper_test.go:157` `TestPgxPoolConfinedToDatabasePackage`, `:163` `regexp.MustCompile`, `dao_rule_test.go:47` `parser.ParseFile` 모두 일치한다. 원천 보고서 `millescan.md:16`도 정정됐다 |
| M4 장비형 마이그레이션 | ✅ | 00:47-48 R-D, 03:69-72 GO-DB-13 | vpn `main.go:202-205` "스키마는 serve 가 바꾸지 않는다", access `serve.go:166-176` "적용은 mille-migrate.service 몫"(dev만 `migrate.Run`), wall `storage/store.go:89` `Migrate(ctx, w, …)`, vault `appsrv.go:260` `OpenAndMigrate` 모두 일치한다. (a)/(b) 병기와 (a) 권고는 1차 권고대로다. SYNTHESIS:121도 정정됐다 |
| M5 모드별 테넌트 | ✅ | 00:78, 03:47-54 GO-DB-09 표, 01:66 | `grep '"mode"'` 결과 kc `"single"`, cloud `"schema"`다. 표의 single/schema/multi 구분과 "multi 사용 앱 없음"이 맞는다. 세부 보완은 r2-m3 |
| M6 kc 선례 | ✅ | 02:12, 09:41 | "서브커맨드 구성에만 선례"와 "74파일, GO-ST-04 위반"이 명시됐고 09 §2 P1에 이행 항목이 들어갔다 |
| M7 미결의 암묵적 결론 | △ 대부분 | 00:25-55 | (a) 연번 → R-A `(권고 채택)`, (b) OpenAPI 장비형 → R-C, (d) sqlc → 확정(SYNTHESIS:135 "결정: sqlc + pgx 확정"과 일치), (e) 크기 상한 → 09:9 `(제안)`. **(c) malgn-go 강제**는 00:28 "확정 결정(변경 금지)"에 있다. 그런데 SYNTHESIS §8-2는 여전히 "결정 필요 / 권고 (a)"이고 결정 표기가 없다. 출처 미기재로 r2-m2에 남긴다 |
| M8 강제 수단 사실 | ✅ | 01:19-21 AIF-02, 03:21-24 GO-DB-07 | 쓰기 관문 우회는 "규율"이고 장비형 Tx 외부 호출도 "규율 — 검사기 없음"으로 정정됐다. 다만 서비스형 쪽 R-TX-EXTERNAL의 범위가 과장돼 있다(R2-M1) |
| M9 목 금지 범위 | ✅ | 06:3-6 GO-TST-01·02 | DB 목만 금지하고, 외부 경계 fake와 계약 테스트는 허용한다 |
| M10 판정 주체 | ✅ | 06:62-68 GO-TST-14 | 판정 주체(병합 실행자), `verify-meta` 계약(commit==HEAD, dirty=false, sha256, 전 단계 PASS, exit code), "구현 전까지 규율"이 들어갔다 |
| M11 보안 기본값 | ✅ | 05:18-30 GO-SEC-04~08, 09:12 | 근거 3곳 이상 주장은 아래 §2-1 표에서 모두 실물로 확인했다. 세부 보완은 r2-m4 |
| M12 백업·복구 | ✅ | 07:74-79 GO-OPS-13, 00:54 미결 4, 09:29 | 공백 명시와 `(제안)` 최소 요구가 들어갔다 |
| M13 07 §3-7 미배정 | ✅ | 09:65 | `domain-go-ops`에 07 §1-7이 배정됐다. 분량 문제는 r2-m7 |
| M14 규칙 ID·강제 표시 | △ 부분 | 전 문서 | ID는 정의 105개(GO-ST 11, DB 16, API 15, SEC 21, TST 18, OPS 14, WF 10)와 AIF 9개다. **강제 표시가 없는 규칙이 약 45개**다(R2-M3) |

1차 Minor 19·Nit 4도 표본 대조했다. m1~m19와 n1·n2·n4는 반영을 확인했다. n3(kc `routes.go:67`)은 해당 인용이 문서에서 사라졌다.

## 2. 새 인용 표본 대조 (필수 2 — 1차와 겹치지 않는 26건)
### 2-1. M11 보강분(GO-SEC-04~08)의 "3곳 이상" 주장
| # | 문서 위치 | 인용 | 실물 확인 | 결과 |
|---|---|---|---|---|
| 1 | 05:19 | go `config.go:36-37` 30m/12h | `internal/config/config.go:36-37` `DefaultSessionIdle = 30*time.Minute`, `DefaultSessionAbsolute = 12*time.Hour` | 일치 |
| 2 | 05:19 | wall `auth/service.go:29-30` 30m/8h | `SessionMaxAge = 8h`, `SessionIdleMax = 30m` | 일치 |
| 3 | 05:19 | access `auth/session.go:21-22` 15m/8h | `IdleTimeout = 15m`, `AbsoluteTimeout = 8h` | 일치 |
| 4 | 05:23 | go `middleware.go:227-251` 헤더 | `internal/middleware/middleware.go` `SecurityHeaders`: nosniff, CSP(frame-ancestors 포함), HSTS(https만), `/api` no-store. `CSP()`는 script 해시만 허용한다 | 일치 |
| 5 | 05:23 | scan `server.go:137-141` | no-store, nosniff, CSP `frame-ancestors 'none'` | 일치 |
| 6 | 05:23 | wall `router.go:93-104` | `baseHeaders`: nosniff, X-Frame-Options DENY, CSP | 일치 |
| 7 | 05:23 | "vault·access·vpn에도 구현" | `git grep`: vault `uiapi/middleware.go:23,158,167`, access `console/server.go:165-168`, vpn `api/server.go:230-234` | 일치 |
| 8 | 05:26 | "7곳 모두 Access-Control-Allow-* 0건" | 8개 저장소 비테스트 `.go`를 `git grep`한 결과 **8곳 모두 0건** | 일치(실제로는 8곳, n2) |
| 9 | 05:27 | scan `rbac_test.go:300-310`, vpn `tests/qa/misc_test.go:282` | scan은 Origin 3종에 Access-Control-* 부재, preflight ≥400을 단언한다. vpn은 `Access-Control-Allow-Origin` 부재를 단언한다 | 일치 |
| 10 | 05:29 | TOTP 5곳(wall·vault·cloud·kc·access) | `git grep -liE totp` 비테스트 파일 수: wall 6, vault 10, cloud 11, kc 18, access 33. **vpn 0, scan 0** | 일치(5곳). [공통] 필수와의 관계는 r2-m4 |
| 11 | 05:29-30 | vault `fresh`, kc `main.go:6` admin CLI | vault `agentapi/enroll.go:55` "role + fresh step-up", kc `main.go:6` "admin create\|reset-mfa… there is no HTTP route" | 일치 |
| 12 | 05:20 | access `server.go:90` CrossOriginProtection | 1차 #15(go)에 이어 2곳째다. `(제안)`이 필요 없는 근거 수다 | 일치(go는 1차에서 확인) |

### 2-2. 그 밖의 새 인용
| # | 문서 위치 | 인용 | 실물 확인 | 결과 |
|---|---|---|---|---|
| 13 | 01:12 | `malgn check` 11개 규칙 | gocheck/sqlcheck의 규칙 ID: R-PARSE·DB-DRIVER·PASSWORD·HEADER·LOGFILE·RESPONSE·CTX·TX-EXTERNAL·OWNER·SQL-TENANT·SECRET = 11개 | 일치. `gocheck.go:3-9`는 import 블록이다(n4) |
| 14 | 04:39 | R-RESPONSE `http.Error` | `gocheck.go:155-157` | 일치 |
| 15 | 03:22, 08:35 | R-TX-EXTERNAL "HTTP·LLM·메일·exec" | `gocheck.go:176-177,191-210,286-301` 탐지 대상은 `net/http` 함수, `http.Client` 메서드, `os` 파일 함수이고, `malgn.Tx`에 직접 넘긴 FuncLit 안만 본다 | **범위 불일치(R2-M1)** |
| 16 | 03:75-77, 10:34 | 러너: sha256 드리프트 거부, too-new 거부, 적용 전 판정, "8곳" | `tenantmigrate.go:117-137`·`246-270`: 체크섬 불일치는 거부한다. 그러나 DB에만 있는 버전은 무시하고 루프가 바이너리 목록만 돈다. too-new 검사가 없다. `git grep -niE 'newer\|too new\|unknown migration'` 결과도 0건이다 | **부분 불일치(R2-M2)** |
| 17 | 07:15 | go 요청 데드라인 30s `middleware.go:174-182` | `Timeout(d)` 미들웨어와 `config.go:32` `DefaultRequestTimeout = 30s` | 일치 |
| 18 | 07:11, 09:53 | go `server.go:39-44` | ReadHeaderTimeout 10s, IdleTimeout, MaxHeaderBytes만 있다 | 일치 |
| 19 | 07:51-52 | go `app.go:176-180` 헬스 충돌, `config.go:142-150` 루프백 | 충돌 시 에러를 낸다. admin_addr가 루프백이 아니면 에러를 낸다 | 일치 |
| 20 | 07:42 | go `ratelimit.go:15-18` 프로세스 로컬 | "with N nodes the effective limit is up to N times higher" | 일치 |
| 21 | 03:72 | access `migrate.go:22,347-349` 복원 | `internal/migrate/migrate.go:22` `RolledBackEvent` 주석, `:347-349` `rollbackToOwnSchema` | 일치. 의미 충돌은 r2-m6 |
| 22 | 05:20, 01:52 | wall `0008_retention.sql:4-6`, `:41-42` | 하한 3자리와 `TestAuditFloorMatchesTrigger` 주석. `audit_logs_delete_guard`가 하한(365일) 밖만 삭제를 허용한다 | 일치 |
| 23 | 05:39-40 | vpn `service.go:307-316` `return nil` | `internal/admin/service.go:316` `return nil //nolint:nilerr` | 일치 |
| 24 | 05:47-50 | cloud `webhook_net.go:55-120,228` | 55행 차단 대역 목록, 228행 `CheckRedirect … ErrUseLastResponse` | 일치 |
| 25 | 05:51 | kc `midtrans.go:414-417` | 서명 상수시간 검증·본문 불신 주석과 함수는 **418-421**에 있다. 원천 보고서 k-campus.md:39의 줄번호가 그대로 옮겨졌다 | 근사(n1) |
| 26 | 03:9, 02:43, 06:8, 03:81, 05:64, 07:70-71, 05:75-76, 03:63 | vault `jobs.go:594`, access `check.go:154-170`, go `testpg.go:37-40`, kc `schema_test.go:49,132,169`, vault `server.go:93-95`, kc `deploy.sh:19`·cloud Dockerfile, cloud `console.go:25-26,45-46`, wall `store.go:156-199` | 고정 목록 주석 "no caller string reaches SQL", `checkDirectImports`(indirect 표기 불신), `t.Skipf`, `TestFreshSchema`·`TestMigrationsTwiceHarmless`·`TestSeedTwiceHarmless`, `AllowedHosts must not be empty`, `KC_DEPLOY_APPROVED` 가드, `--read-only --cap-drop=ALL`(8행 주석)·distroless nonroot(27행), 5회/15분·더미 해시, `preparePath` 거부 | 일치(Dockerfile은 근사, n6) |

집계: 26건 중 일치 22, 근사 2, 불일치 2. 불일치 2건은 모두 `강제:` 표기와 관련돼 있다. 줄번호 정확도는 1차(30건 중 22)보다 좋아졌다. 정정 대상이 줄번호가 아니라 **검사 범위 서술**으로 옮겨 갔다.

## 3. 지적 사항 (통합)
| # | 심각도 | 관점 | 위치 | 확인방법 | 문제 | 개선안 |
|---|---|---|---|---|---|---|
| R2-M1 | 🟠 | 테스트·백엔드 | 03:21-22 GO-DB-07, 08:35 CLAUDE.md 예시, 06:45 GO-TST-18 | `sed -n 174,301p malgn-go/internal/check/gocheck.go`, 06:68 대조 | **`강제:`가 실제 검사 범위보다 넓다.** (a) GO-DB-07은 "HTTP·LLM·메일·exec 금지 — [서비스] 강제: R-TX-EXTERNAL"이라고 적었다. 그런데 R-TX-EXTERNAL은 `net/http` 패키지 함수, `http.Client` 메서드, `os` 파일 함수만 탐지하고, 범위도 `malgn.Tx`에 직접 넘긴 함수 리터럴 안뿐이다. LLM SDK, `net/smtp`, `os/exec`, 인터페이스 경유 호출(문서 자신의 예제 03:29 `s.pay.Charge`가 이 경우다), 이름 있는 함수로 넘긴 fn은 통과한다. 08:35 예시는 이 문장을 그대로 저장소 CLAUDE.md에 복사하게 만든다. 그러면 AI는 "Tx 안 LLM 호출은 검사기가 잡는다"고 믿게 된다. (b) GO-TST-18은 "강제: 게이트 파일 지문을 메타에 기록… 지문이 바뀐 변경은 사람 리뷰"라고 적었다. 그 판정기(`verify-meta`)는 아직 없고, GO-TST-14(06:68)는 스스로 "구현 전까지 규율"이라고 적었다. 00:18("강제: 뒤에는 실제로 존재하는 것만")을 어긴다 | (a) "강제(부분): R-TX-EXTERNAL은 Tx 콜백 리터럴 안의 net/http·os 파일 직접 호출만 잡는다. LLM·메일·exec·인터페이스 경유는 규율"로 고치고 08:35 예시도 같이 고친다. 09 §3 후속 후보에 "R-TX-EXTERNAL 확장(os/exec·net/smtp·주입된 클라이언트 필드)"을 추가한다. (b) "규율(GO-TST-14 verify-meta 구현 후 강제)"로 바꾼다 |
| R2-M2 | 🟠 | 백엔드 | 03:73-77 GO-DB-14 `[공통]` "강제: 러너가 기동을 거부", 10:34 "8곳", 00:86 지도 | `sed -n 95,137p`, `236-270p malgn-go/internal/tenantmigrate/tenantmigrate.go`, `git grep -niE 'newer\|too new\|unknown migration'` 결과 0건 | 서비스형 러너(malgn-go `tenantmigrate.Apply`·`ApplySchema`, kc·cloud가 쓴다)는 **DB가 바이너리보다 새 버전이어도 거부하지 않는다.** 바이너리 목록만 순회하며 체크섬을 대조하고, DB에만 있는 버전은 보지 않는다. 규칙이 `[공통]`인 데다 "강제: 러너가 기동을 거부"로 적혀 있어서, 서비스형 롤백(옛 이미지 재배포)이 새 스키마 위에서 조용히 돈다는 사실이 가려진다. 10 §3의 "8곳" 근거도 과장이다. 장비형 vpn(`ErrUnknownMigration`)·wall(`ErrSchemaTooNew`)과 access(복원)만 해당한다 | GO-DB-14에서 too-new 줄을 "[장비] 강제 / [서비스] **공백** — malgn-go 러너에 없음"으로 나눈다. 09 §3 후속 후보(또는 선결)에 "러너 too-new 거부"를 추가한다. 10:34 근거를 "장비 4곳 + go(체크섬만)"으로 고친다. 서비스형 배포 절차(GO-OPS-12)에 "롤백 시 스키마 버전 확인"을 `(제안)`으로 연결한다 |
| R2-M3 | 🟠 | 테스트·발산 | 02~08 규칙 약 45개(아래 목록) | awk로 규칙 블록마다 `강제:`·`규율`·`(제안)`·`권고 채택` 유무를 추출 | 1차 M14의 남은 부분이다. 00:17-22는 표기 체계를 정의했고 GO-WF-07(08:33)은 "강제 수단이 없으면 (규율)을 붙인다"고 요구한다. 그런데 다음 규칙에는 세 표시가 모두 없다. GO-ST-01·02, GO-DB-09·11·15, GO-API-04·10·11·14·15, GO-SEC-03·04·05·09·11·12·14·16·18~21, GO-TST-01·02·04·09·10·12·13, GO-OPS-03·05·06·07·09·10·12, GO-WF-02·03·04·10. GO-SEC-01·07, GO-TST-03·08에는 00에 정의되지 않은 "강제 사례:"가 쓰였다. AI가 08 §4 형식으로 CLAUDE.md를 만들 때, 예를 들어 GO-SEC-04를 `(강제: …)`로 쓸지 `(규율)`로 쓸지 정할 근거가 없다. 09:67의 "규칙 ID 단위로 옮긴다"도 이 공백을 스킬에 그대로 옮긴다 | 모든 규칙 머리에 `강제:`(이 저장소에서 무엇이 FAIL시키는가: 검사기 ID, 만들 테스트 이름, 기동 거부)와 `규율` 중 하나를 붙인다. "강제 사례"는 "선례:"로 이름을 바꾸고 00 표기 절에 정의한다. "표시 없음 = 0개"를 대조하는 grep 한 줄을 09 §4에 둔다(Rethink R2-R1 참조) |
| R2-M4 | 🟠 | 발산·백엔드 | 09:4 "표기가 없는 항목은 확정", 09:22·23·36, 04:9 GO-API-02, 02:24, 00:57 | `grep -c '(외부 자료, 미검증)'` 결과: 00·10만 1건이고 02~09는 0건이다. 외부 자료 원문 `Downloads/CLAUDE.md:202,221,223,259`와 대조했다 | 외부 자료 반영분의 분리 표시가 불완전하다. (a) 00:57과 10:3이 지정한 표지 `(외부 자료, 미검증)`이 규칙 본문에 한 번도 쓰이지 않았다. "출처는 외부 자료이며 미검증이다", "외부 자료(미검증)", "출처는 외부 자료다"(02:24, 미검증 누락)처럼 문구가 제각각이라 grep으로 걸러낼 수 없다. (b) 10:11이 외부 반영으로 분류한 GO-API-02의 "routes 파일에 정책 노출"에는 표시가 없다. (c) **09 체크리스트가 외부 자료 항목을 확정으로 올렸다.** 09:23의 "모듈 README, `docs/modules.md`를 만든다"(GO-WF-09, 출처 외부·우리 실적 0)와 09:22의 "예외 절차를 둔다"(GO-TST-18), 09:36의 "검사는 래칫으로 도입한다"(GO-TST-17 래칫은 06:36에서 `(제안)`)에 표시가 없다. 09:4 규칙에 따르면 이들은 "확정"이다. 1차 M7(e)(제안 → 체크리스트 필수)와 같은 결함이 새 자료로 다시 생겼다 | 외부 반영분은 모두 정확히 `(외부 자료, 미검증)` 표지로 통일한다. 우리 실적이 없는 것은 `(제안)`도 함께 붙인다. 09 체크리스트의 해당 3줄에 `(제안, 외부 자료)`를 붙인다. 09 §4에 "외부 표지 개수 = 10 §1 반영 행 수" 대조를 둔다 |
| r2-m1 | 🟡 | 발산 | 02:34 GO-ST-04, 03:59 GO-DB-10, 05:47 GO-SEC-13 ↔ 00:20-21·39, 09:4 | 문서 내부 대조 | `(권고 채택)`의 정의는 "00의 R-A~R-D"(09:4)인데, R 목록에 없는 3개 규칙에도 이 표시가 붙었다. GO-DB-10과 GO-SEC-13은 "근거 1곳이라 권고 채택"이라고 적어 00:20(1곳 이하 = `(제안)`)과도 어긋난다. 대표 결정 대기 목록을 R-A~D로만 세면 3건이 빠진다 | 00 권고 채택에 R-E(GO-ST-04)를 추가하거나 표시를 `(제안)`으로 바꾼다. GO-DB-10·GO-SEC-13은 `(제안)`으로 바꾼다 |
| r2-m2 | 🟡 | 발산 | 00:25-36 확정 결정 3~8 ↔ SYNTHESIS.md:134-142 §8 "결정 필요" | `sed -n 130,150p SYNTHESIS.md` | SYNTHESIS §8에서 "결정"이 표기된 것은 1번(sqlc)뿐이다. 2번(malgn-go 강제)부터 8번까지는 "권고"다. 00은 이를 "확정 결정(변경 금지)"으로 적었고 결정 출처(대표 확인 일시·기록 위치)가 없다. 실제로 대표가 확정했다면 결함이 아니다. 확정하지 않았다면 1차 M7(c)가 그대로 남은 것이다(이 경우 Major로 본다) | 00 확정 결정마다 결정 출처(hub decision 기록 등)를 한 줄로 단다. 같은 라운드에 SYNTHESIS §8의 해당 항목에도 "결정"을 표기한다(정본 1곳 갱신 + 참조처 동시 정정). **PM이 확인해야 한다** |
| r2-m3 | 🟡 | 백엔드 | 03:50-54 GO-DB-09 표 | `malgn-go/internal/check/sqlcheck.go:25,43`, `check.go:60-62`, `gocheck.go:180` | R-SQL-TENANT는 모드와 상관없이 `db/` 쿼리에 대해 항상 돈다. `tenant_id`뿐 아니라 **스키마 이름 한정자**(`public.items`)도 금지한다. schema 모드에서는 이 규칙이 핵심 강제인데 표의 schema 행에는 없고 multi 행에만 있다. schema 모드의 `.Owner` 핸들러 호출을 막는 **R-OWNER**는 표준 어디에도 없다 | schema 행에 "강제: R-SQL-TENANT(스키마 한정자 금지), R-OWNER(핸들러에서 Owner 금지)"를 추가한다. single 행은 "R-SQL-TENANT는 돌지만 해당 컬럼이 없어 무해"로 고친다 |
| r2-m4 | 🟡 | 보안 | 05:28-30 GO-SEC-08 `[공통]` | TOTP grep 결과 vpn·scan 0건 | 관리자 TOTP를 `[공통]` 필수로 적었지만 vpn·scan에는 TOTP 구현이 없다. vpn은 외부 IdP(OIDC)에 인증을 위임하는 구조다(malgn-vpn.md 가짜 IdP 근거). IdP 위임 시 MFA를 IdP 정책으로 갈음할 수 있는지가 없어서, AI가 IdP 연동 저장소에 TOTP를 중복 구현하거나 규칙을 어기게 된다 | "자체 로그인이면 TOTP 필수. 외부 IdP에 위임하면 IdP의 MFA 강제(acr/amr 클레임 확인 등)로 갈음한다"를 추가한다. 갈음 조건의 근거는 `미확인`으로 둔다 |
| r2-m5 | 🟡 | 보안·백엔드 | 04:4-8 GO-API-01 `[공통]`, 09:41 kc P0 | `git grep -n 'panic(' -- 'api/*.go'`(malgn-go) 결과 0건. kc `routes.go:66-76` | 등록 panic의 선례는 모두 장비형과 scan이다. malgn-go에는 정책 인자를 강제하는 등록 헬퍼가 없다. kc는 자체 헬퍼와 "무가드 라우트 금지 테스트"를 쓰고 panic은 쓰지 않는다. 서비스형에서 이 규칙의 "강제: 기동 실패"를 무엇이 제공하는지 적혀 있지 않다. GO-SEC-12는 "공백: malgn-go에 소유권 헬퍼 없음"을 적었지만 GO-API-01에는 같은 공백 표기가 없다 | GO-API-01에 "[서비스] 공백: malgn-go에 정책 필수 등록 헬퍼 없음. 앱이 헬퍼를 만들거나 kc처럼 대조 테스트로 대신한다"를 추가한다. 09 §3 후속 후보에도 넣는다 |
| r2-m6 | 🟡 | 백엔드 | 03:72 GO-DB-13 ↔ 03:69, 03:76 GO-DB-14 | access `migrate.go:347-349` | GO-DB-13·14는 "DB가 더 새 버전이면 기동 거부"라고 하면서, 같은 절의 72행은 "옛 이미지가 새 스키마를 만나면 백업에서 **복원한다**"를 단정형으로 적었다. 복원은 access 1곳의 migrate 단계 동작이고, serve는 거부한다. AI는 serve에 자동 복원을 넣을 수 있다 | "(a) 방식의 migrate 단계에서 선택적으로 직전 백업 복원(access 1곳, (제안)). serve는 항상 거부"로 범위를 정한다 |
| r2-m7 | 🟡 | 발산 | 09:57-66 스킬 분할안 | `wc -c` 실측: 00 6.9KB, 01 5.9KB, 02 7.9KB, 09 §1-3 4.9KB, 04+05 14.6KB. 파일 경로 괄호를 제거해도 5~10%만 준다 | (a) `domain-go-ai-first-bootstrap`의 원천(00+01+02 전체+09 §1-3)은 약 25.6KB인데 목표는 6KB다. 77%를 압축해야 해서 규칙 손실 없이는 불가능하다. 4~8KB 목표 밴드에 들어가지 않는다. `domain-go-api-contract-security`(14.6KB → 8KB)도 45%를 줄여야 해서 빠듯하다. 나머지 넷(03 → 7KB, 06 → 6KB, 07 → 5KB, 08 → 4KB)은 경로·저장소명·사고 서사 제거(09:68)로 달성 가능하다고 추정한다. (b) 09:57은 "표에 없는 절이 있으면 결함"이라고 했는데 10(외부 자료 대조)과 09 §4 자신은 표에 없다. 제외 대상이라는 선언이 없다 | 02를 bootstrap에서 빼고 `domain-go-structure`(약 6KB)로 독립시키거나, bootstrap을 "00 결정 + 09 §1 체크리스트(규칙 ID와 한 줄)"로 줄인다. 01 AIF는 각 스킬 머리 1줄 원칙으로 분산한다. 표 아래에 "10·09 §4는 메타 문서라 스킬 대상 아님"을 명시한다 |
| r2-m8 | 🟡 | 보안 | 05:15 GO-SEC-03 | `malgn-go/api/session.go:28-52` | "로그인하면 기존 세션을 삭제한다"는 뜻이 모호하다. 선례가 지우는 것은 **현재 쿠키의 세션(고정 공격 방지 회전)과 만료된 세션**이고, 사용자의 다른 기기 세션 전부가 아니다. AI가 "전 세션 삭제"로 구현하면 다중 기기 사용자가 매번 로그아웃된다 | "로그인 시 요청 쿠키의 기존 세션을 폐기하고 새 토큰을 발급한다(회전). 사용자 전체 세션 폐기는 비밀번호 변경·MFA 재설정 때만"으로 명확히 한다 |
| n1 | ⚪ | 백엔드 | 05:51 | `sed -n 412,424p midtrans.go` | `midtrans.go:414-417` → 실제는 418-421이다. 원천 보고서 k-campus.md:39도 같은 줄번호다 | 두 곳을 함께 고친다 |
| n2 | ⚪ | 보안 | 05:26 | 8곳 grep | "7곳 모두 0건" → 실제로는 8곳 모두 0건이다 | 8곳으로 고친다 |
| n3 | ⚪ | 백엔드 | 02:35 | `git ls-files '*.go' \| grep -v _test \| grep -v /db/ \| xargs grep -l pgx/v5 \| wc -l` 결과 80 | "kc는 db 밖 비테스트 파일 75개가 pgx를 import" → 80개다(1차 실측과 같다) | 숫자를 고치거나 빼고 "다수"로 적는다(구조 수치 금지 원칙 GO-WF-08과도 맞는다) |
| n4 | ⚪ | 테스트 | 01:12 | `sed -n 1,20p gocheck.go` | `gocheck.go:3-9`는 import 블록이라 "AST 검사"의 근거 위치로 약하다 | `gocheck.go:54`(파싱)나 규칙 함수 위치로 바꾼다 |
| n5 | ⚪ | 발산 | 09:12, 03:21, 06:71, 07:80 | 원문 | 09:12 산문 목록에 GO-SEC-04~08 범위 안의 CSRF(GO-SEC-05)가 빠졌다. GO-DB-07·GO-TST-15·GO-OPS-14 머리에 적용 범위 태그가 없다 | 산문에 CSRF를 넣고 머리 태그를 붙인다 |
| n6 | ⚪ | 백엔드 | 07:71 | `grep -n 'FROM\|USER' millecloud/deploy/Dockerfile` | `Dockerfile:7-8`은 실행 플래그 주석이고 distroless nonroot는 27·32행이다 | 줄번호를 `:8,27,32`로 바꾼다 |

(Major 4 = R2-M1~M4, Minor 8 = r2-m1~m8, Nit 6 = n1~n6.)

## 4. 규칙 ID 정합 (필수 3)
- **정의**: `**GO-…-nn` 105개와 `## AIF-nn` 9개를 셌고 **중복 0건**이다. 번호 공백도 없다. GO-TST-17·18은 §3에 있고 12~16보다 앞에 있지만, 번호는 재사용하지 않았다.
- **참조**: 본문 참조 ID(범위 `~`·`·` 포함)는 모두 정의된 ID를 가리킨다. **끊긴 참조 0건**이다. 의미 대조 표본 12건(01:9 → WF-07, 01:44 → TST-14, 03:37 → SEC-11, 04:29 → API-14, 06:23 → SEC-12, 07:14 → API-13, 07:62 → API-07, 08:9 → TST-18, 08:28 → DB-12, 02:58 → TST-10, 02:72 → TST-17, 09:7 → ST-06·09)이 모두 맞는 대상을 가리킨다.
- **검사기 ID**: R-DB-DRIVER·R-RESPONSE·R-TX-EXTERNAL·R-SQL-TENANT·R-SECRET·R-HEADER 6개가 실재한다(`gocheck.go`·`sqlcheck.go`). R-OWNER·R-CTX·R-PASSWORD·R-LOGFILE은 표준에 나오지 않는다. R-OWNER의 누락은 r2-m3에 넣었다.
- **강제 표시**: 부풀림 2건(R2-M1)과 누락 약 45건(R2-M3)이 있다. 1차의 부풀림 사례(AIF-02의 import 테스트, 장비형 Tx 검사)는 "규율"로 정정된 것을 확인했다.

## 5. 외부 자료 반영 (필수 4)
- **sqlc 주장 — 공식 문서와 일치.** `docs.sqlc.dev/en/latest/reference/query-annotations.html` 원문은 "sqlc requires each query to have a small comment indicating the name and command."이고, 형식은 `-- name: <name> <command>`이며, `-- name: GetAuthor :one`에서 `func (q *Queries) GetAuthor(ctx context.Context, id int64) (Author, error)`를 생성한다. `tutorials/getting-started-postgresql.html`의 `query.sql` 한 파일에는 GetAuthor·ListAuthors·CreateAuthor·UpdateAuthor·DeleteAuthor 5개가 있다. 10:21 서술과 일치한다. 10이 시그니처를 `(ctx, id)`로 줄여 적은 것은 문제없다. 외부 자료 원문(`Downloads/CLAUDE.md:124`)의 "sqlc 자체는 이름 있는 SQL 파일 파싱을 제공하지 않는다"를 "사실과 다름"으로 판정한 것도 맞다.
- **반영 매핑**: 10 §1의 8행을 외부 원문과 대조했다. 래칫(:259), 예외 필드·약화 금지(:202), modules.md·500~1,000줄(:221,223), 크기 수치(:182-195), 출력 형식(:258), 훅은 CI 대체가 아님(:257)이 모두 실재하고 수치도 일치한다. 반영하지 않은 `pgx/stdlib`(:11), `GetContext`(:125), `queries.Get`(:150)도 실재한다. 외부 원문 :153이 "`queries.Get`은 sqlc 내장 API가 아니다"라고 스스로 밝힌 점은 10이 인용하지 않았지만 판단에는 영향이 없다.
- **분리 표시**: 미흡하다(R2-M4).

## 6. 스킬 이관 전 점검 (필수 5)
- **07 전 절 배정**: 확인했다(09:65 `07 §1-7`). 00~08 각 절이 표의 "전체" 또는 절 범위로 덮인다. 10과 09 §4는 미선언이다(r2-m7 b).
- **분량**: 6개 중 4개는 실현 가능, 1개(api-contract-security)는 빠듯하고, 1개(bootstrap)는 불가능하다(r2-m7 a).
- **AI 즉시 행동 가능성**: 규칙 문장 자체는 대부분 "무엇을 한다/하지 않는다"의 명령형이고 ID가 있어 바로 쓸 수 있다. 좋아진 점이다. 행동을 막는 것은 세 가지다. ① 강제 표시가 없어서 CLAUDE.md 줄을 만들 수 없다(R2-M3). ② 검사기가 잡는다고 믿게 만드는 과장(R2-M1·M2). ③ 확정·권고 채택·제안·외부의 경계가 체크리스트에서 무너졌다(R2-M4·r2-m1). 스킬로 옮기기 전에 이 셋을 닫아야 한다.
- 변경 동결 원칙상 스킬 신설은 백로그 대상이다. 09:72도 이를 정확히 적었다.

## 기각된 지적
| 관점 | 지적 요지 | 처리 | 사유 |
|---|---|---|---|
| 보안 | GO-SEC-05 CSRF 근거가 2곳뿐이라 `(제안)` 표시가 필요하다 | 기각 | 00:20의 `(제안)` 기준은 "1곳 이하"다. go `middleware.go:254-259`와 access `server.go:90` 2곳이라 기준을 충족한다 |
| 백엔드 | 03 single 행 "R-SQL-TENANT는 무관"은 틀렸다(검사기가 모든 모드에서 돈다) → 🟠 | 강등 → r2-m3에 병합 | 검사가 돌지만 single 앱에는 `tenant_id`가 없어 실패 경로가 없다. 재현 가능한 오동작이 없으므로 서술 정밀도 문제다 |
| 테스트 | GO-API-01 "강제: 기동 실패"는 malgn-go에 panic이 없으니 부풀림(R2-M1에 포함) | 강등 → r2-m5 | 규칙의 주어가 "이 저장소가 만드는 등록 헬퍼"라서, 헬퍼를 만들면 기동 실패가 실제 강제 수단이 된다. 과장이 아니라 서비스형 공백의 미표기다 |
| 발산 | 00 확정 결정 2(sqlc)는 1차 M7(d)에서 대표의 sqlx 지향과 반대라고 지적됐으므로 미해소 | 기각 | SYNTHESIS.md:135에 "결정: sqlc + pgx 확정(대표가 … 정정)"이 기록돼 있다. 근거 문서와 00이 일치한다 |
| 보안 | GO-SEC-07 "7곳" 근거 수 오기는 근거 부족이므로 🟠 | 강등 → n2 | 실제로는 8곳 모두 0건이라 근거가 더 강하다. 규칙의 타당성에는 영향이 없다 |

## 페르소나별 관점
### Go 시니어 백엔드 표준 현실주의자 — 판정: 🟡 Amber
- 1차의 "복사될 코드" 두 건(M1·M2)은 실물과 줄 단위로 일치한다. 03 예제는 kc 실사용 코드와 같은 형태다. 장비형 마이그레이션 (a)/(b) 분리와 모드별 테넌트 표도 실물과 맞는다.
- 새 결함은 서비스형 러너에 있다(R2-M2). 장비형에서 검증된 too-new 거부를 `[공통]` 강제로 올렸지만, 정작 서비스형 러너에는 그 검사가 없다.
- r2-m3·m6은 같은 절 안의 범위 정밀도 문제다.

### Go 웹 보안 기본값 감사관 — 판정: 🟡 Amber(보안 고유 Major 없음)
- M11 보강분 5개 규칙의 근거 12건이 모두 실물과 맞는다. 세션 수명 3곳, 헤더 6곳, CORS 8곳 0건, TOTP 5곳, step-up 2곳이다.
- 남은 것은 적용 조건이다. IdP 위임 시 MFA(r2-m4), 서비스형 등록 헬퍼 공백(r2-m5), 로그인 세션 회전 범위(r2-m8)가 있다. R2-M1(a)는 보안 관점에서도 의미가 있다. Tx 안 외부 호출은 풀 고갈로 인한 가용성 문제이기 때문이다.

### Go 테스트·게이트 엔지니어 — 판정: 🟡 Amber
- ID 체계는 정의·참조 모두 깨끗하다. 판정 주체(GO-TST-14)와 목 범위(GO-TST-01·02)는 1차 권고대로 들어갔다.
- `강제:` 표기는 아직 믿을 수 없다. 검사 범위를 넘는 서술이 2건(R2-M1), 표시가 없는 규칙이 약 45개다(R2-M3). 00:18이 스스로 정한 계약을 문서가 지키지 못하고 있다.

### 표준을 처음 받는 AI 에이전트(발산형) — 판정: 🔵 (RAG 미적용)
- "새 서비스형 저장소" 시뮬레이션: 09 §1을 따라가다 막혔다. 모듈 README·modules.md가 확정인지(R2-M4), GO-SEC-04를 CLAUDE.md에 `(규율)`로 쓸지(R2-M3), Tx 안 LLM 호출을 `malgn check`가 잡는다고 믿어도 되는지(R2-M1), 롤백 배포가 스키마 버전에서 막히는지(R2-M2)를 판단할 수 없었다.
- "스킬로 옮기기" 시뮬레이션: bootstrap 6KB는 원천 25.6KB로는 불가능하다(r2-m7).

## 구조적 제언 (Rethink) — 발산형 페르소나 🔵
| # | 현재 구조 | 제안 구조 | 왜 더 나은가 | 예상 비용/리스크 |
|---|---|---|---|---|
| R2-R1 | 규칙마다 `강제:`/`규율`/`(제안)`/`(권고 채택)`/외부 표지를 산문 속에 섞어 적는다. "강제 사례"(타 저장소 선례)와 "강제"(이 저장소에서 FAIL시키는 것)가 섞여 있다 | 규칙 머리를 **고정 4슬롯**으로 만든다. `**ID [범위]** 지위=확정\|권고채택(R-x)\|제안 · 출처=내부\|외부(미검증) · 강제=<검사기 ID·만들 테스트명·기동 거부>\|규율 · 선례=<저장소>`. 슬롯이 비면 grep 한 줄로 FAIL을 낸다 | R2-M3·M4와 r2-m1이 같은 뿌리(표지를 자유 산문으로 적음)에서 나왔다. 슬롯이 고정되면 GO-WF-07의 CLAUDE.md 줄과 스킬 본문을 기계적으로 뽑을 수 있다. 1차 R1(레지스트리)보다 훨씬 싸다. ID가 이미 있기 때문이다 | 규칙 105개에 머리 슬롯을 붙이는 수작업이 필요하다(미확인 추정치: 문서당 30분 수준). 문서 재편은 아니다 |
| R2-R2 | 서비스형 "규율" 항목 다수가 문서 문장으로만 남아 있다(GO-DB-06 Tx 누출, R-TX-EXTERNAL 범위 밖, too-new 거부, 등록 헬퍼) | 서비스형 규율은 **`malgn check` 규칙 후보 백로그**로 09 §3에 표로 모은다(규칙 ID · 탐지 방법 · 위반 샘플). 서비스형의 강제 지렛대는 프레임워크 하나라서 한 곳을 고치면 kc·cloud에 동시에 적용된다 | 표준 철학(00:4 "부탁하지 말고 실패하게")을 서비스형에서 실현하는 가장 싼 경로다. AST 기반 검사기와 자기시험 구조가 이미 있다(`gocheck.go`의 insideTx·inHandler 패턴이 그대로 쓰인다) | malgn-go 변경 비용. 근거: insideTx·isOwnerCall이 같은 형태의 스택 검사라 규칙당 추가 비용은 작을 것으로 추정한다(미확인 추정치) |
| R2-R3 | 스킬 분할이 "문서 단위"이고 bootstrap이 00·01·02·09를 모두 먹는다 | 1차 R4(트리거 단위)를 분량 근거로 재제안한다. bootstrap은 **09 §1 체크리스트 한 줄 = 규칙 ID 한 줄**의 색인 스킬(약 4KB)로 만들고, 규칙 본문은 주제 스킬에만 둔다. 01 AIF는 각 스킬 머리 2~3줄로 흡수한다 | r2-m7(a)의 77% 압축 문제가 사라진다. 같은 규칙이 bootstrap과 주제 스킬에 두 벌로 들어가지 않는다(정본 1곳 원칙) | 분할표만 바꾸면 된다. 변경 동결 중이라 스킬 신설 자체가 백로그라 지금은 계획 수정 비용뿐이다 |

## 트레이드오프 (페르소나 간 충돌)
- **T1 테스트 엔지니어(모든 규칙에 강제 슬롯 필수) vs AI 에이전트(문서가 무거워짐).** 권고: R2-R1의 4슬롯은 한 줄 머리에 들어가므로 본문은 늘지 않는다. 스킬 이관 때 "선례" 슬롯은 09:68 규칙에 따라 제거되므로 스킬 분량에는 영향이 거의 없다.
- **T2 백엔드(R2-M2를 malgn-go 선결 과제로 승격) vs 변경 동결(프레임워크 변경 보류).** 권고: 표준 문서에는 지금 "공백"으로 정직하게 표기한다(결함 정정이라 동결 대상이 아니다). malgn-go 수정은 선결 4번째 후보로 대표 판단에 올린다.

## 잘 된 점
- **1차 지적의 반영 정확도가 높다**: Major 14건 중 13건이 줄 단위로 해소됐다. 정정한 인용(`helper_test.go:157/:163`, `dao_rule_test.go:47`, `gocheck.go:106-110,153-154`)이 모두 실물과 맞는다. 원천 보고서(millescan.md·SYNTHESIS:121)도 같은 라운드에 고쳤다. 변경이력 원칙(정본과 참조처 동시 정정)을 지켰다.
- **보안 보강의 근거 품질**: GO-SEC-04~08의 근거 12건이 모두 일치한다. 세션 수명값은 저장소별 실제 상수를 그대로 옮겼다.
- **ID 체계**: 105+9개, 중복 0, 끊긴 참조 0이다. 08:35-36의 CLAUDE.md 예시 형식(`[ID] … — 대신 … (강제: …)`)은 AI가 바로 복사할 수 있는 좋은 모범이다(R2-M1의 범위 문구만 고치면 된다).
- **외부 자료 판단**: sqlc 사실 판정이 공식 문서와 정확히 맞는다. sqlx 계열 API를 걸러낸 근거(생성물 diff·컴파일 타입 검사 상실)도 타당하다. 10 §3에 "우리에게만 있는 강점"을 따로 정리했다.
- **정직한 공백 표기**: GO-OPS-13 백업, GO-SEC-12 소유권 헬퍼, GO-DB-06 "현재 검사기 없음(규율)", GO-TST-14 "구현 전까지 규율"이 그렇다.

## 평가기준 충족 현황
| 기준 | 관점 | 중요도 | 충족 | 비고 |
|---|---|---|---|---|
| 코드 예제가 인용 API와 일치 | 백엔드 | 필수 | ✓ | M1 해소 |
| 선례가 규칙을 충족 | 백엔드 | 필수 | △ | M2·M4·M6 해소. R2-M2(서비스형 러너) |
| 서비스형 모드·장비형 전제 분리 | 백엔드 | 필수 | ✓ | M5 해소, r2-m3 세부 |
| 새 인용 `파일:줄` 정확(표본 ≥12) | 전원 | 필수 | ✓ | 26건 중 일치 22, 근사 2, 범위 불일치 2 |
| `강제:`가 실재·범위와 일치 | 테스트 | 필수 | ✗ | R2-M1 |
| 규칙마다 강제 또는 규율 표시 | 테스트 | 필수 | ✗ | R2-M3(약 45개 누락) |
| 외부 자료 분리·미승격 | 발산 | 필수 | ✗ | R2-M4 |
| 3곳 이상 보안 기본값 포함 | 보안 | 필수 | ✓ | M11 해소 |
| 스킬 분할이 원천을 덮고 분량 실현 가능 | 발산 | 권장 | △ | 배정은 ✓, bootstrap 분량 ✗(r2-m7) |
| 집계 | — | — | — | Critical 0 · Major 4 · Minor 8 · Nit 6 · Rethink 3 |

## 생략·한계
- `go test`·`malgn check`·`make gate`는 **실행하지 않았다**(읽기 전용 지시). R-TX-EXTERNAL과 러너의 동작은 소스 정적 판독으로 판정했다. 위반 샘플로 실행 확인을 하지는 않았다.
- r2-m2(확정 결정 출처)는 대표 결정 기록(malgnai-hub)을 조회하지 않았다. 확인할 수 없으므로 PM 확인 대상으로 남겼다.
- r2-m4의 "vpn은 IdP 위임"은 원천 보고서(malgn-vpn.md) 서술에 근거했고 vpn 인증 코드는 열지 않았다.
- r2-m7의 분량 실현성(4개 가능)은 추정이다. 실제 압축 시도는 하지 않았다.
- 외부 자료 파일은 grep으로 필요한 줄만 읽었다(신뢰하지 않는 다운로드 파일로 취급했다).
- 화면 리뷰 대상이 아니므로 스크린샷은 없다.
- **실행 액션**: 대상 저장소 수정·커밋·push는 **0건**이다. 이 보고서 1개를 만들었고, 페르소나 4개 파일의 "적용 이력"에 1줄씩 덧붙였으며, INDEX.md 52~55행의 "최근 재사용" 열을 갱신했다. claude-plugins 저장소에도 커밋하지 않았다.

## PM에게 권고
1. **Green 전환 조건**: R2-M1~M4를 수정한다. 넷 다 표기·범위 정정이라 문서 국소 수정이다. 변경 동결 기준으로도 "사실 오류 정정"에 해당한다. 수정 뒤 동일 target_id로 3차를 위임할 때는 재검토 3요소(target_id `go-ai-first-docs-20261127` · 이 보고서 경로 · 리스크 범주 "전역 배포 예정 스킬 원천 — 인증·테넌트·마이그레이션 규칙")를 모두 실어 보낸다. 그러면 축소 모드를 판정할 수 있다.
2. **r2-m2를 먼저 확인한다**: 00 확정 결정 3~8을 대표가 실제로 확정했는지 기록으로 확인한다. 확정하지 않았다면 해당 항목을 미결로 옮긴다. 이 경우 Major로 본다.
3. **원천 보고서 동시 정정**: k-campus.md:39(midtrans 줄번호), SYNTHESIS·10 §3의 마이그레이션 "8곳" 서술.
4. **malgn-go 후보를 대표 판단에 올린다**: 러너 too-new 거부(R2-M2), R-TX-EXTERNAL 확장(R2-M1), 정책 필수 등록 헬퍼(r2-m5). R2-R2처럼 09 §3에 한 표로 모은다.
5. 스킬 이관 계획은 r2-m7·R2-R3대로 bootstrap 배정을 다시 짠 뒤 백로그에 올린다.
