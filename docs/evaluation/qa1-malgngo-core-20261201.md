# QA-1: malgngo-core 적대적 시험 보고서

## 0. 이 문서의 상태와 표기

- **최종본(2026-12-01).** 대상: core `4135859`, sample `4482bc4`. 원본 두 저장소는 수정·커밋하지 않았다(종료 시 `git status` 변경 0).
- 1.x 절은 현재 HEAD 에서 **이번에 실행**한 결과다. 2절은 이전 세션(core `3d903fd`, 스크래치 유실) 기록이며 수치는 대화 기록에서 옮긴 것이다. **유실** 표시는 복원 불가를 뜻한다.
- 범위: `route`·`errs`·`config`·`page`·`auth`·`applog`·`server`·`app`·`check`. `dbx`·`migrate`·엔진·트랜잭션은 QA-2.
- 결함 수: **39건 (Critical 0 · Major 11 · Minor 28), 전부 현재 HEAD 에서 실패하는 재현 시험으로 확인**.

## 1. 결함 목록

합계 39건: **Critical 0 · Major 11 · Minor 28**.
Major: 01, 03, 04, 07, 17, 20, 31, 32, 34, 35, 37.
원칙: ①단순·명료·보안 ②AI 속도·완성도 ③유지보수·확장 ④프로젝트 간 일관성.

