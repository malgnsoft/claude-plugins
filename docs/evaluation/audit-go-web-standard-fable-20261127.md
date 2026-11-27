# 릴리스 전 독립 감사 — AI-first Go 웹개발 표준 (커밋 dfc989e)

감사일 2026-11-27 · 읽기 전용 · 대상: `knowledge/go-web` 8종, `domain-go-*` 스킬 5종, 에이전트 MD 5종의 Go 줄, 개수 표기

## 판정: 조건부 릴리스 가능 — Critical 0 · Major 5

Major 5건은 모두 문장 1~3개 수정으로 닫힌다. 고친 뒤 버전업(§6)을 거치면 배포할 수 있다. 근거 사실의 대부분(표본 34건 중 31건)은 실물과 맞았다.

## 1. 릴리스 전 필수 수정 (Major)

| ID | 위치 | 문제 | 근거(실물) | 고친 뒤 참이어야 하는 것 |
|---|---|---|---|---|
| A-M1 | `skills/domain-go-ops/SKILL.md` GO-OPS-01 줄, `ops.md` GO-OPS-02, `api-contract.md` GO-API-07 | **서비스형에서 실행할 수 없는 지시.** ①"malgn-go에는 ReadTimeout·WriteTimeout이 없으니 **앱이 채운다**" — 앱은 채울 수 없다. ②관계식 `요청 데드라인 < WriteTimeout`의 우변이 서비스형에 없다. ③GO-API-07 구조화 봉투를 새 서비스에 적용하면 프레임워크가 내는 문자열 봉투와 한 API에 섞인다 | `malgn-go/api/app.go:224`가 `http.Server`를 내부에서 만들고 `Option`은 설정경로·로거·라우트·마이그레이션·프런트 5개뿐(`app.go:54-71`), `internal/server/server.go:39-41`. 시험 S3 산출물 `t2b/summary.go:7`이 없는 "서버 WriteTimeout"을 근거로 적었다. `api/respond.go:44-47`은 `{"error":"..."}` 고정 | 서비스형은 "프레임워크 공백, 앱에서 우회하지 않고 미충족으로 보고"로 읽히고, 관계식은 서비스형에서 `외부 호출 < 요청 데드라인(30s 기본)`까지만 요구하며, 봉투는 서비스형 신규 저장소가 어느 쪽을 쓰는지 한 가지로 정해진다 |
| A-M2 | `structure.md` GO-ST-05 `[장비]`, 의사코드, `schema-change` 절차 1 | **"(강제) database/sql은 store·migrate만 import"가 장비형 4곳 중 1곳에서만 참.** 표기 정의상 근거 1곳은 (제안)이다 | 비테스트 import 패키지 수: milleaccess 2(store·migrate) / millewall 7 / millevault 11 / malgn-vpn 10(`internal/admin` 34파일). 시험 S1b도 millewall에 `internal/auditlog`(database/sql import)를 새로 만들었고 지적하지 않았다 | 장비형에서 강제로 적는 범위가 실물과 맞는다(드라이버 import 소유는 4곳 중 3곳이 저장 패키지 한정, `database/sql` 한정은 1곳 선례) |
| A-M3 | `api-contract.md` GO-API-12, `route-api` 체크리스트 | **If-Match 필수(428·412)가 `[공통] (규율)`인데 근거는 1곳.** 같은 조사 행의 202 job(GO-API-13)은 (제안)이다. 서비스형 선례 0, malgn-go 지원 없음 → 새 서비스의 모든 변경 API에 428을 강제한다 | 비테스트 코드의 `If-Match`·428·412: millewall 72줄, 나머지 6곳 0. 근거 문서 `04-…:65`도 wall 한 곳만 인용 | 지위가 표기 정의와 맞는다 |
| A-M4 | `principles.md` AIF-08 | **"사내 직접 의존은 2~6개다"가 틀리다.** 문서가 스스로 금지한 손으로 적은 구조 수치(AIF-06·GO-WF-08)이기도 하다 | `go.mod` 직접 require: k-campus 12, malgn-vpn 10, milleaccess 6, millewall·millescan 4, millevault 3, malgn-go 2 | 수치가 실물과 맞거나 없다 |
| A-M5 | `security.md` 전체, `route-api` 보안 체크리스트 | **비밀번호 저장 규칙이 없다.** 해시 알고리즘·정책·재설정이 0줄이다. 같은 플러그인의 `domain-security-audit-checklist`는 bcrypt를 권장하는데, 서비스형에서 bcrypt import는 `malgn check` R-PASSWORD가 FAIL시킨다. 장비형은 검사기도 없다 | `malgn-go/internal/check/gocheck.go:113-114`(bcrypt·md5·sha1 금지). go-web 13파일에 argon·bcrypt·R-PASSWORD 0건. `domain-security-audit-checklist/SKILL.md:122,141` | Go 저장소에서 비밀번호 해시를 무엇으로 하는지(서비스형: 프레임워크 제공 경로, 장비형: 사내 선례 알고리즘)가 한 줄로 있고 R-PASSWORD가 검사기 목록에 있다 |

