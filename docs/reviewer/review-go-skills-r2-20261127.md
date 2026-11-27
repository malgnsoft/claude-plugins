# Go 웹개발 표준 이관 결과물 재검토(r2) 보고서 — 커밋 770fa9e

리뷰 페르소나 패널(재사용 5명): `personas/persona-go-backend-standard-realist.md`(수렴), `personas/persona-go-web-security-baseline-auditor.md`(수렴), `personas/persona-go-test-gate-engineer.md`(수렴), `personas/persona-cross-skill-directive-conflict-auditor.md`(수렴), `personas/persona-ai-agent-first-reader-rethinker.md`(발산)
리뷰 대상: 워크트리 `.claude/worktrees/agent-a931cd2487d6daad2`, 브랜치 `trainer/go-web-standard-20261127`, 커밋 `770fa9e`(직전 `d69ae76` 대비 16파일 +61/−54) — 에이전트 MD 5종 각 1줄, knowledge/go-web 6파일, domain-go-* 스킬 5종
원천: 메인 작업트리 `docs/architecture/go-ai-first/` (main `3b3661e` — 24f9418 이후 07의 GO-OPS-01 머리줄만 바뀜, `git diff 24f9418 main` 확인)
직전 리뷰: `docs/reviewer/review-go-skills-20261127.md`(Amber, Critical 0 · Major 1)
리뷰 일자: 2026-11-27
수정·실행 액션: 대상 워크트리·브랜치는 수정하지 않았다. 커밋·병합·push는 하지 않았다. 이 보고서를 쓰고, 페르소나 5개 파일의 "적용 이력"과 INDEX "최근 재사용" 열에 한 줄씩 덧붙였다(`docs/reviewer/` 안, 미커밋). 검사기 3종은 워크트리에서 읽기 전용으로 실행했다.

종합 판정: 🟢 **Green** — Critical 0, Major 0, Minor 4, Nit 3, Rethink 2
**로컬 병합 가능.** `git merge-tree main trainer/go-web-standard-20261127` 결과 충돌이 없다(브랜치는 `docs/`를 건드리지 않아 main의 07 정정과 겹치지 않는다). push 직전 release 커밋(버전업·CHANGELOG)은 여전히 필요하다(RV-n4 이월).

## 모드 판정 (재검토 3요소 대조)
- 3요소가 모두 있다: target_id `go-ai-first-docs-20261127`(INDEX 52~55행과 일치), 직전 리뷰 경로, 리스크 범주(보안·DB 마이그레이션 규칙, 에이전트 MD 5종 변경).
- 풀패널 강제 승격 조건에 해당한다. ① 같은 target_id의 5차다(누적 4차 이상). ② 새 리스크 표면이 있다: 매 호출 통째로 로드되는 에이전트 MD 5종이 처음 바뀌었다. 그래서 직전 보고서 §8-3이 권한 "축소 모드"는 쓰지 않고 풀패널로 처리했다. 동일 대상 축소 4조건은 승격 조건이 우선하므로 판정에 쓰지 않았다.

## 페르소나 재사용 판정 (산출물 게이트)
착수 전에 `docs/reviewer/personas/INDEX.md`의 역할개념 열을 스크리닝했다. 이번 표면은 다섯 가지다: 지위 강등 해소, Minor 반영, 에이전트 MD 지시 충돌, description 트리거, 검사기·식별자. 다섯 모두 기존 역할개념으로 덮인다. 신규 0명이다.

| 페르소나 | 판정 | 사유 |
|---|---|---|
| persona-go-backend-standard-realist | 재사용 | 규칙 본문이 원천과 같은 뜻인지 대조(GO-ST-02 강화, 원칙 문장 압축)하는 역할개념 그대로다 |
| persona-go-web-security-baseline-auditor | 재사용 | RV-M1(타임아웃)·m1(부트스트랩 보안)·m3(백업 공백) 해소 확인이 이 페르소나의 질문이다 |
| persona-go-test-gate-engineer | 재사용 | 머리줄 diff·검사기 실행·식별자 grep·옵트인 절 전수 대조가 "판정 주체 실재" 질문이다 |
| persona-cross-skill-directive-conflict-auditor | 재사용(이 target_id 첫 소집) | backend-dev의 "Hono 구현 스킬 대신" 문구가 다른 스킬(`domain-backend-api-security`) 의무와 충돌하는지가 INDEX 47행 역할개념 "서로 다른 규칙을 명령해 동시 준수가 불가능해지는 지점"과 같다. 신규로 만들지 않았다 |
| persona-ai-agent-first-reader-rethinker (발산) | 재사용 | description 축소 후 트리거, MD 한 줄의 실효, 대상 저장소 CLAUDE.md 포인터 채택의 구조 적합성 |

