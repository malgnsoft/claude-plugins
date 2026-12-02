# malgn-server 보안 기능·사고 이력 조사 → malgngo-core 적용안 (2026-12-02)

- 성격: 읽기 전용 조사. 어떤 저장소도 고치지 않았고, 빌드·서버 실행·네트워크·DB 접속은 하지 않았다. malgngo-core 는 `mktemp -d` 복제본(HEAD `319e689`)으로 읽었다.
- 범위 제외: 멀티테넌시(사이트 격리·`tenants.xml`·`TenantFilter`·사이트별 한도).
- 표기: **[확인]** = 파일·줄·커밋을 직접 봄. **[하위조사]** = 하위 조사 에이전트가 보고했고, 그중 일부만 직접 재확인함(재확인한 것은 따로 적음). **[추정]** = 코드를 읽고 추론함(실행하지 않음). **[일반지식]** = Go 표준 라이브러리에 대한 일반 지식으로, 이 저장소에서 확인한 사실이 아님.
- 비밀 값은 옮기지 않았다. `conf/app.xml`·`conf/tenants.xml`·`conf/keys/` 는 열지 않았다.

---

## 0. 읽은 범위 (숨기지 않음)

**"Java 1,259개"의 실체.** 이 숫자 중 약 990개는 `.claude/worktrees/agent-*` 5개 안의 사본이다 [확인: `find` 집계]. 실제 소스는 다음과 같다.
- 프레임워크 `src/malgn/src`: 130개
- 프레임워크 시험 `src/malgn/test-java`: 44개
- 서버 실행기 `src/server/src`: 39개
- 서버 시험 `src/server/tests`: 26개
- 샘플 앱 `src/sample`: 5개
- 합계 약 260개. 이 밖에 `work/_jsp`(컴파일 산출물)가 있다.

| 구분 | 읽은 것 | 읽지 않은 것 |
|---|---|---|
| 루트 문서 | `CLAUDE.md` 전체, `STATUS.md` 전체 | `README.md` |
| 커밋 이력 | `git log --oneline` 506개 중 보안 키워드 매칭 약 190줄 전체, 커밋 `54adb71` diff | 나머지 커밋 diff |
| 릴리스 노트 | 1.9.0·1.12.0·1.12.1 전문, `src/malgn/RELEASE-NOTES-2.0.0.md` 목차 | 나머지 34개 |
| 감사 보고서 | `docs/reviewer/audit-fable-v1.6.2-v1.6.7-2026-11-02.md`(결론·F-01·F-02·F-07·F-08·후속 제안), `docs/reviewer/overreach-security-2026-11-02.md` 전문 | 나머지 61개 리뷰 문서 |
| 가이드 | `docs/guides/operations.md` 11절(보안 강제 정책) | `docs/malgn/SETUP.md`(300KB), `app-config-and-compat.md`, `api-cheatsheet.md` 본문 |
| 프레임워크 코드 | 클래스 설명 주석과 관련 메서드: `Auth`(1~140행, 600~660행), `AuthToken`(1~80행), `AuthKeys`(설명 주석), `Malgn`(CSRF 909~1060행, 속도 제한 1110~1340행, 감사 1405~1470행, 보안 헤더 1474~1540행, 내려받기 3005~3090행), `Http`(SSRF 부분), `RedirectPolicy`·`HtmlSanitizer`·`APIFilter`(설명 주석), `Form`(업로드 거부 목록·내용 판별), `DB`(sqlFilter 규칙), `KeyVault`(설명 주석), `AES`(CBC/GCM 주석) | `KeyTool`(2,603줄), `Template`·`template2` 본문, `OAuthClient`, `S3`, `TrustedProxies` 본문, `Zip`, `Json` |
| 서버 코드 | `StartupGuard`·`HiddenPathValve`·`MultipartLengthValve`·`ThrottledHandler`·`ClientIpValve`·`LruSessionManager`·`ConcurrencyLimitFilter`·`DataAliasValve`·`FileTransfer` 설명 주석 | `MalgnServer.java` 본문, `bundle/` 패키지 |
| 샘플 앱 | `src/sample/*.java` 전체, `webapp/auth/login.jsp`, `webapp/error.jsp` 앞부분, `web.xml` 오류 페이지 | 나머지 JSP |
| 원본 프레임워크 `~/workspace/malgn`(malgn-server 가 갈라져 나온 1.20.x) | `SECURITY-AUDIT.md` 3절(요약)·8절(Critical·High 상세) | `SECURITY-AUTH-DESIGN.md`, `SECURITY-KEY-DESIGN.md`, `SECURITY-PROGRESS.md`(838KB) |
| `bin/malgn`(셸) | 읽지 않음(`operations.md` 의 설명으로 대신함) | — |

**형제 저장소.** malgn-auth·malgn-guard·malgn-server-ci·malgn-server-ci-sample-app·malgn-go 는 하위 조사 에이전트 1개가 읽었다. 그중 다음은 내가 직접 다시 확인했다.
- `malgn-auth/src/lib/password.ts` 1~25행
- `malgn-auth/src/services/AuthService.ts` 1~40행
- `malgn-guard/internal/netguard/netguard.go` 의 `BlockedIP`·`Unmap`·`DialControl`

**malgngo-core.** 다음을 읽었다.
- 설계 정본 `DESIGN.md`: 보안 관련 줄(12장 표 전체, 6·8·10장 일부)
- `internal/auth/auth.go` 함수 목록
- `internal/server/server.go` 의 보안 헤더 131~134행과 CSRF 159~166행
- `config/config.go`·`config/secret.go` 의 앞부분
- `go.mod`(go 1.27)

---

## 1. malgn-server 보안 기능 목록과 구현 방식

