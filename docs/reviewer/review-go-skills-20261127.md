# Go 웹개발 표준 이관 결과물(knowledge/go-web 8 + domain-go-* 스킬 5) 리뷰 보고서

리뷰 페르소나 패널(재사용 4명): `personas/persona-go-backend-standard-realist.md`(수렴), `personas/persona-go-web-security-baseline-auditor.md`(수렴), `personas/persona-go-test-gate-engineer.md`(수렴), `personas/persona-ai-agent-first-reader-rethinker.md`(발산)
리뷰 대상: 워크트리 `.claude/worktrees/agent-a931cd2487d6daad2`, 브랜치 `trainer/go-web-standard-20261127`, 커밋 `d69ae76`(base `24f9418`), 17파일 +972/−8 — `malgn-agent/knowledge/go-web/` 8파일, `malgn-agent/skills/domain-go-{new-repo,route-api,schema-change,gates,ops}/SKILL.md`, 개수 갱신(루트 `CLAUDE.md`·`plugin.json`·`malgn-agent/README.md`·`knowledge/README.md`)
원천: `docs/architecture/go-ai-first/00~09` — 메인 작업트리와 워크트리의 원천 10파일은 `diff -q` 결과 동일하다
직전 리뷰: `docs/reviewer/review-go-ai-first-docs-r3-20261127.md`(Green, 원천 문서 대상)
리뷰 일자: 2026-11-27
수정·실행 액션: 워크트리와 대상 브랜치는 수정하지 않았다. 커밋·push·병합은 하지 않았다. 이 보고서를 쓰고, 페르소나 4개의 "적용 이력"과 INDEX "최근 재사용" 열에 한 줄씩 덧붙인 것만 했다(`docs/reviewer/` 안).

종합 판정: 🟡 **Amber** — Critical 0, Major 1, Minor 5, Nit 4, Rethink 3
**병합 조건**: RV-M1(서버 타임아웃 규칙이 스킬에서 "채택 선언 시에만"으로 강등된 것)을 고치면 Green이다. 고칠 곳은 원천 1줄, knowledge 1줄, 스킬 2줄이다.

## 모드 판정 (재검토 3요소 대조)
- 위임 메시지에 3요소가 모두 있다. target_id `go-ai-first-docs-20261127`(INDEX 52~55행 표기와 일치), 직전 리뷰 경로, 리스크 범주(보안·DB 마이그레이션 규칙, 전 직원 에이전트가 따르는 표준)다.
- 풀패널 강제 승격 조건을 대조했다. 두 조건에 해당한다. ① 이번이 같은 target_id의 **4차**다(누적 4차 이상). ② 리스크 표면이 새로 생겼다. 원천 문서는 배포되지 않는 `docs/`에 있었지만, 이관물은 설치 직원 전원에게 배포되고 자동으로 트리거되는 skills·knowledge다.
- 결론: **풀패널로 처리했다**(발산형 1명 포함, 4명). 동일 대상 축소 4조건은 승격 조건이 우선하므로 판정에 쓰지 않았다.

## 페르소나 재사용 판정 (산출물 게이트)
착수 전에 `docs/reviewer/personas/INDEX.md`의 역할개념 열(52~55행, 그리고 40·45·46·47행의 이관·이식성 관련 행)을 스크리닝했다. 이번 표면은 다섯 가지다. 이관 충실도, 스킬의 AI 실효성, 제품 본문 규율, 검사기, 보안 기본값 누락이다. 이 다섯은 모두 기존 Go 패널 4명의 역할개념 안에 있다. 그래서 신규 페르소나는 0명이다. 위임 지시도 "기존 4개 재사용"이었다.

`persona-semantic-force-preservation-auditor`(40행, 치환 후 강제력 약화)와 `persona-product-body-portability-auditor`(45행, 조회 불가 근거 유입)는 이번 이관 관점과 겹친다. 하지만 별도로 소집하지 않았다. 그 렌즈는 아래와 같이 기존 4명의 평가 항목으로 흡수했다. 6대 요소 본문은 수정하지 않았다.

| 페르소나 | 판정 | 사유 |
|---|---|---|
| persona-go-backend-standard-realist | 재사용 | DB·Tx·마이그레이션 규칙이 원천과 같은 뜻으로 옮겨졌는지, 스킬의 단정(예: R-DB-DRIVER가 `database/sql`을 FAIL시킨다)이 원천의 검사기 범위와 맞는지 대조하는 일이 역할개념 그대로다. 의미강도 감사 렌즈를 흡수했다 |
| persona-go-web-security-baseline-auditor | 재사용 | "스킬만 따라 새 Go 서비스를 만들면 빠지는 보안·복구 기본값"이 이 페르소나의 정의 문장과 같다 |
| persona-go-test-gate-engineer | 재사용 | 강제 표시 보존, 검사기(check-assets·docs·links) 실행, 참조 경로 실재가 "판정 주체 실재" 질문과 같다. 이식성(식별자 grep) 렌즈를 흡수했다 |
| persona-ai-agent-first-reader-rethinker (발산) | 재사용 | "처음 받는 AI 에이전트 입장에서 이 형태가 맞는가"가 스킬 트리거·Read 지시·단독 행동 가능성 점검과 같다 |

