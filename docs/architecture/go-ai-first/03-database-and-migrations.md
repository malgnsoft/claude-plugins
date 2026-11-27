# 03. DB·트랜잭션·테넌트·마이그레이션

## 1. 쿼리 도구
- **GO-DB-01 [서비스]** (확정) (강제: sqlc 생성물 재생성 diff 게이트) 서비스형 쿼리는 **sqlc + pgx(네이티브)**로 작성한다. ORM·sqlx·런타임 SQL 로더는 쓰지 않는다. 선례: kc `check-contract.sh`.
  - 이유: sqlc 생성물은 diff로 기계 검증할 수 있고, 컬럼·타입 오류가 컴파일 단계에서 잡힌다.
  - 쿼리는 모델별 `db/queries/<모델>.sql`에 `-- name: X :one` 형식으로 여러 개 둔다(go·kc·cloud).
- **GO-DB-02 [서비스]** (규율, 미결 3) scan처럼 pgx를 직접 쓰는 코드(`assets.go:80-81`)는 컴파일 시점 검증이 없어 GO-DB-01로 이행한다.
- **GO-DB-03 [장비]** (규율) `database/sql` + 수기 SQL + `?` 바인딩을 쓴다(vpn·wall·vault·access).
  - 호출자가 넘긴 문자열은 SQL에 넣지 않는다. 동적 IN 절도 고정 목록으로만 만든다(vault `jobs.go:594`).
- **GO-DB-04 [공통]** (규율) 목록 조회는 키셋 커서와 `limit+1`로 하고, 상한은 200이다(scan `service.go:263-276`, vpn `devices.go:131-138`, access `api.go:179-195`).

## 2. 트랜잭션
- **GO-DB-05 [공통]** (규율) 모든 쓰기는 관문 함수 하나를 지난다.
  - go `malgn.Tx`(`api/db.go:50`), scan `WithOrgTx`, vpn `mutate`(`service.go:251-310`), vault `WithImmediateTx`(`tx.go:16-51`), access `Store.Write`.
  - 관문을 우회하는 쓰기를 잡는 검사기는 없다.
- **GO-DB-06 [서비스]** (규율) `malgn.Tx`의 시그니처는 `func Tx(ctx, fn func(tx pgx.Tx) error) error`다. **fn 안에서는 인자 `tx`만 쓴다.**
  - fn 안에서 `db.New(malgn.DB(ctx))`를 쓰면 컴파일은 되지만, 쿼리가 트랜잭션 밖 단발 핸들로 실행돼 원자성이 깨진다.
  - 이 실수를 잡을 검사기 후보는 09 §3에 있다.
- **GO-DB-07 [공통]** (강제(부분): [서비스] `malgn check` R-TX-EXTERNAL) Tx 안에서는 외부 호출(HTTP·LLM·메일·exec·파일)을 하지 않는다. 이유: Tx가 연결과 잠금을 쥔 채 외부 응답을 기다리면 풀이 고갈되고 다른 요청이 `ErrPoolBusy`(503)로 실패한다(`gocheck.go:177` 메시지).
  - R-TX-EXTERNAL이 실제로 잡는 범위(`gocheck.go:176-177,284-301`): `malgn.Tx`에 **직접 넘긴 함수 리터럴** 안의 다음 호출뿐이다.
    - `net/http`의 Get·Post·PostForm·Head·NewRequest(WithContext)
    - `http.Client`의 Do 등 메서드
    - `os`의 Open·OpenFile·Create·ReadFile·WriteFile
  - **규율로 남는 것**: LLM SDK, `net/smtp`, `os/exec`, 인터페이스를 거친 호출(아래 예제의 `s.pay.Charge` 같은 경우), 이름 있는 함수로 넘긴 fn. [장비]는 검사기가 없다(vault `tx.go:18-19` 주석 규칙).
  - 외부 반영이 필요하면 같은 Tx에서 outbox에 적재한다(kc).