## 요약 (2분 규칙)
- **RV-M1은 해소됐다.** GO-OPS-01 머리줄이 원천 main과 같은 `(규율 — 강제 후보: …)`다(knowledge `ops.md`:8). ops 스킬은 이 규칙을 "체크리스트 — 타임아웃·종료" 본문 27행으로 옮기고 "규칙 자체는 필수"라고 적었다. new-repo:58의 "(제안)" 주석도 지웠다.
- **같은 패턴의 강등이 남은 곳은 없다.** 원천 머리줄 (제안) 18개를 전수 대조했다. 14개는 스킬의 옵트인 절에, 4개(GO-ST-04·06·07, GO-WF-09)는 new-repo 체크리스트에 `(제안)` 표시와 함께 있다. 옵트인 절에 들어간 ID 14개는 모두 원천 머리줄이 (제안)이다. 반대 방향(규율·강제 규칙이 옵트인으로 간 것)은 0건이다. (제안) ID를 표시 없이 인용한 곳도 0건이다.
- **남은 약점은 Minor 4건이다.** ① new-repo 절차 5가 `(외부)`까지 "확정 규칙 아님"으로 묶는다. 그런데 (외부) 표지만 있고 (제안)이 아닌 규칙이 GO-WF-02(완료 조건) 하나 있다. ② GO-ST-02 체크 줄이 원천의 "나눌 수 있다"를 "분할을 둔다"로 강화했다. ③ 에이전트 MD의 트리거 `go.mod가 있는 저장소`가 스킬 범위(맑은소프트 Go **웹** 저장소)보다 넓다. ④ 원천 00·09가 knowledge 쪽 수정을 따라가지 않아 정본 이중화(RV-m5)가 넓어졌다.
- **에이전트 MD 5종은 각각 `### 참고` 첫 줄 1줄 추가뿐이다**(+146B ×4, backend-dev +294B). backend-dev 문구는 보안 스킬 의무를 그대로 둔다. "구현 방법만 대체, 보안 요구는 그대로 적용"이라 충돌이 없다.
- **검사기는 기준선을 유지했다**: check-assets ERROR 0 · WARN 14(대상 5종 BUDGET 경고는 기존에도 있었고 수는 그대로), check-docs 3/3, check-links ERROR 0 · WARN 12. 식별자 grep 2종에서 새로 추가된 줄의 적중은 0건이다. GO 머리줄 105개의 원천(main) diff도 0이다.

