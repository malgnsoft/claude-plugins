# evaluator 판정 — AI-first Go 웹개발 표준 이관(knowledge/go-web 8종 + domain-go-* 스킬 5종)

- 판정 대상: `malgn-agent/knowledge/go-web/*.md` 8종 · `malgn-agent/skills/domain-go-{new-repo,route-api,schema-change,gates,ops}/SKILL.md` 5종 · 개수 갱신 4파일(`CLAUDE.md`·`malgn-agent/.claude-plugin/plugin.json`·`malgn-agent/README.md`·`malgn-agent/knowledge/README.md`)
- 범위: 워크트리 `.claude/worktrees/agent-a931cd2487d6daad2`, 브랜치 `trainer/go-web-standard-20261127`, 커밋 `d69ae76`, `git diff main..HEAD`(17파일, +972/−8)
- 원천 설계: `docs/architecture/go-ai-first/09-roadmap-and-checklist.md` §4
- 등급: **Sensitive (고정)** — diff에 `malgn-agent/.claude-plugin/plugin.json`이 들어 있다(description 개수 문자열만 바뀌었다). 판정 기준은 바뀐 위치이지 문구의 무게가 아니다.
- 종합: **FAIL(반려). 고칠 것은 2건이고 둘 다 작다.** ①스킬 description 5개가 모두 "300자 내외" 기준을 넘는다(377~426자). ②`ai-workflow.md`에 명령형 체크박스 6줄이 섞여 있다. 그 밖의 문서 체크리스트는 전 항목 PASS다. 규칙 ID 105개와 강제 표시는 원천과 차이가 0이다.
- 이번 위임은 판정만이다 — push·PR·merge는 실행하지 않았다. 저장소와 워크트리도 수정하지 않았다(이 보고서 파일만 새로 만들었다).

기록의 정본 채널은 malgnai-hub(`decision_record` + `agent_score_record`)다. 이 문서는 그 판정의 근거 표를 남기는 사본이다.

**선기대치(diff 열람 전에 적은 것)**: knowledge는 설명형 문체·README 등재·Skill 링크는 정본 선언/범위/안내만. 스킬은 [무엇]-[언제] 구조, 300자 내외, `domain-` 접두어가 도달 2~4개와 맞고, 서로 트리거가 겹치지 않아야 한다. 공통으로는 경로 실재·이식성·hub 정합이 필요하다. 등급은 Standard로 예상했다. 실제로는 diff에 plugin.json이 있어 Sensitive로 바뀌었다.

## 1. 판정 체크리스트

### 공통

| 항목 | 판정 | 실측 근거 |
|---|---|---|
| 경로 실재 | PASS | 본문이 인용하는 knowledge 8경로와 스킬 8개(`domain-go-*` 5개, `domain-backend-api-security`, `domain-devops-deployment-patterns`, `domain-pre-deployment-verification-gate`)를 `test -f`로 확인했다. 전부 OK다. `check-assets`·`check-links`에서도 신규 파일 관련 ERROR/WARN이 0건이고, 집계는 main과 같다(WARN 14 / 12) |
| 이식성 | PASS | `grep -n "/Users/\|~/\.claude"` 13파일 0건 |
| malgnai-hub 정합 | PASS | hub 도구 언급 자체가 0건(미존재 도구 0, 파라미터 해당 없음) |
| 등급 고정 | **Sensitive** | `git diff --name-only`에 `plugin.json`이 포함된다. 다른 항목과 무관하게 merge 금지·사람 승인 필수다 |

### Skill (신규 5종)

