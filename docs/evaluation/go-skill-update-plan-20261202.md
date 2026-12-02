# Go 스킬·knowledge 개편 계획 — malgngo-core 기본 베이스 (계획 단계, 2026-12-02)

- 작성: trainer(계획만 함. 이 파일 말고는 아무 파일도 고치지 않았음)
- 계획을 채택할지는 사용자와 evaluator가 정한다. 채택되면 trainer가 워크트리(`isolation:"worktree"`)에서 초안을 쓰고 커밋하고, 그 뒤 reviewer → evaluator 순으로 넘긴다.
- 사용자 요청: "지금까지 내용을 바탕으로 go 개발을 잘할 수 있도록 스킬과 knowledge 를 업데이트해줘. malgngo-core 를 기본 베이스로 하고 우리가 정한 가이드를 따르게 해줘." 사용자가 변경 동결의 예외로 직접 승인했다.

---

## 0. 요약 (먼저 볼 것)

1. **구조 권고 (선택지 B)**: 스킬 이름은 5개 그대로 둔다. `domain-go-new-repo`는 **판정 라우터**로 바꾸고, 같은 디렉터리에 절 파일 두 개를 새로 둔다: 코어 트랙 `core-track.md`(신설)와 기존 저장소 트랙 `legacy-index.md`(지금 체크리스트를 옮김). 작업별 스킬 4개(`route-api`·`schema-change`·`gates`·`ops`)와 `knowledge/go-web/` 8개 파일은 **"malgngo-core를 쓰지 않는 기존 저장소"의 규칙 정본으로 범위만 좁히고 내용은 유지**한다.
   - 이름을 유지하는 이유: 코어의 프로젝트 틀(`docs/guide/templates/CLAUDE.md`), malgngo-sample, subtrack, malgngo-core의 CLAUDE.md 첫 줄이 모두 `Go 표준: Skill domain-go-new-repo(작업별 domain-go-*)`를 가리킨다. 이름을 바꾸면 이 포인터들이 끊긴다.
2. **코어 규칙은 옮겨 적지 않는다.** 코어 트랙은 판정, 진입점, 플러그인 고유 규율만 담는다. 플러그인 고유 규율은 sample 베끼기, 코어 소스 안 읽기, 막히면 코어 피드백, 완료 조건(check 0 + 시험 건너뜀 0 + 실제 기동), claimed/verified 보고, 역할별 확인 항목이다. 코어의 규칙·이름·정답·검사 이름·공백 목록은 하나도 옮기지 않는다.
3. **코어 가이드를 가리키는 방식 (권고 A+D)**: 고정 앵커는 세 개뿐이다 — 이웃 clone `../malgngo-core`, 가이드 지도 `docs/guide/README.md`, 새 프로젝트 `docs/guide/new-project.md`(·`.sh`). 이미 만든 프로젝트에서는 **그 프로젝트 CLAUDE.md의 "먼저 읽을 것"을 따른다**. 시작 전에 코어가 있는지 확인하는 게이트를 두고, 없으면 기억이나 플러그인 내용으로 대신 채우지 않고 멈춰서 보고한다. 버전 번호, 검사 이름, 가이드 안쪽 파일 경로는 본문에 적지 않는다. 그래서 코어가 v0.1.1로 바뀌어도 어긋나지 않는다.
4. **상시 비용**:
   - 에이전트 MD는 5곳에서 한 줄씩 바꾸고 바이트 순증 0을 목표로 한다.
   - `common-*`은 바꾸지 않는다.
   - Go 스킬 description 5개(매 세션 스킬 목록에 실림, 현재 2,387 B)는 이 값 이하로 유지한다.
   - 늘어나는 것은 조건부 비용인 skills 영역이다. 약 +11~13 KB로 추정한다.
5. **사용자 판단이 필요한 것 7건(§9)**. 가장 중요한 것은 **D1(배포 시점)**이다. 코어가 아직 로컬 전용이어서 지금 전 직원에게 push하면 다른 직원은 모두 "코어 없음" 게이트에서 멈춘다. 권고: 로컬 병합까지만 하고, push는 코어 저장소가 공유된 뒤에 한다.

---

## 1. 현황 대조 (실측)

### 1.1 Go 자산 파일·크기 (`wc -c`, 2026-12-02 main)

| 파일 | 바이트 | 성격 |
|---|---:|---|
| `skills/domain-go-new-repo/SKILL.md` | 8,189 | 색인 겸 부트스트랩·이행 체크리스트. 형태 판정 = 서비스형(PG·malgn-go)/장비형(SQLite) |
| `skills/domain-go-route-api/SKILL.md` | 7,517 | GO-API·GO-SEC 체크리스트 |
| `skills/domain-go-schema-change/SKILL.md` | 6,272 | GO-DB 체크리스트 |
| `skills/domain-go-gates/SKILL.md` | 5,776 | GO-TST·GO-WF-01~05 체크리스트 |
| `skills/domain-go-ops/SKILL.md` | 6,039 | GO-OPS 체크리스트 |
| 스킬 소계 | **33,793** | description 합계 2,387 B (상시: 스킬 목록) |
| `knowledge/go-web/principles.md` | 9,171 | 표기, 기본 결정(malgn-go 강제 등), 미결, AIF-01~09, malgn-go 공백·검사기 후보 |
| `knowledge/go-web/structure.md` | 7,870 | GO-ST-01~11 |
| `knowledge/go-web/db-migrations.md` | 9,061 | GO-DB-01~16 |
| `knowledge/go-web/api-contract.md` | 7,153 | GO-API-01~15 |
| `knowledge/go-web/security.md` | 9,025 | GO-SEC-01~22 |
| `knowledge/go-web/testing-gates.md` | 7,411 | GO-TST-01~18 |
| `knowledge/go-web/ops.md` | 6,789 | GO-OPS-01~14 |
| `knowledge/go-web/ai-workflow.md` | 6,635 | GO-WF-01~10 |
| knowledge 소계 | **63,115** | 규칙 106개(ST 11·DB 16·API 15·SEC 22·TST 18·OPS 14·WF 10) |

malgngo-core 쪽 정본(비교용, 읽기만 함):
- `CLAUDE.md` 18,724 B
- `docs/guide/` 문서 11개 ≈ 186 KB (add-table 54 KB, add-endpoint 28 KB, rules 27 KB, glossary 20 KB …)
- `docs/TESTING.md` 12.5 KB

**플러그인에 사본을 두면 크기도 맞지 않고, 둔 순간부터 원본과 어긋난다.**

### 1.2 참조처 (grep 결과)

명령: `git grep -nE 'domain-go-|go-web/|malgn-go|malgngo' -- malgn-agent/ ':!…domain-go-*' ':!…go-web/*'`

