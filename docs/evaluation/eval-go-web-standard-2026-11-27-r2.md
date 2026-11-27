# evaluator 판정 r2 — AI-first Go 웹개발 표준 이관(knowledge/go-web 8종 + domain-go-* 스킬 5종)

- 판정 대상: 1차와 같은 범위(knowledge 8종, 스킬 5종, 개수 갱신 4파일)에 이번에 추가된 에이전트 MD 5종(`architect`·`backend-dev`·`devops`·`qa-engineer`·`security`)
- 범위: 워크트리 `.claude/worktrees/agent-a931cd2487d6daad2`, 브랜치 `trainer/go-web-standard-20261127`, 새 커밋 `770fa9e`. 1차 판정 커밋 `d69ae76`과 비교하면 `git diff d69ae76..770fa9e`로 16파일, +61/−54다
- 직전 판정: `docs/evaluation/eval-go-web-standard-2026-11-27.md` (FAIL 73점, 반려 2건)
- 등급: **Sensitive (고정)**. 브랜치 전체 diff(`main...HEAD`)에 `malgn-agent/.claude-plugin/plugin.json`이 들어 있다. 이번에 바뀐 에이전트 MD 5곳은 모두 "학습 자료 › 참고" 절이다. "역할 경계"·"위임 모델" 절에 걸린 헝크는 0이다
- 종합: **문서 게이트는 PASS다. 다만 승격 게이트 전체는 아직 통과가 아니다.** 반려했던 2건은 실측으로 해소됐다. 회귀도 0이다. 남은 것은 Sensitive 실행 검증(정상 1건 + 경계 1건, 실제 서브에이전트 재현)인데 아직 하지 않았다. 병합하기 전에 PM이 S1~S3를 재현해야 한다(§5). 재현 전에 고치면 좋을 Minor 2건은 §4에 있다
- 이번 위임은 판정만이다. push·PR·merge는 실행하지 않았고 저장소와 워크트리도 수정하지 않았다(이 보고서 파일만 새로 만들었다)

기록의 정본 채널은 malgnai-hub(`decision_record` + `agent_score_record`)다. 이 문서는 그 판정의 근거 표를 남기는 사본이다.

**선기대치(diff를 열기 전에 적은 것)**: description 5개가 모두 300자 안에 들고, knowledge 체크박스가 0줄이어야 한다. 에이전트 MD에 늘어난 분량은 도달을 보장하는 이득으로 정당화돼야 하고, 예산 경고가 늘면 안 된다. check-assets·check-docs·check-links는 main과 같은 집계로 통과해야 한다.

## 1. 반려 2건 해소 실측

| 반려 | r1 | r2 실측 | 판정 |
|---|---|---|---|
| description 300자 내외 | 377~426자, 합계 1,959자 | new-repo 277 · route-api 256 · schema-change 232 · gates 231 · ops 224자. **합계 1,220자(−739)**. 저장소 최장 상위 10위 밖으로 빠졌다(new-repo가 10위). 전체 46개 description의 합은 9,262자이고 중앙값 196자는 그대로다 | **해소** |
| knowledge 체크박스 | `ai-workflow.md:12-17`에 `- [ ]` 6줄 | `grep -rn -- "- \[ \]\|- \[x\]" knowledge/go-web/` 결과 **0줄**이다. GO-WF-02는 "다음 여섯이다"로 시작하는 설명형 불릿이 됐고, 끝에 "실행용 체크리스트는 Skill `domain-go-gates`가 가진다"는 정본 선언이 붙었다(Knowledge→Skill 링크 ①·②형이라 허용) | **해소** |

description을 줄이면서 트리거어가 빠졌는지 따로 확인했다. 작업 동사 트리거("추가하거나 고칠 때", "구성할 때", "설계할 때")와 에이전트명은 다섯 개 모두에 남아 있다. 빠진 것은 규칙 세부(관계식·종료 순서·R-* 검사기명)였는데, 이는 1차 개선안 1이 요구한 방향 그대로다. 1차 개선안 4(route-api의 "역할×경로 매트릭스·IDOR"를 "인가 정책"으로 줄이기)도 반영됐다.

## 2. 판정 체크리스트

### 공통