```go
// 외부 호출은 Tx 밖, 반영은 짧은 Tx (kc waitlist.go:161-162 형태)
res, err := s.pay.Charge(ctx, req)           // Tx 밖, 상수 타임아웃
if err != nil { return err }
return malgn.Tx(ctx, func(tx pgx.Tx) error {
    q := db.New(tx)                          // malgn.DB(ctx) 금지 — Tx 밖으로 샌다
    return q.MarkOrderPaid(ctx, db.MarkOrderPaidParams{ID: id, Ref: res.Ref})
})
```
- **GO-DB-08 [공통]** (규율) 관문 안에서는 아래 순서를 지킨다(vpn `mutate`).
  1. 행위자를 재인가한다(GO-SEC-11).
  2. fn을 실행한다.
  3. 같은 tx에 감사를 남긴다.
  4. 커밋한다.
  5. 후처리는 분리된 ctx로 한다. 후처리가 실패하면 무효화해 닫힌 쪽으로 둔다.
  - 롤백은 `WithoutCancel` 5s로 하고, 롤백이 실패하면 그 연결을 폐기한다(scan `database.go:150`, vault).
  - 잠금 순서는 문서로 고정한다. scan에서는 잠금 순서 오류가 리뷰에서 적발됐다.
  - 큐는 `SKIP LOCKED` + lease로 처리한다. SQLite는 조건부 `UPDATE … RETURNING`을 쓴다(vault `jobs.go:637-680`).

## 3. 테넌트 격리 (malgn-go 모드별)
- **GO-DB-09 [서비스]** (강제: `malgn check` R-SQL-TENANT·R-OWNER, `ErrNoTenant`) 저장소 `CLAUDE.md`에 malgn-go 모드를 값으로 명시한다. 모드에 따라 적용되는 규칙은 아래 표와 같다.

| 모드 | 앱 | 격리 수단 | 강제 |
|---|---|---|---|
| single | kc | 없음. `scope()`가 빈 tenant를 허용한다 | 행 소유권은 WHERE의 user_id로 판정한다(GO-SEC-12). R-SQL-TENANT는 돌지만 대상 컬럼이 없어 걸릴 일이 없다 |
| schema | cloud | 프레임워크가 `SET LOCAL search_path`와 고객 role `SET LOCAL ROLE`을 건다. role 전환은 앱 버그 대비 2차 방어선이며 **SQL 인젝션 방어가 아니다** | `ErrNoTenant`. R-SQL-TENANT는 쿼리·마이그레이션의 **스키마 이름 한정자**(`public.items`)를 금지한다(`sqlcheck.go:21-43`). R-OWNER는 핸들러에서 `.Owner` 호출을 금지한다(`gocheck.go:179-180`) |
| multi | 쓰는 앱 없음(근거: go 코드, scan 독자 구현) | tx-local `set_config('app.tenant_id')`(`dbpool.go:155-180`), RLS ENABLE+**FORCE** 자동 부착(`tenantmigrate.go:148-195`) | `ErrNoTenant`. R-SQL-TENANT는 쿼리에 `tenant_id`가 들어가는 것을 금지한다 |
- **GO-DB-10 [서비스-multi·schema]** (제안) superuser·BYPASSRLS·테이블 소유 역할로 접속하면 기동을 거부한다(scan `database.go:75-99`).
  - 역할은 owner/app/worker로 나눈다.
  - 앱이 쓰면 안 되는 테이블은 GRANT와 트리거로 이중으로 막는다(scan RV-492 → `findings_guard`).
  - 세션 타임아웃: idle-in-tx 10s, tx 120s, lock 10s(scan `timeouts.go:17-21`).
