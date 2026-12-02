# malgngo-core 동결 전 플랫폼 기능 설계안 — 로그인·가입·비밀번호 해시·속도 제한·감사·외부 호출·취약점 스캔

- 작성: 2026-12-02, 설계·근거 조사만(코드·저장소 수정 없음)
- 읽은 기준: 코어 HEAD `6f4d767`(G-8, MySQL 제거 중), sample HEAD(아래 확인 시점), DESIGN.md(510줄), 감사·QA·일관성 실험 기록
- 표기: **[확인]** = 코드·문서·명령으로 본 것, **[측정]** = 이 기계(Apple Silicon 10코어, Go 1.27.3)에서 잰 값, **[추측]** = 근거가 간접적인 것, **[미확인]** = 확인하지 못한 것
- 실험은 모두 `mktemp -d` 아래 복제본(`.../scratchpad/designdnHS/`)에서 했다. /Users/hopegiver/workspace 아래에서 고친 파일은 이 문서 하나다.

---

## 0. 요약 (권고)

| 항목 | 권고 | 갈림(대표 확인) |
|---|---|---|
| 로그인 구현 주체 | **코어가 표준 라우트와 처리 전체를 제공**(A-1 안 a). 프로젝트는 `app.Spec.Auth` 선언만 한다. 세션 발급 함수는 계속 공개하지 않는다 | — |
| 자격 증명 저장 | **코어 소유 표 `core_accounts`**(로그인 ID·해시·상태). **사용자 ID 도 코어가 만든다**(Int64 앱은 identity/AUTOINCREMENT 정수, String 앱은 uuid). 프로젝트 표는 그 ID 를 소유 컬럼(`user_id`)으로만 쓴다 | DESIGN 16장 D "`users` 는 프로젝트 소유, 코어는 문자열 ID 만 안다"를 뒤집는다 → **결정 1** |
| 가입 직후 프로필 | 첫 범위는 **훅 없음**. 프로필은 평범한 `me` 자원(소유 컬럼 `user_id`)으로 가입 뒤에 만든다. 같은 트랜잭션 훅은 동결 후 추가해도 호환이 깨지지 않는 자리(`Spec.Auth` 의 선택 필드)로 남긴다 | **결정 5** |
| `credential:`·`ByCredential` | 로그인이 코어로 가면 쓰는 곳이 없어진다. **동결 전에 제거**(동결 후 다시 넣는 것은 추가라 호환 유지, 동결 후 빼는 것은 깨짐) | **결정 4** |
| 해시 | **argon2id**(m=19 MiB, t=2, p=1, PHC 문자열 형식) + 동시 해시 수 제한. 새 외부 의존 `golang.org/x/crypto v0.59.0`(모듈 캐시에 있어 오프라인 추가·빌드 **[확인]**). 대안은 표준 `crypto/pbkdf2`(의존 0) | **결정 2** |
| 가입 시 중복 | 이메일 인증이 없으면 가입에서 계정 존재를 숨길 수 없다. 첫 범위는 **409 + 강한 속도 제한**으로 받아들이고 DESIGN 12장 문구를 고친다 | **결정 3** |
| 속도 제한 | 고정 창(fixed window). 서비스형(PostgreSQL)은 `core_rate_limits` 한 문장 UPSERT, 장비형(SQLite)은 프로세스 메모리. 로그인은 IP·계정+IP·계정 세 키, 공개 라우트 전체는 IP 별 기본값. 429 + `Retry-After` | 수치 → **결정 7** |
| 감사 | 인증 사건은 코어가 자동 기록. 업무 사건은 `tx.Audit(ctx, dbx.AuditEntry{…})` 한 모양(→ 감사가 있는 변경은 언제나 `Tx`). 행위자·IP·요청 ID 는 코어가 채우고 프로젝트가 넣을 수 없다. **동결 후 추가 가능** | — |
| 외부 HTTP | 코어 `adapters.New(adapters.Config{…})` 가 **불투명 `*adapters.Client`** 를 준다(`*http.Client` 를 넘기지 않는다: 필드를 바꿔 보호를 끌 수 있으므로). 연결 시점 IP 검사(DNS 재바인딩 차단)·호스트 허용 목록·https·리다이렉트 재검증·타임아웃·응답 상한·멱등 요청만 재시도. **동결 후 추가 가능**(단 `check` 강화 2건은 동결 전) | — |
| 취약점 스캔 | `govulncheck` 를 게이트에 넣는다. 도구는 모듈 캐시에서 오프라인 빌드 **[확인]**, 취약점 DB 는 네트워크(`vuln.go.dev`) 필요 — 이 기계에서는 닿았다 **[확인]**. 완전 오프라인은 `-db file://` 미러(미시험). Go 1.27.4 툴체인은 darwin-arm64 가 모듈 캐시에 이미 있어 `GOTOOLCHAIN=go1.27.4` 가 오프라인으로 동작 **[확인]** | — |

**동결 전 필수**: H-0(툴체인·스캔), H-1(해시), H-2(속도 제한), H-3(계정·인증 라우트·`Spec.Auth`·HTTP 계약), H-4(check 금지 규칙·`credential` 제거·문서). **동결 후 추가 가능**: H-5(감사 `tx.Audit`), H-6(외부 HTTP `adapters`), 이메일 인증·비밀번호 재설정·계정 삭제·가입 훅·관리자 2단계 인증.

**크기 추정 [추측]**: 코어 비시험 코드 21,146줄 **[확인]** → 약 +2,200줄(+10%), 시험 +3,000~4,000줄. 암호·세션은 틀리면 치명적인 새 결함 표면이고, 공격 시험 목록(A-6)을 단계마다 먼저 쓴다.

---

## 1. 현재 상태 [확인]

### 1.1 DESIGN.md 의 "(구현 전)" 항목 전부 (줄 번호는 DESIGN.md)

| 영역 | 항목 (줄) |
|---|---|
| 대상 | `admin` 대상·역할·자동 감사(84, 101, 306, 410, 412), `webhooks` 대상·서명 검증·원문·멱등(87, 101, 125 모르는 필드 허용, 138~148, 384) |
| api | `Raw` 핸들러·`Download`·`Upload`·**로그인 API**(133), `route.Audited`·`route.Timeout` 옵션(103), `Raw` 사용처 스냅샷(406), 업로드·내려받기 라우트별 기한 상향(380), 업로드·내려받기 기본값(383) |
| 소유권 | **가입(새 사용자 INSERT, `Unscoped`)은 `api/public` 이 부를 수 없어 로그인·가입 설계에서 정함**(296) |
| model·dbx | `tx.Audit()`·`tx.Event()`(209, 346), 같은 트랜잭션 감사 목록(235), SAVEPOINT(226) |
| 외부 호출 | `platform/adapters` 틀(68, 151), **`http.Client` 생성자(SSRF 차단·호스트 허용 목록·타임아웃·응답 크기 상한·재시도)**(76, 335, 382) |
| 작업 | `core/jobs`·worker 실행·정지(151, 336, 363, 366, 396) |
| 보안 기본값 | **관리자 2단계 인증**(374), **비밀번호 해시·로그인 시도 제한**(375), **속도 제한·감사의 클라이언트 IP 사용**(377), 암호화 키 ID(385), **감사**(387), **속도 제한(`core_rate_limits`, 서비스형 공유 / 장비형 메모리)**(388), **`govulncheck`**(389, 414) |
| 코어 표 | `core_audit_log`·`core_jobs`·`core_webhook_events`·`core_rate_limits`·`core_login_attempts`(356), 감사 추가·조회만(360) |
| 운영 | SQLite 백업(354), SQLite·MySQL 기동 시 마이그레이션 자동 실행(247), `deprecated-usage` 검사, `shared-read` 실DB 시험(16장 B) |
| 시험 | 로그인 라우트가 없어 종단 간 시험이 세션 행을 DB 에 직접 넣음(441), 시나리오 ①②④⑤ 미실시(447) |

이번 설계 범위는 굵게 표시한 것이다. Go 1.27.3 표준 라이브러리 취약점은 문서에 없고 이번에 확인했다(5장).

### 1.2 코드에서 확인한 사실 (설계의 전제)