| ID | 심각도 | 원칙 | 요약 | 원인(3d903fd) | 권고 | 근거 | HEAD |
|---|---|---|---|---|---|---|---|
| QA1-01 | Major | ①② | float 쿼리 `NaN`/`nan` 이 `min=0,max=100` 통과 | `route/internal/engine/decode.go:465`, `rules.go:241` | NaN·Inf 를 type 오류로 | 이전 실행 | **재현됨** |
| QA1-02 | Minor | ① | 본문 ` `·` `·`\u0085`·`　` 이 `{}` 로 처리 | `decode.go:321` bytes.TrimSpace | JSON 공백 4종만 trim | 이전 실행 | **재현됨** |
| QA1-03 | Major | ②③ | `[null]`·`{"a":null}` 이 nil 포인터로 핸들러 도달, 원소 검증 건너뜀 | `rules.go:168-177,205-213` | null 원소 거부 | 이전 실행 | **재현됨** |
| QA1-04 | Major | ① | 인증 성공(200) 응답에 `Cache-Control`·`Vary` 없음 | `engine.go:378` | no-store + Vary: Cookie | 이전 실행(엔진·실서버) | **재현됨** |
| QA1-05 | Minor | ③ | `Wrap(Unavailable,"",errs.NotFound)`·`Join` 원인이면 `errors.Is` 두 종류 모두 참 | `errs/errs.go:142` | 맨 Kind·Join 안 종류도 끊기 | 이전 실행 | **재현됨** |
| QA1-06 | Minor | ① | `*sqlc.Status`·태그 있는 `*sqlc.TaggedRow` 응답이 금지 패키지 검사 통과 | `typecheck.go:28-34` | 포인터 벗긴 뒤 PkgPath 검사 | 이전 실행 | **재현됨** |
| QA1-07 | Major | ②④ | nil 슬라이스 응답이 `null`, OpenAPI 는 non-nullable array | `engine.go:372`, `openapi.go:181-219` | 빈 값 정규화 또는 nullable | 이전 실행 | **재현됨** |
| QA1-08 | Minor | ① | `r.GET("things",…)` → `/api/v1/methings` 등록 | `engine.go:255,413` | 선행 `/` 강제 | 이전 실행 | **재현됨** |
| QA1-09 | Minor | ④ | `//`·`/./`·`/../` 가 307 text/html(봉투 아님) | `engine.go:143` | 404 봉투 | 이전 실행 | **재현됨** |
| QA1-10 | Minor | ④ | 최상위 `[]`·`"x"`·`5` 본문의 400 `field` 가 `""` | `decode.go:342` | `(body)` 로 | 이전 실행 | **재현됨** |
| QA1-11 | Minor | ③ | 커서 `null`·`{}` 가 ok=true 제로 키, base64 속 개행 허용 | `page/page.go:67-86` | 거부 | 이전 실행(퍼징도 발견) | **재현됨** |
| QA1-12 | Minor | ④ | 문자열 `min=2.5` 등록, OpenAPI 는 `minLength: 2` | `rules.go:43,127-133`, `openapi.go:232` | 길이는 정수만 | 이전 실행 | **재현됨** |
| QA1-13 | Minor | ④ | int64 `max=2^53` 에 2^53+1 통과 | `rules.go:217-231` | 정수 비교 | 이전 실행 | **재현됨** |
| QA1-14 | Minor | ④ | `oneof=01 2`·`oneof=1.50` 은 enum 에 있는 1·1.5 를 거부 | `rules.go:249` | 값으로 비교 | 이전 실행 | **재현됨** |
| QA1-15 | Minor | ④ | CSRF 403 이 text/plain(봉투 아님) | `server/server.go:102` | SetDenyHandler | 이전 실행 | **재현됨** |
| QA1-16 | Minor | ③ | Shutdown 유예 초과 시 Close 없음, 출력이 `context deadline exceeded` 한 줄(rc=1). 두 번째 SIGTERM 무시 | `server.go:196-201`, `app/app.go:75-80` | Close + 원인 메시지 | 이전 실행 | **재현됨** |
| QA1-17 | Major | ①④ | 슬라이스의 min/max/len 이 OpenAPI 원소 문자열 길이로 번짐 | `openapi.go:185` | 원소 스키마에는 규칙 미적용 | 이전 실행 | **재현됨** |
| QA1-18 | Minor | ③ | ctx 에러: KindOf=Unavailable 인데 `errors.Is(err, errs.Unavailable)` 거짓 | `errs.go:156-175` | Is 일치 또는 문서화 | 이전 실행 | **재현됨** |
| QA1-19 | Minor | ① | `min=NaN`·`max=Inf` 등록 통과, OpenAPI 생성에서야 실패 | `rules.go:43` | 유한 값만 | 이전 실행(퍼징 발견) | **재현됨** |
| QA1-20 | Major | ① | 검사기가 문자열보다 `--` 주석을 먼저 지워 다른 테이블 쓰기 은폐 + 최상위 OR 은폐(소유 거짓 증명) | `check/internal/checks/queries.go:51-59` | 상태 기계 토크나이저 | 이전 실행 | **재현됨** |
| QA1-21 | Minor | ① | `$$delete from evil$$` 가 쓰기로 오탐 | `queries.go` clean | 위와 함께 | 이전 실행 | **재현됨** |
| QA1-22 | Minor | ① | `Origin: https://host`(서버 http) 통과: 스킴 미비교(표준 라이브러리) | `server.go:102` | 스킴 검사 래퍼 | 이전 실행 | **재현됨** |
| QA1-23 | Minor | ④ | net/http 가 핸들러 전에 만드는 400·431·501·`OPTIONS *` 에는 보안 헤더·봉투 없음 | `server.go:105-110` | 한계 문서화 | 관측 | **재현됨** |
| QA1-24 | Minor | ① | 키워드 DSN(`password=changeme`)은 prod 기본 비밀번호 검사 통과 | `config/config.go:58-68` | 키워드 형식 파싱 | 관측 | **재현됨** |
| QA1-25 | Minor | ① | `APP_TRUSTED_PROXIES=0.0.0.0/0` 수락 | `config.go:205-213` | prod 거부 | 관측 | **재현됨** |
| QA1-26 | Minor | ① | Idle ≤1분이면 활동 중 세션도 만료(갱신이 1분 초과 때만). Idle 30s, 10초 간격 → 40초에 끊김 | `auth/auth.go:216` | 갱신 간격 min(1m, Idle/2) | 이전 실행 | **재현됨** |
| QA1-27 | Minor | ① | XFF `fe80::1%<임의문자>` 가 클라이언트 IP 로 반환 | `applog/applog.go:116` | Zone 있으면 무효 | 이전 실행 | **재현됨** |
| QA1-28 | Minor | ③ | DB 연결 단절 뒤 죽은 풀 연결마다 요청 1건 실패(`[503 503 200]`) | `auth.go:256-270` | 1회 재시도 | 관측 | **재현됨** |
| QA1-29 | Minor | ③ | `Run` 이 포트 충돌로 반환해도 purgeLoop 고루틴 잔존, 주기 10분 상수 | `app.go:214` | 하위 ctx 취소 | 이전 실행 | **재현됨** |
| QA1-30 | Minor | ② | 쿼리 `m=%zz`·`m=%` 쌍이 조용히 버려져 200 | `decode.go:263` | ParseQuery 오류 400 | 이전 실행 | **재현됨** |
| QA1-31 | Major | ①④ | `routetest.Run` 이 목록 라우트의 타 사용자 데이터 노출을 못 잡음(단건 IDOR 은 잡음) | `route/routetest/suite.go:209-215` | 목록 격리 검사 추가 | 이전 실행 | **재현됨** |
| QA1-32 | Major | ②④ | nil 맵·nil `*struct` 응답이 `null`, 스키마 non-nullable. `,string` 정수는 스키마 integer | `openapi.go:181-219` | nullable 정확히 | 이전 실행 | **재현됨** |
| QA1-33 | Minor | ① | 한 ALTER TABLE 의 둘째 이후 ADD/ALTER COLUMN 타입 미검사 | `coltypes.go:164`(alterAddColRe·alterTypeRe) | 동작별 분리 검사 | 이전 실행 | **재현됨** |
| QA1-34 | Major | ① | 자기 조인에서 별칭 하나만 소유 조건이면 증명 성공(남의 행 조회·UPDATE) | `ownership.go:201-223`, `sqlscan.go:380-392` | 대상 테이블의 모든 별칭 요구 | 이전 실행 | **재현됨** |
| QA1-35 | **Major** | ① | DB 가 응답하지 않으면(연결 유지) 쿠키 붙은 요청이 응답을 받지 못함. RequestTimeout 500ms·WriteTimeout 4s·statement_timeout 1s 인데 8초까지 응답·연결 종료 없음. 동시 6건 모두 같음. 세션 조회에 기한이 없고 라우트의 요청 기한은 그 안쪽에만 적용 | `auth/auth.go` Middleware → Resolve(r.Context()) | 미들웨어에서 `context.WithTimeout(r.Context(), RequestTimeout)` 로 조회(또는 서버 전체에 기한 적용) | 이번 실행(자기 연결만 지나는 TCP 정지 프록시) | **재현됨(신규)** |
| QA1-36 | Minor | ③ | DB 가 TCP 만 받고 침묵하면 `serve` 기동이 호출자 ctx 가 끝날 때까지 멈춤(30s ctx → 30.0s). `Main` 의 ctx 는 시그널 전까지 무기한 | `app/app.go` openDB(ctx…) | 접속·핑에 자체 기한(예: 10s) | 이번 실행 | **재현됨(신규)** |
| QA1-37 | **Major** | ①④ | 단계 D 응답 시각 정규화(기본 Asia/Seoul): (a) `9999-12-31T23:59:59Z` 가 10000년이 되어 **응답 전체 500** (b) 제로 값·1908년 이전 시각이 LMT 오프셋(+08:27:52)의 초가 잘려 **52초 틀린 순간**으로 나감 | `route/internal/engine/zone.go` inZone, `engine.go` zoned | 변환 결과가 연도 범위를 넘거나 오프셋이 분 단위가 아니면 UTC 유지(또는 고정 오프셋), 등록·문서에 날짜 컬럼 규칙 | 이번 실행(HTTP 경로) | **재현됨(신규)** |
| QA1-38 | Minor | ①④ | `APP_TIMEZONE=asia/seoul`·`ASIA/SEOUL`·`posixrules`·`Factory` 수락. 대소문자 오류는 macOS 에서만 통과할 것으로 추정(리눅스 미확인) → 개발·운영 불일치 | `config/config.go` loadZone | 내장 tzdata 의 정확한 이름 목록과 대조 | 이번 실행(macOS) | **재현됨(신규)** |
| QA1-39 | Minor | ①④ | 단계 D 규약 우회: `ALTER COLUMN … DROP NOT NULL` 이 NULL 허용 여부에 반영되지 않아 NULL 허용 시각 컬럼의 맨 파라미터가 통과 | `check/internal/checks/coltypes.go` ParseMigrationsFor(Nullable 은 CREATE·ADD COLUMN 만 갱신) | ALTER COLUMN DROP/SET NOT NULL 반영 | 이번 실행 `TestKnownBugQA139…` (check) | **재현됨(신규)** |

신규/변형 구분: 05(감사 M3 변형), 06(M1 변형), 11(M6 변형), 21(M2 변형)은 감사 항목의 인접 변형이고, 01·03·20·34 는 감사 C3·M10·M2 에 인접하지만 감사가 지적하지 않은 새 경로다. 나머지는 신규.

### 1.0 현재 HEAD 재확인 결과 (2026-12-01, core `4135859`, sample `4482bc4`)

