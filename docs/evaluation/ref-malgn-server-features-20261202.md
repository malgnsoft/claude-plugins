# 참고 조사: malgn-server 기능 구성·개발 방식 → malgngo-core 적용안

- 작성일: 2026-12-02
- 성격: 읽기 전용 조사(어떤 저장소도 수정·빌드·실행하지 않음). 멀티테넌시는 제외, 보안은 "기능이 보안과 닿는 곳"만 언급.
- 표기: **[확인]** = 파일·줄·커밋을 직접 봄 / **[보조]** = 보조 조사자(하위 에이전트)가 확인했고 내가 일부만 표본 재확인 / **[추정]** = 해석.
- 경로 약칭: `S` = `/Users/hopegiver/workspace/malgn-server`, `C` = `/Users/hopegiver/workspace/malgn-server-ci`, `G` = `/Users/hopegiver/workspace/malgngo-core`, `D` = `/Users/hopegiver/workspace/claude-plugins/docs/architecture/go-ai-first/DESIGN.md`.

## 0. 한 장 요약

1. malgn-server 의 실제 크기는 과제에 적힌 것보다 훨씬 작다. git 추적 Java 는 **246개·80,808줄**(본체 약 176개·59,406줄 + 시험 70개·21,353줄)이다. "1,259개·42만 줄"은 `.claude/worktrees/` 복제본 5벌과 `work/_jsp` 산출물이 섞인 숫자다 [확인: `git ls-files '*.java'`, `find` 집계].
2. 이 프레임워크의 강점은 **기능 가짓수가 아니라 "길 하나" 규율**이다. JSON API 계층(`RestAPI`·`Json`·`APIFilter`)은 2026-11-09 에 AI 가 첫 시도에 맞게 쓰도록 재설계됐고(`S/docs/architecture/api-design.md`), 치트시트 한 장 + 한 화면짜리 `AGENTS.md` 템플릿 + 문서↔코드 양방향 대조 시험으로 고정했다. 방향은 malgngo-core 와 같고, 강제 수단은 우리가 더 강하다(컴파일·검사기·실DB 차분).
3. 우리에게 없으면서 실서비스 첫 프로젝트가 바로 필요로 할 것은 **로그인 한 벌(비밀번호 해시·시도 제한·감사 줄), 파일 올리기·내려받기, 외부 HTTP 클라이언트, 백그라운드 작업, 기동 전 점검 명령, SQLite 백업**이다. malgn-server 는 이 중 백그라운드 작업·백업을 **갖고 있지 않다**(프레임워크에 스케줄러가 없다 [확인]) — 이 둘은 참고할 선례가 아니라 우리가 처음 설계해야 한다.
4. 동결 전에 반드시 정할 것은 "기능"보다 **표면의 모양**이다: 로그인 라우트가 쓰는 세션 API, `Raw`/`Download`/`Upload` 라우트 종류, 에러 종류 집합(429 포함 여부), 감사·작업의 `core_` 테이블 예약, 설정 키의 폐기 절차. 구현은 대부분 동결 후에 넣어도 된다.
5. 넣지 말 것: 템플릿·뷰, 폼 HTML 생성, 엑셀·ZIP·썸네일, 벤더 SDK(S3·Gmail·OpenAI·OAuth·KMS), 범용 유틸 묶음(`Malgn.java` 4,294줄), 동적 쿼리 빌더, 메모리 캐시, 다국어. 이유는 6.3절.

## 1. 읽은 범위

**직접 읽음 [확인]**
- `S/CLAUDE.md`·`README.md`·`STATUS.md` 전문, `S/docs/README.md`(문서 지도) 전문.
- `S/docs/guides/api-cheatsheet.md` 전문(338줄), `S/docs/guides/templates/webapp-AGENTS.md` 전문, `S/docs/architecture/test-app.md` 1~7절, `S/docs/architecture/api-design.md` 앞 90줄(확정된 변경 1~10·구현 결과·결론).
- 샘플 앱: `S/webapp/WEB-INF/web.xml`·`inc/init.jspf`, `S/webapp/api/memos/_id.jsp`, `S/src/sample/MemoDao.java` 전문, 추적 파일 목록.
- 프레임워크 소스: 본체 전 파일의 줄 수, 주요 30여 클래스의 **공개 메서드 이름 목록**과 클래스 머리 주석(`db/DB`·`DataObject`·`ListManager`·`SQL`·`QueryLog`, `util/Form`·`Malgn`·`Http`·`Cache`·`Redis`·`S3`·`Gmail`·`Message`·`Language`·`Thumbnail`·`TempCleaner`·`DevErrors`·`OpenApi`·`Limits`·`Config`·`Auth`·`OAuthClient`·`OpenAI`·`HtmlSanitizer`·`Zip`·`ExcelX`·`Page`·`Pager` 등), `Malgn.rateLimit`·`loginFailed`·`auditLog`·`hashPassword`·`download` 의 문서 주석, 스레드·스케줄러 사용처 grep.
- 표본 재확인: `MalgnServer.java:506-524`(종료 대기), `S/docs/guides/operations.md:393-400`(update), `ConfigKeys.java:17,34`, `Limits.java:9-20`, `C/Jenkinsfile:28`(MIN_BODY), `S/bin/malgn` 의 백업 관련 grep.
- 우리 쪽: `D` 의 목차, 10~16장·18장(줄당 380~900자로 잘라 읽음), `G/STATUS.md`, `G` 폴더 구조, `G/docs/guide/README.md`, `malgngo-sample/guide_test.go` 앞부분, `G/internal/srvcfg/srvcfg.go` 의 `APP_*` 키 목록.

**보조 조사자가 읽음 [보조]** — 운영 기능·사고 이력·CI·시험 스크립트: `S/install.sh`, `operations.md` 발췌, `multi-node.md`, 릴리스 노트 38개(대부분 첫 문장), `docs/reviewer` 일부(blank-page-rootcause 전체, devops-gap, audit-fable, 페르소나 INDEX), `docs/reports` 감사 3건 요약과 파이프라인 리포트 86건의 결과 줄, `template-bench.md`, `tomcat-migration.md`, `StartupGuard`·`ConcurrencyLimitFilter`·`LruSessionManager`·`TenantFilter` 머리·핵심부, `C/README.md`·`host/*.sh` 머리말·`security/patterns.tsv`·Jenkinsfile 단계명, 시험 스크립트 10종 머리말.