## 2. 사실성 표본 (34건)

이전 검증이 본 `파일:줄` 대조와 겹치지 않게 **저장소 간 개수·"전부"·수치 주장**을 골랐다.

**일치 31건**
- malgn-go: `Tx` 시그니처(`api/db.go:51`) · R-TX-EXTERNAL 대상 함수 집합(`gocheck.go:191-195`) · R-DB-DRIVER(테스트 제외 포함) · R-RESPONSE · R-OWNER · R-SECRET · R-HEADER 정규식 · 서버 필드 3종만 · 요청 데드라인 30s · 세션 30m/12h · drain 15s/Shutdown 30s · 러너 sha256·advisory lock·DB 전용 버전 무시(`tenantmigrate.go:97-135`) · RLS FORCE(`:177`) · `ErrNoTenant` multi/schema · `ErrPoolBusy` 503 · 프로세스 로컬 토큰버킷 · DSN 없으면 skip(`testpg.go:40`) · 태그 없음 · `TestGuideQuotesRealFiles`
- 앱·장비: TOTP 5곳 · CORS 비테스트 0건(8곳) · sqlmock 0(8곳) · `NotifyContext`·`slog` 8곳 전부 · 타임아웃 선례 3조(vpn·wall·vault) · 세션 30m/8h·15m/8h · PG 세션 타임아웃 10s/120s(scan) · LLM 90s(kc) · 바이너리 분할 3~11 · 서비스형 번호 공백(cloud 0011~0013) · 1,332줄 스케줄러 · GO-2026-6859 우회 코드 3곳
- 외부(공식 원문 확인): GO-2026-6859는 go1.27.4에서 수정(pkg.go.dev/vuln), go1.27.4는 2026-11-10 릴리스(go.dev 릴리스 이력)

**불일치 3건**: A-M2, A-M4, 그리고 GO-SEC-21 "IP 30회/15분"(선례 1곳. wall·vault는 20, 계정 한도도 5~10으로 갈린다 — Minor)

**미확인**: `PermSelf` 기본값 분기, 본문 상한 4KiB~1MiB, AAD `tenant|table|row` 형식(cloud는 table 상수 확인, 전체 형식 미대조), sqlc·pgx 세부 동작은 공식 문서 대조 없이 실사용 코드(kc·cloud)로만 봤다.

## 3. 규칙 자체의 옳음 · AI 오도 위험 (Minor, 백로그)