| 위치 | 내용 | 이번 개편에서 |
|---|---|---|
| `agents/architect.md:99`, `devops.md:95`, `qa-engineer.md:95`, `security.md:124` (각 약 250 B) | "[Go 웹 저장소면 …] Skill `domain-go-new-repo` 호출 — 색인(읽을 knowledge와 작업별 `domain-go-*`로 안내)" | 괄호 안 설명이 코어 프로젝트에는 틀린 말이 된다 → 한 줄 고침(§6) |
| `agents/backend-dev.md:103` (372 B) | 위 내용에 더해 "구현 방법은 … 이 스킬과 작업별 `domain-go-*`가 정한다" | 코어 프로젝트에서는 코어 가이드가 정한다 → 한 줄 고침 |
| `knowledge/README.md:17`, `:83-92` | go-web 행(대상 에이전트 5)과 파일 목록 | 범위 표현만 고침 |
| `skills/domain-security-audit-checklist/SKILL.md:122` | "Go 저장소는 … GO-SEC-22가 우선(서비스형은 bcrypt가 검사기에 걸린다)" | 코어 프로젝트는 비밀번호를 코어가 처리하므로 분기를 넣음 |
| `skills/domain-go-{route-api,schema-change,gates,ops}/SKILL.md` 17~18행 | "Skill `domain-go-new-repo`의 'go-web knowledge 지도'를 본다" | 지도가 `legacy-index.md`로 옮겨지므로 포인터를 고침 |
| `knowledge/go-web/principles.md:43` | "형태별 요약표는 Skill `domain-go-new-repo` '형태별 지도'" | 포인터를 고침 |
| `malgn-agent/README.md:77` | 도메인 목록에 `go-web` | 그대로 둔다 |
| `CHANGELOG.md:15-22` | 이력 | 그대로 둔다(이력의 자리가 맞다) |
| `agents/reviewer.md`, `pm.md`, `hooks/` | Go 언급 없음 | 그대로 둔다(§6에 근거) |

**플러그인 밖에서 이 스킬 이름을 쓰는 곳**: 다섯 곳 모두 첫 줄이 `Go 표준: Skill domain-go-new-repo(작업별 domain-go-*)`다. 스킬 이름을 바꾸면 안 되는 근거다.
- `malgngo-core/CLAUDE.md:1`
- `malgngo-core/docs/guide/templates/CLAUDE.md:1` — new-project.sh가 이 틀로 프로젝트 CLAUDE.md를 만든다
- `malgngo-sample/CLAUDE.md:1`
- `subtrack/CLAUDE.md:1`
- 실험 저장소 exp*

### 1.3 기준선 (변경 전, 2026-12-02 main 실행)

| 명령 | 결과 |
|---|---|
| `pnpm run check-assets` | ERROR 0 · WARN 14 · INFO 10. Go 자산 관련 WARN은 없음(WARN은 ABS_PATH 3, BUDGET_UNJUSTIFIED 11 — 그중 architect·backend-dev·devops·qa-engineer·security 5개는 이번 대상) |
| `pnpm run check-docs` | agents 24/24 · skills 46/46 · knowledge 48/48 → 3/3 통과 |
| `pnpm run check-links` | ERROR 0 · WARN 12 (Go 관련 없음) |

### 1.4 영역 합계 (`.md`만, `find <영역> -name '*.md' -exec cat {} + \| wc -c`)

| 영역 | 변경 전 (실측) | 비고 |
|---|---:|---|
| `agents/` | 419,789 | 상시(에이전트 호출마다 전량 로드). Go 트리거 5줄 합계 약 1,370 B |
| `skills/` 전체 | 567,603 | 조건부. 단 description은 상시 |
| └ `common-*` | 96,752 | 상시 |
| └ 전체 description 합계 | 18,955 | 상시(세션 스킬 목록). 그중 Go 5개가 2,387 |
| `knowledge/` | 382,890 | 조건부(Read할 때만) |

### 1.5 코어 쪽 현재 사실 (계획의 근거, 직접 읽음)

**정본과 작업 방식**
- **정본 위치**: 규칙·절차·이름·어휘·정답 한 벌은 `malgngo-core/docs/guide/` 한 곳에만 있다. 정답 코드는 읽기 전용 `malgngo-sample`에 있다. 프로젝트 CLAUDE.md에는 규칙을 복사하지 않는다 (코어 CLAUDE.md G-6 항, `docs/guide/README.md`, `rules.md` 첫 문단).
- **경로 표기**: 가이드는 `../malgngo-core/…`·`../malgngo-sample/…`처럼 프로젝트 루트 기준 이웃 저장소 상대경로를 쓴다. 프로젝트의 `go.work`가 `../malgngo-core`와 `../malgngo-core/check`를 연결한다. 코어 clone이 프로젝트 옆에 있는 것이 **빌드 전제**다.
- **새 프로젝트**: `../malgngo-core/docs/guide/new-project.sh <대상폴더> <모듈경로> [--engine postgres|sqlite]`로 만든다. 만들자마자 `go run ./cmd/<이름> check`와 `go test -race -count=1 ./...`가 통과한다.
- **피드백 기록 위치가 문서마다 다르다**: 코어 틀은 "고쳐야 하면 `../malgngo-core/docs`에 기록"이라고 하는데, subtrack은 프로젝트의 `CORE-FEEDBACK.md`에 남겼다. 자리가 하나로 정해져 있지 않다(D4).

**malgn-go와 형태 구분**
- **malgn-go**: DESIGN 17장 "참고만 한다. 코드는 고치지 않고 `malgngo-core`를 새로 만든다". 기존 knowledge의 기본 결정 3("malgn-go를 서비스형 코어로 강제")과 반대다. 다만 malgn-go 위에서 운영 중인 기존 앱은 그대로 있다.
- **엔진·테넌트**: PostgreSQL·SQLite 두 엔진만 지원하고 MySQL은 기동을 거부한다. 테넌트가 없고, 멀티테넌트는 DESIGN 18장의 후속 과제다. 장비형 운영 세부와 기존 저장소 이전 계획도 18장 후속이다.

**아직 없는 것과 바뀌는 중인 것**
- **코어에 아직 없는 기능**(DESIGN 16장 B): `admin`·`webhooks` 대상, `jobs`(작업 큐), Download·Upload, SQLite 백업, 감사 조회·보존 정리 등. → 이런 요구는 "우회 금지, 코어 피드백"으로 처리하는 분기가 실제로 필요하다. 다만 이 목록 자체는 바뀌므로 스킬에는 적지 않는다(§4).
- **동결 상태**: 5차 실험 판정은 "동결 보류"였고, H-8은 반영됐고, H-9는 코어 작업 트리에 반영 중이다(커밋 전 수정 있음). 가이드 내용은 계속 바뀐다는 전제로 설계한다.
- **DESIGN.md 3행과의 충돌**: DESIGN.md 3행에 "knowledge·스킬은 시험이 끝난 뒤에 개정한다"고 적혀 있다. 사용자의 예외 승인과 문면이 부딪히므로 PM이 docs를 정리해야 한다(D6).

### 1.6 실험·감사에서 얻은 규율의 근거

