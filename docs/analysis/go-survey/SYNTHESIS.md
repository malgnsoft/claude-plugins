# Go 저장소 8종 종합 — AI-first Go 웹개발 표준 근거

> 입력: 같은 폴더 조사 보고서 8개(2026-11-27). 코드는 다시 열지 않았다. "근거 없음" = 보고서에 없음. **권고**는 근거가 아니라 이 문서의 판단이다.

## 1. 저장소 비교표
규모(go 파일 / `func Test` / 커밋)는 워크트리 사본을 뺀 값이다. vpn·access 보고서는 워크트리를 뺐다는 언급이 없으므로 보고서 값을 그대로 옮겼다.

| 저장소 | 형태 | 규모 | DB·테넌시 | 쿼리 | 마이그레이션 | 계층 | 계약 | 테스트·실DB | CI·게이트 |
|---|---|---|---|---|---|---|---|---|---|
| malgn-go | 라이브러리(프레임워크) | 75/118/12 | PG, multi·schema·single 3모드, RLS 자동 부착 | sqlc+pgx | 자체, 전진 전용, sha256, advisory lock | 핸들러→sqlc 2단 | 없음 | 실PG(testpg), DSN이 없으면 skip | 없음. 수동 `malgn check` |
| k-campus | 서비스(single 모드) | 373/800/472 | PG 단일, user_id WHERE | sqlc | 프레임워크 러너. down 파일은 있지만 실행하지 않음, 번호 공백 허용 | handler→service→sqlc | **OpenAPI 정본 + 런타임 검증 + Go/TS 생성** | 실PG, Skip 0 강제 | 없음. `pnpm check:contract` |
| millecloud | 서비스(고객별 schema) | 78/179/71 | PG schema-per-tenant(프레임워크) | sqlc | 프레임워크. 번호 공백 0011~13 | `main` 단일 패키지, 핸들러→sqlc | 없음. TS 수기 | 실PG, DSN이 없으면 skip | 없음 |
| millescan | 서비스(org_id) | 311/942/254 | PG, org_id + RLS FORCE, 접속 역할 검증 | 직접 SQL(pgx) | 자체, sha256, 연번, advisory lock | httpapi→service(SQL 직접)→database | 수기 OpenAPI + 양방향 대조 테스트 | 실PG, 스킵 금지 | 없음. 수동 `go test` |
| malgn-vpn | 장비(**SQLite 확인**) | 407/881/102 | SQLite 단일 | `database/sql` 직접 | 자체, 체크섬, 연번, 드리프트 시 기동 거부 | api→admin(`mutate`), DAO 없음 | 없음(API.md 문서). TS 수기 | 실SQLite(apitest) | 없음. `make gate` |
| millewall | 장비 | 423/1,284/451 | SQLite 2개 | 직접 SQL | 자체, 체크섬, 연번, 적용 전 판정 | api→service→저장소 인터페이스 | 없음. TS 수기 + chromedp | 실SQLite, 목 0, 골든 | Actions 11잡이 있으나 쓸 수 없어 `local-ci.py`로 대체 |
| millevault | 장비 | 328/973/287 | SQLite 단일 | 직접 SQL | 자체 sha256 + `frozen.sha256` 테스트 | 신뢰 경계별 바이너리 10개, DAO 없음 | 수기 OpenAPI + 라우트·권한 대조 테스트 | 실SQLite(dbtest), 1분 4.6초 실측 | 없음. 로컬 + x86 e2e |
| milleaccess | 장비 | 533/1,177/579 | SQLite 단일(CI가 강제) | 직접 SQL | 자체, 체크섬, 적용 전 백업, 역전 시 자동 복원 | 프로세스 경계. 핸들러가 `store.Tx`에 SQL을 직접 작성 | 없음. 문서 + Playwright | 실SQLite, 목 0 | 로컬 `ci.sh` 676줄 |