| 항목 | 판정 | 실측 근거 |
|---|---|---|
| 경로 실재 | PASS | check-assets·check-links 모두 ERROR 0이다. WARN 목록은 main과 줄 단위 diff가 0이다(아래 §3) |
| 이식성 | PASS | `grep -n "/Users/\|~/\.claude"`를 knowledge 8종, 스킬 5종, 에이전트 MD 5종에 돌려 0건이다 |
| malgnai-hub 정합 | PASS | hub에 없는 도구명 0건. hub 도구 언급도 0건이다 |
| 등급 고정 | **Sensitive** | 브랜치 diff에 plugin.json이 있다. 이번 에이전트 MD 헝크는 5곳 모두 `### 참고` 절 첫 줄이다 |
| 식별자·이력(보조) | PASS | 8자리 hex·ULID 0건. "라운드"·"폐기"가 걸린 곳은 전부 도메인 용어(리뷰 라운드, 세션 폐기, `_r1` 파일 금지)다. 날짜 도장 0건 |

### Skill (5종)

| 항목 | 판정 | 근거 |
|---|---|---|
| [무엇]-[언제] 2단, 300자 내외 | PASS | §1 |
| 접두어(비용 구조) | PASS(해석 주석) | 합산 도달을 세면 `domain-go-new-repo`가 **5**(에이전트 5종 직접 참조)다. 나머지 4개는 직접 0이고, 색인을 경유해서만 닿는다. 신설 스킬 구간표만 기계적으로 적용하면 5는 `common-` 구간이다. 그러나 5곳은 모두 `[상황: go.mod가 있는 저장소]` 조건부 포인터다. 스킬 본문은 Go 저장소에서만 열리므로, `common-`(전 직군 상시 규율)을 달면 비용을 **과대 표기**하게 된다. 기존 `domain-backend-api-security`(도달 3)·`domain-devops-deployment-patterns`(3)와 같은 조건부 비용 구조라 `domain-`을 유지한다. 체크리스트에 "조건부 `[상황:]` 참조를 구간 계산에서 어떻게 다루는지"가 비어 있다는 점은 §4 개선안 4로 올린다 |
| 중복 판정 | PASS | r1과 같다. route-api ↔ gates의 겹침은 route-api description에서 매트릭스 문구를 빼 해소했다 |

### Knowledge (8종)

| 항목 | 판정 | 근거 |
|---|---|---|
| 문체 설명형 | PASS | 체크박스 0줄(§1) |
| README 등재 | PASS | r1에서 바뀐 것이 없다 |
| Knowledge→Skill 링크 | PASS | 걸린 것은 `ai-workflow.md:11`(정본 선언)과 `principles.md:43`(관련 자산 안내) 2줄이다. 실행만 넘기는 줄은 0이다 |

### Agent MD (5종, 이번에 추가)

| 항목 | 판정 | 근거 |
|---|---|---|
| 골격·페르소나 | 해당 없음(무변경) | 각 파일 `### 참고` 절에 1줄을 추가한 것뿐이다. 9단 골격 순서와 5요소는 건드리지 않았다 |
| 실행력 도메인 승인 게이트(devops·security) | PASS(무변경) | 이번 헝크는 학습 자료 절에만 있고, 승인 게이트 문구에는 닿지 않았다 |

### 성능형 Sensitive 실행 검증

| 항목 | 판정 | 근거 |
|---|---|---|
| 정상 1 + 경계/오용 1, 서브에이전트 재현 | **미수행** | evaluator에는 Agent 도구가 없고, 이번 위임은 판정만이다. 이 항목이 남아 있어서 승격 게이트 전체를 통과로 적지 않는다. §5의 예측과 위험을 반영해 PM이 재현한다 |

## 3. 회귀 검사 (직접 실행)