## 요약 (2분 규칙)
- **이관 충실도는 매우 높다.**
  - 규칙 머리줄 105개(ID·태그·강제 표시 괄호까지)를 원천과 기계적으로 비교했다. diff는 **0**이다.
  - ID 집합은 원천 02~08과 knowledge 8파일이 같다(105개).
  - 보안(05)·DB(03)·운영(07)은 전문을 대조했고, 02·04·06·08은 단어 단위 diff로 대조했다.
  - 바뀐 것은 저장소 약칭, `파일:줄`, 커밋 해시, 리뷰 번호를 "선례 패턴"이나 현재형 실패 양상으로 바꾼 부분뿐이다. 규칙의 뜻은 유지됐다.
- **Major 1건 — GO-OPS-01(서버 타임아웃 4종)이 스킬에서 "채택을 선언한 경우에만(확정 규칙 아님)"으로 강등됐다.**
  - 원천 머리줄의 `(제안: 아키텍처 테스트)`는 강제 수단이 제안이라는 뜻으로 읽힌다(선례가 5곳 있다). 원천 09 체크리스트도 이 항목을 표시 없이 필수로 둔다.
  - 그런데 knowledge `principles.md`:14가 "(제안)은 확정 규칙처럼 적용하지 않는다"를 새로 덧붙였고, 스킬은 이 규칙을 옵트인 절로 옮겼다.
  - malgn-go에는 `ReadTimeout`·`WriteTimeout`이 없다. 그래서 스킬을 따르는 AI는 타임아웃이 없는 서버를 만들게 된다.
- **(제안)·(미결) 분리는 잘 됐다.** 스킬 5개 모두 "채택을 선언한 경우에만" 절을 두었다. 규칙 일부만 (제안)인 경우(GO-SEC-03 세션 전체 폐기, GO-TST-06 `:0` 등)도 따로 적었다. 예외는 RV-M1과, 이행 P0 목록에서 (미결) 표시가 빠진 것(m2)이다.
- **제품 본문 규율을 통과했다.**
  - CLAUDE.md의 두 grep을 실행했다. 신규 13파일에서 0건이다. 전체 `malgn-agent/`의 기존 4건은 이번 diff가 아니다.
  - 저장소 이름, `파일:줄`, RV/T 번호, 날짜는 0건이다.
  - `malgn-go`·`malgn check`·R-* 이름은 r3-m3 결정대로 남겼다.
- **검사기를 통과했다.** check-assets는 ERROR 0·WARN 14, check-links는 ERROR 0·WARN 12로 기준선과 같고 증가는 0이다. check-docs는 개수 대조 3/3이다. 신규 파일에서 나온 WARN은 0건이다. `${CLAUDE_PLUGIN_ROOT}` 경로 8개와 Skill 참조 3개가 모두 실재한다.