1. **핸들러는 `ResponseWriter` 를 받지 않는다**(`route/internal/engine/engine.go` `Add`: `h(ctx, sess, in) (Resp, error)`). 그래서 지금 구조로는 프로젝트 핸들러가 쿠키를 쓸 수 없다. 로그인은 코어가 응답을 쓰는 라우트여야 한다.
2. **세션 관리자는 이미 로그인에 필요한 동작을 갖고 있다**(`internal/auth/auth.go`): `Issue`(32바이트 난수, DB 에는 SHA-256 만), `Rotate`(요청 쿠키의 이전 세션 폐기 후 새 ID — 세션 고정 방지), `Login`(Rotate + `Set-Cookie` + `no-store`), `Logout`, `RevokeUser`(kind 범위), `Purge`, 유휴·절대 만료, 조회 DB 오류 503. 쿠키는 `HttpOnly`·`SameSite=Lax`·Secure 이면 `__Host-`. 빠진 것은 **비밀번호 확인과 라우트**뿐이다.
3. **CSRF 는 쿠키 유무와 무관하게 모든 비안전 메서드에 걸린다**(`internal/server/server.go` `csrf`: `http.CrossOriginProtection` + `Sec-Fetch-Site` 없는 요청의 `Origin` 스킴 비교). 따라서 세션 전인 로그인 요청도 교차 출처 POST 는 403 이다(로그인 CSRF 방어가 이미 있다). 비브라우저 클라이언트(Origin·Sec-Fetch-Site 없음)는 통과한다.
4. **sample 은 이미 `users`(email UNIQUE, `password_hash`)·`UsersGetByCredential`·`UsersInsertUnscoped` 를 갖고 있지만 라우트가 없다.** `UsersGet` 은 `SELECT *` 라 `password_hash` 를 돌려준다(응답에 실리면 유출 — 지금은 라우트가 없어 무해) — 프로젝트 표에 해시를 두는 안의 위험을 보여 주는 실례다.
5. **시험은 사용자 행 없이 세션만 만든다**(`apptest.App.Login(t, "1")` → `auth.Issue`). `core_sessions.user_id` 에는 외래 키가 없다. 코어 소유 계정 표를 두어도 표준 시험 묶음의 방식은 그대로 쓸 수 있다.
6. **`check` 의 해시 라이브러리 금지 목록에 표준 `crypto/pbkdf2`(Go 1.24+)가 없다**(`check/internal/checks/imports.go:53`: `x/crypto/{bcrypt,argon2,scrypt,pbkdf2}`, `crypto/md5`, `crypto/sha1`). 지금 프로젝트는 표준 PBKDF2 로 비밀번호를 직접 해시할 수 있다 — 규칙 사이의 빈틈의 한 예다.
7. **`http-usage` 는 `*http.Client` 를 "주입받으라"고 안내한다**(`typed.go:143,148`). 즉 지금 문구는 `*http.Client` 를 돌려주는 생성자를 전제한다. 이 설계는 불투명 타입을 권하므로 문구·규칙을 함께 바꾼다(D 장).
8. `errs.RateLimited`(429, `rate_limited`)는 이미 닫힌 집합에 있다(`errs/errs.go:29,70`). 새 에러 종류는 필요 없다.
9. 클라이언트 IP 해석(`applog.ResolveIP`, 신뢰 프록시 `APP_TRUSTED_PROXIES`)이 이미 있어 속도 제한·감사가 그대로 쓴다.
10. 공개 표면 골든(`internal/apisurface/testdata/api/*.txt`)이 공개 식별자를 고정한다. 새 식별자는 여기에 한 줄씩 늘어난다.

### 1.3 교훈 (감사·QA·실험 기록에서)

- **결함은 "정책을 프로젝트가 우회할 수 있는 표면"과 "규칙 사이의 빈틈"에서 나왔다.** 예: 최종 감사 F-02 — `unscoped` 검사가 `deps` 층을 보지 않아 `Unscoped` 메서드를 `deps` 래퍼로 감싸면 `api/me` 가 부를 수 있었다. O-03 — 소유 인자의 값 출처를 아무도 강제하지 않았다. 그래서 이 설계의 기본 태도는 **"세션 발급·비밀번호 확인·행위자 기록은 프로젝트에게 부품으로 주지 않는다"** 다. 부품을 주면 그 부품을 감싸는 래퍼·순서 오류가 새 빈틈이 된다.
- **정답 한 벌과 검사기 메시지가 있는 곳은 100% 수렴했고, 샘플에 선례가 없는 패턴에서 갈렸다**(일관성 1차 분석 6장). 3차 홀드아웃에서는 **코어 규칙이 정상 요구를 막은 곳에서 3명이 3가지 우회를 만들었다**(3차 요약 0장). → 로그인은 "프로젝트가 할 일이 거의 없는" 형태여야 하고, 막는 규칙(예: 비밀번호 열 금지)에는 반드시 대신하는 정답(코어 계정)이 있어야 한다.

---

## 2. A. 로그인·가입·로그아웃·비밀번호 변경

### A-1. 누가 구현하나

| 기준 | (a) 코어가 라우트·처리 전부, 프로젝트는 선언만 | (b) 코어는 부품(검증·세션 발급)만, 프로젝트가 핸들러 작성 | (c) 중간: 코어 라우트 + 프로젝트 저장 훅(조회·생성) |
|---|---|---|---|
| ① 보안 | 높음. 열거 방지·고정 방지·속도 제한·감사·쿠키를 한 곳에서 시험 | 낮음. "비밀번호 확인 없이 세션 발급", 실패 응답 차이, 제한 누락을 프로젝트마다 다시 막아야 함. 세션 발급 함수 공개 자체가 우회 표면 | 중간. 훅이 해시를 저장·반환하므로 해시 열 노출(`SELECT *`)·정규화 불일치가 프로젝트 몫 |
| ④ 일관성 | 최고. 모든 프로젝트의 URL·본문·에러가 같다 | 낮음. 1~3차 실험상 선례 없는 곳은 갈린다 | 중간. 훅 구현(쿼리·정규화·트랜잭션)이 갈린다 |
| ② AI 속도 | 선언 한 줄 | 핸들러·쿼리·시험 수백 줄 | 훅 2~4개 |
| ③ 확장성 | 코어가 기능을 넣어야 확장(재설정·이메일 인증 등). 선택 필드·훅을 동결 후 추가 | 자유롭다 | 훅 시그니처가 동결 대상이 되어 바꾸기 어렵다 |
| 공개 표면 | `Spec.Auth` 와 상수 몇 개 | 세션 발급·해시·검증 함수 | 훅 인터페이스 + 제네릭 타입 |
| 오용 가능성 | 거의 없음 | 높음 | 중간(훅에서 `Unscoped` 가 필요해 소유권 규칙 3 과 충돌 — 아래) |
| `check`·`routetest` 검증 | 코어 시험이 행동을 고정, `routetest` 는 연결만 확인 | 프로젝트마다 공격 시험이 필요하나 기계가 확인할 수 없음 | 훅 구현마다 시험 필요 |

(c) 의 구조적 문제 [확인]: 가입 훅은 새 사용자 INSERT(`Unscoped`)를 해야 하는데, 훅을 등록하는 자리(`api/public/auth` 또는 `api` 루트·`deps`)는 소유권 규칙 3 에 따라 `Unscoped` 를 참조할 수 없다. 예외 층을 하나 더 만들면 그 층이 F-02 같은 래퍼 우회의 새 자리가 된다.

**권고: (a).** 세션 발급은 지금처럼 코어 내부에 두고, 비밀번호 확인과 세션 발급을 한 함수 안에 묶어 어느 쪽도 따로 부를 수 없게 한다. "코어가 하지 않고 프로젝트에 맡기는 편이 나은 것"은 **프로필·약관 동의 같은 업무 데이터**다 — 그것은 평범한 `me` 자원으로 프로젝트가 만든다(A-2).

### A-2. 사용자·자격 증명 저장

| 안 | 내용 | 장점 | 단점 |
|---|---|---|---|
| (i) **코어 소유 `core_accounts`, 사용자 ID 도 코어가 생성** | 로그인 ID·해시·상태를 코어 표에. 프로젝트는 ID 를 소유 컬럼 값으로만 씀 | 해시가 프로젝트 쿼리에 절대 닿지 않음(`core_` 예약 접두어 규칙이 이미 막음 [확인]). 가입에 `Unscoped` 불필요. 같은 일의 방법이 하나 | DESIGN 16D 결정 변경. 프로젝트 표에서 `core_accounts` 로 외래 키를 걸 수 없음(마이그레이션의 `core_` 객체 금지 [확인]) |
| (ii) 프로젝트 `users` 표(`credential:`)에 해시 열, 코어는 훅으로 조회·저장 | 현재 sample 모양 | 프로젝트가 사용자 표를 자유롭게 설계 | 해시 노출(`SELECT *`), 정규화 불일치, `Unscoped` 층 예외 필요, 훅 시그니처 동결 |
| (iii) 코어가 자격 증명만, 사용자 ID 는 프로젝트 `users` 가 생성 | 가입 때 프로젝트 INSERT + 코어 INSERT 를 한 트랜잭션에 | 프로젝트가 ID 체계를 정함 | 가입 훅이 필수가 되어 (c)의 문제가 그대로 돌아옴 |

**권고: (i).**

- **표(서비스형, PostgreSQL)** — 코어 마이그레이션 `0002_core_accounts.up.sql`(SQLite 방언 별도, 번호·이름 같음):
  ```sql
  CREATE TABLE core_accounts (
      id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,  -- Int64 앱의 사용자 ID
      uid           text   NOT NULL UNIQUE,      -- 세션·프로젝트가 보는 사용자 ID 문자열(Int64 앱은 id 의 십진, String 앱은 uuid)
      kind          text   NOT NULL,             -- user | staff (세션 kind 와 같은 값. staff 는 admin 과 함께)
      login         text   NOT NULL,             -- 정규화된 로그인 ID
      password_hash text   NOT NULL,             -- PHC 문자열
      disabled_at   timestamptz,
      created_at    timestamptz NOT NULL,
      password_changed_at timestamptz NOT NULL,
      CONSTRAINT core_accounts_login_key UNIQUE (kind, login)
  );
  ```
  SQLite 는 `integer PRIMARY KEY AUTOINCREMENT`(ID 재사용 방어, DESIGN 9장 규칙과 같음). 사용자 ID 는 지운 뒤에도 다시 나오지 않는다(PG identity 는 문서 지식 [미확인], DESIGN 9장 기존 주석과 같음).
