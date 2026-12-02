---
name: domain-go-new-repo
description: 맑은소프트 Go 웹개발 진입점 — Go 웹 저장소를 만들거나 고치는 작업(엔드포인트·테이블·인증·시험·배포·운영)이면 코어 유무와 관계없이 맨 먼저 호출한다. 적용 대상 판정(코어 프로젝트·코어로 만들 새 백엔드만 적용) → malgngo-core 가용성 게이트(쓸 수 있는지는 본문 게이트가 판정) → 코어 가이드로 안내하고, 코어 가이드에 없는 진행·멈춤 기준, 완료 증거, 리뷰 라운드, 배포·운영 규율을 준다. architect·backend-dev·devops·qa-engineer·reviewer·security가 사용한다.
---

# Go 웹 저장소 — malgngo-core 진입점

Go 웹 개발의 베이스는 malgngo-core 하나다. 규칙·절차·작업 규율·정답 코드는 코어 가이드와 참조 프로젝트에만 있고 이 스킬에는 없다. 이 스킬은 §0→§1로 적용 여부를 정한 뒤 아래 파일을 Read하게 한다. 이 SKILL.md만 보고 진행하지 않는다.

- 코어 가이드에 없는 것(모든 적용 작업): `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/workflow.md` — 진행·멈춤 판단 기준, 작업 단위, 완료 조건·판정 근거·보고, 리뷰 라운드, 역할별 확인 항목.
- 배포·운영(배포·릴리스·롤백·백업·운영 DDL·요청 시간 제한을 넘는 작업을 만질 때 추가로): `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/ops.md`.

## 0. 적용 대상 판정 (맨 먼저, 실물로 확인)

| 작업 대상 | 처리 |
|---|---|
| `go.work`나 프로젝트 `CLAUDE.md`가 malgngo-core를 가리키는 프로젝트 | 적용 — §1로 |
| go.mod가 없는 새 Go 웹 백엔드(코어로 새로 만든다) | 적용 — §1로 |
| 코어를 쓰지 않는 기존 저장소를 코어로 옮기자는 요구가 실제로 있을 때 | 적용 — §1을 거쳐 `workflow.md` §2의 옮기기 항목으로 |
| malgngo-core나 malgngo-sample 자체(코어 개발) | 적용하지 않음 — 그 저장소의 `CLAUDE.md`를 따른다 |
| 코어를 쓰지 않는 기존 Go 웹 저장소(위 옮기기 요구가 없는 일반 작업) | 적용하지 않음 — 그 저장소 자신의 `CLAUDE.md`를 따른다. 멈추지 않고 코어 피드백도 남기지 않는다 |
| Go 웹이 아님(CLI·라이브러리·외부 오픈소스) | 적용하지 않음 — 원래 작업을 계속한다 |

"적용하지 않음"이면 코어 게이트로 가지 않고, 판정 근거 한 줄(어느 파일의 어느 줄을 봤는가)만 보고에 적는다.

## 1. 코어 가용성 게이트 (적용 대상 전부)

이 스킬은 **같은 워크스페이스에 malgngo-core clone이 있을 때만** 쓴다. 워크스페이스는 작업 대상 저장소의 **원래 위치**(메인 워킹트리 루트)의 부모 폴더다 — 저장소의 `.claude/worktrees/*` 격리 워크트리 안에서 작업해도 기준은 워크트리 경로가 아니라 원래 저장소 위치다. 워크트리 루트의 `../`는 워크트리 폴더 옆을 가리켜 코어가 있어도 없다고 판정한다.

1. 작업 대상 저장소 안(메인 워킹트리든 격리 워크트리든)에서 실행한다:
   ```sh
   if c=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then ws=$(dirname "$(dirname "$c")"); else ws=$(cd .. && pwd); fi
   test -f "$ws/malgngo-core/docs/guide/README.md" && echo "PASS core=$ws/malgngo-core" || echo "STOP malgngo-core 없음: $ws"
   ```
   - git 저장소가 아니면 프로젝트 루트에서 실행한다(부모 폴더가 워크스페이스).
   - 새 프로젝트라 폴더가 아직 없으면 `ws`를 만들 폴더의 부모로 두고 둘째 줄만 실행한다 — 예: `~/workspace/shop`을 만들 거면 `ws=~/workspace`.
   - git 2.31 미만이거나 서브모듈 안이면 첫 줄이 다른 폴더를 낼 수 있다. 출력된 `ws`가 원래 저장소 루트의 부모인지 눈으로 확인하고, 아니면 `ws`를 직접 지정해 둘째 줄만 실행한다.
2. **`STOP`이면 멈춘다.** Go 표준을 적용하지 않고 사용자에게 "malgngo-core가 이 워크스페이스에 없어 Go 스킬을 쓸 수 없다"고 알린다. 코어 가이드를 기억이나 이 플러그인 내용으로 다시 만들어 내지 않고, 다른 표준으로 되돌아가 진행하지도 않는다. clone 위치를 모르면 PM이나 사용자에게 확인한다.
3. `PASS`면 출력된 코어 경로를 보고에 적고 `workflow.md`를 Read한다. 격리 워크트리에서 가이드의 `../malgngo-core/…` 표기가 아직 열리지 않으면 이 경로로 바꿔 읽는다.

프로젝트의 `go.work`·`go.mod`가 코어를 가리킨다는 선언은 게이트 증거로 쓰지 않는다(§0 판정에만 쓴다). 상대 경로 `go.work`는 격리 워크트리 안에서 풀리지 않아 코어가 있어도 실패하고, 태그 버전 require는 clone 없이 모듈 캐시로 풀려 코어가 없어도 통과하기 때문이다.

보고는 실행한 검사와 못 한 검사를 나눠 적는다(claimed/verified — 정본: Skill `common-verifiable-output-and-honesty`).
