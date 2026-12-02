# 09. 로드맵·체크리스트

## 1. 신규 저장소 부트스트랩
각 항목의 표시는 규칙 줄의 표시를 그대로 따른다(00 표기 절).
- `(제안)`: 근거가 약하다.
- `(외부)`: 외부 자료에서 왔고 미검증이다.
- `(미결 N)`: 임시값이다.

**공통**
- [ ] 툴체인 고정(GO-ST-09).
- [ ] 의존 허용 목록을 둔다 (제안)(GO-ST-06).
- [ ] `package main`은 `cmd/` 아래에만 둔다 (제안)(GO-ST-04).
- [ ] 연결 소유 검사(GO-ST-05)와 검사기 자기시험(GO-TST-10)을 둔다.
- [ ] 크기 상한을 둔다 (제안, 외부)(GO-ST-07).
- [ ] 라우트 등록 헬퍼를 만들고, 정책 인자가 없으면 panic하게 한다(GO-API-01·02).
- [ ] 전역 게이트와 공개 경로 정확 집합 테스트를 둔다(GO-SEC-01).
- [ ] 세션 회전과 idle/absolute 만료를 적용한다(GO-SEC-03·04).
- [ ] CSRF 방어·보안 헤더·CORS 미발행·관리자 MFA를 적용한다(GO-SEC-05~08).
- [ ] 에러 봉투를 하나로 쓴다 (미결 2)(GO-API-06·07). 엄격 디코드를 적용한다(GO-API-10·11).
- [ ] `contract/openapi.yaml`과 양방향 대조 테스트를 둔다(GO-API-03·04).
- [ ] 역할×경로 매트릭스를 둔다(GO-TST-08).
- [ ] Tx 관문을 둔다(GO-DB-05). Tx 안 외부 호출 금지를 지킨다(GO-DB-07, 강제는 부분적).
- [ ] 감사 로그는 append-only로 두고, 같은 tx에 기록하고, 보존 guard를 건다(GO-SEC-18~20).
- [ ] 마이그레이션 러너를 둔다(GO-DB-14). 번호는 연번으로 한다 (미결 1)(GO-DB-12).
- [ ] 타임아웃 계층과 종료 절차를 적용한다(GO-OPS-01~03). 로그 규칙을 따른다(GO-OPS-11).
- [ ] 실DB 테스트를 skip 0으로 돌린다(GO-TST-01~04).
- [ ] `make gate`와 결과 메타를 둔다(GO-TST-12·14).
- [ ] 구조 검사 래칫과 예외 절차를 둔다 (제안, 외부)(GO-TST-17·18).
- [ ] 규칙 한 줄 형식의 `CLAUDE.md`와 `STATUS.md`를 둔다(GO-WF-07).
- [ ] 모듈 README와 `docs/modules.md`를 둔다 (제안, 외부)(GO-WF-09).

**서비스형**
- [ ] 실제 항목 중심 디렉터리: 패키지 = URL 자원, 대상은 파일 접두어, 인프라는 `platform/`, 자원 간 import 금지, 엔드포인트 파일, 테이블당 `.sql`, DAO·utils 없음 (제안, 미결 5)(GO-ST-01·03·10·11·15·17~20, GO-QRY-01~08).
- [ ] malgn-go를 태그 버전으로 require하고, 모드를 CLAUDE.md에 값으로 적는다(GO-DB-09).
- [ ] `malgn check`와 sqlc diff 게이트를 둔다(GO-DB-01).
- [ ] schema·multi 모드라면 접속 역할 검증을 둔다 (제안)(GO-DB-10). IDOR 매트릭스를 둔다(GO-TST-09).
- [ ] 속도 제한 방식을 선언한다 (제안)(GO-OPS-08).
- [ ] 백업·복구 시험을 한다 (제안)(GO-OPS-13).

**장비형**
- [ ] SQLite 연결 규칙을 적용한다(GO-DB-11).
- [ ] serve는 검증만 하게 하고, 적용 주체를 정하고, 적용 전에 백업한다(GO-DB-13).
- [ ] dev 인증 심볼 검사를 둔다(GO-SEC-09). x86 실기 증빙을 남긴다(GO-TST-15).