- **사용자 ID 종류와의 관계**: `Spec.UserID = UserInt64` 이면 `uid = id` 의 십진 문자열이라 기존 `BindID`(선행 0 없는 양의 정수)가 그대로 통과한다. `UserString` 이면 `uid` 는 코어가 만드는 uuid v4(표준 `crypto/rand`, 의존 없음).
- **프로젝트 쪽 모양(정답 한 벌)**: 사용자별 업무 데이터는 지금처럼 소유 컬럼 `user_id` 를 가진다. 프로필은 `profiles: user_id` 표(`user_id bigint NOT NULL PRIMARY KEY` + 표시 이름 등)와 `PUT /api/v1/me/profile`(소유 조건 upsert `DO UPDATE … WHERE profiles.user_id = sqlc.arg(user_id)` — 현재 소유권 규칙이 허용하는 모양 [확인: DESIGN 9장 upsert 규칙]), `GET /api/v1/me/profile`(만들기 전이면 404). 새 소유권 규칙·예외가 필요 없다.
- **소유 검사와의 정합**: 가입이 코어 안에서 끝나므로 `Unscoped` 를 `api/public` 에 열 필요가 없다(DESIGN 296줄의 미결이 해소). 로그인 조회가 코어로 가므로 `ByCredential` 을 쓰는 곳이 없어진다 → **결정 4: `credential:` 값과 `ByCredential` 표지를 동결 전에 제거**(문법·검사·문서·sample 에서). 토큰·초대 코드 조회 같은 수요가 실제로 생기면 동결 후 추가(추가는 호환 유지).
- **마이그레이션 책임**: `core_accounts` 는 코어 줄(core line) 마이그레이션이 만든다(`migrate up` 이 코어 먼저, 프로젝트 다음 — 기존 규칙 [확인]). 프로젝트 마이그레이션은 손대지 않는다.
- **사용자 삭제**: 첫 범위 밖. 계정 삭제는 DESIGN 8장의 "같은 트랜잭션 감사 대상"이고 프로젝트 데이터 삭제(`CASCADE` 가 아니라 소유 컬럼 기반)와 묶여야 해서 가입 훅과 같은 확장 지점(동결 후)으로 둔다. 운영자용 비활성화는 CLI(아래)로 한다.
- **sample 변경**: `users` 표·`users.sql`·`model/users.go`·`users_test.go`·`ownership.yaml` 의 `users: credential: id` 를 지우고, `profiles` 자원(마이그레이션·쿼리·model·`api/me/profile`)을 더하고, `api.Spec` 에 `Auth` 를 선언한다. 가이드의 `naming.md:59`(ByCredential 설명)·`add-table.md` 관련 줄을 함께 고친다.
- **같은 일을 하는 방법이 둘이 되지 않게**: (1) 세션 발급 공개 함수 없음(지금과 같음) → 프로젝트가 자기 로그인을 만들어도 세션을 줄 수 없다. (2) `check` 새 규칙 `credential-column`: 프로젝트 마이그레이션의 열 이름이 `password`·`password_hash`·`passwd`·`pw_hash` 류이면 위반("자격 증명은 코어 계정에 둔다"). (3) 해시·KDF 직접 import 금지 목록에 `crypto/pbkdf2` 와 `golang.org/x/crypto/` 전체를 더한다. (4) 라우트 등록이 자원 이름 `auth`(`api/public/auth`·`api/me/auth`)를 예약어로 거부한다.

**장비형 첫 계정**: 장비 콘솔은 자가 가입이 없다(`Signup: false`). `app` 하위 명령을 둔다: `account add <login>`(비밀번호는 표준 입력 한 줄), `account set-password <login>`, `account disable|enable <login>`. 서버를 띄우지 않고 DB 에 직접 쓰며 감사 사건을 남긴다. 재설정 기능이 없는 첫 범위에서 잠긴 사용자를 구제하는 유일한 길이기도 하다(서비스형도 같다).

### A-3. 보안 상세

**라우트(코어가 등록, 프로젝트 라우트 표에 함께 실림)**

| 라우트 | 본문 | 성공 | 실패 |
|---|---|---|---|
| `POST /api/v1/public/auth/login` | `{"email"|"username", "password"}` | 204 + `Set-Cookie` | 401 `unauthenticated`(문구 고정), 400(형식), 429 |
| `POST /api/v1/public/auth/signup` (`Signup: true` 일 때만 등록) | 같은 모양 | 204 + `Set-Cookie`(가입 즉시 로그인) | 409 `conflict`, 400 정책 위반, 429 |
| `POST /api/v1/public/auth/logout` | 없음 | 204 + 쿠키 삭제(세션 없어도 204, 멱등) | — |
| `POST /api/v1/me/auth/logout-all` | 없음 | 204 + 이 사용자의 모든 세션 폐기 + 쿠키 삭제 | 401 |
| `POST /api/v1/me/auth/password` | `{"current_password","new_password"}` | 204 + 다른 세션 모두 폐기 + 현재 세션 회전(새 쿠키) | 401(현재 비밀번호 틀림 — 세션은 유지), 400, 429 |
| `GET /api/v1/me/auth/session` | — | 200 `{"user_id", "login", "expires_at"}` | 401 |

POST 는 원래 201 이지만 인증 라우트는 본문 없는 204 로 통일한다(코어 소유 라우트의 문서화된 예외). 로그인 ID 필드 이름은 선언(`LoginEmail` → `email`, `LoginName` → `username`)에서 결정적으로 나온다.

1. **계정 열거 방지**
   - 응답: 없는 계정·틀린 비밀번호·비활성 계정은 **상태·본문·헤더가 바이트 단위로 같은** 401 이다. 비활성 계정을 403 으로 알리면 "비밀번호가 맞다"는 정보가 새므로 401 로 통일하고 이유는 감사에만 남긴다.
   - 시간: 계정이 없어도 **현재 매개변수로 만든 더미 해시를 한 번 검증**한다(기동 때 1회 생성). 해시 비용이 응답 시간을 지배하므로 DB 조회 유무의 차이는 묻힌다 [추측: 실측은 H-3 공격 시험에서]. 시험은 시간 측정 대신 "없는 계정에도 검증이 1회 실행됐는가"를 계수기로 확인한다(시간 시험은 불안정).
   - 가입: **이메일 인증 없이는 숨길 수 없다**(가입이 성공하면 로그인되고, 실패하면 이미 있다는 뜻). DESIGN 12장의 "가입 응답은 계정 존재 여부를 노출하지 않는다"는 이메일 인증이 들어올 때만 참이 된다 → 첫 범위는 409 를 받아들이고 가입 IP 제한을 강하게 둔다. 문서를 고친다(**결정 3**).
2. **세션 고정**: 로그인·가입·비밀번호 변경은 `Rotate`(요청 쿠키의 세션 폐기 → 새 ID)로 발급한다 [확인: 이미 구현]. 공격자가 심은 쿠키 값은 채택되지 않는다(서버가 만든 ID 만 유효 — 해시로 조회).
3. **로그인 시 기존 세션**: 다른 기기의 세션은 유지한다(다중 기기). 세션 수 상한은 두지 않는다(첫 범위). `logout-all` 이 전부 끊는 수단이다.
4. **로그아웃**: 현재 세션 서버 폐기 + 쿠키 삭제. `public` 에 두어 세션이 없어도 204(클라이언트 상태 정리용). **전체 로그아웃**은 `me`.
5. **비밀번호 변경**: 현재 비밀번호 확인(실패는 계정 키 속도 제한에 셈) → 새 해시 저장 → **같은 사용자의 다른 세션 전부 폐기** → 현재 세션 회전. 저장과 폐기는 코어 SQL 한 트랜잭션(`spi.Session.InTx` 와 같은 방식).
6. **비밀번호 정책**(NIST SP 800-63B 계열 [문서 지식, 원문 대조 미확인]): 길이 10~128 자(문자 수 기준 하한, **바이트 기준 상한 256** — 해시 입력 DoS 방지, 해싱 전에 거부), 조합 규칙 없음, **로그인 ID 와 같거나 포함하면 거부**, 흔한 비밀번호 금지 목록(코어에 임베드. 목록 원본은 오프라인이라 확보하지 못함 [미확인] — H-1 에서 출처·크기 결정). 비밀번호는 **NFC 정규화** 후 해시한다(`golang.org/x/text/unicode/norm`: x/text 는 이미 코어 모듈 그래프에 간접 의존으로 있다 [확인: go.mod `golang.org/x/text v0.41.0 // indirect`] — 새 모듈 추가 없음). 맥·윈도 한글 입력기의 조합형/완성형 차이로 같은 비밀번호가 다른 바이트가 되는 것을 막는다.
7. **로그인 ID 정규화**: **ASCII 만 받는다.** 이메일은 `local@domain` 전체를 소문자로, 공백·제어문자·유니코드는 400. 사용자명은 `^[a-z0-9][a-z0-9._-]{2,63}$`(소문자로 접은 뒤). 유니코드를 받지 않으므로 동형 문자·정규화 문제가 없다(국제화 이메일은 받지 않는 한계를 문서화). 시험(qa2)이 보인 MySQL 후행 공백 일치 문제는 MySQL 제거로 사라지고, 정규화가 공백을 거부하므로 엔진과 무관하다.
8. **CSRF·쿠키 흐름**: 로그인 요청은 세션 전이지만 코어의 CSRF 미들웨어는 쿠키와 무관하게 비안전 메서드 전체에 걸린다 [확인] → 교차 출처 로그인(로그인 CSRF)이 403. 별도 토큰은 필요 없다. 쿠키는 기존 `__Host-sid`(Secure)·`HttpOnly`·`SameSite=Lax`. 인증 라우트 응답은 `Cache-Control: no-store`(라우트 공통으로 이미 붙음 [확인]).
9. **이메일 인증·비밀번호 재설정**: **첫 범위 밖.** 메일 발송은 외부 호출(`flow`+`adapters`)과 작업 틀(`jobs`)이 필요하고 둘 다 구현 전이다. 확장 지점: 예약 경로 `/api/v1/public/auth/verify*`·`/reset*`, 코어 표 `core_account_tokens`(해시된 일회용 토큰·만료), `Spec.Auth` 의 선택 필드(메일 발송 함수). 그때 가입 응답을 202 로 바꾸는 모드를 **새 선택값**으로 더하면 기존 프로젝트의 계약은 그대로다.
10. **관리자 2단계 인증**: `admin` 과 함께(구현 전) 유지. `core_accounts.kind = 'staff'` 와 세션 kind 분리는 이미 준비되어 있다 [확인]. 직원 로그인 라우트는 `admin` 대상 단계에서 같은 코드로 `/api/v1/admin/auth/*` 에 붙인다.
11. **해시와 요청 기한**: 해시 검증은 요청 기한(기본 20초 [확인])과 동시 해시 수 제한(A-4) 안에서 돈다. 대기 중 기한이 끝나면 503.

