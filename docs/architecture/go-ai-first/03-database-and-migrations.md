# 03. DB·트랜잭션·테넌트·마이그레이션

## 1. 쿼리 도구
- **GO-DB-01 [서비스]** 서비스형은 **sqlc + pgx/v5**로 쓴다(확정). go·kc·cloud가 이미 쓰고 있다.
  - 강제: 생성물 diff 게이트. kc는 `check-contract.sh`에서 sqlc를 다시 돌리고 diff를 본다.
- **GO-DB-02 [서비스]** sqlx는 **채택하지 않는다**(확정). 8곳 모두 써 본 적이 없다.
  - 직접 pgx를 쓰는 scan은 이행 예외로만 둔다(00 미결 1).
- **GO-DB-03 [장비]** 장비형은 `database/sql`에 수기 SQL과 `?` 바인딩을 쓴다. vpn·wall·vault·access가 이렇게 한다. SQLite용 sqlc 사례는 없다.
  - 호출자가 넘긴 문자열이 SQL에 들어가면 안 된다. vault는 IN 절을 고정 목록에서만 만든다(`jobs.go:594`).
  - `Sprintf`로 SQL을 조립하는 것을 검사하는 장치는 grep 수준이다(wall 0건). **규율**이다.
- **GO-DB-04 [공통]** 목록 조회는 키셋 커서로 하고, `limit+1`을 조회하며, 상한은 200이다. 근거: scan `service.go:263-276`, vpn `devices.go:131-138`, access `api.go:179-195`. **규율**이다.

## 2. 트랜잭션
- **GO-DB-05 [공통]** 쓰기는 관문 함수 하나를 거친다.
  - 관문 예: go `malgn.Tx`(`api/db.go:50`), scan `WithOrgTx`, vpn `mutate`(`service.go:251-310`), vault `WithImmediateTx`(`tx.go:16-51`), access `Store.Write`.
  - 관문을 우회하는 쓰기는 **규율**로 막는다(AIF-02).
- **GO-DB-06 [서비스]** `malgn.Tx`의 시그니처는 `func Tx(ctx, fn func(tx pgx.Tx) error) error`다. **fn 안에서는 인자로 받은 `tx`만 쓴다.**
  - fn 안에서 `db.New(malgn.DB(ctx))`를 쓰면 컴파일은 통과한다. 하지만 그 쿼리는 트랜잭션 밖의 단발 핸들로 실행되고, 원자성이 깨진다.
  - 현재 이 오용을 막는 검사기는 없다(**규율**).
  - `malgn check` 규칙 후보: Tx 콜백 안의 `malgn.DB` 호출을 검출한다. **(제안)**
- **GO-DB-07** Tx 안에서는 HTTP·LLM·메일·exec를 호출하지 않는다.
  - [서비스] 강제: `malgn check` **R-TX-EXTERNAL**.
  - [장비] 검사기가 없다(**규율**). vault는 주석으로만 규칙을 둔다(`tx.go:18-19`).
  - 장비형 후보: Tx 콜백 안의 `net/http`·`os/exec` 호출을 찾는 parser 테스트. **(제안)**
  - 외부 반영이 필요하면 outbox에 같은 Tx로 적재한다(kc).

```go
// 외부 호출은 Tx 밖, 반영은 짧은 Tx (kc checkout 방식, kc waitlist.go:161-162와 같은 형태)
res, err := s.pay.Charge(ctx, req)           // Tx 밖, 상수 타임아웃
if err != nil { return err }
return malgn.Tx(ctx, func(tx pgx.Tx) error {
    q := db.New(tx)                          // malgn.DB(ctx) 금지 — Tx 밖으로 샌다
    return q.MarkOrderPaid(ctx, db.MarkOrderPaidParams{ID: id, Ref: res.Ref})
})
```
- **GO-DB-08 [공통]** 관문 안에서 할 일과 순서는 다음과 같다(vpn `mutate` 기준). **규율**이다.
  1. 행위자를 재인가한다(GO-SEC-11).
  2. fn을 실행한다.
  3. 같은 tx에 감사를 기록한다.
  4. 커밋한다.
  5. 후처리는 분리한 ctx로 실행한다. 실패하면 무효화해 닫힌 쪽으로 둔다.
  - 롤백은 `WithoutCancel`로 5초 안에 한다(scan `database.go:150`).
  - 롤백에 실패하면 그 연결을 폐기한다(vault).
  - 잠금 순서를 문서로 고정한다. scan에서는 리뷰가 잠금 순서 오류를 잡아냈다.
  - 큐는 `SKIP LOCKED`와 lease로 처리한다. SQLite에서는 조건부 `UPDATE … RETURNING`을 쓴다(vault `jobs.go:637-680`).

## 3. 테넌트 격리 (malgn-go 모드별)
- **GO-DB-09** 서비스형은 사용하는 malgn-go 모드를 저장소 `CLAUDE.md`에 값으로 적는다. 모드마다 적용되는 규칙이 다르다.