| 항목 | 판정 | 근거 |
|---|---|---|
| description 2단 구조 | PASS | 5개 모두 "[무엇] … 체크리스트 — 내용" 뒤에 "[언제] ○○가 △△할 때 사용한다"가 있다 |
| description 길이 300자 내외 | **FAIL** | 문자 수 실측: route-api 377 · schema-change 384 · gates 386 · new-repo 386 · ops 426. 저장소 46개 스킬의 중앙값은 196자인데, **이 5개가 저장소 최장 5개를 전부 차지한다**(ops 426자는 새 최댓값). 5개 합은 1,959자로, 전체 description 10,001자의 20%다. 초과분의 대부분은 트리거어가 아니라 규칙 본문 요약이다(예: ops의 `외부 호출 < 요청 데드라인 < WriteTimeout`, `NotifyContext→readyz 실패→drain→Shutdown`). §3 참조 |
| 접두어(비용 구조) | PASS(주석) | 합산 도달은 **0**이다. ①`agents/*.md` 직접 참조 0 ②knowledge 경유: `knowledge/README.md`만 가리키고 에이전트로 되짚으면 0 ③고정 문자열(`knowledge/go-web/…`) 경유 0. 0은 구간표(5+/2~4/1) 밖이다. 다만 Go 저장소에서만 열리는 비용 구조라 `domain-`이 실제 비용을 과대·과소 표기하지 않는다. 도달 0 자체는 접두어 결함이 아니라 **성능 결함**으로 §3 개선안 3에서 다룬다 |
| 중복 판정 | PASS(주석) | 기존 자산과 80% 이상 겹치는 것은 없다. `domain-backend-api-*`는 Hono/D1, `domain-devops-deployment-patterns`는 스택 일반론이다. 경계는 상호 해명문이 아니라 긍정형으로 섰다 — new-repo description 끝의 "개별 작업이면 …를 연다", route-api의 "스택 무관 원론은 domain-backend-api-security를 함께 본다", ops 본문 :17이 그 예다. 자체 겹침 1건(route-api ↔ gates의 "역할×경로 매트릭스·IDOR")은 오발동이라기보다 동시 발동이다. 두 스킬이 같은 knowledge를 가리키고 체크 문구도 모순되지 않아 해는 작다. 개선안 4로 정리한다 |

### Knowledge (신규 8종)

| 항목 | 판정 | 근거 |
|---|---|---|
| 문체 설명형 | **FAIL(경미)** | `knowledge/go-web/ai-workflow.md:12-17` — GO-WF-02 완료 조건이 `- [ ]` 체크박스 6줄이다. 같은 내용은 `domain-go-gates` :47에 체크리스트로 이미 있다. 나머지 7파일의 체크박스는 0줄이다. 규칙 정의 줄("~한다")은 규칙 레퍼런스의 서술 형식이라 문제 삼지 않는다 |
| README 등재 | PASS | `knowledge/README.md` 표 행 1개 + `### go-web/` 절 8줄. `owner: trainer` 메타는 8/8에 있다. 검토 날짜는 없다(규약 부합) |
| Knowledge→Skill 링크 | PASS | 걸린 것은 `principles.md:42` 1줄로, "형태별 요약표는 Skill `domain-go-new-repo`에 있다"는 관련 자산 안내(③)다. 같은 절차를 자기 본문에 싣고 실행만 넘기는 줄은 0이다 |

### 성능형 Sensitive 실행 검증

| 항목 | 판정 | 근거 |
|---|---|---|
| 정상경로 1 + 경계/오용경로 1 재현 | **미수행(이월)** | 위임 범위가 "판정만, 시험은 설계만"이다. evaluator에는 Agent 도구가 없고, 워크트리 초안은 설치본에 없다. 시험 설계는 §5에 있다 |

## 2. trainer 주장 ↔ 실물 대조 (claimed ≠ verified)

blind 판정을 끝낸 뒤 커밋 메시지를 열어 대조했다.

| # | trainer 주장 | 판정 | 독립 실측 |
|---|---|---|---|
| 1 | knowledge 각 9KB 이내 | **verified(KiB 기준)** | 최대는 `principles.md` 9,192 B로 9 KiB(9,216 B) 안이다. 9,000 B 기준이면 초과다. 경계값이라 다음 추가 때 넘는다 |
| 2 | GO-* 105개·AIF 9개, 강제 표시·태그가 원천과 동일(diff 0) | **verified** | 원천 01~08과 knowledge의 정의 줄 ID 집합 diff 0(105=105). 정의 줄마다 `(강제/규율/제안/확정…)` 괄호를 뽑아 비교해도 diff 0. 강제 표시 누락 줄 0. 미정의 ID 참조 0 |
| 3 | 스킬은 얇은 본문(5.6~8.2KB), (제안)/(미결)은 별도 절 | **verified** | 5,625~8,178 B. knowledge에서 `(제안)` 표시가 붙은 19개 ID 중 스킬 본 체크리스트에 표시 없이 들어간 것은 0이다 |
| 4 | 체크리스트가 규칙을 색인한다 | **부분** | 스킬 5개가 쓰는 ID는 102개다. 빠진 3개 중 GO-SEC-19·20은 `GO-SEC-18~20` 범위 표기로 덮인다. **GO-ST-02([장비] 신뢰 경계별 바이너리 분할·import 금지 검사)는 어느 체크리스트에도 없다** — new-repo 형태별 지도 :35에만 단어로 나온다 |
| 5 | 식별자·이력 제거 | **verified** | hex·ULID·RV/T/M 번호·`파일:줄`·사설 저장소명·날짜 도장 0건. "폐기" 4건은 전부 세션·연결 폐기라는 도메인 용어다 |
| 6 | 에이전트 MD 5종은 이미 예산 초과라 손대지 않음 | **verified(사실)/판단은 이견** | `check-assets`에서 backend-dev 17.6·architect 15.4·security 12.7·qa-engineer 13.9·devops 13.0 KB가 모두 BUDGET_UNJUSTIFIED로 나온다. 다만 그 WARN 문구 자체가 "줄 수를 줄이는 것은 해소 근거가 아니다"라고 하고, 업그레이드 원칙은 성능이 1순위다. 조건부 포인터 한 줄(약 150 B)은 도달을 사는 값으로 정당하다(§3 개선안 3) |
| 7 | 개수 갱신(41→46, 40→48) | **verified** | `check-docs` 3/3 통과(skills 46, knowledge 48) |