- 서비스형과 장비형 구분은 보고서로 확인했다. 예상과 같다.
- **sqlx를 쓰는 저장소는 0개다.** PG를 쓰는 4개는 sqlc 3개(malgn-go·k-campus·millecloud)와 직접 SQL 1개(millescan)로 나뉜다.

## 2. 공통 패턴(3개 이상 저장소에서 확인)
| 패턴 | 근거 저장소 |
|---|---|
| 표준 라이브러리 우선, 직접 의존 6개 이하 | malgn-go 2, vault 3, wall 4, scan 4, access 6, cloud 1+프레임워크 |
| 라우터: ServeMux 6곳, chi 2곳 | ServeMux: go·kc·vpn·vault·scan·cloud / chi: wall·access |
| `slog`, `signal.NotifyContext` 종료 | 8개 전부 |
| 엄격 JSON 디코드(미지 필드·후행 데이터 거부, 크기 상한) | go·vpn·wall·vault·access·scan |
| 단일 에러 함수, 500 상세는 로그에만 | 8개 전부(형식은 3절) |
| 목 없이 실DB로 테스트 | 8개 전부 |
| 전진 전용 마이그레이션 + 체크섬 불변 + `schema_migrations` | 8개 전부(kc·cloud는 프레임워크를 통해) |
| 트랜잭션 관문 1개 | go `Tx`·vpn `mutate`·vault `WithImmediateTx`·access `Store.Write`·scan `WithOrgTx` |
| 감사 로그 append-only(트리거·GRANT), 변경과 같은 tx | vpn·wall·vault·access·scan |
| `FOR UPDATE SKIP LOCKED`(SQLite는 조건부 UPDATE) + lease 큐 | kc·scan·cloud·vault |
| 키셋 커서 페이징, limit 상한 200 | vpn·scan·access(cloud는 200 상한만 확인) |
| 한계 상수를 파일 하나에 모음 | kc `httpkit/limits.go`·vpn `config/limits.go`·scan `safety/limits.go`·wall `events/limits.go` |
| 코드 주석이 결정 ID를 참조 | wall·vault·access·vpn |
| 원격 CI가 실제로 도는 저장소 0개 | 8개 전부(wall은 yml만 있음) |

### 2-1. 기계 강제 장치 유형(사람의 규율이 아니라 기계가 막는 것)
| 유형 | 사례 |
|---|---|
| **A. 등록 시점 panic**: 권한·정책 인자가 없으면 라우트 등록 불가 | wall `guard.Handle`, vault `Policy{Auth,Perm,StepUp}`, access `Guarded(perm)` |
| **B. 라우트 표 ↔ 스펙 대조 테스트** | kc `TestRoutesMatchOpenAPI`, vault `TestOpenAPIMatchesRoutes`(x-권한까지), scan 양방향 대조(MinRole·scope·에러 enum·상한 포함) |
| **C. 공개 경로 정확 집합 / 전 라우트 게이트 통과 검사** | wall `TestPublicRouteWhitelistExact`, scan `PublicPaths` 3개, access `chi.Walk`, vpn 예외 경로 0 |
| **D. 라우트 × 역할 매트릭스(거부 시 DB 불변 단언)** | vpn `TestRBACMatrix`, kc `admin_role_matrix_test`, scan `TestAC119`, scan IDOR `TestAC113` |
| **E. import·링크 경계** | vpn depguard, vault `go list -deps`, access `importcheck`(DB 드라이버 소유 규칙), scan 정규식 테스트(pgxpool·sql.Open은 database 패키지 안에서만, `helper_test.go:157`)+go/parser `*Pool` 메서드 동결(`dao_rule_test.go`), wall `modgraph_test`·`nocgo_test` |
| **F. 기동 거부(fail-closed)** | 체크섬 드리프트·DB가 바이너리보다 새 버전(vpn·wall·vault·access). 연결 설정을 되읽어 대조(vault·access). WAL·파일 권한(wall·vault). superuser·BYPASSRLS 거부(scan). 테넌트 없음 → `ErrNoTenant`(go). 설정 오류(go·kc) |
| **G. 규칙 ID 정적검사, 메시지에 "대신·이유"** | malgn-go `malgn check` 11규칙(R-TX-EXTERNAL 등), access `patterncheck` + 사유가 붙은 `allow.txt`, wall gosec 억제 원장 양방향 대조 |
| **H. 검사기 자기시험(검사가 헛돌지 않는지)** | kc `TestRouteTableCheckIsNotVacuous`, vpn `check-no-devauth` 역검사·`check-doc-refs --self-test`, access ci 0단계(위반 샘플 필수), wall 게이트 뮤테이션 |
| **I. 출시 산출물 심볼 검사(dev 코드 배제)** | vpn devauth 태그, access dev 키·해셔 |
| **J. 문서·설정 ↔ 코드 정합** | go `TestGuideQuotesRealFiles`·deploy_test, vpn `check-env-docs`, cloud deploy_test, scan AC 맵 대조, vault `frozen.sha256` |
| **K. 스킵 0 강제** | kc check-contract, scan `noskip_test` |
| **L. DB 제약·트리거로 불변량 강제** | wall(보존 365일 CHECK), vault(직무 분리·VERIFIED), scan `findings_guard`, go RLS 자동 부착 |
| **M. 의존성 허용 목록** | access `deps-allowlist.txt`(사유 1줄, 같은 커밋, indirect 우회 탐지). 1곳뿐 |