**읽지 못함(숨기지 않는다)**
- 프레임워크 메서드 **본문**(대부분 이름·주석만 봄). `Malgn.java`·`Form.java`·`DataObject.java` 의 동작 세부, `KeyTool`(2,603줄)·`AES`·`KeyVault`·`AuthKeys` 등 암호·키 계열(보안 담당 조사 범위), `tenant/` 패키지(멀티테넌시 제외), `json/`(org.json 서드파티).
- `S/bin/malgn` 3,008줄 본문, `docs/reviewer` 의 review-*/security-* 약 55개 본문, `docs/malgn/history/`, `src/malgn/RELEASE-NOTES-2.0.0.md`, `ci-deploy.md`·`bundle-spec.md`·`app-process.md` 본문, 506개 커밋 전수(키워드 검색만).
- 형제 프로젝트 `malgn-auth`·`malgn-guard`·`malgn-mcp`·`malgn-go` 는 폴더 목록만 봤다(내용 미확인).
- `G` 의 Go 소스 본문(45,958줄)은 읽지 않았고 판정은 `D`·`STATUS.md`·폴더 구조에 근거한다. `D` 6~9장(api·flow·model·db)은 이번에 읽지 않았다.

## 2. malgn-server 기능 지도와 malgngo-core 대조

규모는 본체 Java 줄 수. 판정: **있음 / 부분 / 없음 / 일부러 안 함**(우리 쪽 근거는 `D` 장 번호).

| 영역 | malgn-server 위치·규모 | 핵심 | 우리 상태 |
|---|---|---|---|
| 서버 조립·기동 | `src/server/` 67파일·16,896줄(시험 포함), `MalgnServer.java` 1,212 | 임베디드 Tomcat 을 그대로 쓰고 Valve·필터만 얹음. 필터·세션·쿠키는 설정이 아니라 코드가 건다 | **있음**(`app.Main`, D10) |
| 라우팅(JSON API) | `util/APIFilter` 155, `RestAPI` 853 | 파일 위치 = 주소, `_id` = 경로 값, `public/` 만 무인증(기본 거부), 주소 모양 검사 → CORS → 인증 → 찾기 순서 고정 | **있음**(폴더↔URL 검사, 대상별 라우터, D6·14) |
| 화면 라우팅·뷰 | JSP + `Page` 103, `Template` 1,649, `template2/` 약 1,750 | JSP 파일 = 화면, `include-prelude` 로 공용 초기화 자동 포함, 이스케이프 끌 수 없음 | **일부러 안 함**(JSON API 전용, 프런트는 OpenAPI 로만 연결, D1) |
| 입력 검증 | `RestAPI.in()` 체인, `Form` 1,763 | API: `in("x").required().maxLen(200).str()` 위반 즉시 400 + `fields`. 화면: `addElement` 속성 문자열 + 클라이언트 스크립트 생성 | **있음**(구조체 태그, 모르는 필드·중복 키 거부, D12) |
| 응답·에러 봉투 | `RestAPI` | `{"success","data"}`/`{"success":false,"error":"CODE","message","fields"}`, 표준 상태 11종, 헤더 고정 | **있음**(`errs` 닫힌 집합, 에러 봉투) |
| DB 접근 | `db/` 7파일 4,585줄 | `DataObject` 상속 DAO(`item()`→`insert/update`, `find`), `ListManager` 페이지, `SQL` 빌더, `?` 바인딩 | **있음·더 강함**(sqlc 생성 쿼리만, 문자열 조립 금지) |
| 페이지 | `ListManager` 585, `Pager` 302 | 총건수 방식 + `listMode 0`(한 건 더 읽어 `has_next` 만) | **있음**(`page.Page[T]`, 커서) |
| 트랜잭션 | `DataObject.startTrans/endTrans` | 수동 시작·종료. 요청 끝에 안 돌려준 커넥션을 필터가 롤백·회수(`DB.openRequestScope`) | **있음·더 강함**(`Read/Write/Tx` 콜백, 문장 수 강제) |
| 쿼리 타임아웃 | `DB.java` 머리 주석 | 기본 30초, 무제한 없음 | **있음**(`APP_DB_STATEMENT_TIMEOUT`) |
| 읽기 전용 DB | `Config.getRoJndi`, tenants `<rodb>` | 읽기 복제본 연결 | **부분**(읽기 풀 분할은 있음, 복제본은 없음) |
| 변경 기록(행 단위) | `db/QueryLog` 77 | 쓰기 쿼리를 `tb_query_log` 에, 민감 컬럼명 15종 자동 마스킹 | **없음**(`tx.Audit` 구현 전) |
| 감사 줄 | `Malgn.auditLog` (`Malgn.java:1403-1438`) | 사건·행위자·결과·상세 한 줄, 로그 위조 방지·길이 상한, 예외 없음 | **없음**(`core_audit_log` 구현 전, D12) |
| 로그인·세션 쿠키 | `util/Auth` 879, `AuthKeys` 824, `AuthRevoke` 204, `AuthToken` 312 | 서명·암호화 쿠키(상태 없음) + 폐기 목록, API 는 Bearer 토큰 | **부분**(서버 저장 세션은 있음, 로그인 라우트·API 없음) |
| 비밀번호 해시 | `Malgn.hashPassword/verifyPassword/needsRehash` (`Malgn.java:2034-2085`) | `pbkdf2$반복$솔트$해시`, 옛 형식 읽기, 로그인 성공 때 재해시 판정 | **없음**(구현 전) |
| 속도·로그인 시도 제한 | `Malgn.rateLimit`, `loginFailed/loginBlocked/loginSucceeded` (`Malgn.java:1262-1342`) | 프로세스 메모리, 키는 해시로 저장, 키 수 상한, 거부는 세지 않음, 로그인은 IP+계정 키·지수 지연·영구 잠금 없음 | **없음**(구현 전) |
| 동시 요청 상한 | `server/ConcurrencyLimitFilter` 605 | 전역 2000·Host 별 64, 초과 시 503 + Retry-After, 끌 수 없음 [보조] | **없음**(요청 기한만 있음) |
| CSRF | `Form.csrfCheck`, `Malgn.isCsrfValid` | 폼 토큰 방식(화면마다 호출) | **있음·더 강함**(`CrossOriginProtection` 무조건) |
| 파일 올리기 | `Form.saveFile`, `FormUpload` 637 | 확장자 허용·이중 확장자·내용 판별, 업로드 폴더는 서버가 고정 | **없음**(`route.Upload` 구현 전) |
| 파일 내려받기·서비스 | `Malgn.download` (`Malgn.java:3015-3023`), `server/DataAliasValve`·`Support` 약 1,000 | 원본 이름 필수(없으면 400), 링크 거부, `octet-stream` 고정·`nosniff`·`no-store`, Range 없음 | **없음**(`route.Download` 구현 전) |
| 객체 저장소 | `util/S3` 470 | 서명 URL(GET/PUT/POST) 생성만 | **없음**(D16-D 미결) |
| 이미지·엑셀·ZIP | `Thumbnail` 171, `Excel*` 약 1,100, `Zip` 384 | 한도(행·셀·항목 수) 내장 | **일부러 안 함**(권고, 6.3절) |
| 외부 HTTP | `util/Http` 513 | 사설 주소 차단, 응답 크기 상한, 총 시간 상한(기본 300초), 로그 비밀 마스킹 | **없음**(`adapters` 구현 전) |
| 메일·문자·알림 | `Malgn.mail`(+`MailThread`), `Gmail` 235, 개발용 `src/dev-mail-sink.py` | SMTP 직접 발송(스레드). 문자·푸시는 없음 [확인: 클래스 없음] | **없음** |
| 캐시 | `util/Cache` 120(파일), `Redis` 548 | 단순 TTL 저장 | **없음** |
| 다국어 | `Message` 147, `Language` 157 | 로케일별 메시지 파일, reload | **없음** |
| 스케줄러·백그라운드 | **없음** [확인: `ScheduledExecutor`·cron·Quartz 사용처 0. 내부 데몬은 `TempCleaner`·풀 reaper·`MailThread` 뿐] | 배치는 프레임워크 밖(JSP·외부 cron 으로 추정 [추정]) | **없음**(`jobs` 구현 전) — 선례 없음 |
| 임시 파일 정리 | `util/TempCleaner` 365 | 프로세스 안 데몬 스레드(컨테이너에 cron 이 없어도 동작), 24시간 경과분, 링크 안 따라감 | **부분**(세션 `Purge` 주기 실행만) |
| 설정 관리 | `Config` 522, `ConfigKeys` 168, `Limits` 112, `server/ServerConfig` 431 | 파일 셋(server·app·tenants), 모르는 키 기동 거부, 폐기 키 단일 표(`RETIRED`), 숫자 한도는 [최소,최대]·무제한 없음 | **부분**(환경 변수 검증·`APP_ENV` 필수는 있음, 폐기 키 표·모르는 `APP_*` 거부는 없음 [확인: `srvcfg.go` 에 해당 문구 없음]) |
| 기동 전 점검 | `bin/malgn check`·`doctor`, `server/StartupGuard` 339, `ServerConfigCheck` 110 | 점검 명령과 기동이 **같은 Java 검증 함수**를 씀. 운영 모드 위반은 기동 거부 | **부분**(기동 시 검증은 있음, 서버를 띄우지 않는 점검 명령은 없음 — 하위 명령은 `serve·migrate up·openapi·check`) |
| 로깅 | `Malgn.errorLog`, `server/ThrottledHandler` 174, 접근 로그 | 일 순환, 반복 예외 10초 5건 제한(1.5GB/분 폭주 경험 후) [보조] | **있음**(`slog` JSON·상관 ID·마스킹). 반복 로그 억제는 없음 |
| 개발 모드 가시화 | `util/DevErrors` 294 | 개발 모드에서만 "조용한 실패"(SQL 오류·템플릿 변수 오타)를 콘솔·화면 배너로. 운영에서는 바이트 불변 | **부분**(`APP_ENV=dev` 는 있음. 개발 전용 진단 출력은 미확인) |
| 헬스·통계 | `/__tenant/health`, `/__tenant/stats`(토큰 파일) | 헬스는 정보 없이 200/503. 통계는 요청 수·상태 계열·거절·지연 5구간 | **부분**(`/healthz`·`/readyz` 있음, 지표 없음 D16-D) |
| 종료 정렬 | `MalgnServer.shutdown`, `InflightValve` 54 | 연결 수가 아니라 **진행 중 요청 수** 0 이 200ms 이어질 때까지. 프록시 60 > stop 60 > drain 45 | **있음**(`APP_SHUTDOWN_GRACE`, 두 번째 신호 즉시 종료) |
| 설치·업그레이드·롤백 | `install.sh`, `bin/malgn update|rollback`(3,008줄 중) | 서명·해시 검증 필수, `bin lib VERSION` 만 폴더 교환, 멈추기 전 검증, 실패 자동 복귀, 한 세대 보관 | **없음**(운영 절차는 OPS.md 로 미룸, D13) |
| 백업 | **없음** [확인: `bin/malgn` 에 백업 명령 없음, 문서 안내만] | — | **없음**(SQLite 백업 구현 전) — 선례 없음 |
| 스키마 마이그레이션 | **없음** [확인: 샘플은 `schema.*.sql`·`seed.*.sql` 을 설치 스크립트가 넣음] | — | **있음·앞섬**(`migrate`, 두 버전 줄, 스키마 범위 검사) |
| 테스트 지원 | `src/test-*.sh|py` 15종, `src/malgn/test-java` | 격리 설치(임시 폴더·전용 DB) → HTTP 단언 145건 → HTTP 방어 20건 → 전 사이트 회귀, 약 10초 | **있음·앞섬**(`routetest.Run` 표준 묶음, 실DB, skip 0) |
| 문서·규약 | `CLAUDE.md`, `docs/guides/api-cheatsheet.md`, `templates/webapp-AGENTS.md` | 정본 하나 + 요약 템플릿 + 문서↔코드 대조 시험 | **있음**(`docs/guide/`, 포인터 실재 시험) |
| OpenAPI | **없음**(`util/OpenApi` 348 은 외부 공공 API 호출기지 문서 생성기가 아님 [확인: 메서드 `addParameter·read·getDataSet`]) | — | **있음·앞섬**(자동 생성 + 응답 대조) |
| 확장·플러그인 | **없음**(서블릿 필터·`web.xml` 이 유일한 확장점, 필터 이름 예약) | — | **일부러 안 함**(우회 표면 비공개, D2-3) |
| 관리자 화면 | **없음**(프레임워크는 제공하지 않음, 통계는 JSON 한 개) | — | **없음**(`admin` 대상 구현 전 — 화면이 아니라 라우트 대상) |
| 외부 연동·웹훅 | `OAuthClient` 366, `OpenAI` 368, `OpenApi`, KMS 3종. **수신 웹훅 틀 없음** [확인] | 발신 연동만 | **없음**(`webhooks` 대상 구현 전) — 선례 없음 |
| 배포 파이프라인 | 별도 저장소 `C`(Jenkins, VM) | 6절·4절 | **없음**(D18 후속) |

