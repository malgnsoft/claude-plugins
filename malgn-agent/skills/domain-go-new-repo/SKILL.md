---
name: domain-go-new-repo
description: 맑은소프트 Go 웹개발 진입 라우터 — 워크스페이스에 malgngo-core가 있을 때만 쓴다(없으면 알리고 멈춤). 코어 트랙(코어 프로젝트·새 저장소 → 코어 가이드)/기존 저장소 트랙(코어 미사용 malgn-go 서비스형·장비형 SQLite) 판정. architect·backend-dev·devops·qa-engineer·security가 Go 웹 저장소를 만들거나 고치기 전에 사용한다.
---

# Go 웹 저장소 — 진입 라우터

이 스킬은 판정만 한다. 판정이 끝나면 해당 트랙 파일 하나를 Read하고 그 파일을 따른다. 라우터만 보고 진행하지 않는다.

- 코어 트랙 파일: `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/core-track.md`
- 기존 저장소 트랙 파일: `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/legacy-index.md` — 이 파일의 knowledge 지도가 가리키는 문서는 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/` 폴더에 있다(기존 저장소 트랙에서만 연다).

## 0. 코어 가용성 게이트 (맨 먼저, 모든 Go 작업에)

Go 스킬(`domain-go-*` 전부)은 **같은 워크스페이스에 malgngo-core clone이 있을 때만** 쓴다.

1. 작업 대상 저장소 루트의 이웃에 `malgngo-core/docs/guide/README.md`가 있는지 실물로 확인한다 — 프로젝트 루트에서 `test -f ../malgngo-core/docs/guide/README.md`. 새 프로젝트라 폴더가 아직 없으면 만들 폴더의 부모 기준으로 본다. 작업 대상이 malgngo-core 자신이면 그 저장소 안에 같은 가이드 지도가 있는지로 확인한다.
2. **없으면 멈춘다.** Go 표준을 적용하지 않고 사용자에게 "malgngo-core가 이 워크스페이스에 없어 Go 스킬을 쓸 수 없다"고 알린다. 코어 가이드를 기억이나 이 플러그인 내용으로 다시 만들어 내지 않고, 기존 저장소 트랙이나 다른 표준으로 되돌아가 진행하지도 않는다. clone 위치를 모르면 PM이나 사용자에게 확인한다.
3. 있으면 아래 트랙 판정으로 간다.

## 1. 트랙 판정 (실물로 확인)

| 조건 | 트랙 | Read |
|---|---|---|
| 작업 대상이 malgngo-core나 malgngo-sample 자체(코어 개발) | 이 스킬의 트랙이 아니라 그 저장소의 `CLAUDE.md`를 따른다 | — |
| `go.work`·`go.mod`·프로젝트 `CLAUDE.md` 중 하나라도 malgngo-core를 가리킨다 | 코어 | `core-track.md` |
| go.mod가 없는 새 Go 웹 백엔드 | 코어(기본). 요구가 코어 밖이면 `core-track.md` §3 | `core-track.md` |
| malgngo-core를 쓰지 않는 기존 저장소(malgn-go를 require하는 서비스형, 장비형 SQLite), 또는 사용자가 코어를 쓰지 않기로 명시 결정한 새 저장소 | 기존 저장소 | `legacy-index.md` → 작업별 `domain-go-*`·go-web knowledge |
| 기존 저장소를 코어로 옮기려는 요청 | 코어에 이전 절차가 없다 — 사용자 판단으로 올린다. 반쯤만 옮기지 않는다 | — |
| Go 웹이 아님(CLI·라이브러리·외부 오픈소스) | 적용하지 않고 그렇게 보고한다 | — |

- 판정 근거(어느 파일의 어느 줄을 봤는가)를 보고에 한 줄 적는다.
- 두 트랙의 규칙을 섞지 않는다. 코어 트랙에서는 GO-* 체크리스트와 go-web knowledge를 열지 않고, 기존 저장소 트랙에서는 코어 트랙의 절차(새 프로젝트 스크립트, 코어 가이드)를 강요하지 않는다.
- 두 트랙 모두 보고는 실행한 검사와 못 한 검사를 나눠 적는다(claimed/verified — 정본: Skill `common-verifiable-output-and-honesty`).