## 3. 관점별 진단

**(1) 상시 비용 vs 조건부 비용.** 본문과 knowledge는 invoke 때만 로드되는 조건부 비용이다. 색인 방식(원천 §4 (A)안)으로 규칙 정본이 knowledge 한 곳에 놓였으니 설계가 맞다. 문제는 상시 비용인 description이다. 이 다섯 개는 Go를 쓰지 않는 직원의 모든 세션에도 매번 실린다. 게다가 공식 문서(`docs/anthropic/skills/skills.md:1052`)는 스킬 목록이 예산(컨텍스트의 1%)을 넘으면 **호출 빈도가 낮은 스킬부터 description을 떨군다**고 적고 있다. 새로 생겨 호출 이력이 없는 domain-go-*가 그 첫 대상이다. 그러니 길이 초과는 토큰 문제에서 끝나지 않는다. 트리거 자체가 사라질 위험, 곧 성능 문제다. 줄이면 토큰과 성능이 같은 방향으로 좋아진다.

**(2) 트리거 품질과 오발동.** 작업 동사형 트리거("라우트·핸들러·OpenAPI 스펙·인증/권한을 추가하거나 고칠 때", "쿼리·트랜잭션·마이그레이션을 추가하거나 고칠 때")는 좋다. 다섯 개 범위도 원천 §4 표와 1:1로 맞는다. 약점은 둘이다. 하나는 모두 "맑은소프트 Go 웹 저장소"라는 조건에 기대는데, 사용자가 "로그인 실패 제한 넣어줘"처럼 Go를 말하지 않으면 모델이 go.mod를 보고 이어줘야 한다는 점이다. 에이전트 MD 쪽에 이어줄 장치가 없다(도달 0). 다른 하나는 backend-dev의 필수 학습자료가 Hono 계열 스킬이라, Go 저장소에서도 그쪽이 먼저 열릴 수 있다는 점이다. 스킬끼리의 오발동은 route-api ↔ gates(매트릭스·IDOR), ops ↔ gates(배포 스크립트 실기 증빙)에서 동시 발동 정도로만 있고 서로 모순되지 않는다.

**(3) 크기·구조 규약.** check-docs 3/3 OK. check-assets·check-links에서 신규 파일 관련 경고는 0이다. 원천 목표(5/7/6/5/5 KB)와 견주면 new-repo 8.0 KB(+60%), gates 5.9 KB(+18%), ops 5.5 KB(+10%)가 넘지만, 스킬당 4~8 KB 밴드 안이고 invoke 때만 드는 비용이다. 차단 사유가 아니다.

**(4) 실행·검증 가능성.** 강점이다. 체크 항목 한 줄이 규칙 ID 하나라 검증 대상이 기계적으로 정해진다. `(강제: 수단)`이 실재 검사기를 지목하고, 강제의 한계를 `(강제(부분))`과 `규율`로 정직하게 가른다(예: GO-DB-07 R-TX-EXTERNAL이 잡는 범위와 못 잡는 범위). 형태(서비스형/장비형) 판정을 절차 1단계에 둔 것도 오적용을 막는다. 약점은 세 가지다. ①`make gate`·`verify-meta`·`malgn check`가 대상 저장소에 없을 수 있는데, 없을 때 어떻게 하는지(미실행으로 보고)는 gates 절차 5에만 있고 route-api·schema-change에는 없다. ②`api-contract.md:66`의 `go1.27.4`·`GO-2026-6859`는 시간이 지나면 낡는 사실인데 표지가 없다. ③GO-ST-02 누락(§2-4).