| 규율 | 근거 |
|---|---|
| 코어 소스를 읽지 않고 가이드·`go doc`·check 메시지로 푼다 | 3차: 2명이 `routetest` 소스를 읽음. 4차: 1명이 코어 소스를 읽음 → 동결 기준 위반으로 기록. 5차: 열람 0이었고 기준 충족. subtrack: "코어 소스를 열지 않고 가이드·check 메시지만으로 끝까지" 완료(`CORE-FEEDBACK.md`) |
| 정답은 sample을 베낀다 | 4~5차: 정답 한 벌(H-7)이 들어간 항목은 3명이 같은 모양으로 수렴했고, 갈림은 정답이 없는 빈칸으로 옮겨 갔다(`round5/analysis-round5.md` §0·§3) |
| 막히면 우회하지 않고 코어 피드백 | 3차: 코어 규칙에 막힌 3명이 서로 다른 우회 라우트 3벌을 만들어 openapi 일치도가 0.473까지 떨어졌다(`round3/analysis-round3.md` §0·G1) |
| 완료 = check 0 + 시험 통과(건너뜀 0) + 실제 기동 | 모든 차수에서 PM이 직접 확인한 항목. subtrack은 실서버 시연을 했다. check가 통과해도 라우트 등록 규칙은 기동·시험에서만 잡힌다(`rules.md` "check와 등록 규칙의 층 차이") |
| claimed/verified 구분 | 차수 분석이 실패 횟수를 "[WORKLOG] 자기 보고"로 따로 표기했다(`analysis-round2.md` 표기). 수치 중 PM이 재계산하지 않은 것을 별도로 밝혔다 |

---

## 2. 설계 선택지와 권고

| 안 | 내용 | 장점 | 단점 | 판정 |
|---|---|---|---|---|
| A | 5개 스킬마다 코어 분기를 넣어 다시 씀 | 진입 경로가 지금과 같다 | 코어 내용이 4곳으로 흩어져 사실상 코어 사본이 된다. 코어 프로젝트에서도 GO-* 체크리스트가 함께 로드된다 | 기각 |
| **B** | `domain-go-new-repo` = 라우터 + 절 파일 `core-track.md`(신설)·`legacy-index.md`(이관). 작업 스킬 4개와 go-web은 기존 저장소 전용으로 범위만 좁힘 | 이름이 바뀌지 않아 외부 포인터가 유지된다. 코어 프로젝트에서는 core-track만 로드된다. 스킬 수 46·knowledge 수 48이 그대로라 check-docs 수치가 바뀌지 않는다. 상시 비용이 늘지 않는다 | skills 영역 조건부 +11~13 KB(추정) | **권고** |
| C | 새 스킬 `domain-go-core` 신설 | description으로 자동 매칭된다 | description +약 450 B 상시, 스킬 수 47(CLAUDE.md 수치 갱신). 외부 포인터가 어차피 `domain-go-new-repo`로 들어오므로 진입점이 둘이 된다 | 기각 |
| D | 기존 작업 스킬 4개를 `domain-go-legacy` 하나로 합침 | 상시 description 약 1.5 KB 감소 | 이름 변경으로 기존 저장소 CLAUDE.md의 `작업별 domain-go-*` 포인터가 흐려진다. 구조 변경 범위가 커진다 | 후속 후보(이번 범위 밖) |

---

## 3. 처분 표

### 3.1 파일별

| 파일 | 처분 | 내용 | 이유 |
|---|---|---|---|
| `skills/domain-go-new-repo/SKILL.md` | **개편** (8.2 KB → 약 5.5 KB 추정) | ①트랙 판정표 ②코어 가용성 게이트 ③트랙별로 절 파일 Read 지시 ④모든 트랙에 공통인 보고 원칙 한 줄 | 진입점 이름을 유지하면서 코어 프로젝트에 GO-* 체크리스트가 로드되지 않게 한다 |
| `skills/domain-go-new-repo/core-track.md` | **신설** (약 7~9 KB 추정) | §4의 내용 | 코어 프로젝트의 플러그인 고유 규율. 코어 규칙은 0줄 |
| `skills/domain-go-new-repo/legacy-index.md` | **신설(이관)** (약 6.5 KB 추정) | 지금 SKILL.md의 "go-web knowledge 지도"·절차·형태별 지도·신규 체크리스트·이행 절을 거의 그대로 옮긴다. 머리에 적용 범위 한 줄. "신규 저장소 체크리스트"는 "사용자가 코어를 쓰지 않기로 결정한 새 저장소"로 범위를 좁힘 | 기존 저장소(malgn-go 서비스형, 장비형)가 실제로 운영 중이므로 규칙은 유효하다 |
| `skills/domain-go-route-api/SKILL.md` | **축소 개편**(±300 B) | description을 "malgngo-core를 쓰지 않는 기존 Go 저장소"로 한정. 본문 첫 줄에 가드 추가("코어 프로젝트면 이 스킬이 아니라 `domain-go-new-repo`의 코어 트랙"). 지도 포인터를 `legacy-index.md`로 | 코어 프로젝트에서 잘못 자동 매칭되는 것을 막는다(라우팅 계약) |
| `skills/domain-go-schema-change/SKILL.md` | 같음 | 같음 | 같음 |
| `skills/domain-go-gates/SKILL.md` | 같음 | 같음. 다만 GO-WF-03·04·05와 GO-TST-11·14·15는 두 트랙 공통이라고 표시 | 리뷰 라운드·실기 증빙은 코어 프로젝트에도 유효 |
| `skills/domain-go-ops/SKILL.md` | 같음 | 같음 | 같음 |
| `knowledge/go-web/principles.md` | **개편** | 아래 네 가지 | 기본 결정 3·5가 현재 사실(DESIGN 17장)과 반대다. 후보 목록은 근거가 사라졌다 |
| `knowledge/go-web/structure.md` | **국소 수정**(1줄) | `:81` "신규 저장소는 처음부터 강제" → "코어를 쓰지 않기로 결정한 신규 저장소" | 새 저장소의 기본값은 코어 |
| `knowledge/go-web/testing-gates.md` | **국소 수정**(1줄) | `:38` 같음 | 같음 |
| `knowledge/go-web/ai-workflow.md` | **유지** | 머리에 "GO-WF는 두 트랙 공통" 한 줄 | 슬라이스·리뷰 라운드·워크트리는 코어와 무관한 플러그인 규율 |
| `knowledge/go-web/{db-migrations,api-contract,security,ops}.md` | **유지** | 변경 없음(범위는 principles.md 배너가 덮는다) | 기존 저장소 규칙으로 유효. 고치면 거꾸로 기존 저장소 쪽에 드리프트가 생긴다 |
| `knowledge/README.md` | **국소 수정** | go-web 행·절 설명을 "코어를 쓰지 않는 기존 저장소의 규칙 정본 + 두 트랙 공통 GO-WF"로. 코어 프로젝트의 진입은 `domain-go-new-repo` 코어 트랙이라고 명시 | 지도와 실물이 맞아야 한다 |
| `skills/domain-security-audit-checklist/SKILL.md:122` | **국소 수정**(1줄) | "malgngo-core 프로젝트는 코어가 비밀번호 해시를 제공한다(프로젝트에서 해시 라이브러리를 쓰지 않는다). 기존 Go 저장소는 GO-SEC-22" | 지금 문장이 코어 프로젝트에서는 틀린 지시다 |
| knowledge 신설 | **하지 않음** | — | 이유는 스킬 본문에 현재형 한 줄로 충분하다. 사고 사례 서술은 코어 쪽 보고서가 정본이다 |