### A-4. 비밀번호 해시

**환경 확인 [확인]**

- `go version` 1.27.3, `GOPROXY=https://proxy.golang.org,direct`, `GOFLAGS` 빈 값, `GOTOOLCHAIN=auto`, `GONOSUMDB=github.com/hopegiver/*`.
- 표준 `crypto/pbkdf2`(Go 1.24+): 사용 가능, 의존 0.
- `golang.org/x/crypto`: 모듈 캐시에 v0.31.0·v0.55.0·v0.57.0·v0.58.0·v0.59.0(zip 포함). 복제본 코어에서 `GOPROXY=off GOFLAGS=-mod=mod go get golang.org/x/crypto@v0.59.0` → 성공, `go build ./...` 성공. 결과: `go.mod` 에 `x/crypto v0.59.0` 추가, **`x/sys` 0.49→0.50, `x/text` 0.41→0.44 로 올라감**(둘 다 캐시에 있음). argon2 가 링크하는 외부 패키지는 `x/crypto/blake2b`·`x/crypto/argon2`(+ `x/sys/cpu`)뿐.
- 원격 내려받기는 하지 않았다(`GOPROXY=off`).

**측정 [측정]** (단일, 이 기계)

| 방식·매개변수 | 1회 | 64개 동시(10코어) |
|---|---|---|
| argon2id m=19 MiB, t=2, p=1 (OWASP 최소 권장 [문서 지식]) | 17.6 ms | 244 ms(초당 262) — 동시 64개면 메모리 약 1.2 GiB 이론치 |
| argon2id m=64 MiB, t=1, p=4 | 12.0 ms | (미측정) |
| PBKDF2-HMAC-SHA256 600,000회 (OWASP 권장 [문서 지식]) | 81 ms | 549 ms(초당 117) |
| bcrypt cost 12 / 10 | 179 ms / 45 ms | (미측정) |

**비교**

| 기준 | argon2id | bcrypt | PBKDF2(표준) |
|---|---|---|---|
| GPU·ASIC 저항 | 메모리 하드, 최고 | 중간 | 낮음(반복 수로만) |
| 의존 | x/crypto(Go 팀 관리) | x/crypto | 없음 |
| 입력 제한 | 없음 | **72바이트 절단**(조용히) | 없음 |
| 로그인 폭주 시 | 메모리가 병목 → 동시 수 제한 필수 | CPU | CPU |
| 장비형(작은 ARM) | 19 MiB × 동시 수, 제한하면 무난 [추측: 장비 실측 없음] | 무난 | 무난하나 같은 보안에 더 느림 |

**권고: argon2id**(**결정 2**). 근거: ① 같은 응답 시간에서 오프라인 추측 비용이 가장 크다. x/crypto 는 Go 팀이 관리하는 준표준이고 코어는 이미 x/sys·x/text·x/sync 를 간접 의존한다. 의존 0 이 더 중요하다고 판단하면 PBKDF2-SHA256 600k 가 차선이다(형식·업그레이드 경로가 같아 나중에 argon2id 로 옮길 수 있다).

- **형식**: PHC 문자열 `$argon2id$v=19$m=19456,t=2,p=1$<salt b64>$<hash b64>`, 솔트 16바이트 `crypto/rand`, 키 32바이트. 자기 기술 형식이라 매개변수·알고리즘을 바꿔도 옛 해시를 검증할 수 있다. 비교는 `subtle.ConstantTimeCompare`.
- **업그레이드 경로**: 로그인 성공 시 저장된 해시의 알고리즘·매개변수가 현재와 다르면 같은 요청에서 재해시해 저장(`password_hash` UPDATE 한 문장). 매개변수 표는 코어 상수이고 프로젝트가 바꾸지 않는다(운영자가 바꿀 수 있게 할지는 열어 두지 않는다 — 판단 지점 감소).
- **페퍼(서버 비밀)**: 첫 범위 밖. 넣으면 키 회전 시 재해시 경로가 복잡해진다. 필요하면 `config.Keys` 로 동결 후 추가.
- **check 와의 정합**: 해시 라이브러리 직접 import 금지는 이미 있다. 코어 자신은 `internal/auth/password`(코어 내부)에서만 x/crypto 를 쓴다. 금지 목록에 `crypto/pbkdf2` 와 `golang.org/x/crypto/` 접두어 전체를 더한다(1.2-6 의 빈틈). `sha256(password)` 같은 손 해시는 import 로 잡을 수 없다 — 대신 `credential-column` 규칙(A-2)과 "세션을 발급할 길이 없다"는 구조로 의미를 없앤다.
- **타이밍·메모리 DoS와 속도 제한**: 해시 전 순서는 ① 본문 크기·형식 검사(비밀번호 256바이트 초과 거부) → ② 속도 제한(IP·계정+IP·계정) → ③ **동시 해시 세마포어**(기본 `GOMAXPROCS`, 최대 대기는 요청 기한) → ④ 해시. 속도 제한이 먼저라서 무차별 대입이 해시 비용을 소비하지 못한다. 세마포어는 분산 공격(속도 제한을 피하는 많은 IP)에서도 메모리 상한(`동시 수 × 19 MiB`)을 지킨다. 세마포어 포화는 503(재시도 가능), 속도 제한은 429.

### A-5. 공개 표면 (새 식별자 — 최소)

| 패키지 | 식별자 | 비고 |
|---|---|---|
| `app` | `Spec.Auth` 필드, `type Auth struct{ Login LoginKind; Signup bool }`, `type LoginKind`, `const LoginEmail`, `const LoginName` | 제로 값 `Auth{}` 는 "로그인 없음". **`me` 라우트가 하나라도 있는데 `Login` 이 비었으면 기동 거부**(fail-closed: 세션을 만들 길이 없는 앱) |
| `app/apptest`(시험 전용) | `method (*App[Q]) Account(t, login, password string) (userID string)` | 가입이 꺼진 앱의 로그인 시험용. 기존 `Login(t, userID)` 는 유지 |
| `route/routetest`(시험 전용) | 없음(`Run` 안에 하위 시험 추가) | `Suite` 에 필드를 더하지 않는다 |
| `errs`·`route`·`dbx`·`page`·`clock`·`config` | 없음 | |
| 운영 계약(Go 식별자 아님) | 하위 명령 `account add|set-password|disable|enable`, 환경 변수 `APP_RATE_PUBLIC_PER_MIN`·`APP_RATE_LOGIN_IP_PER_MIN`(B) | |

H-5·H-6 에서 더하는 것(동결 후 가능): `dbx.AuditEntry`, `method (Tx[Q]) Audit(ctx, AuditEntry) error`, 새 패키지 `adapters`(`New`·`Config`·`Client`·`Client.Do`·`Client.JSON`), 시험 전용 `adapters/adapterstest`.

**동결 후 호환을 깨기 쉬운 부분(동결 전에 굳혀야 함)**

