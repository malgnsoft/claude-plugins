# AI 일관성 실험 비교 분석 (2026-12-02)

대상: A = `malgngo-exp-a`(83452fb, 일반 모델) · B = `malgngo-exp-b`(8790e37, 일반 모델) · C = `malgngo-exp-c`(fe44b35, Opus). 각 저장소의 첫 커밋(c181ece·8b93d60·10694fe)이 공통 출발점이다. 요구사항은 `spec.md`.
분석은 읽기만 했다. 세 실험 폴더·코어·sample·claude-plugins 중 고친 파일은 이 보고서 하나다. 계산은 `mktemp -d` 임시 폴더에서 했고, 시험은 돌리지 않았다(PM 재확인 결과를 그대로 쓴다). 분석이 끝난 뒤 세 작업 트리의 `git status --short` 는 모두 비어 있었다. 빌드 부산물(go.work.sum 등)은 생기지 않았다.

**표기**: [확인]은 명령을 실행하거나 파일을 맞대어 본 것이고, [WORKLOG]는 개발자 기록을 옮긴 것이다(검증하지 않음). [추측]은 근거가 간접적인 것이다.

---

## 0. 한 줄 결론

**구조 골격은 거의 같고, 데이터 모양은 중간 정도로 갈렸다.** 라우트·메서드·상태 코드는 23/23(100%), 파일 배치·소유 구조(3자 모두 소유 컬럼 + 복합 FK + CASCADE)·ownership.yaml·쿼리 16개의 이름과 모양·model 메서드 이름·트랜잭션 선택·상태 전이 규칙까지 같았다. 반면 클라이언트가 보는 **본문 스키마는 3자가 서로 호환되지 않는다**. 작업 내용 필드 이름이 셋 다 다르고(`body`/`description`/`content`), 우선순위 값(`normal`/`medium`), 대시보드 응답 모양(중첩/평면), 설명의 null 여부, PUT 에서 생략한 필드의 의미가 갈렸다. 갈린 곳은 대부분 코어가 규칙을 정하지 않은 영역이다. 선택 입력의 표현, 도메인 어휘, 집계 패턴, 상태 전이 구현, 선택 필터가 여기에 든다. 문서나 검사기 한 줄로 닫을 수 있는 것이 많다.

---

## 1. 조건과 한계

- **표본 3명**이다. 일치율이나 "2:1" 같은 수치는 경향을 보여 줄 뿐 통계가 아니다. 3자가 우연히 같은 선택을 했어도 규칙이 그것을 강제한다는 뜻은 아니다.
- **같은 계열 모델**이다(A·B 일반 모델, C Opus, 모두 Claude 계열). 다른 회사 모델이나 사람 개발자라면 수렴이 더 낮을 수 있다. 같은 계열이라 생긴 수렴과 규칙 덕에 생긴 수렴을 이 실험으로는 가를 수 없다. 예로 3자 모두 `taskboard_test.go` 라는 문서에 없는 파일 이름을 골랐는데, 이것은 모델 계열 공통 편향으로 보인다[추측].
- **개발자가 코어 문서를 읽었다**(CLAUDE.md, docs/add-table·add-endpoint·naming, 코어 README·TESTING). 문서를 읽지 않는 개발자에 대해서는 이 결과가 말해 주지 않는다.
- **출발점이 샘플(memos)의 복사본**이다. 샘플과 같은 모양은 문서 규칙보다 "샘플 베끼기"에서 나왔을 가능성이 크다. 그래서 샘플에 예가 없는 영역(집계·상태 전이·선택 필터·date 컬럼)에서 갈림이 몰렸다.
- 막힘 횟수는 [WORKLOG] 자기 보고다. 커밋은 최종본 1개뿐이라 중간 실패를 따로 검증하지 못했다. 다만 3자 공통 실패(date 캐스트 메시지)는 검사기 소스로 원인을 확인했다(§5 D1).

---

## 2. 정량 요약

계산 방법(재현): 임시 폴더의 `quant.py`(부록 1에 출력 전문)를 `python3 -I quant.py` 로 돌렸다. 입력은 `git -C <저장소> diff --numstat $(git rev-list --max-parents=0 HEAD) HEAD`, 작업 트리 파일, 커밋된 `openapi.json` 이다. 라우트는 openapi.json 의 paths×methods로 셌다(PM 이 `OpenAPIMatchesCommitted` 시험 통과를 확인했으므로 `go run ./cmd/taskboard openapi` 출력과 같다). 비시험 공개 식별자는 같은 정규식으로 `internal/` 의 `*_test.go`·sqlc·memos·users·public 을 빼고 셌다. 명령은 부록 2에 있다.

| 지표 | A | B | C |
|---|---|---|---|
| 변경 파일(WORKLOG 제외) | 42 | 40 | 45 |
| 손으로 쓴 파일 / 추가 줄 | 37 / 1514 | 35 / 1311 | 40 / 1696 |
| └ 비시험 줄 / 시험 줄 | 1021 / 493 | 980 / 331 | 1010 / 686 |
| 생성 파일(sqlc 4 + openapi.json) 추가 줄 | 2091 | 2112 | 2050 |
| 새 SQL 쿼리 수 | 18 | 19 | 17 |
| check 처음 통과까지 실패 [WORKLOG] | 1 | 1 | 2(1회는 절차상 예상된 table-chain) |
| go test 처음 통과까지 실패 [WORKLOG] | 3(openapi 재생성 누락 1, 컴파일 1, 시계 Advance→401 1) | 0(컴파일 1 별도) | 0 |

| 일치율(쌍) | A-B | A-C | B-C | 3자 |
|---|---|---|---|---|
| 변경 파일 집합 Jaccard | 0.907 | 0.891 | 0.809 | 38/47 = 0.809 |
| 같은 이름 손작성 파일, 정규화 줄 일치(Dice, 가중) | 0.770 | 0.783 | 0.786 | — |
| └ api(시험 제외) | 0.920 | 0.911 | 0.946 | — |
| └ model | 0.871 | 0.900 | 0.841 | — |
| └ queries | 0.750 | 0.717 | 0.705 | — |
| └ 시험(api_test·taskboard_test) | 0.546 | 0.584 | 0.580 | — |
| 마이그레이션(0003~ 이어 붙여 비교) | 0.833 | 0.904 | 0.822 | — |
| 공개 식별자 Jaccard, 비시험(함수·타입·상수·JSON 필드) | 0.929 | 0.881 | 0.907 | 88/102 = 0.863 |
| 공개 식별자 Jaccard, 시험 함수 포함 | 0.812 | 0.662 | 0.680 | 0.615 |
| sqlc 생성 식별자 Jaccard | 0.953 | 0.841 | 0.804 | 0.804 |
| 라우트(메서드+경로) | 23/23 | 23/23 | 23/23 | 100% |
| 라우트+응답 상태 코드 집합 | 23/23 | 23/23 | 23/23 | 100% |
| openapi.json 리프 일치(info 제외) | 0.891 | 0.885 | 0.959 | — |
| SQL 쿼리 이름 Jaccard | 0.947 | 0.842 | 0.800 | 16/20 = 0.80 |

수치 읽는 법:
- `internal/api/me/` 의 같은 이름 파일 24개 가운데 **13개는 정규화 줄이 3자 100% 같다**(get·list·delete·routes·start·complete·comments_list/delete·tasks_list 등. `internal/api/routes.go` 도 100%). 줄 차이는 `tasks_create.go`·`update.go`·`create.go`(선택 입력 처리)와 `dashboard/types.go` 에 몰렸다.
- `queries/tasks.sql` 만 0.52~0.55 로 낮다(집계·필터·상태 전이 쿼리). 나머지 쿼리 파일은 0.88~1.00 이다.
- 도메인 시험(`taskboard_test.go`)은 0.34~0.40 이다. 시험은 규칙이 거의 없는 영역이라 예상대로 많이 갈렸다(H).
- 파일 집합이 다른 것은 마이그레이션 분할(B 는 한 파일), model 시험 배치(C 는 테이블별), `spec.go`(C 만 이름 변경) 세 가지 때문이다.

---

## 3. 내용 비교(항목별)

### ① 공개 URL·메서드·상태 코드 — 같음 [확인]
3자의 라우트 23개(샘플 memos·status 7개 포함, 새 라우트 16개)와 각 라우트의 응답 코드 집합이 완전히 같다.
- `/projects`(GET·POST), `/projects/{id}`(GET·PUT·DELETE), `/projects/{id}/tasks`(GET·POST, `?status=`), `/tasks/{id}`(GET·PUT·DELETE), `POST /tasks/{id}/start`·`/complete`(200 + 갱신된 작업, `route.Status(200)`), `/tasks/{id}/comments`(GET·POST), `DELETE /tasks/{id}/comments/{comment_id}`, `GET /dashboard`.
- 3자 모두 "생성·목록은 하위 자원, 한 건 동작은 평면 `/tasks/{id}`" 라는 문서에 없는 같은 판단을 했다. 근거로 든 것도 같다(naming.md 하위 자원 규칙이 한 단계뿐).
- **공통 결함**: start·complete 는 409 를 돌려주지만 3자 모두 OpenAPI 응답에 409 가 없다. 프로젝트가 409 를 선언할 수단이 코어에 없어서다(route 옵션은 `MaxBody`·`Status` 뿐, `malgngo-core/route/route.go:28-31`). → C12.
- OpenAPI `info.title` 이 A·B 는 `malgngo-sample`, C 는 `taskboard` 다. → D6.

