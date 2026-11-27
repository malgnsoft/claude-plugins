# AI-first Go 웹개발 표준(00~09) 3차 리뷰 보고서

리뷰 페르소나 패널(재사용 4명): `personas/persona-go-backend-standard-realist.md`(수렴), `personas/persona-go-web-security-baseline-auditor.md`(수렴), `personas/persona-go-test-gate-engineer.md`(수렴), `personas/persona-ai-agent-first-reader-rethinker.md`(발산)
리뷰 대상: `docs/architecture/go-ai-first/00-README.md` ~ `09-roadmap-and-checklist.md`(10개, 커밋 `1d5b49b` 상태, 작업 트리 변경 없음). 이동된 외부 대조 문서 `docs/analysis/go-survey/external-reference-review.md`는 참조처 정합만 확인했다.
직전 리뷰: `docs/reviewer/review-go-ai-first-docs-r2-20261127.md`(Amber, Critical 0·Major 4)
근거 대조: 실물 저장소 8개(`/Users/hopegiver/workspace/<저장소>`)에서 sed·grep·git grep만 실행했다. 수정은 0건이다. 이 저장소의 `scripts/check-docs.mjs`·`scripts/validate-agent-assets.mjs`·`malgn-agent/knowledge/README.md`도 판독했다.
리뷰 일자: 2026-11-27
종합 판정: 🟢 **Green**: Critical 0, Major 0, Minor 6, Nit 5, Rethink 3
**스킬 작성 착수: 가능.** 단, 두 가지 조건이 붙는다. ① trainer 위임 지시서에 r3-m1·m2·m3을 수용 기준으로 넣는다. ② 신규 스킬·knowledge 신설은 변경 동결 원칙에서 "보류 대상"이고 Sensitive 등급이므로 대표 승인을 먼저 받는다.

## 모드 판정 (재검토 3요소 대조)
- 위임 메시지에 3요소가 모두 있었다. target_id `go-ai-first-docs`, 직전 리뷰 경로, 리스크 범주(보안·DB 마이그레이션·AI 표준 → 스킬 원천)다.
- 풀패널 강제 승격 조건을 대조했다. 직전 Major 4건은 착수 시점에 "해소 주장" 상태였고 확인되지 않았다. 09 §4 스킬 이관 설계에는 직전에 없던 검토 표면이 새로 생겼다. 4차 이상 누적에는 해당하지 않는다.
- 동일 대상 인정 4조건도 대조했다. 7일 이내, 리스크 범주 불변, 파일 실질 중첩은 충족한다. **target_id는 불일치한다.** 1·2차 보고서와 INDEX는 `go-ai-first-docs-20261127`로 적었고, 이번 위임은 `go-ai-first-docs`다.
- 결론: **축소 모드를 쓰지 않고 풀패널로 처리했다.** 기존 4명을 재사용했고, 그중 발산형이 1명이다. 실제 작업량은 위임 필수 1~5 범위로 한정했다. PM은 다음 위임부터 target_id를 하나로 고정한다(n5).

## 페르소나 재사용 판정 (산출물 게이트)
착수 전에 `docs/reviewer/personas/INDEX.md` 52~55행의 역할개념 열을 확인했다. 이번 표면(2차 지적 해소 대조, 새 인용 표본, 정리 과정의 이유 손실, 스킬 이관 설계의 저장소 규약 적합성, ID·표시 정합)은 모두 기존 4명의 역할개념 안에 있다. 그래서 신규 페르소나는 0명이다. 각 파일의 "적용 이력"에 3차 항목 1줄을 덧붙였고 INDEX의 "최근 재사용" 열을 갱신했다. 6대 요소 본문은 수정하지 않았다.

| 페르소나 | 판정 | 사유 |
|---|---|---|
| persona-go-backend-standard-realist | 재사용 | R2-M2(러너 too-new) 해소와 새 인용(sqlcheck·러너·SQLite·importcheck)을 실물로 대조하는 일이 역할개념 그대로다 |
| persona-go-web-security-baseline-auditor | 재사용 | 세션 회전(session.go), 웹훅(midtrans), 이미지 하드닝(Dockerfile) 인용 대조가 이 역할개념의 연장이다 |
| persona-go-test-gate-engineer | 재사용 | 강제 표시의 실재성·누락, 그리고 check-assets·check-docs가 이관 결과를 실제로 FAIL시키는지가 "판정 주체 실재" 질문과 같다 |
| persona-ai-agent-first-reader-rethinker (발산) | 재사용 | 스킬 이관 설계의 실행 가능성과 분할 구조 재고는 이 페르소나의 2차 R2-R3 연장이다 |

## 요약 (2분 규칙)
- **2차 Major 4건과 M7(c)는 모두 해소됐다.** 문서와 코드 실물로 대조했다.
  - R-TX-EXTERNAL은 `강제(부분)`으로 범위가 정확해졌다.
  - GO-TST-18은 `(제안)`으로 바뀌었다.
  - 서비스형 러너의 too-new 거부는 "공백"으로 명시됐고 선결 4로 등록됐다.
  - 강제 표시가 빠진 규칙은 105개 중 0건이다.
  - 외부 자료 표지가 통일됐고 09 체크리스트의 외부 항목에도 표시가 붙었다.
  - 확정 결정은 GO-DB-01 하나만 남기고 나머지는 `권고 채택`으로 바로잡았다. SYNTHESIS §8과도 일치한다.
- **새 인용 18건을 표본 대조했다.** 18건 모두 일치한다(그중 1건은 줄 범위 근사).
- **정리 과정에서 이유가 지워진 곳은 사실상 없다.** 삭제된 줄을 diff로 전수 확인했다. 사고 사례는 거의 모두 현재형으로 다시 적혀 있다. 이유를 잃은 곳은 미결 4의 사유 1건이다. 원래부터 이유가 없던 GO-DB-07도 함께 지적했다(r3-m5).
- **09 §4 이관 설계는 실행할 수 있다.** 다만 이 저장소의 검사기가 그대로 FAIL을 낼 빈칸이 셋 있다(r3-m1~m3).
  - knowledge 8파일 중 어느 스킬이 어느 파일을 Read하는지 매핑이 없다. 매핑이 없으면 `KNOWLEDGE_ORPHAN` ERROR가 난다.
  - 개수 갱신 대상이 knowledge 하나로만 적혀 있다. 실제로는 skills 개수와 설치자 문서 3곳도 갱신해야 한다.
  - "저장소 이름 금지"가 malgn-go·`malgn check`까지 지우게 읽힌다.
  - 스킬 크기 4~8KB는 실측 추정으로 현실적이다.