## 3. 개발 방식·규약

### 3.1 새 기능 하나를 넣는 절차(JSON API 기준) [확인]
1. `webapp/api/<자원>.jsp` 파일을 만든다 — 주소는 파일 위치가 정한다. 라우터·설정 등록이 없다.
2. 첫 줄 `api.allow("GET","POST")`, 입력은 `api.in(..)` 체인으로만, 응답은 `ok/created/noContent/item/list/fail` 여섯 개로만.
3. DAO 는 `src/<패키지>/XxxDao.java`(`DataObject` 상속, 모범 `S/src/sample/MemoDao.java`): `list`→`ListManager`, `read`→`DataSet`(없으면 빈 값), `add`→새 id/0, `modify`·`remove`→`boolean`. 엔드포인트가 이 반환형을 그대로 `api.list/item/fail` 에 잇는다.
4. `src/test-sample-app.py` 에 상태 코드·응답 모양 단언을 같이 추가한다.
5. 확인은 `src/test-sample-app.sh`(약 10초) → `local-check.sh`(3~4분).

### 3.2 반복을 줄이는 장치
- **자동 포함**: `web.xml` 의 `include-prelude` 가 `init.jspf`(화면)·`api.jspf`(API)를 맨 앞에 넣는다. 엔드포인트에는 import·객체 생성이 없고 변수 `api` 하나만 보인다.
- **응답 메서드가 흐름을 끝낸다**: `api.ok()` 등이 `SkipPageException` 을 던져 `return` 누락·이중 출력 실수 지점을 없앴다(`api-design.md` 결론 1).
- **출력 경로 하나**: 모든 응답이 `RestAPI.write` 를 지나 헤더·이스케이프가 고정된다. 끄는 인자가 없다.
- **null 금지 규약**: `DataSet` 은 절대 null 이 아니고 빈 값을 돌려준다(`S/CLAUDE.md` 규칙).
- 코드 생성기는 없다 [확인]. 반복 축소는 상속(`DataObject`)과 자동 포함에 기댄다.