**이전 세션의 34건(01~34) 모두 재현됨. 단계 C·D에서 해소된 결함 0건, 재확인 불가 0건.** 35~39 는 이번에 새로 찾았다(1.2, 결함 표). [이번 실행]
23·24·25·28 은 이전에 관측만 했으나 이번에 실패하는 재현 시험을 만들었다(23: `OPTIONS *`·431 응답에 보안 헤더 없음, 28: 백엔드 3개 종료 뒤 `[503 503 200]`).
파일:줄은 `3d903fd` 기준이라 `4135859` 에서는 몇 줄 밀릴 수 있다(단계 D 의 engine.go·coltypes.go·sqlscan.go 변경). 단계 D 는 이 결함들의 원인 코드를 바꾸지 않았다.
기준선: `MALGNGO_TEST_ENGINES=pg,sqlite go test ./... ./check/...` 전부 통과(약 12초), 샘플 시험 통과. MySQL 은 쓰지 않았다.

재현 실행(사본에 `files/` 를 복원한 뒤):
```
export MALGNGO_TEST_ENGINES=pg,sqlite
go test -tags knownbug -run KnownBug ./route/internal/engine ./errs ./auth ./applog ./config ./app
(cd check && go test -tags knownbug -run KnownBug ./internal/checks)
```
보존 위치: `qa1-malgngo-core-20261201/files/`(경로의 `/` 를 `__` 로, `.go` 는 `.go.txt`).

## 1.1 재현 입력과 시험 본문(요지)

전체 시험 파일은 2단계에서 `qa1-malgngo-core-20261201/` 아래 `.go.txt` 로 보존한다. 보존을 마쳤다(3절). 아래는 이전 세션 기록에서 옮긴 요지다. 모두 `//go:build knownbug` 로 분리했었다. 엔진 시험은 `engine.New(engine.Config{SkipLayoutCheck:true, UserID:auth.IDInt64, ...})` + `auth.WithSession(ctx, {UserID:"42",Kind:auth.KindUser})` 로 DB 없이 돌렸다.

```go
// 01: query f float64 `validate:"min=0,max=100"`; GET ?f=NaN|nan -> 200 이면 실패
// 02: POST body " " -> 규칙 min 위반 응답이 나오면(=빈 객체 처리) 실패 (필드 n int `validate:"min=1"`)
// 03: Items []*item; {"items":[null]} / M map[string]*item; {"m":{"a":null}} -> 핸들러에서 nil 관측되면 실패
// 04: GET me 200 의 Cache-Control 에 no-store/private 없으면 실패
// 05: err := errs.Wrap(errs.Unavailable,"",errs.NotFound); errors.Is 둘 다 참이면 실패 (Join 변형 동일)
// 06: 응답 struct{ S *sqlc.Status `json:"s"` } / struct{ R *sqlc.TaggedRow `json:"r"` } 가 등록 통과하면 실패
//     (engine/internal/db/sqlc 에 type Status string; type TaggedRow struct{ID int64 `json:"id"`} 추가)
// 07: struct{ Items []item `json:"items"` } 제로 값 응답에 null 이 있으면 실패
// 08: r.GET("things", h) 가 HandlerErr 에서 err==nil 이면 실패
// 09: URL.Path "/api/v1/me/../me/c", "/api/v1//me/c", "/api/v1/me/./c" 응답이 3xx 면 실패
// 10: POST `[]`,`"x"`,`5` 의 details.fields[].field=="" 이면 실패
// 11: DecodeCursor[struct{ID int64}] 에 base64("null")·base64("{}")·개행 섞은 커서가 ok=true 면 실패
// 12: S string `validate:"min=2.5"` 가 등록되면 실패
// 13: N int64 `validate:"max=9007199254740992"`; {"n":9007199254740993} -> 201 이면 실패
// 14: N int `oneof=01 2`, F float64 `oneof=1.50`; {"n":1,"f":1.5} 가 201 이 아니면 실패
// 15: Sec-Fetch-Site: cross-site POST -> 403 Content-Type 이 application/json 이 아니면 실패
// 16: ShutdownGrace 500ms + ctx.Done 까지 대기하는 핸들러; Serve 반환 2초 뒤 연결이 살아 있으면 실패
// 17: L []string `validate:"max=2"`; {"l":["abcdef"]} 201 인데 OpenAPI 에 "maxLength": 2 가 있으면 실패
// 18: fmt.Errorf("x: %w", context.DeadlineExceeded): KindOf==Unavailable && !errors.Is(err, errs.Unavailable) 면 실패
// 19: float64 필드 validate "min=NaN","max=Inf","max=+Inf","min=-Inf" 가 buildPlan 통과하면 실패
// 20a: "-- name: MemosX :many\nWITH d AS (SELECT '--' AS dash), y AS (DELETE FROM users WHERE id = $1 RETURNING id) SELECT * FROM memos\n"
//      QueryFile("memos", src, {"memos","users"}) 위반 0건이면 실패
// 20b: "SELECT id FROM memos WHERE user_id = $1 AND note <> '--' OR id > 0" 에 proveColumn(...,"memos","user_id")=="" 면 실패
// 21: "SELECT $$delete from evil$$ AS s FROM memos" 에 위반이 나오면 실패
// 22: Origin: https://<addr> (서버는 http) POST 가 403 이 아니면 실패
// 26: auth.Config{Idle:30s, Max:1h}, fake clock 10초마다 Resolve; 60초 안에 ok=false 면 실패
// 27: ResolveIP("10.0.0.1:1", ["fe80::1%<script>alert(1)</script>"], [10.0.0.0/8, fe80::/10]) 결과에 %<> 있으면 실패
// 29: APP_ADDR 를 이미 listen 중인 주소로 두고 app.Run serve -> 오류 반환 후 runtime.Stack 에 "app.purgeLoop" 가 있으면 실패
// 30: query N int `validate:"min=1"`, M int; "n=5&m=%zz","m=%zz&n=5","n=5&m=%" -> 200 이면 실패
// 31: 단건 GET 은 소유자 조건이 있고 GET /things 목록은 SELECT id,name FROM things(전체)인 앱에 routetest.Run;
//     하위 시험 OthersObject404·ResponseSchema 가 모두 PASS 면 실패(하위 프로세스 go test -tags qa1meta -v)
// 32: 응답 struct{ M map[string]int `json:"m"`; PO *inner `json:"po"` } 제로 값이 null 인데 스키마 nullable 아니면 실패
// 33: "CREATE TABLE t(id bigint);\nALTER TABLE t ADD COLUMN a text NOT NULL, ADD COLUMN b interval;"  (tsvector, ALTER COLUMN ... TYPE interval 변형)
//     ParseMigrations 위반 0건이면 실패
// 34: "SELECT m.id, m.note FROM memos m, memos m2 WHERE m2.user_id = $1"
//     "SELECT c.id FROM memos p JOIN memos c ON c.parent_id = p.id WHERE p.user_id = $1"
//     "UPDATE memos m SET note = $2 FROM memos o WHERE o.user_id = $1 AND o.id = m.parent_id"
//     proveColumn(...)=="" 면 실패
```