## 3. 어긋난 지점과 판단
1. **쿼리 도구**: sqlc(go·kc·cloud) / 직접 SQL(scan, 장비 4개) / sqlx(0곳). sqlc는 타입 생성+diff 게이트(kc), 직접 SQL은 동적 SQL 방지가 주석·grep 수준(vault·wall).
   - **권고**: 서비스형 sqlc(컬럼·타입 오류가 컴파일에서 잡힘), sqlx는 채택하지 않음(8절 1 — 대표가 sqlc 의도로 정정, 확정). 장비형은 SQLite sqlc 사례가 없어 직접 SQL+실DB 테스트 유지.
2. **계층과 경계**: 2단(go·cloud) / 3단(kc) / 서비스에 SQL 직접 작성(vpn 2만 줄, scan 1.2만 줄 쏠림) / 저장소 인터페이스(wall만) / 프로세스 경계(vault·access).
   - 경계 기계 강제는 5곳(E), 서비스형은 scan뿐. **권고**: handler→service→sqlc `Queries`(DAO 역할) + "DB 패키지 import는 저장 계층만"을 go test로 강제(scan·access 방식), 공통 적용.
3. **API 계약**: 생성형(kc) / 수기 스펙+대조 테스트(vault·scan) / 없음(나머지, TS 수기). **판단이 갈린다**: 생성형은 Nuxt 타입까지 잇지만 스펙 10,172줄 유지 비용, 대조형은 싸지만 TS 동기화 없음.
   - **권고**: P0 "스펙 정본+라우트 대조 테스트", P1 openapi-typescript 생성+diff 게이트.
4. **마이그레이션**: 직렬화는 PG advisory lock(go·scan), SQLite는 단일 writer. 번호는 연번 강제(vpn·wall·vault) vs 공백 허용(kc·cloud). 보조 장치로 테스트 시점 동결(vault), 적용 전 백업(access).
   - **권고**: 연번 강제로 통일. 공백 허용 사유가 kc는 "추정", cloud는 불명.
5. **권한 강제**: 등록 시점 panic(A) vs 표+매트릭스 테스트(D). **권고**: 둘 다. panic은 누락을, 매트릭스는 판정 오류를 잡는다.
6. **에러 형식**: 문자열 `{"error":"..."}`(go·cloud, kc는 `CODE:detail` 우회·M-03) vs 구조화 `{code,message,request_id,fields}`(vpn·wall·vault·scan·access). **권고**: 구조화. 안정 code가 있어야 i18n·테스트와 기계 대조된다(malgn-go 변경 필요).
7. **실DB 부재 시**: skip(go·cloud) vs 실패(kc·scan). **권고**: 게이트에서 skip 금지 — skip 허용 시 "통과"가 미실행이다.
8. **로컬 게이트**: `make gate`(vpn)·`ci.sh`(access)·`local-ci.py`(wall)·`check:contract`(kc)·없음(go·cloud·scan·vault). **권고**: 단일 진입점을 원격 CI도 같은 명령으로 실행.