## 1. 지적 사항
| ID | 심각도 | 페르소나 | 위치 | 문제 | 개선안 | 확인방법 |
|---|---|---|---|---|---|---|
| RV-M1 | 🟠 Major | 보안기본값·백엔드현실 | `skills/domain-go-ops/SKILL.md:46`, `skills/domain-go-new-repo/SKILL.md:60`, `knowledge/go-web/principles.md:14`, 원천 `07-stability-and-ops.md:4`·`09-roadmap-and-checklist.md:26` | GO-OPS-01(타임아웃 4종 + `MaxHeaderBytes`)이 ops 스킬에서 **"채택을 선언한 경우에만 (확정 규칙 아님)"** 절에 들어갔다. new-repo는 "(GO-OPS-01은 (제안))"를 덧붙였다. 근거는 셋이다. ① 표기 정의상 (제안)은 "근거 저장소 1곳 이하"인데, 원천 07:5-10에는 선례가 5곳(장비형 3곳은 값까지)이다. 그러니 `(제안: 수단)`은 강제 수단이 제안이라는 뜻이다. ② 원천 09:26은 이 항목을 표시 없이 필수로 둔다. ③ `principles.md`:14의 새 문장 "확정 규칙처럼 적용하지 않는다 — 저장소가 채택을 선언할 때만 건다"가 이 모호함을 옵트인 쪽으로 확정했다. **재현 경로**: 새 서비스형 저장소에서 AI가 ops 스킬을 따른다 → 채택을 선언하지 않으면 GO-OPS-01을 건너뛴다 → malgn-go 기본값에는 `ReadTimeout`·`WriteTimeout`이 없다(`principles.md` "malgn-go 현재 공백" ③) → 느린 본문 전송(slowloris)이 연결을 점유하고, 응답 무기한 대기가 생긴다. GO-OPS-02의 관계식 `… < WriteTimeout`도 항이 비어 판정할 수 없다 | ① 원천 07·knowledge ops.md 머리줄을 `(규율) … 강제 후보(제안): \`&http.Server{\` 필드 누락 아키텍처 테스트`처럼 지위와 강제 수단을 나눠 적는다. ② ops 스킬의 GO-OPS-01을 "타임아웃·종료" 체크리스트 본문으로 옮긴다. ③ new-repo:60의 "GO-OPS-01은 (제안)"을 지운다. ④ 같은 `(제안: 수단)` 형태인 GO-ST-04도 원천에서 지위를 하나로 정한다(선례 없이 위반만 있으므로 지금처럼 제안이 맞을 수 있다). ⑤ `principles.md` "표기"에 `(제안: 수단)` 형태를 쓰지 않는다는 한 줄을 넣는다 | 원천 07:4-12, 09:26과 knowledge ops.md:5-11, principles.md:12-14, 스킬 2곳을 Read로 열어 대조했다. `grep -n "(제안:"`으로 같은 형태가 GO-ST-04·GO-OPS-01 2건뿐인 것을 확인했다 |
| RV-m1 | 🟡 Minor | 보안기본값 | `skills/domain-go-new-repo/SKILL.md:43-78`(원천 09 §1에서 승계) | 부트스트랩 체크리스트에 기본 보안 항목이 빠져 있다. GO-SEC-02(이중 방어·503), 11(재인가), 12(IDOR·principal에서 org id), 15(시크릿), 16(비밀 누출 테스트), 17(프록시 헤더·Host 허용 목록), 21(로그인 잠금)과 [장비] GO-ST-02(신뢰 경계 바이너리)다. route-api 스킬에는 모두 있지만, "새 저장소"로 트리거된 AI는 new-repo만 열고 끝낼 수 있다. 원천을 그대로 옮긴 결과라 이관 결함은 아니다 | [공통] 끝에 "- [ ] 첫 라우트 전에 Skill `domain-go-route-api`의 '체크리스트 — 보안'을 전부 돈다(GO-SEC-01~21)" 한 줄과 [장비] GO-ST-02 한 줄을 넣는다. 원천 09 §1에도 같이 넣는다 | 스킬이 참조하는 ID 집합과 knowledge가 정의한 ID 집합을 `comm`으로 비교했다. 스킬 어디에도 없는 ID는 AIF-08·GO-SEC-19·20(범위 표기 18~20으로 포함)·GO-ST-02다. new-repo 체크리스트 ID는 눈으로 대조했다 |
| RV-m2 | 🟡 Minor | 백엔드현실 | `skills/domain-go-new-repo/SKILL.md:82-83` | 원천 09 §2는 저장소별 P0/P1 표였다. 이를 모든 저장소에 적용되는 P0/P1로 일반화하면서 표시가 빠졌다. "핸들러 SQL을 저장 계층으로(GO-ST-03)"는 (미결 5), "단일 게이트 명령(GO-TST-12)"은 (미결 4)이고, 원천의 단일 게이트 + 메타 행은 (제안)이다. 그 결과 이행 우선순위가 원천보다 확정적으로 읽힌다 | P0 각 항목 뒤에 원천 표시((미결 5)·(미결 4))를 붙인다. 이 목록이 저장소별 표를 일반화한 권고 순서라는 점을 한 줄로 적는다 | 원천 09:47-58의 표와 스킬 82-84를 대조했다. 머리줄 표시는 knowledge structure.md:26, testing-gates.md:54에서 확인했다 |
| RV-m3 | 🟡 Minor | 보안기본값 | `skills/domain-go-ops/SKILL.md:48`, `skills/domain-go-new-repo/SKILL.md:73` | 백업 **공백** 표시가 스킬에서 사라졌다. knowledge ops.md:70은 "백업·복구는 공백이다"인데, ops 스킬은 "(제안) GO-OPS-13 정기 백업…"으로만 옵트인 절에 둔다. GO-OPS-13은 `[공통]`인데 new-repo 체크리스트에는 [서비스]에만 있고 [장비]에는 없다(원천 09:38 승계). 채택하지 않으면 백업 없음이 조용히 기본값이 된다 | ops 스킬 절차에 "GO-OPS-13을 채택하지 않으면 '백업·복구 리허설 없음(공백)'을 완료 보고의 남은 위험에 적는다" 한 줄을 넣는다. new-repo는 GO-OPS-13을 [공통]으로 옮긴다 | knowledge ops.md:70-75, 스킬 2곳, 원천 09:38을 대조했다 |
| RV-m4 | 🟡 Minor | AI독자(발산) | `agents/backend-dev.md:48,55,106`, `skills/domain-backend-api-security/SKILL.md` description | 에이전트 MD가 이 스킬과 연결되지 않아 호출이 충돌할 수 있다. backend-dev는 "이 스택에서 어떻게 코딩하는가는 Skill `domain-backend-api-implementation-patterns`"(Hono·D1)를 무조건형으로 지시한다. Go 저장소에서도 이 지시가 먼저 읽힌다. route-api는 description에서 `domain-backend-api-security`를 함께 보라고 하지만, 반대 방향(그 스킬 → Go 스킬)의 포인터는 없다. description만으로도 호출될 수는 있지만(아래 §5), MD의 명시 지시가 경쟁하는 자리에서는 불리하다 | backend-dev "학습 자료 — 참고"에 `[상황: Go 저장소(go.mod)] Skill \`domain-go-new-repo\`(작업별 domain-go-*)` 한 줄을 넣는다(약 100B, WARN 수는 그대로 유지된다). `domain-backend-api-implementation-patterns` description 끝에 "Go 저장소면 domain-go-route-api" 한 구절을 넣는다. devops·qa-engineer는 description 트리거로 충분하다 | backend-dev.md 1-8·48·55·106행을 Read했다. check-assets 출력에서 BUDGET_UNJUSTIFIED 대상 5개 MD를 확인했다 |
| RV-m5 | 🟡 Minor | 게이트엔지니어 | `knowledge/go-web/principles.md:14` vs 원천 `00-README.md` 표기 절 | 정본이 두 벌이 됐다. 105개 규칙이 `docs/architecture/go-ai-first/`(배포 안 됨)와 knowledge(배포)에 같이 있다. 그리고 이미 한 문장이 갈렸다(principles.md:14의 "확정 규칙처럼 적용하지 않는다"는 원천 00에 없다). 앞으로 RV-M1 같은 수정을 한쪽에만 하면 조용히 어긋난다 | 이관 뒤의 정본은 knowledge라고 원천 00 첫머리에 적고, 원천은 동결한다. 또는 09 §4의 "이관 전 대조(제안)" 중 머리줄 비교를 `scripts/`의 검사로 만든다(이번 리뷰의 105행 diff를 그대로 쓸 수 있다) | `grep -o '(제안)'` 개수가 원천 01-08은 32, knowledge는 34다. 차이의 출처를 principles.md:14 등에서 확인했다 |
| RV-n1 | ⚪ Nit | 백엔드현실 | `knowledge/go-web/db-migrations.md:47` | "잠금 순서 오류는 리뷰에서야 적발된다"는 원천의 사례 1건("scan에서는 … 적발됐다")을 일반 단정으로 부풀린 것이다 | "잠금 순서 오류는 리뷰 전에는 드러나지 않기 쉽다" | 원천 03:51과 대조했다 |
| RV-n2 | ⚪ Nit | 백엔드현실 | `knowledge/go-web/structure.md:39` | GO-ST-04 이행 경로가 "09 §2 계획"에서 "래칫(GO-TST-17)"으로 바뀌었다. GO-TST-17은 (제안, 외부)인데 표시가 없다 | "래칫(GO-TST-17, 제안)" | 단어 diff에서 확인했다 |
| RV-n3 | ⚪ Nit | 보안기본값 | `skills/domain-go-route-api/SKILL.md:52` | GO-SEC-12의 [장비] 처리(RBAC + `HandleSelf`)가 체크리스트에 없다. [서비스]만 적혀 있다 | "[장비] RBAC + `HandleSelf`" 구절을 덧붙인다 | knowledge security.md:43-47과 대조했다 |
| RV-n4 | ⚪ Nit | 게이트엔지니어 | `malgn-agent/.claude-plugin/plugin.json` | `malgn-agent/`가 바뀌었지만 버전은 그대로다. 결함은 아니다. 루트 CLAUDE.md:28에 따라 push 직전 release 커밋(plugin.json·marketplace.json·CHANGELOG)이 필요하다는 것을 PM에 알린다 | push 시점에 버전업을 한다 | CLAUDE.md:28과 diff로 확인했다 |
| RV-R1 | 🔵 Rethink | AI독자(발산) | 트리거 구조 전반 | 질문: 스킬이 호출되는 지점을 에이전트 MD나 description 매칭에 두는 것이 맞는가? 대안: **대상 Go 저장소의 `CLAUDE.md`가 트리거를 들고 다니게 한다.** new-repo 절차 3이 이미 그 파일에 malgn-go 모드를 적게 하고, GO-WF-07이 규칙 한 줄 형식을 요구한다. 그래서 첫 줄 템플릿 `형태: 서비스형(mode=schema) · Go 표준: Skill domain-go-new-repo(작업별 domain-go-*)`을 절차에 넣으면 된다. 그 저장소에서 일하는 모든 에이전트·세션의 컨텍스트에 트리거가 항상 실린다. 에이전트 MD 예산을 쓰지 않고, description 매칭의 확률성도 피한다 | new-repo 절차 3을 위 템플릿 한 줄로 바꾼다. 기존 저장소 이행 P0에 "CLAUDE.md 첫 줄에 형태·표준 포인터"를 추가한다 | — |
| RV-R2 | 🔵 Rethink | AI독자(발산) | 표기 체계(`principles.md` "표기") | 질문: 괄호 하나에 지위(채택/제안/확정)와 강제 수단(강제/부분/규율)을 같이 담는 것이 맞는가? RV-M1은 `(제안: 수단)`이 "규칙이 제안"인지 "강제 수단이 제안"인지 구별되지 않아 생겼다. 대안: 두 축으로 나눈다. `[지위: 채택|제안|확정] [강제: 테스트명|부분|규율|후보:…]`. 스킬의 "채택을 선언한 경우에만" 절은 **지위=제안**인 것만 받는다는 규칙이 기계적으로 성립한다 | 원천과 knowledge의 표기 절을 개정한다. 머리줄 105개를 한 번 다시 쓰면 된다(머리줄 diff 스크립트로 검증할 수 있다) | — |
| RV-R3 | 🔵 Rethink | 게이트엔지니어·AI독자 | 검사 체계 | 질문: 스킬과 knowledge의 ID 정합을 사람 리뷰에 맡기는 것이 맞는가? 대안: `check-assets`에 "domain-go-* 스킬이 인용한 ID ⊆ knowledge/go-web 정의 ID", "옵트인 절의 ID는 knowledge 머리줄이 (제안)인 것만"이라는 두 규칙을 넣는다. 두 번째 규칙이 있었다면 RV-M1은 머리줄과 표기 정의의 모순으로 검출됐을 것이다 | trainer 백로그로 둔다 | — |

