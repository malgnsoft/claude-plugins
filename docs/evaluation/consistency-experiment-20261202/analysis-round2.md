# AI 일관성 실험 2차 비교 분석 (2026-12-02)

> 작성: 독립 분석가(opus). 분석가의 쓰기 권한이 거부돼 PM 이 본문을 저장했다(표 위주로 정리, 증거 줄 번호·부록 계산 코드는 `quant2.py` 로 보존). 지표 정의·분류(R/C/H/D)는 1차 `analysis.md` 와 같다.

대상: A = `malgngo-exp2-a`(bcbec19, 일반 모델) · B = `malgngo-exp2-b`(18d1c76, Opus) · C = `malgngo-exp2-c`(8192075, Fable). 공통 출발 커밋 0250611(= sample 4dbf930 원본 복사, 이름 변경 전). 코어 176c878·sample 4dbf930 은 실험 중 변경 없음. 요구사항은 `spec.md`.
표기: [확인] 명령·파일 대조 / [WORKLOG] 개발자 자기 보고 / [추측] 간접 근거.

## 0. 한 줄 결론
1차에서 갈렸던 데이터 계약이 이번에는 사실상 하나로 모였다. openapi.json 리프 일치는 **3자 0.989**(B-C 1.000), 요청·응답 스키마(`components.schemas`)는 **1.000**이다. 남은 차이 5개는 모두 A 의 `required,min=1` 이 만든 `minLength=1` 이다. 비시험 공개 식별자·sqlc 식별자·쿼리 이름은 3자 100% 같다. **다만 고친 sample 문서가 이 spec 의 정답을 예로 담고 있어서**, 이 결과는 "1차에서 드러난 갈림을 같은 spec 에서 닫았다"는 증거이지 "처음 보는 요구사항에서도 일관된다"는 증거는 아니다. 새로 드러난 가장 큰 결함은 **복사 절차**다: 예제 `memos` 를 지우면 문서가 정답이라 가리키는 코드가 파생 프로젝트에서 사라진다(3/3 이 지움).

## 1. 조건과 한계
- 표본 3명, 요구사항 1개. 수치는 경향일 뿐이다.
- **오염(가장 중요)**: G-4·G-5 에서 고친 sample 문서가 1차 실험의 이 spec 을 예로 쓴다(`naming.md` 의 `/projects/{id}/tasks`·`Task` 복제, `add-table.md` 의 `tasks: user_id`·`comments: via: tasks`, `add-endpoint.md` 의 `start`·`complete`·`status <> 'done'`, `glossary.md` 의 `todo|in_progress|done`·`low|normal|high`·`body`). 1차에서는 3자 모두 comments 를 `user_id` 로 소유했는데 2차는 3자 모두 문서 예대로 `via: tasks` 였다.
- 모델 계열: A·B·C 모두 Anthropic(Claude) 계열이다. 다른 회사 모델은 말할 수 없다.
- 개발자가 코어 문서를 읽었다. 코어 소스(.go)는 3자 모두 읽지 않았다[WORKLOG].
- 1차와 출발점이 다르다(1차: 이름 바꾼 복사본에 덧붙임, 2차: 복사 절차부터, 3자 모두 memos 삭제). 제외 규칙: 문서·복사 절차 파일·생성물·삭제 파일·기계적 변경(모듈 경로·import 순서만)·users 번호 변경을 뺀 **taskboard 구현 파일**(A 39·B 36·C 40)만 비교.

## 2. 정량 요약

| 지표 | 1차 | 2차 |
|---|---|---|
| 변경 파일 집합 Jaccard(1차 정의, 3자) | 0.809 | **0.911** (쌍 0.93~0.96) |
| 변경 파일 집합(taskboard 구현만, 3자) | — | 0.878 (차이는 전부 model 시험 파일 배치) |
| 같은 이름 파일 줄 일치(가중 Dice, 시험 포함) | 0.770~0.786 | 0.748~0.775 |
| └ 비시험 전체(같은 방법) | 0.888~0.894 | **0.958~0.973** |
| └ api | 0.911~0.946 | **0.983~0.995** |
| └ model | 0.841~0.900 | **0.940~0.971** |
| └ queries | 0.705~0.750 | **0.922~0.945** |
| └ api 시험 | 0.546~0.584 | 0.508~0.535 |
| └ model 시험 | — | 0.414~0.489 |
| 공개 식별자 Jaccard(비시험) | 0.863 | **1.000** (85/85) |
| 공개 식별자(시험 함수 포함) | 0.615 | 0.679 |
| sqlc 생성 식별자 | 0.804 | **1.000** (47/47) |
| 라우트(메서드+경로)·상태 코드 | 23/23 | 17/17 |
| **openapi.json 리프 일치** | **0.885 / 0.891 / 0.959** | **A-B 0.989 · A-C 0.989 · B-C 1.000 · 3자 0.989** |
| └ components.schemas 리프만 | — | **1.000** (82/82) |
| SQL 쿼리 이름 | 16/20 = 0.80 | **17/17 = 1.00** |
| info.title | 2:1 | 3자 `taskboard` |
| check 처음 통과까지 실패 [WORKLOG] | 1 / 1 / 2 | 0 / 1 / 0 |
| go test 처음 통과까지 실패 [WORKLOG] | 3 / 0 / 0 | 1 / 0 / 1 |

