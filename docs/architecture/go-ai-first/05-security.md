# 05. 보안

전제: 리뷰 라운드마다 보안 Major가 실제로 나왔다(scan·wall·vault·access·vpn). AI 혼자 구현하면 보안 누락이 기본값이 된다. 그래서 구조(panic·테스트·DB 제약)로 막고, 슬라이스마다 security 리뷰를 둔다(GO-WF-03).

## 1. 인증 게이트·세션·브라우저 기본값
- **GO-SEC-01 [공통]** `/api/*` 앞에 전역 게이트를 하나 둔다. 공개 경로는 상수 집합으로 정하고, 그 집합이 **정확히 일치**하는지 테스트로 단언한다.
  - 강제 사례:
    - wall `TestPublicRouteWhitelistExact`: 공개 경로 4개(`auth.go:38-45`).
    - scan `PublicPaths`: 3개(`server.go:48-52`).
    - access: `chi.Walk`로 전 라우트가 게이트를 거치는지 확인(`console_test.go:204-221`).
    - vpn: 예외 0개(`server.go:88`).
- **GO-SEC-02 [공통]** 이중으로 방어한다(**규율**).
  - 핸들러 래퍼는 principal이 없으면 한 번 더 거부한다(scan `server.go:239-244`).
  - 인증 백엔드 오류는 503으로 닫는다(access `:306-326`).
- **GO-SEC-03 [공통]** 세션 토큰은 32B 랜덤이고, DB에는 sha256만 저장한다. 로그인하면 기존 세션을 삭제한다.
  - 쿠키 속성: HttpOnly·Secure·SameSite·host-only.
  - 근거: go `session.go:30-50`(서비스형 프레임워크 정본), access `session_digest.go`, wall `auth.go:252-256`.
- **GO-SEC-04 [공통]** 세션에는 idle 만료와 absolute 만료를 둘 다 건다. 값은 저장소 정책으로 정한다.
  - 근거: go 30m/12h(`config.go:36-37`), wall 30m/8h(`auth/service.go:29-30`), access 15m/8h(`auth/session.go:21-22`).
- **GO-SEC-05 [공통]** CSRF는 `http.NewCrossOriginProtection`으로 막는다(go `middleware.go:254-259`, access `server.go:90`).
  - 이 방식은 Origin이 없는 비브라우저 요청을 그대로 통과시킨다. 그래서 Bearer 경로는 별도로 인증한다.
- **GO-SEC-06 [공통]** 보안 헤더를 일괄 적용한다: CSP(인라인 스크립트는 해시로만), HSTS(https), nosniff, frame-ancestors(또는 X-Frame-Options), `/api/*`에는 no-store.
  - 근거: go `middleware.go:227-251`(서비스형 정본), scan `server.go:137-141`, wall `router.go:93-104`, vault·access·vpn에도 구현이 있다.
  - [장비] 헤더 집합을 테스트로 단언한다. **(제안)**
- **GO-SEC-07 [공통]** 기본값은 CORS 헤더를 내보내지 않는 것이다. 같은 출처만 허용한다.
  - 근거: 7곳 모두 `Access-Control-Allow-*`를 0건 발행한다(grep).
  - 강제 사례: scan `rbac_test.go:300-310`(preflight 거부 단언), vpn `tests/qa/misc_test.go:282`.
- **GO-SEC-08 [공통]** 관리자 계정은 TOTP MFA를 필수로 한다. 위험한 변경에는 step-up 재인증을 요구한다.
  - 근거: wall·vault·cloud·kc·access 5곳이 TOTP를 쓴다. 재인증 사례는 wall `HandleSensitive`, vault `fresh`.
  - 관리자 계정은 CLI로만 생성한다(kc `main.go:6`, cloud). **(제안)**
- **GO-SEC-09 [장비]** dev 인증은 빌드 태그로 분리한다. 출시 산출물의 심볼을 검사하고, 그 검사기도 자기시험한다(vpn `check-no-devauth.sh:22-30`, access `ci.sh:298-305`).

## 2. 권한·IDOR
- **GO-SEC-10 [공통]** 권한은 두 장치로 함께 강제한다.
  - 등록 panic(GO-API-01)이 **누락**을 잡는다.
  - 역할×경로 매트릭스(GO-TST-08)가 **판정 오류**를 잡는다.
  - 권한 이름은 `<자원>.<동작>` 형식으로 짓는다(wall `rbac.go:11-40`).
  - 거부 사례도 감사에 남기고, 같은 거부가 반복되면 묶어서 기록한다(vpn `server.go:173-193`).
- **GO-SEC-11 [공통]** 쓰기 관문 안에서 행위자를 다시 인가한다(vpn `service.go:307-316`). 행이 없거나 조회 오류가 나면 **거부**한다(AIF-07).
  - vpn은 이 경우 `return nil`로 통과시킨다. 이 분기는 관리자 행의 물리 삭제를 막는 트리거가 있다는 전제에서만 성립하므로 복사하지 않는다.
