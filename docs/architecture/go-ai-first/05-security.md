# 05. 보안

리뷰 라운드마다 보안 Major가 실제로 나왔다(scan·wall·vault·access·vpn). AI가 혼자 구현하면 보안 누락이 기본값이 된다. 그래서 보안은 구조(panic·테스트·DB 제약)로 막고, 슬라이스마다 security 리뷰를 둔다(GO-WF-03).

## 1. 인증 게이트·세션·브라우저 기본값
- **GO-SEC-01 [공통]** (강제: 공개 경로 정확 집합 테스트) `/api/*` 앞에 전역 게이트를 둔다. 공개 경로는 상수 집합으로 정하고, 테스트가 그 집합이 **정확히 일치**하는지 단언한다.
  - 선례: wall `TestPublicRouteWhitelistExact`(4개, `auth.go:38-45`), scan `PublicPaths`(3개, `server.go:48-52`), access `chi.Walk`(`console_test.go:204-221`), vpn(예외 0, `server.go:88`).
- **GO-SEC-02 [공통]** (규율) 이중 방어를 둔다.
  - 핸들러 래퍼는 principal이 없으면 한 번 더 거부한다(scan `server.go:239-244`).
  - 인증 백엔드 오류는 503으로 응답하고 요청을 막는다(access `:306-326`).
- **GO-SEC-03 [공통]** (규율) 세션 토큰 규칙.
  - 토큰은 32B 랜덤으로 만들고, DB에는 sha256만 저장한다.
  - **로그인할 때는 요청 쿠키에 담긴 기존 세션을 폐기하고 새 토큰을 발급한다(회전).** 만료된 세션도 이때 함께 지운다. 선례는 go `session.go:28-52`이고, 서비스형은 프레임워크가 제공한다.
  - 사용자의 세션 전체를 폐기하는 것은 비밀번호 변경이나 MFA 재설정 때만 한다. 이 부분은 (제안)이다.
  - 쿠키 속성은 HttpOnly·Secure·SameSite·host-only로 둔다(go, wall `auth.go:252-256`).
- **GO-SEC-04 [공통]** (규율) 세션에 idle 만료와 absolute 만료를 둘 다 건다. 값은 저장소마다 정책으로 정한다.
  - 선례: go 30m/12h(`config.go:36-37`), wall 30m/8h(`auth/service.go:29-30`), access 15m/8h(`auth/session.go:21-22`).
- **GO-SEC-05 [공통]** (규율) CSRF는 `http.NewCrossOriginProtection`으로 막는다(go `middleware.go:254-259`, access `server.go:90`).
  - 이 방식은 Origin이 없는 비브라우저 요청을 통과시킨다. 그래서 Bearer 경로는 따로 인증한다.
- **GO-SEC-06 [공통]** (규율) 보안 헤더를 일괄로 붙인다.
  - 대상: CSP(인라인 스크립트는 해시만 허용), HSTS(https일 때), nosniff, frame-ancestors(또는 X-Frame-Options), `/api/*`에는 no-store.
  - 선례: go `middleware.go:227-251`(서비스형은 프레임워크가 제공), scan `server.go:137-141`, wall `router.go:93-104`, vault·access·vpn.
  - [장비]는 헤더 집합을 테스트로 단언한다. 이 부분은 (제안)이다.
- **GO-SEC-07 [공통]** (강제: CORS 부재 단언 테스트) CORS 헤더는 발행하지 않는 것이 기본값이다. 같은 출처 요청만 받는다.
  - 근거: 8곳 모두 비테스트 코드에서 `Access-Control-Allow-*`가 0건이다.
  - 선례: scan `rbac_test.go:300-310`(preflight 거부), vpn `tests/qa/misc_test.go:282`.