openapi 차이 5개(A 만): `POST /projects`·`PUT /projects/{id}` 의 `name`, `POST /projects/{id}/tasks`·`PUT /tasks/{id}` 의 `title`, `POST /tasks/{id}/comments` 의 `body` 에 붙은 `minLength=1`. 원인은 A 의 `validate:"required,min=1,max=N"`(B·C 는 `required,max=N`). 동작은 같고 계약 문서만 다르다.
읽는 법: 비시험 층은 크게 올랐다. 시험 포함 전체값이 제자리인 것은 시험 줄 비중이 커졌기 때문이다. 시험은 규칙이 없는 영역이다(H).

## 3. 내용 비교 요약 [확인]
다음은 3자가 **같았다**: 작업 내용 필드 `body`(`*string`, null, `max=10000`), 프로젝트 설명 `description`, 우선순위 `low|normal|high`(생략 시 normal), 상태 `todo|in_progress|done`, `completed_at`, `due_date`(`validate:"date"`), 응답 필드 전부, null 정책(NULL·`*string`), PUT 생략 의미, 대시보드 평면 `{todo,in_progress,done,overdue}`, 페이지 응답, 상태 전이(조건부 UPDATE → 0행이면 Get → Conflict), 집계 쿼리·model(글자까지 같은 수준), 날짜 비교(`due_date < sqlc.arg(today)`, 캐스트 없음), 선택 필터, model 입력 `TaskInput`, 소유 구조(projects·tasks `user_id` + tasks→projects 복합 FK CASCADE, **comments `via: tasks`**), 표별 마이그레이션 파일, 댓글 삭제 형태, 하위 목록 `TxWith(ReadOnly, RR)`, 에러 처리, `Task`·`toTask` 복제, 표준 묶음 Owned 픽스처.
**갈림**: 문자열 하한 `min=1`(A만), 마이그레이션 번호(A 구멍 유지 / B·C 다시 매김), 제약 이름(무명 / 일부 / 전부), 인덱스(A 2개+불필요 UNIQUE, B·C 1개), complete 출발 조건 표기(`<>` vs `IN`), model 시험 파일 배치(3종), 복사 후 문서 정리(3종), 도우미 이름·주석.
**3자 공통 결함**: start·complete 의 409 가 OpenAPI 에 없다(C12).

## 4. 1차 C·D 항목 판정
- **C 14개: 해소 10 · 일부 2(C10 제약 이름, C14 인덱스) · 여전히 2(C11 시험 배치, C12 409 OpenAPI).**
- **D 9개(D8 은 C4 에 합침): 해소 7 · 일부 1(D10) · 판정 불가 1(D5 시계 Advance).**
- 닫은 수단: 검사기(`request-field`·`vocabulary`·`model-inputs`·`response-type`·`spec-name`·`gofmt`·`table-chain` report_ 확장·`SuiteKeys`)와 sample 정답 코드·문서(선택 입력·집계·상태 전이·날짜 비교·선택 필터).