## 4. 사고·반복 실수(규칙의 "이유" 재료)
- **cloud**: 직접 연결의 mTLS 헤더까지 신뢰한 인증 우회(`28ec1be`) → 신뢰 프록시 헤더만(go R-HEADER). CLI `--json` stdout 오염(`0b9f49d`) → 로그는 stderr.
- **scan**: 판정 입력을 app 역할로 쓸 수 있음(RV-492) → GRANT·트리거 이중 방어. KEV seq를 DB가 안 매김·앱 시각 사용·잠금 순서 오류 → 시각·순번은 DB 정본. TEST-NET 픽스처 거부, 호스트 시계 이탈.
- **vpn**: 배포 검증 스크립트의 결정적 FAIL 단언 3건(r1~r4, x86 실기 미실행) → 실기 증빙 게이트. ADR "실패 0" vs 코드 5% 드리프트, depguard 죽은 규칙.
- **wall**: 감사 보존 연장→단축 왕복 우회, KDF 상한 불일치, 412 재저장 필드 유실. 365일 값 3곳, 포트 경합 간헐 실패, 워크트리 33개 12G.
- **access**: 공유 워킹트리 다중 트랙 충돌("훅으로 못 막음"), T-203 판정 정정 11차(후속 커밋이 근거 무효화) → 결과 메타(커밋·dirty·해시) 강제. STATUS 갱신일 드리프트.
- **vault**: CLAUDE.md 구조 수치 수동 갱신 반복, rereview 11건.
- **kc**: CLAUDE.md "코드 없음" 방치, 스택 Hono→Go 교체, 저장소 밖 워크트리, 보안 지적 M1(유료 판정 Tx 전달)·M-01.
- **go**: 모듈 경로 2회 변경(34~43파일 일괄 수정), 검사 오탐(`44dbf2a`) → 공개 경로 먼저 고정.

반복 양상: (1) 매 리뷰 라운드에서 Major가 실제로 나온다(scan·wall·vault·access·vpn). AI 단독 구현은 보안 누락이 기본값이다. (2) 실행하지 않은 것을 "통과"로 주장한다(vpn·access). (3) 같은 값·수치가 여러 곳에 있어 드리프트한다(wall·vault·kc·scan docs 지도).

## 5. 표준 후보
형식: 내용 / 근거 / 적용 범위(공통·서비스·장비) / 강제 수단 / 도입 비용

**P0 — 처음부터 넣는다**
1. 라우트 등록 함수가 권한 인자를 필수로 받고, 없으면 panic / wall·vault·access / 공통 / 기계 / 낮음
2. 전역 인증 게이트 + 공개 경로 정확 집합 테스트 / wall·scan·access·vpn / 공통 / 기계 / 낮음
3. 라우트 × 역할 매트릭스 테스트(거부 시 DB 불변) + 교차 테넌트 IDOR 매트릭스 / vpn·kc·scan / 공통(IDOR은 서비스) / 기계 / 중간
4. 엄격 디코드 + 구조화 에러 봉투(code·request_id·fields), 내부 정보 미노출 / 6곳 / 공통 / 기계(단일 함수 + R-RESPONSE류 검사) / 낮음
5. 전진 전용·연번·sha256 마이그레이션, 드리프트 시 기동 거부. PG는 advisory lock / 8곳 / 공통 / 기계 / 낮음(malgn-go 재사용)
6. 트랜잭션 관문 1개 + Tx 안 외부 호출 금지 정적검사 / go·kc·vpn·vault·access·scan / 공통 / 기계(R-TX-EXTERNAL) / 낮음
7. 실DB 테스트, 게이트에서 skip 0 / 8곳·kc·scan / 공통 / 기계 / 중간(PG 컨테이너)
8. 테넌트 바인딩 fail-closed(`DB(ctx)`·`WithOrgTx`) + RLS FORCE + 접속 역할 검증 / go·scan·cloud / 서비스 / 기계 / 중간
9. 게이트 단일 진입점: build·vet·test(-race)·정적검사·govulncheck / vpn·access·wall / 공통 / 기계 / 중간
10. 규칙 ID + "대신·이유" 메시지 검사기, 문서와 규칙 ID 공유 / malgn-go / 공통 / 기계 / 낮음(이미 있음)

