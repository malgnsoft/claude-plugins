---
name: domain-go-new-repo
description: 맑은소프트 AI-first Go 웹개발 표준의 색인 — 서비스형(PostgreSQL·malgn-go)/장비형(SQLite) 판정, 부트스트랩 체크리스트, 이행 순서, 작업별 knowledge/go-web 지도. architect·backend-dev·devops가 go.mod가 있는 웹 저장소를 새로 만들거나 표준으로 이행할 때 사용한다. 개별 작업이면 domain-go-route-api·domain-go-schema-change·domain-go-gates·domain-go-ops를 연다.
---

# Go 웹 저장소 부트스트랩 (색인)

**원칙(AIF)**: 규칙은 AI에게 부탁하지 않고 검사기에 둔다 — 어기면 빌드·테스트·기동이 실패하고 메시지가 `— 대신: …`으로 고칠 방향을 준다(AIF-01). 누락은 구조로 막고(AIF-03), 실행 안 한 검사는 통과가 아니다(AIF-05).

**이 스킬은 색인이다.** 규칙 본문(이유·선례·예외)은 knowledge에만 있다 — 걸리는 항목은 해당 knowledge를 Read해서 적용한다.

## go-web knowledge 지도 (작업 유형 → Read)
| 작업 유형 | Read |
|---|---|
| 표기·AIF·기본 결정·미결·malgn-go 공백 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/principles.md` |
| 구조·계층·import 경계·크기 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/structure.md` |
| 쿼리·Tx·테넌트 격리·마이그레이션 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/db-migrations.md` |
| 라우트 등록·OpenAPI 계약·에러 봉투·입력 검증 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/api-contract.md` |
| 인증·세션·권한·IDOR·시크릿·감사 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/security.md` |
| 테스트·매트릭스·자기시험·게이트·실기 증빙 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/testing-gates.md` |
| 타임아웃·종료·멱등·헬스·설정·로그·배포·백업 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/ops.md` |
| 슬라이스·완료 조건·리뷰·워크트리·문서 예산 | `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/ai-workflow.md` |

## 절차
1. **`principles.md`를 먼저 Read한다** — 강제 표시와 `[공통]/[서비스]/[장비]` 태그의 뜻을 모르면 체크리스트를 잘못 적용한다.
2. **형태를 판정한다.** PostgreSQL·malgn-go 서비스(멀티테넌트 포함)면 **서비스형**, 장비용 SQLite 단일 테넌트면 **장비형**이다. 두 형태의 규칙을 섞지 않는다.
3. 새 저장소 `CLAUDE.md` 첫 줄에 Go 표준 스킬 포인터 한 줄을 둔다(그 저장소의 모든 세션이 표준 스킬을 찾게 한다). 예: `형태: 서비스형(mode=single) · Go 표준: Skill domain-go-new-repo(작업별 domain-go-*)` — 서비스형이면 malgn-go 모드를 값으로 적는다(GO-DB-09).
4. 체크리스트는 `[공통]` + 해당 형태만 돌고, 걸린 항목은 지도의 knowledge를 Read한다.
5. `(제안)`·`(외부)`는 확정 규칙이 아니다 — `CLAUDE.md`에 채택을 선언한 것만 건다. `(규율 — 강제 후보: …)`는 규칙이 필수이고 검사기만 후보다. `(미결 N)`은 임시값임을 적고 적용한다.
6. 보고에는 실행한 검사와 **못 한 검사를 나눠** 적는다(GO-WF-02).

## 형태별 지도
| 영역 | 공통 코어 | 서비스형 추가 | 장비형 추가 |
|---|---|---|---|
| 구조 | 3단, import 경계 테스트 | malgn-go 태그 require | 신뢰 경계별 바이너리 |
| DB | Tx 관문 1개, 실DB 테스트 | sqlc+pgx, `malgn check`, 모드별 격리 | 쓰기 1연결 IMMEDIATE, pragma 되읽기 |
| 마이그레이션 | 전진 전용, sha256, 드리프트 기동 거부 | advisory lock, too-new 거부는 공백 | serve는 검증만, too-new 거부, 적용 전 백업 |
| 계약 | OpenAPI 대조 P0 | TS 생성 P1 | TS 수기 + 계약 테스트 |
| 보안 | 등록 panic, 공개 경로 집합, 매트릭스, 헤더·세션·MFA | IDOR 매트릭스 | 파일 권한 거부, dev 심볼 검사 |
| 게이트 | 원격·로컬 같은 명령, 결과 메타 | PG 컨테이너 | x86 실기 증빙 |

## 신규 저장소 체크리스트
**[공통]**
- [ ] 툴체인을 고정한다(GO-ST-09). DI 컨테이너 없이 필드 주입한다(GO-ST-08).
- [ ] 3단 디렉터리를 만든다 (미결 5)(GO-ST-01~03).
- [ ] 연결 소유 검사(GO-ST-05)와 검사기 자기시험(GO-TST-10)을 둔다.
- [ ] 의존 허용 목록 (제안)(GO-ST-06) · `package main`은 `cmd/` 아래만 (제안)(GO-ST-04) · 크기 상한 (제안, 외부)(GO-ST-07).
- [ ] 라우트 등록 헬퍼를 만들고, 정책 인자가 없으면 panic하게 한다(GO-API-01·02).
- [ ] 전역 게이트와 공개 경로 정확 집합 테스트를 둔다(GO-SEC-01).
- [ ] 세션 회전과 idle/absolute 만료를 적용한다(GO-SEC-03·04).
- [ ] CSRF 방어·보안 헤더·CORS 미발행·관리자 MFA를 적용한다(GO-SEC-05~08).
- [ ] 에러 봉투를 하나로 쓴다 (미결 2)(GO-API-06·07). 엄격 디코드를 적용한다(GO-API-10·11).
- [ ] `api/openapi.yaml`과 양방향 대조 테스트를 둔다(GO-API-03·04).
- [ ] 역할×경로 매트릭스를 둔다(GO-TST-08).
- [ ] Tx 관문을 둔다(GO-DB-05). Tx 안 외부 호출 금지를 지킨다(GO-DB-07, 강제는 부분적).
- [ ] 감사 로그는 append-only로 두고, 같은 tx에 기록하고, 보존 guard를 건다(GO-SEC-18~20).
- [ ] 마이그레이션 러너를 둔다(GO-DB-14). 번호는 연번으로 한다 (미결 1)(GO-DB-12).
- [ ] 타임아웃 계층과 종료 절차를 적용한다(GO-OPS-01~03). 로그 규칙을 따른다(GO-OPS-11).
- [ ] 실DB 테스트를 skip 0으로 돌린다(GO-TST-01~04).
- [ ] `make gate`와 결과 메타를 둔다(GO-TST-12·14).
- [ ] 규칙 한 줄 형식의 `CLAUDE.md`와 `STATUS.md`를 둔다(GO-WF-07). 구조 수치는 적지 않는다(GO-WF-08).
- [ ] 구조 검사 래칫·예외 절차 (제안, 외부)(GO-TST-17·18) · 모듈 README와 `docs/modules.md` (제안, 외부)(GO-WF-09).
- [ ] 첫 라우트 전에 Skill `domain-go-route-api`의 "체크리스트 — 보안"을 전부 돈다(이중 방어·재인가·IDOR·시크릿·누출 테스트·프록시 헤더·로그인 잠금, GO-SEC-02·11·12·15·16·17·21).
- [ ] 백업·복구 시험 (제안)(GO-OPS-13) — 채택하지 않으면 "백업·복구 공백"을 남은 위험으로 보고한다.
- [ ] 워크트리는 저장소 안 `.claude/worktrees/`에 트랙당 하나(GO-WF-06). 새 사실은 먼저 검사로 표현한다(GO-WF-10).

**[서비스]**
- [ ] malgn-go를 태그 버전으로 require하고, 모드를 CLAUDE.md에 값으로 적는다(GO-DB-09).
- [ ] `malgn check`와 sqlc diff 게이트를 둔다(GO-DB-01). 쿼리는 sqlc + pgx만 — sqlx·ORM·런타임 SQL 로더 금지.
- [ ] schema·multi 모드라면 접속 역할 검증을 둔다 (제안)(GO-DB-10). IDOR 매트릭스를 둔다(GO-TST-09).
- [ ] 속도 제한 방식을 선언한다 (제안)(GO-OPS-08).

**[장비]**
- [ ] 신뢰 경계(OS 사용자·권한)별 바이너리 분할과 바이너리별 import·링크 금지 검사를 둔다(GO-ST-02).
- [ ] SQLite 연결 규칙을 적용한다(GO-DB-11).
- [ ] serve는 검증만 하게 하고, 적용 주체를 정하고, 적용 전에 백업한다(GO-DB-13).
- [ ] dev 인증 심볼 검사를 둔다(GO-SEC-09). x86 실기 증빙을 남긴다(GO-TST-15).

## 기존 저장소 이행
검사는 래칫으로 들인다 (제안, 외부)(GO-TST-17) — 현재 위반은 기준선, 새로 생기거나 늘어난 위반만 FAIL. 아래는 일반화한 권고 순서이고 표시는 원 규칙을 따른다.
- **P0**: 등록 panic(GO-API-01) · 공개 경로 정확 집합(GO-SEC-01) · 역할×경로 매트릭스(GO-TST-08) · skip 0(GO-TST-03) · 단일 게이트 명령 (미결 4)(GO-TST-12) · 핸들러 SQL을 저장 계층으로 (미결 5)(GO-ST-03) · 문자열 `Contains` 에러 매핑 제거(GO-API-06) · CLAUDE.md 규칙 한 줄화·구조 수치 제거·첫 줄 표준 포인터(GO-WF-07·08).
- **P1**: import 경계, 검사기 자기시험, 서버 타임아웃, 감사 append-only, Clock 주입, 보안 헤더·세션 만료, 단일 패키지 → `cmd/` + 도메인 분할, 에러 봉투 형식(미결 2).
- **P2**: TS 생성, 출시 심볼 검사, 문서 수치 대조, 202 job·If-Match.