1. `app.Auth` 구조체 모양: **필드를 추가만 할 수 있게** 제로 값이 안전한 기본이 되도록 둔다(예: 나중의 `Verify`·`OnSignup` 은 nil/false 가 지금 동작).
2. HTTP 계약: 경로 6개, 필드 이름(`email`/`username`/`password`/`current_password`/`new_password`), 성공 상태 204, `session` 응답 모양.
3. 에러 코드·검증 규칙 이름: 401 `unauthenticated` 문구, 409 `conflict`, 400 `details.fields[].rule` 값(`max`·`min`·`email`·`common`·`same_as_login`), 429 + `Retry-After`.
4. 로그인 ID 정규화 규칙(바꾸면 기존 계정이 로그인 못 하거나 두 계정이 겹친다).
5. 예약 자원 이름 `auth`, `check` 새 금지 규칙(`credential-column`, 해시 목록 확장, `net` 직접 연결 금지) — **금지를 동결 후 더하면 이미 쓰던 프로젝트가 깨진다.**
6. `credential:`·`ByCredential` 제거 여부(동결 후 제거는 깨짐).

### A-6. 표준 시험·검사

**routetest 와의 관계**

- `Unauthenticated401`: `me/auth/*` 는 `me` 라우트라 자동으로 401 전수에 들어간다(추가 작업 없음).
- `PublicSnapshot`: 코어 인증 라우트는 스냅샷에서 **자동 제외**한다(모든 프로젝트에서 같고 코어가 시험한다). `RouteInfo` 에 코어 소유 표지를 둔다. OpenAPI 에는 포함한다(프런트가 타입을 만든다).
- `ListIsolation`·`OthersObject404`·`ResponseSchema`: 코어 소유 라우트는 건너뛴다(같은 표지). `GET /me/auth/session` 은 사용자마다 값이 다른 것이 정상이다.
- 새 하위 시험 `AuthSmoke`(프로젝트마다 자동, 설정 연결 확인용 — 행동 시험은 코어가 한다): 가입(켜져 있으면) 또는 `apptest.Account` → 로그인 204·쿠키 속성 → `me` 라우트 하나 200 → 비밀번호 변경 → 옛 쿠키 401 → 로그아웃 → 401. 로그인 선언이 없는데 `me` 라우트가 있으면 기동 실패라 여기서도 실패로 드러난다.
- 기존 시험 방식(`c.Do(1, …)` → `apptest.Login(t, "1")`)은 그대로다. 계정 없이 세션만 만드는 것은 시험 전용 경로다.

**코어 공격 시험 목록(H-3 착수 전에 먼저 작성, 두 엔진)**

| # | 공격 | 기대 |
|---|---|---|
| 1 | 열거: 없는 계정 vs 틀린 비밀번호 vs 비활성 계정 | 상태·본문·헤더 동일, 세 경우 모두 해시 검증 1회(계수기) |
| 2 | 열거(가입): 있는 이메일 | 409(받아들인 한계), 가입 IP 제한 동작 |
| 3 | 세션 고정: 공격자가 쿠키 `sid=X` 를 심은 채 피해자 로그인 | 새 ID ≠ X, X 는 서버에 없음(애초에 무효) |
| 4 | 로그인 시 이전 세션: 로그인 상태에서 다른 계정으로 로그인 | 요청 쿠키의 이전 세션 폐기 |
| 5 | 무차별 대입: 한 IP·한 계정 | N회 뒤 429 + `Retry-After`, 창이 지나면(가짜 시계) 회복 |
| 6 | 분산 대입: 많은 IP → 한 계정 | 계정 키 상한에서 429 |
| 7 | 잠금 악용(DoS): 공격자 IP 에서 피해자 계정 실패 반복 | 피해자 다른 IP 의 로그인은 계정+IP 키에 걸리지 않음, 계정 전체 상한까지만 영향(수치는 결정 7) |
| 8 | X-Forwarded-For 위조: 신뢰하지 않는 연결에서 헤더로 IP 바꾸기 | 같은 버킷 |
| 9 | IPv6 회전: 같은 /64 안 주소 바꾸기 | 같은 버킷 |
| 10 | CSRF: 교차 출처 `Origin`·`Sec-Fetch-Site: cross-site` 로그인·가입·비밀번호 변경 | 403 봉투 |
| 11 | 세션 만료: 유휴·절대(가짜 시계) | 401 |
| 12 | 비밀번호 변경 | 다른 세션 401, 현재 세션 회전(옛 ID 401, 새 쿠키 200) |
| 13 | 전체 로그아웃 | 모든 세션 401, 다른 kind(staff) 세션은 그대로 |
| 14 | 동시 로그인 N건(같은 계정) | N개 세션, 오류 없음 |
| 15 | 동시 가입 N건(같은 이메일) | 정확히 1건 204, 나머지 409 |
| 16 | 정규화: `A@Example.com` vs `a@example.com`, 앞뒤 공백, 유니코드·제어문자 | 같은 계정 / 400 |
| 17 | 긴 비밀번호(256바이트 초과)·NUL·잘못된 UTF-8 | 해시 전에 400 |
| 18 | 해시 세마포어 포화 | 기한 안에 503, 걸림(hang) 없음 |
| 19 | 매개변수 업그레이드 | 옛 매개변수 해시로 로그인 성공 → 저장 해시가 새 매개변수로 바뀜 |
| 20 | 비밀 비노출 | 응답·로그·감사에 비밀번호·해시·세션 ID 없음(마스킹 키에 `password` 이미 있음 [확인]) |
| 21 | 쿠키 속성 | `__Host-`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, 도메인 없음 |
| 22 | 비활성 계정의 기존 세션 | 비활성화 시 세션 전부 폐기 |
| 23 | 예약 자원 | 프로젝트가 `api/public/auth`·`api/me/auth` 에 라우트 등록 → 기동 실패 |
| 24 | 가입 꺼짐 | `/public/auth/signup` 없음(404), OpenAPI 에도 없음 |

**check 변경**: `credential-column`(새), `import-direction` 해시 목록 확장, `unscoped`·`ownership` 에서 `ByCredential` 제거(결정 4), 예약 폴더 `api/*/auth`(등록이 막지만 `check` 도 폴더 단계에서 알려 줌).

**OpenAPI 모양**: 경로 6개(가입 꺼지면 5개), 태그 `auth`, `cookieAuth` 보안 요구는 `me/auth/*` 에만(기존 생성기가 정책으로 붙임 [확인: openapi.go:107]), 응답 204 는 본문 없음, `Set-Cookie` 헤더를 응답 헤더로 명시, 401·409·429 응답 정의.

---

## 3. B. 속도 제한

**대상과 키**

| 키 | 대상 | 기본값(제안, **결정 7**) |
|---|---|---|
| `login:ip` | 로그인 요청 전부(성공 포함) | IP 당 1분 20회 (`APP_RATE_LOGIN_IP_PER_MIN`) |
| `login:acct_ip` | 로그인 실패 | 계정+IP 당 15분 5회 |
| `login:acct` | 로그인 실패 | 계정 당 1시간 50회(분산 대입 상한, 잠금 악용 영향의 상한이기도 함) |
| `signup:ip` | 가입 요청 | IP 당 1시간 10회 |
| `password:user` | 비밀번호 변경 실패 | 사용자 당 15분 5회 |
| `public:ip` | 모든 `public` 라우트(인증 라우트 포함) | IP 당 1분 300회 (`APP_RATE_PUBLIC_PER_MIN`) |
| `me:user` | `me` 라우트 | 첫 범위 밖(동결 후 추가해도 호환 — 새 제한은 "거부가 늘어남"이라 운영 영향만 있음) |

- 계정 키는 정규화된 로그인 ID 의 해시(SHA-256)로 저장한다(평문 로그인 ID 를 제한 표에 남기지 않음). IPv4 는 /32, **IPv6 는 /64** 로 묶는다.
- **계정 잠금(락아웃)은 따로 두지 않는다.** 계정 키도 속도 제한의 한 종류이고 창이 지나면 풀린다. 영구 잠금은 공격자가 피해자를 잠그는 DoS 도구가 되기 때문이다. DESIGN 의 `core_login_attempts` 는 `core_rate_limits` 로 합친다(표 하나 감소).
- 성공 로그인은 `login:acct_ip` 를 지운다(정상 사용자가 몇 번 틀린 뒤 성공하면 초기화).

**저장 위치·알고리즘**

| 안 | 내용 | 판단 |
|---|---|---|
| 고정 창 | `(key, window_start)` 계수 | **권고.** 경계에서 최대 2배 폭주가 가능하나 로그인 대입 방어에는 충분. 한 문장 UPSERT 로 원자적 |
| 슬라이딩 창 근사 | 두 창 가중 | 계산·시험이 늘어남 |
| GCRA·토큰 버킷 | `tat` 한 값 | SQL 조건식이 엔진마다 달라짐(두 엔진 같은 의미를 시험으로 고정해야 함) |

- **서비스형(PostgreSQL)**: `core_rate_limits(key_hash bytea, window_start timestamptz, count int, PRIMARY KEY(key_hash))` 에 `INSERT … ON CONFLICT (key_hash) DO UPDATE SET count = CASE WHEN core_rate_limits.window_start <= $now - $window THEN 1 ELSE core_rate_limits.count + 1 END, window_start = CASE … END RETURNING count, window_start` 한 문장(1 왕복, 인스턴스 간 공유). 만료 행은 기존 세션 정리 주기(`purgeLoop`)에서 함께 지운다.
- **장비형(SQLite)**: 프로세스 메모리(맵 + 뮤텍스, 키 수 상한 — 넘으면 가장 오래된 창부터 버림). 단일 인스턴스이고, 요청마다 쓰기를 하면 단일 쓰기 연결과 경쟁하며 플래시 쓰기가 늘기 때문이다. 재시작하면 창이 초기화되는 것은 받아들인다.
- 저장소 선택은 **엔진이 정한다**(설정 없음 — 판단 지점 감소). PostgreSQL 단일 인스턴스도 DB 저장을 쓴다.
- 제한 저장소 오류(DB 장애): 인증 라우트는 **fail-closed**(503), 일반 `public:ip` 는 fail-open + 로그(DB 장애가 공개 페이지 전체를 막지 않게). 이 비대칭은 문서화한다.