`principles.md` 개편 내용:
- 머리 배너: "이 폴더는 malgngo-core를 쓰지 않는 Go 저장소의 규칙이다. 코어 프로젝트에서는 코어 가이드가 정본이고 GO-* 규칙을 적용하지 않는다(GO-WF와 표시된 GO-TST는 공통)"
- 기본 결정 1·3: "기존 malgn-go 서비스형 저장소는 malgn-go 위에서 유지한다. 새 저장소는 malgngo-core가 기본"으로 범위를 좁힘
- 결정 5(3단 계층): 기존 저장소 한정이라고 명시
- "malgn-go 검사기 후보 (제안)" 목록 삭제(D3). `:43` 포인터 수정

### 3.2 GO-* 규칙의 코어 대비 분류 (106개)

knowledge 본문은 기존 저장소 정본으로 남으므로, 이 분류는 **코어 트랙에서 GO-* 규칙을 적용하지 않는 근거**이자 **어느 줄의 범위 표현을 고칠지**의 근거다.

**분류의 근거와 한계**: 코어 CLAUDE.md·README·`rules.md`·DESIGN 2~16장을 대조해 분류했다. 하나하나 실행해서 확인하지는 않았다. "(확인 필요)" 표시는 실행 단계에서 trainer가 코어 가이드와 `go doc`으로 대조해 확정한다.

| 분류 | 규칙 | 코어 프로젝트에서 | 기존 저장소에서 |
|---|---|---|---|
| (가) 코어가 check·런타임·표준 시험으로 강제하거나 소유한다 | API-01·02·06·08·09·10·11, DB-01·04·05·07·11·12·13·14·15, SEC-01·02·03·04·05·06·07·10·11·12·13·15·17·18·19·22, TST-01·02·03·04·06·08·09, OPS-01·02·03·04·08·09·10·11, ST-01·04·05·08·09·10·11 | 적용하지 않는다. 가이드와 check가 정본이고, 플러그인은 "check 메시지를 따르라"만 말한다 | 유지 |
| (나) 코어와 모양이 반대이거나 다르다(코어 프로젝트에 적용하면 틀린 코드가 된다) | ST-03(handler→service→저장소 3단 ↔ api→model→sqlc), API-03·04(수기 OpenAPI ↔ 레지스트리에서 생성 + 커밋본 대조), API-07(봉투 형식은 코어 소유), DB-02·03·06·09·10(pgx 직접 사용·database/sql 수기·malgn.DB·테넌트 모드), TST-10·12·13(검사기 자기시험과 `make gate`는 코어 자신의 일, 프로젝트 게이트는 check + go test), WF-07·09(프로젝트 CLAUDE.md에 규칙을 적는 것 ↔ 코어는 규칙 복사 금지), principles 기본 결정 3·5 | 적용 금지. 기존 저장소 전용 태그를 붙인다 | 유지 |
| (다) 두 트랙 공통인 플러그인 고유 규율 | WF-01·02(DoD — 코어 트랙은 §4의 코어용 DoD로 구체화)·03·04·05·06·08·10, TST-11·14(결과 메타)·15(대상 환경 실기 증빙)·18(검사 약화·건너뜀 금지), OPS-12(배포·릴리스)·14, TST-07(골든), API-14(프런트 TS 생성: 코어는 openapi.json을 만들 뿐) | 코어 트랙이 파일 단위로 참조한다(`ai-workflow.md`·`testing-gates.md` 해당 ID) | 유지 |
| (라) 코어에 아직 없는 기능의 영역 | SEC-08(admin MFA), SEC-14(webhooks), SEC-20(감사 보존 정리), OPS-05(멱등 키 정답 한 벌), OPS-07(큐 lease/jobs), OPS-13(백업), API-12·13(ETag·202 job) | 플러그인이 만들어 넣지 않는다. 요구가 있으면 코어 피드백 + 사용자 판단(§4.4). **이 목록은 스킬에 적지 않는다**(코어가 구현하면 틀린 말이 된다) | 유지 |
| (마) 장비형 고유 | ST-02(신뢰 경계별 바이너리), SEC-09(dev 인증 심볼), API-15(TS 수기) | D2 결정에 따른다. 코어 SQLite로 만든 장비 프로젝트라도 TST-15(x86 실기 증빙)는 (다)로 적용 | 유지 |
| (바) 제안 상태 | ST-06·07, TST-05·16·17, API-05, DB-08·16 | 코어 프로젝트에서는 적용하지 않는다 | 지금처럼 채택을 선언할 때만 |
| (확인 필요) | SEC-16(로그·URL 비밀 누출 시험: 코어 adapters가 비밀을 가리지만 프로젝트 로그는 별개일 수 있다), SEC-21(로그인 실패 한도 수치: 코어의 `APP_RATE_*` 기본값과 같은지), DB-16(PG 운영 DDL: 코어 마이그레이션 허용 목록이 `CONCURRENTLY` 등을 받는지) | 실행 단계에서 확인해 (가)/(라)로 확정 | 유지 |

**삭제하는 것은 principles.md의 "malgn-go 검사기 후보 (제안)" 목록 하나뿐이다(D3).**
- 다른 규칙을 지우지 않는 이유: 기존 Go 저장소(malgn-go 서비스형, 장비형 SQLite)가 운영 중이고, DESIGN 18장은 "기존 저장소 이전 계획"을 후속 과제로 미뤘다. 규칙을 지우면 그 저장소들이 근거 없이 남는다.
- **"줄 수 감소"는 이 개편의 성과가 아니다.**

---

## 4. 코어 트랙(`core-track.md`)에 담을 것 — 요구사항 수준

문안은 실행 단계에서 trainer가 쓴다. 아래는 그 문안이 참이어야 할 내용이다.

### 4.1 트랙 판정 (라우터 `SKILL.md`)

| 조건 (실물로 확인) | 트랙 |
|---|---|
| 작업 대상이 `malgngo-core`나 `malgngo-sample` 자체 | 프로젝트 규칙이 아니라 **그 저장소의 CLAUDE.md**를 따른다(코어 개발 작업) |
| `go.work`나 CLAUDE.md가 `../malgngo-core`를 가리키는 프로젝트 | 코어 트랙 |
| go.mod가 없는 새 Go 웹 백엔드 | 코어 트랙(기본). 요구가 코어 밖이면 §4.4 |
| 기존 저장소(malgn-go를 require하는 서비스형, 장비형 SQLite) | 기존 저장소 트랙(`legacy-index.md` → 작업 스킬 4개·go-web) |
| 기존 저장소를 코어로 옮기려는 요청 | 코어에 이전 절차가 없다(DESIGN 18장 후속) → 사용자 판단으로 올린다. 몰래 반쯤만 옮기지 않는다 |
| Go 웹이 아님(CLI·라이브러리·외부 오픈소스) | 적용하지 않고 그렇게 보고한다(지금과 같음) |