## 2. 이관 충실도 표본 대조 (필수 1 — 보안·DB 우선 34건)
머리줄 105개는 기계 비교로 전수 일치했다(`grep -hoE '^- \*\*(GO-…)…\*\* *(\(…\) *)+'` 추출, 정렬 후 `diff` 결과 0). 아래는 **본문**(하위 줄·이유·예외·공백 표시)을 줄 단위로 대조한 결과다.

| # | 규칙 | 대조 포인트 | 결과 |
|---|---|---|---|
| 1 | GO-SEC-01 | 공개 경로 정확 집합 강제, 선례를 패턴으로 바꿈 | 일치 |
| 2 | GO-SEC-02 | 이중 방어, 503 | 일치 |
| 3 | GO-SEC-03 | 회전 굵은 글씨 유지, 세션 전체 폐기 (제안) 유지, "프레임워크가 제공"→"malgn-go가 제공" | 일치(같은 대상) |
| 4 | GO-SEC-04 | idle/absolute, 선례 값 3쌍 | 일치 |
| 5 | GO-SEC-05 | Origin 없는 요청 통과 → Bearer 별도 인증 | 일치 |
| 6 | GO-SEC-06 | 헤더 5종, [장비] 헤더 테스트 (제안) | 일치 |
| 7 | GO-SEC-07 | 근거 "8곳"→"조사한 사내 저장소 전부" | 일치 |
| 8 | GO-SEC-08 | IdP 대체의 "미확인" 유지, CLI 생성 (제안) | 일치 |
| 9 | GO-SEC-10 | 강제(부분) 서술, [서비스] 범위 단서 | 일치 |
| 10 | GO-SEC-11 | fail-closed, `return nil` 분기 복사 금지와 그 이유 | 일치 |
| 11 | GO-SEC-12 | "공백: malgn-go에 소유권 헬퍼가 없다", [장비] HandleSelf | 일치 |
| 12 | GO-SEC-13 | (제안), 3단 차단, dial 재검사 굵은 글씨 | 일치 |
| 13 | GO-SEC-15 | "R-SECRET은 DSN 규칙뿐, 나머지는 규율" | 일치 |
| 14 | GO-SEC-17 | 사고를 현재형 양상으로 바꿈, Host 목록이 비면 기동 거부 | 일치 |
| 15 | GO-SEC-18 | 트리거 + GRANT, 행위자 스냅숏 | 일치 |
| 16 | GO-SEC-19 | 같은 tx, 실패 시 변경도 실패 | 일치 |
| 17 | GO-SEC-20 | delete guard, CHECK 하한, 왕복 우회 양상, 해시 체인 선택 | 일치 |
| 18 | GO-SEC-21 | 5회/15분·30회/15분, 더미 해시, DoS 3안 | 일치 |
| 19 | GO-DB-01 | (확정), sqlx·ORM·로더 금지, 이유 | 일치 |
| 20 | GO-DB-02 | (미결 3), 이행 대상 | 일치(구체 저장소를 일반화) |
| 21 | GO-DB-05 | "우회 검사기는 없다" 유지 | 일치 |
| 22 | GO-DB-06 | `db.New(malgn.DB(ctx))` 금지와 그 이유 | 일치 |
| 23 | GO-DB-07 | R-TX-EXTERNAL 탐지 범위 3줄, 규율로 남는 것 목록, 예제 코드 | 일치(코드 주석의 선례 출처만 삭제) |
| 24 | GO-DB-08 | 5단계 순서, WithoutCancel 5s | 일치(잠금 순서 문장만 n1) |
| 25 | GO-DB-09 | 모드표 3행, "SQL 인젝션 방어가 아니다" 굵은 글씨, 앱명을 "사용" 열로 일반화 | 일치 |
| 26 | GO-DB-10 | (제안), RV-492 → "판정 입력 테이블을 앱 역할이 쓸 수 있으면 판정이 조작된다"로 이유 보존 | 일치 |
| 27 | GO-DB-11 | 연결 수, pragma 되읽기, 0600/0700, BUSY 3회 | 일치 |
| 28 | GO-DB-12 | [서비스] 공백, 미결 1 | 일치 |
| 29 | GO-DB-13 | 거부 3조건, (a)/(b), "serve는 복원하지 않는다", 복원 (제안) | 일치 |
| 30 | GO-DB-14 | **[서비스] 공백**(too-new 무시 → 롤백 시 조용히 돈다), 해결처를 "선결 4"에서 principles.md "공백 4"로 바꿈 | 일치 |
| 31 | GO-DB-15 | `_r1` 누적 금지와 그 이유, 2회 적용 무해 | 일치 |
| 32 | GO-DB-16 | (제안), lock_timeout·CONCURRENTLY·expand/contract | 일치 |
| 33 | GO-OPS-12 | 배포 8단계, 롤백 스키마 확인 (제안) | 일치 |
| 34 | GO-OPS-13 | (제안), "백업·복구는 공백이다" | knowledge는 일치, 스킬에서 공백 표시가 빠짐(m3) |