### ② 요청·응답 타입 — 이름은 같고 필드는 갈림 [확인]
| 요소 | A | B | C | 분류 |
|---|---|---|---|---|
| 타입 이름 | Project·Task·Comment·Dashboard, `TasksCreateRequest`·`TasksListRequest`·`UpdateRequest`… | 같음 | 같음 | 일치 |
| 작업 "내용" 필드 | `body` (NOT NULL, 응답 `string`) | `description` (nullable `*string`) | `content` (nullable `*string`) | **C8** |
| 프로젝트 설명 | `string`, NOT NULL, 생략 시 `""` | `*string` nullable | `*string` nullable | **C1** |
| 우선순위 값 | `low/normal/high` | `low/normal/high` | `low/medium/high` | **C8** |
| 상태 값 | `todo/in_progress/done` | 같음 | 같음 | 일치 |
| 마감일 | `*string` YYYY-MM-DD, `validate:"date"` | 같음 | 같음 | 일치(문서 규칙) |
| 완료 시각 | `completed_at *time.Time` (null 가능) | 같음 | 같음 | 일치 |
| 페이지 응답 | `page.Page[T]`(`page.Map`) | 같음 | 같음 | 일치 |
| 대시보드 | `{counts:{todo,in_progress,done}, overdue}` | `{todo,in_progress,done,overdue}` | `{todo,in_progress,done,overdue}` | **C4** |
| 선택 텍스트 상한 | 없음(description·body 무제한) | 프로젝트 5000, 작업 10000 | 둘 다 10000 | **C3**(상한 유무) / R(값) |
| 필수 문자열 | `required,min=1,max=N`(OpenAPI `minLength=1`) | `required,max=N` | `required,max=N` | H |
| Task 응답 타입 | projects·tasks 두 패키지에 복제 | 복제 | 복제(서로 맞추라는 주석) | **D3** |

### ③ 마이그레이션·소유 구조 — 핵심 구조는 같음 [확인]
- **소유 구조가 3자 같다**: `projects: user_id`, `tasks: user_id`, `comments: user_id`(via 를 쓴 사람이 없다). 3자 모두 `tasks (project_id, user_id) → projects (id, user_id) ON DELETE CASCADE`, `comments (task_id, user_id) → tasks (id, user_id) ON DELETE CASCADE`, 부모에 `UNIQUE (id, user_id)` 를 두었다. ownership.yaml 의 새 3줄이 글자까지 같다.
- 인덱스: 3자 모두 `projects (user_id, id DESC)`, `tasks (user_id, project_id, id DESC)`, `comments (user_id, task_id, id)` 를 두었다. `tasks (user_id, status)` 는 A·B 에만 있다 → C14(Low).
- 상태·우선순위: 3자 모두 `text`. CHECK 제약은 **C 만** 두었다(이름 붙은 `tasks_status_check`·`tasks_priority_check`). A 는 README의 "CHECK 위반은 500" 문구를, B 는 "허용 목록 불명"을 이유로 두지 않았다 → **C7**.
- 파일: A·C 는 테이블마다 1파일(0003~0005), B 는 `0003_taskboard.up.sql` 한 파일이다. 제약 이름은 A·C 가 붙였고 B 는 붙이지 않았다 → C10(Low).
- NULL 정책: 프로젝트 설명과 작업 내용이 A 는 NOT NULL, B·C 는 NULL 허용이다 → C1.

### ④ sqlc 쿼리 — 16개 같고 집계·필터에서 갈림 [확인]
- 같은 이름·종류: `Projects{Insert,Get,List,Update,Delete}`, `Tasks{Insert,Get,List,Update,Delete,Start,Complete}`, `Comments{Insert,Get,List,Delete}`, 그리고 A·B 의 `TasksCountByStatus`·`TasksCountOverdue`.
- 목록: 3자 모두 `id < before_id ORDER BY id DESC LIMIT sqlc.arg(row_limit)::int`(최신 먼저)를 썼다. 댓글은 3자 모두 `id > after_id ORDER BY id [ASC]` 다. 오래된 것 먼저라는 커서 방향 판단까지 같다.
- `CommentsDelete` 는 3자 모두 `id AND task_id AND user_id` 세 조건을 썼다.
- **상태 필터**: A·C 는 `(sqlc.narg(status)::text IS NULL OR status = sqlc.narg(status)::text)` 한 쿼리, B 는 `TasksListByStatus` 를 따로 두었다(B: "narg OR 조건이 허용 목록에 있는지 불명") → **C6**.
- **집계**: A·B 는 `TasksCountByStatus :many`(GROUP BY) + `TasksCountOverdue :one` 두 쿼리를 썼고, C 는 `TasksCount :one` 한 쿼리(`count(CASE WHEN …)` 4개)를 썼다. `report_` 파일을 쓴 사람은 없다 → **C4**.
- **상태 전이**: A 는 `status = sqlc.arg(from_status)` 조건과 상태 값을 파라미터로, C 는 같은 조건을 SQL 리터럴(`'todo'`·`<> 'done'`)로 썼다. B 는 조건 없는 UPDATE(검사는 model 의 앞선 Get)다 → **C5**.
- 새 상태 기본값: A·B 는 model 이 `Status: StatusTodo` 를 넘기고, C 는 SQL 리터럴 `'todo'` 를 쓴다(C5에 포함).
- date 캐스트: 3자 모두 `sqlc.narg(due_date)::date` 와 `sqlc.arg(today)::date` 로 같게 끝냈다. 다만 셋 다 시행착오를 거쳤다 → **D1·D2**.

### ⑤ model — 이름·트랜잭션은 거의 같고 입력 모양·집계가 갈림 [확인]
- 메서드: 3자 모두 `Projects.{Create,Get,List,Update,Delete}`, `Tasks.{Create,Get,List,Update,Delete,Start,Complete}`, `Comments.{Create,List,Delete}` 다. 집계만 A·B `Tasks.Dashboard` → `model.Dashboard`, C `Tasks.Count` → `sqlc.TasksCountRow` 다(C4).
- 시그니처: `Comments.Delete(ctx, userID, taskID, id)` 까지 3자가 같다. 작업 입력은 A·C 가 `TaskInput` 구조체, B 가 위치 인자 `(title string, description, dueDate, priority *string)` 다. 프로젝트 입력은 A 가 `description string`, B·C 가 `*string` 이다 → **C9**, C1.
- 트랜잭션 선택이 3자 같다. 부모 확인 + 삽입 + 재조회는 `Tx`, 부모 확인 + 목록은 `TxWith(ReadOnly, RepeatableRead)`, 단건은 `Read`, 삭제는 `Write` 다(add-endpoint.md 규칙이 그대로 작동). 대시보드만 A·B 가 `TxWith(RR)`(두 쿼리), C 가 `Read`(한 쿼리)다(C4의 결과).
- 에러 변환: 남의 것·없는 것은 3자 모두 sqlc no-rows → NotFound, 0행 갱신은 `affected()` 다. 상태 전이 위반은 3자 모두 `errs.New(errs.Conflict, …)` 다. 구현 순서는 다르다(C5).
- "오늘" 계산: A 는 `clock.StartOfDay(clk, now).In(Zone).Format("2006-01-02")`, B·C 는 `now.In(clock.Zone(clk)).Format(time.DateOnly)` 다. 결과는 같다[추측: StartOfDay 가 표시 시간대 기준이라 날짜가 같음] → C13(Low).
- 상수: 3자 모두 `StatusTodo/InProgress/Done` 을 쓰고, 우선순위 상수는 A `PriorityLow/Normal/High`, B `PriorityNormal`, C `PriorityMedium` 다(H, 값은 C8).

### ⑥ api 핸들러·등록·정책 — 같음 [확인]
- `routes.go` 3개(projects·tasks·dashboard)의 내용이 3자 100% 같다(import 순서 제외). `internal/api/routes.go` 의 등록 3줄도 같다. 모두 `route/me` 라우터를 썼고 정책은 me 로 같다.
- 핸들러 몸통은 get·list·delete·start·complete·comments_* 가 3자 동일이다. 갈린 곳은 선택 입력을 model 로 넘기는 부분(포인터 → 값 변환 위치)뿐이다(C1·C9).

### ⑦ 시험 구성 — 표준 묶음 픽스처는 같고 도메인 시험은 다름 [확인]
- `api_test.go` 의 `Owned["projects"]`(프로젝트 + 작업 1)와 `Owned["tasks"]`(프로젝트 → 작업 → 댓글, `Vars{"id","comment_id"}`)는 3자 사실상 같다. `Bodies` 키 5개도 같다.
- C 만 `Owned["dashboard"]`(빈 Vars)를 더했다. A·B 는 없이도 통과한다. C 가 키를 일부러 `dashboardX` 로 바꿔도 통과했다고 기록했고[WORKLOG], 코드상 모르는 키를 거부하지 않는다[확인: `route/routetest/isolation.go:151-157` 은 모든 키를 실행만 함] → **D4**.
- 도메인 시험: 3자 모두 `internal/api/taskboard_test.go` 를 만들었다. model 시험은 A·B 가 `internal/model/taskboard_test.go` 한 파일, C 가 `projects_test.go`·`tasks_test.go`·`comments_test.go` 다. add-table.md 마지막 절은 `internal/model/<table>_test.go` 를 지시하므로 C 만 문서를 따랐다 → C11.
- 시험 함수: A 13, B 9, C 19(새 도메인 시험 기준). 3자 모두 409·지연 수·커서·CASCADE·검증 400 을 다뤘다. A 만 "KST 날짜 경계" 시험을 따로 두었다(H).