## 1. 직전 지적 상태 추적
| ID | 직전 | 이번 상태 | 근거(원문 인용) | 확인방법 |
|---|---|---|---|---|
| RV-M1 | 🟠 | **해소** | `ops.md`:8 `(규율 — 강제 후보: \`&http.Server{\` 필드 누락 아키텍처 테스트)`. ops SKILL:27 본 체크리스트 "… 필드 누락 아키텍처 테스트는 강제 후보다(규칙 자체는 필수)". 옵트인 절(:47~)에 GO-OPS-01 없음. new-repo:58 "(GO-OPS-01~03)" — 주석 제거 | diff, awk로 옵트인 절 추출, `grep -n GO-OPS-01` |
| RV-m1 | 🟡 | 해소 | new-repo:63 "첫 라우트 전에 Skill `domain-go-route-api`의 '체크리스트 — 보안'을 전부 돈다(… GO-SEC-02·11·12·15·16·17·21)". route-api:42에 그 이름의 절이 실재하고 7개 ID가 각 1회 있다. [장비] GO-ST-02 줄 추가(:74) | route-api `^## ` 목록, ID별 `grep -c` |
| RV-m2 | 🟡 | 해소 | new-repo:81 "단일 게이트 명령 (미결 4)(GO-TST-12) · 핸들러 SQL을 저장 계층으로 (미결 5)(GO-ST-03)", :80 "일반화한 권고 순서이고 표시는 원 규칙을 따른다" | Read |
| RV-m3 | 🟡 | 해소 | ops 절차 5 "백업·복구는 … **공백**이다. GO-OPS-13(제안)을 채택하지 않았으면 … 남은 위험에 적는다". new-repo:64가 GO-OPS-13을 [공통]으로 옮기고 같은 보고 의무를 둔다(knowledge 태그 `[공통]`, ops.md:70과 일치) | diff, ops.md:70 |
| RV-m4 | 🟡 | 대부분 해소 | backend-dev:105에 조건부 한 줄이 생겼다. 권고 중 Hono 스킬 description 쪽 역포인터는 넣지 않았다 — MD 줄이 그 역할을 하므로 Nit 수준 잔여 | `grep -n 'Go\b\|go.mod'` → implementation-patterns SKILL 0건 |
| RV-m5 | 🟡 | **미해소·확대** | 아래 RV2-m4 | — |
| RV-n1·n2·n3 | ⚪ | 해소 | db-migrations.md:47 "리뷰 전에는 드러나지 않기 쉽다", structure.md:39 "(GO-TST-17, 제안)", route-api:53 "[장비] RBAC + `HandleSelf`" | diff |
| RV-n4 | ⚪ | 이월 | plugin.json 버전 그대로. push 시점의 일이라 결함이 아니다 | — |
| RV-R1 | 🔵 | 채택 | new-repo 절차 3이 대상 저장소 `CLAUDE.md`에 표준 포인터를 두게 했고, P0에도 넣었다 | Read |