추가 확인:
- `(외부 자료, 미검증)`: 원천과 knowledge의 영역 파일별 개수가 같다. 0개 차이(02~08, `grep -o` 대조). principles.md의 1개 증가분은 표기 정의 줄이다.
- (미결)·(제안)·공백·미확인 개수를 영역별로 대조했다. 차이는 머리 공통 문장("강제 표시…", "malgn-go 현재 공백" 참조)으로 늘어난 것뿐이고, 줄어든 것은 0건이다.
- 스킬에서 (제안)·(미결)이 확정 규칙처럼 쓰였는지 점검했다. 5개 스킬 모두 옵트인 절이 있다. 규칙 안의 (제안) 부분도 각 스킬 마지막 줄에 열거했다. 예외는 RV-M1(반대 방향의 과잉 강등)과 m2(이행 P0의 미결 표시 누락)다.

## 3. 페르소나별 관점

### Go 백엔드 현실주의자
- 스킬의 기술 단정을 원천 검사기 범위와 대조했다. 모두 맞다.
  - schema-change:21 "서비스형에 `database/sql`을 들이면 R-DB-DRIVER가 FAIL" — 원천 02:42-44 금지 목록과 일치한다.
  - schema-change:41의 R-TX-EXTERNAL 범위 요약 — 원천 03:21-25와 일치한다.
  - route-api:32 R-RESPONSE `http.Error` 금지 — 04:39와 일치한다.
