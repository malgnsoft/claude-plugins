# 03. DB·트랜잭션·테넌트·마이그레이션

## 1. 쿼리 도구
- **GO-DB-01 [서비스]** (확정) (강제: sqlc 생성물 재생성 diff 게이트) 서비스형 쿼리는 **sqlc + pgx(네이티브)**로 작성한다. ORM·sqlx·런타임 SQL 로더는 쓰지 않는다. 선례: kc `check-contract.sh`.
  - 이유: 생성물은 diff로 기계 검증되고 컬럼·타입 오류가 컴파일에서 잡힌다.
  - 쿼리는 파일당 `-- name: X :one` 형식으로 여러 개 둔다. 파일 단위는 테이블이다(GO-QRY-01, 제안).
- **GO-DB-02 [서비스]** (규율, 미결 3) pgx 직접 사용 코드(scan `assets.go:80-81`)는 컴파일 시점 검증이 없어 GO-DB-01로 이행한다.
- **GO-DB-03 [장비]** (규율) `database/sql` + 수기 SQL + `?` 바인딩을 쓴다(vpn·wall·vault·access). 호출자 문자열은 SQL에 넣지 않고, 동적 IN 절도 고정 목록으로만 만든다(vault `jobs.go:594`).
- **GO-DB-04 [공통]** (규율) 목록 조회는 키셋 커서 + `limit+1`, 상한 200이다(scan `service.go:263-276`, vpn `devices.go:131-138`, access `api.go:179-195`).

## 2. 트랜잭션
- **GO-DB-05 [공통]** (규율) 모든 쓰기는 관문 함수 하나를 지난다: go `malgn.Tx`(`api/db.go:50`), scan `WithOrgTx`, vpn `mutate`(`service.go:251-310`), vault `WithImmediateTx`(`tx.go:16-51`), access `Store.Write`. 우회를 잡는 검사기는 없다.
- **GO-DB-06 [서비스]** (규율) `malgn.Tx`는 `func Tx(ctx, fn func(tx pgx.Tx) error) error`다. **fn 안에서는 인자 `tx`만 쓴다.**
  - fn 안에서 `db.New(malgn.DB(ctx))`를 쓰면 컴파일은 되지만 쿼리가 Tx 밖 단발 핸들로 실행돼 원자성이 깨진다. 검사기 후보는 09 §3.
- **GO-DB-07 [공통]** (강제(부분): [서비스] `malgn check` R-TX-EXTERNAL) Tx 안에서는 외부 호출(HTTP·LLM·메일·exec·파일)을 하지 않는다. 연결·잠금을 쥔 채 기다리면 풀이 고갈돼 다른 요청이 `ErrPoolBusy`(503)로 실패한다(`gocheck.go:177`).
  - R-TX-EXTERNAL이 잡는 범위(`gocheck.go:176-177,284-301`): `malgn.Tx`에 **직접 넘긴 함수 리터럴** 안의 `net/http` Get·Post·PostForm·Head·NewRequest(WithContext), `http.Client` Do 등, `os` Open·OpenFile·Create·ReadFile·WriteFile뿐이다.
  - **규율로 남는 것**: LLM SDK, `net/smtp`, `os/exec`, 인터페이스 경유 호출(아래 `s.pay.Charge`), 이름 있는 fn. [장비]는 검사기가 없다(vault `tx.go:18-19`).
  - 외부 반영은 같은 Tx의 outbox로(kc).

```go
// 외부 호출은 Tx 밖, 반영은 짧은 Tx (kc waitlist.go:161-162)
res, err := s.pay.Charge(ctx, req)           // Tx 밖, 타임아웃
if err != nil { return err }
return malgn.Tx(ctx, func(tx pgx.Tx) error {
    q := db.New(tx)                          // malgn.DB(ctx) 금지 — Tx 밖으로 샌다
    return q.MarkOrderPaid(ctx, db.MarkOrderPaidParams{ID: id, Ref: res.Ref})
})
```
- **GO-DB-08 [공통]** (규율) 관문 안 순서(vpn `mutate`): ① 행위자 재인가(GO-SEC-11) ② fn ③ 같은 tx에 감사 ④ 커밋 ⑤ 후처리는 분리된 ctx로, 실패하면 무효화해 닫힌 쪽으로.
  - 롤백은 `WithoutCancel` 5s, 실패하면 연결 폐기(scan `database.go:150`, vault). 잠금 순서는 문서로 고정한다(scan 리뷰 적발).
  - 큐는 `SKIP LOCKED` + lease, SQLite는 조건부 `UPDATE … RETURNING`(vault `jobs.go:637-680`).