### 3.3 사람·AI 가 틀리기 쉬운 곳을 막는 법
- **문서↔코드 양방향 대조**(`S/src/test-api-docs.py`): 문서에 나온 `api.메서드(` 가 소스 공개 메서드에 있는지, 소스 공개 메서드가 치트시트에 모두 나오는지, 인용 경로가 실재하는지, 샘플이 문서 규칙을 지키는지, "삭제됨"이라 적은 옛 이름이 되살아나지 않았는지. 정규식이 메서드를 하나도 못 읽으면 스스로 실패한다 [보조].
- **치트시트의 "흔한 실수 ❌→✅" 절**과 **"쓰지 말 것(옛 API → 대체)" 표**: 틀린 예시는 `jsp-bad` 블록으로 표시해 검사에서 뺀다.
- **`bin/malgn check` 의 옛 패턴 경고**: `webapp/api` 의 `request.getParameter`·`out.print` 등을 잡는다. `bin/malgn jspc` 가 삭제된 API 사용을 배포 전 컴파일 오류로 잡는다.
- **건너뜀·0건 실행을 통과로 세지 않는다**: `run-malgn-tests.sh` 는 종료 코드에 더해 `N passed, 0 failed` 줄이 있어야 통과 [보조].
- **사고마다 이름 붙은 회귀 시험**: `test-bin-malgn.sh` 에 과거 사고 두 건이 박혀 있다 [보조].
- **리뷰 페르소나 14종**(`S/docs/reviewer/personas/`): 시험 판별력(검사를 지워도 시험이 깨지는가), 문서 주장 검증, fail-closed 판정, 배포·롤백 운영자 등 [보조].
- 약점: 규칙 대부분이 **문서 + 정규식**이다. `api.allow` 를 빼먹어도 컴파일되고 모든 메서드가 통과한다(치트시트 1절 10번이 스스로 인정). 우리의 컴파일·검사기 강제보다 약하다.

### 3.4 CI 저장소가 하는 일 [보조]
- `C`(malgn-server-ci): GitHub 에 올리지 않고 배포 서버 VM 에만 두는 파이프라인 저장소. 서버 저장소에 푸시할 수 있는 사람이 서명 키를 쥔 코드를 못 바꾸게 하려는 권한 분리다.
- `host/local-check.sh`: 저장소 상태 → 보안 선행(lib 신뢰 목록·jar 재현 빌드 바이트 일치·민감 경로 변경 분석·위험 패턴 11종) → 빌드·단위(JDK 8, 21) → 샘플 앱 격리 설치 시험.
- `host/run-pipeline.sh`: 서명 태그 확인 → 보안 검증 → sandbox 빌드 → 서명 → 카나리 → 롤링 → 전 사이트 회귀 → 리포트. `--fast` 는 서명까지만 하고 인자로만 켠다.
- `host/publish.sh`·`promote.sh`: 시험 로그의 커밋·해시가 공개할 파일과 같은지 다시 대조한 뒤에만 공개. fast 결과는 pre-release, 같은 태그를 느린 배포로 통과시킨 뒤 승격.
- `malgn-server-ci-sample-app` 은 **앱이 아니다**. CI 저장소의 클론(브랜치 `feature/sample-app-ci` 작업본)이고, 실제 샘플 앱은 `S/webapp/` + `S/src/sample/` 이다.

## 4. 운영 기능과 이력 [보조, 일부 표본 재확인]

### 4.1 운영 기능의 핵심 설계
- **점검과 기동이 같은 코드**: `bin/malgn check` 와 서버 기동이 같은 Java 검증(`ServerConfigCheck`·`ConfigKeys check`·`TenantsCheck`)을 부른다. bash 사본을 두지 않는다. 사본이 있던 시절 "check 는 통과했는데 기동은 실패"가 있었다.
- **업그레이드**: 서비스를 멈추기 전에 새 트리 검증을 끝내고, 폴더 이름 바꾸기로 교체, 실패 자동 복귀, 이전 한 세대만 보관(`operations.md:393-416` — 393~400 재확인). `--yes` 는 질문만 건너뛰고 검증은 건너뛰지 않는다.
- **종료 정렬**: 진행 중 요청 수로 기다린다(`MalgnServer.java:506-524` 재확인). 대기 값의 크기 순서를 문서 표로 고정.
- **폐기 설정 키 단일 표**: `ConfigKeys.RETIRED`(키 → 사유)에 있으면 기동 거부, 메시지에는 키 이름만(`ConfigKeys.java:17,34` 재확인).
- **숫자 한도에 무제한 없음**: `Limits.RANGES`(재확인).
- **쓰기 경로는 둘뿐**(`data/`·`work/`), 설치 폴더가 쓰기 가능하면 운영 기동 거부.

### 4.2 반복된 사고와 교훈
14일(2026-10-29~11-11) 동안 커밋 506개·태그 39개, 파이프라인 기록 86건 중 성공 39건.