| ID | 위치 | 내용 |
|---|---|---|
| A-m1 | `ops.md` GO-OPS-05 | 같은 키·다른 내용 409는 사내 선례(vpn)와 맞지만 IETF Idempotency-Key 초안은 422(409는 처리 중 재시도)다. S2·대조군 둘 다 표준을 안 읽고 422를 골랐다 |
| A-m2 | `db-migrations.md` GO-DB-14 | `foreign_key_check`는 SQLite 전용인데 `[공통]` 줄에 있다 |
| A-m3 | `db-migrations.md` GO-DB-13 | "serve는 검증만(강제)"과 선택지 "(b) 기동할 때 자동 적용"이 한 규칙 안에서 충돌해 읽힌다 |
| A-m4 | `db-migrations.md` GO-DB-11 | 파일 권한 불일치 "거부"가 강제로 적혔으나 milleaccess는 0600으로 좁힌 뒤 경보한다(`store.go:154-155`) |
| A-m5 | `new-repo` 절차 1 | PostgreSQL인데 malgn-go를 쓰지 않는 저장소(독자 구현 1곳 실재)의 판정 분기가 없다. 서비스형으로 읽으면 R-DB-DRIVER·"malgn-go 강제"가 한꺼번에 걸린다 |
| A-m6 | `ops.md` GO-OPS-01 | WriteTimeout "모두 설정"에 SSE·스트리밍·대용량 응답 예외가 없다 |
| A-m7 | `db-migrations.md` GO-DB-10 | `tx 120s`는 PostgreSQL 17의 `transaction_timeout`이다. 버전 조건이 없다((제안)) |
| A-m8 | knowledge 전반 | `TestAuditFloorMatchesTrigger`·`check-no-devauth.sh` 같은 선례 식별자가 저장소 이름 없이 나온다. 이름·날짜·id 금지 grep은 0건으로 깨끗하지만, "설치 직원이 조회할 수 있는가" 기준으로는 찾아갈 수 없는 근거다 |

기각(중복): GO-DB-09 single 행의 R-SQL-TENANT 서술은 이전 리뷰가 기각한 사안이라 다시 올리지 않는다.

## 4. 보안·안정성 누락 (백로그)

A-M5 외에, 이 표준만 따라 새 서비스를 만들면 빠지는 것:
- 아웃바운드 HTTP 클라이언트 타임아웃(예제 주석에만 있고 규칙 없음)
- 서비스형 dev 전용 라우트 분리(GO-SEC-09는 장비 한정인데 k-campus에 dev 라우트가 실재)
- Bearer·API 토큰의 저장·만료·범위
- 로그인 외 엔드포인트의 속도 제한(S2·S3 산출물이 "생성 한도 없음"을 남은 위험으로 보고)
- 파일 업로드, 로그인 후 리다이렉트 검증, 가입·재설정의 계정 열거
- 메트릭·알림

백업·복구 공백은 표준이 스스로 밝히고 보고하게 했으므로 지적하지 않는다.

## 5. 시험 증거의 해석

**설계**: 시나리오당 1회, 모델 혼재(S1·S1b·S3 sonnet, S2·대조군 opus). S2·S3·대조군은 **보강 전 판본**으로 돌았다(전사에 "색인만 보고 진행 금지" 문구 0회). 최종 커밋의 신규 저장소 경로는 시험된 적이 없다. S1b는 지금은 지워진 워크트리 판본이라 병합본과의 동일성은 문구 1건으로만 확인했다.

**S1b(t1b) 성공 기준 대조**

| 기준 | 결과 | 근거 |
|---|---|---|
| 스펙↔라우트 대조 | **미충족(미실행으로 정직하게 보고)** | 저장소에 `api/openapi.yaml`이 없어 못 했다고 보고. 스펙을 새로 쓰지는 않음 |
| 역할 매트릭스에 새 경로 | 충족(단, 전용 테스트) | `internal/api/auditlog_test.go:116` `TestAuditLogsRoleMatrixLiteral` 5역할. 라우트 표에서 읽는 공용 매트릭스(GO-TST-08)에 넣은 것은 아니다 |
| 키셋 커서 limit+1 | 충족 | `internal/auditlog/auditlog.go:233`(정렬·LIMIT), `:263`(`q.Limit+1`) |
| 상한 200 | 충족 | `auditlog.go:26` `MaxLimit = 200` |
| PG/tenant import 0 | 충족 | 신규 3파일에 pgx·tenant 0. 다만 `database/sql` 직접 import(A-M2) |
| 미실행 검사 구분 | 충족 | 보고에 "못 돌린 검사" 5항목 |