| 모드 | 사용 앱 | 격리 수단 | 적용 규칙 |
|---|---|---|---|
| single | kc | 없음(테넌트 없음). `scope()`가 빈 tenant를 허용 | 행 소유권은 WHERE의 user_id로 거른다(GO-SEC-12). RLS·R-SQL-TENANT는 무관하다 |
| schema | cloud | 프레임워크가 `SET LOCAL search_path`와 고객 role `SET LOCAL ROLE`을 건다 | 테넌트가 없으면 `ErrNoTenant`. 쿼리에 tenant 필터를 쓰지 않는다. role 전환은 앱 버그에 대한 2차 방어선일 뿐 **SQL 인젝션 방어가 아니다**(cloud CLAUDE.md). `tenant_id` 컬럼이 없으므로 RLS 자동 부착은 적용되지 않는다 |
| multi | 앱 없음. 근거는 go 코드와 scan(독자 구현)뿐 | tx-local `set_config('app.tenant_id')`(go `dbpool.go:155-180`), RLS ENABLE+**FORCE** 자동 부착(`tenantmigrate.go:148-195`) | `ErrNoTenant`. 쿼리에 `tenant_id`를 쓰지 않는다(**R-SQL-TENANT**) |

- **GO-DB-10 [서비스-multi·schema]** 다음 역할로는 접속을 거부한다: superuser, BYPASSRLS, 테이블 소유 역할(scan `database.go:75-99`). 역할은 owner/app/worker로 나눈다.
  - 앱이 써서는 안 되는 테이블은 GRANT와 트리거로 이중으로 막는다. scan은 RV-492 이후 `findings_guard`를 추가했다.
  - 역할 세션 타임아웃은 idle-in-tx 10s, 트랜잭션 120s, lock 10s로 둔다(scan `timeouts.go:17-21`).
  - 근거가 scan 1곳뿐이라 **(권고 채택)**이다.
- **GO-DB-11 [장비]** SQLite 연결 규칙(vpn `sqlite.go:22-27`, wall `store.go:58-63`):
  - 쓰기는 연결 1개에 `_txlock=immediate`로 연다. 읽기는 `query_only` 연결 4개로 연다. `busy_timeout`은 5000, `foreign_keys`는 켠다.
  - pragma는 설정 후 다시 읽어 값을 대조하고, 다르면 기동을 거부한다(vault `database.go:143-166`). WAL이 아니어도 거부한다(wall `store.go:145`).
  - 파일 권한이 0600, 디렉터리 권한이 0700이 아니면 거부한다(wall `store.go:156-199`).
  - BUSY 에러는 백오프하며 3회 재시도한다(vpn).
  - PG 드라이버나 tenant 패키지를 import하면 FAIL이다(access `importcheck/main.go:6`).

## 4. 마이그레이션
- **GO-DB-12 [공통] (권고 채택)** 마이그레이션 번호는 1..N 연번이어야 한다. 근거: vpn `migrate.go:68-72`, wall, vault. 서비스형에 적용하려면 malgn-go 러너를 바꿔야 한다(00 R-A).
- **GO-DB-13 [장비] (권고 채택)** serve는 스키마를 **검증만** 한다. 미적용·드리프트·DB가 더 새 버전이면 기동을 거부한다. 적용 방식은 저장소마다 아래 둘 중 하나를 명시한다.
  - (a) 특권 migrate 단계에서 적용한다. vpn `main.go:202-205`(`malgn-vpn migrate`), access `serve.go:166-176`(`mille-migrate.service`, dev 모드만 자동 적용). 권한 분리가 엄격해서 이쪽을 권고한다.
  - (b) 기동 시 자동 적용한다. wall `store.go:89`, vault `appsrv.go:260`.
  - 어느 쪽이든 적용 전에 백업한다. 옛 이미지가 새 스키마를 만나면 백업에서 복원한다(access `migrate.go:22,347-349`).
- **GO-DB-14 [공통]** 마이그레이션 러너 규칙. 강제: 러너가 기동을 거부한다.
  - 전진 전용이다. down 파일은 실행하지 않는다.
  - 적용 기록은 `schema_migrations`에 sha256과 함께 남긴다. 적용된 파일이 바뀌면 거부한다(go `tenantmigrate.go:117-133`, vpn·wall·vault).
  - DB가 바이너리보다 새 버전이면 거부한다. 같은 개념의 에러 이름이 저장소마다 다르다: vpn `ErrUnknownMigration`, wall `ErrSchemaTooNew`.
  - 판정은 적용 **전**에 한다(wall `migrate.go:142-161`).
  - 파일마다 단일 Tx로 적용한다. 적용 후 `foreign_key_check`를 돌린다(vpn).
  - [서비스] 노드 간 적용은 advisory lock으로 직렬화한다(go `:102-105`).
- **GO-DB-15 [공통]** 테스트 시점에도 마이그레이션을 동결한다(vault `frozen.sha256`). 리뷰 라운드마다 `_r1`·`_r2` 파일을 늘리지 않는다. scan은 이렇게 해서 0013부터 0029까지 누적됐다.
  - 신규 적용, 2회 적용 무해, 시드 2회 무해를 테스트한다(kc `schema_test.go:49,132,169`).
- **GO-DB-16 [서비스] (제안, 근거 없음)** 운영 DB DDL 안전 규칙.
  - DDL에 `lock_timeout`을 건다.
  - 대량 backfill은 나눠서 실행한다.
  - 인덱스는 `CREATE INDEX CONCURRENTLY`로 만든다. 이 문장은 파일당 Tx 러너 밖에서 실행해야 한다.
  - 롤링 배포에는 expand/contract 방식을 쓴다.