| 유형 | 사례 | 재발 방지 장치 | 우리에게 주는 교훈 |
|---|---|---|---|
| "못 찾으면 빈 값" → 빈 화면 200 | DB 의 경로 값이 틀려 템플릿이 0바이트, 오류 없음(2회 이상) | 스모크 본문 최소 512바이트 기본(`C/Jenkinsfile:28` 재확인), 템플릿 fail-closed | 스모크·헬스 시험은 상태 코드만 보지 말고 본문을 본다. 우리 `routetest` 는 스키마 대조라 이미 닫혀 있다 |
| 배포물 포장 결함 | 맥 메타데이터 `._*` 299개, `.editorconfig` 가 update 허용 목록 밖, PAX 헤더(3~4회) | 릴리스 최상위 항목 ↔ update 허용 목록 대조 시험, `check-release-paths.py` | 장비형 설치본을 만들면 "설치본 내용 ↔ 업그레이드 허용 목록" 대조가 필요 |
| 시험 환경이 원인인 실패 | 1.8.0 이 8번 만에 통과, 서버 결함 0건(사내 앱의 DB 값·연결 한도·손 링크) | 사내 앱을 관문에서 빼고 **자기 샘플 앱**으로 교체 | 참조 프로젝트(`malgngo-sample`)를 관문의 유일한 대상으로 두는 현재 방식이 맞다 |
| "거부한다"는 주장과 실제 불일치 | 틀린 설정을 check 가 통과, 오타가 조용히 기본값, "기동 거부"가 실제로는 미로드 기동 | 같은 코드 공유, init 실패 = 컨텍스트 실패 | 문서의 "거부"는 시험으로만 주장한다 |
| 스텁이 가린 결함 | 롤백 잡이 한 번도 정상 실행되지 않은 것으로 보임(하네스가 `checkout` 을 스텁) | 실제 경로 실행 | 롤백·복구는 **실제로 돌려 본 것만** 지원한다고 쓴다 |
| 로그에 비밀 | `sh -xe` 가 계정 파일을 찍어 로그 24개에 시험 비밀번호 | `set +x`, 저장 전 로그 비밀 검사 | 리포트·로그를 저장하기 전 비밀 패턴 검사 |
| 시간·플랫폼 의존 시험 | 벽시계 보정으로 실패 → 단조 시계 | skip 을 실패로 처리하는 스위치 | 우리는 skip 0 을 이미 강제 |
| 같은 버전 재배포 거부로 번호 결번 | 1.6.3·1.6.8·1.10.0 | (규칙 유지) | 시험용 버전 공간(rc)을 따로 둔다 |
| 잦은 호환 파괴 | "사용자가 아직 없다" 전제로 1.7·1.9·1.10.1·1.11·1.12 연속 | 릴리스 노트 "동작이 바뀌는 것" 절 | **실사용 프로젝트 없이 감사만으로 API 를 다듬으면 계속 깨진다** — 동결 전 실제 프로젝트 1개가 필요 |

성능 쪽: 끊긴 DB 앞에서 요청 스레드가 600초 묶이던 것을 JDBC 타임아웃 자동 부착으로 해결(1.4.8), 템플릿 반복 재스캔 제거(1.11.0, 목록 2.5~2.9배), 요청 경로의 정규식 재컴파일 제거(1.9.0), 힙 512m OOM 후 2g 를 최소선으로. 성능 기준선은 아직 없다(`S/STATUS.md` "다음").

### 4.3 malgn-server 의 부채·약점
- **만능 클래스**: `Malgn.java` 4,294줄에 요청 읽기·리다이렉트·쿠키·해시·메일·파일·날짜·속도 제한·감사 로그가 함께 있다 [확인: 공개 메서드 목록]. AI 가 "어디에 있나"를 고르기 쉽지만 경계가 없다.
- **공개 가변 상태**: `DataObject` 는 `where`·`params`·`orderby` 등 공개 가변 필드를 갖고, `clear()` 가 일부만 비워 조건이 섞일 수 있다고 클래스 주석이 스스로 경고한다 [확인: `DataObject.java` 머리 주석].
- **SQL 조립이 가능한 표면**: `addWhere("status = 1")`·`setOrderBy` 가 문자열을 받는다. 안전은 규약(`?` 바인딩)에 기댄다.
- **LIKE 이스케이프를 앱이 한다**: `MemoDao.escapeLike` — 프레임워크 `addSearch` 가 와일드카드를 이스케이프하지 않는다 [확인: `MemoDao.java` 주석].
- **속도 제한이 프로세스 메모리**: 서버 N대면 한도가 N배, 재시작 시 초기화(주석이 스스로 명시).
- 백업·스케줄러·마이그레이션·OpenAPI 생성·수신 웹훅이 없다.
- 실기 미확인이 많다: 실제 Linux+systemd 에서의 보안 강제, AWS 실호출, PostgreSQL 운영 부하, 성능 기준선.
- Tomcat 9.0.x 지원 종료 2027-03-31.

### 4.4 Go 에 옮기면 안 되는 것(자바에 묶인 설계)
- `DataObject` 상속 DAO, `item()` 로 값을 쌓는 가변 상태 → 우리는 sqlc 생성 함수.
- 예외로 흐름 끝내기(`SkipPageException`) → Go 는 핸들러 반환값(이미 그렇게 함).
- `include-prelude` 로 변수를 암묵 주입(`m`·`auth`·`p`·`f`) → Go 는 명시 인자.
- 요청 시점 파일 탐색 라우팅(`api/` 폴더를 요청마다 해석, 캐시 없음) → 우리는 등록 시점 + 폴더↔URL 검사로 같은 효과.
- `null` 대신 빈 `DataSet` → Go 는 `(값, error)` + `errs.NotFound`.
- 스레드로컬 커넥션과 요청 끝 회수 → 우리는 콜백 범위가 수명을 닫는다.
- 정적 메서드 묶음(`Malgn.time`, `Malgn.md5` …) → 표준 라이브러리.

## 5. 없는데 실서비스에 필요한 기능 (중요도순)

각 항목: malgn-server 의 해법 → 우리에게 맞는 Go 방식(**채택 / 변형 채택 / 채택 안 함**) → 이유.

### 5.1 로그인 한 벌: 세션 API + 비밀번호 해시 + 시도 제한
- malgn-server: `hashPassword`(형식 문자열에 알고리즘·반복 수를 넣고 `needsRehash` 로 점진 상향, `Malgn.java:2034-2085`), `loginBlocked → 비밀번호 확인 → loginFailed/loginSucceeded` 세 줄 순서(`Malgn.java:1299-1342`). 키는 IP+계정, 지수 지연, 영구 잠금 없음, 계정 단독 키로는 막지 않음(잠금 악용 방지).
- **변형 채택**. 해시 형식 문자열(`알고리즘$매개변수$솔트$해시`)과 `needsRehash`, "IP+계정 키·지수 지연·영구 잠금 없음" 규칙은 그대로 가져온다. 다른 점: (가) 알고리즘은 PBKDF2 가 아니라 구현 시점의 표준 권고(argon2id 계열)를 보안 담당 조사 결과로 정한다, (나) 세 줄 순서를 프로젝트가 직접 쓰지 않게 **코어의 로그인 함수 하나**(자격 확인 콜백을 받아 차단 확인 → 확인 → 기록 → 세션 회전까지)로 묶는다. malgn-server 에서는 순서가 문서 규약이라 빠뜨릴 수 있다.
- 서비스형은 `core_rate_limits`(D12), 장비형은 프로세스 메모리 — malgn-server 의 메모리 방식(키 해시 저장·키 수 상한·차단 중 기록은 마지막까지 보존)이 장비형 구현의 직접 참고가 된다.
- **동결 전 필수(표면)**: 로그인·로그아웃 라우트가 부를 `route` 쪽 세션 API(D16-A 에 미결로 이미 적혀 있다).