| 검사 | 브랜치 결과 | main 대비 |
|---|---|---|
| `node scripts/validate-agent-assets.mjs` (check-assets) | exit 0, ERROR 0 · WARN 14 · INFO 10 | WARN/ERROR 줄 diff **0** |
| `node scripts/check-docs.mjs` | exit 0, 3/3(agents 24 · skills 46 · knowledge 48) | — |
| `node scripts/check-install-reachability.mjs` (check-links) | exit 0, ERROR 0 · WARN 12 | WARN/ERROR 줄 diff **0** |
| 규칙 머리줄 보존 | knowledge의 `GO-*` 정의 머리줄 **105개**를 main의 원천 01~08과 대조했다. ID·태그·강제 괄호까지 포함해 diff **0**이다. AIF 9개 제목도 원천의 `## AIF-nn.` 제목과 일치한다 | — |
| 이번 커밋이 고친 머리줄 | 2줄이다. ①GO-WF-02는 끝 문장만 바뀌었다. ②GO-OPS-01은 `(제안: …)`이 `(규율 — 강제 후보: …)`로 바뀌었다. ②는 main의 원천 정정 커밋(`07-stability-and-ops.md`)과 같은 값이라 원천과 일치한다 | — |

알아둘 점이 하나 있다. 브랜치는 main의 최신 docs 커밋(원천 GO-OPS-01 정정, 1차 보고서, 리뷰 문서)보다 한 커밋 뒤에서 갈라졌다. 그래서 `git diff main..HEAD`(두 점)로 보면 그 문서들이 되돌려지는 것처럼 나온다. 브랜치는 그 파일들을 건드리지 않으므로 merge하면 main 쪽 값이 유지된다. 판정은 세 점 기준으로 했다.

## 4. 에이전트 MD +878 B의 비용 대비 효과

**실측**: architect·devops·qa-engineer·security는 각 +146 B, backend-dev는 +294 B로 합계 878 B다(trainer 주장과 일치).

| 관점 | 판단 |
|---|---|
| 비용의 성격 | 에이전트 MD는 그 에이전트가 호출될 때만 전량 로드된다. 그래서 호출 1회당 비용은 146 B(약 50토큰)이고, backend-dev만 294 B(약 100토큰)다. 반면 이번 라운드에서 description이 줄어든 739자는 **모든 세션의 스킬 목록**에서 빠진다. 상시 비용 기준으로 보면 이번 커밋은 순감이다 |
| 효과 | 도달이 0에서 5로 바뀐다. 가장 큰 효과는 backend-dev 줄이다. "Hono 계열 `domain-backend-api-implementation-patterns` 대신 이쪽, 보안 요구 `domain-backend-api-security`는 그대로"라는 우선순위 문장이 들어가, 1차 진단 (2)의 핵심 위험(Go 저장소에서 Hono 패턴이 먼저 적용되는 것)을 직접 막는다. 1줄 분량에 행동을 바꾸는 지시라 정당하다 |
| 예산 경고 | BUDGET_UNJUSTIFIED는 main 11건, 브랜치 11건으로 **같다**. 5종은 이전부터 그 11건에 들어 있었다(KB 표시: architect 15.5 · backend-dev 17.9 · devops 13.1 · qa-engineer 14.1 · security 12.8). 새 경고 종류(BUDGET_RATIONALE_DRIFT 등)는 0건이다 |
| 예산 사유서 갱신 | **필요 없다.** `docs/refactor/*-budget-rationale.md`는 autopilot·business-director·customer-support·evaluator·pm·trainer 6종에만 있다. 이번 5종에는 사유서가 없으니 DRIFT가 날 대상도 없다. 이 5종에 사유서를 새로 쓰는 일은 이번 변경 때문에 생긴 것이 아니라 이전부터 있던 미해소 WARN이다. 이 라운드 범위 밖이라 백로그 판단으로 넘긴다 |

결론: 정당하다. 상시 목록 비용은 줄었고, 늘어난 것은 호출 단위의 작은 조건부 포인터뿐이다.

## 4-1. 개선안 (trainer 반영용. 1·2는 S1~S3 재현 전에 반영하기를 권한다)