**클라이언트 IP**: 기존 `applog.ResolveIP`(신뢰 프록시의 XFF 만 오른쪽부터) 그대로 [확인]. 신뢰 프록시 설정이 없으면 직접 연결 주소다 — 프록시 뒤 배포에서 설정을 빠뜨리면 모든 사용자가 프록시 IP 하나로 묶여 `public:ip` 에 걸린다. prod 에서 "모든 요청이 사설 대역 한 주소에서 온다"를 기동 후 경고로 알리는 것을 H-2 에 넣는다 [추측: 판정 기준은 H-2 에서].

**응답**: 429, 에러 봉투 `{"code":"rate_limited","message":"요청이 너무 많습니다"}` [확인: 기존 문구], 헤더 `Retry-After: <초>`(창 끝까지, 올림). 봉투 `details` 에는 넣지 않는다(헤더가 표준이고 봉투 모양을 늘리지 않음).

**시험 가능성**: 제한기는 `clock.Clock` 을 받으므로 `apptest.WithClock` 의 가짜 시계로 창 경계를 시험한다. 표준 시험 묶음은 한 시험 앱에서 공개 라우트를 수백 번 부를 수 있어 `public:ip` 에 걸릴 수 있다 → `apptest` 는 시험 앱마다 저장소를 새로 만들고(PostgreSQL 은 시험 스키마 격리로 자연히 분리), 표준 묶음 안의 요청은 요청마다 다른 문서용 IP(`192.0.2.0/24` 순환)를 쓴다. 제한 수치 자체를 시험에서 끄는 옵션은 두지 않는다(끄는 표면이 우회 표면이 됨).

---

## 4. C. 감사 기록

**기록할 사건**

- 인증(코어 자동, 첫 범위는 H-3 에서 로그로, H-5 에서 표로): `auth.login.success`, `auth.login.failure`(사유: no_account|bad_password|disabled|rate_limited — 응답에는 없고 감사에만), `auth.signup`, `auth.logout`, `auth.logout_all`, `auth.password.change`(성공·실패), `auth.account.add|set_password|disable|enable`(CLI, 행위자 `system:cli`).
- 업무: DESIGN 8장의 고정 목록(권한·역할 변경, 결제·환불, 계정 삭제, 개인정보 내보내기)은 같은 트랜잭션의 `tx.Audit`. `admin` 쓰기·`Audited` 조회의 자동 감사는 `admin` 단계.

**같은 트랜잭션 보장과 `Tx`/`Write` 규칙**

| 안 | 내용 | 판단 |
|---|---|---|
| `tx.Audit(ctx, dbx.AuditEntry{Action, Target, TargetID})` | `Tx` 콜백의 `tx` 에만 메서드 | **권고.** `Write`·`Read` 콜백은 `q` 만 받으므로 감사가 있는 변경은 구조적으로 `Tx` 다. `tx-statements` 가 `tx.Audit` 을 **쓰기 1문장**으로 센다 → "업무 쓰기 1 + 감사 1 = 2문장, 쓰기 ≥1 → `Tx`"가 기존 규칙 그대로 성립 |
| 별도 `audit.Record(ctx, …)` 함수 | 트랜잭션 밖 | 업무 쓰기와 원자성이 없음(롤백돼도 감사가 남거나 반대). 감사 대상 목록의 요구와 맞지 않음 |
| 핸들러 옵션 `route.Audited` 만 | 요청 단위 | 결과(성공한 변경)와 묶이지 않음. `admin` 자동 감사에는 맞고 업무 감사에는 부족 |

- 구현: 엔진의 `RunTx` 가 같은 트랜잭션 연결 위의 코어 실행기(`spi.Core`)를 `Tx[Q]` 안에 비공개로 실어 둔다(pgx 는 같은 `pgx.Tx`, SQLite 는 같은 `*sql.Tx`). 실패한 문장 규칙(뒤 문장 차단·롤백)에 감사 문장도 똑같이 들어간다.
- **행위자·IP·요청 ID 는 코어가 ctx 에서 채운다**(세션 → `user:<id>`, worker → `system:<작업>`, 없으면 `anonymous`). `AuditEntry` 에 행위자 필드가 없으므로 프로젝트가 꾸밀 수 없다.
- `Action` 은 `^[a-z]+(\.[a-z_]+)+$` 형식 검사(위반은 `Internal` — 개발 중 즉시 드러남), `Target`·`TargetID` 는 128자 이하. **자유 본문(detail) 필드는 두지 않는다**(개인정보 최소화, 비밀 유입 차단).
- 기계가 확인할 수 없는 것: "이 변경이 감사 대상 목록에 해당하는가"는 이름·문장으로 판정할 수 없다 → 문서 목록 + 리뷰. 숨기지 않고 14장 한계에 적는다.

**저장**: `core_audit_log(id bigint identity, at timestamptz, actor text, action text, target text, target_id text, result text, ip text, request_id text)`, 인덱스 `(at)`·`(actor, at)`. 비밀번호·토큰·세션 ID·요청 본문은 넣지 않는다. IP 는 개인정보이지만 접속기록 요구 [미확인: 고시 원문 대조, DESIGN 16D] 때문에 남긴다.

**보존·조회**: 자동 삭제 없음(첫 범위). 보존 기간과 삭제는 OPS.md 와 운영 결정(DESIGN 16D). 조회는 `admin` 대상이 생길 때 코어 제공 라우트로. 그 전에는 DB 직접 조회만.

**변조 방지 수준**: 코드에 수정·삭제 경로 없음 + 코어 마이그레이션의 트리거로 `UPDATE`·`DELETE` 거부(PostgreSQL·SQLite 모두. 프로젝트 마이그레이션의 트리거 금지는 코어 마이그레이션에 해당하지 않음 [확인: 금지는 프로젝트 마이그레이션 문법]). **이것은 실수 방지이고 DB 소유 계정을 가진 공격자는 막지 못한다**(트리거를 지울 수 있다). DESIGN 360줄의 "앱 계정에서 UPDATE·DELETE 권한 회수"는 앱이 표 소유자이면 효과가 약하다 [추측: 실서버 미시험]. 강한 보장(해시 체인 `prev_hash`, 외부 전송)은 확장 범위.

**최소 구현 / 확장 분리**

- 최소(H-5): `core_audit_log` + 트리거, 인증 사건 자동 기록, `dbx.AuditEntry` + `Tx.Audit`, `tx-statements` 계수, 공격 시험(롤백 시 감사도 사라짐, 행위자 위조 불가, 비밀 미기록).
- 확장: `admin` 자동 감사·`route.Audited`, 조회 라우트, 보존 정리 작업(`jobs`), 해시 체인.
- **동결 영향**: `Tx[Q]` 에 메서드를 더하는 것과 `dbx` 에 타입을 더하는 것은 추가라 동결 후 가능. 단 `tx-statements` 가 `Audit` 을 세는 규칙은 처음부터 같이 들어간다.

---

## 5. D. 외부 HTTP 호출 보호

**모양**

| 안 | 내용 | 판단 |
|---|---|---|
| `*http.Client` 를 돌려주는 생성자 | 지금 `check` 문구가 전제한 모양 | 받은 쪽이 `Transport`·`CheckRedirect`·`Timeout` 필드를 바꿔 보호를 끌 수 있다(우회 표면) |
| **불투명 `*adapters.Client`** | 메서드 `Do(req *http.Request) (*http.Response, error)`, `JSON(ctx, method, path string, in, out any) error` | **권고.** `Do` 를 받는 SDK(인터페이스 `Do(*http.Request)`)에는 그대로 넘길 수 있다 |

```go
// adapters/<업체>/client.go (프로젝트)
func New(l *config.Loader) (*Client, error) {
    c, err := adapters.New(adapters.Config{
        Name:    "pg-toss",                          // 로그·감사용 이름
        BaseURL: "https://api.tosspayments.com",     // https 만
        Hosts:   []string{"api.tosspayments.com"},   // 허용 목록(필수, 정확한 호스트 또는 "*.example.com" 한 단계)
        Timeout: 10 * time.Second,                   // 필수, 상한 60s
        MaxResponse: 1 << 20,                        // 기본 1 MiB, 상한 64 MiB
    })
    ...
}
```

**보호 규칙**