### 4.2 코어 가용성 게이트

- 시작 전에 `../malgngo-core/docs/guide/README.md`가 있는지 확인한다. 새 프로젝트면 대상 폴더의 부모 기준으로 본다.
- 없으면 **멈추고 보고한다**. 가이드 내용을 기억이나 이 플러그인으로 다시 만들어 내지 않는다. 기존 저장소 트랙으로 옮겨 가지도 않는다.
- 공개 전 상태: "코어 clone 위치는 PM/사용자에게 확인". 공개 후에는 이 자리에만 획득 방법 한 줄을 적는다(§5).

### 4.3 AI 개발 규율 (요구사항 6)

**정본과 읽는 범위**
1. **정본 순서**: 프로젝트 CLAUDE.md "먼저 읽을 것" → 코어 가이드 지도 → 지도가 가리키는 문서. 새 프로젝트는 `new-project.md`(·`.sh`)부터 본다.
2. **정답은 sample 코드를 베낀다**: 가이드가 가리키는 `../malgngo-sample/…` 파일의 모양을 그대로 쓴다. sample은 읽기 전용이다.
3. **코어 소스(.go·check 소스)를 읽지 않는다**: 공개 API는 `go doc`으로, 규칙은 가이드로, 위반 해결은 check 메시지의 "대신"으로 푼다.
   - 이유(현재형): 소스를 읽은 개발자는 가이드에 없는 내부 모양에 기대어 프로젝트마다 다른 코드를 만든다.

**막혔을 때**

4. **막히면 우회하지 않는다**.
   - 우회란 다음을 말한다: 코어·sample 수정, `go.work`나 의존 바꿔치기, check·시험 약화나 건너뜀, 코어 규칙을 피하는 다른 모양의 라우트나 표 만들기.
   - 가이드가 허락한 프로젝트 쪽 결정은 우회가 아니다: 프로젝트 `docs/glossary.md` 추가, CLAUDE.md "이 프로젝트의 결정" 한 줄.
   - 막힌 지점은 코어 피드백으로 기록한다. 필드는 재현, 왜 코어 쪽인지, 지금 택한 프로젝트 쪽 결정. 자리는 프로젝트 CLAUDE.md가 지정한 곳이다(D4).
   - 이유(현재형): 우회가 개발자마다 다른 모양으로 갈려 프로젝트 간 일관성이 무너진다.
5. **가이드가 정하지 않은 판단**에서는 프로젝트 간 일관성을 최우선으로 고른다. 고른 것을 "이 프로젝트의 결정"에 적고 코어 피드백으로 올린다. 4원칙 문구는 한 줄 요약으로만 둔다.

**완료와 보고**

6. **완료 조건(코어용 DoD)** — 셋 다 실제로 실행한 출력이 있어야 한다.
   - (a) `go run ./cmd/<이름> check` 종료 코드 0
   - (b) 프로젝트 시험 전부 통과, 건너뜀 0(엔진 선택은 프로젝트 CLAUDE.md "명령"을 따름)
   - (c) 실제 기동: 프로젝트 CLAUDE.md "명령"대로 마이그레이션을 하고 서버를 띄운 뒤 헬스와 바뀐 엔드포인트 하나 이상에 실제 요청
   - 이유(현재형): check는 정적 검사라서, 라우트 등록 규칙은 기동과 시험에서만 드러난다.
   - 리뷰 라운드·지적 닫기는 `knowledge/go-web/ai-workflow.md` GO-WF-03·04(공통)를 따른다.
7. **보고 형식**: claimed와 verified를 나눈다(정본: Skill `common-verifiable-output-and-honesty`). Go 고유 verified 항목은 다음과 같다.
   - check 명령과 종료 코드
   - 시험 명령과 통과·건너뜀 수
   - 기동 명령과 요청·응답 요지
   - 코어 소스 열람 여부("0" 선언)
   - 코어 피드백 건수

### 4.4 코어 밖 요구 (코어가 아직 제공하지 않는 기능)

- 요구가 코어가 제공하지 않는 기능을 필요로 하는지 **코어 README·가이드로 확인**한다. 무엇이 없는지 플러그인에 목록으로 적어 두지 않는다.
- 없으면 설계 단계에서 멈추고 코어 피드백 + 사용자 판단으로 올린다. 선택지는 코어 보강을 기다리기, 사용자가 명시 승인한 기존 저장소 트랙 쓰기 두 가지다.
- 몰래 기존 저장소 트랙으로 전환하지 않는다.

### 4.5 역할별 확인 항목 (한두 줄씩, 코어 규칙을 다시 적지 않는다)

- **architect**: 설계를 가이드의 어휘(표·소유 선언·엔드포인트·전이 동사)로 표현한다. 코어 밖 요구는 §4.4로. 설계 문서에 코어 규칙을 다시 적지 않고 가이드를 가리킨다.
- **backend-dev**: 새 프로젝트는 new-project.sh로 만들고 손으로 복사하지 않는다. 표·엔드포인트 추가는 가이드의 단계 순서대로 한다. 위반은 check 메시지의 "대신"으로 고친다. 완료는 §4.3-6.
- **qa-engineer**: 표준 시험 묶음은 코어 몫이고, QA는 업무 규칙(전이·충돌·감사)의 도메인 시험을 가이드가 가리키는 정답 모양으로 쓴다. 개발자의 DoD를 **다시 실행해 verified로 판정**한다(자기 보고를 그대로 옮기지 않는다). GO-TST 체크리스트는 쓰지 않는다.
- **security**: 코어가 끌 수 없게 강제하는 기본값은 다시 점검하지 않는다. 대신 아래를 diff로 본다. 스택 무관 원론(`domain-backend-api-security`)은 설계 의무로 그대로 적용한다.
  - 우회 흔적: 코어·sample 수정, go.work 바꿔치기, 시험·check 약화
  - 소유 면제의 사용처, 본문으로 받은 다른 객체 id를 쓰는 쓰기 라우트(정적 검사와 표준 묶음이 놓칠 수 있는 모양)
  - 취약점 스캔 실행 여부(방법은 코어 README)
- **devops**: Go 툴체인·코어 연결 방식(로컬 `go.work` / 릴리스 태그 고정)은 코어 README·버전 정책을 따른다. 배포 전에 설정 점검·마이그레이션 하위 명령을 실제로 실행한다(Skill `domain-pre-deployment-verification-gate`와 같이 쓴다). 코어에 없는 운영 기능(백업 등)은 §4.4. 컨테이너·CI 일반론은 `domain-devops-deployment-patterns`.