## 1. 2차 Major 4건 + M7(c) 해소 대조 (필수 1)
| # | 해소 | 문서 위치(현재) | 실물 확인(명령·결과) |
|---|---|---|---|
| R2-M1(a) R-TX-EXTERNAL 범위 | ✅ | 03:19-24 GO-DB-07, 08:32 CLAUDE.md 예시, 09:23·68 | `sed -n 165,215p`·`280-301p malgn-go/internal/check/gocheck.go`를 확인했다. 176-177행 `c.external(n) != "" && insideTx(c, stack)`에서, `external`은 `httpFuncs`(Get·Post·PostForm·Head·NewRequest·NewRequestWithContext), `clientFuncs`(Do 등, `isClient`), `osFuncs`(Open·OpenFile·Create·ReadFile·WriteFile)만 본다. `insideTx`(285-301)는 `malgn.Tx` 호출의 `Args[1] == lit`, 곧 직접 넘긴 FuncLit만 본다. 문서의 "강제(부분)"과 탐지 목록·규율 잔여(LLM·smtp·exec·인터페이스·이름 있는 fn)가 코드와 줄 단위로 일치한다. 08:32 예시도 같은 범위로 고쳐졌다. 09 §3 검사기 후보 표에 "R-TX-EXTERNAL 확장"이 있다 |
| R2-M1(b) GO-TST-18 | ✅ | 06:40-47 | 머리 표시가 `(제안) (외부 자료, 미검증)`이다. 본문은 "강제 후보 … 판정기는 GO-TST-14의 `verify-meta`이고, 아직 없다"이다. 00:21의 "지금 실재하는 것만"과 충돌하지 않는다 |
| R2-M2 서비스형 러너 too-new | ✅ | 03:76-79 GO-DB-14 `강제(부분)`, 00:65 지도, 07:68 GO-OPS-12, 09:64 선결 4, external-reference-review.md:34 | `sed -n 95,140p`·`240-272p malgn-go/internal/tenantmigrate/tenantmigrate.go`를 확인했다. `Apply`와 `ApplySchema`는 둘 다 `for _, m := range migs`(바이너리 목록)만 돌고, `applied`에만 있는 버전은 검사하지 않는다. `git grep -niE 'newer\|too new\|unknown migration' -- '*.go'` 결과는 0건이다. 문서의 "[서비스] 공백 … DB에만 있는 버전을 무시"가 정확하다. 장비형 근거도 다시 확인했다. vpn `migrate.go:24-25` `ErrUnknownMigration`, wall `migrate.go:29-30,149` `ErrSchemaTooNew`, vault `internal/database/migrate.go:21` `ErrDatabaseAhead`다. "8곳" 과장은 "장비형 vpn·wall·vault(access는 복원)"로 고쳐졌다 |
| R2-M3 강제 표시 누락 | ✅ | 02~08 전체 | 09:102의 grep(`^- \*\*(GO-…)` 줄에서 `(강제\|규율\|제안` 없음)을 실행한 결과 **0건**이다. 105개 규칙 머리의 첫 괄호를 모두 추출해 눈으로도 확인했다. "강제 사례:"는 0건이고, 그 자리는 `선례:`로 바뀌어 00:24에 정의됐다. 남은 표시 품질 문제는 r3-m4(선례 혼입)와 r3-m6(형태별 부분 강제)다 |
| R2-M4 외부 자료 표지 | ✅ | 02:16·18·32·74, 04:13, 06:32·40, 08:7·25·39, 09:15·29·31·46 | 본문 표지는 `(외부 자료, 미검증)` 한 형태로 통일됐다. external-reference-review.md §1의 8행 반영처를 모두 대조했다. GO-TST-17·18, GO-WF-09, GO-ST-10·11, GO-API-02, GO-ST-07 표 열, GO-WF-02, GO-WF-06 하위 줄, 미결 5 절충안에 표지가 있다. 09 체크리스트의 2차 지적 3줄(09:29 래칫·예외, 09:31 modules.md, 09:46 래칫)에도 `(제안, 외부)`가 붙었다. 남은 것은 GO-WF-10 한 줄과 09의 약식 표기뿐이다(n3) |
| M7(c) 확정 결정 출처 | ✅ | 00:25-26, 00:31-39 | "확정 결정(변경 금지)"이 "채택된 기본 결정 (권고 채택, 사후 검토)"로 바뀌었다. 확정은 `(확정)` GO-DB-01 하나뿐이라고 명시됐다. SYNTHESIS.md:134-142 §8 제목 "대표가 직접 확정한 것은 1번뿐", 135행 "결정: sqlc + pgx 확정", 136~142행 "권고 채택(사후 검토)"와 일치한다. 정본(SYNTHESIS)과 참조처(00)를 같은 커밋에서 함께 고쳤다 |

2차 Minor·Nit도 표본으로 재확인했다. r2-m1(GO-ST-04·DB-10·SEC-13 → `(제안)`), r2-m3(03:52 R-OWNER·스키마 한정자), r2-m4(05:29 IdP 갈음), r2-m5(04:11 서비스 공백), r2-m6(03:75 복원 범위), r2-m7(09:97-100 크기 문제 2안), r2-m8(05:13-14 회전 범위)이 반영됐다. n1~n6도 반영됐다. 05:53은 `418-421`, 05:25는 "8곳", 02:41은 "다수"로 고쳐졌다. 01:12는 규칙 함수 위치를 가리킨다. 09:19에 CSRF가 들어갔고 GO-DB-07·TST-15·OPS-14에 범위 태그가 붙었다. 07:67은 `:27,32`·`:8`로 고쳐졌다.

