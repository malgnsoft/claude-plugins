---
name: domain-go-new-repo
description: 맑은소프트 Go 웹개발 진입 라우터 — Go 웹 저장소를 만들거나 고치는 작업이면 코어 유무와 관계없이 맨 먼저 호출한다. 적용 대상 판정 → malgngo-core 가용성 게이트(쓸 수 있는지는 본문 게이트가 판정) → 코어 트랙(코어 프로젝트·새 저장소 → 코어 가이드)/기존 저장소 트랙(코어 미사용 malgn-go 서비스형·장비형 SQLite) 판정. architect·backend-dev·devops·qa-engineer·security가 사용한다.
---

# Go 웹 저장소 — 진입 라우터

이 스킬은 판정만 한다. 아래 §0→§1→§2를 순서대로 거치고, 판정이 끝나면 해당 트랙 파일 하나를 Read하고 그 파일을 따른다. 라우터만 보고 진행하지 않는다.

- 코어 트랙 파일: `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/core-track.md`
- 기존 저장소 트랙 파일: `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/legacy-index.md` — 이 파일의 knowledge 지도가 가리키는 문서는 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/` 폴더에 있다(기존 저장소 트랙에서만 연다).
- 두 트랙 공통 규율의 정본(코어 트랙도 이 두 파일의 지정 항목만 연다 — `core-track.md` §4): `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/ai-workflow.md`(GO-WF-03·04), `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/testing-gates.md`(GO-TST-15 규칙 문장).

## 0. 적용 대상 판정 (맨 먼저)

작업 대상이 Go 웹 저장소(HTTP API·웹 백엔드)가 아니면 — Go CLI·라이브러리·외부 오픈소스 — 이 스킬과 `domain-go-*` 전부를 **적용하지 않고** "Go 웹이 아니라 Go 표준 적용 대상 아님"으로 보고한 뒤 원래 작업을 계속한다. 이 경우 코어 게이트로 가지 않는다(코어가 없어도 "못 쓴다"가 아니라 "적용하지 않음"이다).

## 1. 코어 가용성 게이트 (Go 웹 작업 전부)

Go 스킬(`domain-go-*` 전부)은 **같은 워크스페이스에 malgngo-core clone이 있을 때만** 쓴다. 워크스페이스는 작업 대상 저장소의 **원래 위치**(메인 워킹트리 루트)의 부모 폴더다 — 저장소의 `.claude/worktrees/*` 격리 워크트리 안에서 작업해도 기준은 워크트리 경로가 아니라 원래 저장소 위치다. 워크트리 루트의 `../`는 워크트리 폴더 옆을 가리켜 코어가 있어도 없다고 판정한다.

1. 작업 대상 저장소 안(메인 워킹트리든 격리 워크트리든)에서 실행한다:
   ```sh
   if c=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then ws=$(dirname "$(dirname "$c")"); else ws=$(cd .. && pwd); fi
   test -f "$ws/malgngo-core/docs/guide/README.md" && echo "PASS core=$ws/malgngo-core" || echo "STOP malgngo-core 없음: $ws"
   ```
   git 저장소가 아니면 프로젝트 루트에서 실행한다(부모 폴더가 워크스페이스). 새 프로젝트라 폴더가 아직 없으면 `ws`를 만들 폴더의 부모로 두고 둘째 줄만 실행한다. 작업 대상이 malgngo-core 자신이어도 같은 명령이 자기 자신을 찾아 통과한다.
2. **`STOP`이면 멈춘다.** Go 표준을 적용하지 않고 사용자에게 "malgngo-core가 이 워크스페이스에 없어 Go 스킬을 쓸 수 없다"고 알린다. 코어 가이드를 기억이나 이 플러그인 내용으로 다시 만들어 내지 않고, 기존 저장소 트랙이나 다른 표준으로 되돌아가 진행하지도 않는다. clone 위치를 모르면 PM이나 사용자에게 확인한다.
3. `PASS`면 출력된 코어 경로를 보고에 적고 §2로 간다. 이 경로는 코어 트랙에서 가이드의 `../malgngo-core/…` 표기를 풀 때 쓴다.

프로젝트의 `go.work`·`go.mod`가 코어를 가리킨다는 선언은 게이트 증거로 쓰지 않는다(§2 트랙 판정에만 쓴다). 상대 경로 `go.work`는 격리 워크트리 안에서 풀리지 않아 코어가 있어도 실패하고, 태그 버전 require는 clone 없이 모듈 캐시로 풀려 코어가 없어도 통과하기 때문이다.

## 2. 트랙 판정 (실물로 확인)

| 조건 | 트랙 | Read |
|---|---|---|
| 작업 대상이 malgngo-core나 malgngo-sample 자체(코어 개발) | 이 스킬의 트랙이 아니라 그 저장소의 `CLAUDE.md`를 따른다 | — |
| `go.work`·`go.mod`·프로젝트 `CLAUDE.md` 중 하나라도 malgngo-core를 가리킨다 | 코어 | `core-track.md` |
| go.mod가 없는 새 Go 웹 백엔드 | 코어(기본). 요구가 코어 밖이면 `core-track.md` §3 | `core-track.md` |
| malgngo-core를 쓰지 않는 기존 저장소(malgn-go를 require하는 서비스형, 장비형 SQLite), 또는 사용자가 코어를 쓰지 않기로 명시 결정한 새 저장소 | 기존 저장소 | `legacy-index.md` → 작업별 `domain-go-*`·go-web knowledge |
| 기존 저장소를 코어로 옮기려는 요청 | 코어에 이전 절차가 없다 — 사용자 판단으로 올린다. 반쯤만 옮기지 않는다 | — |

- 판정 근거(게이트 출력, 어느 파일의 어느 줄을 봤는가)를 보고에 한 줄 적는다.
- 두 트랙의 규칙을 섞지 않는다. 코어 트랙에서는 GO-* 체크리스트와 go-web knowledge를 열지 않고(`core-track.md`가 가리키는 두 트랙 공통 항목만 예외), 기존 저장소 트랙에서는 코어 트랙의 절차(새 프로젝트 스크립트, 코어 가이드)를 강요하지 않는다.
- 두 트랙 모두 보고는 실행한 검사와 못 한 검사를 나눠 적는다(claimed/verified — 정본: Skill `common-verifiable-output-and-honesty`).