## 2. 기존 저장소 이행
검사는 래칫으로 들인다 (제안, 외부)(GO-TST-17).

| 저장소 | P0 | P1 |
|---|---|---|
| millecloud | 등록 panic, 공개 경로 집합, 매트릭스, skip 0 | `main` 단일 패키지 → `cmd/` + 모듈(GO-ST-03·04) |
| k-campus | 등록 헬퍼 대조 테스트 확인, 원격 CI | server 루트 package main → `cmd/` + 자원 패키지(GO-ST-04) |
| millescan | 단일 게이트 명령 | 봉투 필드 이름 (미결 2·3) |
| malgn-vpn | depguard → go test 경계, `Contains` 매핑 제거, 재인가 분기 재검토 | 서비스 패키지 분할 |
| millewall | `local-ci.py` → 단일 게이트 + 메타 (제안) | — |
| millevault | CLAUDE.md 규칙 한 줄화, 구조 수치 제거 | 봉투 `request_id` 위치 |
| milleaccess | 핸들러 SQL → store 함수 | 봉투 형식 |
- 전 저장소 공통 P1: import 경계, 검사기 자기시험, 서버 타임아웃, 감사 append-only, Clock 주입, 보안 헤더·세션 만료.
- P2: TS 생성(cloud), 출시 심볼 검사(wall·vault), 문서 수치 대조, 202 job·If-Match, 테이블당 쿼리 파일·자원 패키지 이름(GO-QRY-01, GO-ST-17 — 선택, 기존 모듈 단위는 이행 필수 아님).

## 3. malgn-go 선결 4개와 검사기 후보
1. **버전 태그.** 태그가 0건이다. 모듈 경로를 고정하고 `v0.x`부터 붙인다(kc는 의사 버전, cloud는 go.work).
2. **구조화 에러.** `respond.go:36-60`을 GO-API-07 형식으로 바꾼다.
3. **서버 타임아웃.** `ReadTimeout`·`WriteTimeout`을 추가한다(`server.go:39-44`, GO-OPS-02).
4. **러너가 too-new를 거부.** DB에만 있는 버전이 있으면 기동을 거부한다(`tenantmigrate.go:117-137,246-270`, GO-DB-14).

| 검사기 후보 (제안) | 탐지 대상 | 걸린 규칙 |
|---|---|---|
| R-TX-EXTERNAL 확장 | Tx 안의 `os/exec`, `net/smtp`, 주입된 클라이언트 필드 호출, 이름 있는 fn | GO-DB-07 |
| Tx 누출 | Tx 콜백 안의 `malgn.DB` 호출 | GO-DB-06 |
| 정책 필수 등록 헬퍼 | 정책 없이 라우트 등록 시 panic | GO-API-01 |
| Unscoped 검사 | 소유 컬럼 없는 쿼리의 이름, 핸들러 안 `…Unscoped` 호출 | GO-DB-17 |
| 스펙 경로 ↔ 패키지, import 방향 | 패키지·별칭 없는 자원, 자원 간 import | GO-ST-17·20 |
| `owns:` 정적 테스트 | 테이블 소유 누락·중복, 소유 밖·다중 테이블 쓰기, 파일 상한 | GO-QRY-03·04·07 |
| 한 행 규칙·이름 아키텍처 테스트 | `<table>.go`의 pgx·`db.New` 사용, `utils`류 이름 | GO-QRY-08, GO-ST-15 |
| 러너 연번 | 마이그레이션 번호 공백 (미결 1) | GO-DB-12 |
| 소유권 헬퍼·감사 로그·공유 속도 제한 훅 | 프레임워크 기본 제공 | GO-SEC-12·18, GO-OPS-08 |

## 4. 배포 형태로의 이관 설계 (설계안 — 파일은 만들지 않는다)
`claude-plugins/docs/`는 배포되지 않고 `malgn-agent/`의 agents·skills·knowledge만 배포된다. 그래서 이관은 아래 2층으로 한다. knowledge·skills의 `.md` 편집은 trainer가 전담하고, 변경 동결 기간에는 백로그로 둔다.