- 이행 P0 일반화에서 미결 표시가 빠졌다(m2). DB 문장 하나가 일반화로 부풀려졌다(n1).

### 보안 기본값 감사관 — "스킬만 따라 새 Go 서비스를 만들면 빠지는 것" (필수 5)
| 항목 | 스킬 경로 | 판정 |
|---|---|---|
| 인증 게이트·공개 경로 집합 | new-repo:51, route-api:42 | 있음 |
| IDOR(principal에서 org id·WHERE 소유권·404) | route-api:52, gates:35. new-repo는 GO-TST-09만 있음 | 있음(부트스트랩 경로는 m1) |
| 시크릿(DSN env 이름·AES-GCM·비밀 스캔) | route-api:54-55, gates:40 | 있음(new-repo에 없음, m1) |
| **서버 타임아웃** | ops:46 옵트인 | **강등됨, RV-M1** |
| Tx 안 외부 호출·풀 고갈 | schema-change:41 | 있음 |
| 마이그레이션 안전(전진 전용·sha256·too-new 공백·동결) | schema-change:31·36·43-45 | 있음. 서비스형 too-new 공백과 롤백 확인을 명시함 |
| 운영 DDL 잠금(lock_timeout·CONCURRENTLY) | schema-change:49 옵트인 | 원천 (제안)을 충실히 옮김. 트레이드오프 §4 참조 |
| 백업 공백 표시 | ops:48 | 공백 표시가 사라짐, m3 |
| 프록시 헤더·로그인 잠금 | route-api:56·58 | 있음 |

### 테스트·게이트 엔지니어 (필수 3·4)
- 검사기 실행 결과(워크트리에서 직접 실행, 출력은 scratchpad에 저장):
  - `pnpm run check-assets`: exit 0, **ERROR 0 · WARN 14** · INFO 10. 기준선 14 대비 증가 0이다. WARN 대상에 go-web·domain-go 파일은 0건이다.
  - `pnpm run check-docs`: exit 0. agents 24/24, skills 46/46, knowledge 48/48. 3/3 통과다.
  - `pnpm run check-links`: exit 0, **ERROR 0 · WARN 12**. 기준선 12 대비 증가 0이다. 신규 파일 WARN은 0건이다.