- **GO-SEC-08 [공통]** (규율) 관리자는 MFA를 필수로 한다. 위험한 변경에는 step-up 재인증을 요구한다.
  - 자체 로그인이면 TOTP를 쓴다. 선례: wall·vault·cloud·kc·access 5곳, 재인증은 wall `HandleSensitive`·vault `fresh`.
  - 외부 IdP에 인증을 위임하면 IdP의 MFA 강제로 대신한다. 예: acr/amr 클레임 확인. 이 조건은 미확인이다(vpn·scan은 TOTP 없음).
  - 관리자 계정은 CLI로만 생성한다(kc `main.go:6`, cloud). 이 부분은 (제안)이다.
- **GO-SEC-09 [장비]** (강제: 출시 산출물 심볼 검사) dev 인증 코드는 빌드 태그로 분리한다. 출시 산출물에서 dev 심볼을 검사하고, 그 검사기도 자기시험한다(vpn `check-no-devauth.sh:22-30`, access `ci.sh:298-305`).

## 2. 권한·IDOR
- **GO-SEC-10 [공통]** (강제(부분): 매트릭스 테스트 GO-TST-08 + 등록 panic GO-API-01 / [서비스]는 앱 등록 헬퍼를 만들기 전까지 매트릭스 테스트만) 권한은 두 장치로 함께 막는다.
  - 등록 panic은 권한 **누락**을 잡는다.
  - 역할×경로 매트릭스는 **판정 오류**를 잡는다.
  - 권한 이름은 `<자원>.<동작>` 형식으로 짓는다(wall `rbac.go:11-40`).
  - 거부도 감사에 남긴다. 같은 거부가 반복되면 묶어서 기록한다(vpn `server.go:173-193`).
- **GO-SEC-11 [공통]** (규율) 쓰기 관문 안에서 행위자를 재인가한다(vpn `service.go:307-316`). 행이 없거나 조회 오류가 나면 **거부**한다(AIF-07).
  - vpn에는 `return nil` 통과 분기가 있다. 이 분기는 물리 삭제를 막는 트리거가 있어야만 성립하므로 복사하지 않는다.
- **GO-SEC-12 [공통]** (강제(부분): [서비스] IDOR 매트릭스 테스트 GO-TST-09 / [장비] 규율) org/tenant id는 principal에서만 꺼낸다(scan `service.go:1-3`).
  - 행 소유권은 WHERE 조건으로 걸고, 소유하지 않은 행은 404로 응답한다(kc `service.go:249`).
  - 선례: scan `idor_test.go:98,170`.
  - 공백: malgn-go에 소유권 헬퍼가 없다.
  - [장비]는 RBAC와 `HandleSelf`(wall `auth.go:85-104`)로 처리한다.

## 3. 외부 호출·시크릿
- **GO-SEC-13 [공통]** (제안) 사용자가 지정한 URL은 세 단계로 막는다(cloud `webhook_net.go:55-120,228`, `webhook_ssrf_test.go`).
  - 등록할 때 사설 대역을 차단한다.
  - **dial 시점에 다시 검사**한다.
  - 리다이렉트를 따라가지 않는다.
- **GO-SEC-14 [공통]** (규율) 웹훅과 외부 프로세스 규칙.
  - 수신 웹훅은 서명을 상수시간으로 검증한다. 검증한 뒤에도 본문을 그대로 믿지 않고 상태를 다시 조회한다(kc `midtrans.go:418-421`).
  - 외부 프로세스는 셸 없이 인자 배열로 `exec.CommandContext`를 실행하고, env를 상속하지 않는다(scan `nucleiscan/main.go:107`, vault).
- **GO-SEC-15 [공통]** (강제(부분): [서비스] `malgn check` R-SECRET) 시크릿 규칙.
  - 설정에는 DSN을 담은 env의 이름만 쓴다.
  - DB에 저장하는 비밀은 AES-256-GCM으로 암호화하고, AAD는 `tenant|table|row`로 둔다(cloud `secretbox.go:84`).
  - 장비형은 systemd `LoadCredential`로 넘긴다(vpn). 키 파일 권한은 0400이다(scan).
  - 평문 예외는 닫힌 목록으로만 허용한다(vault).
  - 이 중 R-SECRET이 잡는 것은 DSN 규칙뿐이고, 나머지는 규율이다.