**P1**
11. import 소유 경계 go test(DB 드라이버는 저장 계층만) / scan·access·vault / 공통 / 기계 / 낮음
12. OpenAPI 정본 + 라우트·권한 대조 테스트 / vault·scan·kc / 서비스 우선 / 기계 / 중간
13. sqlc + 생성물 diff 게이트 / go·kc·cloud / 서비스 / 기계 / 낮음
14. 검사기 자기시험(위반 샘플 필수) / kc·vpn·access·wall / 공통 / 기계 / 낮음
15. HTTP 서버 4종 타임아웃 + 한계 상수 정본 파일 하나 / vpn·wall·vault·access·scan / 공통 / 기계(go 보완 필요) / 낮음
16. 감사 로그 append-only(트리거·GRANT) + 변경과 같은 tx / 5곳 / 공통 / 기계 / 중간
17. 시계 주입(Clock), 시각·순번은 DB가 정본 / kc·vault·scan 사고 / 공통 / 규율 + 테스트 / 낮음
18. 의존성 허용 목록(사유 1줄) / access / 공통 / 기계 / 낮음

**P2**
19. openapi-typescript TS 생성 + diff 게이트 / kc / 서비스 / 기계 / 중간
20. 출시 산출물 심볼 검사, dev 인증은 빌드 태그로 분리 / vpn·access / 장비 우선 / 기계 / 낮음
21. 문서 코드블록·env·구조 수치 ↔ 실물 대조 / go·vpn·vault 사고 / 공통 / 기계 / 중간
22. 장기 작업은 202 + job 상태머신, If-Match(428) / wall / 공통 / 규율 / 중간
23. 리뷰 지적 → 회귀 테스트 파일 / vault·vpn / 공통 / 규율 / 낮음

## 6. 제외할 것과 분리안
**제외(저장소 고유)**: 바이너리 다분할·SELinux·TUF·nftables·root helper(장비 위협 모델) / mTLS·자체 CA / 2호스트+Access+TOTP / `CODE:detail`·IPv6 /64 우회(kc) / schema 모드 role·search_path·SimpleProtocol / go.work 전용 의존(cloud) / `local-ci.py` 2,189줄 / 라운드별 마이그레이션·테스트 파일 증설(scan), 1MB+ 설계서, 21KB CLAUDE.md.

**분리안 (권고)**
- **공통 코어**: 5절 1·2·4·5·6·7·9·10·11·14·15·16·17·18
- **서비스형(PG)**: + 3(IDOR)·8·12·13·19, 분산 속도제한, 무중단 확장·축소 마이그레이션
- **장비형(SQLite)**: + 쓰기 1연결 IMMEDIATE/읽기 query_only, pragma 되읽기, 파일 권한 기동 거부, serve는 스키마 검증만(드리프트·미적용 시 거부)하고 적용 주체는 저장소별 — 기동 시 자동 적용 wall·vault / 별도 특권 migrate 명령 vpn(`main.go:202-205`)·access(`serve.go:166-176`) — +적용 전 백업(access), 20. 근거: vpn·wall·vault·access가 같은 규약에 수렴(각자 구현).