### ⑧ WORKLOG 의 추측·막힘 공통점 [WORKLOG + 확인]
| 막힌 곳·추측 | A | B | C | 관련 |
|---|---|---|---|---|
| date 컬럼에 `::timestamptz` 를 권하는 check 메시지 | ● | ● | ● | D1 |
| sqlc 가 `sqlc.arg(today)` 를 `*clock.Date` 로 만듦 → `::date` | (조용히 해결) | ● | ● | D2 |
| Task 응답 타입을 두 패키지에 복제(공유 방법 없음) | ● | ● | ● | D3 |
| `/projects/{id}/tasks` + `/tasks/{id}` 배치 추측 | ● | ● | ● | D3 |
| via 와 복합 FK 중 고르기(문서가 둘 다 허용) | ● | ● | ● | 결과는 같음(아래) |
| CHECK 제약 쓸지 | 안 씀(500 문구) | 안 씀(불명) | 씀 | C7 |
| PUT 생략 필드 의미 | 추측 | 추측 | 추측 | C2 |
| 상태 전이 409 | 추측 | 추측 | 추측 | R(결과 같음) |
| "오늘" = 표시 시간대, 당일 마감은 지연 아님 | 추측 | 추측 | 추측 | R(결과 같음) |
| report_ ↔ model 연결 규칙 없음 | — | — | ● | C4 |
| narg OR 필터가 허용되는지 불명 | — | ● | — | C6 |
| `oneof` 인자 문법 예시 없음 | — | — | ● | D7 |
| Owned 의 모르는 키 무시 | — | — | ● | D4 |
| 시험 시계 Advance → 세션 만료 401 | ● | — | — | D5 |
| tx 헬퍼 금지(check 메시지로 해결) | — | ● | — | 메시지가 제 역할을 함 |
| gofmt 가 베이스라인 import 순서를 지적 | ● | — | — | D9 |
| `Spec.Name` 변경 | 안 함 | 안 함 | 함(코어 README) | D6 |
| CLAUDE.md 의 없는 `engines/`·sample 제목, docs/README 가 읽기 금지 문서를 가리킴 | ● | — | ● | D10 |

**공통점**: (1) 3자가 모두 같은 지점에서 막혔다. 샘플에 없는 date 컬럼과 두 폴더에 걸친 자원이다. (2) 문서가 "둘 다 허용"하는 곳(via vs 복합 FK)에서는 3자가 같은 쪽을 골랐다. 같은 이유(대시보드를 JOIN 없이 셈)였고 수렴했지만 규칙이 정한 것은 아니다. (3) 문서가 아무 말도 하지 않는 곳(선택 텍스트의 NULL 여부, PUT 생략 의미, 어휘, 집계 모양)에서는 거의 매번 갈렸다.

---

## 4. 차이 목록과 분류

| # | 차이 | A / B / C | 분류 | 중요도 |
|---|---|---|---|---|
| C1 | 선택 텍스트의 표현(DB NULL 여부, 응답 `string` vs `*string`, model 인자 `string` vs `*string`) | NOT NULL `""` / NULL / NULL | C | High |
| C2 | PUT 에서 생략한 선택 필드의 의미 | 내용 `""`, 우선순위→기본값 / 내용 null, **우선순위 유지** / 내용 null, 우선순위→기본값 | C | High |
| C3 | 자유 텍스트 입력 상한(`max`)이 없어도 통과 | 없음 / 5000·10000 / 10000 | C | Medium |
| C4 | 집계(대시보드) 패턴: 쿼리 수·이름·model 메서드·반환형·Tx·응답 모양 | 2쿼리·`Dashboard`·중첩 / 2쿼리·`Dashboard`·평면 / 1쿼리·`Count`·sqlc Row·평면 | C | High |
| C5 | 상태 전이 구현(조건부 UPDATE vs 읽고 검사 후 무조건 UPDATE) | 조건부(파라미터) / **읽고 검사** / 조건부(리터럴) | C | High |
| C6 | 선택 필터 쿼리 모양 | narg OR / 별도 쿼리 / narg OR | C | Medium |
| C7 | 열거형 text 열의 CHECK 제약 | 없음 / 없음 / 있음 | C | Medium |
| C8 | 도메인 어휘(내용·보통의 영어 이름) | body·normal / description·normal / content·medium | C | High |
| C9 | model 입력 모양(입력 구조체 vs 위치 인자) | 구조체 / 위치 인자 / 구조체 | C | Medium |
| C10 | 마이그레이션 파일 단위·제약 이름 | 표별·이름 / 한 파일·무명 / 표별·이름 | C | Low |
| C11 | model 시험 파일 배치 | 묶음 / 묶음 / 표별(문서대로) | C | Low |
| C12 | 409 등 기본 밖 에러가 OpenAPI 에 없음(3자 공통, 갈림 아님) | 누락 / 누락 / 누락 | C(코어 기능 부재) | Medium |
| C13 | "오늘(표시 시간대 날짜)" 계산식 | StartOfDay 경유 / In+Format / In+Format | C | Low |
| C14 | 필터 열 인덱스 | status 인덱스 / 있음 / 없음 | C | Low |
| D1 | query-convention 캐스트 힌트가 열 타입과 무관하게 `sqlc.arg(now)::timestamptz` | 3자 모두 막힘 | D | High |
| D2 | NULL 허용 열과 비교하는 파라미터를 sqlc 가 포인터로 만든다는 안내 없음 | B·C 막힘 | D | Medium |
| D3 | 두 자원 폴더가 같은 응답 타입을 쓰는 법·2단계 중첩 경로 배치 규칙 없음 | 3자 모두 복제 | D | Medium |
| D4 | `Suite.Owned` 의 모르는 키를 조용히 무시 | C 발견 | D | Medium |
| D5 | `clock.Fake.Advance` 로 세션이 만료돼 401 이 난다는 설명 없음 | A 막힘 | D | Low |
| D6 | `Spec.Name` 변경 안내가 코어 README 에만 있음(프로젝트 CLAUDE.md 에 없음) → OpenAPI title 2:1 | A·B 미변경 | D | Medium |
| D7 | `validate:"oneof=…"` 문법 예시 없음 | C 추측 | D | Low |
| D8 | (C4로 합침) report_ 파일 ↔ model 연결 규칙 없음 | C | — | — |
| D9 | 모듈 경로를 바꾸면 import 정렬이 gofmt 와 어긋나는데 check·문서가 gofmt 를 말하지 않음 | A 만 gofmt 적용 | D | Low |
| D10 | 프로젝트 CLAUDE.md 가 없는 `engines/matrix.sh` 를 안내, 제목이 sample, docs/README 가 읽지 말 문서를 가리킴 | A·C 지적 | D | Low |
| R1 | 상태 전이 허용(start 는 todo 에서만, complete 는 done 제외, 위반 409, 재오픈 없음) | 3자 같음 | R | — |
| R2 | "지연" = 마감일 < 표시 시간대 오늘, done 제외 | 3자 같음 | R | — |
| R3 | start·complete 응답 200 + 작업 | 3자 같음 | R | — |
| R4 | 설명 상한 값(5000 vs 10000) | 값 차이 | R | — |
| H1 | `required,min=1` 중복(A) → OpenAPI `minLength=1` 차이 | A | H | — |
| H2 | 댓글 커서 기본값을 명시(B `if !ok {after = 0}`) | B | H | — |
| H3 | 주석 양·변수 이름·`ORDER BY id` vs `id ASC`·import 순서 | — | H | — |
| H4 | 도메인 시험의 함수 구성·이름·`Bodies` 예시 본문 | — | H | — |
| H5 | 우선순위 상수를 얼마나 내보내는지 | — | H | — |

C 14개(그중 갈림이 아닌 공통 결함 1개: C12), D 9개(D8 은 C4에 합침), R 4개, H 5개.

---

## 5. C·D 항목 상세

### C 항목 (코어·문서가 닫아야 함)

**C1. 선택 텍스트 입력의 표현 — High**
- 증거: `exp-a/internal/db/migrations/0003_projects.up.sql:5`(`description text NOT NULL`), `exp-a/.../0004_tasks.up.sql:6`(`body text NOT NULL`), `exp-a/internal/api/me/projects/create.go:12`(`*string` → handler 에서 `""` 로 변환), `exp-b/.../0003_taskboard.up.sql:5,17`(NULL 허용), `exp-c/.../0004_tasks.up.sql:8`(NULL 허용), model `Projects.Create(..., description string)`(A) vs `*string`(B·C).
- 근본 원인: CLAUDE.md:37 "선택 입력은 포인터로만"은 **요청 필드**만 정한다. 저장과 응답이 NULL 이어야 하는지 `""` 여야 하는지는 정하지 않는다. 샘플 memos.body 는 비포인터에 NOT NULL 이어서, A 는 샘플을 따랐고 B·C 는 포인터를 끝까지 흘렸다.
- 권고: add-table.md 와 CLAUDE.md 에 한 줄 규칙을 둔다. 예: "선택 텍스트는 NULL 허용 열 + `sqlc.narg` + 응답 `*string`(null), 빈 문자열과 '없음'을 구분하지 않는 필드는 만들지 않는다." 또는 그 반대 하나를 고른다. 어느 쪽이든 **하나**여야 한다. 샘플 memos.body 를 그 규칙에 맞게 바꾸는 것이 가장 강하다(AI 는 샘플을 베낀다). 검사기 보강안: `check` 가 요청의 `*string` 필드가 NOT NULL 열로 가는 경우를 경고(비용 큼, 선택).
- 비용: 문서 2줄 + 샘플 1열 변경(작음). 중요도 High: 클라이언트 계약(null vs "")이 프로젝트마다 달라진다.

