---
name: domain-go-schema-change
description: malgngo-core를 쓰지 않는 기존 Go 웹 저장소의 쿼리·트랜잭션·테넌트 격리·마이그레이션 체크리스트(GO-DB-*) — 서비스형 sqlc + pgx·malgn-go 모드별 격리, 장비형 SQLite. Go 웹 작업이면 먼저 domain-go-new-repo(적용 대상·코어 게이트·트랙 판정)를 거치고, 기존 저장소 트랙으로 판정되면 backend-dev·architect·reviewer가 사용한다.
---

# Go 쿼리·트랜잭션·마이그레이션 작업

**전제**: 같은 워크스페이스에 malgngo-core가 있을 때만 쓴다 — 먼저 Skill `domain-go-new-repo`의 적용 대상 판정·코어 가용성 게이트·트랙 판정을 거친다(코어가 없으면 그 게이트가 멈춤을 정하고, 이 스킬은 쓰지 않는다). 이 스킬은 **기존 저장소 트랙 전용**이다: malgngo-core 프로젝트면 이 스킬을 따르지 않고 `domain-go-new-repo`의 `core-track.md`를 따른다.

**원칙(AIF)**: 쓰기는 관문 함수 하나를 지난다(AIF-02). 테넌트 없음·스키마 드리프트면 닫힌 쪽으로 거부한다(AIF-07). 시각·순번·불변량은 DB가 정본이다 — CHECK·트리거·GRANT로 지킨다(AIF-09).

규칙 본문·이유·예제는 knowledge에 있다. 이 체크리스트는 확인 항목 색인이다. 표시와 태그의 뜻은 `principles.md` "표기" 절이다.

## Read 지시
- 쿼리·Tx·테넌트·마이그레이션을 만지면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/db-migrations.md` (Tx 밖 외부 호출 예제, malgn-go 모드표 포함)
- DB 연결·드라이버 import 위치(GO-ST-05)를 만지면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/structure.md`
- 감사 로그·재인가가 함께 바뀌면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/security.md`
- 실DB 테스트·동결 테스트를 쓸 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/testing-gates.md`
- 미결 1·3과 malgn-go 러너 공백을 확인할 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/principles.md`
- 그 밖의 작업 유형은 `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/legacy-index.md`의 "go-web knowledge 지도"를 본다(지도의 파일은 모두 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/` 폴더에 있다).

## 절차
1. **형태부터 가른다.** 서비스형(PostgreSQL·malgn-go)이면 [서비스] 항목, 장비형(SQLite 단일 테넌트)이면 [장비] 항목만 쓴다. 서비스형에 `database/sql`을 들이면 R-DB-DRIVER가 FAIL이다. 장비형은 tenant·PG 패키지를 들이지 않고(GO-DB-11), sqlite 드라이버 import는 저장 패키지에만 둔다(GO-ST-05) — 둘 다 규율이며, 저장소에 import 검사가 있을 때만 FAIL로 잡힌다.
2. 서비스형이면 저장소 `CLAUDE.md`의 malgn-go 모드(single/schema/multi)를 읽고 그 모드 행의 규칙만 적용한다(GO-DB-09).
3. 마이그레이션은 새 번호 파일로만 추가한다. 적용된 파일을 고치지 않는다(GO-DB-14·15).
4. 아래 체크리스트를 돌리고 실DB 테스트(skip 0)로 확인한다.
5. `malgn check`·동결 테스트·러너 검사가 저장소에 없으면 통과로 적지 않고 미실행으로 따로 보고한다(GO-WF-02).