- **GO-DB-11 [장비]** (강제: pragma·WAL·파일 권한 불일치 시 기동 거부 또는 교정 후 경보) SQLite 연결 규칙. 선례: wall `store.go:145`, vault `database.go:143-166`.
  - 쓰기는 1연결 `_txlock=immediate`, 읽기는 `query_only` 4연결로 연다. `busy_timeout 5000`과 `foreign_keys`를 켠다(vpn `sqlite.go:22-27`, wall `store.go:58-63`).
  - pragma는 설정 후 되읽어 대조하고, 다르면 거부한다. WAL이 아니어도 거부한다.
  - 파일이 0600, 디렉터리가 0700이 아니면 거부한다(wall `store.go:156-199`). access는 기존 파일을 0600으로 좁힌 뒤 경보한다(`store.go:154-155`).
  - BUSY가 나면 백오프하며 3회 재시도한다(vpn).
  - PG·tenant 패키지는 import하지 않는다(규율). FAIL시키는 선례는 access 1곳이다(`importcheck/main.go:6`).

## 4. 마이그레이션
- **GO-DB-12 [공통]** (강제(부분): [장비] 러너 연번 검사 / [서비스] 공백, 미결 1) 번호는 1..N 연번이어야 한다. 선례: vpn `migrate.go:68-72`, wall, vault.
- **GO-DB-13 [장비]** (강제: serve 기동 시 스키마 검증 거부) serve는 스키마를 **검증만** 한다. 선례: vpn `ErrPendingMigrations`, access `migrate.Verify`. 아래 셋 중 하나면 기동을 거부한다.
  - 미적용 마이그레이션이 있다.
  - 드리프트가 있다.
  - DB가 바이너리보다 새 버전이다.
  - 적용 경로는 저장소마다 명시한다. (a)를 권장한다.
    - (a) 특권 migrate 단계에서 적용한다. vpn `main.go:202-205`, access `serve.go:166-176`(dev만 자동).
    - (b) 기동 절차에서 serve에 들어가기 **전에** 적용 단계를 먼저 돌린다. wall `store.go:89`, vault `appsrv.go:260`. serve 자체는 (a)·(b) 어느 쪽이든 검증만 한다.
  - 적용 전에는 백업한다.
  - (a)의 migrate 단계에서 직전 백업을 복원하는 기능은 선택이다(access `migrate.go:347-349`, (제안)). serve는 어떤 경우에도 복원하지 않고 거부만 한다.
- **GO-DB-14 [공통]** (강제(부분): 러너 기동 거부) 러너 규칙.
  - 전진 전용이며 down 파일은 실행하지 않는다.
  - `schema_migrations`에 sha256을 저장하고, 적용된 파일이 바뀌면 거부한다. go(`tenantmigrate.go:117-133`)·vpn·wall·vault·access 모두 해당한다.
  - **DB가 바이너리보다 새 버전이면 거부**: [장비] vpn `ErrUnknownMigration`·wall `ErrSchemaTooNew`·vault. access는 복원으로 처리한다. **[서비스] 공백**: malgn-go 러너는 바이너리 목록만 돌기 때문에 DB에만 있는 버전을 무시한다(`tenantmigrate.go:117-137,246-270`). 그래서 옛 이미지로 롤백하면 새 스키마 위에서 조용히 돈다. 해결은 09 §3 선결 4.
  - 판정은 적용 **전**에 한다(wall `migrate.go:142-161`).
  - 파일마다 단일 Tx로 적용한다. [장비] 적용 후 `foreign_key_check`(SQLite 전용)를 돈다(vpn).
  - [서비스] advisory lock으로 노드 간 적용을 직렬화한다(go `:102-105`).
- **GO-DB-15 [공통]** (강제: 마이그레이션 동결 테스트) 테스트 시점에 마이그레이션 파일을 동결한다. 선례: vault `frozen.sha256` + `frozen_test.go`.
  - 리뷰 라운드마다 `_r1` 같은 파일을 늘리지 않는다. scan은 0013~0029가 이렇게 누적됐다.
  - 신규 적용, 2회 적용 무해, 시드 2회 무해를 테스트한다(kc `schema_test.go:49,132,169`).
- **GO-DB-16 [서비스]** (제안) 운영 DDL은 `lock_timeout`을 걸고, backfill은 나눠 실행하고, 인덱스는 파일당 Tx 러너 밖에서 `CONCURRENTLY`로 만든다. 롤링 배포는 expand/contract로 한다.