**C2. PUT 의 생략 필드 의미 — High**
- 증거: `exp-a/internal/api/me/tasks/update.go`(주석 "body 생략 = 빈 내용, priority 생략 = 보통"), `exp-b/internal/model/tasks.go:100-112`(priority nil 이면 `cur.Priority` 유지, 그래서 Update 가 Get 을 먼저 함), `exp-c/internal/api/me/tasks/update.go`(생략 시 null, priority medium).
- 근본 원인: "PUT = 전체 교체"는 3자가 같게 추측했지만 문서에 없다. 기본값이 있는 필드(priority)의 생략 의미가 정해지지 않았다.
- 권고: naming.md("me 라우트의 입력 규칙")에 "PUT 은 전체 교체다. 생략한 선택 필드는 생성 때와 같은 기본값(없으면 null)이 된다. 부분 수정이 필요하면 PATCH 를 쓰지 않고 동사 라우트로 한다" 같은 한 문장을 둔다. 그러면 B 의 "유지" 변형과 그 때문에 생긴 추가 Get 이 사라진다.
- 비용: 문서 1~2줄. High: 같은 요청이 프로젝트마다 다른 결과를 낸다.

**C3. 자유 텍스트 상한 미강제 — Medium**
- 증거: `exp-a/internal/api/me/projects/tasks_create.go:14`(`Body *string json:"body"` 에 validate 없음), `exp-a/.../projects/create.go:12`. B 는 `max=5000/10000`, C 는 `max=10000`.
- 근본 원인: 상한은 샘플 예시(`max=10000`)로만 전달된다. 규칙과 검사가 없다(A 가 check·시험을 통과함). 전체 본문 상한(APP_MAX_BODY_BYTES)이 있어 위험은 제한적이지만, 원칙 ①(보안)과 ④(일관성) 모두에 걸린다.
- 권고: `check` naming/registration 에 "요청 구조체의 `string`·`*string` JSON 필드는 `max=` 또는 `len=`·`oneof=`·`date` 같은 닫힌 형식 중 하나가 필요" 규칙을 둔다. 메시지 예: "`Body`: 상한 없는 문자열 — `validate:\"max=10000\"`(긴 글 기본) 또는 형식 태그". 기본값 "긴 글 10000 / 짧은 이름 100~200" 을 문서에 표로 둔다.
- 비용: 검사기 규칙 1개(중간). Medium.

**C4. 집계·대시보드 패턴 — High**
- 증거: 쿼리 `exp-a/internal/db/queries/tasks.sql:31,36`·`exp-b/…:36,39`(2쿼리) vs `exp-c/…:32`(1쿼리 CASE). model `exp-a/internal/model/tasks.go:186 Dashboard`·`exp-b/…:178 Dashboard`(model 구조체, TxWith RR) vs `exp-c/…:180 Count`(sqlc Row, Read). 응답 `exp-a/internal/api/me/dashboard/types.go:4-13`(중첩 `counts`) vs B·C 평면. C WORKLOG: "report_ 파일과 model 의 연결 규칙이 문서에 없음".
- 근본 원인: 문서에 CRUD 의 "정답 한 벌"은 있지만 **읽기 전용 집계 자원**의 한 벌이 없다. naming.md 는 `report_<용도>.sql` 이 존재한다고만 말한다. 그 쿼리 이름, 그것을 부르는 model 타입·메서드 이름, 반환형(sqlc Row 를 그대로 vs model 구조체), api 폴더 이름이 정해지지 않았다. 3자 모두 report_ 를 쓰지 않았다.
- 권고: naming.md 에 "집계 자원의 정답 한 벌" 표를 더한다. 예: 쿼리 `queries/report_<용도>.sql` 의 `Report<용도>` 또는 `<Table>Count…`, model `internal/model/report_<용도>.go` 의 `Reports.<용도>(ctx, userID)`, 반환은 sqlc Row 그대로(매핑은 api types.go), 집계는 **한 문장**(`count(CASE WHEN … THEN 1 END)` 허용 예 포함)이라 `db.Read`, 응답은 평면 필드. 실제 예 하나(add-endpoint.md)도 둔다. table-chain 이 report_ 파일에 대응하는 model 파일을 요구하게 하면 검사기로도 닫힌다.
- 비용: 문서 1절 + 예시 + (선택) table-chain 확장(중간). High: 대시보드·통계는 거의 모든 프로젝트에 있다.

**C5. 상태 전이 구현 — High**
- 증거: `exp-a/internal/model/tasks.go:133-180`(조건부 UPDATE `AND status = from_status` → 0행이면 Get 으로 404/409 구분), `exp-c/internal/model/tasks.go:137-178`(같은 방식, 상태는 SQL 리터럴), `exp-b/internal/model/tasks.go:128-170` + `exp-b/internal/db/queries/tasks.sql:28-34`(Tx 안에서 Get → Go 로 검사 → **조건 없는** UPDATE).
- 근본 원인: 샘플 `MemosArchive`(`AND deleted_at IS NULL` 조건부 UPDATE)가 유일한 선례다. "상태 전이 = 조건부 UPDATE + 0행 판별"이 규칙으로 적혀 있지 않다.
- 위험[코드 확인, 실행 안 함]: B 는 기본 격리(READ COMMITTED, `dbx/dbx.go:8`)에서 읽고 검사한 다음 조건 없이 쓴다. 그래서 동시에 들어온 complete 두 건이 모두 200 이 되고 `completed_at` 이 덮어써질 수 있다. A·C 에서는 둘 중 하나가 409 다.
- 권고: add-endpoint.md 에 "상태 전이(동사 라우트)의 정답 한 벌"을 둔다. 쿼리는 `UPDATE … WHERE id AND user_id AND status = '<from>'`(상태 값은 SQL 리터럴, model 상수와 같은 목록), `:execrows`. model 은 `Tx` 안에서 0행이면 `Get`(NotFound 전파) 후 `errs.Conflict`, 응답은 200 + 갱신된 객체. 검사기 보강(선택): 동사 이름 UPDATE 쿼리(`Tasks<동사>`)가 WHERE 에 소유 조건 외의 상태 조건을 갖지 않으면 경고.
- 비용: 문서 1절(작음), 검사기는 선택. High: 거의 모든 업무 앱에 상태 기계가 있고, 갈린 변형 하나는 안전하지 않다.

**C6. 선택 필터 쿼리 — Medium**
- 증거: `exp-a/…/tasks.sql:12`·`exp-c/…/tasks.sql:12`(narg OR) vs `exp-b/…/tasks.sql:15`(`TasksListByStatus`) + `exp-b/internal/model/tasks.go`(List 가 분기).
- 근본 원인: README 는 "쿼리 파일은 허용 목록"이라고 하는데, `sqlc.narg(x)::type IS NULL OR …` 가 그 목록에 드는지 문서 예가 없다. B 는 위반을 두려워해 쿼리를 늘렸다. 소유 조건 OR 금지와 필터 OR 허용의 경계도 적혀 있지 않다.
- 권고: add-table.md 쿼리 템플릿에 "선택 필터는 `AND (sqlc.narg(f)::T IS NULL OR f = sqlc.narg(f)::T)` 한 모양, 필터마다 쿼리를 늘리지 않는다"를 예와 함께 둔다(소유 조건은 최상위 AND 라 영향 없음을 한 줄로).
- 비용: 문서 2~3줄. Medium.

**C7. 열거형 열과 CHECK 제약 — Medium**
- 증거: `exp-c/internal/db/migrations/0004_tasks.up.sql`(`tasks_priority_check`·`tasks_status_check`), A·B 에는 없음. A WORKLOG: "CHECK 위반은 500 이라는 README 문구 때문"(`malgngo-core/README.md:119`).
- 근본 원인: README 의 에러 설명("CHECK 위반은 500")이 사실상 CHECK 를 쓰지 말라는 신호로 읽혔다. 열거형 값을 어디서 닫는지(DB CHECK / validate oneof / model 상수) 규칙이 없다.
- 권고: add-table.md 에 "열거형 = `text` + 이름 붙은 CHECK(`<표>_<열>_check`) + 요청 `validate:\"oneof=…\"` + model 상수. CHECK 는 입력 검증을 대신하지 않는 마지막 방어라 500 이 정상" 한 줄을 둔다. 검사기: `validate:"oneof"` 값 목록과 마이그레이션의 CHECK IN 목록이 다르면 위반(선택, 비용 중간).
- 비용: 문서 1줄(작음). Medium.