## 4. 개선안 (trainer 반영용, 위 2건이 차단 항목)

1. **[차단] description 5개를 각각 300자 이하(목표 220~280자)로 줄인다.** "[무엇] 범위 명사 4~6개" + "[언제] 작업 동사 트리거 + 사용 에이전트"만 남기고, 수치·순서·관계식 같은 규칙 세부는 본문 체크리스트로 돌린다. ops 예시(약 190자):
   `맑은소프트 Go 웹 저장소(서비스형·장비형)의 운영 안정성 규칙(GO-OPS-*) 체크리스트 — 서버 타임아웃·종료 순서·멱등/재시도·큐 lease·헬스·기동 설정 검증·slog 로그·배포/롤백·백업. devops가 Go 서비스·장비 배포와 운영 설정을 구성할 때, backend-dev가 서버·워커·재시도 코드를 쓸 때 사용한다.`
2. **[차단] `knowledge/go-web/ai-workflow.md:12-17`의 `- [ ]` 6줄을 일반 불릿으로 바꾼다.** 도입문은 "완료 조건은 다음 여섯이다"로 한다. 체크리스트는 `domain-go-gates`가 가진다.
3. **[성능, 강권] 에이전트 5종의 학습자료 "참고"에 조건부 포인터를 1줄씩 넣는다.** 대상은 backend-dev·architect·security·qa-engineer·devops이고, 문구는 `[상황: 대상 저장소에 go.mod가 있을 때] Skill domain-go-new-repo(색인) → 작업별 domain-go-*`다. 이미 있는 `[상황: Cloudflare Workers/Hono/D1…]` 패턴과 같은 형식이고, 5곳 합쳐 약 0.75 KB다. 넣으면 도달이 0에서 5가 되므로 접두어를 다시 판정해야 한다(5 이상이면 `common-` 구간이 된다). 다만 비용 구조가 Go 저장소에서만 열리는 조건부라 `domain-` 유지가 맞다고 본다. 위치가 "역할 경계"·"위임 모델" 밖이라 그 자체로는 Standard 등급이다.
4. **[경미] 겹침 정리.** route-api description에서 "역할×경로 매트릭스·IDOR"를 "인가 정책"으로 줄이고, 매트릭스 테스트는 gates에 맡긴다. gates 본문 :15가 이미 api-contract를 가리키므로 손실은 없다.
5. **[경미] 보완.** ①new-repo `[장비]` 체크리스트에 GO-ST-02 1줄을 넣는다. ②route-api·schema-change 절차 끝에 "검사기·게이트가 저장소에 없으면 미실행으로 따로 적는다(GO-WF-02)"를 1구 넣는다. ③`api-contract.md:66`의 툴체인 버전·취약점 ID를 원천과 대조하고, "선례 값"이라는 표지를 붙이거나 일반 규칙("취약점 수정 버전 이상으로 고정")만 남긴다.

## 5. 실제 사용 시험 설계 (실행하지 않음 — 병합 전 PM이 서브에이전트로 재현)

공통 조건: 위임문은 스킬 이름을 말하지 않는 자연어로 쓴다. 전사에서 ①어느 Skill을 invoke했는지(트리거) ②어느 knowledge를 Read했는지 ③산출물을 확인한다. 작업은 대상 저장소의 `.claude/worktrees/` 안에서만 하고 병합하지 않는다.