## 2. 이번 라운드 지적 사항
| ID | 심각도 | 페르소나 | 위치 | 문제 | 개선안 | 확인방법 |
|---|---|---|---|---|---|---|
| RV2-m1 | 🟡 Minor | 게이트엔지니어·충돌감사 | `skills/domain-go-new-repo/SKILL.md:29`(절차 5) vs `knowledge/go-web/ai-workflow.md` GO-WF-02 머리줄 `(규율) (외부 자료, 미검증)` | 절차 5는 "`(제안)`·`(외부)`는 확정 규칙이 아니다 — 채택을 선언한 것만 건다"고 쓴다. 그러나 정본 `principles.md` 표기 절은 옵트인을 (제안)에만 걸고, (외부)는 출처 표지로만 정의한다. 원천 머리줄 중 (외부)이면서 (제안)이 아닌 것은 GO-WF-02(완료 조건) 하나다. 문자 그대로 읽으면 DoD가 옵트인이 된다. 실제 피해 경로는 좁다. 같은 스킬 절차 6, gates:24·47, route-api:26, schema-change:25가 GO-WF-02를 필수로 명령하기 때문이다. 그래서 Minor다. d69ae76부터 있던 문장이고 직전 라운드가 놓쳤다 | 절차 5를 "`(제안)`(체크리스트의 `(제안, 외부)` 포함)은 확정 규칙이 아니다"로 좁힌다. `(외부)` 단독은 출처 표지일 뿐이라고 principles 표기와 같게 적는다 | 원천 머리줄 추출 후 `grep '외부' \| grep -v '(제안)'` → GO-WF-02 1건. principles.md:12-19 Read |
| RV2-m2 | 🟡 Minor | 백엔드현실 | `skills/domain-go-new-repo/SKILL.md:74` vs `knowledge/go-web/structure.md:17`, 원천 `02-structure-and-layers.md:13` | GO-ST-02 본문은 "바이너리는 신뢰 경계(OS 사용자·권한)마다 **나눌 수 있다**"이다. 체크 줄은 "바이너리 분할과 … 검사를 **둔다**"여서 선택을 의무로 올렸다. RV-M1의 반대 방향 지위 왜곡이다. 신뢰 경계가 하나뿐인 소형 장비형 저장소에서 AI가 분할을 강행할 수 있다 | "신뢰 경계(OS 사용자·권한)가 여럿이면 바이너리를 나누고, 나눴으면 바이너리별 import·링크 금지 검사를 둔다(GO-ST-02)" | 원천 02:13과 knowledge structure.md:17 Read |
| RV2-m3 | 🟡 Minor | AI독자(발산)·충돌감사 | `agents/{architect:101,backend-dev:105,devops:97,qa-engineer:97,security:126}.md` | 트리거가 `[상황: go.mod가 있는 저장소]`다. 반면 스킬 범위는 "맑은소프트 AI-first Go **웹**개발 표준"이고(new-repo description "go.mod가 있는 **웹** 저장소"), 형태 판정도 서비스형(malgn-go)/장비형(SQLite) 둘뿐이다. CLI·라이브러리·외부 오픈소스 Go 저장소에서도 이 줄이 걸린다. 그러면 malgn-go require·`malgn check` 같은 [서비스] 의무를 맞지 않는 저장소에 들이밀 수 있다. backend-dev는 "Hono 대신 이쪽을 따른다"까지 명령해 영향이 더 크다 | 조건을 "go.mod가 있는 웹 저장소(HTTP 서버를 띄우는 Go 서비스·장비)"로 좁힌다. 또는 new-repo 절차 2에 "어느 형태에도 맞지 않으면 이 표준을 적용하지 않고 보고한다"는 탈출 분기를 둔다(스킬 1곳만 고치면 되므로 비용이 더 작다) | 5개 MD diff, new-repo description·절차 2 Read |
| RV2-m4 | 🟡 Minor | 게이트엔지니어 | 원천 `00-README.md:20-24`, `09-roadmap-and-checklist.md`(§1 [서비스] GO-OPS-13, §2 P0 표시, 보안 위임 줄) vs knowledge·스킬 | RV-m5(정본 두 벌)가 넓어졌다. knowledge `principles.md`:15-16에는 `(제안: 수단)`과 `(규율 — 강제 후보: 수단)` 두 표기의 정의가 새로 생겼다. 원천 00은 여전히 "아래 셋 중 하나"다. 원천 09도 GO-OPS-13 [서비스], P0 미결 표시 없음, 보안 항목 누락 상태로 남아 있다. 원천 07만 GO-OPS-01을 맞췄다. 다음에 원천을 고치는 사람은 knowledge와 다른 표기 체계를 보게 된다 | 원천 00 첫머리에 "이관 뒤 정본은 `malgn-agent/knowledge/go-web/`, 이 폴더는 동결"이라고 적는다(PM이 직접 고칠 수 있는 `docs/`). 또는 00 표기 절과 09 §1·§2를 knowledge에 맞춘다 | 원천 00:20-24 Read, `git diff 24f9418 main -- docs/architecture/go-ai-first/` → 07 한 줄뿐 |
| RV2-n1 | ⚪ Nit | AI독자 | `skills/domain-go-new-repo/SKILL.md:27`(절차 3) | "새 저장소 `CLAUDE.md` **첫 줄**에" 둔다고 한다. 그런데 사내 스캐폴더 `bin/new-project.mjs`:114가 만드는 CLAUDE.md의 첫 줄은 `# CLAUDE.md` 제목이다. 문자 그대로 따르면 제목 위에 끼워 넣게 된다 | "제목 바로 아래 첫 줄" | new-project.mjs:114 grep |
| RV2-n2 | ⚪ Nit | AI독자 | description: `domain-go-route-api`, `domain-go-schema-change`, `domain-go-gates` | 축소하면서 호출 주체가 빠졌다: qa-engineer(route-api·schema-change), reviewer(gates). 키워드도 빠졌다: CORS·IDOR·프록시 헤더(route-api). qa-engineer MD에서 new-repo 지도로 가는 경로는 있어서 도달은 가능하다. 다만 "Go 라우트 점검" 요청이 route-api에 바로 매칭될 확률은 낮아졌다 | route-api description의 "security가 Go 라우트를 점검할 때"를 "security·qa-engineer가"로 되돌린다(약 10자) | d69ae76↔770fa9e description diff |
| RV2-n3 | ⚪ Nit | 충돌감사 | `agents/backend-dev.md:48·55` vs `:105` | 핵심 원칙 48·55행은 여전히 "이 스택에서 어떻게 코딩하는가는 Skill `domain-backend-api-implementation-patterns`"라고 무조건형으로 쓴다. 대체 문구는 학습 자료 "참고"(105)에만 있다. 105가 더 구체적인 조건부 지시라 우선 적용되는 것으로 읽히므로 충돌은 아니다. 다만 순서상 48행을 먼저 읽는다 | 필요하면 48행 끝에 "(Go 저장소면 학습 자료의 domain-go-* 참조)"를 덧붙인다. 지금 상태로 병합해도 된다 | backend-dev.md grep |
| RV2-R1 | 🔵 Rethink | AI독자(발산) | 에이전트 MD 5종 + new-repo 절차 3 | 질문: 트리거를 두 군데(에이전트 MD 5줄, 대상 저장소 CLAUDE.md 포인터)에 같이 두는 게 맞는가? MD 5줄은 Go 저장소가 아닌 모든 호출에도 상시 비용을 물린다(합계 +878B). 대안: **대상 저장소 포인터를 1차 트리거로 삼고, MD에는 backend-dev 한 줄만 남긴다.** backend-dev만은 Hono 대체 지시가 필요하다. 나머지 4종(architect·devops·qa·security)은 포인터가 이행 P0로 퍼진 뒤 지운다. 그 사이의 공백은 description의 "go.mod가 있는 웹 저장소"가 메운다 | 이행 P0 "첫 줄 표준 포인터"가 기존 Go 저장소에 적용된 뒤 trainer 백로그로 다룬다(변경 동결 중이라 지금은 보류) | MD 바이트 실측(diff 전후 `wc -c`) |
| RV2-R2 | 🔵 Rethink | AI독자·게이트엔지니어 | `principles.md` "표기" 15-16 | 질문: 괄호 표기가 5종(강제·강제(부분)·규율·제안/제안:수단·규율—강제 후보)으로 늘었는데, 이걸 자연어 정의로만 관리하는 게 맞는가? `(규율 — 강제 후보)`는 직전 RV-R2가 제안한 "지위 축 / 강제 축" 분리를 한 규칙에만 임시로 적용한 것이다. 대안: 직전 RV-R3를 구현한다. `check-assets`에 "옵트인 절 ID ⊆ knowledge 머리줄 (제안) ID", "체크리스트 줄의 (제안) 표시 ↔ 머리줄 일치" 두 규칙을 넣는다. 이번 라운드의 전수 대조(18/14/4)가 바로 그 검사의 수작업판이다 | trainer 백로그(구조 변경이라 동결 원칙상 보류) | — |