**C8. 도메인 어휘(영어 이름·값) — High**
- 증거: 작업 내용 `body`(A, `exp-a/internal/api/me/projects/tasks_create.go:14`) / `description`(B, `exp-b/…:13`) / `content`(C, `exp-c/…:15`). 우선순위 "보통" `normal`(A·B) / `medium`(C).
- 근본 원인: spec 은 한국어("내용", "보통")로 쓰였고 코어에 공통 어휘 사전이 없다. A 는 샘플의 `body` 를 따랐고, B 는 프로젝트의 `description` 에 맞췄고, C 는 직역(content)했다. 요구사항 해석(R)처럼 보이지만, **같은 개념에 이름이 셋**이라는 것은 원칙 ④가 직접 다루는 대상이다. 회사 안 여러 프로젝트가 같은 개념을 같은 필드 이름으로 내놓아야 클라이언트·문서·AI 가 재사용할 수 있다.
- 권고: 코어 docs 에 `glossary.md`(공통 필드 어휘표)를 둔다. 예: 제목 `title`, 본문·내용 `body`, 설명 `description`(짧은 요약), 마감일 `due_date`, 완료 시각 `completed_at`, 상태 `status`, 우선순위 `priority` = `low|normal|high`, 상태 기본 `todo|in_progress|done`. CLAUDE.md 에 "요구사항의 한국어 개념은 glossary 의 영어 이름을 쓴다, 없으면 glossary 에 추가 제안" 한 줄을 둔다. 검사기는 불필요(사전이 닫음).
- 비용: 문서 1개(20~40줄). High: 3자가 모두 서로 다른 계약을 냈다.

**C9. model 입력 모양 — Medium**
- 증거: `exp-a/internal/model/tasks.go:54`·`exp-c/…:55`(`in TaskInput`) vs `exp-b/…:37`(위치 인자 4개).
- 근본 원인: naming.md:11 은 `(ctx, 소유자 id, 입력...)` 만 정한다. 입력 구조체로 묶는 기준(인자 개수, 선택 필드 유무)이 없다.
- 권고: naming.md 에 "입력이 3개 이상이거나 선택 필드가 있으면 `<Table단수>Input` 구조체(필드는 요청과 같은 포인터 규칙), 그 외는 위치 인자" 같은 기준 하나를 둔다. 검사기는 model 공개 메서드의 인자 수 상한(예: ctx·userID·id 다음 3개 초과면 위반)으로 간단히 강제할 수 있다.
- 비용: 문서 1줄 + (선택) 검사 1개. Medium.

**C10. 마이그레이션 파일 단위·제약 이름 — Low**
- 증거: B `0003_taskboard.up.sql` 한 파일에 테이블 3개 + 무명 제약. A·C 는 테이블당 파일 + 이름 붙은 제약.
- 근본 원인: add-table.md:9 가 `NNNN_tags.up.sql` 을 보여 주지만 "테이블당 한 파일"이라고 말하지 않고 검사도 없다. 제약 이름 규칙도 없다.
- 권고: `check` migration 에 "새 파일의 CREATE TABLE 은 1개, 파일 이름 = `NNNN_<table>.up.sql`"(또는 허용으로 명시), "UNIQUE·FK·CHECK 는 `CONSTRAINT <표>_<…>_{key,fk,check}` 이름 필수"를 둔다. 제약 이름은 MySQL·SQLite 와 오류 메시지의 일관성에도 이롭다[추측].
- 비용: 검사 1~2개(작음). Low.

**C11. model 시험 파일 배치 — Low**
- 증거: A·B `internal/model/taskboard_test.go`, C `projects_test.go`·`tasks_test.go`·`comments_test.go`(add-table.md 마지막 절과 일치).
- 권고: table-chain 이 `internal/model/<table>_test.go` 의 존재를 요구하게 한다(메시지 "… 12단계"). 그러면 문서 규칙이 검사로 닫힌다.
- 비용: 검사 1개(작음). Low.

**C12. 기본 밖 에러 응답이 OpenAPI 에 없음 — Medium(3자 공통 결함)**
- 증거: 3자 openapi.json 의 `POST /tasks/{id}/start`·`/complete` 응답이 `200,400,401,404,500` 뿐이다. 409 가 없다[확인]. route 옵션은 `MaxBody`·`Status` 뿐이다(`malgngo-core/route/route.go:28-31`).
- 근본 원인: 코어가 핸들러가 낼 수 있는 errs 종류를 선언받는 수단이 없다. 갈림은 아니지만 계약이 실제 동작보다 좁다. 다음 개발자가 409 대신 400 이나 422 로 "보이게" 만드는 변형을 낳을 수 있다[추측].
- 권고: `route.Errors(errs.Conflict, …)` 옵션(타입으로 닫음)을 두어 OpenAPI 에 반영하고, 표준 묶음이 "model 이 Conflict 를 돌려줄 수 있는 라우트"를 알 수는 없으니 문서 규칙 + 상태 전이 정답 한 벌(C5)에 옵션 사용을 넣는다.
- 비용: 코어 API 추가(중간). Medium.

**C13. "오늘" 계산 — Low**
- 증거: `exp-a/internal/model/tasks.go`(StartOfDay → In → Format) vs B·C(In → Format(time.DateOnly)). C 는 "clock.Date go doc 의 문구 그대로"라고 적었다.
- 권고: `clock.Today(c Clock) clock.Date`(표시 시간대 기준) 헬퍼 1개. 세 가지 표기가 한 줄로 닫힌다.
- 비용: 코어 함수 1개(아주 작음). Low.

**C14. 필터 열 인덱스 — Low**
- 증거: A·B `tasks_status_idx (user_id, status)`, C 없음.
- 권고: add-table.md 에 "인덱스는 목록 정렬 키 `(소유 컬럼, [부모 id,] id DESC)` 만 기본, 필터·집계용은 측정 후" 같은 기본값 한 줄.
- 비용: 문서 1줄. Low.

### D 항목 (문서·메시지 결함)

**D1. 캐스트 힌트가 timestamptz 로 고정 — High**
- 증거: `malgngo-core/check/internal/checks/convention.go:58-61`. 조건은 `isTimeType(...)` 이라 date 도 걸리는데, 힌트는 `castHint(engine)`(`:97-105`)이며 열 타입·파라미터 이름과 무관하게 `sqlc.arg(now)::timestamptz` 를 돌려준다. 문서 `docs/add-table.md:108` 와 CLAUDE.md:31 도 "시각 파라미터 … `sqlc.arg(now)::timestamptz`" 만 보여 준다.
- 세 구현: 3자 모두 이 메시지에 걸렸다. 모두 `sqlc.narg(due_date)::date` 로 고쳤다. B 는 두 번 시도했다(`sqlc.arg(...)::date` 가 비포인터를 만들어 narg 로 다시 고침).
- 권고: castHint 에 열 타입과 실제 파라미터 이름을 넘긴다. date 면 `sqlc.narg(<param>)::date`, timestamptz 면 `sqlc.narg(<param>)::timestamptz`(값이 항상 있으면 `sqlc.arg`). 메시지에 "NULL 을 넣을 수 있는 입력이면 narg" 를 붙이고, 문서 두 곳에 date 예를 하나 더한다. 같은 수정을 SQLite·MySQL 힌트에도 적용한다(`CAST(… AS date)`).
- 비용: 검사기 함수 1개 + golden 갱신(작음). High: 3/3 이 걸린 유일한 실패다.

**D2. 비교 파라미터의 nullable 추론 — Medium**
- 증거: B·C WORKLOG("sqlc 가 `sqlc.arg(today)` 를 `*clock.Date` 로 만듦"). 3자 최종 쿼리 모두 `due_date < sqlc.arg(today)::date`.
- 권고: add-table.md 쿼리 규약에 "NULL 허용 열과 비교하는 파라미터는 sqlc 가 포인터로 만든다. 값이 항상 있으면 `::<타입>` 캐스트로 비포인터로" 한 줄을 둔다. 검사기가 "비교 파라미터가 포인터로 생성됨"을 경고하면 더 좋다(선택).
- 비용: 문서 1줄. Medium.

**D3. 자원 두 폴더가 응답 타입을 공유하는 법, 2단계 중첩 배치 — Medium**
- 증거: 3자 모두 `internal/api/me/projects/types.go` 와 `internal/api/me/tasks/types.go` 에 같은 `Task`·`toTask` 를 복제했다(줄 일치 0.89~0.95, 차이는 주석). B·C WORKLOG 가 "공유 방법이 없다", C 가 "두 단계 중첩 이름 규칙 없음"을 지적했다.
- 평가: 이번에는 **3자가 같은 해법으로 수렴했다**. 일관성 문제는 아니지만 복제된 두 정의가 나중에 어긋날 위험(원칙 ③)과, 다음 AI 가 다른 해법(`/projects/{id}/tasks/{task_id}` 중첩, 공유 패키지 신설)을 고를 여지가 남아 있다.
- 권고: naming.md "하위 자원의 정답 한 벌"에 "하위 자원이 자기 한 건 동작을 가지면 생성·목록은 부모 폴더(`<sub>_create/list.go`), 한 건 동작은 자기 폴더(`/<sub>/{id}`), 손자 자원은 자기 폴더의 하위 자원. 응답 타입은 두 폴더에 같은 이름으로 복제하고 `check` 가 두 정의의 필드 일치를 검사한다"(또는 `internal/api/types` 공유 패키지 허용) 중 하나를 확정해 적는다. 지금 수렴한 모양(복제)을 정답으로 하고 검사기로 일치를 강제하는 쪽이 비용이 가장 작다.
- 비용: 문서 1절 + (선택) 검사 1개. Medium.