## 2. 새 인용 표본 대조 (필수 2 — 1·2차에서 확인하지 않은 18건)
| # | 문서 위치 | 인용 | 실물 확인 | 결과 |
|---|---|---|---|---|
| 1 | 03:52 GO-DB-09 | `sqlcheck.go:21-43` 스키마 한정자 금지 | `checkQuerySQL`(20-28)에 `reTenantID`와 `qualified(...)`가 있고, `checkMigrationSQL`(31-33)과 `qualified`(35-45)에 메시지 "스키마 이름 한정자"가 있다. 쿼리와 마이그레이션 양쪽에 적용된다 | 일치(범위는 20-45 근사) |
| 2 | 03:52 | R-OWNER `gocheck.go:179-180` | `!c.test && isOwnerCall(n) && inHandler(c, stack)` → "HTTP 핸들러에서 .Owner 호출" | 일치 |
| 3 | 01:12 | `sqlcheck.go:10-14` 정규식 | 9-13행이 `reTenantID`·`reQualified`·`reSecret`·`reSubquery`다 | 일치 |
| 4 | 04:11 GO-API-01 | kc `routes.go:67-70` | 주석 "router registers routes only through the helpers below … recorded for the tests that forbid an unguarded /api/v1/me/* or /api/v1/admin/* route" | 일치 |
| 5 | 05:13 GO-SEC-03 | go `session.go:28-52` 회전 | 28-30행 주석 "any session in the request's cookie is deleted (token rotation against fixation), expired sessions … are swept". 46-50행 `DELETE … WHERE token_hash = $1`(요청 쿠키), 51-53행 만료 삭제. 사용자 전체 세션은 삭제하지 않는다 | 일치(r2-m8 서술과도 일치) |
| 6 | 05:53 GO-SEC-14 | kc `midtrans.go:418-421` | 418-420행 "SHA512 signature, constant time … does NOT trust its content: the event is the Status API's answer", 421행 `VerifyAndParseWebhook` | 일치 |
| 7 | 07:67 GO-OPS-12 | cloud Dockerfile `:27,32`, `:8` | 27행 `FROM gcr.io/distroless/static-debian12:nonroot`, 32행 `USER nonroot:nonroot`, 8행 `--read-only --cap-drop=ALL` | 일치 |
| 8 | 03:82 GO-DB-14 | go advisory lock `:102-105` | `pg_advisory_lock($1)`와 `defer … pg_advisory_unlock` | 일치 |
| 9 | 03:79 | vault too-new | `internal/database/migrate.go:21` `ErrDatabaseAhead = "schema_migrations has versions unknown to this binary"` | 일치(2차 때보다 근거가 1곳 늘었다) |
| 10 | 03:66 GO-DB-12 | vpn `migrate.go:68-72` 연번 | `if m.Version != i+1 { … "must be contiguous from 1" }` | 일치 |
| 11 | 03:80 | wall `migrate.go:142-161` 적용 전 판정 | `checkHistory`: too-new, 연번 이력, 체크섬·이름 변조 판정 | 일치 |
| 12 | 03:58 GO-DB-11 | wall `store.go:145` | `!strings.EqualFold(mode, "wal")` → `ErrNotWAL` | 일치 |
| 13 | 03:58 | vault `database.go:143-166` | `verifyPragmas`: WAL·foreign_keys·busy_timeout 되읽기 대조 | 일치 |
| 14 | 02:13 GO-ST-02 | access `rules.go:35-50` | `tools/importcheck/rules.go` 바이너리별 `Direct`/`Linked` 금지 표(tc2-verify·signer·helper·agent·vpnctl·tui·diag·update) | 일치 |
| 15 | 02:48 GO-ST-05 | access `rules.go:76-84`, `:77` | 76행 주석 "store는 … store.ErrNoRows … 내보낸다", 77-80행 `database/sql`·sqlite는 store·migrate만 | 일치 |
| 16 | 04:62 GO-API-11 | access `server.go:375-377` | `internal/console/server.go:374-376` "MaxBytesReader는 쓰지 않는다 — go1.27.3 … GO-2026-6859 … 수정 go1.27.4", `LimitedReader` | 일치(줄 1 차이) |
| 17 | 07:15 GO-OPS-02 | kc `limits.go:37` 90s | `server/internal/httpkit/limits.go:37` `LLMCallTimeout = 90 * time.Second` | 일치 |
| 18 | 06:63 GO-TST-13 | access `ci.sh:38-40` | `scripts/ci.sh:38` "4개 트랙이 동시에 돌리면 부하로 -race 시험이 시간 초과한다" + mkdir 원자 락 | 일치 |