- **주소 차단은 연결 시점에**: 커스텀 `net.Dialer.Control` 이 실제로 연결하는 IP 를 검사한다(이름 해석 뒤라 DNS 재바인딩에 강하다). 차단: 루프백(127/8, ::1), 사설(10/8, 172.16/12, 192.168/16, fc00::/7), 링크 로컬(169.254/16 — 메타데이터 169.254.169.254 포함, fe80::/10), CGNAT 100.64/10, 0/8, `::`, 멀티캐스트·브로드캐스트, 문서·벤치 대역(192.0.2/24, 198.18/15 등), IPv4 매핑 IPv6(`::ffff:a.b.c.d` 풀어서 검사), NAT64 `64:ff9b::/96` 안의 IPv4.
- **환경 변수 프록시 끔**(`Transport.Proxy = nil`): `HTTP_PROXY` 가 있으면 연결 대상이 프록시가 되어 대상 IP 검사가 무력해진다. 사내 송신 프록시가 필요하면 나중에 명시 설정으로(확장).
- **리다이렉트**: 최대 3회, 매번 스킴(https)·호스트 허용 목록 재검사(IP 는 연결 시점 검사가 다시 함). 다른 호스트로 가면 `Authorization` 제거(표준 동작 [문서 지식]).
- **타임아웃**: 전체(`Config.Timeout`, 필수) + 연결 5s + TLS 5s + 응답 헤더(전체 이하). 호출자의 ctx 기한이 더 짧으면 그것이 이긴다.
- **응답 크기 상한**: 상한을 넘으면 **잘라 주지 않고 에러**(`errs.Unavailable`). 조용한 절단은 JSON 파싱 오류로 둔갑한다.
- **재시도**: 멱등 메서드(GET·HEAD·PUT·DELETE)와 `Idempotency-Key` 헤더가 있는 요청만. 대상: 연결 오류(요청 전송 전 확실한 것), 502·503·504·429. 최대 2회, 지수 백오프 + 지터, `Retry-After` 는 상한(5s) 안에서 따름, 전체가 ctx 기한 안. **POST 는 멱등 키 없이는 재시도하지 않는다**(결제 이중 청구 방지 — DESIGN 7장 흐름의 멱등 키와 맞물림).
- **비밀 로그 금지**: 로그는 이름·메서드·호스트·경로(쿼리 제외)·상태·소요만. `*url.Error` 가 담는 전체 URL(쿼리의 API 키)을 지운 에러로 바꿔 돌려준다. 헤더는 남기지 않는다.
- 결과 에러: 연결 실패·시간 초과·상한 초과·5xx 소진은 `errs.Unavailable`(DESIGN 7장 "외부 장애는 Unavailable").

**`net/http` 직접 사용 금지의 강제(check)**

- 기존 `http-usage` 유지 + 강화: `http.Client` 타입 사용 자체를 프로젝트에서 금지(지금은 `*http.Client` 필드는 허용 [확인: typed.go:143,148 문구]) — 문구를 "코어 `adapters.Client` 를 쓰라"로 바꾼다. `http.Transport`·`DefaultTransport` 는 이미 금지 [확인].
- 새 `net-usage`: `net.Dial*`·`net.Dialer`·`tls.Dial`·`net/smtp`·`net/rpc`·`httputil.ReverseProxy` 금지(HTTP 밖으로 돌아가는 우회). 동결 전에 넣는다(금지 추가는 동결 후 깨짐).
- `AllowExternal`(외부 모듈 허용 목록)에 넣는 SDK 가 자체 HTTP 클라이언트를 만드는 경우는 `check` 가 볼 수 없다 — 등록 때 "SDK 가 `Do` 인터페이스를 받는지"를 리뷰 항목으로 둔다. 숨기지 않는 한계.

**층에서의 모양**: `adapters/<업체>` 가 생성자에서 `adapters.New` 를 부르고(설정·시크릿은 `config.Loader`), `flow` 생성자가 어댑터를 만든다(DESIGN 16A 현행). 호출은 `flow` 에서만, DB 콜백 밖에서.

**시험**: 시험 전용 `adapters/adapterstest.Server(t, handler) (baseURL string, allow adapters.Option)` 처럼 **그 클라이언트 하나에만** 루프백을 허용하는 옵션을 시험 전용 패키지로 준다(비시험 import 는 `check` 가 막는 기존 방식 [확인: testOnly]). `APP_ENV=test` 로 사설 주소를 여는 방식은 쓰지 않는다(운영에서 잘못 켜면 SSRF 가 열림). 코어 시험: 사설·메타데이터·매핑 주소·DNS 가 사설로 풀리는 이름(시험 리졸버)·리다이렉트로 사설 이동·상한 초과·POST 미재시도·쿼리 비밀 미기록.

**공개 표면**: `adapters.New`, `adapters.Config`, `adapters.Client`(메서드 `Do`·`JSON`), 시험 전용 `adapterstest.Server`. 동결 후 추가 가능(새 패키지).

---

## 6. E. 취약점 스캔·도구체인

**확인한 것 [확인]**

- `govulncheck` 는 설치되어 있지 않다. 모듈 캐시에 `golang.org/x/vuln` v1.4.0·v1.8.0·v1.9.0·v1.10.0 이 있어 임시 모듈에서 `GOPROXY=off GOFLAGS=-mod=mod` 로 **v1.10.0 을 오프라인 빌드했다**(`go install …@v1.10.0` 은 "deprecation 조회" 때문에 `GOPROXY=off` 에서 실패 → 임시 모듈 + `go build` 로 우회).
- **취약점 DB 는 네트워크가 필요하다**: 기본 `-db https://vuln.go.dev`. 이 기계에서는 접속이 되었다(`-version` 이 "DB updated: 2026-11-24" 를 보였고 스캔이 결과를 냈다). 모듈 내려받기는 하지 않았다(`GOPROXY=off`). 완전 오프라인은 `-db file:///경로` 로 미러를 주는 방식이 있다 [문서 지식, 미시험].
- 코어 복제본 스캔 결과: **GO-2026-6859 "HTTP/1 server crash due to MaxBytesReader header race in net/http", `net/http@go1.27.3`, 수정 go1.27.4.** 코어가 `http.MaxBytesReader` 를 요청 본문 상한에 쓴다(`route/internal/engine/decode.go:318,390`) → **원격 요청으로 서버를 죽일 수 있는 경로일 수 있다**(상세 조건 미확인). 그 밖의 모듈 취약점 없음. `check` 모듈: 호출되지 않는 모듈 취약점 1건(상세 미조사). sample 은 복제본의 `go.work` 상대 경로(`../malgngo-core`)가 맞지 않아 스캔하지 못했다.
- Go 1.27.4: Homebrew 는 `go 1.27.3 → stable 1.27.4`(설치에 네트워크 필요). **모듈 캐시에 `golang.org/toolchain@v0.0.1-go1.27.4.darwin-arm64` 가 이미 있어 `GOPROXY=off GOTOOLCHAIN=go1.27.4 go version` → `go1.27.4 darwin/arm64`**. linux-amd64 는 `.info` 만 있어(zip 없음) 윈도우 PC 의 WSL x86 시험 호스트에서는 네트워크가 필요하다 [확인: 캐시 목록].

**권고 절차(실행하지 않음)**

1. 툴체인: 코어 `go.mod` 는 `go 1.27` 그대로 둔다(라이브러리가 패치 버전을 강제하지 않음). **실행 파일을 만드는 쪽**(sample, `new-project.sh` 가 만드는 프로젝트)에 `toolchain go1.27.4` 지시를 넣는다 — 주 모듈에서만 효력이 있고 `GOTOOLCHAIN=auto` 가 맞는 툴체인을 쓴다. 개발 기계는 `brew upgrade go` 또는 캐시된 툴체인, CI·x86 호스트는 툴체인 내려받기 1회 필요.
2. 게이트: 코어 `make gate`(또는 기존 게이트 스크립트)에 `govulncheck ./...` 와 `(cd check && govulncheck ./...)`, 프로젝트 게이트에 `govulncheck ./...`. **판정**: 호출 경로가 있는 취약점(symbol 수준) = 실패, 모듈 수준만 = 경고. 릴리스 바이너리는 `govulncheck -mode binary` 로 한 번 더.
3. 도구 설치: Go 1.24+ 의 `tool` 지시를 **별도 도구 모듈**(`tools/go.mod`)에 둔다(코어 `go.mod` 에 x/tools·x/vuln 의존이 섞이지 않게). `go tool govulncheck` 로 버전이 고정된다.
4. DB: 온라인 게이트는 기본 DB. 오프라인 장비 빌드는 주기적으로 받은 DB 미러(`-db file://`)를 쓰고, DB 의 갱신 시각이 7일보다 오래되면 경고. **DB 가 없으면 게이트 실패**(통과로 치지 않음 — fail-closed).
5. 정기 점검 위치: 기존 새벽 03:00 launchd 풀 검증에 `govulncheck` 를 포함하고, 결과 JSON(`-format json`)을 검증 결과 메타 옆에 남긴다. 의존성 목록의 정본은 `go.sum`·`go.work.sum`(코어·check·sample)이고 `go list -m all` 출력을 같이 남긴다.

---

## 7. 구현 계획