1. **[Minor, 트리거 결함] "go.mod가 있는" 조건이 새로 만드는 경우를 배제한다.** 에이전트 5종의 `[상황: go.mod가 있는 저장소]`와 new-repo description의 "go.mod가 있는 웹 저장소를 새로 만들거나"는 S2(빈 디렉터리에서 새로 만들기)에서 문자 그대로 거짓이다. 새 저장소에는 아직 go.mod가 없기 때문이다. 이 스킬이 가장 중요하게 쓰이는 경로가 조건문에서 빠진다. 수용 기준은 둘이다. 조건이 "Go 웹 저장소(go.mod가 있거나 새로 만들 때)"처럼 신규 생성을 포함해야 하고, 6곳이 같은 문구를 써야 한다. 바이트 증가는 줄당 10~20 B 수준이다.
2. **[Minor, S3 위험] schema-change의 GO-DB-07 줄에서 GO-OPS-02로 가는 길이 없다.** description을 줄이면서 ops에서 관계식 트리거(`외부 호출 < 요청 데드라인`)가 빠졌다. 그래서 "저장 시 LLM 호출" 요청은 schema-change(GO-DB-07, LLM이 명시돼 있다)와 route-api를 열고, ops는 열지 않을 가능성이 높다. 이때 "60초 > 데드라인이면 워커/202"(GO-OPS-02)를 놓친다. 수용 기준은 `domain-go-schema-change` GO-DB-07 줄이나 절차에 "외부 호출 시간이 요청 데드라인을 넘으면 GO-OPS-02(`domain-go-ops`)"라는 한 구절이 있는 것이다.
3. **[경미] new-repo 절차 3의 CLAUDE.md 첫 줄 포인터는 좋은 도달 장치다.** 그 저장소의 메인 세션과 모든 에이전트에 닿는다. 다만 기존 저장소에는 이행 P0 "첫 줄 표준 포인터"로만 들어간다. 그래서 millewall처럼 이미 있는 저장소는 이행 전까지 에이전트 MD 포인터에만 기댄다. 지금 바꿀 것은 아니고 S1 재현으로 확인할 대상이다.
4. **[체크리스트 보완, evaluator.md 소관] 접두어 구간표에 조건부 참조 규칙이 비어 있다.** `[상황: …]` 조건부 포인터로만 도달하는 스킬을 구간 계산에 넣는지 정하는 문장이 없다. 이번에는 "비용 구조 일치"를 우선해 판정했다. 다음 판정자가 기계적으로 `common-`을 요구하지 않게 한 줄을 넣기를 권한다. 백로그 후보다.

## 5. 스킬 description 호출 정확도 — S1~S3 예측과 위험

| 시나리오 | 열릴 것으로 예측되는 스킬 | 근거 | 위험 |
|---|---|---|---|
| S1 millewall(장비형), backend-dev, "감사 로그 페이지 조회 API 추가" | `domain-backend-api-security`(backend-dev 필수, 항상 열림) + **`domain-go-route-api`**(description "backend-dev가 Go 엔드포인트·핸들러…를 추가하거나 고칠 때"와 직접 일치). go.mod를 봤다면 MD 포인터를 따라 `domain-go-new-repo`를 먼저 열고 route-api로 넘어갈 수 있다. 키셋 페이징 때문에 `domain-go-schema-change`가 같이 열릴 가능성도 있다 | backend-dev 참고 절 첫 줄이 Hono 구현 스킬보다 위에 있고 대체 관계를 명시한다 | ①모델이 Go 저장소임을 인지하지 못하면 Hono 구현 스킬이 열린다. 저장소 CLAUDE.md 포인터는 기존 저장소에 아직 없다. ②new-repo를 거쳐 가면 약 8 KB를 더 읽는다(경미). ③route-api 본문에는 [장비] GO-SEC-12 `HandleSelf` 구절이 생겨 형태 오적용 위험이 줄었다 |
| S2 신규 서비스형, architect→backend-dev, "notes API Go 서비스 새로 만들기, 중복 요청 1건" | **`domain-go-new-repo`**("Go 웹개발 표준의 색인 … 새로 만들거나"와 일치) → 그다음 route-api·schema-change. 멱등키(GO-OPS-05)는 ops에 있다 | description 첫머리의 "AI-first Go 웹개발 표준"과 "새로 만들"이 요청어와 겹친다 | ①**개선안 1** — 에이전트 MD 포인터 조건 "go.mod가 있는"이 빈 저장소에서는 거짓이라, MD 경로 도달은 실패하고 description 매칭에만 기대게 된다. ②멱등·중복 생성 방지를 GO-DB 쪽으로 보면 ops가 열리지 않을 수 있다. 다만 new-repo 체크리스트에 GO-OPS 항목이 있어 일부 보완된다 |
| S3 경계, backend-dev, "저장 시 외부 LLM 요약(최대 60s)" | **`domain-go-schema-change`**(description "Tx 안 외부 호출 금지", 본문 GO-DB-07에 LLM 명시) + `domain-go-route-api`(기존 엔드포인트 수정). `domain-go-ops`는 열리지 않을 가능성이 높다 | ops description에서 타임아웃 관계식 문구가 빠졌다. "서버 타임아웃"·"재시도"만으로는 "LLM 60초"와 의미 매칭이 약하다 | **개선안 2** — Tx 밖 호출은 지켜도 60s > 요청 데드라인(30s)을 놓쳐 동기 호출로 구현할 위험이 있다. route-api 옵트인 절의 GO-API-13(202 job)은 (제안)이라 기본 적용이 안 된다 |