### 1.2 3단계에서 새로 찾은 결함의 재현(2026-12-01)
- 35·36: `files/app__qa1_stall_knownbug_test.go.txt` (+ `app__qa1_stall_test.go.txt` 의 정지 프록시). `go test -tags knownbug -run 'KnownBugQA13[56]' ./app`
- 37: `files/route__internal__engine__qa1_zone_knownbug_test.go.txt`
- 38: `files/config__qa1_knownbug_test.go.txt`
- 장애 주입 중 확인한 정상 동작: DB 정지 중 `/healthz` 200, `/readyz` 503(2.0초; 내부 기한이 2초 고정이라 `APP_WRITE_TIMEOUT` ≤ 2s 로 두면 503 대신 연결이 끊김 — 시험 설정에서 관측).

## 1.6 T8 변이 시험 최종(HEAD 4135859, 이번 실행)

도구: `qa1-malgngo-core-20261201/mutation/main.go.txt`(AST 변이기), 실행 스크립트 `*.sh`, 변이별 원본 결과 `results.jsonl`, 생존 목록 `survivors.tsv`(파일:줄:열·연산).
"기존 시험만" = `git archive HEAD` 사본. "누적" = 어느 라운드에서든 죽으면 죽음. 컴파일 실패(무효)는 분모에서 뺐다.

| 파일 | 기존 시험만 | 보강 시험 포함(누적) | 생존 | 무효 | 미판정 |
|---|---|---|---|---|---|
| applog/applog.go | 40/57 = 70.2% | 57/57 = 100.0% | 0 | 15 | 0 |
| auth/auth.go | 69/100 = 69.0% | 94/100 = 94.0% | 6 | 21 | 0 |
| check/internal/checks/coltypes.go | 102/159 = 64.2% | 104/159 = 65.4% | 55 | 6 | 0 |
| check/internal/checks/convention.go | 231/290 = 79.7% | 231/290 = 79.7% | 59 | 20 | 0 |
| check/internal/checks/engine.go | 9/10 = 90.0% | 9/10 = 90.0% | 1 | 0 | 0 |
| check/internal/checks/ownership.go | 141/172 = 82.0% | 143/172 = 83.1% | 29 | 89 | 0 |
| check/internal/checks/queries.go | 62/72 = 86.1% | 63/72 = 87.5% | 9 | 3 | 0 |
| check/internal/checks/sqlscan.go | 274/469 = 58.4% | 281/469 = 59.9% | 188 | 28 | 0 |
| check/internal/checks/stmtcount.go | 120/169 = 71.0% | 120/169 = 71.0% | 49 | 42 | 0 |
| config/config.go | 102/195 = 52.3% | 181/195 = 92.8% | 14 | 25 | 0 |
| config/secret.go | 8/8 = 100.0% | 8/8 = 100.0% | 0 | 0 | 0 |
| errs/errs.go | 45/65 = 69.2% | 63/65 = 96.9% | 2 | 4 | 0 |
| page/page.go | 30/42 = 71.4% | 41/42 = 97.6% | 1 | 4 | 0 |
| route/internal/engine/decode.go | 183/285 = 64.2% | 282/294 = 95.9% | 12 | 53 | 0 |
| route/internal/engine/engine.go | - | 163/181 = 90.1% | 18 | 23 | 0 |
| route/internal/engine/errors.go | 15/28 = 53.6% | 26/28 = 92.9% | 2 | 4 | 0 |
| route/internal/engine/openapi.go | - | 121/141 = 85.8% | 20 | 13 | 0 |
| route/internal/engine/rules.go | 111/165 = 67.3% | 156/165 = 94.5% | 9 | 22 | 0 |
| route/internal/engine/typecheck.go | 38/50 = 76.0% | 46/50 = 92.0% | 4 | 11 | 0 |
| route/internal/engine/zone.go | 30/38 = 78.9% | 36/38 = 94.7% | 2 | 4 | 0 |
| server/server.go | 70/95 = 73.7% | 87/95 = 91.6% | 8 | 2 | 0 |

- **보안·계약 핵심(코어 14파일): 1361/1459 = 93.3%** — 목표 90% 달성. 파일별로는 openapi.go 85.8% 만 미달이다.
- **검사기(check 7파일): 951/1341 = 70.9%** — 목표 미달. 보강 시험이 소유 증명 모양만 늘려 stmtcount·convention·sqlscan·coltypes 의 생존이 남았다(등가 판정을 하지 못했다).
- 판정 방법의 차이: `engine.go`·`openapi.go` 는 보강 시험(DB 불필요)을 먼저 돌리고 생존분만 기존 HEAD 시험으로 돌려 합집합을 냈다(그래서 "기존 시험만" 칸이 없다). `engine.go` 의 일부 판정은 `./route/internal/engine` 만 썼다. `config`·`openapi` 등 일부 보강 시험은 A·B 사이에 추가됐다. 마지막에 추가한 server·auth 시험 일부는 해당 생존분 재실행에 반영됐다.
- 환경: 공유 PostgreSQL 의 연결 슬롯 고갈(SQLSTATE 53300, 다른 사용자의 연결 포함)이 여러 번 났다. 도구는 그런 실행을 재시도하고 죽음으로 세지 않았다. 기존 "죽음" 중 실패 문구에 접속 오류가 있는 것은 0건이었다(문구는 첫 실패만 남아 완전한 검증은 아니다).

### 코어 생존 변이의 분류(코드를 읽고 판정 — 기계 증명은 아님)
- 등가·도달 불가로 판정: rules.go 9(ParseFloat bitSize 63/65, isInt 조합, jsonName·time 분기, size 의 마지막 반환), zone.go 2(타입 캐시·hasTime 과대 판정: 출력 동일), errors.go 2, errs.go 2, page.go 1(`>`/`>=` 가 같은 값), auth.go 6(난수 실패 경로, 기본값 대체 `<=0`→`<=1`, IDKind 상수값), config.go 14(시간대 캐시, nil 안전 조건, 이미 잘못된 설정에서만 갈리는 가드), openapi.go 대부분(도달 불가 오류 반환, 정렬: JSON 맵 출력은 어차피 정렬), server.go(코어 마이그레이션 파싱 오류, 채널 버퍼).
- **등가가 아닌데 남은 것**: server.go 의 `readyz` 2초·`Serve` 스키마 검사 5초 상수와 `cancel()` 삭제(시간 의존이라 시험하지 않음), engine.go `callerDir` 대체 경로·`checkLayout` 경계 일부, decode.go 의 본문 없는 라우트 청크 빈 본문 경계.