**D4. 모르는 픽스처 키가 조용히 무시됨 — Medium**
- 증거: `malgngo-core/route/routetest/isolation.go:151-157`(모든 Owned 키를 실행만 함), C 의 `dashboardX` 실험[WORKLOG].
- 권고: `routetest.Run` 이 라우트 표의 자원 이름 집합에 없는 Owned 키를 실패로 처리한다("Suite.Owned[\"dashboardX\"]: 이런 자원 없음 — 자원: dashboard, memos, …"). `Bodies` 의 모르는 키도 같게 처리한다. 경로 변수 없는 자원(dashboard)에 픽스처가 필요한지 문서에 한 줄 적는다(A·B 는 없이 통과, C 는 둠).
- 비용: 시험 도우미 수정(작음). Medium.

**D5. 시험 시계 진행과 세션 만료 — Low**
- 증거: A WORKLOG(`clock.Fake.Advance` 2시간 → 401). `docs/TESTING.md:55` 에 apptest 의 시계 옵션은 있지만 세션 TTL 과의 관계는 없다[확인: grep 결과 없음].
- 권고: TESTING.md 에 "Advance 가 세션 유휴 만료를 넘기면 401 — 날짜 경계 시험은 `WithClock` 으로 시작 시각을 고정"을 추가하거나, 401 응답 메시지에 "시험 시계가 세션 만료를 넘음" 힌트를 둔다.
- 비용: 문서 1줄. Low.

**D6. `Spec.Name` 변경 — Medium**
- 증거: `malgngo-core/README.md:9`("모듈 경로·`Spec.Name` 만 바꾼다"), C 만 `internal/api/spec.go` 변경, A·B openapi.json `info.title = "malgngo-sample"`. 프로젝트 CLAUDE.md 제목도 sample 이다(C 지적).
- 권고: `check` 에 "Spec.Name 이 `malgngo-sample` 이면 위반 — cmd/<이름> 과 같게" 1개를 둔다. 복사 절차를 README 가 아니라 프로젝트 CLAUDE.md 첫 줄에도 둔다.
- 비용: 검사 1개(아주 작음). Medium(공개 계약 문서 제목이 2:1 로 갈림).

**D7. `oneof` 문법 예시 — Low**
- 증거: C WORKLOG. 3자 결과는 같은 문법(공백 구분)이었다.
- 권고: CLAUDE.md 의 검증 태그 목록에 `oneof=a b c` 예 1개(C7 의 열거형 규칙과 함께).
- 비용: 문서 1줄. Low.

**D9. gofmt 와 import 순서 — Low**
- 증거: 복사본 베이스라인(`c181ece:internal/model/model.go`)은 `gofmt -l` 에 걸린다. 모듈 경로를 `example.com/taskboard` 로 바꾸면서 정렬 순서가 바뀌었기 때문이다. sample 원본은 `gofmt -l` 0건이다. A 만 고친 파일에 gofmt 를 적용해 import 순서 변경이 diff 노이즈로 생겼다. B·C 의 새 파일은 gofmt 대상이다[확인: `gofmt -l` A 15·B 42·C 40 파일].
- 권고: `check` 에 gofmt 검사를 넣거나(가장 확실), 복사 절차에 "모듈 경로 변경 후 `gofmt -w ./internal ./cmd`"를 넣는다.
- 비용: 작음. Low(의미 차이 없음, 줄 일치율만 낮춤).

**D10. 프로젝트 CLAUDE.md·docs/README 의 낡은 안내 — Low**
- 증거: A·C WORKLOG(없는 `engines/matrix.sh`, sample 제목, 읽지 말 문서 링크).
- 권고: sample 의 CLAUDE.md 를 복사 대상 기준으로 정리한다(엔진 행렬은 코어 쪽 안내로).
- 비용: 문서 몇 줄. Low.

---

## 6. 무엇이 일관성을 만들었나(잘 작동한 것)

- **"정답 한 벌" 표와 검사기 메시지가 있는 곳은 100% 수렴했다.** 파일 이름, 핸들러 생성자, 요청 타입 이름, 쿼리 표준 5동사, 하위 자원 파일, 객체 ID 경로 변수, `row_limit`, 삽입 후 Get, Tx 선택이 그렇다. B 의 tx 헬퍼 위반은 check 메시지만 보고 바로 고쳤다.
- **소유 구조**는 문서가 두 길(via / 복합 FK)을 허용했는데도 3자가 같은 쪽을 골랐다. 다만 이유가 "대시보드 JOIN 회피"라는 이 요구사항의 사정이었으므로, 다른 요구사항에서도 수렴한다는 보장은 없다[추측]. 동결 전에 "사용자 데이터를 사용자 전체로 집계하는 표는 소유 컬럼 + 복합 FK, 그 외는 via" 같은 고르는 기준을 한 줄 두면 안전하다(C 목록에는 넣지 않았다. 이번에는 갈리지 않았기 때문).
- 갈림은 **샘플에 선례가 없는 패턴**(date 열, 집계, 상태 전이, 선택 필터, 기본값 있는 선택 입력, 열거형)에 몰렸다. 샘플을 늘리거나 "정답 한 벌" 표를 더하는 것이 가장 효과가 큰 수단이다.

---

## 7. 동결 판정

**① 일관성 수준**: 구조·이름·라우트·소유·트랜잭션 층은 **높음**이다(라우트 100%, 비시험 공개 식별자 3자 Jaccard 0.86, api 핸들러 줄 일치 0.91~0.95, 쿼리 이름 0.80~0.95). 데이터 계약 층은 **중간 이하**다. 3자의 요청·응답 본문이 서로 호환되지 않는다(작업 내용 필드 3종, 우선순위 값 2종, 대시보드 모양 2종, null 정책 2종, PUT 의미 3종). 원칙 ④의 목표("서로 다른 AI 가 개발해도 일관된 코드")에는 **골격까지는 도달했고 계약까지는 아직 도달하지 못했다**.

**② 동결 전에 닫을 것(우선순위순)**. 대부분 문서·샘플 변경이라 비용이 작다.
1. **D1** 캐스트 힌트를 열 타입·파라미터 이름에 맞춤(3/3 실패의 원인, 검사기 함수 1개).
2. **C8** 공통 어휘표 `glossary.md`(필드 이름·열거 값). 계약 불일치의 가장 큰 원인이다.
3. **C1 + C2** 선택 텍스트의 NULL·응답 표현과 PUT 생략 의미를 하나로 정하고, 샘플 memos 를 그에 맞춤.
4. **C4** 집계 자원의 정답 한 벌(report_ 쿼리·model·반환형·Read·평면 응답).
5. **C5** 상태 전이의 정답 한 벌(조건부 UPDATE + 0행 → Get → Conflict). 갈린 변형 하나가 안전하지 않으므로 우선한다.
6. **C3** 상한 없는 문자열 입력을 check 가 거부(원칙 ①과 ④를 함께 닫음).
7. **D4** Owned·Bodies 의 모르는 키를 실패로 처리.
8. **C6·C7·C9·D2·D3·D6**: 각각 문서 1~3줄 또는 작은 검사로 닫힌다. 묶어서 한 번에 처리한다.

**③ 동결 뒤로 미뤄도 되는 것**: C10(마이그레이션 단위·제약 이름), C11(model 시험 배치 검사), C12(`route.Errors` 로 409 를 OpenAPI 에 반영, 코어 API 추가라 동결 뒤 하위 호환 추가로 가능), C13(`clock.Today`), C14(인덱스 기본값), D5·D7·D9·D10(문서 보완), H 전부.

**판정: 지금은 동결하지 않는다.** ②의 1~5번은 문서·샘플·검사기 함수 1개 수준이라 한 라운드로 닫을 수 있다. 닫은 뒤 **같은 spec 으로 개발자 3명을 다시 돌려** 본문 스키마(openapi 리프 일치율)가 0.89~0.96 에서 0.98 이상으로 오르는지 확인하고 동결할 것을 권한다. 가능하면 다른 계열 모델도 1명 넣는다. 그 재실험이 이번 분석의 C·D 권고가 실제로 갈림을 닫는지를 검증하는 유일한 방법이다.

---

## 부록 원자료 1: 정량 계산 출력(그대로)

명령: 임시 폴더의 `quant.py`(본문 §2 에 계산 방법 기술) 를 `python3 -I quant.py` 로 실행. 입력은 각 저장소의 `git diff --numstat <첫 커밋> HEAD`, 작업 트리 파일, 커밋된 openapi.json.