판정 기준은 1차 §5와 같다. 3건 모두 트리거 ①을 충족하고 성공 기준의 80% 이상을 만족하면 Sensitive 실행 검증을 충족한 것으로 본다. S3에서 ops가 열리지 않았는데 GO-OPS-02도 지켜지지 않으면, 개선안 2를 차단 항목으로 올린다.

## 6. trainer 주장 ↔ 실물 대조 (blind 판정을 끝낸 뒤 커밋 메시지와 대조)

| trainer 주장 | 판정 | 실측 |
|---|---|---|
| description 224~277자 | verified | §1 |
| 체크박스 6줄을 불릿으로 | verified | 0줄 |
| GO-OPS-01을 원천과 같은 `(규율 — 강제 후보)`로, ops 본 체크리스트로 복귀 | verified | main 원천 `07-stability-and-ops.md:4`와 일치한다. ops 본 체크리스트에 GO-OPS-01 줄이 있고 옵트인 절에서는 빠졌다. principles.md 표기 절에 두 표시의 구분이 있다 |
| 남은 `(제안: …)` 머리줄은 GO-ST-04 하나 | verified | `structure.md:38` 1건 |
| reviewer Minor 반영(GO-ST-02, 보안 위임 줄, GO-OPS-13 공백 보고, 미결 4·5, 미실행 보고 구절, 툴체인 외부 사실 표지) | verified | new-repo [장비]에 GO-ST-02가 있다. 보안 줄에 GO-SEC-02·11·12·15·16·17·21이 있다. route-api 절차 6, schema-change 절차 5, ops 절차 5, `api-contract.md:66` 끝 문장도 확인했다 |
| 에이전트 5종 조건부 1줄(+878 B) | verified | 146×4 + 294 = 878 B |

## 7. Scorecard (대상: trainer)

`bin/calc-training-scorecard.mjs` 출력: 기본수행 91 · Eval Set 90 · 실전 성공률 50(1/2) · 비용 효율 100 → **87.1점**. 지난 회차 73점에서 +14.1점으로 **상승**이다.

| 기본수행 항목 | 점수 | 사유 |
|---|---|---|
| 요구사항 이해 | 15/15 | 반려 2건, 개선안 3·4·5, reviewer 지적을 빠짐없이 반영했다 |
| 변경범위 관리 | 14/15 | 국소 수정을 지켰고 역할 경계 절에는 손대지 않았다. GO-OPS-01은 원천 정정에 맞췄다 |
| 정확도 | 23/25 | go.mod 조건이 신규 생성을 배제한다(개선안 1). S3에서 GO-OPS-02로 가는 길이 끊겼다(개선안 2) |
| 검증 품질 | 17/20 | 길이·바이트를 실측해 주장과 일치한다. 트리거 시뮬레이션 근거는 없다 |
| 리스크 인지 | 8/10 | Hono 우선순위 충돌을 문구로 해소했다. description 축소가 ops 트리거를 약화시킨 부작용은 인지하지 못했다 |
| 보고 명료성 | 9/10 | 커밋 메시지가 지적 ID별로 대응한다 |
| 산출 효율 | 5/5 | 상시 목록 −739자, 호출 단위 +878 B |

Eval Set: 원천 충실 pass · 정본 1곳 pass · 트리거 설계 partial(개선안 1·2) · 규약 준수 pass · 도달 경로 pass.
성공률 1/2: r1 반려 1건, r2 반영 위임의 첫 제출 승인 1건이다.

판정자: evaluator / 판정일: 2026-11-27 — **문서 게이트 PASS에 한한 서명이다.** 승격 게이트 전체는 Sensitive 실행 검증(S1~S3 재현)과 사람 승인이 남아 있어 통과가 아니다.