- frontmatter: 5개 스킬 모두 `name`이 디렉터리명과 같다. description은 377~426자로 1024자 미만이다.
- `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/*.md` 참조 8종이 모두 실재한다. Skill 참조(`domain-go-new-repo`·`domain-devops-deployment-patterns`·`domain-pre-deployment-verification-gate`)도 실재한다. 스킬이 인용한 ID 110개는 모두 knowledge에서 정의돼 있다(미정의 0).
- 제품 본문 grep(CLAUDE.md 60·61행):
  - 신규 13파일에서 0건이다. `malgn-agent/` 전체로는 기존 4건이 있고, `git diff 24f9418 HEAD`의 추가 줄에서는 0건이다.
  - 저장소명 정규식(millewall…·`\bkc\b`·`\bvpn\b` 등)에 걸린 것은 `Access-Control-Allow`의 "Access" 1건뿐이다(오탐).
  - `파일:줄` 패턴, `RV-`·`T-nnn`, 날짜, 이관 경위 어휘는 0건이다(`폐기` 3건은 세션 폐기라는 기술 용어다).
  - `docs/`를 가리키는 것은 대상 저장소의 `docs/modules.md`뿐이다. 이 저장소의 미배포 docs는 참조하지 않는다.

### AI 에이전트 첫 독자 (발산형, 필수 2·6)
- **트리거 description**: 다섯 개 모두 "맑은소프트 Go 웹 저장소" + 작업 동사 + 규칙 ID 접두어 + 대상 에이전트명을 갖췄다. 스킬끼리의 경계도 서로 배타적이다(라우트 / 쿼리·마이그레이션 / 테스트·게이트 / 운영 / 신규·색인).
  - 약점 1: "맑은소프트 Go 웹 저장소"라는 판별을 AI가 스스로 해야 한다. go.mod·malgn-go 같은 관찰 가능한 신호는 new-repo·schema-change에만 있다.
  - 약점 2: route-api는 `domain-backend-api-security`와 겹친다. route-api가 "함께 본다"고 써서 공존 관계는 정리했지만, 반대 방향 포인터가 없다(m4).
- **작업 유형 → Read 지시**: 다섯 개 모두 "~를 만지면 → 경로" 형식이라 명확하다. new-repo의 지도 표가 나머지 넷의 "그 밖의 작업" 폴백이 된다.
- **한 스킬만 열어 행동할 수 있는가**: route-api·schema-change는 체크리스트만으로 무엇을 확인할지 정해진다. 구현에 필요한 코드 형태(등록 헬퍼, Tx 예제, 봉투 JSON)는 knowledge 한 파일을 Read하면 나온다. "얇은 스킬 + 정본 1곳" 설계가 의도대로 작동한다. new-repo만 열고 끝나는 경로는 보안 항목이 빠진다(m1).
- **에이전트 MD 한 줄 연결이 필요한가**: 필요하다. 단 **backend-dev 한 곳만**이다.
  - description만으로도 호출될 수는 있다. 현실성은 중간 이상이다. 서브에이전트에도 Skill 도구와 스킬 목록이 주어지고(backend-dev frontmatter `tools`에 Skill이 있다), description에 "backend-dev가 Go 엔드포인트를 구현할 때"가 명시돼 있다.
  - 그러나 backend-dev MD가 Hono 구현 스킬을 무조건형으로 지시한다(48·55행). 명시 지시와 description 매칭이 경쟁하면 명시 지시가 이긴다. 그래서 그 자리에 조건부 한 줄이 필요하다(m4).
  - 더 근본적인 해법은 RV-R1이다. 대상 저장소 CLAUDE.md가 트리거를 들고 다니게 한다.
  - "대상 5종 MD가 모두 예산 초과라 손대지 않았다"는 trainer의 판단 근거는 사실이다(check-assets BUDGET_UNJUSTIFIED 5건). 다만 한 줄 추가는 WARN 수를 바꾸지 않는다.

## 4. 트레이드오프
- **(제안) 옵트인 원칙 vs 안전 기본값.** "(제안)은 채택 선언 시에만"(principles.md:14)은 근거가 약한 규칙이 확정처럼 퍼지는 것을 막는다. 위임 요구 1번과도 맞는다. 대가는 안전 기본값까지 옵트인이 될 수 있다는 점이다. 백업(GO-OPS-13), 운영 DDL 잠금(GO-DB-16), 접속 역할 검증(GO-DB-10)이 그렇다. 권고는 이렇다. 원칙은 유지한다. 지위가 오분류된 GO-OPS-01만 바로잡는다(M1). 나머지 (제안) 안전 항목은 "채택하지 않으면 남은 위험으로 보고"라는 반대 의무를 붙인다(m3 방식). 이렇게 하면 근거 기준을 지키면서도 공백이 조용히 사라지지 않는다.
- **에이전트 MD 연결 vs 예산.** 한 줄은 상시 비용이 약 100B다. 연결하지 않으면 backend-dev에서 오호출(Hono 패턴 적용)이 생길 위험이 있다. backend-dev에만 넣고 나머지는 description에 맡기는 것이 비용 대비 효과가 가장 좋다. RV-R1을 채택하면 MD 줄은 나중에 지울 수 있다.

