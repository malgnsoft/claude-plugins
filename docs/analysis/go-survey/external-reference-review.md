# 외부 AI 표준안 대조 (go-ai-first 근거 문서)

외부 AI가 조사한 `CLAUDE.md`(AI-First 개발 표준)를 이 표준과 대조했다. 그 자료의 수치와 구조는 우리 저장소 8개로 검증되지 않았다. 그래서 반영한 항목에는 모두 `(외부 자료, 미검증)`을 붙였다.

## 1. 반영한 항목
| 외부 자료 항목 | 반영 위치 |
|---|---|
| 구조 검사 출력(경로·줄·규칙·측정값·허용값), 신규 저장소 강제 / 기존 저장소 래칫 | GO-TST-17, 09 §2 |
| 예외(경로·규칙·사유·승인자·재검토일) + 사람 승인, AI의 한도·검사·assertion 약화 금지 | GO-TST-18, GO-WF-10 |
| 모듈 README, `docs/modules.md`, 읽는 코드량 500~1,000줄 | GO-WF-09 |
| 업무 명칭 일관, 엔드포인트↔파일 대응, routes 파일에 정책 노출 | GO-ST-10·11·17, GO-API-02 |
| 크기·복잡도 수치 | GO-ST-07(제안, 실측 후 조정) |
| Definition of Done, 미실행 검사를 성공으로 보고하지 않음 | GO-WF-02 |
| 병렬 작업은 소유 범위로 분리, 공유 지점은 조정 | GO-WF-06 |
| 수직 모듈 + 엔드포인트 파일 + 필요 시 서비스 추출 | GO-ST-03(서비스 계층 의무 없음, 여러 테이블 업무만 업무 함수), AIF-10, 00 미결 5 |

## 2. 반영하지 않은 항목
| 외부 자료 항목 | 판단 | 이유 |
|---|---|---|
| 이름 있는 SQL 런타임 로더(`queries.Get`), `GetContext`/`SelectContext`, 구조체 `db` 태그 | 반영 안 함 | 이 API는 sqlx 계열이고 sqlc에는 없다. 서비스형은 sqlc + pgx로 확정됐다(GO-DB-01). 런타임 로더·레지스트리로 가면 생성물 diff 검증과 컴파일 시점 타입 검사를 잃는다 |
| "sqlc 자체는 이름 있는 SQL 파일 파싱을 제공하지 않는다" | **사실과 다름** | sqlc는 쿼리마다 `-- name: <name> <command>` 주석을 요구한다. 예를 들어 `-- name: GetAuthor :one`에서 `func (q *Queries) GetAuthor(ctx, id) (Author, error)`를 생성한다(docs.sqlc.dev "Query annotations"). 공식 튜토리얼의 `query.sql` 한 파일에는 GetAuthor·ListAuthors·CreateAuthor·UpdateAuthor·DeleteAuthor 5개 쿼리가 들어 있다(docs.sqlc.dev "Getting started with PostgreSQL"). 모델별 SQL 파일·쿼리 이름·한 모듈 소유라는 원래 의도는 sqlc만으로 충족된다(GO-ST-01) |
| `pgx/stdlib`(database/sql 드라이버)로 래핑 | 반영 안 함 | `malgn.Tx`는 fn에 `pgx.Tx`를 넘긴다(`api/db.go:50`). `malgn check` R-DB-DRIVER는 `database/sql` import를 금지한다. 네이티브 pgx를 쓴다 |
| Chi / `net/http` 자유 선택 | 반영 안 함 | 서비스형 코어를 malgn-go(ServeMux)로 강제한다는 결정과 충돌한다. 장비형은 wall·access의 chi를 허용 사례로 둔다 |
| Repository 계층 절대 금지, Controller/Service 의무 없음 | 반영(제안) | 수기 DAO·Repository 금지는 GO-QRY-06, 서비스 계층 의무 없음은 GO-ST-03. 단 저장소 자체는 sqlc 생성 패키지로 정의해 남긴다. 이 구조를 쓴 사내 저장소가 없어 00 미결 5에서 시험 후 확정한다 |
| Nuxt·Tailwind·features 폴더, 배포(Caddy·systemd·GH Actions·SSM) | 범위 밖 | 이번 범위는 Go 백엔드와 API 계약이다. 프런트 라운드로 미룬다 |
| `make module` 스캐폴딩 등 make 인터페이스 10종 | 반영 안 함 | 서비스형에는 `malgn new`가 있다. 게이트는 `make gate`·`verify-meta`만 정한다(GO-TST-12·14). 나머지는 근거가 없다 |
| "Claude Code 훅은 CI를 대체하지 않는다" | 이미 반영 | GO-TST-12(원격·로컬 같은 명령), access "훅으로 못 막음" 사례 |

## 3. 외부 자료에 없고 우리 표준에 있는 것 (강점)
| 항목 | 규칙 | 근거 |
|---|---|---|
| 권한 정책이 없는 라우트는 등록 시점 panic | GO-API-01 | wall·vault·access |
| 공개 경로 정확 집합 테스트 | GO-SEC-01 | wall·scan·access·vpn |
| 체크섬 마이그레이션·드리프트 시 기동 거부, too-new 거부 | GO-DB-13·14 | 체크섬: go·vpn·wall·vault·access. too-new 거부: 장비형 vpn·wall·vault(access는 복원). 서비스형 malgn-go 러너에는 없음(선결 4) |
| 실DB 테스트 skip 금지 | GO-TST-03 | kc·scan(go·cloud skip 사례) |
| 검사기 자기시험(위반 샘플·대상 0개 FAIL) | GO-TST-10 | kc·vpn·access·wall |
| 실기 증빙 게이트 + 결과 메타 판정 | GO-TST-14·15 | vpn·access 사고 |
| 장비형 분리(SQLite 단일 쓰기, pragma 되읽기, 파일 권한) | GO-DB-11·13 | vpn·wall·vault·access |
| malgn-go 모드별 테넌트 규칙(single·schema·multi) | GO-DB-09 | kc·cloud·go |
| Tx fn 안 `malgn.DB` 누출 금지, Tx 안 외부 호출 금지 | GO-DB-06·07 | go 시그니처, R-TX-EXTERNAL |