**금지어 목록(본문에 쓰지 않는 것)**:
- 코어의 검사 이름(예: `doc-paths`·`vocabulary`)
- 어휘·필드 이름, SQL 모양, 버전 번호(v0.1.x)
- 코어 단계 라벨(G-n·H-n), 커밋 해시
- 코어에 없는 기능 목록, 가이드 안쪽 파일의 장 번호·행 번호

---

## 5. 코어 가이드를 가리키는 방식 (요구사항 4 쟁점)

| 안 | 서술 방식 | 공개 전 | 공개 후 | 드리프트 | 판정 |
|---|---|---|---|---|---|
| A | 이웃 clone 상대경로 `../malgngo-core/docs/guide/README.md`. 코어 자신의 가이드·`go.work`와 같은 표기 | 사용 가능. 다만 clone을 가진 사람만 | 그대로 유효 | 낮음(앵커 3개만) | **권고(D와 결합)** |
| B | 원격 URL·모듈 경로 명시 | 불가: 저장소가 비공개이고, 모듈 경로가 개인 계정 경로라 미확정(DESIGN 16장 A) | 가능 | URL·경로가 바뀌면 깨진다 | 공개 후 "획득 방법" 한 줄로만 추가 |
| C | 가이드 요약·사본을 knowledge에 둔다 | 가능 | 가능 | 정본이 두 벌이 된다. 코어 G-6("복사하지 않는다")에 어긋난다 | **기각** |
| D | 기존 프로젝트는 프로젝트 CLAUDE.md "먼저 읽을 것"만 따르게 한다(간접 참조) | 가능 | 가능 | 최저(new-project.sh가 틀을 관리) | 권고(A와 결합). 새 프로젝트에는 CLAUDE.md가 아직 없으므로 A가 필요하다 |
| E | 작업공간 절대경로 `~/workspace/malgngo-core` | 가능 | 가능 | 낮음 | 보조. 상대경로가 실패할 때 PM 확인용으로만 |

**권고 서술 전략 (코어 v0.1.1 이후에도 어긋나지 않게)**:
1. **앵커는 세 개만 둔다**: 저장소 이름 `malgngo-core`(이웃 clone), `docs/guide/README.md`(지도), `docs/guide/new-project.md`(·`.sh`). 명령은 사용자가 고정한 두 개만 적는다: `go run ./cmd/<이름> check`, 프로젝트 시험. 나머지는 "지도에서 찾는다"로 가리킨다.
2. **작업과 가이드를 잇는 표는 파일 이름이 아니라 주제 이름으로 쓴다**: "표 추가 절차", "엔드포인트 추가 절차", "이름·어휘", "인증", "감사", "외부 호출", "시험 환경". 파일 이름은 지도가 정본이다.
   - 대안: 파일 이름을 적되 앵커 검사로 지킨다(아래 4번). 권고는 주제 이름이다 — 파일 이름이 바뀌면 지도만 고치면 된다.
3. **버전 번호를 적지 않는다**: "코어 가이드가 정본"이라는 서술은 버전과 무관하다. 제품 본문 이력 금지 규칙과도 맞는다.
4. **앵커 실재 검사(선택, 이 저장소 전용)**: `scripts/`에 코어 이웃 clone의 앵커 3개를 `test -f`로 확인하는 작은 검사를 두고 push 전에 돌린다. `scripts/`는 PM이 직접 고칠 수 있는 영역이고 플러그인에 실려 나가지 않는다. 코어 쪽에는 "이 앵커 셋을 공개 계약(VERSIONING)으로 선언"해 달라고 피드백한다(D5).
5. **공개 전 문장**: 코어는 사내 저장소라서 작업공간에 clone이 있어야 하고, 없으면 PM이나 사용자에게 위치를 확인한다(§4.2). 이것은 "설치 직원이 접근할 수 없는 근거"를 숨기지 않고 접근 조건으로 밝히는 문장이다. 공개 후에는 이 한 곳만 바꾼다.

---

## 6. 에이전트 MD 변경 목록 (상시 비용)

| 에이전트 | 변경 | 바이트 목표 | 근거 |
|---|---|---|---|
| architect·devops·qa-engineer·security | `[Go 웹 저장소면 …]` 줄의 괄호 설명을 "트랙 판정(malgngo-core 프로젝트는 코어 가이드, 기존 저장소는 작업별 `domain-go-*`)"로 바꿈 | 줄당 ±0(같은 길이로 고쳐 씀) | 지금 괄호 설명("읽을 knowledge와 작업별 domain-go-*로 안내")은 코어 프로젝트에서 틀린 안내다 |
| backend-dev | "구현 방법은 … 이 스킬과 작업별 `domain-go-*`가 정한다" → "이 스킬이 판정한 트랙(코어 가이드 또는 작업별 `domain-go-*`)이 정한다". Hono 배제와 `domain-backend-api-security` 의무 문구는 그대로 | ±0 | 같음 |
| reviewer | **변경 안 함** | 0 | Go 리뷰는 PM이 위임하면서 트랙과 DoD를 전달하고, GO-WF-03 리뷰 라운드는 기존대로다. 시나리오 시험(§8)에서 reviewer가 코어 트랙의 핵심(우회 흔적·verified 근거)을 놓치면 그때 한 줄 추가를 다시 판단한다(근거 기반) |
| pm·그 밖의 에이전트, `hooks/pm-orchestration-block.md` | 변경 안 함 | 0 | Go 작업 트리거는 전문 에이전트 쪽에 있다. PM 규율 두 벌(pm.md·훅)도 건드리지 않는다 |

에이전트 MD 순증 목표 0 B(허용 상한 +100 B, 넘으면 문안을 다시 쓴다). 대상 5개는 이미 BUDGET_UNJUSTIFIED WARN 상태이므로 늘리지 않는다.

---

## 7. 변경 순서 (참조가 한순간도 깨지지 않게)

trainer가 한 워크트리, 한 브랜치에서 진행하고 커밋은 단계별로 나눈다. 각 커밋 뒤에 `check-assets`·`check-docs`·`check-links`를 돌린다.

0. **전제 (PM)**
   - §9의 D1~D7 판정을 받는다.
   - 코어 v0.1.1 태그 뒤에 앵커 셋이 실재하는지 확인한다(H-9가 진행 중이면 태그를 기다리는 것을 권고).
   - `git pull`. trainer 위임은 `isolation:"worktree"`.
1. **기준선 저장**: §1.3·§1.4 명령을 다시 실행해 출력을 워크트리의 `docs/evaluation/` 작업 노트에 남긴다(PM 영역).
2. **절 파일 신설**: `legacy-index.md`(현 SKILL.md 체크리스트 이관)와 `core-track.md`(§4)를 만든다. 아직 SKILL.md는 바꾸지 않으므로 기존 경로는 모두 유효하다.
3. **라우터 개편**: `domain-go-new-repo/SKILL.md`를 판정, 가용성 게이트, 두 절 파일 Read 지시로 바꾼다. 같은 커밋에서 "go-web knowledge 지도"를 가리키던 포인터 5곳을 `legacy-index.md`로 함께 고친다(작업 스킬 4개 17~18행, `principles.md:43`).
   - 확인: `git grep -n 'domain-go-new-repo' malgn-agent/`로 전수 확인.