## 3. 테넌트 격리 (malgn-go 모드별)
- **GO-DB-09 [서비스]** (강제: `malgn check` R-SQL-TENANT·R-OWNER, `ErrNoTenant`) 저장소 `CLAUDE.md`에 malgn-go 모드를 값으로 명시한다. 모드별 규칙:

| 모드 | 앱 | 격리 수단 | 강제 |
|---|---|---|---|
| single | kc | 없음(`scope()`가 빈 tenant 허용) | 행 소유는 WHERE user_id(GO-SEC-12, GO-DB-17). R-SQL-TENANT는 대상 컬럼이 없어 걸릴 일이 없다 |
| schema | cloud | `SET LOCAL search_path` + 고객 role `SET LOCAL ROLE`. role 전환은 앱 버그 대비 2차 방어선이며 **SQL 인젝션 방어가 아니다** | `ErrNoTenant`. R-SQL-TENANT: 쿼리·마이그레이션의 스키마 한정자(`public.items`) 금지(`sqlcheck.go:21-43`). R-OWNER: 핸들러의 `.Owner` 금지(`gocheck.go:179-180`) |
| multi | 없음(근거: go 코드, scan 독자 구현) | tx-local `set_config('app.tenant_id')`(`dbpool.go:155-180`), RLS ENABLE+**FORCE** 자동 부착(`tenantmigrate.go:148-195`) | `ErrNoTenant`. R-SQL-TENANT: 쿼리의 `tenant_id` 금지 |
- **GO-DB-10 [서비스-multi·schema]** (제안) superuser·BYPASSRLS·테이블 소유 역할로 접속하면 기동을 거부한다(scan `database.go:75-99`).
  - 역할은 owner/app/worker로 나눈다. 앱이 쓰면 안 되는 테이블은 GRANT와 트리거로 이중으로 막는다(scan RV-492 → `findings_guard`).
  - 세션 타임아웃: idle-in-tx 10s, tx 120s, lock 10s(scan `timeouts.go:17-21`).
- **GO-DB-11 [장비]** (강제: pragma·WAL·파일 권한 불일치 시 기동 거부 또는 교정 후 경보) SQLite 연결 규칙. 선례: wall `store.go:145`, vault `database.go:143-166`.
  - 쓰기 1연결 `_txlock=immediate`, 읽기 `query_only` 4연결, `busy_timeout 5000`·`foreign_keys` 켬(vpn `sqlite.go:22-27`, wall `store.go:58-63`).
  - pragma는 되읽어 대조하고 다르거나 WAL이 아니면 거부한다. 파일 0600·디렉터리 0700이 아니면 거부한다(wall `store.go:156-199`. access는 0600으로 좁힌 뒤 경보, `store.go:154-155`).
  - BUSY가 나면 백오프하며 3회 재시도한다(vpn). PG·tenant 패키지는 import하지 않는다(규율, FAIL 선례는 access `importcheck/main.go:6`).