| 단계 | 범위 | 순서·의존 | 상대 크기 | 시험·공격 시험 | check 변경 | sample·가이드·DESIGN |
|---|---|---|---|---|---|---|
| **H-0** 툴체인·스캔 | 1.27.4 툴체인 지시, `tools/go.mod`, 게이트에 govulncheck, 새벽 검증 포함 | 독립, 가장 먼저 | XS | 게이트가 GO-2026-6859 를 잡고 1.27.4 에서 사라짐을 확인 | 없음 | DESIGN 12·14장 "(구현 전)" 해제, TESTING.md |
| **H-1** 해시 | `internal/auth/password`(argon2id PHC·검증·재해시 판정·더미 해시·세마포어·NFC·정책·금지 목록), x/crypto 추가 | H-0 뒤 | S (~250줄 + 시험 ~400) | 알려진 답 벡터, 형식 파싱 퍼징, 매개변수 업그레이드, 72바이트 이상 입력, 세마포어 포화 | 해시 목록에 `crypto/pbkdf2`·`golang.org/x/crypto/` | — |
| **H-2** 속도 제한 | `internal/ratelimit`(메모리·PostgreSQL), `core_rate_limits` 마이그레이션, `public:ip` 미들웨어, 429·Retry-After, 설정 2개, 정리 주기 | H-1 과 병렬 가능 | M (~350 + ~500) | 가짜 시계 창 경계, 두 저장소 같은 의미(적합성 시험 한 벌), 동시 증가 원자성(PG), XFF 위조, IPv6 /64, 저장소 장애 시 fail-closed/open | 없음 | DESIGN 12장 표 |
| **H-3** 계정·인증 라우트 | `core_accounts`(두 엔진), 코어 소유 라우트 6개(엔진에 코어 대상 등록 경로), `Spec.Auth`, 쿠키 응답, `apptest.Account`, `account` 하위 명령, OpenAPI, routetest 코어 라우트 제외·`AuthSmoke`, 인증 사건 로그 | H-1·H-2 뒤 | L (~900 + ~1,500) | A-6 공격 시험 24항목(두 엔진), 종단 간 `e2e.sh` 가 세션 행 직접 삽입 대신 로그인 라우트 사용 | 예약 자원 `auth` | sample: `users` 제거·`profiles` 추가·`Spec.Auth`. 가이드: 새 문서 `auth.md`(정답 한 벌), naming·add-table 수정. DESIGN 6·9·10·12·15·16장 |
| **H-4** 금지 규칙·정리 | `credential-column`, `ByCredential`·`credential:` 제거(결정 4), `http.Client` 타입 금지·`net-usage`, 문서 정합 | H-3 과 같은 라운드 | M (~300 + 공격 시험) | 각 규칙 자기시험(위반 샘플), difftest 정상 사례 갱신 | 위 전부 | guide/rules.md, DESIGN 14장 |
| **동결 판정** | 재감사 1회(fable, GA 전 1회 원칙과 별개로 대표 결정), 4차 실험 | H-0~H-4 뒤 | — | — | — | — |
| **H-5** 감사 | `core_audit_log`·트리거, `Tx.Audit`, `dbx.AuditEntry`, 인증 사건 표 기록, `tx-statements` 계수 | 동결 후 가능 | M (~300 + ~400) | 롤백 시 감사 없음, 행위자 위조 불가, 비밀 미기록, UPDATE·DELETE 거부 | `tx-statements` | DESIGN 8·10·12장 |
| **H-6** 외부 HTTP | `adapters` 패키지·`adapterstest` | 동결 후 가능(첫 어댑터 프로젝트 전) | M~L (~500 + ~700) | 5장 시험 목록 | (H-4 에서 이미 강화) | 가이드 `add-adapter.md`, sample 에 가짜 업체 하나(선택) |

**4차 일관성 실험(새 홀드아웃)에 로그인 요구를 넣을 때의 검증**

- 요구사항에 "이메일 가입·로그인·로그아웃·비밀번호 변경, 가입 뒤 표시 이름 프로필, 사용자별 자원 2개"를 넣는다. 로그인의 구현 방법은 적지 않는다(가이드만 보고 고르게).
- 수렴 기준: (1) 3명 모두 `Spec.Auth` 선언 외에 인증 코드를 쓰지 않음(비밀번호 열·해시 import·인증 라우트 0 — `check` 가 0 위반), (2) 프로필 자원의 경로·본문·소유 모양 일치(openapi 리프 0.98 이상), (3) `routetest.Run` 의 `AuthSmoke` 통과, (4) WORKLOG 의 "로그인 관련 막힘·추측" 수. 실패 신호: 어느 개발자든 우회(가입 훅 흉내, 프로필을 가입 본문에 넣으려는 시도)를 만들면 A-2 의 "훅 없음" 결정이 정상 요구를 막는다는 증거로 보고 결정 5 를 다시 연다.
- 공격 확인: 실험 산출물 3벌에 A-6 의 1·3·5·10·12 를 외부에서(바이너리 종단 간) 실행.

**동결 전 / 후 구분 요약**

- **전(필수)**: H-0, H-1, H-2, H-3, H-4. 이유: `Spec.Auth`·HTTP 계약·에러 규칙 이름·정규화 규칙·금지 규칙·`credential` 제거는 동결 후 바꾸면 호환이 깨진다.
- **후(추가만)**: H-5 감사, H-6 외부 HTTP, 이메일 인증·재설정(선택 필드·새 경로), 가입 훅(`Auth.OnSignup` 선택 필드), 계정 삭제, `me:user` 제한, 감사 해시 체인, 관리자 2단계 인증(`admin` 과 함께).

---

## 8. 대표 확인이 필요한 갈림

1. **계정을 코어가 소유하고 사용자 ID 도 코어가 만든다**(DESIGN 16D 의 "users 는 프로젝트 소유" 결정을 바꿈). 대안 (ii)는 해시 노출·`Unscoped` 층 예외·훅 동결이 따라온다.
2. **해시 알고리즘**: argon2id(+`x/crypto`, 오프라인 확인됨) vs 표준 PBKDF2(의존 0, 같은 시간에 GPU 저항 낮음).
3. **가입 중복 응답**: 409(이메일 인증 전까지 열거 허용, DESIGN 12장 문구 수정) vs 동결 전에 이메일 인증 필수화(메일 어댑터·jobs 선행 — 범위가 크게 늘어남).
4. **`credential:`·`ByCredential` 을 동결 전에 제거**할지(제거 권고).
5. **가입 시 프로필 같은 트랜잭션 훅**을 첫 범위에서 뺄지(뺌 권고, 4차 실험으로 확인).
6. **로그인 ID 종류**: 이메일·사용자명 둘 다(권고) vs 이메일만(더 단순).
7. **속도 제한 수치**와 계정 키 상한(잠금 악용 영향 vs 분산 대입 방어의 교환). 사무실 NAT 에서 `login:ip` 20/분이 충분한지 미측정.
8. **장비형 제한 저장소**: 메모리(권고, 재시작 시 초기화) vs SQLite 표(지속, 쓰기 경쟁).

## 9. 확인하지 못한 것 [미확인]

- argon2id 매개변수의 장비(ARM 소형 장비)·윈도우 x86 호스트 실측. 이 기계(10코어 Apple Silicon)에서만 쟀다.
- x/crypto v0.59.0 자체의 감사·취약점 이력(govulncheck 는 코어 그래프에 넣은 상태로 돌리지 않았다).
- 흔한 비밀번호 금지 목록의 원본(오프라인이라 확보하지 못함)과 NIST 원문 대조.
- 취약점 DB 오프라인 미러(`-db file://`) 동작, sample 의 govulncheck 결과, `check` 모듈의 모듈 수준 취약점 1건의 정체.
- GO-2026-6859 가 코어 서버에서 실제로 원격 크래시를 일으키는 조건(상세 미조사).
- PostgreSQL 트리거·권한 회수가 앱 계정이 표 소유자일 때 주는 실제 보호 수준(실서버 미시험).
- 고정 창 UPSERT 의 PostgreSQL 동시성(한 키 폭주 시 행 잠금 대기)과 처리량.
- linux-amd64 툴체인은 캐시에 zip 이 없어 오프라인 전환 불가.
- 개인정보 접속기록 고시의 보존 요구(DESIGN 16D 기존 미결).
- 이 문서의 줄 수·크기 추정은 모두 추측이다(구현해 보지 않음).

## 부록. 실행한 명령(요지)

```
git clone /Users/hopegiver/workspace/malgngo-core <tmp>/core ; git clone …/malgngo-sample <tmp>/sample
go version ; go env GOFLAGS GOPROXY GOTOOLCHAIN GOMODCACHE …
ls $GOMODCACHE/golang.org/x/ ; ls $GOMODCACHE/cache/download/golang.org/{x/crypto,toolchain}/@v/
(임시 모듈) GOPROXY=off GOFLAGS=-mod=mod go get golang.org/x/crypto@v0.59.0 ; go run .   # 해시 측정
(코어 복제본 사본) GOPROXY=off GOFLAGS=-mod=mod go get golang.org/x/crypto@v0.59.0 ; go build ./... ; git diff go.mod
(임시 모듈) GOPROXY=off go get golang.org/x/vuln@v1.10.0 ; go mod tidy ; go build -o <tmp>/bin/govulncheck golang.org/x/vuln/cmd/govulncheck
(코어 복제본) GOPROXY=off <tmp>/bin/govulncheck ./...      # GO-2026-6859
GOPROXY=off GOTOOLCHAIN=go1.27.4 go version                  # go1.27.4 darwin/arm64
```