## 5. 잘 된 점
- 머리줄 105개 diff 0, ID 집합 동일, 외부 자료 표지 개수 동일. "줄머리 대조 diff 0"이라는 커밋 메시지 주장을 독립 재현으로 확인했다.
- 출처 식별자를 지우면서 **이유를 현재형으로 보존**했다. RV-492는 "판정 입력 테이블 쓰기 → 판정 조작"이 됐고, rc4.2·T-203은 "대상 환경 미실행 검증 → 결정적 FAIL이 출시 후보까지"가 됐다. 규칙의 "왜"가 남아 AI가 예외 상황에서도 판단할 수 있다.
- "malgn-go 현재 공백" 절을 principles.md 한 곳에 모으고, 각 규칙이 번호(①~④)로 그곳을 가리키게 했다. 원천의 "09 §3 선결 N"이라는 배포되지 않는 참조를 배포 가능한 참조로 바꾼 좋은 처리다.
- 스킬마다 "채택을 선언한 경우에만" 절을 두고, 규칙 안의 부분 (제안)까지 열거했다. 위임 요구 1번에 정확히 맞는 구조다.
- r3에서 붙인 조건 세 가지(r3-m1 knowledge 고아 방지, r3-m2 개수 4곳 갱신, r3-m3 malgn-go 이름 보존)가 모두 반영됐다. 검사기 3종에서 WARN 증가가 0이다.

## 6. 기각된 지적
- (기각) "schema-change의 'R-DB-DRIVER가 database/sql을 FAIL'은 과장이다" — 원천 02:42-44에 금지 목록으로 명시돼 있다(테스트 파일만 제외). 근거가 있어 기각했다.
- (기각) "principles.md 9,192B는 '파일당 9KB 이내'를 초과한다" — 9,192B는 8.98KiB이고, 원천 09 §4의 KB 단위로 보면 이내다. 기각했다.
- (기각) "knowledge 안의 `principles.md` 맨 이름 참조는 경로 규약 위반이다" — 같은 폴더 문서를 가리킨다고 각 파일 첫머리에 "플러그인 루트 기준 `knowledge/go-web/principles.md`"로 명시돼 있고, check-links에서 신규 WARN이 0이다. 기각했다.
- (강등, Minor→Nit) GO-API-08 "대조한다"가 "대조할 수 있다"로 바뀐 것 — 규칙이 아니라 특정 저장소의 사실을 일반화하면서 어조가 바뀐 것이다. 규칙 강도는 변하지 않았다. 표에는 싣지 않았다.

## 7. 생략·한계
- 화면 리뷰는 없다(UI 대상이 아니다).
- 원천 01→principles.md, 02·04·06·08은 단어 diff로 대조했다. 03·05·07은 전문 대조다. 원천이 인용한 사설 저장소의 코드 실물은 다시 열지 않았다. 이 라운드의 대상은 원천→이관물의 의미 보존이고, 원천↔코드 대조는 1~3차에서 끝났다.
- description 트리거의 실제 호출률은 실행 실험(골든 eval)으로 측정하지 않았다. §3의 판단은 frontmatter·MD 구조에 근거한 추정이다.

## 8. PM 권고
1. trainer에 RV-M1을 수정 위임한다. 원천 07:4, knowledge ops.md:5, ops 스킬 46행을 본문으로 옮기고, new-repo:60을 고친다. 같은 커밋에 m3(백업 공백 반대 의무)와 m2(P0 미결 표시)를 함께 넣는 것을 권한다. 셋 다 한두 줄 수정이다. "미확인 추정치"가 아니라 위치와 문장이 이 표에 특정돼 있다.
2. m1·m4는 같은 라운드에 처리할 수 있다. new-repo에 1줄, backend-dev MD에 1줄, Hono 스킬 description에 1구절이다. m4는 에이전트 MD 변경이라 그 등급 판정을 따른다.
3. 수정 후 재검토는 **축소 모드**로 충분하다. 4차를 넘는 누적이라 승격 조건 ④가 다시 걸리므로, PM이 "RV-M1 착지 확인 한정"을 명시해 위임한다. 확인할 것은 머리줄 diff 스크립트 재실행과 스킬 2곳 Read다.
4. push 시점에 plugin.json·marketplace.json 버전업과 CHANGELOG를 잊지 않는다(n4).
5. RV-R1~R3은 백로그로 둔다. R1(대상 저장소 CLAUDE.md 트리거 줄)은 비용이 작고 효과가 커서 다음 Go 저장소 이행 때 시범 적용을 권한다.