## 3. 필수 점검 결과

### 3-1. (제안)·(규율)·(강제) 지위 전수 대조 (필수 1)
- 원천(main) 머리줄에서 괄호가 `(제안…)`인 규칙은 18개다: GO-API-05·13, GO-DB-10·16, GO-OPS-08·13·14, GO-SEC-13, GO-ST-04(`(제안: 아키텍처 테스트)`)·06·07·10·11, GO-TST-05·16·17·18, GO-WF-09.
- 옵트인 절("채택을 선언한 경우에만")에 둔 것은 14개로, 18개의 부분집합이다. route-api(API-05·13, ST-10·11, SEC-13), schema-change(DB-10·16), gates(TST-05·16·17·18), ops(OPS-08·13·14)다.
- 나머지 4개(ST-04·06·07, WF-09)는 new-repo:47·62의 체크 줄에 `(제안)`/`(제안, 외부)` 표시와 함께 있다. 절차 5가 이 표시를 옵트인으로 읽게 한다. 올바른 지위다.
- (제안) ID 18개를 5개 스킬에서 grep하되 `제안`이 없는 줄만 남겼더니 0줄이었다. 표시 없이 필수처럼 인용된 곳은 없다.
- `강제 후보` 머리줄은 GO-OPS-01 하나다. 스킬 두 곳 모두 본 체크리스트에 있다(ops:27, new-repo:58).
- 옵트인 절의 "규칙 안의 (제안) 부분" 열거 줄(GO-SEC-03·06·08, GO-TST-06·07·11·15, GO-WF-01, GO-OPS-11·12, GO-DB-13)은 이번 커밋에서 바뀌지 않았다. 직전 라운드의 확인을 그대로 쓴다.
- 결론: **강등도 승격도 남지 않았다.** 예외는 RV2-m1(절차 5의 `(외부)` 문구)과 RV2-m2(GO-ST-02 본문 강화)다. 둘 다 머리줄 괄호가 아니라 문장 수준의 왜곡이다.