**(1) 레퍼런스: `malgn-agent/knowledge/go-web/`** (원천 01~08·10, 파일당 9KB 이내)
- 대상 파일: `principles.md`, `structure.md`, `db-migrations.md`, `api-contract.md`, `security.md`, `testing-gates.md`, `ops.md`, `ai-workflow.md`, `queries-tables.md`(10).
- 옮길 때 지킬 규칙:
  - 커밋 해시·리뷰 번호(RV-·T-·M-)·사설 저장소 `파일:줄`·저장소 이름은 쓰지 않고 실패 양상을 현재형으로 적는다(식별자·이력 금지).
  - 문서 안에서 다른 knowledge 문서를 가리킬 때는 "플러그인 루트 기준 `knowledge/go-web/…`"처럼 말로 적는다. knowledge 안에서는 변수가 치환되지 않기 때문이다(knowledge `README.md`, Skill `common-output-storage-and-path-management` §1-2).
  - `knowledge/README.md`에 등재하고 루트 `CLAUDE.md`의 knowledge 개수를 갱신한다(`check-docs`가 대조).

**(2) 스킬: 트리거·절차·체크리스트만 담는 얇은 본문(각 4~8KB)**
- 본문에는 규칙 ID 한 줄 체크리스트와 "이 경우 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/<파일>`을 Read"만 둔다. 규칙 본문은 knowledge 한 곳에만 둔다(정본 1곳).

| 스킬(가칭) | 트리거 | 목표 | 체크리스트 원천 |
|---|---|---|---|
| `domain-go-new-repo` | 새 Go 저장소, 표준 이행 | 5KB | 00 결정 + 09 §1-2 (GO-ST-10·11·15·17~20 포함) |
| `domain-go-route-api` | 라우트·핸들러·스펙·인증 추가 | 7KB | 04, 05 + GO-ST-11 |
| `domain-go-schema-change` | 쿼리·Tx·마이그레이션 변경 | 6KB | 03 (GO-DB-17), 10 |
| `domain-go-gates` | 테스트·게이트·실기 증빙 | 5KB | 06, 08 §1-2 |
| `domain-go-ops` | 타임아웃·종료·멱등·헬스·설정·로그·배포·백업 | 5KB | 07 §1-7 |
- 원칙(AIF)은 각 스킬 머리에 2~3줄로 넣는다. 08 §3~6은 `domain-go-new-repo`와 knowledge `ai-workflow.md`가 맡는다. GO-ST-10·11·15·17~20·GO-QRY-*·GO-DB-17은 시험 전 (제안)으로 옮긴다.
- 이 §4는 이관하지 않는다.
- **bootstrap 크기 문제**: 원천 00+01+02+09 §1-3은 약 25.6KB라 8KB 안에 들어가지 않는다. 두 안이 있다.
  - (A) **색인 스킬**: 체크리스트 1줄 = 규칙 ID 1줄, 본문은 knowledge에서 Read한다(약 5KB, 규칙 한 벌).
  - (B) **절별 분할 스킬 디렉터리**: `SKILL.md`(색인)와 절 파일을 같은 디렉터리에 두고 호출 시에만 절 파일을 Read한다(선례: `domain-devops-deployment-patterns`, `project-orchestration`).
  - **권고는 (A)다.** knowledge가 정본이라 (B)는 규칙이 두 벌이 된다. knowledge를 두지 않을 때만 (B)다.
- **이관 전 대조(제안)**:
  - 규칙 줄의 강제 표시 누락 0건: `grep -nE '^- \*\*(GO-[A-Z]+-[0-9]+)' *.md | grep -vE '\((강제|규율|제안)'`
  - 정의되지 않은 ID 참조 0건.
  - 이 문서의 ID 집합과 스킬·knowledge의 ID 집합이 일치한다.
  - `(외부 자료, 미검증)`·`(외부)` 표지가 붙은 규칙 집합이 `docs/analysis/go-survey/external-reference-review.md` §1 반영처와 일치한다.