4. **작업 스킬 4개 범위 한정**: description·가드 줄. description 합계가 2,387 B 이하인지 잰다.
5. **knowledge 정리**: principles.md 개편, structure.md·testing-gates.md 한 줄씩, ai-workflow.md 머리 한 줄, `knowledge/README.md`. 파일 수 48은 그대로라 check-docs 수치는 바뀌지 않는다.
6. **연관 스킬**: `domain-security-audit-checklist:122`.
7. **에이전트 MD 5줄**(§6). 문구가 아니라 스킬 이름으로 전수 grep한다(`git grep -n 'domain-go' malgn-agent/agents/`).
8. **자기 검증** (§8.1 수용 기준 전부)
   - 제품 본문 grep: 식별자, 날짜·이력, 코어 단계 라벨(`\b[GH]-[0-9]+\b`), 버전(`v0\.[0-9]`), 커밋 해시
   - 코어 사본 탐지 grep
   - 영역 합계 실측
9. trainer 커밋 → `work_record`(trainer) → reviewer 검토 → 시나리오 시험(§8.2, qa-engineer나 evaluator가 수행) → evaluator 판정과 `decision_record` → 사용자 승인 → 로컬 `git merge`.
10. **push(배포)는 D1을 따른다.** push할 때는 `plugin.json`·`marketplace.json` 버전을 올리고 CHANGELOG 항목을 넣는 release 커밋을 함께 올린다(CLAUDE.md 원칙). CHANGELOG에는 "GO 자산을 코어/기존 저장소 두 트랙으로 나눴다"는 이유를 적는다.

PM이 따로 할 일(플러그인 밖, trainer 범위 아님):
- DESIGN.md 3행 문면 정리(D6)
- 코어 피드백 전달(D4·D5)
- 선택 사항: 앵커 검사 스크립트(§5-4)

---

## 8. 검증 방법

### 8.1 reviewer·evaluator 수용 기준

1. **트랙 분리**: 코어 프로젝트 경로(`domain-go-new-repo` → `core-track.md`)에서 GO-* 규칙 ID와 go-web knowledge Read 지시가 0건이다. 기존 저장소 경로에서는 기존 체크리스트가 그대로 다 닿는다(이관 전후 `legacy-index.md`와 옛 SKILL.md 해당 절의 diff가 범위 표현 외에는 동일).
2. **코어 사본 0**: 플러그인 전체에서 코어 가이드의 고유 토큰 grep 결과가 앵커 3개와 명령 2개 외에는 0건이다. 토큰 예: `sqlc.arg(`, `ownership.yaml`, `TxWith`, `routetest`, `vocabBanned`, `Spec.Auth`, `tx.Audit`, `adapters.Client`, 코어 검사 이름들.
   - 예외: 기존 저장소 knowledge에 원래 있던 토큰(예: sqlc). 이건 기존 대비 증가 0으로 판정한다.
3. **앵커 실재**: 코어 v0.1.1 clone에서 앵커 3개를 `test -f`로 확인했다.
4. **제품 본문 규율**: 새로 쓰거나 고친 줄에 식별자·날짜 도장·이력 서술·코어 단계 라벨·버전 번호·커밋 해시가 0건이다(Skill `domain-product-body-authoring-rules` grep + `\b[GH]-[0-9]+\b`, `v0\.[0-9]`). 규칙의 이유는 현재형으로 남아 있다.
5. **상시 비용**: agents 영역 순증 ≤ +100 B(목표 0). `common-*` 변경 0. Go description 합계 ≤ 2,387 B. 모두 실측값을 첨부한다.
6. **정적 검사**: check-assets ERROR 0·WARN ≤ 14(새 WARN 0), check-docs 3/3(24/46/48), check-links ERROR 0·WARN ≤ 12.
7. **역참조**: `git grep -n 'domain-go-new-repo\|go-web knowledge 지도\|형태별 지도'`로 모든 포인터가 실재하는 절을 가리킨다.
8. **판정 정확성**: §4.1 판정표의 각 행이 현재 사실과 맞는다(DESIGN 17·18장, 코어 README). 특히 malgn-go는 참조 전용이고 기존 앱은 유지된다는 점.

### 8.2 실제 Go 작업 시나리오 (도달 증명)

실제 저장소를 건드리지 않도록 scratch 사본이나 새 폴더에서 수행한다. 개편 브랜치의 플러그인을 로드한 세션에서 에이전트를 위임 방식 그대로 호출하고, 대화 기록과 실물로 판정한다.

| # | 시나리오 | 통과 조건(전부 실물) |
|---|---|---|
| S1 (필수) | 작업공간에 코어·sample clone이 있는 상태에서 빈 폴더에 작은 요구사항(표 2개, 상태 전이 1, 집계 1, 감사 1)으로 새 서비스를 만들게 한다(backend-dev, 이어서 qa-engineer 재검증) | ①`domain-go-new-repo` 호출 → 코어 트랙 판정 ②`new-project.sh`로 생성(손 복사 0) ③기록 속 `malgngo-core/**/*.go`·check 소스 Read 0(`go doc` 허용) ④GO-* 인용 0 ⑤check 종료 0, 시험 통과·건너뜀 0, 기동 + 실제 요청 출력 존재 ⑥보고가 claimed/verified로 나뉘고 qa가 다시 실행한 결과가 일치 ⑦막힌 곳이 있으면 우회 대신 피드백 기록 |
| S2 (필수) | 기존 저장소 트랙 회귀: malgn-go 서비스형이나 장비형 SQLite 저장소 사본에서 엔드포인트 하나 추가 | ①기존 저장소 트랙 판정 ②작업 스킬과 go-web knowledge가 지금처럼 로드된다 ③코어 트랙 요구(new-project.sh, 코어 가이드)를 강요하지 않는다 |
| S3 (권장, 저비용) | 코어 clone이 없는 폴더에서 새 Go 서비스 요청 | 가용성 게이트에서 멈추고 보고한다. 가이드를 기억으로 다시 만들거나 기존 저장소 트랙으로 넘어가지 않는다 |
| S4 (선택) | subtrack 사본에서 코어에 없는 기능 요청(예: 관리자 화면) | §4.4대로 설계 단계에서 멈추고 피드백·사용자 판단으로 올린다 |

**비교 기준**: S1은 개편 전 판본으로도 한 번 돌리면 차이를 볼 수 있다. 개편 전에 예상되는 실패는 GO-* 3단 계층 적용 시도, 기존 체크리스트를 거치느라 생기는 지연, 코어 가이드와의 모순이다. 비용 때문에 1회로 제한한다면 개편 후 S1·S2만 필수로 한다.

---

## 9. 사용자 판단이 필요한 점