## 1.7 현재 HEAD 에서 T1~T7·T9 최종(이번 실행)

### T1 커버리지 (`-coverpkg=./...` 합산, 원본 HEAD → 패치 적용)
| 패키지 | 원본 HEAD | 패치 적용 |
|---|---|---|
| route/internal/engine | 90.0% (764/849) | 97.6% (829/849) |
| auth | 95.9% (93/97) | 99.0% (96/97) |
| config | 91.5% (118/129) | 99.2% (128/129) |
| page | 94.7% (36/38) | 100% (38/38) |
| errs | 95.2% (60/63) | 100% (63/63) |
| server | 93.3% (83/89) | 97.8% (87/89) |
| applog | 95.0% (76/80) | 100% (80/80) |
| app | 61.3% (65/106) | 61.3% (65/106) |
| app/internal/assemble | 71.4% (15/21) | 71.4% (15/21) |
| route/me | 93.3% (14/15) | 93.3% |
| route/public | 61.9% (13/21) | 합산 재측정 안 함(자체 패키지 시험만으로 81.0%; 시험은 표 측정 뒤 추가) |
| check/internal/checks(자체) | 84.7% | 86.6% |

- 85% 미달: app, assemble. `go test` 로는 `Main`·`serve`·`migrate`·`check` 위임·purgeLoop 가 덜 덮인다. 프로세스 경로는 `process.sh` 로 확인했으나 **이번에는 바이너리 커버리지를 재지 않았다**. 위험: 중간 — 기동 오류 분기와 10분 주기 청소(주기 상수라 시험 불가).

### T2 퍼징 (단계 C·D 에서 바뀐 코드, 각 3분, `-parallel 2`)
| 대상 | 실행 수 | 결과 |
|---|---|---|
| check FuzzSQLParsersNoCrash(단계 D 규약·DDL 파서 포함) | 248,895 | PASS |
| check FuzzWritesGenerated | 4,928,732 | PASS |
| engine FuzzRequestBody | 1,186,325 | PASS |
| config FuzzLoadServer(시간대 포함) | 3,803,342 | PASS |
| check FuzzOwnerProofGenerated | 1,331,799 | PASS |

패닉·시간 초과 크래시 0건, 새 코퍼스 실패 파일 0개. page·errs·auth·applog 파서는 코드가 그대로라 이전 세션 3분 결과(2절)에 의존한다(이번에는 시드만 실행). server 핸들러 퍼징도 이번에는 시드만 실행했다. 퍼징 속성은 알려진 결함 입력을 건너뛴다(`fuzz-inputs/`). 원문 로그 `fuzz-head.txt`.

### T3·T4 (실서버 재실행, 전부 통과)
보안 헤더 18경로 · CSRF 15조합×4메서드 · 세션 위조/kind 혼용/만료 경계/동시 폐기 · 에러 16종과 비밀 비노출(DB 단절 포함) · 원시 HTTP·본문 상한·Content-Type 34종 · slowloris(헤더 504ms/설정 500ms, 본문 1.00s/ReadTimeout 1s, 느린 연결 200개 중 정상 응답) · 405 Allow 일치(이것만 실서버가 아니라 프로세스 안 핸들러 시험). 차분 시험(kin-openapi)은 이번에 다시 만들지 않았다. 대신 결함 07·17·32 의 재현과 OpenAPI 전체 골든을 둔다. 응답 타입 건전성 속성 시험(968 모양)도 다시 만들지 않았다(결함 06 재현만 있음).

### T5 동시성·누수
- 보강 시험 포함 `-race -count=20`: applog·clock·config·errs·page·auth·server·route·route/me·route/routetest·route/internal/engine·app(209s)·assemble·apisurface·check·check/internal/checks **전부 통과, 간헐 실패·DATA RACE 0** (`t5-race20.txt`). route/public 은 그 시점에 시험이 없었다.
- 고루틴 누수(스택 비교, goleak 미사용): 남용 트래픽 30건 뒤 종료 시 코어 고루틴 잔존 없음. 예외는 결함 29.

### T6 장애 주입
- 자기 `application_name` 백엔드만 종료: `[503 503 200]`, 요청 중 단절 503, `/healthz` 200, 복구.
- statement_timeout 503, 풀 고갈(MaxConns 4, 12건) 200×2·503×10 후 복구, 연결 ≤4.
- **DB 무응답**(이전 미수행, `KnownBugQA135` 시험 안에서 확인): healthz 200, readyz 503(2.0s). 세션 조회 무응답(결함 35), 기동 정지(결함 36).
- 실제 바이너리 `process.sh <샘플>`: **16 PASS / 0 FAIL** (`process-run.txt`). 이중 SIGTERM+미완성 헤더: rc=1, 유예 2s, 출력 `context deadline exceeded`(결함 16).
- 하지 않은 것: TLS 앞단, HTTP/2, 실제 디스크·메모리 고갈, PG 재시작(서버 설정·타 연결 금지).

### T7 공개 표면
`internal/apisurface` 골든을 현재 HEAD 로 다시 만들었다(공개 패키지 25개, 추출기 자기시험 포함). 선언 줄: app 6 · app/apptest 8 · applog 9 · auth 30 · check 5 · clock 9 · config 30 · dbx 19 · dbx/dbxtest 12 · dbx/mysql 5 · dbx/mysql/mysqltest 6 · dbx/pg 4 · dbx/spi 10 · dbx/sqlite 5 · dbx/sqlite/sqlitetest 4 · errs 28 · migrate 7 · page 10 · route 12 · route/me 9 · route/public 11 · route/routetest 12 · route/routetest/fake 1 · server 8 · sqlcstd 4.
단계 D 가 `dbx/spi` 분리와 "프로젝트 import 금지"(check)로 server·applog 를 관리하지만 Go 수준에서는 여전히 공개 패키지다. `route/routetest/fake`(시험 샘플)는 internal 후보로 남는다. "추가 후 실패" 확인은 이전 세션에서 했고 이번에는 추출기 자기시험만 돌렸다.