### 5.2 파일 내려받기·올리기 (`route.Download`·`route.Upload`·`Raw`)
- malgn-server: 내려받기 규약이 한 메서드에 고정(`Malgn.java:3015-3023`: 원본 이름 필수, 링크 거부, `octet-stream` 고정, `nosniff`, `private, no-store`). 올리기는 확장자 허용 목록 + 이중 확장자 + 내용 판별, 저장 위치는 서버가 정하고 앱은 못 바꾼다. 쓰기 경로는 둘뿐.
- **채택**(D12 기본값과 같다). 추가로 가져올 것 세 가지: ① 저장 루트를 설정이 아니라 코어가 고정하고 기동 때 "코드 폴더와 겹치지 않음·쓰기 가능"을 검증, ② 임시 파일 정리 주기 작업(`TempCleaner`: 링크 안 따라감, 경로가 얕으면 거부), ③ "DB 저장 실패 시 고아 파일 정리"를 표준 시험으로(D15 추가 시나리오 ⑤에 이미 있음).
- **동결 전 필수(표면)**: 라우트 종류와 옵션 이름. 응답이 JSON 봉투가 아닌 유일한 길이라 `routetest` 의 스키마 대조·OpenAPI 생성에 예외 자리를 미리 정해야 한다.

### 5.3 감사 기록 (`tx.Audit` + 자동 `admin` 감사)
- malgn-server: `auditLog(사건, 행위자, 결과, 상세)` 한 줄 — 예외를 던지지 않고, 로그 위조(개행) 방지·길이 상한·비밀값 금지. `QueryLog` 는 민감 컬럼명 15종을 자동 마스킹.
- **변형 채택**. 네 칸 모양(사건·행위자·결과·상세)과 "본문은 저장하지 않는다·민감 키 마스킹"은 가져온다. 파일 한 줄이 아니라 `core_audit_log` 행으로, 업무 쓰기와 **같은 트랜잭션**에 넣는다(D8). 프로젝트가 직접 부르는 방식은 빠뜨리므로 `admin` 쓰기는 자동 기록(D12)이 맞다.
- **동결 전 설계**: `core_audit_log` 컬럼과 `tx.Audit` 시그니처. 구현은 `admin` 대상과 함께.

### 5.4 외부 HTTP 클라이언트 (`adapters`)
- malgn-server: `Http` — 사설 주소 차단(`setBlockPrivateNetwork`), 응답 크기 상한, 읽기 타임아웃을 피하는 느린 서버용 **총 시간 상한**(기본 300초), 로그의 비밀 마스킹. 1.9.0 에서 사설 주소 차단을 기본으로 바꿔 호환이 깨졌다.
- **채택**. D10 의 `adapters` 정의와 같다. 추가로 가져올 것: **총 시간 상한**(연결·읽기 타임아웃과 별개)과 "처음부터 닫힌 기본값"(나중에 닫으면 호환 파괴). 우리는 호스트 허용 목록까지 요구하므로 더 닫혀 있다.
- **동결 전 설계**: 생성자 시그니처와 `flow` 전용 import 규칙의 미결(D16-A "adapters 는 flow 에서만").

### 5.5 백그라운드 작업 (`jobs`·`worker`)
- malgn-server: **없다**. 프로세스 안 데몬 스레드(`TempCleaner`·풀 reaper)와 메일 스레드뿐이고, 재시도·점유·정기 실행 틀이 없다. 메일은 스레드로 보내고 실패하면 사라진다 [추정: `MailThread` 본문 미확인].
- **채택 안 함(선례 없음) → D11 설계대로 자체 구현**. malgn-server 에서 가져올 것은 한 가지: "컨테이너에 cron 이 없어도 돌도록 정기 정리는 프로세스 안에서"라는 판단(`TempCleaner.java:19`). 장비형이 정확히 이 조건이다.
- **동결 전 설계**: `core_jobs` 테이블과 `func(ctx, job) error` 시그니처, 종료 순서에 worker 정지 자리.

### 5.6 기동 전 점검 명령 + 설정 키 수명 관리
- malgn-server: `bin/malgn check` 가 서버와 같은 검증 코드를 부르고, 폐기 키는 `RETIRED` 표 하나, 숫자 한도는 `RANGES` 표 하나. 모르는 키는 기동 거부.
- **채택**(작다). ① `<실행파일> doctor`(가칭): DB 에 접속해 설정 검증·스키마 범위·쓰기 경로 권한을 확인하고 수신은 하지 않는다 — `app.Main` 의 기동 순서 앞부분을 그대로 재사용. 장비형 설치·업그레이드 직후 "켜도 되는가"를 묻는 유일한 수단이다. ② `APP_` 접두어인데 코어가 모르는 환경 변수는 기동 거부(오타가 조용히 기본값이 되는 사고 유형, 4.2절). ③ 폐기 키 표(이름 → 대체 안내). 지금은 폐기한 키가 없어 비어 있지만 **표가 있는 자리**를 동결 전에 만든다.
- 주의: 프로젝트 자신의 환경 변수는 `APP_` 를 쓰지 않는다는 이름 예약이 선행돼야 ②가 성립한다 [미확인: 현재 예약 여부].

### 5.7 SQLite 온라인 백업·복구 (장비형)
- malgn-server: 없다(문서 안내뿐, 복구 훈련도 후속).
- **자체 설계**. 교훈만 가져온다: "스텁으로 시험한 롤백은 돌지 않았다" → 백업은 **복구해서 읽어 보는 시험**까지가 기능이다. 하위 명령 `backup <경로>`(온라인 스냅숏) + 복구 후 스키마 범위 검사.
- **동결 전 설계**(D13 이 "코드 구조를 정하는 항목"으로 이미 분류).

### 5.8 동시 요청 상한(과부하 보호)
- malgn-server: 전역·Host 별 상한, 초과 시 짧게 기다린 뒤 503 + `Retry-After`, 끌 수 없음.
- **변형 채택(전역만)**. 속도 제한(사용자별·시간창)과 다른 것이다: DB 풀보다 많은 요청이 들어와 전부 기한 초과로 죽는 것을 막는다. Go 는 고루틴이 싸서 급하지 않지만 SQLite(쓰기 1개) 장비형에서는 대기열이 곧 장애다. 설정 키 하나(`APP_MAX_INFLIGHT`)와 503 봉투. 동결 후 추가 가능(설정 키 추가는 호환).

### 5.9 지표·관측
- malgn-server: 토큰 파일로 여는 통계 한 개(요청 수·상태 계열·거절·지연 5구간), 접근 로그에 신뢰 프록시를 거친 IP 와 실제 연결 IP 를 따로 기록.
- **변형 채택**. 헬스는 정보 없이, 지표는 인증된 별도 경로라는 원칙만 가져온다. 형식은 D16-D 미결대로 OPS.md 에서 정한다. 동결 후.

### 5.10 메일·알림
- malgn-server: SMTP 직접 발송 + 개발용 **더미 수신기**(`src/dev-mail-sink.py`: 보내지 않고 `.eml` 로 저장).
- **채택 안 함(코어) / 프로젝트 `adapters` + `jobs`**. 발송은 벤더 의존이고 재시도가 필요하므로 작업 큐 위의 어댑터다. 가져올 것은 "개발·시험에서는 실제로 보내지 않는 수신기"라는 발상뿐이고, 이는 `adapters` 시험 규약(가짜 서버)으로 흡수된다.