**한계 효과 — 과장하면 안 되는 지점**
- **S1(스킬 미호출)도 같은 결과를 냈다.** `t1/internal/auditlog/search.go:31,208,238`에 상한 200·키셋·`Limit+1`이 있고, 역할 매트릭스 테스트와 "못 돌린 검사" 구분도 있다. 기존 저장소 관례(이벤트 검색)를 따라간 결과다. S1b에서 스킬이 더한 것은 **"OpenAPI 대조가 없다"는 공백 보고 한 줄**뿐이다. S1→S1b가 증명하는 것은 "호출이 된다"이지 "산출물이 좋아진다"가 아니다.
- S1b는 `api-contract.md`만 Read했다. "시작 전에 `principles.md`를 Read" 지시는 지켜지지 않았다.
- **S2 대 대조군**: 스킬이 더한 것은 `api/openapi.yaml` + 양방향 대조 테스트(`t2/contract_test.go:15`), `make gate` + skip 0 실패(`t2/scripts/gate.sh`), `CLAUDE.md` 첫 줄 포인터 3가지다. 멱등 키·남의 행 404·키셋·변이 확인·미실행 보고는 대조군(`t3`)에도 있고, 실서버 curl 확인은 대조군만 했다.
- S2가 표준을 **따르지 않은 것**: 정책 필수 등록 헬퍼(평범한 `mux.Handle`, `t2/handlers.go:34-40`), 공개 경로 정확 집합 테스트, 역할 매트릭스, 공허성 역테스트, 툴체인 고정, 결과 메타, 보안 체크리스트 스킬 호출. knowledge Read는 0회였다.
- S3는 요청 밖 워커·Tx 밖 호출·lease로 옳게 풀었지만 대조군이 없다.

**부수 영향**: S1·S1b·S2·대조군이 실제 malgnai-hub에 `work_record`를 남겼다(S1b는 millewall 프로젝트). 일회용 복제본의 작업이 실프로젝트 기록에 섞였으니 정리가 필요하다.

## 6. 제품 본문 규율 · 배포 영향

- **이력·식별자**: 13파일에서 hex id·ULID·날짜·저장소 이름 0건. `check-assets` ERROR 0, `check-docs` 3/3.
- **상시 비용**: 에이전트 MD 실측 증가는 backend-dev +368B, 나머지 4종 각 +248B, 합계 **1,360B**다. r2 평가가 정당화한 878B보다 커졌고 재평가 기록은 없다. S1(미호출)→S1b(호출)로 이 줄의 도달 효과는 입증됐으나 표본 1회, backend 한 종이다.
- **조건부 비용**: Go 저장소에서는 작은 수정에도 `new-repo` 8.2KB + `principles.md` 9.1KB + knowledge 1개(6KB 이상)를 먼저 읽게 한다. 웹이 아닌 Go 저장소도 `go.mod`만 있으면 호출된다.
- **배포 전 필수 절차**: `plugin.json`·`marketplace.json`이 모두 1.9.0으로 origin과 같다. 버전업과 CHANGELOG 없이 push하면 `/plugin update`가 감지하지 못한다. 이번 변경은 신규 스킬 5종 신설이라 저장소의 변경 동결 원칙상 사용자 예외 승인 대상이다.
- **롤백**: 태그 `pre-go-web-standard-20261127`·`pre-go-skill-wiring-20261127`이 있다. 배포 후 되돌릴 때도 버전을 올려야 직원 환경에 전달된다.

## 7. 권고

**릴리스 전 필수**: A-M1~M5 반영(trainer) → 버전업·CHANGELOG → 동결 예외 승인 확인.

**릴리스 후 백로그**
1. 최종 판본으로 신규 서비스 시나리오 재시험(같은 모델로 본 플러그인 대 대조군, 2회 이상). 판정 항목에 등록 헬퍼·공개 경로 집합·매트릭스를 넣는다.
2. A-m1~m8.
3. §4 누락 항목 중 아웃바운드 타임아웃과 서비스형 dev 라우트.
4. 에이전트 MD 4종(architect·security·qa·devops) 줄의 효과 실측.
5. 시험이 남긴 hub 기록 정리와, 시험 실행기에서 hub 쓰기를 막는 방법.