추가로 wall `0008_retention.sql:15` `CHECK (audit_days >= 365)`(05:73, 01:84)도 확인했고 일치한다. 집계: 18건 모두 일치하며, 그중 근사 2건(#1, #16)은 줄 범위가 1~2줄 다르다. 1차에는 30건 중 22건, 2차에는 26건 중 22건이 일치했다. 이번 라운드에는 범위 서술 불일치가 0건이다.

## 3. '정리'로 사라진 이유 점검 (필수 3)
- **방법**: `git diff acd919d 1d5b49b -- docs/architecture/go-ai-first/0*.md`에서 삭제 줄(`^-`) 가운데 사고·사례·때문·이유·우회·적발·유실·FAIL 단언·왕복·시간 초과가 들어간 줄을 전부 뽑았다. 각 줄의 내용이 현재 문서에 다시 적혔는지 대조했다.
- **보존 확인(표본)**:
  - mTLS 헤더 인증 우회: 05:65 "사고:", 01:63.
  - 보존 왕복: 05:74, 01:83.
  - x86 미실행 FAIL 단언 3건과 판정 11차: 06:75, 08:13, 01:38-39.
  - security 리뷰 매 라운드 Major: 08:17.
  - 412 재저장 시 필드 유실: 04:67.
  - `--json` 로그 오염: 07:57.
  - LLM 90s vs 데드라인 30s: 07:15.
  - 3단 경계가 없을 때 쏠린 사례: 02:27-31.
  - 문자열 봉투에 안정 code가 없음: 04:46.
  - 정규식 오탐: 02:46.
  - 공유 워킹트리에서 수정 유실: 08:24.
  - 결정 ID·리뷰 번호(M-03, M-01~14)만 빠졌다. 실패 양상 문장은 남아 있다.
- **이유가 사라진 곳 1건**: 미결 4(00:47)의 사유 "원격 CI가 실제로 도는 곳은 0곳이고, wall은 Actions를 쓸 수 없다"가 삭제됐다. 그래서 임시값 "로컬 게이트와 결과 메타"만 근거 없이 남았다(r3-m5).
- **원래 이유가 없던 고가치 규칙 1건**: GO-DB-07(Tx 안 외부 호출 금지)은 1차 원본(`acd919d` 03:21)에도 이유가 없었다. 검사기 메시지(`gocheck.go:177` "연결·잠금을 쥔 채 기다려 ErrPoolBusy가 남")에는 이유가 있다. 09:79는 knowledge에 "규칙 ID, 이유, 선례 패턴"을 담으라고 하는데, 이 규칙에는 옮길 이유가 없다(r3-m5).
- **약해진 규칙 1건**: 04:62 원본에는 "취약점 우회책에는 사유 주석을 다는 관행만 따른다"는 일반 규칙이 있었다. 지금은 access 사례 서술로 바뀌어 규칙이 사라졌다(n2).

## 4. 지적 사항 (통합)
| # | 심각도 | 관점 | 위치 | 확인방법 | 문제 | 개선안 |
|---|---|---|---|---|---|---|
| r3-m1 | 🟡 | 테스트·발산 | 09:77-95 §4 (1)(2) | `scripts/validate-agent-assets.mjs:1421-1432`(`KNOWLEDGE_ORPHAN`은 **ERROR**), `:508-513`(정규식 `knowledge/[A-Za-z0-9_\-/]+\.md`), `:539`(`<…{` 자리 표시자는 형태 검사 제외) | **knowledge 8파일과 스킬 5개의 Read 매핑이 없다.** 09:86은 스킬 본문에 "`${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/<파일>`을 Read"라는 자리 표시자만 둔다. 검사기는 knowledge 파일마다 구체 경로 참조가 1건 이상 있어야 하고, 없으면 ERROR를 낸다. 표에 원천은 적혀 있지만(`domain-go-route-api` ← 04·05 등), 특히 `principles.md`(01)와 `ai-workflow.md`(08 §3~6)는 "각 스킬 머리 2~3줄", "`domain-go-new-repo`와 knowledge가 맡는다"로만 적혀 있어 어느 스킬이 Read하는지 정해지지 않았다. 그대로 만들면 check-assets 기준선(ERROR 0)이 깨진다. 또 표에 **참조 에이전트**(backend-dev·qa-engineer·architect·security 등) 열이 없다. 그래서 `domain-*` 명명 근거(참조 에이전트 수)와 knowledge README 폴더 표의 "대상 에이전트" 열을 채울 수 없다. 참조가 없으면 `SKILL_ORPHAN` WARN이 난다(`:1413-1417`) | §4 표에 "Read하는 knowledge 파일"과 "참조 에이전트" 두 열을 추가한다. knowledge 8파일이 각각 1개 이상의 스킬에 배정됐는지를 수용 기준으로 둔다 |
| r3-m2 | 🟡 | 테스트 | 09:83 | `scripts/check-docs.mjs:79-81`(agents·skills·knowledge 세 개수), `validate-agent-assets.mjs:1496-1510` `COUNT_CLAIMS`(대상 `malgn-agent/README.md`·`plugin.json`·`marketplace.json`), `grep -noE '[0-9]+(종\|개)'` 결과 README 4·5·58·72행, plugin.json 5행 | **개수 갱신 대상이 불완전하다.** 09:83은 "루트 CLAUDE.md의 knowledge 개수"만 적었다. 이관하면 skills가 41에서 46으로, knowledge가 40에서 48로 늘어나므로 다음을 모두 함께 고쳐야 한다. CLAUDE.md의 `skills/ 41종`·`knowledge/ 40개`, `malgn-agent/README.md`(스킬·knowledge 개수), `plugin.json` description, `marketplace.json`(해당 표기가 있으면). 하나라도 빠지면 check-docs exit 1이나 `DOC_COUNT_DRIFT` ERROR(`validate-agent-assets.mjs:1518`)가 난다. marketplace.json에는 현재 스킬·knowledge 개수 표기가 없다. CLAUDE.md "malgn-agent/ 변경 push 전 버전업(plugin.json·marketplace.json·CHANGELOG)"도 §4에 없다 | §4 "옮길 때 지킬 규칙"에 갱신 대상 전체 목록과 `pnpm run check-assets`·`check-docs` 통과를 수용 기준으로 적는다. 버전업은 배포 시점 절차라서 한 줄 포인터만 둔다 |
| r3-m3 | 🟡 | 발산·백엔드 | 09:81 | 03:16-34(`malgn.Tx`·`malgn.DB`), 03:19 R-TX-EXTERNAL, 08:32 예시 대조 | **"저장소 이름은 쓰지 않는다"를 글자 그대로 적용하면 규칙이 사라진다.** 서비스형 규칙의 주어 자체가 malgn-go API(`malgn.Tx`·`malgn.DB`·`tenantmigrate`)와 `malgn check` 규칙 ID(R-DB-DRIVER·R-TX-EXTERNAL·R-SQL-TENANT·R-OWNER·R-SECRET·R-HEADER·R-RESPONSE)다. 이것을 지우면 GO-DB-06·07·09·14, GO-ST-05 등을 실행할 수 없다. 금지해야 하는 것은 **선례로 인용한 앱 저장소 이름과 그 `파일:줄`**이지, 표준이 강제하는 프레임워크·검사기 이름이 아니다. CLAUDE.md 식별자 규칙의 스코프 판정도 "설치 직원이 조회할 수 있는가"다. malgn-go를 소비하는 직원은 그 API를 조회할 수 있다 | 09:81을 "선례 앱 저장소(kc·cloud·scan·vpn·wall·vault·access) 이름과 그 `파일:줄`은 쓰지 않는다. 표준이 요구하는 프레임워크(malgn-go)·도구(`malgn check`)·검사기 규칙 ID는 남긴다"로 범위를 정한다. 경계 사례(GO-2026-6859 같은 공개 취약점 ID는 외부 사실이라 남김)도 1줄 덧붙인다 |
| r3-m4 | 🟡 | 테스트 | 02:13 GO-ST-02, 02:40 GO-ST-05, 03:4 GO-DB-01, 03:58 GO-DB-11, 03:66 GO-DB-12, 03:67 GO-DB-13, 03:83 GO-DB-15, 06:8 GO-TST-03, 07:45 GO-OPS-09 | 규칙 머리 `(강제…)` 괄호 안에서 저장소 약칭을 grep한 결과 9건 | **강제 슬롯 안에 선례가 섞여 있다.** 00:24는 "`선례:`는 강제 수단과 구분해서 적는다"이고 00:21은 "지금 실재하는 검사기·테스트·기동 거부"다. 그런데 예를 들어 GO-DB-15 `(강제: vault frozen_test.go)`는 새 저장소에서 실재하지 않는 타 저장소 파일을 강제 수단으로 적었다. AI가 08:30("강제 표시도 이 표준을 그대로 따른다")대로 새 저장소 CLAUDE.md를 만들면 이 괄호를 복사해 "강제"를 사실과 다르게 적게 된다. 9건 모두 수단(기동 거부·동결 테스트·diff 게이트·importcheck)은 읽어 낼 수 있다. 그리고 r3-m3대로 이관하면 저장소명이 빠지면서 자연히 정리된다. 그래서 Minor로 둔다 | 괄호 안에는 수단만 남기고(`(강제: 마이그레이션 동결 테스트)`) 저장소·`파일:줄`은 `선례:`로 옮긴다. 문서에서 고치지 않더라도 이관 지시서의 수용 기준으로 넣는다 |
| r3-m5 | 🟡 | 발산·백엔드 | 00:47 미결 4, 03:19 GO-DB-07 | §3 diff 대조, `gocheck.go:177` 메시지 | 이유가 없는 규칙 2건(§3 참조). 미결 4는 정리 과정에서 사유를 잃었다. GO-DB-07은 원래 이유가 없었다. 둘 다 09:79·81("이유", "실패 양상을 현재형으로")을 따라 knowledge로 옮길 때 옮길 문장이 없다 | 미결 4에 "원격 CI가 실제로 도는 저장소가 없고 일부 저장소는 원격 러너를 쓸 수 없다"를 현재형으로 복원한다. GO-DB-07에 "Tx가 연결과 잠금을 쥔 채 외부 응답을 기다리면 풀이 고갈된다(ErrPoolBusy)"를 추가한다 |
| r3-m6 | 🟡 | 테스트·백엔드 | 07:45 GO-OPS-09 `[공통] (강제: [서비스] …)`, 05:34 GO-SEC-10 `[공통] (강제: 등록 panic GO-API-01 + …)` | 00:21 정의 대조, 04:11 | **`[공통]` 규칙인데 한 형태에만 강제 수단이 있다.** GO-OPS-09는 강제 수단이 [서비스](malgn-go 헬스 경로 충돌 시 기동 실패)뿐이고 [장비] 쪽은 적혀 있지 않다. GO-SEC-10은 GO-API-01 등록 panic에 기대는데, GO-API-01 자신이 "[서비스] 공백"이다(04:11). 00:21은 "일부만 잡으면 `강제(부분)`"이다 | 두 규칙을 `강제(부분)`으로 바꾸고 빈 쪽을 `규율`로 적는다. GO-SEC-10에는 "[서비스]는 앱 헬퍼를 만들기 전까지 매트릭스 테스트만"을 덧붙인다 |
| n1 | ⚪ | 백엔드 | `docs/analysis/go-survey/SYNTHESIS.md:136`, `external-reference-review.md:15,24` | grep | 참조처가 덜 고쳐졌다. SYNTHESIS는 "선결 3개"인데 09 §3은 선결 4개다(러너 too-new 추가). external-reference-review는 "02 대안 A"라고 하는데 02:32의 현재 이름은 "미결 5 절충안"이다. 24행 "확정 결정은 3단이다(00 결정 5)"는 00의 "권고 채택"과 맞지 않는다. 변경이력 관리 원칙(정본 수정 시 참조처 동시 정정)에 따라 같은 라운드에서 고칠 대상이다 | 세 곳을 현재 문구로 맞춘다 |
| n2 | ⚪ | 보안 | 04:62 GO-API-11 | §3 diff | "취약점 우회책에는 사유 주석을 단다"는 일반 규칙이 사례 서술로 바뀌어 사라졌다 | 규칙 문장 1줄을 복원한다 |
| n3 | ⚪ | 발산 | 08:49 GO-WF-10, 09:6 | external-reference-review.md:9 대조 | GO-WF-10의 "약화 금지" 줄은 외부 반영 항목인데 표지가 없다(GO-TST-18 참조로 대신하고 있다). 09는 00 표지 대신 약식 `(외부)`를 쓴다. 09:6에 정의가 있어 오독되지는 않지만, `(외부 자료, 미검증)`을 grep으로 셀 때 빠진다 | 08:49에 표지를 붙이거나 "GO-TST-18(외부)"로 적는다. 09 §4 대조 항목에 "외부 표지 = external-reference-review §1 반영처" 대조를 넣는다 |
| n4 | ⚪ | 백엔드 | 05:45 GO-SEC-12 `[서비스]` | 원문 | `[서비스]` 규칙 안에 "[장비]는 RBAC와 `HandleSelf`로 처리한다"가 있다. 범위 태그와 내용이 엇갈린다 | 규칙을 `[공통]`으로 올리고 강제를 `[서비스]` 한정으로 적거나, 장비 줄을 GO-SEC-10으로 옮긴다 |
| n5 | ⚪ | 발산 | 위임 메시지 ↔ INDEX.md 52-55행, 2차 보고서 7행 | 대조 | target_id가 `go-ai-first-docs`와 `go-ai-first-docs-20261127` 두 가지로 쓰였다. 동일 대상 인정 조건 중 첫째를 충족하지 못해 축소 모드를 쓸 수 없었다 | 다음 위임부터 `go-ai-first-docs-20261127`로 고정한다(INDEX 기록과 같게) |

(Minor 6 = r3-m1~m6, Nit 5 = n1~n5.)

## 5. 규칙 ID·강제 표시 정합 (필수 5)
- **정의**: `^- \*\*GO-` 줄은 105개다(ST 11, DB 16, API 15, SEC 21, TST 18, OPS 14, WF 10). AIF는 01~09다. **중복 0, 번호 공백 0**이다(접두어마다 1..N 존재를 스크립트로 확인했다).
- **참조**: 02~09와 external-reference-review.md의 모든 `GO-X-nn` 참조를 펼쳐서(`~` 범위와 `·` 열거 포함) 정의 집합과 대조했다. 결과는 **끊긴 참조 0건**이다.
- **강제 표시**: 누락 0건(09:102 grep). 부풀림은 0건이다. R-TX-EXTERNAL, GO-TST-18, GO-DB-14, GO-API-06, GO-SEC-15·17이 모두 `강제(부분)` 또는 `(제안)`으로 실제 범위와 맞는다. 표시 품질 문제는 r3-m4(선례 혼입 9건)와 r3-m6(형태별 부분 2건)이다.
- **검사기 ID**: 본문에 나오는 R-DB-DRIVER·R-RESPONSE·R-TX-EXTERNAL·R-SQL-TENANT·R-OWNER·R-SECRET·R-HEADER 7개가 모두 실재한다(`gocheck.go`·`sqlcheck.go`). R-OWNER는 2차 지적대로 03:52에 들어갔다.
- **장비형/서비스형 분리**:
  - 00:61-68 지도의 3열(공통·서비스형 추가·장비형 추가)과 규칙 범위 태그가 맞는다.
  - 마이그레이션 행이 "서비스형 too-new 거부 공백(선결 4)"과 "장비형 too-new 거부"로 나뉘어 R2-M2와 정합한다.
  - GO-DB-09 모드 표(single·schema·multi)는 sqlcheck 실물과 맞는다. 다만 single 행 "걸릴 일이 없다"는 tenant_id 금지에만 해당한다. single 앱도 쿼리에 스키마 한정자를 쓰면 R-SQL-TENANT에 걸린다(`checkQuerySQL`은 모드와 무관하게 `qualified`를 호출한다). 실해가 없는 서술 정밀도 문제라 기각 표에 적었다.
  - 엇갈림은 n4 1건이다.

## 6. 09 §4 스킬 이관 설계의 실행 가능성 (필수 4)
| 저장소 규약 | 설계 대조 | 판정 |
|---|---|---|
| knowledge `README.md` 참조 경로 규약(5행): 에이전트·스킬 본문은 `${CLAUDE_PLUGIN_ROOT}/knowledge/…`, knowledge 본문 안은 "플러그인 루트 기준"을 말로 적는다 | 09:82와 09:86이 정확히 같은 구분을 쓴다 | ✓ |
| Skill `common-output-storage-and-path-management` §1-2(README가 정본으로 지목함) | 위와 같다. 절별 파일(B안)이었다면 `REF_PLUGIN_ROOT_UNSUBSTITUTED` 함정이 있다(`validate-agent-assets.mjs:552-560`). 권고안이 (A) 색인 스킬이라 피해 간다 | ✓ (A안일 때) |
| CLAUDE.md Architecture "절차·체크리스트 정본은 skills/, 스킬 분량을 넘는 레퍼런스만 knowledge" | 스킬은 ID 체크리스트와 Read 지시, knowledge는 규칙·이유·선례 패턴을 담는다. 규칙 본문이 8파일·약 60KB라 스킬 분량을 넘으므로 knowledge에 두는 것이 맞다 | ✓ |
| CLAUDE.md 제품 본문 식별자·이력 금지 | 09:81이 커밋 해시·RV/T/M 번호·사설 `파일:줄`을 금지한다. 원천에 실재하는 대상은 01:63 `28ec1be`, 05:65 `28ec1be`, 07:57 `0b9f49d`, 01:64·03:56·08:17 RV-492, 01:39·06:75·08:13 T-203이다. 커밋 해시 2개는 `UNRESOLVABLE_ID` 패턴 (A)(C)가 잡지만, RV-·T- 번호는 검사기 패턴에 없어 손으로 지워야 한다. 금지 범위가 넓게 읽히는 문제는 r3-m3 | △ (r3-m3) |
| `check-docs` 개수 대조 | 갱신 대상이 불완전하다(r3-m2) | △ |
| `check-assets` 예산·고아 | 스킬 권고 예산은 25KB(`BUDGET_SKILL_KB`, WARN만)라 4~8KB는 여유가 크다. 고아 knowledge는 ERROR라서 매핑이 필요하다(r3-m1) | △ (r3-m1) |
| description ≤1024자·트리거 | 표에 트리거 열이 있다(`DESC_NO_TRIGGER` 회피 가능) | ✓ |
| 변경 동결·편집 권한 | 09:75가 "trainer 전담, 동결 기간엔 백로그"를 명시한다 | ✓ |

**스킬 크기 4~8KB의 현실성(실측 추정)**: 규칙 머리 줄(ID·범위·표시·한 문장)만 모아 `wc -c`로 쟀다. 이 수치에는 `파일:줄` 인용이 포함돼 있어서, 이관 때 인용을 빼면 더 줄어든다.

| 스킬 | 목표 | 체크리스트 원천 실측 | + 머리(트리거·AIF 2~3줄·Read 지시) 추정 | 판정 |
|---|---|---|---|---|
| domain-go-route-api | 7KB | 04+05 규칙 머리 36개 = 6.3KB | 약 7.5KB | 빠듯하지만 8KB 밴드 안 |
| domain-go-new-repo | 5KB | 09 §1-2 = 3.9KB, 00 결정 = 1.9KB | 약 6.5KB | 목표 초과, 밴드 안 |
| domain-go-schema-change | 6KB | 03 규칙 머리 16개 = 2.4KB | 약 3.5~4KB | 여유(목표가 과하다) |
| domain-go-gates | 5KB | 06 18개 = 2.8KB + 08 §1-2 | 약 4.5KB | 여유 |
| domain-go-ops | 5KB | 07 14개 = 2.1KB | 약 3KB | 여유 |

비교 선례는 `domain-devops-deployment-patterns` SKILL.md 5,047B(색인형)다. 결론적으로 2차 r2-m7의 "bootstrap 25.6KB → 6KB 불가" 문제는 (A) 색인 스킬안으로 해소됐다. knowledge 파일당 9KB 상한도 원천이 5.9~8.8KB라서 인용을 빼면 맞출 수 있다. 다만 원천이 가장 큰 03(8.8KB)과 05(8.7KB)에 r3-m5처럼 이유 문장을 더하면 9KB에 근접한다(미확인 추정치. 실제 이관 본문을 재야 한다).

## 기각된 지적
| 관점 | 지적 요지 | 처리 | 사유 |
|---|---|---|---|
| 백엔드 | GO-DB-09 single 행 "R-SQL-TENANT는 … 걸릴 일이 없다"는 스키마 한정자 검사를 빠뜨려 틀렸다 → 🟡 | 기각 | `sqlcheck.go:20-28`대로 single 앱도 스키마 한정자를 쓰면 걸린다. 그러나 이 오류는 규칙을 더 엄격하게 집행하는 방향이라 AI가 위반을 통과시키는 경로가 없다. 2차에 기각한 것과 같은 성격이다 |
| 테스트 | 09:102 grep은 `(제안`이 규칙 줄 **어디에든** 있으면 통과시키므로 누락 0건은 거짓 음성일 수 있다 → 🟠 | 기각 | 105개 규칙 머리의 **첫 괄호**를 별도로 추출해 확인했다(§5). 모두 강제·규율·제안 중 하나로 시작한다. 검사식이 느슨한 것은 사실이지만 지금 결과는 실물로 맞다. 이관 후 대조 스크립트를 만들 때 고칠 점으로 R3-R1에 흡수했다 |
| 보안 | GO-SEC-08 "외부 IdP 위임 시 MFA 갈음, 이 조건은 미확인"은 근거 없는 완화라 🟠 | 기각 | 완화가 아니라 적용 조건이다. 미확인을 스스로 명시했고(00 정직 표기), 2차 r2-m4 권고 문구와 같다 |
| 발산 | 스킬 5개는 슬라이스 하나(GO-WF-01: 라우트+스펙+마이그레이션+테스트)에서 동시에 3개가 트리거돼 중복 로드된다 → 🟡 | 강등 → R3-R3 | 재현 근거(실제 트리거 로그)가 없다. 설계 대안 제시로 다룬다 |

## 페르소나별 관점
### Go 시니어 백엔드 표준 현실주의자 — 판정: 🟢 Green
- 2차 핵심 결함(R2-M2)이 정직하게 "공백"으로 바뀌었다. 장비형 근거(vault `ErrDatabaseAhead`)를 실물로 1곳 더 확인했다.
- 새 인용 18건이 모두 실물과 맞는다. 03 예제와 R-TX-EXTERNAL 범위 서술은 그대로 복사해도 사실과 어긋나지 않는다.
- 남은 것은 r3-m3(이관 때 malgn-go 이름 보존)과 r3-m5(GO-DB-07 이유)다.

### Go 웹 보안 기본값 감사관 — 판정: 🟢 Green
- 세션 회전 범위(r2-m8)가 session.go 주석·SQL과 정확히 일치한다. 웹훅 상수시간 검증·본문 불신, 이미지 하드닝 인용도 맞다.
- 보안 규칙 21개 모두에 표시가 있다. 강제 표시 과장도 없다.
- 남은 것은 n2(취약점 우회 사유 주석 규칙 복원)와 n4(GO-SEC-12 범위 태그)뿐이다.

### Go 테스트·게이트 엔지니어 — 판정: 🟢 Green
- 00:21의 표기 계약을 문서가 지킨다. 누락 0, 부풀림 0, ID 중복 0, 끊긴 참조 0이다.
- 이관 단계의 판정 주체도 확인했다. check-assets는 고아 knowledge를 ERROR로, check-docs는 개수 불일치를 exit 1로 FAIL시킨다. 그래서 r3-m1·m2는 조용히 새는 결함이 아니라 첫 실행에서 드러나는 결함이다. 그렇더라도 설계에 적어 두지 않으면 trainer가 왕복한다.

### 표준을 처음 받는 AI 에이전트(발산형) — 판정: 🔵 (RAG 미적용)
- "새 서비스형 저장소" 시뮬레이션: 2차에 막혔던 네 지점이 모두 풀렸다. 모듈 README가 제안·외부 항목인지, GO-SEC-04의 표시, Tx 안 LLM 호출 검사 여부, 롤백 시 스키마 버전 문제다. 09 §1을 끝까지 따라갈 수 있다.
- "스킬로 옮기기" 시뮬레이션: knowledge 8파일을 만든 직후 check-assets에서 `principles.md`·`ai-workflow.md`가 고아 ERROR로 걸릴 것으로 보인다(r3-m1). malgn-go 이름 금지 문구에서도 멈칫하게 된다(r3-m3).

## 구조적 제언 (Rethink) — 발산형 페르소나 🔵
| # | 현재 구조 | 제안 구조 | 왜 더 나은가 | 예상 비용/리스크 |
|---|---|---|---|---|
| R3-R1 | 09:101-104 이관 전 대조는 grep 1줄과 산문 2줄 `(제안)`이다. 스킬 체크리스트 줄과 knowledge 규칙 머리가 따로 손으로 작성된다 | 규칙 머리 형식(`- **ID [범위]** (표시) 한 문장`)은 이미 기계 파싱이 가능하다(§5 스크립트가 실증했다). 그래서 **`scripts/`에 대조 스크립트 하나**를 둔다. 스크립트는 knowledge의 ID 집합과 스킬의 ID 집합이 같은지, 첫 괄호 표시, `(외부 자료, 미검증)` 수와 반영처가 맞는지를 확인한다. 가능하면 스킬 체크리스트 줄을 knowledge 머리에서 **생성**한다 | 정본 1곳 원칙이 손 규율에서 기계 강제로 바뀐다. 이 표준 자신의 철학(00:6 "부탁하지 말고 실패하게")을 이관물에 적용하는 것이다. `scripts/`는 배포되지 않고 PM이 편집할 수 있는 영역이라 변경 동결과 편집 권한 경계에 걸리지 않는다 | 스크립트 1개(미확인 추정치: 100~150줄. 근거: check-docs.mjs 126줄이 같은 형태의 개수 대조다) |
| R3-R2 | 이관 수용 기준이 크기·정적 검사뿐이다 | 저장소 원칙 "1순위 성능"에 맞춰 골든 케이스 1~2개(예: "서비스형에 인증 라우트 + 마이그레이션 추가")를 스킬이 있을 때와 없을 때로 돌린다. 산출물이 GO-API-01·GO-DB-07·GO-DB-14를 지키는지 본다. 실행기는 `eval:golden`(유료·옵트인) | "줄었다/들어갔다"가 아니라 "AI가 실제로 규칙을 지키게 됐나"를 증명한다. 저장소의 업그레이드 원칙이 요구하는 검증 질문이다 | 유료 실행이므로 대표 승인이 필요하다. 케이스 작성 비용 |
| R3-R3 | 트리거 단위 스킬 5개(route-api·schema-change·gates 등) | GO-WF-01 슬라이스는 라우트·스펙·마이그레이션·테스트를 한 번에 다루므로 3개가 동시에 트리거될 수 있다. 대안: 스킬을 3개(`domain-go-new-repo`, `domain-go-slice`(라우트+스키마+게이트 체크리스트), `domain-go-ops`)로 묶고, knowledge Read는 상황별 분기로 둔다 | 같은 작업에서 description 라우팅이 갈리지 않는다. 스킬 수 증가(41→46)에 따른 상시 description 비용도 줄어든다(41→44) | 트리거 실측 근거가 없다(기각 표 4행). R3-R2 골든 실행으로 트리거 겹침을 먼저 관찰한 뒤 정한다 |

## 트레이드오프 (페르소나 간 충돌)
- **T1 테스트 엔지니어(r3-m4를 문서에서 지금 고친다) vs 백엔드(이관 때 저장소명이 빠지며 자연히 정리된다).** 권고: 문서 원천은 사내 근거 문서라서 선례 표기가 유용하다. 강제 괄호에서 선례를 빼 `선례:`로 옮기는 정정은 1회 국소 수정이라 지금 해도 된다. 비용이 걱정되면 이관 지시서의 수용 기준으로만 넣어도 결과는 같다.
- **T2 발산형(R3-R3 스킬 3개) vs 09 §4(5개).** 권고: 지금은 5개 안을 유지하고 R3-R2로 트리거 겹침을 관찰한 뒤 정한다. 근거 없이 구조를 바꾸지 않는다(변경 동결).

## 잘 된 점
- **지적 반영 정확도**: 2차 Major 4건과 M7(c)가 코드 줄 단위로 맞게 고쳐졌다. R-TX-EXTERNAL 탐지 목록(03:21-23)은 `httpFuncs`·`clientFuncs`·`osFuncs` 맵과 항목까지 같다.
- **정직한 공백 표기의 확장**: 서비스형 러너 too-new(03:79·00:65·07:68·09:64)와 등록 헬퍼(04:11)를 공백으로 적었다. 공백마다 해결 경로(09 §3 선결·검사기 후보)를 연결했다.
- **정본과 참조처 동시 정정**: 00의 결정 지위를 고치면서 SYNTHESIS §8과 k-campus.md:39(midtrans 줄번호)를 같은 커밋에서 고쳤다.
- **정리하면서도 이유를 지켰다**: 경위 서술을 대량으로 걷어냈지만 사고 사례를 현재형 실패 양상으로 거의 모두 남겼다(§3). 제품 본문 이관 규칙(09:81)을 원천 단계에서 미리 연습한 셈이다.
- **이관 설계의 규약 이해**: knowledge 안과 스킬 본문의 경로 표기 차이, 절별 파일의 변수 미치환 함정, trainer 전담과 동결을 정확히 짚었다. (B)안을 기각한 근거(같은 규칙이 두 벌로 생김)도 타당하다.

## 평가기준 충족 현황
| 기준 | 관점 | 중요도 | 충족 | 비고 |
|---|---|---|---|---|
| 2차 Major 해소 | 전원 | 필수 | ✓ | 4/4, M7(c) 포함 |
| 새 인용 `파일:줄` 정확(표본 ≥10) | 전원 | 필수 | ✓ | 18/18, 근사 2 |
| `강제:`가 실재·범위와 일치 | 테스트 | 필수 | ✓ | 부풀림 0. 선례 혼입은 r3-m4 |
| 규칙마다 표시 | 테스트 | 필수 | ✓ | 누락 0/105 |
| 외부 자료 분리·미승격 | 발산 | 필수 | ✓ | n3 잔여 |
| 정리 뒤에도 이유 보존 | 발산 | 필수 | △ | 손실 1, 원래 없음 1(r3-m5) |
| 서비스형·장비형 분리 | 백엔드 | 필수 | ✓ | n4 |
| 이관 설계가 저장소 규약에 맞고 실행 가능 | 발산·테스트 | 필수 | △ | r3-m1~m3(검사기가 첫 실행에서 FAIL로 드러냄) |
| 스킬 크기 현실성 | 발산 | 권장 | ✓ | 실측 추정 3.0~7.5KB |
| 집계 | — | — | — | Critical 0 · Major 0 · Minor 6 · Nit 5 · Rethink 3 |

## 생략·한계
- `go test`·`malgn check`·`make gate`·`pnpm run check-assets`·`check-docs`는 **실행하지 않았다.** 이관 결과물이 아직 없으므로 검사기 동작은 소스 판독으로 예측했다.
- 스킬 크기는 규칙 머리 줄 실측에 머리 부분 추정을 더한 값이다. 실제 이관 본문을 재지 않았다(미확인 추정치).
- `scan noskip_test.go` 세부는 문서 스스로 "세부 미확인"으로 둔 채다. 이번에도 열지 않았다.
- 외부 자료 원본(`Downloads/CLAUDE.md`)은 다시 열지 않았다. 반영 매핑은 external-reference-review.md §1과 본문 표지를 대조하는 데 그쳤다(2차에 원문 대조를 마쳤다).
- 화면 리뷰 대상이 아니므로 스크린샷은 없다.
- **실행 액션**: 대상 저장소 8개의 수정·커밋·push는 **0건**이다. 이 보고서 1개를 새로 만들었다. 페르소나 4개 파일의 "적용 이력"에 1줄씩 덧붙였고, `docs/reviewer/personas/INDEX.md` 52~55행의 "최근 재사용" 열을 갱신했다. claude-plugins 저장소에는 커밋하지 않았다.

## PM에게 권고
1. **Green이다. 스킬 작성에 착수할 수 있다.** 다만 신규 스킬 5개와 knowledge 8개 신설은 변경 동결 원칙의 "보류 대상(신규 스킬 신설)"이고 Sensitive 등급이다. 그러므로 착수 전에 대표 승인을 받는다(PM 단독 승인 불가).
2. trainer 위임 지시서의 **수용 기준**에 다음을 넣는다. 설계 문안이 아니라 참이어야 하는 상태로 적는다.
   - knowledge 8파일이 각각 스킬 1개 이상에서 구체 경로로 Read되고, 참조 에이전트가 정해져 있다(r3-m1).
   - check-assets ERROR 0, check-docs 통과. skills·knowledge 개수 표기 5곳이 모두 실측과 일치한다(r3-m2).
   - malgn-go·`malgn check`·검사기 ID는 남기고, 선례 앱 저장소명·`파일:줄`·RV/T/M 번호·커밋 해시는 0건이다(r3-m3·m4).
   - 규칙마다 이유가 1문장 이상 있다(r3-m5).
3. 이관 전에 원천 문서에서 고칠 것은 r3-m5(이유 2건 복원), r3-m6(부분 강제 2건), n1~n4다. 모두 1~2줄 국소 정정이라 결함 정정으로 바로 처리한다(백로그 등재 대상 아님).
4. R3-R1(ID 대조 스크립트)은 `scripts/`라서 PM이 직접 처리할 수 있다. 이관 위임과 같은 라운드에 두면 r3-m1·m2·m4 확인이 자동화된다.
5. 다음 위임부터 target_id를 `go-ai-first-docs-20261127`로 고정한다(n5). 그래야 이관 결과물을 리뷰할 때 동일 대상 축소 판정을 할 수 있다. 다만 이관 결과물은 대상 파일이 바뀌므로(knowledge·skills) 리스크 범주를 유지하더라도 최초 리뷰로 다룰 가능성이 높다.