## 5. 새로 드러난 결함
| # | 결함 | 분류·중요도 | 권고 |
|---|---|---|---|
| **N4** | **예제 `memos` 를 지우면 CLAUDE.md·docs 가 "실제 코드"라 가리키는 정답이 사라진다.** 3/3 이 지웠고 메운 방식이 3종(A 방치 32곳, B·C 대응표) | D **High** | 정답 코드의 자리를 파생 프로젝트 밖에 고정(문서 포인터를 sample 저장소 읽기 전용 참조로) 또는 예제를 지우지 않고 "등록하지 않는 예제"로 남기는 규칙. 문서가 가리키는 경로 실재 검사 |
| **X1** | `required` 문자열의 `min=1` 중복 → OpenAPI `minLength`(openapi 차이의 전부) | C Medium | check 가 거부하거나 `required` 에 하한을 자동으로 붙여 한 모양으로 |
| **N7** | naming.md "via 하위 목록은 부모 JOIN 한 문장이라 `db.Read`"가 같은 문서의 404 요구와 모순(0행이 "댓글 없음"과 "남의 작업"을 못 가름). 3자 실제 코드는 `TxWith(ReadOnly, RR)` | D Medium | 문서 문장을 3자 실제 모양으로 통일 |
| **N5** | glossary "개수는 `<대상>_count`" 와 add-endpoint 집계 예(`active`·`overdue`) 충돌 | D Medium | 하나로 정함(집계 응답=쿼리 열 이름) |
| N1 | 복사 절차 1 "`.git` 을 지운다"가 이미 git 저장소인 복사본과 충돌, `git init` 도 없음 | D Low | 한 줄 |
| N2 | 절차가 `go.mod`·import 만 말함: docs/*.md·STATUS.md·CLAUDE.md 첫 줄·`./cmd/sample` 명령이 남음 | D Medium | 저장소 전체 문자열 치환 + 문서 안 옛 경로 경고 검사 |
| N3 | `check_test.go` 의 `Module` 은 문자열이고 패키지 이름도 절차에 없음 | D Low | 절차에 명시 또는 go.mod 에서 읽기 |
| N6 | ListIsolation 이 하위 목록 격리를 확인하려면 부모 픽스처가 자식을 만들어야 한다는 설명이 문서에 없음 | D Low | add-endpoint 한 줄 |
| N8~N12 | 오름차순 커서 예 없음, 본문 없는 라우트에 본문을 보내면 400, `TxWith` 옵션 리터럴 규칙, 절차 순서, 시각 파라미터 캐스트 | D Low | 문서 한 줄씩 |
| X3·X6·C10·C11·C12·C14 | 마이그레이션 번호·표기·제약 이름·시험 배치·409 선언·인덱스 | C Low~Medium | 동결 뒤로 미뤄도 됨 |

## 6. 무엇이 일관성을 만들었나
- 검사기가 닫은 곳은 100% 수렴했다(vocabulary·request-field·model-inputs·response-type·spec-name·gofmt·table-chain·SuiteKeys).
- "정답 한 벌" 문서와 sample 코드가 닫은 곳도 수렴했다(상태 전이·집계·날짜 비교·선택 필터·PUT 의미·소유 구조).
- 남은 갈림은 검사도 문서도 없는 곳뿐이다.
- **반례(오염)**: 소유 구조·URL·전이 규칙·어휘는 이 spec 의 답이 문서 예로 들어가 있다. 처음 보는 도메인에서 같은 수준이 나오는지는 이번 실험으로 알 수 없다.

## 7. 판정
**① 일관성 수준**: 1차 대비 크게 개선(같은 spec 기준). 골격과 계약 모두 도달했다. 시험 코드 일치는 개선되지 않았다(규칙 없는 영역).
**목표(openapi 항목 일치 0.98 이상)**: 숫자로는 달성(3자 0.989, 쌍 최저 0.989, 스키마 1.000). 단 오염 때문에 **같은 spec 재실험에서의 달성**이다.
**② 공개 API 동결: 조건부 보류.** 코어 공개 API 를 바꿀 새 갈림은 없으나(C12 는 하위 호환 추가 가능), 동결 근거인 "처음 보는 요구사항에서의 일관성"이 없다.
- 동결 전에 닫을 것(작음): N4 → X1 → N7·N5 → N2·N1·N3.
- 동결 뒤로 미뤄도 되는 것: C12, C10, C11, C14·X4, X3, X6, N6·N8~N12, H 전부.
**③ 3차 실험: 필요하다.** 문서 보정에 쓰지 않은 **새 요구사항**(홀드아웃: 예 주문·결제 상태 기계 + 다른 집계 + 다대다)으로, 가능하면 다른 회사 모델 1명 이상 + Claude 계열 2명. 같은 지표·같은 스크립트로 openapi 리프 0.98 이상이 재현되면 동결한다. 위 ②의 항목을 먼저 닫고 돌린다.

## 부록
- 계산 스크립트: 같은 폴더의 `quant2.py`(읽기 전용 입력: `git diff --numstat -M 0250611 HEAD`, `git show 0250611:<파일>`, 커밋된 openapi.json).
- 분석 뒤 다섯 저장소(`malgngo-exp2-{a,b,c}`, 코어, sample)의 `git status` 는 비어 있었다(분석가 보고).