### 3-2. principles.md 새 구분 문장 (필수 2)
- `(제안)`·`(제안: 수단)` = "규칙 자체가 제안이다(근거 저장소 1곳 이하)". 이 형태로 남은 머리줄은 GO-ST-04뿐이다. 원천 09 체크리스트도 이 규칙을 (제안)으로 적었고, 직전 라운드에서 선례 없이 위반만 있다는 것을 확인했다. **정확하다.**
- `(규율 — 강제 후보: 수단)` = "규칙은 지켜야 하고 강제 수단만 후보. 채택 선언 없이 적용". 원천 main 07:4와 09:26(표시 없는 필수)의 뜻과 같다. **정확하다.**
- 압축된 문장들도 원천 01과 대조했다. AIF-01 강제 수단 "예외를 검토 ID와 함께 허용 목록에 적게 하는 검사기"는 원천 01:13 "access `patterncheck`는 예외를 `allow.txt`에 검토 ID와 함께 기록하게 한다"를 강제 수단으로 나열한 것과 같다. 뜻은 바뀌지 않았다.
- 한계: 이 두 정의는 원천 00에 없다(RV2-m4).

### 3-3. 에이전트 MD 5종 diff (필수 3)
- `git diff d69ae76 770fa9e -- malgn-agent/agents`의 결과는 5파일, 각 `+1` 줄이고 삭제는 0줄이다. 모두 `### 참고 (상황별 확인)` 바로 아래 첫 줄이다. 필수 절·핵심 원칙·자기검증은 바뀌지 않았다.
- 바이트 변화: architect·devops·qa-engineer·security +146B, backend-dev +294B. BUDGET_UNJUSTIFIED WARN 대상과 수는 그대로다(WARN 14 유지).
- backend-dev:105의 문구는 "이때 구현 방법은 Hono 계열 `domain-backend-api-implementation-patterns` 대신 이쪽을 따른다(보안 요구 `domain-backend-api-security`는 그대로 적용)"이다.
  - 대체 범위가 "구현 방법"으로 한정된다. 보안 스킬은 같은 MD 101행에서 여전히 **필수**("매번 적용")이고, 핵심 원칙 48행의 "무엇을 만족해야 하는가는 `domain-backend-api-security`"도 그대로다. 자기검증 82행의 "언제 정하는가" 대조 의무도 남았다.
  - **보안 스킬 의무를 침범하지 않는다.** 이 표준의 route-api도 description 끝에서 `domain-backend-api-security`를 원론으로 지목해 두 방향이 맞물린다.
  - 남은 것은 48·55행의 무조건형 문장이 먼저 읽힌다는 순서 문제뿐이다(RV2-n3, Nit).
- 문구 명확성: 다섯 줄 모두 `[상황: …]` 조건 + 스킬명 + 역할 형식이라 기존 "참고" 줄 규약과 같다. 조건의 범위 문제는 RV2-m3에 적었다.

### 3-4. description 5종 (필수 4)
| 스킬 | 글자 수 | 바이트 | 트리거 유지 | 비고 |
|---|---|---|---|---|
| domain-go-gates | 231 | 440 | 테스트·게이트·완료 판정, qa/devops/backend-dev | reviewer 주체 빠짐(n2) |
| domain-go-new-repo | 277 | 439 | 신규·이행, "go.mod가 있는 웹 저장소" 관찰 신호 추가 | 직전 약점 1 개선 |
| domain-go-ops | 224 | 457 | 서비스형·장비형 운영, devops/backend-dev/architect | — |
| domain-go-route-api | 256 | 475 | 라우트·계약·보안, backend-dev/architect/security | qa 주체·CORS/IDOR 키워드 빠짐(n2) |
| domain-go-schema-change | 232 | 465 | 쿼리·Tx·격리·마이그레이션, backend-dev/architect/reviewer | qa 주체 빠짐 |