- **GO-SEC-12 [서비스]** org/tenant id는 principal에서만 꺼낸다(scan `service.go:1-3`). 행 소유권은 WHERE에 소유자 조건을 넣어 확인하고, 아니면 404를 낸다(kc `service.go:249`).
  - 교차 테넌트·교차 사용자 IDOR 매트릭스를 P0로 둔다(scan `idor_test.go:98,170`).
  - 공백: malgn-go에 소유권 헬퍼가 없다.
  - [장비]는 RBAC와 `HandleSelf`(wall `auth.go:85-104`)로 처리한다.

## 3. 외부 호출·시크릿
- **GO-SEC-13 [공통]** 사용자가 지정한 URL은 다음 세 단계로 막는다(cloud `webhook_net.go:55-120,228`, `webhook_ssrf_test.go`). 선례가 1곳이라 **(권고 채택)**.
  - 등록 시점에 사설 대역을 차단한다.
  - **dial 시점에 다시 검사**한다.
  - 리다이렉트를 따라가지 않는다.
- **GO-SEC-14 [공통]** 수신 웹훅은 서명을 상수 시간으로 검증한다. 검증한 뒤에도 본문을 그대로 믿지 않고 상태를 다시 조회한다(kc `midtrans.go:414-417`).
  - 외부 프로세스는 셸 없이 인자 배열로 `exec.CommandContext`를 쓰고, env를 상속하지 않는다(scan `nucleiscan/main.go:107`, vault).
- **GO-SEC-15 [공통]** 시크릿 규칙.
  - 설정 파일에는 DSN을 담은 env의 이름만 적는다. 강제: go R-SECRET.
  - DB에 저장하는 비밀은 AES-256-GCM으로 암호화하고 AAD=`tenant|table|row`로 묶는다(cloud `secretbox.go:84`).
  - 장비형은 systemd `LoadCredential`을 쓴다(vpn `.service:22`). 키 파일 권한은 0400이다(scan).
  - 평문 예외는 닫힌 목록으로만 둔다(vault).
- **GO-SEC-16 [공통]** 로그와 URL에 비밀이 없는지 테스트한다(kc `token_leak_test.go`, scan `TestAC125`). 비밀 스캔은 게이트에 넣는다(access).

## 4. 프록시 헤더
- **GO-SEC-17 [공통]** `X-Forwarded-*`와 프록시가 주입하는 인증 헤더는 신뢰 프록시에서 온 요청일 때만 읽는다.
  - 사고 사례: cloud는 직접 연결로 들어온 mTLS 헤더까지 읽어 인증 우회가 생겼다(`28ec1be`, 회귀 테스트 추가).
  - 강제: go R-HEADER.
  - [장비]는 XFF를 아예 무시한다(wall `auth.go:249`, access `server.go:288`). Host 허용 목록은 게이트 앞에서 검사하고, 목록이 비어 있으면 기동을 거부한다(wall `router.go:48`, vault `server.go:93-95`).

## 5. 감사 로그
- **GO-SEC-18 [공통]** 감사 로그는 추가만 허용한다. UPDATE는 트리거로 거부하고, PG에서는 GRANT로도 막는다(wall `0001_core_schema.sql:109-117`, vpn `0001_init.sql:278-286`, scan `0007_rls_grants.sql:100`).
  - 행위자 이름은 스냅숏으로 저장하고 FK를 걸지 않는다(wall `:90-105`).
- **GO-SEC-19 [공통]** 감사 기록은 **변경과 같은 tx**에 쓴다. 감사 기록이 실패하면 변경도 실패한다(vpn `mutate`, access `api.go:218,457`, scan).
- **GO-SEC-20 [공통]** 보존 정리는 하한보다 오래된 행만 지울 수 있는 delete guard 트리거로 한다(wall `0008_retention.sql:41-42`). 하한 자체는 CHECK로 건다(`:15`).
  - 사고 사례: wall에서 보존 기간을 연장했다가 단축하는 왕복으로 하한이 우회됐다.
  - 해시 체인은 탐지 수단이지 방지 수단이 아니다(vault). 쓸지는 선택이다.

## 6. 로그인 잠금
- **GO-SEC-21 [공통]** 계정 5회/15분과 IP 30회/15분 제한을 함께 건다(cloud `console.go:25-26`, scan `server.go:80-85`, wall `auth/service.go:32-34`).
  - 없는 계정에도 더미 해시를 돌려 타이밍을 맞춘다(cloud `:45-46`, access `limiter.go:20`).
  - 트레이드오프: 계정 잠금은 공격자가 특정 계정을 잠가 버리는 DoS가 될 수 있다. 다음 중 하나를 고른다.
    - 잠금 시간을 짧게 둔다(wall은 5분).
    - 지연을 점점 늘린다.
    - IP+계정 조합으로 키를 잡는다.
  - 서비스형의 다중 노드 공유는 GO-OPS-08에서 다룬다.