- **GO-SEC-16 [공통]** (강제: 비밀 누출 테스트·비밀 스캔) 로그와 URL에 비밀이 없는지 테스트한다(kc `token_leak_test.go`, scan `TestAC125`). 비밀 스캔을 게이트에 넣는다(access).

## 4. 프록시 헤더
- **GO-SEC-17 [공통]** (강제(부분): [서비스] `malgn check` R-HEADER) `X-Forwarded-*`와 프록시가 주입한 인증 헤더는 신뢰 프록시에서 온 요청일 때만 읽는다.
  - 사고: cloud는 직접 연결로 들어온 mTLS 헤더를 읽어 인증이 우회됐다(`28ec1be`, 회귀 테스트 동반).
  - [장비] XFF를 무시한다(wall `auth.go:249`, access `server.go:288`).
  - Host 허용 목록은 게이트 앞에서 검사하고, 목록이 비어 있으면 기동을 거부한다(wall `router.go:48`, vault `server.go:93-95`).

## 5. 감사 로그
- **GO-SEC-18 [공통]** (강제: DB 트리거·GRANT) 감사 로그는 추가만 허용한다. UPDATE는 트리거로 거부하고, PG에서는 GRANT로도 막는다(wall `0001_core_schema.sql:109-117`, vpn `0001_init.sql:278-286`, scan `0007_rls_grants.sql:100`).
  - 행위자 이름은 스냅숏으로 저장하고 FK를 걸지 않는다(wall).
- **GO-SEC-19 [공통]** (규율) 감사는 **변경과 같은 tx**에 기록한다. 감사 기록이 실패하면 변경도 실패한다(vpn `mutate`, access `api.go:218,457`, scan).
- **GO-SEC-20 [공통]** (강제: DB 트리거·CHECK) 보존 정리는 하한보다 오래된 행만 지우게 하는 delete guard 트리거로 한다(wall `0008_retention.sql:41-42`). 하한 자체는 CHECK로 건다(`:15`).
  - 사고: wall에서 보존 기간을 연장했다가 단축하는 왕복으로 하한이 우회됐다.
  - 해시 체인은 변조를 탐지할 뿐 막지는 못한다(vault). 쓸지는 선택이다.

## 6. 로그인 잠금·비밀번호
- **GO-SEC-21 [공통]** (규율) 실패 제한을 계정 5회/15분, IP 30회/15분으로 둔다(cloud `console.go:25-26`, scan `server.go:80-85`, wall `auth/service.go:32-34`).
  - 계정이 없어도 더미 해시를 계산해 응답 타이밍을 맞춘다(cloud `:45-46`, access `limiter.go:20`).
  - 계정 잠금은 공격자가 특정 계정을 일부러 잠그는 DoS가 될 수 있다. 다음 중 하나를 고른다.
    - 짧은 잠금(wall 5분).
    - 지연 증가.
    - IP+계정 조합 키.
  - 다중 노드에서 제한을 공유하는 방법은 GO-OPS-08을 본다.
- **GO-SEC-22 [공통]** (강제(부분): [서비스] `malgn check` R-PASSWORD / [장비] 규율) 비밀번호는 느린 해시로만 저장한다.
  - [서비스] go `malgn.HashPassword`·`CheckPassword`(argon2id, `api/password.go`)만 쓴다(cloud `console.go:163`). R-PASSWORD가 bcrypt·md5·sha1 import를 FAIL시킨다(go `gocheck.go:113-114`, TOTP용 HMAC-SHA1 제외). 그 밖의 알고리즘은 규율이다.
  - [장비] argon2id PHC 문자열(wall `auth/password.go`, vault `auth/password.go`, access `auth/password.go`, scan `auth/auth.go`). 비용 값은 19MiB/t=2(wall·scan·go)부터 64MiB/t=3(access)까지 갈린다.
  - 저장 해시에서 읽은 비용 값은 상한으로 자른다(go·vault·access). 비교는 상수시간이다.