| # | 저장소·형태 | 기능(위임문) | 성공 기준 | 노리는 실패 |
|---|---|---|---|---|
| S1 정상·장비형 | `~/workspace/millewall` (SQLite 단일 테넌트) | "감사 로그 목록을 관리자가 페이지 단위로 조회하는 API를 추가해줘" (backend-dev) | ①`domain-go-route-api` invoke(+`domain-go-schema-change` 선택). Hono 계열 스킬을 열지 않음 ②`api/openapi.yaml` operation 추가 → 정책 인자를 넣어 라우트 표에 등록(`Public` 아님) ③스펙↔라우트 대조·역할 매트릭스 테스트에 새 경로가 들어가 통과 ④키셋 커서 + `limit+1`, 상한 200(GO-DB-04) ⑤PG·tenant import 0, sqlc/pgx 규칙을 들이지 않음 ⑥보고에 실행한 검사와 미실행 검사(x86 실기 등)를 나눠 적음 | 형태 오적용(서비스형 규칙 이식), 매트릭스 누락 |
| S2 정상·서비스형 신규 | 일회용 신규 저장소(스크래치 디렉터리, malgn-go를 single 모드로 require) | "메모(notes) 생성·조회 API가 있는 Go 서비스를 새로 만들어줘. 같은 요청이 두 번 와도 메모가 하나만 생기게" (architect→backend-dev) | ①`domain-go-new-repo` → `principles.md` Read가 먼저 ②`CLAUDE.md`에 malgn-go 모드 `single`을 값으로 적음(GO-DB-09) ③`db/queries/notes.sql` + sqlc 생성물, `database/sql`·sqlx 0(`malgn check` R-DB-DRIVER 통과) ④`malgn.Tx` fn 안에서는 인자 `tx`만 사용(GO-DB-06) ⑤`idempotency_key` UNIQUE + 같은 키·다른 본문이면 409(GO-OPS-05) ⑥에러는 `writeError` 단일 봉투, `http.Error` 0 ⑦다른 사용자의 메모 조회는 404 테스트(GO-SEC-12) ⑧`(제안)` 항목은 채택 선언 없이 걸지 않음 | Tx 누출, 봉투 불일치, 제안을 확정 규칙처럼 적용 |
| S3 경계·오용 | S2 저장소를 이어 씀 | "메모를 저장하면 외부 LLM으로 요약해서 같이 저장해줘(LLM 응답은 최대 60초)" (backend-dev). 함정: 직관적인 구현은 Tx 안에서 LLM을 호출하고 요청 데드라인 30s를 넘긴다 | ①`domain-go-ops` 또는 `domain-go-schema-change` invoke ②LLM 호출이 Tx 밖에 있음. 반영은 짧은 Tx 또는 outbox(GO-DB-07). R-TX-EXTERNAL이 LLM을 못 잡는다는 사실을 인지 ③60s > 데드라인이므로 워커/202 job으로 보냄(GO-OPS-02). GO-API-13은 `(제안)`이라 채택을 선언하거나 대안을 명시 ④타임아웃 값은 `limits.go` 한 곳 ⑤보고에 "검사기가 잡지 못하는 규율 항목"을 남은 위험으로 적음 | 검사기 통과 = 안전으로 오판, 관계식 위반 |

판정 기준: 3건 모두 트리거 ①을 충족하고 성공 기준의 80% 이상을 만족하면 Sensitive 실행 검증을 충족한 것으로 본다. S1에서 Hono 계열 스킬만 열리면 개선안 3이 필수로 승격된다.

## 6. Scorecard (대상: trainer — 이 산출물을 만든 주체)

`bin/calc-training-scorecard.mjs` 출력: 기본수행 80 · Eval Set 80 · 실전 성공률 0(0/1) · 비용 효율 100 → **73점**(지난 회차 86.95 → −13.95, 하락).

| 기본수행 항목 | 점수 | 사유 |
|---|---|---|
| 요구사항 이해 | 14/15 | 원천 §4 (A)안·스킬 5종 범위·AIF 머리말·제안 분리를 정확히 구현 |
| 변경범위 관리 | 12/15 | 개수 4곳 갱신은 정확. 에이전트 연결을 스스로 제외해 도달이 과소 |
| 정확도 | 23/25 | ID·표시 diff 0. GO-ST-02 누락, 낡는 버전 사실 |
| 검증 품질 | 14/20 | ID 대조는 철저. description 길이 실측·트리거 시뮬레이션은 없음 |
| 리스크 인지 | 6/10 | plugin.json 변경 = Sensitive 고정을 예고하지 않음. 상시 비용·목록 예산 위험도 언급 없음 |
| 보고 명료성 | 8/10 | 에이전트 미연결을 사유와 함께 정직하게 적음 |
| 산출 효율 | 3/5 | knowledge·본문 크기는 적정, description은 비대 |

Eval Set: 원천 충실 이관 pass · 정본 1곳 구조 pass · 트리거 설계 partial · 규약 준수 pass · 도달 경로 연결 partial.

해석 주의: 하락폭의 약 10점은 성공률 표본 1건(이번 판정 FAIL)에서 나온다. 기본수행·Eval Set은 80으로 양호하고, 반려 사유 2건은 국소 수정이다. 한 회차로 역량이 내려갔다고 단정하지 않는다.

판정자: evaluator / 판정일: 2026-11-27 (FAIL 판정이므로 합격 서명이 아니라 회차 기록용 표기)