### 프로젝트에 맡기는 것이 나은 것
템플릿·화면, 폼 HTML, 엑셀·ZIP·썸네일, 객체 저장소 SDK, OAuth·LLM 클라이언트, 다국어 메시지, 캐시, 읽기 복제본. 공통점은 ① 프로젝트마다 요구가 다르고 ② 코어가 강제할 불변량이 없으며 ③ `adapters` 틀 하나(5.4)가 있으면 안전하게 붙는다.

## 6. AI 개발에 도움 되는 장치

### 6.1 옮길 만한 것 (개발 방식 상위 5)
1. **API 표면 ↔ 가이드 양방향 대조 시험**. 우리는 "가이드의 경로 포인터가 실재하는가"(`malgngo-sample/guide_test.go`, `check` 의 `doc-paths`)와 공개 식별자 골든(`internal/apisurface`)은 있다. 없는 것은 **"공개 식별자가 모두 가이드·README 에 한 번 이상 나오는가"와 "가이드에 나온 식별자가 실재하는가"**다. `apisurface` 골든 목록을 입력으로 쓰면 작은 시험 하나다. 효과: 공개 API 를 추가하고 문서를 안 고친 상태, 삭제한 이름이 문서에 남은 상태를 기계가 잡는다.
2. **"흔한 실수 ❌→✅" 절과 "쓰지 말 것(옛 → 대체)" 표를 가이드의 고정 절로**. 치트시트 4·5절이 그것이다. 우리는 검사기 메시지가 고칠 방향을 알려 주지만(D2-4), 검사기가 못 잡는 실수(상태 코드 고르기, 201/200/204)는 문서 표가 필요하다. 일관성 실험에서 갈린 지점을 이 절의 재료로 쓴다.
3. **기능 → 코어 기능 → 시험 매트릭스**(`test-app.md` 5절): 참조 프로젝트의 각 화면이 어느 코어 기능을 보이고 어느 단언이 지키는지 한 표. `malgngo-sample` 에 같은 표를 두면 "이 기능의 정답 코드는 어디"와 "코어 기능 중 샘플이 안 쓰는 것"이 동시에 보인다.
4. **문서마다 "확인 방법과 한계" 절**(치트시트 6절): 무엇이 정본인지, 기계 확인이 무엇을 보는지, 확인하지 못한 것. 우리 `D` 의 `(미확인)` 표기와 같은 정신이고, 프로젝트용 가이드(`docs/guide/*.md`)에도 같은 절을 둔다.
5. **실패 이력에서 페르소나·회귀 시험을 뽑는 순환**: 사고 하나 = 이름 붙은 회귀 시험 하나 + (유형이 반복되면) 리뷰 페르소나 하나. 특히 "시험 판별력 감사"(검사를 지워도 시험이 깨지는가)는 우리 변이 시험과 같은 목적의 값싼 판이다.

그 밖에 참고: 프로젝트에 복사하는 **한 화면짜리 AGENTS 요약 + 정본 포인터**(우리 `docs/guide/templates/CLAUDE.md` 가 이미 같은 구조), **STATUS.md 3,000바이트 상한**(이미 사내 표준).

### 6.2 우리가 이미 앞선 것
- **소유권 증명**: malgn-server 는 "내 메모만 고친다"를 DAO 의 `WHERE user_id = ?` 로 손으로 쓰고 시험 단언("남의 메모 403")으로 확인한다. 우리는 검사기가 쿼리마다 증명하고 못 읽으면 위반이며, 차분 게이트가 실DB 로 대조한다(D14·15).
- **fail-closed 검사기**: malgn-server 의 규약 검사는 정규식 + 경고가 많다(`check` 의 옛 패턴 경고, 평문 비밀 후보 경고). 우리는 렉서·문법 기반이고 해석 불가 = 위반이다.
- **우회 표면 비공개**: malgn-server 는 `request`·`response`·`out` 이 엔드포인트에 그대로 보이고 "쓰지 않는다"가 문서 규칙이다. 우리는 컴파일이 막는다.
- **트랜잭션 수명**: 수동 `startTrans/endTrans` + 요청 끝 회수 안전망 대 콜백 범위 + 문장 수 강제.
- **스키마 마이그레이션·버전 범위 검사, OpenAPI 자동 생성과 응답 대조** — malgn-server 에 없다.
- **실험 기반 일관성 측정**(`claude-plugins/docs/evaluation/consistency-experiment-20261202/`): malgn-server 는 "AI 첫 시도 통과율 측정"을 스스로 "아직 하지 않은 것"으로 적었다(`api-design.md` 구현 결과 마지막 항, 치트시트 6절).
- **실DB·skip 0·엔진 적합성 시험·변이 시험**.

### 6.3 넣지 말아야 할 것과 이유
| 넣지 말 것 | malgn-server 규모 | 이유 |
|---|---|---|
| 템플릿·뷰 엔진 | 약 3,500줄 + 감사 18건 수정(1.12.0) | JSON API 전용이 범위(D1). 이스케이프·include 경로가 독립된 공격면이고 릴리스 5개가 여기에 쓰였다 |
| 폼 HTML·클라이언트 검증 생성 | `Form` 1,763 | 프런트 몫 |
| 엑셀·ZIP·썸네일 | 약 1,650줄 | 압축 폭탄·셀 수 한도 같은 고유 결함군을 코어가 떠안는다. 필요한 프로젝트의 `flow`/`worker` 에서 라이브러리로 |
| 벤더 클라이언트(S3·Gmail·OpenAI·OAuth·KMS) | 약 2,600줄 | 프로젝트 간 공통 불변량이 없다. `adapters` 생성자 하나로 충분 |
| 범용 유틸 묶음 | `Malgn` 4,294 | 표준 라이브러리와 겹치고 "같은 일의 길 둘"이 된다(원칙 ④ 위반) |
| 동적 쿼리 빌더(`SQL`·`addWhere`) | 약 800줄 | 소유권 증명·SQL 검사의 전제(정적 쿼리)를 깬다 |
| 메모리·파일 캐시 | `Cache` 120 | 무효화 규칙이 프로젝트마다 다르고, 코어가 제공하면 격리 증명 밖의 읽기 경로가 생긴다 |
| 다국어 | 약 300줄 | 에러 봉투는 코드 + 고정 문구, 번역은 프런트 |
| 사이트별 동시 요청 한도·통계 | `ConcurrencyLimitFilter` 일부 | 멀티테넌시 범위(제외). 전역 상한만 5.8 |
| 서명 번들·설치기·업데이트 도구를 코어 모듈에 | `bundle/` 약 4,800줄, `bin/malgn` 3,008 | 장비형 **제품**의 포장 계층이지 웹 모듈이 아니다. 별도 저장소(malgn-server 도 CI 를 분리했다) |
| "끌 수 있는 보안 옵션" | — | malgn-server 가 14일 동안 반복해 지운 것이 이것이다(`ConfigKeys.RETIRED` 의 `auth*`·`strict*`·`securityHeaders`). 처음부터 만들지 않는다 |