- 글자 수는 `python3 -I`로 문자열 길이를 쟀다. 커밋 메시지의 "224~277자" 주장과 일치한다.
- 오발동 점검: 다섯 개의 작업 명사가 서로 겹치지 않는다(라우트·계약·보안 / 쿼리·Tx·마이그레이션 / 테스트·게이트·완료 / 운영·배포·백업 / 신규·이행·색인).
  - "백업"은 ops(정기 백업)와 schema-change 본문(GO-DB-13 적용 전 백업)에 나오지만, description에서는 ops에만 있다.
  - "마이그레이션 점검"은 schema-change에만 있다.
  - 다섯 모두 "맑은소프트 Go 웹 저장소"로 시작해, Hono·D1용 스킬(`domain-backend-api-implementation-patterns`)과 스택 단어로 구분된다.

### 3-5. 검사기·grep·머리줄 diff (필수 5)
워크트리에서 직접 실행했다. 출력은 scratchpad에 저장했다.
- `pnpm run check-assets`: exit 0, **ERROR 0 · WARN 14 · INFO 10** — 직전과 같다. WARN 14는 BUDGET_UNJUSTIFIED 11(architect 15.5KB, backend-dev 17.9KB, devops 13.1KB, qa-engineer 14.1KB, security 12.8KB 포함) 등이고, 이번 커밋으로 새로 생긴 WARN은 없다. go-web·domain-go 파일에서 나온 WARN은 0건이다.
- `pnpm run check-docs`: exit 0, agents 24/24, skills 46/46, knowledge 48/48 — 3/3.
- `pnpm run check-links`: exit 0, **ERROR 0 · WARN 12** — 기준선과 같다.
- 식별자 grep 2종(CLAUDE.md 규정 그대로, 백틱 앵커 없음):
  - ① hex8·ULID: `malgn-agent/` 전체 4건(기존, 이번 diff 아님). go-web·domain-go 파일 0건. `git diff d69ae76 770fa9e`의 추가 줄 0건.
  - ② `commit \`…\``·`memory \`…\``: 전체 1건(기존). 추가 줄 0건.
  - 보조 grep(날짜·RV-·저장소명·`.go:줄`·이관/폐기): 적중 9건은 모두 `GO-TST-nn`이 `T-[0-9]`에 걸린 오탐이다. `GO-2026-6859`는 공개 Go 취약점 DB ID라 설치 직원도 조회할 수 있다. 직전부터 있던 것이다.
- 머리줄 diff: `grep -hoE '^- \*\*(GO-…|AIF-…)…\*\* *(\(…\) *)*'`로 원천(main) 01~08과 knowledge 8파일을 추출해 정렬했다. GO 규칙은 **105 대 105, diff 0**이다. knowledge 쪽 AIF 9행은 원천 01이 `## AIF-nn` 제목 형식이라 추출 형태가 달라서 생긴 차이이고, 머리줄 불일치가 아니다.
- 스킬 ID 집합 전후 비교(comm): 빠진 ID 0. 추가된 것은 new-repo GO-SEC-02·GO-ST-02, route-api·schema-change GO-WF-02다.

## 4. 트레이드오프
- **트리거 이중화 vs 상시 비용.** MD 5줄(+878B 상시)과 대상 저장소 포인터(Go 저장소에서만 비용)가 함께 들어왔다. 지금은 기존 Go 저장소에 포인터가 아직 없으니, MD 줄은 그 사이를 잇는 다리로 정당하다. 포인터가 퍼진 뒤에는 RV2-R1대로 줄이는 것을 권한다.
- **description 축소 vs 매칭 키워드.** evaluator 반려를 반영해 축소했다(규칙 세부는 본문으로). 그 대가로 qa-engineer 주체와 일부 보안 키워드가 빠졌다(n2). 10자 안팎만 되돌리면 되므로 축소 방침과 함께 갈 수 있다.