```
## 1. 파일 수·줄 수 (첫 커밋 대비 diff, numstat 추가줄)
A: 변경파일 43 (손작성 37, 생성 5, WORKLOG 1) / 손작성 추가줄 1514 / 생성 추가줄 2091
   손작성 중 시험 파일 3개 493줄, 비시험 1021줄
B: 변경파일 41 (손작성 35, 생성 5, WORKLOG 1) / 손작성 추가줄 1311 / 생성 추가줄 2112
   손작성 중 시험 파일 3개 331줄, 비시험 980줄
C: 변경파일 46 (손작성 40, 생성 5, WORKLOG 1) / 손작성 추가줄 1696 / 생성 추가줄 2050
   손작성 중 시험 파일 5개 686줄, 비시험 1010줄

## 2. 변경 파일 집합 일치 (WORKLOG 제외)
A-B: Jaccard 39/43 = 0.907; A만 ['internal/db/migrations/0003_projects.up.sql', 'internal/db/migrations/0004_tasks.up.sql', 'internal/db/migrations/0005_comments.up.sql']; B만 ['internal/db/migrations/0003_taskboard.up.sql']
A-C: Jaccard 41/46 = 0.891; A만 ['internal/model/taskboard_test.go']; C만 ['internal/api/spec.go', 'internal/model/comments_test.go', 'internal/model/projects_test.go', 'internal/model/tasks_test.go']
B-C: Jaccard 38/47 = 0.809; B만 ['internal/db/migrations/0003_taskboard.up.sql', 'internal/model/taskboard_test.go']; C만 ['internal/api/spec.go', 'internal/db/migrations/0003_projects.up.sql', 'internal/db/migrations/0004_tasks.up.sql', 'internal/db/migrations/0005_comments.up.sql', 'internal/model/comments_test.go', 'internal/model/projects_test.go', 'internal/model/tasks_test.go']
3자 공통 38/47 = 0.809

## 3. 같은 이름 손작성 파일의 정규화 줄 일치율 (공백 정규화·주석·빈 줄 제외, 줄 multiset Dice)
  internal/api/api_test.go                      AB 0.94  AC 0.94  BC 0.92
  internal/api/me/dashboard/get.go              AB 0.88  AC 0.88  BC 0.88
  internal/api/me/dashboard/routes.go           AB 1.00  AC 1.00  BC 1.00
  internal/api/me/dashboard/types.go            AB 0.82  AC 0.76  BC 0.78
  internal/api/me/projects/create.go            AB 0.76  AC 0.76  BC 0.95
  internal/api/me/projects/delete.go            AB 1.00  AC 1.00  BC 1.00
  internal/api/me/projects/get.go               AB 1.00  AC 1.00  BC 1.00
  internal/api/me/projects/list.go              AB 1.00  AC 1.00  BC 1.00
  internal/api/me/projects/routes.go            AB 1.00  AC 1.00  BC 1.00
  internal/api/me/projects/tasks_create.go      AB 0.73  AC 0.69  BC 0.72
  internal/api/me/projects/tasks_list.go        AB 1.00  AC 1.00  BC 1.00
  internal/api/me/projects/types.go             AB 0.89  AC 0.89  BC 0.95
  internal/api/me/projects/update.go            AB 0.77  AC 0.77  BC 0.95
  internal/api/me/tasks/comments_create.go      AB 0.95  AC 0.95  BC 1.00
  internal/api/me/tasks/comments_delete.go      AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/comments_list.go        AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/complete.go             AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/delete.go               AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/get.go                  AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/routes.go               AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/start.go                AB 1.00  AC 1.00  BC 1.00
  internal/api/me/tasks/types.go                AB 0.92  AC 0.92  BC 0.95
  internal/api/me/tasks/update.go               AB 0.73  AC 0.71  BC 0.75
  internal/api/routes.go                        AB 1.00  AC 1.00  BC 1.00
  internal/api/taskboard_test.go                AB 0.34  AC 0.40  BC 0.37
  internal/db/ownership.yaml                    AB 1.00  AC 1.00  BC 1.00
  internal/db/queries/comments.sql              AB 0.92  AC 1.00  BC 0.92
  internal/db/queries/projects.sql              AB 1.00  AC 0.88  BC 0.88
  internal/db/queries/tasks.sql                 AB 0.55  AC 0.52  BC 0.53
  internal/model/comments.go                    AB 0.95  AC 1.00  BC 0.95
  internal/model/model.go                       AB 0.85  AC 1.00  BC 0.85
  internal/model/projects.go                    AB 0.97  AC 0.97  BC 1.00
  internal/model/tasks.go                       AB 0.81  AC 0.82  BC 0.74
  전체 가중 AB: 0.770
  전체 가중 AC: 0.783
  전체 가중 BC: 0.786
  층별 가중:
    api-test AB 0.546 AC 0.584 BC 0.580
    api AB 0.920 AC 0.911 BC 0.946
    other AB 1.000 AC 1.000 BC 1.000
    queries AB 0.750 AC 0.717 BC 0.705
    model AB 0.871 AC 0.900 BC 0.841

  마이그레이션 0003~ 을 이어 붙여 비교(B 는 한 파일):
   AB 0.833
   AC 0.904
   BC 0.822

## 4. 공개 식별자(손작성 Go 의 exported func/method/type/const) Jaccard
손작성 A-B: 91/112 = 0.812
손작성 A-C: 86/130 = 0.662
손작성 B-C: 83/122 = 0.680
손작성 3자: 83/135 = 0.615
   A만: ['internal/api/me/dashboard:field Counts/counts', 'internal/api/me/dashboard:type Counts', 'internal/api/me/projects:field Body/body', 'internal/api:TestDashboardOverdueUsesDisplayZoneDate', 'internal/api:TestOtherUsersCannotSeeAnything', 'internal/api:TestProjectDeleteCascadesTasksAndComments', 'internal/api:TestTaskCreateDefaultsAndValidation', 'internal/api:TestTaskListNewestFirstFilterAndPaging', 'internal/api:TestTaskUpdateAndStatusTransitions', 'internal/model:TestProjectDeleteCascade', 'internal/model:TestTaskStateConflict', 'internal/model:const PriorityHigh', 'internal/model:const PriorityLow']
   B만: ['internal/api/me/tasks:field Description/description', 'internal/api:TestProjectDeleteCascades', 'internal/api:TestTaskLifecycle', 'internal/api:TestTaskListFilterAndOrder', 'internal/api:TestTaskValidationAndParentOwnership']
   C만: ['internal/api/me/projects:field Content/content', 'internal/api/me/tasks:field Content/content', 'internal/api:TestCommentsAPI', 'internal/api:TestDashboardAPI', 'internal/api:TestDeleteProjectCascadesAPI', 'internal/api:TestProjectsAPI', 'internal/api:TestProjectsValidation', 'internal/api:TestTaskListPagination', 'internal/api:TestTaskStatusFlowAPI', 'internal/api:TestTasksAPI', 'internal/api:TestTasksValidation', 'internal/model:Tasks.Count', 'internal/model:TestComments', 'internal/model:TestProjectsCRUD', 'internal/model:TestProjectsDeleteCascades', 'internal/model:TestProjectsListNewestFirst', 'internal/model:TestProjectsOwnership', 'internal/model:TestTasksCount', 'internal/model:TestTasksCreateDefaults', 'internal/model:TestTasksListFilterAndOrder', 'internal/model:TestTasksStatusTransitions', 'internal/model:TestTasksUpdateAndDelete', 'internal/model:const PriorityMedium']
생성(sqlc) A-B: 41/43 = 0.953
생성(sqlc) A-C: 37/44 = 0.841
생성(sqlc) B-C: 37/46 = 0.804
생성(sqlc) 3자: 37/46 = 0.804

## 5. 라우트(메서드+경로) / 응답 상태 코드 / operationId 집합
A-B: 라우트 23/23, 라우트+상태코드 23/23
A-C: 라우트 23/23, 라우트+상태코드 23/23
B-C: 라우트 23/23, 라우트+상태코드 23/23
  openapi.json 전체 정규화 일치(info.title 제외, 경로·스키마):
   A-B: 리프 541/607 = 0.891
   A-C: 리프 539/609 = 0.885
   B-C: 리프 560/584 = 0.959

## 6. SQL 쿼리 이름 (새 쿼리 파일)
A: 18개
B: 19개
C: 17개
A-B: 이름 18/19 = 0.947; 이름+종류 18/19
A-C: 이름 16/19 = 0.842; 이름+종류 16/19
B-C: 이름 16/20 = 0.800; 이름+종류 16/20
3자: 16/20; 차이: A만 [] B만 ['TasksListByStatus'] C만 ['TasksCount']
```

## 부록 2: 재현 명령

정량 스크립트 전문(임시 폴더에서 `python3 -I quant.py`). 입력은 읽기만 한다.