## 체크리스트 — [서비스]
- [ ] GO-DB-01 쿼리는 **sqlc + pgx(네이티브)만** — sqlx·ORM·런타임 SQL 로더 금지. `db/queries/<모델>.sql`에 `-- name: X :one`, 생성물 재생성 diff 0.
- [ ] GO-DB-02 pgx로 SQL 문자열을 직접 실행하는 코드는 GO-DB-01로 이행 대상 (미결 3).
- [ ] GO-DB-06 `malgn.Tx` fn 안에서는 인자 `tx`만 — `db.New(malgn.DB(ctx))` 금지(컴파일은 되지만 Tx 밖으로 샌다).
- [ ] GO-DB-09 모드를 CLAUDE.md에 값으로. schema 모드는 스키마 이름 한정자(`public.items`) 금지·핸들러 `.Owner` 금지, multi 모드는 쿼리에 `tenant_id` 금지. single은 WHERE의 user_id로 소유권.
- [ ] GO-DB-14 [서비스] 공백: malgn-go 러너는 DB에만 있는 버전을 거부하지 않는다 — 옛 이미지 롤백 시 대상 이미지가 스키마 버전을 아는지 확인한다(GO-OPS-12). advisory lock으로 노드 간 적용 직렬화.

## 체크리스트 — [장비]
- [ ] GO-DB-03 `database/sql` + 수기 SQL + `?` 바인딩. 호출자 문자열을 SQL에 넣지 않고, 동적 IN도 고정 목록으로만.
- [ ] GO-DB-11 쓰기 1연결 `_txlock=immediate`·읽기 `query_only` 4연결, `busy_timeout 5000`·`foreign_keys`, pragma 되읽어 불일치·비WAL 거부, 파일 0600·디렉터리 0700 아니면 거부(또는 0600으로 좁힌 뒤 경보), BUSY 3회 백오프, PG·tenant import 금지.
- [ ] GO-DB-13 serve는 **검증만** — 미적용·드리프트·DB가 더 새 버전이면 기동 거부. 적용 경로를 명시((a) 특권 migrate 단계 권장, (b) 기동 절차에서 serve 진입 전 적용 단계 — 어느 쪽이든 serve 자체는 검증만), 적용 전 백업, serve는 복원하지 않는다.

## 체크리스트 — [공통]
- [ ] GO-DB-04 목록은 키셋 커서 + `limit+1`, 상한 200.
- [ ] GO-DB-05 모든 쓰기는 관문 함수 하나(우회 검사기는 없다 — 리뷰로 본다).
- [ ] GO-DB-07 Tx 안 외부 호출(HTTP·LLM·메일·exec·파일) 금지 — Tx 밖에서 호출하고 짧은 Tx로 반영, 외부 반영은 같은 Tx의 outbox. 외부 호출 시간이 요청 데드라인을 넘으면 GO-OPS-02(Skill `domain-go-ops`)로 워커·202 job 분리를 본다. R-TX-EXTERNAL은 Tx 리터럴 안 `net/http`·`os` 파일 호출만 잡고 LLM·`net/smtp`·`os/exec`·인터페이스 경유·이름 있는 fn은 규율이다.
- [ ] GO-DB-08 관문 순서: 재인가 → fn → 같은 tx 감사 → 커밋 → 분리 ctx 후처리. 롤백은 `WithoutCancel` 5s, 잠금 순서 문서화, 큐는 `SKIP LOCKED` + lease(SQLite는 조건부 `UPDATE … RETURNING`).
- [ ] GO-DB-12 번호 1..N 연번 (미결 1) — [장비]는 러너가 강제, [서비스]는 공백.
- [ ] GO-DB-14 전진 전용(down 미실행), `schema_migrations`에 sha256·변경 시 거부, 판정은 적용 **전**, 파일마다 단일 Tx, [장비] 적용 후 `foreign_key_check`.
- [ ] GO-DB-15 마이그레이션 동결 테스트(`frozen.sha256`), 리뷰 라운드마다 `_r1` 파일을 늘리지 않는다, 신규 적용·2회 적용·시드 2회 무해 테스트.

## 채택을 선언한 경우에만 (확정 규칙 아님)
- (제안) GO-DB-10 [서비스-multi·schema] superuser·BYPASSRLS·테이블 소유 역할 접속 시 기동 거부, owner/app/worker 역할 분리, 금지 테이블은 GRANT+트리거 이중 차단, 세션 타임아웃 값.
- (제안) GO-DB-16 [서비스] 운영 DDL `lock_timeout`, backfill 분할, `CONCURRENTLY` 인덱스는 러너 밖, expand/contract.
- (제안) GO-DB-13의 migrate 단계 직전 백업 복원 기능.