## 5. 잘 된 점
- RV-M1을 원천·knowledge·스킬 2곳에서 같은 커밋 시점에 맞췄다(원천은 main 3b3661e). "규칙 필수 / 검사기만 후보"를 머리줄·스킬 체크 줄·principles 정의 세 곳에 같은 말로 적었다.
- 옵트인 절을 다시 돌아 (제안) 18개 중 오분류가 0이 됐다. GO-OPS-13처럼 "채택 안 하면 공백 보고"라는 반대 의무를 ops·new-repo 두 곳에 같이 넣어, 직전 트레이드오프 권고를 정확히 구현했다.
- route-api·schema-change에 "검사기가 없으면 미실행으로 보고"(GO-WF-02) 절차를 넣었다. 검사기가 아직 없는 이행 중 저장소에서 체크리스트가 거짓 통과를 만들지 않는다.
- 에이전트 MD 변경을 각 1줄, `참고` 절로 한정했다. backend-dev에는 대체 범위(구현 방법)와 보존 범위(보안 요구)를 한 문장에 함께 적어 스킬 간 우선순위를 명시했다.
- 식별자·이력 유입 0건. 검사기 3종의 WARN 기준선이 유지됐다.

## 6. 기각된 지적
- (기각) "principles.md AIF-01 압축이 '선례'를 '강제 수단'으로 승격했다" — 원천 01:11-13이 access `patterncheck`를 "강제 수단:" 목록에 넣고 있다. 원문 지위와 같아 기각했다.
- (기각) "ai-workflow.md GO-WF-02의 체크박스 → 불릿 변경이 DoD를 약화시켰다" — 같은 줄에 "실행용 체크리스트는 Skill `domain-go-gates`가 가진다"를 적었고, gates:47이 6개 항목을 체크 줄로 갖고 있다. 형식만 옮긴 것이라 기각했다.
- (기각) "ops SKILL:27의 `[서비스] malgn-go에는 ReadTimeout·WriteTimeout이 없으니`가 [공통] 규칙을 서비스형으로 좁혔다" — 규칙 앞부분은 범위 태그 없이 [공통]으로 적용되고, [서비스] 한정자는 malgn-go 공백 설명에만 붙는다(knowledge ops.md:10과 같은 구조). 기각했다.
- (강등 Minor→Nit, RV2-n3) backend-dev 48·55 대 105의 지시 충돌 — 재현 경로를 세워 봤다. Go 저장소에서 48행만 읽고 Hono 패턴을 적용하는 경로다. 하지만 105행이 같은 문서 안의 더 구체적인 조건부 지시이고, Go 저장소에는 Hono 패턴을 적용할 대상 자체(Hono 라우터·D1)가 없다. 그래서 실제 오적용 가능성이 낮아 강등했다.

## 7. 생략·한계
- 화면 리뷰는 없다(UI 대상이 아니다).
- description 실제 호출률은 골든 eval로 측정하지 않았다. §3-4는 문구 대조에 근거한 판단이다.
- 옵트인 절의 "규칙 안 (제안) 부분" 열거 줄은 이번 커밋에서 바뀌지 않아 knowledge 본문과 다시 대조하지 않았다(직전 라운드의 확인을 승계).
- 원천이 인용한 사설 저장소의 코드 실물은 다시 열지 않았다(이 라운드는 이관물 수정분 대상).

## 8. PM 권고
1. **로컬 병합 가능**(Major 0). Minor 4건은 병합을 막지 않는다. 같은 세션에서 trainer에 한 번에 돌려보내는 것을 권한다. RV2-m1·m2·m3은 new-repo 1파일에서 문장 2~3개를 고치면 되고, m3은 스킬 탈출 분기 1줄로 고칠 수 있다. 전부 위치와 문장이 이 표에 특정돼 있다(미확인 추정 아님).
2. RV2-m4는 `docs/`라 PM이 직접 고칠 수 있다. 원천 00 첫머리에 정본 이전·동결 한 줄을 넣는 것이 가장 싸다.
3. push 시점에 plugin.json·marketplace.json 버전업과 CHANGELOG를 넣는다(RV-n4). 에이전트 MD 5종 변경이 포함되므로 CHANGELOG에 "Go 저장소 조건부 참고 1줄"을 적어 둔다.
4. RV2-R1·R2(=직전 R3)는 백로그로 둔다. R2의 검사 두 규칙을 구현하면 다음 표기 수정 때 이번 같은 전수 수작업 대조가 필요 없다.