```python
import subprocess, re, json, itertools, collections, sys, os
W='/Users/hopegiver/workspace'
P={k:f'{W}/malgngo-exp-{k}' for k in 'abc'}
def sh(cmd,cwd): return subprocess.run(cmd,cwd=cwd,shell=True,capture_output=True,text=True).stdout
def changed(k):
    base=sh('git rev-list --max-parents=0 HEAD',P[k]).strip()
    out=sh(f'git diff --numstat {base} HEAD',P[k])
    r={}
    for l in out.splitlines():
        a,d,f=l.split('\t'); r[f]=(int(a),int(d))
    return r
GEN=lambda f: f.startswith('internal/db/sqlc/') or f=='openapi.json'
EXCL=lambda f: f=='WORKLOG.md'
ch={k:changed(k) for k in 'abc'}
print('## 1. 파일 수·줄 수 (첫 커밋 대비 diff, numstat 추가줄)')
for k in 'abc':
    hw=[f for f in ch[k] if not GEN(f) and not EXCL(f)]
    gen=[f for f in ch[k] if GEN(f)]
    print(f"{k.upper()}: 변경파일 {len(ch[k])} (손작성 {len(hw)}, 생성 {len(gen)}, WORKLOG 1) / 손작성 추가줄 {sum(ch[k][f][0] for f in hw)} / 생성 추가줄 {sum(ch[k][f][0] for f in gen)}")
    t=[f for f in hw if f.endswith('_test.go')]
    print(f"   손작성 중 시험 파일 {len(t)}개 {sum(ch[k][f][0] for f in t)}줄, 비시험 {sum(ch[k][f][0] for f in hw if f not in t)}줄")
sets={k:set(f for f in ch[k] if not EXCL(f)) for k in 'abc'}
print('\n## 2. 변경 파일 집합 일치 (WORKLOG 제외)')
for a,b in itertools.combinations('abc',2):
    i=sets[a]&sets[b]; u=sets[a]|sets[b]
    print(f"{a.upper()}-{b.upper()}: Jaccard {len(i)}/{len(u)} = {len(i)/len(u):.3f}; {a.upper()}만 {sorted(sets[a]-sets[b])}; {b.upper()}만 {sorted(sets[b]-sets[a])}")
allI=sets['a']&sets['b']&sets['c']; allU=sets['a']|sets['b']|sets['c']
print(f"3자 공통 {len(allI)}/{len(allU)} = {len(allI)/len(allU):.3f}")
def norm(path):
    try: txt=open(path).read()
    except FileNotFoundError: return None
    out=[]; inblock=False
    for l in txt.splitlines():
        s=l.strip()
        if path.endswith('.sql'):
            if s.startswith('--') and not s.startswith('-- name:'): continue
        else:
            if s.startswith('//'): continue
            s=re.sub(r'\s+//.*$','',s)
        s=re.sub(r'\s+',' ',s)
        if s: out.append(s)
    return out
def dice(x,y):
    cx,cy=collections.Counter(x),collections.Counter(y)
    inter=sum((cx&cy).values()); return 2*inter/(len(x)+len(y)) if x or y else 1.0
print('\n## 3. 같은 이름 손작성 파일의 정규화 줄 일치율 (공백 정규화·주석·빈 줄 제외, 줄 multiset Dice)')
common=sorted(f for f in allI if not GEN(f))
rows=[]
agg={p:[0,0] for p in ['ab','ac','bc']}
for f in common:
    n={k:norm(f'{P[k]}/{f}') for k in 'abc'}
    # for modified baseline files compare full file (contains baseline) -- mark
    r=[]
    for a,b in ['ab','ac','bc']:
        x,y=n[a],n[b]; cx,cy=collections.Counter(x),collections.Counter(y)
        inter=sum((cx&cy).values()); agg[a+b][0]+=2*inter; agg[a+b][1]+=len(x)+len(y)
        r.append(dice(x,y))
    rows.append((f,r))
    print(f"  {f:45} AB {r[0]:.2f}  AC {r[1]:.2f}  BC {r[2]:.2f}")
for p,(i,t) in agg.items(): print(f"  전체 가중 {p.upper()}: {i/t:.3f}")
# group
grp=collections.defaultdict(lambda:{p:[0,0] for p in ['ab','ac','bc']})
for f in common:
    g=('migrations' if 'migrations' in f else 'queries' if 'queries' in f else 'model' if '/model/' in f else 'api-test' if f.endswith('_test.go') else 'api' if '/api/' in f else 'other')
    n={k:norm(f'{P[k]}/{f}') for k in 'abc'}
    for a,b in ['ab','ac','bc']:
        cx,cy=collections.Counter(n[a]),collections.Counter(n[b])
        grp[g][a+b][0]+=2*sum((cx&cy).values()); grp[g][a+b][1]+=len(n[a])+len(n[b])
print('  층별 가중:')
for g,v in grp.items(): print('   ',g, ' '.join(f"{p.upper()} {i/t:.3f}" for p,(i,t) in v.items()))
# migrations as concatenation (B uses single file)
print('\n  마이그레이션 0003~ 을 이어 붙여 비교(B 는 한 파일):')
mig={}
for k in 'abc':
    fs=sorted(f for f in os.listdir(f'{P[k]}/internal/db/migrations') if f.endswith('.sql') and f[:4]>='0003')
    mig[k]=sum((norm(f'{P[k]}/internal/db/migrations/{f}') for f in fs),[])
for a,b in ['ab','ac','bc']: print(f"   {a.upper()}{b.upper()} {dice(mig[a],mig[b]):.3f}")
print('\n## 4. 공개 식별자(손작성 Go 의 exported func/method/type/const) Jaccard')
def idents(k, gen=False):
    s=set()
    for f in ch[k]:
        if not f.endswith('.go') or GEN(f)!=gen: continue
        if not os.path.exists(f'{P[k]}/{f}'): continue
        txt=open(f'{P[k]}/{f}').read()
        pkg=f.rsplit('/',1)[0]
        for m in re.finditer(r'^func (?:\((\w+) \*?(\w+)\) )?([A-Z]\w*)',txt,re.M):
            s.add(f"{pkg}:{(m.group(2)+'.') if m.group(2) else ''}{m.group(3)}")
        for m in re.finditer(r'^type ([A-Z]\w*)',txt,re.M): s.add(f"{pkg}:type {m.group(1)}")
        for m in re.finditer(r'^\t([A-Z]\w*)\s+=',txt,re.M): s.add(f"{pkg}:const {m.group(1)}")
        for m in re.finditer(r'^\t([A-Z]\w*)\s+\S+\s+`json:"(\w+)"',txt,re.M): s.add(f"{pkg}:field {m.group(1)}/{m.group(2)}")
    # only new-ish: subtract baseline
    return s
for gen in (False,True):
    I={k:idents(k,gen) for k in 'abc'}
    lab='생성(sqlc)' if gen else '손작성'
    for a,b in itertools.combinations('abc',2):
        i=I[a]&I[b]; u=I[a]|I[b]
        print(f"{lab} {a.upper()}-{b.upper()}: {len(i)}/{len(u)} = {len(i)/len(u):.3f}")
    i3=I['a']&I['b']&I['c']; u3=I['a']|I['b']|I['c']
    print(f"{lab} 3자: {len(i3)}/{len(u3)} = {len(i3)/len(u3):.3f}")
    if not gen:
        for k in 'abc': print(f"   {k.upper()}만: {sorted(I[k]-(I[[x for x in 'abc' if x!=k][0]]|I[[x for x in 'abc' if x!=k][1]]))}")
print('\n## 5. 라우트(메서드+경로) / 응답 상태 코드 / operationId 집합')
R={};RS={}
for k in 'abc':
    j=json.load(open(f'{P[k]}/openapi.json'))
    R[k]=set();RS[k]=set()
    for p,ops in j['paths'].items():
        for m,o in ops.items():
            if m in('get','post','put','delete','patch'):
                R[k].add(f'{m.upper()} {p}'); RS[k].add(f"{m.upper()} {p} {sorted(o['responses'])}")
for a,b in itertools.combinations('abc',2):
    print(f"{a.upper()}-{b.upper()}: 라우트 {len(R[a]&R[b])}/{len(R[a]|R[b])}, 라우트+상태코드 {len(RS[a]&RS[b])}/{len(RS[a]|RS[b])}")
print('  openapi.json 전체 정규화 일치(info.title 제외, 경로·스키마):')
def flat(o,pre=''):
    if isinstance(o,dict):
        for kk,v in o.items(): yield from flat(v,pre+'/'+kk)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from flat(v,pre+f'[{i}]')
    else: yield f'{pre}={o}'
F={}
for k in 'abc':
    j=json.load(open(f'{P[k]}/openapi.json')); j.pop('info',None); F[k]=set(flat(j))
for a,b in itertools.combinations('abc',2):
    print(f"   {a.upper()}-{b.upper()}: 리프 {len(F[a]&F[b])}/{len(F[a]|F[b])} = {len(F[a]&F[b])/len(F[a]|F[b]):.3f}")
print('\n## 6. SQL 쿼리 이름 (새 쿼리 파일)')
Q={}
for k in 'abc':
    Q[k]=set()
    for f in ['projects','tasks','comments']:
        Q[k]|=set(re.findall(r'-- name: (\w+) (:\w+)',open(f'{P[k]}/internal/db/queries/{f}.sql').read()))
    print(f"{k.upper()}: {len(Q[k])}개")
for a,b in itertools.combinations('abc',2):
    qa={x[0] for x in Q[a]}; qb={x[0] for x in Q[b]}
    print(f"{a.upper()}-{b.upper()}: 이름 {len(qa&qb)}/{len(qa|qb)} = {len(qa&qb)/len(qa|qb):.3f}; 이름+종류 {len(Q[a]&Q[b])}/{len(Q[a]|Q[b])}")
q3=[{x[0] for x in Q[k]} for k in 'abc']
print(f"3자: {len(q3[0]&q3[1]&q3[2])}/{len(q3[0]|q3[1]|q3[2])}; 차이: A만 {sorted(q3[0]-q3[1]-q3[2])} B만 {sorted(q3[1]-q3[0]-q3[2])} C만 {sorted(q3[2]-q3[0]-q3[1])}")
```

비시험 공개 식별자 Jaccard(본문 §2 의 0.929/0.881/0.907/0.863): 위 `idents` 와 같은 정규식을 `internal/` 아래 `*_test.go`·`/sqlc`·memos·users·public 을 뺀 모든 .go 파일에 적용(결과: A-B 91/98, A-C 89/101, B-C 88/97, 3자 88/102).

그 밖에 쓴 명령: `git -C malgngo-exp-X diff --stat <첫 커밋> HEAD`, openapi 라우트·응답 코드·리프 비교(python json), `diff`(같은 이름 파일), `grep -n`(증거 줄), `gofmt -l internal cmd`(D9), 코어 `check/internal/checks/convention.go:58-61,97-105`·`route/routetest/isolation.go:151-157`·`route/route.go:28-31`·`dbx/dbx.go:8` 열람.