## 7. 우선순위

가치는 4원칙 기준(①단순·보안 ②AI 속도 ③유지보수 ④일관성), 크기는 상대(소·중·대), 위험은 새 결함이 생길 가능성.

### ① 공개 API 동결 전에 반드시
| 항목 | 가치 | 크기 | 위험 | 비고 |
|---|---|---|---|---|
| 로그인·로그아웃이 쓰는 세션 API 를 `route` 표면에 확정(5.1) | ①④ 높음 — 없으면 프로젝트마다 다르게 만든다 | 중 | 중(세션 회전·쿠키) | D16-A 미결. 첫 프로젝트가 가장 먼저 부딪힌다 |
| `Raw`·`Download`·`Upload` 라우트 종류와 OpenAPI·`routetest` 예외 자리(5.2) | ④ 높음 | 중 | 중 | 표면만 확정, 구현은 뒤로 가능 |
| 에러 종류 집합 확정: 429(속도 제한)·503(과부하) 자리 | ④ 높음 | 소 | 낮음 | 닫힌 집합이라 나중에 추가하면 호환 문제. malgn-server 표준 표는 11종(치트시트 2-3) |
| 예약: `core_` 테이블 이름(`core_audit_log`·`core_jobs`·`core_rate_limits`), `APP_` 환경 변수 접두어, 모르는 `APP_*` 거부, 폐기 키 표 자리(5.6) | ①③ 높음 | 소 | 낮음 | 나중에 닫으면 호환 파괴(malgn-server 1.9.0 의 교훈) |
| 실제 프로젝트 1개로 표면을 써 보기 | ③④ 매우 높음 | 대 | — | malgn-server 가 실사용 없이 다듬다 호환을 5번 깼다(4.2). 기능 추가가 아니라 동결의 조건 |

### ② 동결 전에 설계만 (구현은 뒤)
| 항목 | 가치 | 크기 | 위험 |
|---|---|---|---|
| `tx.Audit` 시그니처·`core_audit_log` 컬럼(5.3) | ①④ | 소(설계) / 중(구현) | 중 |
| `adapters` 클라이언트 생성자·import 규칙(5.4) | ①④ | 소 / 중 | 중(SSRF 판정) |
| `jobs` 핸들러 시그니처·`core_jobs`·종료 순서(5.5) | ②④ | 중 / 대 | 높음(점유·재시도·중복 실행) |
| 비밀번호 해시 형식 문자열·`needsRehash`·로그인 함수 모양(5.1) | ① | 소 / 중 | 중 |
| SQLite 백업 하위 명령과 복구 검증(5.7) | ①(장비형) | 소 / 중 | 중 |
| `doctor` 하위 명령 이름과 종료 코드(5.6) | ②③ | 소 / 소 | 낮음 |

### ③ 동결 후 추가 가능
- 속도 제한 구현(장비형 메모리판 → 서비스형 DB판), 전역 동시 요청 상한(5.8), 지표(5.9), 임시 파일 정리 주기 작업, 반복 로그 억제, 개발 모드 진단 출력(`DevErrors` 식: 운영에서는 바이트 불변), `govulncheck` 게이트.
- 개발 방식 5개(6.1)는 코어 공개 API 와 무관하므로 언제든 넣을 수 있다. 다만 1번(표면 ↔ 가이드 대조)은 **동결 직전 재감사와 같이** 넣는 것이 값이 크다 — 동결하는 표면이 문서에 빠짐없이 있는지를 그 시험이 증명한다.

### 장비형(SQLite, 단일 설치)에 특히 필요한 것
1. **`doctor`(기동 전 점검)**: 현장에서 "켜도 되는가"를 묻는 유일한 수단. malgn-server `check` 가 설치·업그레이드 절차의 중심이다.
2. **SQLite 온라인 백업 + 복구 검증**: 복제본이 없는 단일 설치에서 유일한 복구 수단.
3. **프로세스 안 정기 작업**: cron·외부 큐가 없다고 가정(`TempCleaner` 의 판단). `jobs` 의 서버 프로세스 내 실행 허용(D11)이 이것이다.
4. **쓰기 경로 고정과 기동 검증**: 쓰기 가능한 곳은 데이터·작업 폴더 둘뿐, 실행 파일 폴더가 쓰기 가능하면 운영 거부.
5. **업그레이드 = 멈추기 전 검증 → 교환 → 자동 복귀 → 한 세대 보관**: 코어가 아니라 제품 포장 계층의 일이지만, 코어가 맞춰 줄 것이 하나 있다 — "이전 바이너리가 새 스키마에서 기동하는가"(D15 시나리오 ③, 이미 확인됨).
6. **프로세스 메모리 속도 제한·전역 동시 요청 상한**: SQLite 쓰기 1개 조건에서 대기열 보호.
7. **빌드 태그로 엔진 드라이버 제외**(D16-A 에 이미 있음).

## 8. 확인하지 못한 것

- 프레임워크 메서드 본문 대부분(이름·주석 기준 판정). 특히 `Form.saveFile` 의 내용 판별 방식, `MailThread` 실패 처리, `Cache`·`Redis` 사용 방식, `Auth` 쿠키의 폐기 흐름.
- malgn-server 로 만든 실제 앱에서 배치·스케줄 작업을 어떻게 돌리는지(프레임워크에 없다는 것만 확인).
- 보조 조사자의 주장 중 내가 재확인한 것은 6건(1절 표본)뿐이다. 사고 횟수는 문서에 명시된 사례만 센 하한이고, 파이프라인 실패 47건의 건별 원인은 분류하지 않았다.
- `malgn-auth`·`malgn-guard`·`malgn-mcp`·`malgn-go` 의 내용. 이름상 인증·보안·MCP·Go 선행 시도로 보이나 [추정] 대조하지 않았다.
- `G` 의 Go 소스 본문과 `D` 6~9장. "부분/없음" 판정은 `D` 16장 B·`G/STATUS.md` 의 미구현 목록과 `srvcfg.go` 의 키 목록에 근거한다. 개발 모드 진단 출력, 반복 로그 억제, 프로젝트 환경 변수의 `APP_` 접두어 예약 여부는 코드로 확인하지 않았다.
- 비밀번호 해시 알고리즘 선택, 세션·토큰 설계의 보안 평가는 보안 담당 조사 범위라 다루지 않았다.
- 비밀 값: 조사 중 본 것은 공개된 시연 계정(`S/CLAUDE.md`·`test-app.md` 에 적힌 샘플 로그인)과 릴리스 서명 키 **공개** 지문(`S/README.md`)뿐이고, 비공개 키·비밀번호 값은 열지 않았다. CI 로그에 시험 비밀번호가 남았던 이력은 `S/docs/reviewer/devops-gap-2026-11-04.md` 2절에 위치만 적는다.