- **GO-DB-17 [공통]** (제안, 강제 후보: `.sql` 정적 검사 + 핸들러 호출 검사) 소유 조건이 없는 쿼리는 이름 끝에 `Unscoped`를 붙이고 HTTP 핸들러에서 직접 부르지 않는다.
  - 위험: sqlc는 id만 받는 `GetOrder(id)`를 그대로 만들고, AI가 이를 핸들러에 복사하면 IDOR이다(GO-SEC-12).
  - 소유 조건 = principal에서 온 소유 컬럼(user_id 등)이 WHERE에 있다. 테넌트는 모드가 격리하므로(GO-DB-09) 대상은 테넌트 안 행 소유다. [장비]는 `HandleSelf` 계열만.
  - 정당한 사용처는 principal 없는 웹훅·워커·CLI다. 예: kc `checkout.sql:69-73`의 `CheckoutGetOrderForUser`(id+user_id)와 웹훅용 `CheckoutLockOrder`(id만) — 후자가 `…Unscoped` 대상이다.
  - 검사 후보: ① 소유 컬럼 표(테이블→컬럼) 기준, WHERE에 소유 컬럼이 없는데 이름이 `Unscoped`가 아니면 FAIL ② `http.ResponseWriter` 인자 함수 안 `…Unscoped` 호출 FAIL(R-OWNER의 `inHandler` `gocheck.go:310` 재사용).
  - 공백: R-SQL-TENANT(`sqlcheck.go:20-29`)·R-OWNER(GO-DB-09 표)는 테넌트 경계만 본다. 행 소유 누락은 이 규칙과 IDOR 매트릭스(GO-TST-09)가 맡는다.
  - GO-DB-06과 축이 다르다("무엇을 읽나" vs "어느 연결로" — 콜백 안은 `db.New(tx)`만). 둘 다 지킨다.

## 4. 마이그레이션
- **GO-DB-12 [공통]** (강제(부분): [장비] 러너 연번 검사 / [서비스] 공백, 미결 1) 번호는 1..N 연번이어야 한다. 선례: vpn `migrate.go:68-72`, wall, vault.
- **GO-DB-13 [장비]** (강제: serve 기동 시 스키마 검증 거부) serve는 스키마를 **검증만** 한다. 선례: vpn `ErrPendingMigrations`, access `migrate.Verify`. 미적용·드리프트·DB가 바이너리보다 새 버전 중 하나면 기동을 거부한다.
  - 적용 경로를 저장소마다 명시한다: 권장 (a) 특권 migrate 단계(vpn `main.go:202-205`, access `serve.go:166-176` dev만 자동), (b) 기동 절차에서 serve **전** 적용(wall `store.go:89`, vault `appsrv.go:260`).
  - 적용 전에 백업한다. (a)에서 직전 백업 복원은 선택이다(access `migrate.go:347-349`, (제안)). serve는 복원하지 않고 거부만 한다.
- **GO-DB-14 [공통]** (강제(부분): 러너 기동 거부) 러너 규칙.
  - 전진 전용(down 미실행). `schema_migrations`에 sha256을 저장하고 적용된 파일이 바뀌면 거부한다(go `tenantmigrate.go:117-133`·vpn·wall·vault·access).
  - **DB가 바이너리보다 새 버전이면 거부**: [장비] vpn `ErrUnknownMigration`·wall `ErrSchemaTooNew`·vault(access는 복원). **[서비스] 공백**: malgn-go 러너는 바이너리 목록만 돌아 DB에만 있는 버전을 무시한다(`tenantmigrate.go:117-137,246-270`). 옛 이미지로 롤백하면 새 스키마 위에서 조용히 돈다(09 §3 선결 4).
  - 판정은 적용 **전**(wall `migrate.go:142-161`). 파일마다 단일 Tx. [장비] 적용 후 `foreign_key_check`(vpn). [서비스] advisory lock으로 노드 간 직렬화(go `:102-105`).
- **GO-DB-15 [공통]** (강제: 마이그레이션 동결 테스트) 마이그레이션 파일을 테스트로 동결한다(vault `frozen.sha256` + `frozen_test.go`).
  - 리뷰 라운드마다 `_r1` 같은 파일을 늘리지 않는다(scan 0013~0029 누적). 신규 적용·2회 적용 무해·시드 2회 무해를 테스트한다(kc `schema_test.go:49,132,169`).
- **GO-DB-16 [서비스]** (제안) 운영 DDL은 `lock_timeout`, backfill은 분할, 인덱스는 러너 밖 `CONCURRENTLY`, 롤링 배포는 expand/contract.