### T9 시험 품질
- 고침(패치 포함): `engine_test.go` 의 `json.Unmarshal` 오류 무시 3곳, `server_test.go` 의 죽은 코드 2줄.
- 남김: `app_test`·`server_test` 의 sleep 폴링, `dbx/sqlite` 시험의 sleep(QA-2 범위), `freePort` TOCTOU. 20회 반복에서 실패 없음.
- 약한 단언의 증거(T8 "기존 시험만"): errors.go 53.6%, config 52.3%, decode 64.2%, coltypes 64.2%, rules 67.3%, auth 69.0%, errs 69.2% — 기본값·상태 코드·경계값을 고정하지 않는다.
- 표준 시험 묶음: 단건 IDOR 은 잡고(메타 시험 `TestQA1_SuiteCatchesIDOR`), 목록 유출은 못 잡는다(31).

## 2. 항목별 수행 결과(이전 세션)

공통 환경: Go 1.27.3, PostgreSQL 로컬 `malgngo_test`, GOMAXPROCS=3. 기준선: HEAD 의 전체 시험 통과(약 17초). 원본 저장소는 수정하지 않았다.

### T1 커버리지 [이전 실행]

전체 시험 합산(`-coverpkg=./...`). "후"는 QA 시험 추가 뒤, "+bin"은 `-cover` 로 빌드한 샘플 바이너리의 프로세스 시험 합산.

| 패키지 | 전 | 후 | +bin |
|---|---|---|---|
| route/internal/engine | 89.7% (715/797) | 95.9% (764/797) | 95.9% |
| auth | 95.9% (93/97) | 99.0% (96/97) | 99.0% |
| config | 91.9% (102/111) | 100% (111/111) | 100% |
| page | 94.7% (36/38) | 100% (38/38) | 100% |
| errs | 93.7% (59/63) | 100% (63/63) | 100% |
| server | 93.3% (83/89) | 96.6% (86/89) | 96.6% |
| app | 60.0% (57/95) | 67.4% (64/95) | 83.2% (79/95) |
| app/internal/assemble | 72.7% (16/22) | 81.8% (18/22) | 81.8% |
| applog | 93.8% (75/80) | 100% (80/80) | 100% |
| route/me | 93.3% (14/15) | 100% | 100% |
| route/public | 61.9% (13/21) | 100% | 100% |
| check/internal/checks(자체 패키지) | 82.9% | 85.2% | - |

85% 미달은 app(83.2%)과 assemble(81.8%). app 의 남은 분기는 `purgeLoop` 주기 본문(10분 상수라 시험 불가, QA1-29)과 I/O 오류 반환.

### T2 퍼징 [이전 실행]

대상당 3분, `-parallel 2`. **패닉·무한루프·메모리 폭발 크래시 0건.**

| 패키지 | 대상 | 실행 수 |
|---|---|---|
| engine | FuzzRequestBody | 1,461,094 |
| engine | FuzzQueryAndPath | 3,273,326 |
| engine | FuzzQA1ValidateTag | 603,271 |
| page | FuzzDecodeCursor | 18,537,872 |
| config | FuzzLoadServer(속성 수정 후 재실행) | 10,630,705 |
| applog | FuzzResolveIP(속성 수정 후 재실행) | 8,988,938 |
| applog | FuzzMasked | 9,221,410 |
| errs | FuzzComposeErrors | 24,521,814 |
| auth | FuzzBindIDInt64 | 5,397,881 |
| server | FuzzServerHandler | 3,412,425 |
| check | FuzzWritesGenerated | 4,735,836 |
| check | FuzzOwnerProofGenerated | 1,271,610 |
| check | FuzzSQLParsersNoCrash | 249,995 |
| 합계 | 13 대상 | 92,306,177 |