| 영역 | 구현 (근거) | 평가 |
|---|---|---|
| **로그인 쿠키(Auth)** | 서버 세션이 아니라 **암호화하고 서명한 상태 없는 토큰**이다. 형식은 `a1.kid.B64(IV‖CT).B64(TAG)`이다. AES-128-CBC로 암호화한 뒤 HMAC-SHA256을 붙이고(encrypt-then-MAC), 서명(TAG)은 상수 시간으로 먼저 확인한 다음에 복호화한다. 헤더에 IAT(발급)·AT(최초 로그인)·EXP(절대 만료)가 있다. 쿠키 이름을 서명에 묶어 다른 쿠키 자리에 옮겨 붙일 수 없다. 알고리즘을 고르는 필드가 없다(`AuthToken.java:15-31`) [확인] | 잘 만든 봉투다. 다만 상태가 없어서 폐기가 약하다(아래 로그아웃 행) |
| 키 목록 `auth.keys` | 맨 위 키로 서명하고 목록의 모든 키로 검증한다. 형식 오류가 한 줄이라도 있으면 파일 전체를 쓰지 않는다. 약한 키(서로 다른 바이트 8개 이하, 주기 반복, 등차수열)는 거부한다. 키가 없으면 로그인 불가(fail-closed)이고 기본 키도 임시 키도 없다. 로그에 키 값·경로를 남기지 않는다(`AuthKeys.java:36-55, 381`) [확인] | **채택 가치 높음** |
| 만료 | 유휴 만료는 슬라이딩 방식이다(`authValidTime`, 기본 7200초). 절대 만료(`authAbsoluteTime`)는 기본 꺼짐이다. 서버 간 시계 차이를 5분까지 허용한다(`Auth.java:20-22`, `AuthToken.java:41`) [확인] | 절대 만료가 기본 꺼짐인 것은 약점이다. 우리는 둘 다 기본으로 둔다 |
| 쿠키 속성 | 운영 모드는 Secure·HttpOnly를 강제하고 앱이 false로 지정해도 무시한다. SameSite 기본은 Lax다(`Auth.java:113-124`, 1.9.0 노트) [확인] | 같다 |
| 세션 고정 | 쿠키 모드는 해당 없다. 세션 모드는 원래 ID를 바꾸지 않았고(`Auth.java:36-41` "SEC G-02 안내"), 1.9.0 에서 새 로그인 때 `changeSessionId()` 를 하도록 고쳤다 [확인] | 사고 이력 → 2절 |
| 로그아웃 폐기 | `delete()` 가 (쿠키 이름, 최초 로그인 시각)을 **그 JVM 메모리의 폐기 목록**(`AuthRevoke`)에 올린다. 문서 스스로 "다른 서버·재시작 뒤에는 효력이 없다"고 적는다(`Auth.java:29-32`) [확인] | **따라 하면 안 됨**. 우리는 DB 세션의 `Revoke`·`RevokeUser` 로 이미 앞서 있다 |
| 서버 측 일괄 폐기 | `getAuthTime()` 을 앱의 `session_valid_after` 와 비교하라고 권한다(앱 몫) [확인] | 우리는 `RevokeUser` 가 있다 |
| **API 토큰** | `RestAPI.issueToken` 은 같은 봉투를 형식 `t1` 로 쓰고, HKDF로 쿠키와 다른 키를 파생한다. `RestAPI.java` 에 폐기(revoke) 기능은 없다(`grep -c revoke` = 0) [확인] | 폐기할 수 없는 토큰은 따라 하지 않는다 |
| API 인증 기본 거부 | `APIFilter` 의 처리 순서는 다음과 같고 끌 수 없다. ① 주소 모양 검사(영문·숫자·`_-./` 외, 인코딩, `;`, WEB-INF는 400) ② CORS(허용 목록이 있을 때만, `*` 는 시작 거부) ③ `/api/public/` 외에는 Bearer 필수(없는 주소도 401) ④ 파일 이름으로 엔드포인트 결정. 알 수 없는 init-param 이 있거나, 필터 매핑이 prefix 전체를 덮지 않으면 시작을 거부한다(`APIFilter.java` 설명, 커밋 `f26a80e`·`1babc49`) [확인] | 우리 `route/public` 대 `route/me` 구조와 같은 생각이다. 우리는 컴파일·check 로 강제하므로 더 강하다 |
| **비밀번호 해시** | **프레임워크에 없다.** 샘플 앱 `src/sample/PasswordHasher.java` 에만 있다. PBKDF2WithHmacSHA256 120,000회, 솔트 16바이트, 결과 256비트, 상수 시간 비교다. 저장 형식은 해시 16진수와 별도 솔트 컬럼뿐이라 알고리즘·반복 수가 기록되지 않는다(**업그레이드 경로 없음**). 프레임워크에는 한 번만 해시하는 `Malgn.sha256(str, salt)` 가 남아 있고, 주석이 "비밀번호 저장에는 약하다"고 적는다 [확인] | 약점이다. 우리는 코어 API로 둔다(DESIGN 12장) |
| 계정 존재 숨김 | `UserDao.authenticate` 는 없는 ID에도 더미 해시를 한 번 계산하고, 응답 문구를 하나로 통일한다(`UserDao.java:16-25`, `login.jsp`) [확인] | malgn-auth 는 더미 해시를 "비용 증폭기"라 폐기하고 **응답 데드라인**(250ms)으로 바꿨다(`AuthService.ts:6-9,32`) [확인]. 우리는 데드라인 쪽을 고른다 |
| 비밀번호 정책·재설정·이메일 인증 | malgn-server 에는 없다(샘플은 `maxbyte` 만 둠) [확인: 샘플]. malgn-auth 는 14~128자이고, HIBP range API 를 1.5초 시간 제한으로 부르며 실패하면 통과시키고 감사에 남긴다 [하위조사, 14~128자는 확인] | — |
| **무차별 대입·속도 제한** | `Malgn.rateLimit(key,max,win)` 는 슬라이딩 윈도 카운터다. `loginFailed/loginBlocked/loginSucceeded` 는 5회 실패/900초부터 30초→900초까지 두 배씩 늘리고 영구 잠금은 없다. **키 설계 규칙**: 차단 키는 `IP\|계정`, IP 단독은 실패만 세서 높은 임계, 계정 단독은 알림 전용(남의 계정을 잠그는 악용 방지). 키는 SHA-256 해시로만 저장·기록한다. 저장 키 상한 50,000(LRU)이고, 로그인 맵은 별도라 차단 중인 기록은 밀려나지 않는다. 인자가 틀리면 거부한다(`Malgn.java:1114-1340`) [확인]. **한계**: 옵트인이고 JVM 메모리라 서버 N대면 한도도 N배다. **샘플 앱은 쓰지 않는다**(`webapp` 에서 `loginFailed` 0건) [확인] | 키 설계는 **채택**한다. 옵트인과 메모리 방식은 따라 하지 않는다 |
| **CSRF** | 옵트인이다. 브라우저마다 무작위 쿠키 `MCSRF`(22자)를 두고, 쿠키와 범위(scope)에 묶은 HMAC 토큰을 쓴다. 상태가 없고 유효 시간은 3600초이며 재사용할 수 있다. 헤더 `X-CSRF-Token` 또는 `_csrf` 로 받는다(`Malgn.java:909-1060`). 사이트 밖에서 온 POST는 기록만 한다(`Auth.java:632-660`) [확인] | 우리는 `http.CrossOriginProtection` 을 무조건 걸어 **앞서 있다** |
| **XSS** | 출력: Template `{{ }}` 은 1.12.0부터 항상 이스케이프하고 `\|raw` 로만 예외를 둔다. 입력: `Form.get()` 이 HTML 토크나이저와 태그·속성 허용 목록으로 값을 다시 쓴다. URL은 디코딩한 뒤 검사하고 iframe 임베드는 예외로 둔다(`HtmlSanitizer.java` 설명) [확인] | 입력 쪽 필터는 따라 하지 않는다(원본 감사 C1-07 호환 회귀). 우리는 JSON 전용이고 CSP 가 `default-src 'none'` 이다 |
| **SQL 인젝션** | 바인딩을 권장한다. `strictColumns`·`strictOper`·`strictFields`(식별자 문법·연산자 허용 목록)가 기본 켜짐이다. **실행 중 정규식 탐지기 `sqlFilter`**(off\|log\|block\|audit, 기본 log)가 다중 문장·주석·`INTO OUTFILE`·`xp_cmdshell` 등을 잡는다(`DB.java:145-211, 440-480`) [확인] | 실행 중 탐지는 소음이 심했다(2절 L5). 우리 정적 검사기가 **앞서 있다** |
| **업로드** | 기본 거부 확장자(서버 실행 확장자와 html·htm·exe·sh)에 `denyExtExtra` 를 더한다. 이중 확장자 거부는 항상 켜짐이다. **내용 판별**(확장자별 시그니처 표, 앞 1,024바이트)도 항상 켜짐이다. 저장명은 빈 이름을 원자적으로 선점하고, UUID 이름은 옵트인이다(`Form.java:54-66, 795-830, 1014-1030`). multipart는 Content-Length가 없으면 411, 상한을 넘으면 413이다(`MultipartLengthValve`) [확인] | 내용 판별과 411/413은 **채택**한다. 기본이 거부 목록인 점은 따라 하지 않는다(원본 감사 C2-01 RCE) |
| **업로드 파일 서비스 `/data`** | 서버가 직접 서비스한다. GET/HEAD/OPTIONS만 받고, 경로는 한 번만 디코딩한 뒤 점·슬래시·역슬래시·NUL·제어문자가 든 모든 형태를 거부한다. `NOFOLLOW_LINKS` 로 열고, **서비스할 때마다 저장된 바이트가 확장자와 맞는지 다시 검사**한다(.jpg 로 올린 HTML 거부). 디렉터리 목록은 없고, 동시 전송 슬롯이 있다(`DataAliasValve.java` 설명) [확인] | **채택 가치 높음** |
| **내려받기** | `Malgn.download(path, filename, bw)` 는 다음을 한다. filename 필수(없으면 400), `application/octet-stream` 고정, `nosniff`, `Cache-Control: private, no-store`, `Content-Disposition` 정화, 마지막 요소가 링크면 403. **그러나 path 는 호출자가 만든 임의 경로이고 루트 가두기가 없다**(`Malgn.java:3013-3070`) [확인] | 응답 헤더 규칙은 채택한다. 루트를 가두지 않는 점은 따라 하지 않는다 |
| 숨김 경로 | `/html/`·`/assets/` 아래 `.html` 은 404이고 끌 수 없다. 컨테이너의 정규화를 믿지 않고 다시 정규화한다(`;` 파라미터, `\`, `.`/`..`, 대소문자) [확인] | 생각은 채택(정규화는 한 번, 판정은 한 함수) |
| **보안 헤더** | 항상 붙는다: `nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`. HSTS는 HTTPS 요청일 때만 붙고, 신뢰 프록시의 `X-Forwarded-Proto` 만 믿는다. **CSP 기본 정책은 없다**(설정 문자열을 그대로 쓴다). 값에 CR/LF나 ASCII 밖 문자가 있으면 그 헤더만 빼고 기록한다(`Malgn.java:1486-1540`) [확인] | 우리 쪽이 더 엄격하다(DENY·no-referrer·CSP 기본) |
| **열린 리다이렉트** | `RedirectPolicy` 의 허용 호스트는 현재 호스트, 사이트 목록, 서버 목록 셋에서만 온다. 포트·스킴·IP·단독 `*` 은 금지하고, `*.x` 는 하위 도메인만 허용한다. 최대 200개이고 막힌 이동은 로그로 남기되 속도를 제한한다(`RedirectPolicy.java:1-60`) [확인] | 우리 `Raw` 리다이렉트에 **채택**할 대상이다 |
| **외부 HTTP(SSRF)** | `Http` 는 1.9.0부터 기본으로 사설망·루프백·링크로컬·예약 대역을 차단한다. IPv6 6to4·NAT64에 묻힌 IPv4도 판정한다. 리다이렉트는 직접 따라가며 매번 목적지를 다시 검사하고, 출처가 바뀌면 인증 헤더와 본문을 빼고 보낸다. 헤더 제어문자를 제거하고, 응답 크기 상한(5천만 자), 전체 소요 시간 마감, 로그 비밀 가림을 둔다. **스스로 적은 한계**: "검사한 뒤 연결할 때 DNS가 바뀌는 경우(DNS rebinding)는 막지 못한다"(`Http.java:23, 164-226, 306`) [확인] | 채택한다. 다만 **연결 시점 검사로 그 틈을 닫는다**(malgn-guard `DialControl` [확인]) |
| **비밀·설정 암호화** | `KeyVault` 는 봉투 암호화다. 형식은 `ENC:v1:{키id}:{용도}:{B64}` 이고 AES-256-GCM이며 **용도별 HKDF 파생**이라 다른 용도로 쓰인 값은 풀리지 않는다. AWS KMS·NHN KMS를 지원한다. 키 교체는 키 id로 한다(`KeyVault.java` 설명). `bin/malgn vault wrap-app/wrap-all` 은 평문 비밀을 일괄로 감싸고, 다시 풀어 원문과 같은지 확인한 뒤에만 쓴다 [확인] | 용도 묶기는 **채택**한다 |
| 마스터 키 전달 | **환경변수로 넘긴 마스터 키·토큰 값은 운영 기동 거부**다. 이유는 `/proc/<pid>/environ`·`docker inspect`·`systemctl show-environment`·덤프·자식 프로세스로 새기 때문이다. 파일(600, 링크 아님, root 소유이면 tmpfs 전달)이나 컨테이너 시크릿 마운트로만 받는다(`operations.md` 11절) [확인] | **우리 설계("환경 변수로만")와 정면으로 다르다** → 4절 A3 |
| 암호 유틸 | `AES` 인스턴스 메서드는 CBC에 고정 IV이고 무결성 검증이 없다. deprecated로 남겼고 패딩 오라클 위험을 문서에 적었다. 새 형식은 정적 AES-GCM `v2:` 이다(`AES.java:23-36, 162, 295-302`). `SecureRandom` 을 쓴다 [확인] | 옛 CBC를 남긴 것은 부채다 |
| **감사 로그** | `Malgn.auditLog(event,user,result,detail)` 는 옵트인이다. 탭으로 구분한 7칸(사이트가 있으면 8칸)이다. 줄바꿈·탭·제어문자·U+2028/2029·방향 제어문자·역슬래시를 보이는 이스케이프로 바꾼다. 칸별 길이 상한이 있고(이벤트 64, 사용자 100, 결과 16, 경로 200, 상세 500, 넘친 수 `\+N` 표시), 비밀 값은 넣지 말라고 규정한다. IP는 신뢰 프록시 규칙을 거친 값이고, 경로에서 쿼리와 `;jsessionid` 를 뺀다. `/tmp` 로 대체하지 않으며 30일 보관이 고정이다. 변조 방지는 없다(파일 append). **샘플 앱은 쓰지 않는다**(`webapp` 0건) (`Malgn.java:1405-1470`) [확인] | 칸 규칙은 **채택**한다. 옵트인과 파일 방식은 따라 하지 않는다 |
| 오류·정보 노출 | `error.jsp` 는 상태 코드와 일반 문구만 낸다(DB·인증에 의존하지 않음). 개발 모드에서만 상세 배너를 보이고, 운영 응답이 바이트 단위로 같음을 시험으로 고정한다. 개발 모드도 비루프백 바인드는 거부한다. `ThrottledHandler` 는 로그 폭주를 막는다(같은 키는 10초에 5건, 스택은 초당 20건 상한) [확인] | 로그 폭주 방어는 **채택**한다 |
| 클라이언트 IP | `trusted_proxies` 가 기본으로 비어 있다(= 헤더 무시). 오른쪽부터 신뢰 프록시를 건너뛰고, 잘못된 항목이나 너무 넓은 범위는 기동 거부다. `getRemoteAddr()` 자체를 바꿔 옛 앱 코드도 위조된 IP를 받지 않게 한다(`ClientIpValve` 설명) [확인] | 우리와 같다(`APP_TRUSTED_PROXIES`, /7 미만 거부) |
| 서비스 거부 방어 | 서버 전체 동시 요청 상한(503 + Retry-After, "끔" 없음). 세션이 가득 차면 거부하지 않고 LRU로 밀어낸다(쿠키 없이 두드려 세션을 채우는 DoS 방지). `/data` 느린 전송을 회수한다 [확인] | 동시 요청 상한은 동결 후 검토(③) |
| **기동 보안 점검** | 운영 모드는 위반이 하나라도 있으면 **기동을 거부**한다. 점검 항목: root 실행, 비밀 파일 600/소유자/링크, `work`·`data` 700, umask 077, `lib/SHA256SUMS` 대조(허용 외 jar 거부), `LD_*`·`DYLD_*`, 위험한 JVM 인자(`-javaagent`·JMX·`-XX:OnError` 등), `-D` 허용 목록, 설치 폴더에 쓸 수 있으면 거부. 셸이 점검하고 **Java(`StartupGuard`)가 같은 것을 다시 점검**한다(zero trust) [확인] | 생각은 채택(③) |
| **폐기된 보안 키** | 안전한 값 하나로 고정해 폐기한 설정 키(`ConfigKeys.RETIRED`)가 **설정에 남아 있으면 기동·로드를 거부**한다(조용히 무시하지 않음). 숫자 한도는 무제한(0/off/음수)이 불가다(`Limits.RANGES`). 운영에서 개발 모드를 영구히 거부한다 [확인: CLAUDE.md, operations.md] | **채택**(①) |
| 관리자 보호·2단계 인증·역할 | **프레임워크에 역할·권한 모델, 2단계 인증, 관리자 IP 제한이 없다**(앱 몫) [확인: util 파일 목록·grep]. malgn-auth 에는 TOTP(±1 step, 마지막으로 성공한 step보다 새 것만 받음, 상수 시간 비교)와 민감 작업 전 5분 안 재로그인(step-up)이 있다 [하위조사] | — |
| 웹훅 서명 | **없다**(malgn-server, malgn-guard 모두) [확인: malgn-server grep / 하위조사: guard] | 선례가 없으므로 우리 설계(DESIGN 12장)를 그대로 간다 |
| 직렬화 | Java 직렬화를 쓰는 흔적은 보지 못했다(전수 확인 아님). JSON: 원본 감사 D-01(키 자리에 객체를 넣어 OOM, 공개 CVE)을 키 자리 `{`·`[` 거부와 깊이 제한으로 고쳤다 [확인: SECURITY-AUDIT.md 8절] | 우리는 깊이 32 제한, 중복 키·모르는 필드 거부로 이미 막혀 있다 |
| OAuth | 1.9.0부터 콜백 `state` 를 항상 검증한다. `oauthVerifyState` 키가 남아 있으면 기동 거부다 [확인: 1.9.0 노트] | OAuth 를 넣게 되면 채택 |
| 공급망 | 서명 태그만 배포한다. jar 해시 허용 목록은 서버 저장소 밖에 둔다. 재현 빌드로 바이트를 대조한다. 새로 추가된 줄에서 위험 패턴(exec·리버스 셸·개인 키)을 찾는다. 빌드 계정과 서명 계정을 나눈다. 로그에 비밀이 샜는지 값 없이 검사한다(malgn-server-ci) [하위조사] | 게이트에 **채택**(③) |

---

## 2. 보안 사고·수정 이력과 교훈

### 2-1. 사고·수정 목록 (근거 있는 것만)

| # | 사고·결함 | 수정 | 근거 |
|---|---|---|---|
| I-1 | `@execute` 의 **상대 경로** `../../x.jsp` 가 웹 루트 위로 올라가면 **루트에서 멈춘 채(clamp)** `/x.jsp` 를 실행했다. 절대 경로는 이미 거부하고 있었으므로 같은 규칙이 두 코드 경로에서 달랐다 | 1.12.1: `escapesRoot` 를 상대 경로에도 적용해 `outside-app` 으로 거부 | 커밋 `54adb71` diff(`Template.java:941-951`), `RELEASE-NOTES-1.12.1.md` [확인] |
| I-2 | `@execute` 가 앱 밖 JSP까지 실행할 수 있었다(허용 루트 설정 `templateAllowRoots`). 요청 파라미터가 템플릿 변수로 자동 등록되어 변수 주입이 가능했다 | 현재 앱 `.jsp` 만 허용하고, 링크를 푼 실제 경로를 검사하며, 허용 수단은 삭제(키가 남아 있으면 기동 거부). 요청 변수 자동 등록도 삭제 | 커밋 `dda26dc`, `0ec5955`, `cf244e0` [확인] |
| I-3 | **이스케이프 기본 없음.** "앱이 `p.setEscape(true)` 를 한 줄 빼먹으면 전 화면 XSS". 끝 태그 오타가 있으면 `@if(is_admin)` 의 본문이 모두에게 보였다. `fetchString` 이 문자열 안의 `@include` 로 설정 파일을 읽었다. `@execute` 쿼리에 `7&is_admin=1` 을 넣어 파라미터를 주입할 수 있었다 | 1.12.0: 이스케이프는 항상 하고 끌 수 없다. 닫히지 않은 블록은 출력하지 않는다(fail-closed). fetchString 에서 명령을 끈다. 쿼리 값은 퍼센트 인코딩한다. 스위치 키 3개는 폐기하고 남아 있으면 기동 거부 | `RELEASE-NOTES-1.12.0.md`, 커밋 `6c5b94e` [확인] |
| I-4 | 외부 HTTP가 기본으로 SSRF에 열려 있었다. 리다이렉트를 따라가면서 다른 출처로 인증 헤더를 보냈다. OpenAI 키를 평문 `http://` 로 보냈다. CORS 자격증명 헤더를 기본으로 냈다. OAuth `state` 검증이 선택이었다. 세션 모드에서 로그인 때 세션 ID를 바꾸지 않았다. 메일 헤더 CR/LF 주입이 가능했다. Zip 압축비 제한이 없었다 | 1.9.0 일괄 수정(호환 파괴). 스위치는 폐기 | `RELEASE-NOTES-1.9.0.md`, 커밋 `173f531`·`45b64c8` [확인] |
| I-5 | 서버 필터 불변식이 **클래스 이름만** 비교했다. 앱 `web.xml` 이 같은 클래스로 `limit` 을 다시 선언하면 동시 요청 상한이 100000으로 풀렸다(감사 실측). 문서는 "예약어라 쓸 수 없다"고 과장하고 있었다 | 정의 객체 동일성과 init-param 비교, 매핑 개수 검사 추가 | 감사 F-01, 커밋 `eb92a88`·`10e39fd` [확인] |
| I-6 | 개발 도구가 권한 오류가 나면 `0.0.0.0` 으로 **조용히 폴백**했다("약화 대신 거부" 원칙 위반) | 감사 F-02(수정 커밋은 확인 못 함) | 감사 F-02 [확인: 보고서] |
| I-7 | 비밀 가림 정규식이 단어 경계 `\b` 를 요구해 `dbPassword=`·`client_secret=` 을 놓쳤다 | 접미 일치로 확장 | 감사 F-08, 1.9.0 "`client_secret=` 등 가림" [확인] |
| I-8 | 순회 도구가 퍼센트 인코딩·curl 글로빙으로 이름 필터를 우회당했다 | `%` 가 든 주소는 버리고 `curl -g` 사용 | 커밋 `13a583a`, `61d6869` [확인] |
| I-9 | `make-release.sh` 가 python 을 `-I` 없이 불러 표준 모듈을 가로챌 수 있었다 | `-I` 추가 | 커밋 `81dc40a` [확인] |
| I-10 | 쿠키 없는 요청이 세션 상한을 채워 다른 사이트의 사용 중인 세션을 밀어냈다(DoS) | 다시 쓰지 않은 세션부터 밀어냄 | 커밋 `41f6b7b`, `LruSessionManager` 설명 [확인] |
| I-11 | 기본 설정에서 `getRemoteAddr()` 가 클라이언트가 보낸 X-Forwarded-For를 그대로 돌려줘 속도 제한 키·감사 IP를 위조할 수 있었다 | 신뢰 프록시 규칙을 하나로 구현하고 `getRemoteAddr()` 자체를 교체 | 커밋 `0bc8048`, `Malgn.java:1302` 주석 [확인] |
| I-12 | (원본 프레임워크) **초기화 순서** 때문에 `static final secretId` 가 설정을 읽기 전에 굳어, 공개된 기본 키로 JWT를 위조할 수 있었다(B-02, Critical) | 키 목록 파일을 Config를 거치지 않고 직접 읽고, 키가 없으면 fail-closed | `~/workspace/malgn/SECURITY-AUDIT.md` 8절, `AuthKeys.java:47-49` [확인] |
| I-13 | (원본) OpenAI 키와 AWS 키 ID가 소스·배포 JAR 10개·git 추적 설정에 들어 있었다(E-01~03, Critical) | 폐기·재발급, 추적 해제 | 같은 문서 8절 [확인]. 값은 옮기지 않음 |
| I-14 | (원본) 업로드가 거부 목록 방식이라 `.jspx`·`.phtml` 이 통과해 RCE가 가능했다(C2-01, Critical) | 실행 확장자 정규화, `allowExt` 추가, 내용 판별 | 같은 문서 8절 [확인] |
| I-15 | (원본) `DataObject.get(id)` 가 PK를 문자열로 이어 붙여 SQLi가 생겼고, 이후 `delete()` 가 전체 삭제로 번질 수 있었다(A-01) | `PK = ?` 바인딩 | 같은 문서 8절 [확인] |
| I-16 | 실행 중 SQL 탐지기의 한 규칙(`LITERAL_IN_WHERE`)이 5일 동안 7,766줄(로그의 약 80%)을 냈다. 전부 정상 DAO 상수였고 진짜 신호를 묻었다 | 기본 log에서 빼고 audit 모드 신설 | `overreach-security-2026-11-02.md` 1-1, 커밋 `b1dc97e` [확인] |

### 2-2. 교훈 상위 5개 (우리 설계가 같은 실수를 할 수 있는 곳)

**L1. 옵트인 보안은 쓰이지 않는다.**
- malgn-server 에서 CSRF·rateLimit·loginFailed·auditLog 는 모두 "불러야 동작"한다.
- 모범 샘플 앱조차 `loginFailed`·`auditLog` 를 한 번도 부르지 않는다 [확인].
- 이스케이프는 기본 꺼짐이었다가 감사를 받고서야 강제로 바뀌었다(I-3).
- **우리의 위험 지점**: DESIGN 12장의 "구현 전" 항목(로그인 시도 제한, 감사, 내려받기 보호)을 나중에 **헬퍼를 불러야 하는 함수**로 만들면 같은 길을 간다. 로그인 라우트·`admin` 쓰기·`route.Download` 의 **구조 자체**에 넣어 부르지 않을 방법이 없게 해야 한다.

**L2. 경로 규칙이 두 군데에 있으면 갈라지고, 정규화가 "멈춤(clamp)"이면 공격이 조용히 성공한다.**
- I-1: 절대 경로는 거부했지만 상대 경로는 루트에서 멈췄다.
- I-5: 필터를 이름으로만 보고 실체로는 보지 않았다.
- **Go 에서 똑같이 생기는 지점** [일반지식]:
  - `path.Clean("/" + p)` 는 `..` 를 루트에서 조용히 잘라낸다. `http.Dir` 류 코드가 이 방식이다.
  - 우리가 `route.Download`·업로드 저장·정적 서비스·`reqpath` 에서 이것을 "검사"로 쓰면 I-1과 같은 결함이 된다.
- **규칙**:
  - 경로는 **거부하지 절대 깎지 않는다**.
  - 판정은 **한 함수**로만 한다.
  - 파일 열기는 `os.Root`(Go 1.24+, 우리 go 1.27)로 루트에 가둔다.
  - 우회 형태 표(`..`·`%2e`·`\`·NUL·링크·절대 경로·`;`)를 시험으로 고정한다.

**L3. 기본값·초기화 순서·폴백이 비밀을 망가뜨린다.**
- 사례:
  - 공개된 기본 키가 초기화 순서 때문에 굳었다(I-12).
  - 소스·JAR에 키가 하드코딩되어 있었다(I-13).
  - 권한 오류가 나면 0.0.0.0 으로 조용히 폴백했다(I-6).
  - 오류 로그를 `/tmp` 로 대체했다(1.9.0에서 제거).
- malgn-server 의 답은 "키가 없거나 틀리면 기능을 끄고 기동을 거부(fail-closed), 기본 키·임시 키는 절대 없다, 폴백은 거부로"다.
- 우리 `config.Secret` 의 "알려진 기본값 거부"는 이미 같은 방향이다.
- **남은 위험**: 비밀을 환경변수로 받는 경로가 샌다(A3).

**L4. 외부 HTTP는 기본값이 곧 보안이고, "검사 후 연결"은 틈이다.**
- 1.9.0 전까지 SSRF·자격증명 유출·평문 키 전송이 모두 기본 동작이었다(I-4).
- 고친 뒤에도 malgn-server 는 DNS rebinding 을 스스로 "못 막는다"고 적는다(`Http.java:166`).
- malgn-guard 는 `net.Dialer.Control` 로 **연결 시점에** IP를 검사해 이 틈을 닫았다 [확인].
- **우리 `adapters` 클라이언트는 처음부터 다음을 갖춰야 한다**:
  - 연결 시점 검사
  - IPv4-mapped·6to4·NAT64 주소 풀기
  - 프록시 끔(환경 프록시를 쓰면 주소 검사를 건너뛴다)
  - 리다이렉트를 따라갈 때마다 다시 검사하고, 출처가 바뀌면 자격증명 제거

**L5. 노드별 메모리 통제와 소음이 큰 탐지는 안전한 척만 한다.**
- 노드별 메모리 통제의 예:
  - 로그아웃 폐기 목록·속도 제한이 JVM 메모리라 다중 노드와 재시작 뒤에는 효력이 없다(`Auth.java:30`, `Malgn.java:1117`).
  - API 토큰은 폐기할 수 없다.
- 소음이 큰 탐지의 예: sqlFilter 의 한 규칙이 로그의 80%를 차지했다(I-16).
- **우리의 경우**:
  - 서비스형은 `core_rate_limits`·`core_login_attempts` 를 DB로 공유한다(DESIGN이 이미 정함).
  - 탐지는 정밀도가 높은 것만 둔다(정적 check 가 이 역할이다).

---

## 3. 형제 프로젝트

| 저장소 | 정체 | 보안 아이디어 (근거) |
|---|---|---|
| **malgn-auth** | 사내 SSO/OIDC 로그인 서비스. TypeScript(Cloudflare Workers·Hono·Postgres), 약 106개 파일 [하위조사] | 아래 6가지 |
| **malgn-guard** | 리눅스 서버 보안 에이전트(탐지·알림만 함). Go 단일 바이너리, cgo 없음 [하위조사] | 아래 4가지 |
| **malgn-server-ci** | malgn-server 배포 파이프라인(Jenkins, 셸·Python). 서버 저장소를 믿지 않는 별도 저장소다 | 서명 태그 검증, 저장소 밖에 둔 jar 해시 허용 목록, 재현 빌드 대조, 민감 경로 변경 시 사람 승인, 새로 추가된 줄의 위험 패턴 스캔(`patterns.tsv`), 빌드와 서명 계정 분리, ECDSA 서명 후 바로 자체 검증, sudo 래퍼 최소 권한(상태 확인·롤백·적용만), Jenkins 계정이 뚫렸다고 가정한 시험, 로그 비밀 유출 검사(값 없이 위치만 보고) [하위조사]. 사고: `xtrace` 로 비밀번호 출력(`ff55b0a`), 샌드박스에서 컨트롤러 코드 실행(`2a4f9d6`) [하위조사] |
| malgn-server-ci-sample-app | 앱이 아니라 malgn-server-ci 의 옛 사본(HEAD `7a5d53a`) [하위조사] | 새 아이디어 없음 |
| malgn-go | Go 선행 시도(참고만) | Argon2id(19MiB, t=2, p=1, 파라미터 상한, 재해시 표시), 세션을 SHA-256 해시로 저장, 프로세스별 토큰 버킷(노드 수만큼 한도가 늘어난다는 주석), `Sec-Fetch-Site`/`Origin` 검사 [하위조사] |

**malgn-auth 의 보안 아이디어**
- **비밀번호 해시 형식이 스스로를 설명한다**: `pbkdf2-sha256$i=100000$salt$hash` 이고 접두사로 분기하므로 Argon2id 로 무중단 이전할 수 있다(`password.ts:1-15`) [확인]. `needsRehash`, 반복 수 상한, 모르는 접두사는 거부한다 [하위조사].
- **로그인 판정 순서가 비용 방어책이다**: WAF → IP 속도 제한 → IP 실패 집계 → 계정 조회 → 잠금 → 해시. 없는 계정에는 해시하지 않고, 250ms 응답 데드라인으로 시간을 맞춘다. **423(잠김)은 비밀번호가 맞았을 때만 준다**(계정 존재 노출 방지)(`AuthService.ts:1-40`) [확인].
- 단일 전역 게이트가 기본 거부다(라우트별 가드 금지). 관리자 속도 제한은 세션 단위다. step-up(5분). TOTP 재사용 방지 [하위조사].
- JWS는 `alg` 를 읽지 않고 `kid` 로 키를 고른다. refresh 토큰 family 를 재사용하면 family 전체를 폐기한다. PKCE는 S256만 받는다 [하위조사].
- KEK 슬롯 2개이고, 비밀 값 안에 버전이 있다(`"<ver>:<b64>"`) [하위조사].
- 감사는 서비스 하나만 쓰고, 토큰은 해시 앞 8자만 남긴다 [하위조사].

**malgn-guard 의 보안 아이디어**
- `netguard`: `BlockedIP` 가 `Unmap()` 한 뒤 공인 유니캐스트가 아니면 차단하고, `DialControl` 로 연결 시점에 검사한다 [확인].
- 웹훅 클라이언트: HTTPS만, 프록시 끔, 리다이렉트 안 따름, 5초 시간 제한 [하위조사].
- 설정에는 `*_env` 로 **환경변수 이름만** 적는다(값 직접 기재 거부). `redact`(RE2, 256KiB 상한, 퍼지·차등 시험) [하위조사].
- 릴리스: 재현 빌드, SBOM, `govulncheck` 버전 고정, `make release-check`. 서명은 없음(설계만 있음) [하위조사].
- 사고: FTP 비밀번호가 가려지지 않고 저장됐다(`453e02c`), SMTP AUTH 비밀(`f057491`) [하위조사].

---

## 4. malgngo-core 와 대조 · 적용안

판정: **있음 / 부분 / 없음**. 적용: **채택 / 변형 채택 / 채택 안 함**. 우선순위:
- ① 공개 API 동결 전에 반드시(공개 API·규칙을 바꿈)
- ② 동결 전에 설계만
- ③ 동결 후 추가 가능(호환을 깨지 않음)

| ID | 항목 | 우리 상태 (근거) | 적용안 | 우선 | 가치(4원칙) | 크기 | 새 결함 위험 |
|---|---|---|---|---|---|---|---|
| **A1** | 경로 가두기 단일 함수(거부, 멈춤 금지) | **없음**. `route.Download`·`Upload` 는 구현 전(DESIGN 6장 133행). `internal/reqpath` 는 있으나 파일 경로 용도인지 확인 못 함 | **채택**. 코어 내부 함수 하나: `os.Root` 로 열고, 상대 경로는 `filepath.IsLocal` 로 거부. 링크·`..`·절대 경로·NUL·`\`·`%` 는 거부만 하고 깎지 않는다. `route.Download` 는 "루트 + 저장 키"만 받고 임의 경로를 받지 않는다. check 에서 프로젝트의 `os.Open`·`http.ServeFile`·`http.Dir`·`path.Clean` 을 금지 | ① (Download/Upload 의 서명이 공개 API) | ①보안 ④일관성 **매우 높음** | 소 | 낮음(표준 `os.Root`) [일반지식] |
| **A2** | 폐기한 보안 설정이 남아 있으면 기동 거부 | **부분**. DSN 파라미터 허용 목록과 알 수 없는 값 거부는 있음(DESIGN 10장 340행). 알 수 없는 `APP_*` 환경변수 처리는 확인 못 함 | **채택**. `APP_` 접두 환경변수는 코어가 아는 목록 밖이면 기동 거부한다(오타·폐기 키 포함, 값은 출력하지 않음). 앞으로 보안 키를 없앨 때도 "무시"가 아니라 "거부"로 한다 | ① (규칙) | ①④ 높음 | 소 | 낮음. 배포 환경에 남은 옛 변수로 기동이 실패할 수 있으니 메시지를 분명히 한다 |
| **A3** | 비밀을 환경변수 **값**으로 받지 않는 경로 | **반대 설계**. DESIGN 12장 385행 "환경 변수로만" | **변형 채택**. `config.Secret` 이 `APP_X_FILE`(파일 경로)을 받는다. 운영 프로필에서는 파일 형식을 권장하거나 강제한다. 파일은 0600·소유자·링크 아님을 검사하고 끝 개행을 처리한다. 환경변수 값 방식은 장비형(SQLite)·개발에만 허용할지 결정한다. 근거는 malgn-server 가 실제로 거부하는 유출 경로 4가지다(`operations.md` 11절) | ① (설정 규칙·Loader 동작) | ① 중~높 | 소 | 낮음 |
| **A4** | 비밀번호 해시 형식·업그레이드 | **없음**(구현 전) | **채택**. 저장 형식을 PHC 문자열(`$argon2id$v=19$m=..,t=..,p=..$salt$hash` 또는 `$pbkdf2-sha256$i=..$..`)로 **먼저 동결**한다. `Verify` 는 (일치, 재해시 필요)를 돌려주고, 로그인 경로가 자동으로 재해시한다. 파라미터 상한(DoS)을 두고 모르는 접두사는 거부한다. 알고리즘은 표준 라이브러리만 쓴다면 `crypto/pbkdf2`(Go 1.24+) SHA-256 600k [일반지식], Argon2id 라면 `golang.org/x/crypto/argon2`(새 외부 의존 1개)인데, 이 선택은 대표 결정이 필요하다. malgn-server 샘플(형식 없음, 120k)과 malgn-auth(100k, Workers 상한)는 둘 다 반복 수가 부족하다 | ① 형식, 구현은 ③ 가능 | ①② 매우 높음 | 중 | 중(형식만 잘 정하면 낮음) |
| **A5** | 로그인 시도 제한 키 설계 | **없음**(DESIGN 12장 388행, 테이블 이름만 정함) | **채택**. 차단 키는 `clientIP\|계정(소문자)`, 지수 지연, 영구 잠금 없음. IP 단독은 실패만 세서 높은 임계. 계정 단독은 알림만(남의 계정 잠금 악용 방지)(`Malgn.java:1300-1306`). 판정 순서는 malgn-auth 를 따라 **값싼 검사 → 해시** 순이다. 없는 계정에는 해시하지 않고 **응답 데드라인**으로 시간을 맞춘다. "잠김"은 비밀번호가 맞았을 때만 알린다. 서비스형은 DB, 장비형은 메모리. 키는 해시로만 저장한다 | ② 설계(로그인 라우트 API가 동결 대상), 구현 ③ | ①② 높음 | 중 | 중(시간 균일화를 시험해야 함) |
| **A6** | 감사 기록 칸 규칙 | **없음**(DESIGN 12장 387행, 자동 기록 범위는 정해짐) | **채택**. 칸별 길이 상한과 넘친 수 표시, 제어·방향 문자 이스케이프(DB라 줄 위조는 없지만 내보내기·화면 출력에 대비), IP는 신뢰 프록시 값, 경로에서 쿼리 제거, 본문·토큰·쿠키는 저장 금지(토큰은 해시 앞 8자). 옵트인 API는 두지 않는다 | ② (`tx.Audit` 의 `AuditEntry` 구조가 공개 API) | ①④ 높음 | 중 | 낮음 |
| **A7** | SSRF 안전 외부 클라이언트 | **없음**(구현 전, 12장 382행) | **변형 채택**. malgn-server `Http` 규칙(사설·예약·묻힌 IPv4, 리다이렉트마다 재검사, 출처가 바뀌면 자격증명 제거, 스킴 http/https, 응답 상한, 전체 마감, 헤더 제어문자 제거, 로그 가림)에 malgn-guard 의 **연결 시점 `Dialer.Control` 검사**를 더한다. 환경 프록시는 끈다. 허용 목록 예외는 인스턴스 단위로 명시한다 | ② (adapters 생성자 API) | ① 매우 높음 | 중 | 낮음(표준 net) |
| **A8** | 업로드 안전 | **없음**(구현 전, 12장 383행) | **채택**. 확장자 **허용 목록만**(거부 목록 금지, I-14), 확장자별 시그니처 판정(`Form.java:800-830` 표 방식), 이중 확장자 거부, 저장명은 무작위, 웹 루트 밖. multipart는 길이 필수(411)와 상한(413). 서비스할 때 다시 판정한다(`DataAliasValve`). 바이러스 검사는 malgn-server 에도 없다 → 범위 밖으로 명시 | ② (`route.Upload` API) | ① 높음 | 중 | 중(판정표 오탐) |
| **A9** | 내려받기 응답 규칙 | **없음**(구현 전) | **채택**. `application/octet-stream` 고정(업로드 때 받은 Content-Type 금지), `nosniff`, `Content-Disposition: attachment` 와 RFC 5987 파일명 정화(CR/LF·따옴표), `Cache-Control: private, no-store`, 소유 확인 뒤에만. A1과 묶는다 | ② (A1과 함께) | ① 높음 | 소 | 낮음 |
| **A10** | 안전한 리다이렉트 | **없음**. `Raw` 는 구현 전(DESIGN 6장 133행) | **채택**. 같은 사이트의 경로만 받는다(`//host`·`\`·스킴·제어문자 거부). 외부는 고정 허용 목록(호스트만, 포트·IP·`*` 단독 금지)으로 한다(`RedirectPolicy`). 로그인 `returl` 은 경로만, 길이 상한 | ② (Raw·로그인 API) | ① 중~높 | 소 | 낮음 |
| A11 | 키 묶음·용도 묶기·약한 키 거부 | **부분**. `Keys{Current, Previous}`, 암호문에 키 ID(설계), 알려진 기본값 거부(`config.go:86`) | **채택**. 암호화·서명 키는 용도별 HKDF 파생(`crypto/hkdf`, Go 1.24+ [일반지식])으로 다른 용도의 값이 풀리지 않게 한다. 약한 키 모양(반복·등차·고유 바이트 8 이하)을 거부한다. 키 목록 중 하나라도 형식이 틀리면 전부 거부한다(`AuthKeys.java:44-46`). AEAD(GCM)만 쓰고 CBC는 금지 | ② (암호화 API 설계) | ① 중 | 소 | 낮음 |
| A12 | 세션 `auth_time`·step-up·절대 만료 | **부분**. 유휴·절대 만료, Login/Rotate, Revoke/RevokeUser 있음 | **변형 채택**. 세션에 최초 로그인 시각을 보존한다(Rotate 해도 유지). `admin` 민감 작업에 "N분 안 재인증" 정책 옵션(malgn-auth step-up). 관리자 2단계 인증은 TOTP를 표준 라이브러리 HMAC으로 구현하고, 직전 성공 step 이후만 받으며, 상수 시간 비교 | ② 설계(admin 정책 옵션), 구현 ③ | ① 중 | 중 | 중 |
| A13 | 기동 보안 점검 확장 | **부분**. 운영 프로필에서 dev 빌드 거부, 설정 검증 | **채택**. 운영 프로필은 uid 0이면 거부한다. A3 비밀 파일 권한·링크를 검사한다. 보안 약화 값은 "경고" 없이 거부한다(malgn-server 는 셸과 Java 양쪽에서 이중 점검) | ③ | ① 중 | 소 | 낮음 |
| A14 | 로그 폭주 억제·비밀 가림 | **부분**. 구조화 로그 키 이름 마스킹(12장 386행) | **변형 채택**. 같은 원인의 반복 로그는 창마다 N개만 남기고 "생략 k건"을 적는다(`ThrottledHandler`). 가림은 키 이름 접미 일치까지(I-7: `dbPassword`·`client_secret`), URL 쿼리 값과 Authorization·Cookie 헤더도 가린다(malgn-guard `redact`) | ③ | ②③ 중 | 소 | 낮음 |
| A15 | 공급망 게이트 | **없음**(govulncheck 구현 전, 12장 389행) | **채택**: `govulncheck` 버전 고정, `go mod verify`, 새로 추가된 줄의 위험 패턴(exec·`unsafe`·개인 키) 스캔, 로그 비밀 검사(값 출력 금지). **채택 안 함**: jar 해시 허용 목록(go.sum 이 대신함), 서명 태그(저장소 운영 몫, 코어 밖) | ③ | ① 중 | 소 | 낮음 |
| A16 | 동시 요청 상한(503) | **없음** [추정: DESIGN 에 언급 없음] | **변형 채택**. 서버 전체 상한과 `Retry-After`, "끔" 없음. 장비형에 특히 유효하다 | ③ | ② 낮~중 | 소 | 낮음 |
| A17 | 웹훅 서명 | **없음**(설계는 있음, 12장 384행) | malgn 계열에 선례가 없으므로 **우리 설계 유지**. 서명 비밀 교체(A11 Keys), 시각 허용 오차, 이벤트 ID 멱등 | 기존 계획 | — | — | — |
| A18 | OAuth state·리다이렉트 URI 정확 일치 | **없음**(범위 밖) | OAuth 를 넣게 되면 **채택**: state 항상 검증(끄는 설정 없음), redirect URI 정확 일치(malgn-auth) | ③ | — | — | — |

### 채택하지 않는 것 (Java 고유이거나 우리 구조가 이미 나은 것)
- JSP·`include-prelude`·Template 명령(`@execute`·`@include`)에 대한 규칙: 우리는 템플릿 엔진이 없고 `reflect`·템플릿·`plugin` import 를 금지한다(DESIGN 5장 296행).
- JVM 인자 거부 목록(`-javaagent`·JMX·`-XX:OnError`), `LD_*` 환경 거부, 서블릿 필터 불변식(I-5): Go 정적 바이너리에는 이에 해당하는 공격면이 거의 없다. 비슷한 것은 `GODEBUG`·`GOTRACEBACK` 정도다 [추정]. 동결 후 필요하면 검토한다.
- `HtmlSanitizer`(입력 HTML 허용 목록): JSON 전용 API라 필요 없다. 나중에 리치 텍스트를 받게 되면 입력을 원문으로 저장하고 출력할 때 정화하는 쪽으로 따로 설계한다.
- CSRF 토큰(`MCSRF` + HMAC): `CrossOriginProtection` 이 더 단순하고 자동이다.

---

## 5. 우선순위 요약

| 구분 | 항목 |
|---|---|
| **① 동결 전 반드시** | A1 경로 가두기 단일 함수와 Download/Upload 서명 · A2 알 수 없는·폐기된 `APP_*` 거부 · A3 비밀 `_FILE` 경로 · A4 비밀번호 해시 **저장 형식**(PHC 문자열, needsRehash) |
| **② 동결 전 설계만** | A5 로그인 시도 제한(키 설계·판정 순서·데드라인) · A6 감사 칸 규칙(`AuditEntry`) · A7 SSRF 클라이언트(연결 시점 검사) · A8 업로드 · A9 내려받기 응답 · A10 안전한 리다이렉트 · A11 키 용도 묶기 · A12 auth_time·step-up·TOTP 자리 |
| **③ 동결 후 추가** | A13 기동 점검 확장 · A14 로그 폭주·가림 확장 · A15 공급망 게이트 · A16 동시 요청 상한 · A18 OAuth |

**암호·세션 원칙**: 표준 라이브러리 `crypto/*`·`os.Root` 를 쓰고 직접 만든 봉투는 쓰지 않는다. 새 외부 의존이 될 수 있는 것은 Argon2id(`x/crypto`) 하나다. 표준 라이브러리만 쓰려면 PBKDF2-SHA256 600k를 고른다(대표 결정).

---

## 6. 우리가 이미 앞선 것 (정직하게)

1. **서버 저장 세션.** DB에는 해시만 두고 `Revoke`·`RevokeUser` 가 모든 노드에 효력이 있다. malgn-server 는 상태 없는 쿠키에 JVM 메모리 폐기 목록이고, API 토큰은 폐기할 수 없다.
2. **CSRF 자동 적용**(`CrossOriginProtection`). malgn-server 는 옵트인 토큰이다.
3. **보안 헤더가 더 엄격하다.** 우리는 `DENY`, `no-referrer`, 기본 CSP `default-src 'none'; frame-ancestors 'none'`(`server.go:131-134`). malgn-server 는 SAMEORIGIN 이고 CSP 기본 정책이 없다.
4. **SQL 안전을 정적·fail-closed 검사기와 소유권 강제(`owner-source`, Unscoped 층 제한)로 지킨다.** malgn-server 는 실행 중 정규식 탐지기(소음 80%, I-16)와 식별자 검사뿐이고 IDOR 방어가 없다.
5. **입력 해석이 엄격하다.** 중복 키·모르는 필드 거부, 깊이 32, NUL·UTF-8 검사가 있다. 원본 감사 D-01(JSON 키 OOM)이 구조적으로 생기지 않는다 [추정].
6. **JSON 전용이라 XSS 면이 거의 없다.** malgn-server 의 템플릿 사고 I-1~I-3 은 우리에게 해당하지 않는다.
7. **CORS를 열 수 없다.** malgn-server 는 1.9.0 전까지 자격증명 헤더를 기본으로 냈다.
8. **보안 기본값을 끌 수 없음이 처음부터 원칙이다**(12장). malgn-server 는 1.9.0·1.12.0에서 스위치를 폐기하는 호환 파괴를 두 번 치렀다.

## 7. malgn-server 의 약점·부채 (따라 하지 말 것)

- **옵트인 보안 API.** CSRF·rateLimit·loginFailed·auditLog 가 그렇다. 샘플조차 쓰지 않는다.
- **상태 없는 인증 쿠키와 노드 메모리 폐기, 폐기할 수 없는 API 토큰.**
- 비밀번호 해시가 프레임워크에 없고 샘플에만 있다. 형식이 없어 업그레이드할 수 없다. 프레임워크에 1회 `sha256(str,salt)` 이 공개되어 있다.
- 업로드 기본이 **거부 목록**이다(허용 목록은 선택). 내려받기가 **호출자의 임의 경로**를 받는다(루트 가두기 없음).
- 입력 단계의 XSS 필터(`Form.get`)가 데이터를 변형한다(원본 C1-07 호환 회귀).
- 실행 중 정규식 SQL 탐지(오탐 소음).
- deprecated AES-CBC 고정 IV를 남겨 두었다. 자체 토큰 봉투가 AES-CBC+HMAC이다(GCM 한 번이면 될 일).
- 절대 만료 기본 꺼짐, 리다이렉트 허용 목록의 `*.` 와일드카드.
- 거대한 단일 클래스(`Malgn.java` 4,294줄, `KeyTool.java` 2,603줄)와 수십 줄짜리 정책 주석. 규칙이 코드 주석·SETUP.md(300KB)·가이드에 흩어져 있다. 이 때문에 문서 과장(F-01 "예약어라 쓸 수 없다")이 생겼다.
- 감사 로그가 파일 append 라 변조 방지가 없고 노드별 파일이다.

## 8. 확인하지 못한 것

- 아무것도 실행하지 않았다. malgn-server 의 시험·감사가 주장하는 동작은 문서와 코드를 읽어 확인한 것이다.
- `KeyTool`·`Template`/`template2`·`OAuthClient`·`TrustedProxies`·`Zip`·`S3` 본문, `MalgnServer.java`, `bin/malgn`, `docs/malgn/SETUP.md`, 리뷰 문서 61개, 원본 `SECURITY-AUTH-DESIGN.md`·`SECURITY-KEY-DESIGN.md`·`SECURITY-PROGRESS.md` 는 읽지 않았다. 특히 원본 감사의 117건 중 Critical·High 일부만 봤다.
- 감사 F-02(dev-mail-sink 폴백)가 고쳐졌는지(수정 커밋을 찾지 못함).
- malgn-auth 의 TOTP·JWS·refresh·KEK, malgn-guard 의 webhook·redact, malgn-server-ci 의 세부: 하위 조사 보고에 기댔고 일부만 재확인했다(0절).
- malgngo-core: 알 수 없는 `APP_*` 를 이미 거부하는지(A2), `internal/reqpath` 가 파일 경로 판정에 쓰이는지(A1), 동시 요청 상한 유무(A16)를 코드로 확인하지 않았다.
- Go 표준 라이브러리의 `os.Root`·`crypto/pbkdf2`·`crypto/hkdf`·`http.CrossOriginProtection` 도입 버전은 일반 지식이다. `go.mod` 가 go 1.27 이라는 것만 확인했다.