## 7. 공백(어느 저장소에도 없거나 약함)
- **원격 CI**: 실제로 도는 곳 0개(근거 강함). 로컬 게이트도 "돌렸다"는 주장에 의존.
- **분산 속도제한**: go·kc 프로세스 로컬(N노드면 N배).
- **malgn-go 서버 Read/WriteTimeout** 없음.
- **OpenAPI↔TS 동기화**: kc 1곳뿐(vpn·wall·cloud·access 수기 TS).
- **감사 로그**: 프레임워크에 없어 앱마다 각자(cloud `writeAudit`).
- **테넌트 내 행 소유권(IDOR) 헬퍼·테스트 틀**: 프레임워크 범위 밖.
- **실기 증빙 게이트**(결과에 커밋·dirty·해시): access 사후 보강 1곳(vpn 사고 근거).
- **커버리지 기준**: 8곳 없음·미확인. **malgn-go 버전 태그** 0건.
- **제안(근거 약함)**: N+1 탐지(access 의심 1건), 워크트리 정리 자동화(wall 12G), 페이징 헬퍼, OTel(go 미도입 외 근거 없음).

## 8. 표준화 쟁점(권고 채택, 사후 검토 — 대표 지시 "권고대로 진행". 대표가 직접 확정한 것은 1번뿐)
1. **쿼리 도구** (a) sqlc (b) sqlx (c) 직접 pgx — **권고** 서비스형 (a): 실적 3곳, 생성물 diff로 기계 검증. sqlx는 실적 0이라 근거 없음. **결정: sqlc + pgx 확정**(대표가 sqlx가 아니라 sqlc를 의도했다고 정정).
2. **malgn-go를 서비스형 코어로** (a) 강제 (b) 권장 (c) 독립 — **권고 채택(사후 검토)** (a), 선결 4개: 버전 태그, 구조화 에러(M-03), 서버 타임아웃, 러너 too-new 거부. millescan은 같은 기능(WithOrgTx·RLS·러너)을 따로 구현해 이행 비용 별도 산정.
3. **장비형 공통 lib** (a) 신설 (b) 규약 문서만 — **권고 채택(사후 검토)** 당분간 (b): 4곳 수렴은 확인, 공용 lib 소비자 요구는 근거 없음.
4. **계약** (a) 생성형 (b) 수기 스펙+대조 테스트 (c) 없음 — **권고 채택(사후 검토)** P0 (b), 서비스형 P1 TS 생성.
5. **계층** (a) 2단 (b) 3단+import 경계 테스트 — **권고 채택(사후 검토)** (b): 2단은 `main` 단일 패키지로 쏠림(cloud), 경계 미강제 시 서비스 1~2만 줄(vpn·scan).
6. **CI** (a) 원격 필수 (b) 로컬 단일 게이트+결과 메타 (c) 둘 다 같은 명령 — **권고 채택(사후 검토)** (c), 원격이 막히면 (b) 대체 경로 명시(wall).
7. **강제 도구** (a) golangci/depguard (b) go test 아키텍처 테스트 (c) 전용 CLI(`malgn check`) — **권고 채택(사후 검토)** (b)+(c): `go test` 하나로 돌고 자기시험 붙이기 쉬움. depguard는 죽은 규칙 사례(vpn).
8. **문서 예산** — **권고 채택(사후 검토)** CLAUDE.md는 규칙 한 줄 형식(go·vpn), 구조 수치는 검사로 대조하거나 적지 않음(vault·access·kc 드리프트).

## 9. 미확인
- vpn·access 규모가 워크트리 제외 값인지 / go·cloud DSN 통합·E2E 실제 통과 / kc·vpn·scan·access 실행 시간, 8곳 커버리지
- kc·cloud 마이그레이션 번호 공백 사유 / cloud가 go.work 없이 빌드되는지
- scan `noskip_test` 세부·agent 디렉터리 / access readiness·`labelsOf` N+1·`api.go` 1,222줄 비용 / vault 설정 로더 / vault·scan 프런트 계약
- malgn-go 사고 이력(hub 미조회) / 멀티 인스턴스 속도제한 운영 영향(kc 추론) / 각 STATUS 게이트 통과 주장의 실행 증빙