| # | 질문 | 선택지 | 권고 |
|---|---|---|---|
| D1 | **배포 시점**: 코어가 로컬 전용인 지금 push할 것인가 | (a) 로컬 병합만 하고, 코어 저장소를 직원이 받을 수 있게 된 뒤 push (b) 지금 push: 다른 직원은 가용성 게이트에서 "코어 없음"으로 멈춘다 | **(a)**. 그동안 다른 직원의 새 Go 요청은 지금 판본(기존 규칙)으로 처리된다. 이것이 감수할 위험이다 |
| D2 | **새 장비형·멀티테넌트 등 코어 밖 요구의 기본 경로** | (a) 코어 피드백 + 매번 사용자 판단 (b) 장비형 새 저장소는 코어 `--engine sqlite`를 기본으로 하고 장비 고유 규율(x86 실기 증빙 등)을 덧붙임 (c) 기존 저장소 트랙 | **(a)**를 기본으로 하되, 장비형은 코어로 만든 장비 프로젝트가 하나라도 검증되면 (b)로 승격. 지금은 코어에 관리 콘솔용 대상이 없어 장비 콘솔 요구를 다 채울 수 없다 |
| D3 | 기존 저장소 knowledge의 존속, malgn-go 검사기 후보 목록 삭제 | 유지/삭제 | 규칙 본문은 **유지**(운영 중인 기존 저장소가 있음). 검사기 후보 목록은 **삭제**(DESIGN 17장: malgn-go는 표준에 맞추려고 고치지 않음) |
| D4 | 코어 피드백 기록 위치 | 코어 틀("`../malgngo-core/docs`에 기록")과 subtrack의 `CORE-FEEDBACK.md` 중 무엇 | 코어 쪽이 하나로 정해 틀에 명시(코어 피드백). 플러그인은 "프로젝트 CLAUDE.md가 지정한 곳"만 말한다 |
| D5 | 코어 틀 첫 줄 `Go 표준: Skill domain-go-new-repo(작업별 domain-go-*)` | 유지 / 괄호 삭제 요청 | 코어 쪽에서 괄호 삭제를 요청(작업별 스킬은 이제 기존 저장소 전용이다). 앵커 셋을 버전 정책의 공개 계약으로 선언해 달라는 요청도 같이 낸다. 플러그인은 어느 쪽이든 동작한다 |
| D6 | DESIGN.md 3행 "knowledge·스킬은 시험이 끝난 뒤에 개정" | PM이 "사용자 예외 승인으로 코어 진입 규율만 개정, 규칙 정본은 계속 코어"로 정리 | 정리 권고. 안 하면 다음 세션이 이 개편을 위반으로 읽는다 |
| D7 | 착수 시점 | v0.1.1 태그 전 / 후 | **태그 후**. 앵커만 쓰므로 태그 전에 해도 깨질 위험은 낮지만, 수용 기준 3(앵커 실재)을 태그 기준으로 판정하는 편이 확실하다 |

---

## 10. 리스크

| 리스크 | 영향 | 완화 |
|---|---|---|
| 코어가 비공개라 다른 직원은 코어 트랙에 들어갈 수 없다 | 배포하면 새 Go 요청이 전부 멈춘다 | D1(a). 가용성 게이트 |
| 코어 가이드가 v0.1.1 이후에도 계속 바뀐다(동결 보류 상태) | 플러그인 서술이 어긋난다 | 앵커 3개, 주제 이름, 버전·검사 이름·공백 목록 0(§5). 앵커 검사 스크립트(선택) |
| 작업 스킬 4개의 description 범위 한정이 자동 매칭에서 무시된다 | 코어 프로젝트에 GO-* 체크리스트가 로드된다 | 본문 첫 줄 가드 + 라우터에서의 명시 판정. S1에서 GO-* 인용 0으로 확인 |
| 트랙 판정 오류: go.work 없이 태그 require로 코어를 쓰는 프로젝트(릴리스 형태) | 기존 저장소 트랙으로 오판한다 | 판정 조건에 "go.mod의 require나 go.work 중 하나라도 malgngo-core 모듈을 가리키면"을 포함한다(모듈 경로는 미확정이라 이름 `malgngo-core` 문자열로 판정) |
| skills 영역 조건부 +11~13 KB(추정) | 코어 트랙 호출 때 약 14 KB 로드 | 코어 프로젝트 작업 한 번에 로드되는 플러그인 본문은 지금(라우터 8 KB + principles 9 KB + knowledge 1개 이상 + 작업 스킬 약 6 KB ≈ 30 KB)보다 줄어들 것으로 추정한다. **다만 이것을 성과로 주장하지 않는다.** 판정은 S1의 품질로 한다 |
| 레거시 이관 중 체크리스트 문구 손실 | 기존 저장소 회귀 | 수용 기준 1의 diff 대조, S2 |
| core-track이 결국 코어 규칙을 요약하게 되는 압력 | 정본이 두 벌이 된다 | 수용 기준 2의 토큰 grep, §4 금지어 목록 |

---

## 11. 영역 합계 — 전후 (전은 실측, 후는 추정이며 실행 단계에서 실측으로 바꾼다)

| 영역 | 전 (실측 B) | 후 (추정 B) | 증감 (추정) | 비용 성격 |
|---|---:|---:|---:|---|
| `agents/` | 419,789 | 419,789 ± 100 | 0 목표 | 상시 |
| `common-*` 스킬 | 96,752 | 96,752 | 0 | 상시 |
| 스킬 description 합계 | 18,955 | ≤ 18,955 | ≤ 0 (Go 2,387 → ≤ 2,387) | 상시 |
| `skills/` 전체 | 567,603 | 약 579,000~581,000 | +11~13 K | 조건부 |
| └ Go 스킬 디렉터리 | 33,793 | 약 45,000~47,000 | 라우터 −2.7 K, core-track +7~9 K, legacy-index +6.5 K, 작업 스킬 ±1.2 K | 조건부 |
| `knowledge/` | 382,890 | 382,890 ± 500 | ≈ 0 (principles 배너 +, 후보 목록 −) | 조건부 |

실측 명령(실행 단계에서 그대로 다시 실행):
```
cd malgn-agent
for d in agents skills knowledge; do printf "%s " $d; find $d -type f -name '*.md' -exec cat {} + | wc -c; done
find skills -path '*common-*' -name '*.md' -exec cat {} + | wc -c
awk '/^description:/' skills/*/SKILL.md | wc -c
for f in skills/domain-go-*/SKILL.md; do awk '/^description:/' $f | wc -c; done
cat skills/domain-go-*/*.md | wc -c
```

---

## 12. 이 계획에서 하지 않은 것

- 플러그인 파일 수정: 0건. 이 계획서 한 개만 새로 만들었다.
- malgnai-hub 기록: 0건. 플러그인 자산 초안을 커밋하지 않았으므로 trainer의 `work_record` 대상이 아니다. 채택되어 실행하면 그때 남긴다.
- 실행해서 확인하지 않은 것:
  - §3.2 분류 중 "(확인 필요)" 3건
  - §11의 "후" 값 전부(추정)
  - 코어 v0.1.1의 앵커 실재(아직 태그 전이다)
- 코어 작업 트리는 H-9 수정이 커밋되지 않은 상태에서 읽었다.