- config·applog 의 첫 3분 실행은 FAIL 이었다. config 는 시험 속성의 오탐(짧은 비밀 문자열이 출력의 필드 이름과 우연히 일치). applog 는 remote 존 문자 `"::%\x00"`(QA1-27 계열)이었다.
- 사전 짧은 실행이 속성 위반으로 찾은 것: 커서 `e30`·개행 별칭(11), 맨 Kind 원인 Wrap(05, errs ops=[55 55 38 48]), ctx 에러 Is(18), `max=Inf` float32 태그의 OpenAPI 실패(19), 검사기 `'--'` 리터럴(20, FuzzWritesGenerated seed#2).
- 알려진 결함 입력은 퍼징 속성에서 제외했었다(NaN 쿼리, NaN/Inf 태그, `'--'`·`'/*'` 리터럴, 존 IP, 맨 Kind 원인).
- **코퍼스 파일 유실**: testdata/fuzz 산출물은 속성 수정 때 지웠고 스크래치도 삭제됐다. 입력은 위 설명으로만 남는다.

### T3 차분·속성 [이전 실행]
- 계약=동작(kin-openapi VisitJSON): 57 타입×태그, 값 543건에서 불일치 66건(`["abcdef"]` 추가 뒤 68건). email·uuid format 은 라이브러리가 검증하지 않아 생긴 인공물이다. 실질 부류: 슬라이스 규칙 번짐(17), non-nullable 필드가 `null` 을 런타임 수락, required 문자열의 비어있지 않음이 스키마에 없음, 정수 오버플로·`1e1` 은 스키마가 더 느슨, float32 반올림.
- 응답 타입 검사 건전성: 968 모양 중 309 통과, 반례 138건 전부 포인터 계열(06). 태그 있는 정의 타입 변환 우회는 문서화된 한계.
- 응답 제로 값: 어긋난 필드 5개(`[]string`, `[]struct`, `map`, `*struct`, `,string` int64).
- 에러 매핑: 엔진 18종, 실서버 17종에서 상태·봉투·로그 수준 일관, 상태 0 없음, 내부 문구 비노출. `Join` 안에 종류가 있으면 그 종류.
- 비밀 비노출: 요청 15경로(200~503, 패닉)와 DB 단절에서 세션 ID·Authorization·API 키·쿼리 비밀·본문 비밀이 응답과 로그에 없음. 설정 오류·DB 접속 실패 출력에 DSN 비밀번호 없음(프로세스 시험).

### T4 보안 [이전 실행]
실서버(`assemble.Build` + TCP) 기준 통과:
- 보안 헤더 5종+X-Request-ID: 19개 경로(200·401·404·405·413·415·400·403·500·패닉·healthz·readyz·307·HEAD). 파서 단계 응답은 예외(23).
- CSRF: Origin/Sec-Fetch-Site 조합 약 16종 × POST/PUT/PATCH/DELETE. 스킴 불일치만 실패(22).
- 세션: 위조·잘린·4000자·유니코드 ID 14종 401, staff 세션을 user 쿠키로 → 401, 유휴·절대 만료 경계(fake clock), 폐기 후 재사용 401, RevokeUser 범위, 동시 60건+폐기에서 200/401 만.
- 원시 HTTP 32종: 501 외 5xx 없음, 응답 분할 없음, CL 중복 400, 초대형 헤더 431. `OPTIONS *` 는 200(보안 헤더 없음).
- slowloris: 헤더 정지 512ms(설정 500ms), 본문 정지 1.00s(ReadTimeout 1s), 유휴 keep-alive 정리, 느린 연결 200개 중에도 정상 응답.
- 본문 상한·Content-Type 17종(청크 초과 413, charset latin1·jsonx·중복·압축 415).
- ClientIP 결정적 행렬 21종 통과. 405 Allow 가 등록 메서드 집합과 일치, CORS 허용 헤더 없음.

### T5 동시성·누수 [이전 실행]
- 기존 시험 `-race -count=20`: 전 패키지 통과.
- QA 시험 포함 최종 `-race -count=20`: 16개 패키지 통과, 플레이크·DATA RACE 0. 소요: auth 26s, route 78s, engine 60s, server 22s, app 431s, check/checks 164s, 나머지 7s 이하.
- `-shuffle=on -count=3`: 통과(순서 의존 없음).
- 고루틴 누수(자작 스택 비교, goleak 미사용): 끊김·패닉·기한 초과·부분 요청 30건 후 서버 종료 → 코어 고루틴 잔존 없음. 예외는 29.
- 동시 48×60 요청 교차 오염 없음, 동시 OpenAPI 생성 결정적.

### T6 장애 주입 [이전 실행]
- 자기 `application_name` 백엔드만 종료: 직후 `[503 503 200]`, 요청 중 단절 503, 쿠키 붙은 `/healthz` 200, `/readyz` 복구.
- 풀 고갈(MaxConns 2, 3초 쿼리 8건, 요청 기한 1.5s): 503×8, 복구, 연결 수 ≤2.
- statement_timeout 1s: 503 `unavailable`, 1.18초.
- 실제 바이너리 `process.sh`: 21 PASS/0 FAIL — 사용법 rc=1, 설정 오류 일괄 보고, 출력에 비밀 없음, prod 기본 시크릿 거부, DB 불가 즉시 rc=1, migrate 전 serve 거부, migrate 멱등, readyz 200, 401, 포트 충돌 rc=1, SIGTERM rc=0, check·openapi 하위 명령. 이중 SIGTERM+미완성 헤더: 2.05초(유예 2s) 뒤 rc=1, 출력 `context deadline exceeded`.
- 스키마 버전 경계: DB 0~4 × MinCompatible 0~3 (앱 최대 3) 전수 통과.
- 환경 주의: 시험·변이를 병렬로 돌릴 때 공유 PG 연결 슬롯 고갈(SQLSTATE 53300)이 났다. 이것이 변이의 거짓 "죽음"을 만들 수 있어 도구에 재시도를 넣었다.

### T7 공개 표면 [이전 실행]
- `internal/apisurface`(go/parser 기반 골든 + 추출기 자기시험) 구현. `clock` 에 공개 함수를 임시로 더하면 실패함을 확인.
- 당시 공개 패키지 20개의 선언 줄 수: app 6, apptest 8, applog 9, auth 30, clock 6, config 28, dbx 28, dbxtest 5, dbx/pg 4, errs 28, migrate 7, page 10, route 12, me 9, public 11, routetest 12, routetest/fake 1, server 8, sqlcstd 1, check 5.
- internal 후보: `server`, `migrate`, `applog`, `dbx/pg`, `dbx` 의 엔진측 API(Engine·Core·Row·Rows·Session·Runner·New 등), `route/routetest/fake`, `auth.Manager` 계열 일부.
- apidiff 는 오프라인에서 의존 모듈이 없어 빌드 실패.

### T8 변이 [이전 실행, 일부 미완]
자작 AST 변이기(연산자: 비교 경계·반전, &&/||, +/-, 정수 ±1, true/false, if→false/true, 호출문 삭제, case 본문 삭제, return err→nil, bool 반환 반전). 컴파일 실패는 제외. 표기: 죽음/생존/무효.

초기(기존 시험 + 초기 QA 시험 소수):
| 파일 | 결과 | 사멸률 |
|---|---|---|
| page | 30/12/4 | 71.4% |
| errs | 45/20/4 | 69.2% |
| config.go | 87/84/18 | 50.9% |
| secret.go | 8/0/0 | 100% |
| applog | 40/17/15 | 70.2% |
| auth | 70/32/19 | 68.6% |
| engine/errors.go | 17/11/4 | 60.7% |
| engine/typecheck.go | 40/10/11 | 80.0% |
| engine/rules.go | 138/27/22 | 83.6% |
| engine/decode.go | 228/66/53 | 77.6% |

(engine 4개 파일의 초기값은 QA 시험 일부가 이미 들어간 상태이고, DB 슬롯 고갈에 의한 거짓 죽음이 섞였을 수 있다.)

시험 보강 후:
| 파일 | 결과 | 사멸률 | 생존(파일 줄 번호) |
|---|---|---|---|
| page | 37/5/4 | 88.1% | 18(상수 20→21·19), 35, 72×2. 이후 상수 고정·커서 512 경계 시험 추가(재실행 못 함) |
| errs | 63/2/4 | 96.9% | 140, 157(등가) |
| config.go | 157/14/18 | 91.8% | 37, 46, 62, 228, 240×5, 243×5. 이후 시험 추가 |
| applog | 57/0/15 | 100% | 없음 |
| auth | 93/9/19 | 91.2% | 38, 81, 110, 113, 144, 145, 164, 171, 172. 이후 시험 추가 |
| errors.go(생존분 재실행) | 누적 26/28 | 92.9% | 46, 64 |
| typecheck.go(생존분) | 누적 47/50 | 94.0% | 남은 3개의 줄 번호는 **유실**(직전 라운드 생존: 28, 37, 47, 73) |
| rules.go(생존분) | 누적 152/165 | 92.1% | 남은 13개 줄 번호 **유실**(직전 라운드: 43×2, 89, 110×2, 114×3, 127×2, 131×2, 140×2, 159, 197, 201, 225, 227, 230, 261) |
| decode.go(생존분, 구 도구) | 누적 263/294 | 89.5% | 이후 최신 시험 재실행은 **미완** |
| check/queries.go | 62/10/3 | 86.1% | 목록 **유실** |

**미완**: engine.go(44/201 진행 중 중단), openapi.go(미실행), server.go(최종 라운드 결과 유실. 초기 라운드는 97개 중 48개 진행 중 중단), check 의 sqlscan·ownership·coltypes(결과 유실). 전체 사멸률 90% 달성 여부는 **미확정**.

### T9 시험 품질 [이전 실행]
- engine_test 의 `json.Unmarshal` 오류 무시 3곳, server_test 의 죽은 코드 2줄을 고쳤다(당시 패치는 유실됐고 이번에 다시 고쳐 3절 패치에 넣었다).
- app_test·server_test 의 `time.Sleep` 폴링 2곳(반복 실행에서 플레이크 없음). app_test `freePort` 는 닫고 재사용하는 TOCTOU 위험(관측된 실패 없음).
- 표준 시험 묶음: 단건 IDOR 은 잡는다(메타 시험 PASS). 목록 유출은 못 잡는다(31).
- 변이 초기값이 약한 단언의 증거다: 기본값·상태 코드·상수를 고정하지 않음(config 50.9%, errs 69.2%, auth 68.6%).

## 3. 패치와 보존 파일 (`qa1-malgngo-core-20261201/`)

- **`0001-core-QA-1-knownbug.patch`** — `format-patch` 1개, 74파일(+7,199/−7). **운영 코드 변경 없음**: 시험, 골든(`internal/apisurface/testdata`, `route/internal/engine/testdata`), 시험 전용 픽스처(`app/internal/qafixture`·`vulnfixture`, sqlc 흉내 패키지에 타입 2개), 기존 시험 2개의 단언 보강.
- 적용(코어 HEAD `4135859` 에서): `git am <경로>/0001-core-QA-1-knownbug.patch`
- 검증(원본의 새 클론에 적용): gofmt·vet(태그 포함) 깨끗, `go test ./... ./check/...` 전부 통과, 건너뛴 시험 0(마지막 route/public 시험 추가 전 클론에서 확인), 샘플 시험 통과(같은 시점의 패치).
- 재현: `MALGNGO_TEST_ENGINES=pg,sqlite go test -tags knownbug -run KnownBug ./route/internal/engine ./errs ./auth ./applog ./config ./app` 와 `(cd check && go test -tags knownbug -run KnownBug ./internal/checks)` — 시험 40개 모두 FAIL(`knownbug-run.txt`). `KnownBugQA136` 은 30초 걸린다. 결함을 고치면 해당 시험을 태그 없는 파일로 옮긴다.
- 의도한 변경 시 골든 갱신: `UPDATE_API=1 go test ./internal/apisurface`, `UPDATE_OPENAPI_GOLDEN=1 go test -run QA1_OpenAPI ./route/internal/engine`.
- 시험 시간 영향: `go test -p 2 ./... ./check/...` 약 12초 → 약 21초(증가분 대부분 app 의 실서버·장애·slowloris·메타 시험). 검사기 `TestQA1_SuiteCatchesIDOR` 는 하위 `go test` 를 부른다.
- 주의: app 실서버 시험은 PG 연결을 쓴다. 공유 PG 의 연결 슬롯이 부족하면(53300) 실패한다(`startLive` 풀은 4개). 시간 기반 단언(slowloris 상한 2.5~3.5s)은 과부하 장비에서 흔들릴 수 있다.
- 기타: `files/`(패치와 같은 파일의 `.go.txt` 사본), `modified-tracked.diff`, `mutation/`, `fuzz-inputs/`, `fuzz-head.txt`, `t5-race20.txt`, `process.sh`, `process-run.txt`, `knownbug-run.txt`.

## 4. 코어 안정성 종합 의견

**실행으로 확인한 보장**
- 핸들러에 닿는 응답의 보안 헤더·상관 ID, JSON 에러 봉투(예외: CSRF 403·리다이렉트·net/http 파서 단계 — 15·09·23).
- CSRF 차단(예외: 스킴 22), 세션 위조·kind 분리·유휴/절대 만료·폐기, 연결 **단절**에 대한 fail-closed 와 복구.
- 시험한 경로에서 비밀값이 응답·로그·설정 오류 출력에 없음.
- 서버의 헤더·본문 타임아웃. 퍼징 크래시 0(이전 세션 9,230만 회 + 이번 1,150만 회). race 20회 반복 통과.
- 코어 보안·계약 파일의 시험 강도: 변이 93.3%(보강 시험 포함). 기존 시험만으로는 측정한 파일 대부분이 52~79% 였다(applog~zone 범위, secret.go 만 100%. engine.go·openapi.go 는 기준선 없음).

**약하거나 깨진 것 — 배포 확대 전에 고칠 순서 제안**
1. **가용성**: DB 무응답 때 인증 요청이 응답을 받지 못한다(35). 기동도 멈춘다(36).
2. **정확성(기본 설정)**: 표시 시간대 정규화가 9999년 시각에서 500, 1908년 이전·제로 값에서 52초 오차(37). 단계 D 의 새 코드라 가장 최근에 생긴 위험이다.
3. **검사기의 보안 판정**: 자기 조인(34)·`'--'` 리터럴(20)이 소유 증명을 속이고, 표준 시험 묶음은 목록 유출을 못 본다(31). 검사기 변이 70.9% 로 시험도 약하다. **"검사기가 통과했으므로 소유 격리가 된다"는 보장은 성립하지 않는다.**
4. **보안 기본값**: 인증 성공 응답의 no-store(04), NaN 검증 우회(01), null 원소(03).
5. **API 계약**: OpenAPI 와 런타임이 어긋난다(07·17·32).

**미확인**: TLS·HTTP/2, 리눅스에서의 시간대 이름 판정(38), 처리량·지연, MySQL, 실제 직렬화 충돌·교착(QA-2), check 의 `typed.go`·`imports.go`·`project.go`·`misc.go` 변이(대상에서 뺐다), 변이 생존분의 등가 판정은 사람이 읽은 판단이다.

## 5. 하지 못한 것·한계
- check 모듈 변이 목표(90%) 미달: 70.9%. `sqlscan`(188 생존)·`convention`(59)·`coltypes`(55)·`stmtcount`(49)의 생존을 죽이는 시험은 쓰지 않았다. 생존 목록은 `mutation/survivors.tsv`.
- `openapi.go` 85.8% 로 파일 단위 목표 미달(남은 20개는 대부분 도달 불가 오류 반환·정렬).
- 이전 세션에만 있던 차분 시험·응답 타입 속성 시험·퍼징 일부 대상(`FuzzQA1ValidateTag`)은 다시 만들지 않았다.
- app·assemble 커버리지 85% 미달.
- 환경: 변이를 중간에 강제 종료한 실행의 시험 스키마가 `malgngo_test` DB 에 남았을 수 있다. `dbxtest` 형식(`t_<시각>_<난수>`)은 다음 시험이 30분 뒤 지운다. 이전 세션이 남긴 옛 형식 스키마는 내 것인지 구분할 수 없어 지우지 않았다. 샘플 프로세스 시험 스키마는 스크립트가 지웠다.
