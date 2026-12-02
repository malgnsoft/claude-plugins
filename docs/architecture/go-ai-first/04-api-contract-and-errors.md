# 04. API 계약·라우트·에러·검증

## 1. 라우트 등록
- **GO-API-01 [공통]** (강제: 저장소가 만든 등록 헬퍼의 기동 시 panic) 라우트는 선언형 표 한 곳에 등록한다.
  - 공개 라우트는 `Public(...)`으로만 등록한다.
  - 그 밖의 라우트는 정책 인자가 비어 있으면 **등록 시점에 panic**한다.
  - 선례:
    - 인증 정책 필수: vault `Policy.Auth`(`server.go:131-150`). Perm이 비면 `PermSelf`가 기본값이다.
    - 권한 필수: wall `auth.go:62-67`, access `Guarded`(`server.go:131-147`).
    - 표 형식: scan `Route{Method,Path,MinRole,TokenScope,Public}`(`server.go:38-45`).
  - **[서비스] 공백**: malgn-go에는 정책을 필수로 받는 등록 헬퍼가 없다. 앱이 헬퍼를 직접 만들거나, kc처럼 헬퍼와 "무가드 라우트 금지" 테스트로 대신한다(`routes.go:67-70`). 09 §3 후속 후보.
- **GO-API-02 [공통]** (규율) 라우트 등록 파일(`routes.go`)에서 엔드포인트·핸들러·권한 정책을 한눈에 볼 수 있어야 한다.
  - 이 원칙은 외부 자료에서 왔다(외부 자료, 미검증). 우리 저장소 선례: vpn `routes.go:9-11`(핸들러 안에서 역할을 다시 분기하지 않음).
  - 요청 내용에 따른 권한 상승은 서비스가 판정한다.
  - 위험한 변경에는 최근 재인증을 요구한다(wall `HandleSensitive` `auth.go:74-82`, vault step-up).

```go
type Policy struct{ Perm string; StepUp bool }
func (r *Router) Handle(method, path string, p Policy, h http.HandlerFunc) {
    if p.Perm == "" {
        panic(fmt.Sprintf("[GO-API-01] %s %s: 권한 없음 — 대신: Policy{Perm:\"<자원>.<동작>\"} 또는 r.Public()", method, path))
    }
    r.table = append(r.table, Entry{method, path, p})   // 대조 테스트(GO-API-03)의 입력
    r.mux.Handle(method+" "+path, r.gate(p, h))
}
```

## 2. 계약
- **GO-API-03 [공통]** (강제: 스펙↔라우트 대조 테스트) `contract/openapi.yaml`(GO-ST-01)을 손으로 쓰고, 이를 정본으로 삼는다. 이 스펙과 라우트 표를 **양방향**으로 대조한다.
  - 대조 대상: 메서드·경로, 공개 여부, 권한 확장 필드, 에러 enum, 상한.
  - 선례: vault `openapi_test.go:13-60`(장비형), scan `openapi_test.go:102-129,246,262`, kc `routes_test.go:161`.
- **GO-API-04 [공통]** (강제: 공허성 역테스트) 라우트 0개나 스펙 0개 상태로 대조 테스트가 통과하면 FAIL로 처리한다(kc `routes_test.go:172`).
- **GO-API-05 [서비스]** (제안) 런타임 요청 검증 미들웨어(kc `httpkit/validate.go:17-64`)는 GO-API-14와 함께 검토한다. kc는 스펙 10,172줄을 유지하는 비용을 치르고 있다.

## 3. 에러 봉투
```json
{"error":{"code":"validation_failed","message":"…","request_id":"01J…","fields":[{"field":"email","code":"invalid"}]}}
```
- **GO-API-06 [공통]** (강제(부분): [서비스] `malgn check` R-RESPONSE — `http.Error` 금지) 에러 응답은 함수 하나(`writeError`)로만 낸다.
  - 도메인 에러의 `Kind`를 HTTP 상태로 매핑한다(vpn `respond.go:47-80`).
  - DB 에러는 저장 계층에서 드라이버 코드나 센티널로 바꾼다. 문자열 `Contains` 매핑은 쓰지 않는다(vpn `errors.go:81-93`).
  - 500은 `internal_error`만 응답하고, 상세는 로그에만 남긴다(8곳 공통).
  - 함수 하나로만 응답하는지와 매핑 규칙은 규율이다.
- **GO-API-07 [공통]** (규율, 미결 2) 봉투는 vpn 형식을 쓴다. [서비스]는 아래 예외를 따른다.
  - 필드 이름을 바꿔야 하는 곳: scan(`reason_code`·`details`), vault(`request_id`가 error 밖에 있음), access(`{ok,data}`).
  - 문자열 봉투를 쓰는 곳: go·cloud `{"error":"..."}`, kc `CODE:detail`. 문자열에는 안정된 code가 없어서 i18n·테스트와 기계적으로 대조할 수 없다. 09 §3 선결 2.
  - [서비스] 예외 — 프레임워크 봉투 하나만 쓴다. 에러는 `malgn.WriteError`·`malgn.NewHTTPError`로만 낸다. 프레임워크가 404·503·504·500을 `{"error":"..."}`로 직접 내므로(`respond.go:36-60`) 앱이 구조화 봉투를 따로 내면 한 API에 두 형식이 섞인다. code·fields·봉투 안 request_id와 GO-API-08 대조는 선결 2 전까지 미충족으로 보고한다.
- **GO-API-08 [공통]** (강제: 에러 code↔스펙 enum 대조 테스트) code 어휘의 정본은 패키지 하나에 둔다(scan `apierr` `:16-71`).
  - 선례: kc `TestErrorCodesMatchSpec`(`routes_test.go:219`). kc는 프런트 i18n 키도 같은 enum과 대조한다.
- **GO-API-09 [공통]** (규율) 존재하지 않는 경로와 다른 조직의 id에는 똑같이 404를 낸다(scan `server.go:160-162`). 등록되지 않은 /api 경로도 JSON 404·405로 응답한다(wall `router.go:72-85`).

## 4. 입력 검증 4단계
- **GO-API-10 [공통]** (규율) 검증은 아래 4단계로 나눈다.

| 단계 | 위치 | 내용 | 근거 |
|---|---|---|---|
| 1 디코드 | handler 진입 | JSON Content-Type(415), 크기 상한, 미지 필드·후행 토큰 거부, 쿼리 중복 키·세미콜론 거부 | wall `auth.go:263-281`, vpn `server.go:121-171` |
| 2 형식 | handler | 길이·형식·enum 검사, 위반은 `fields[]`로 반환 | cloud `console.go:24-36` |
| 3 규칙 | service | 상태 전이·소유권·한도 | kc `checkout/service.go` |
| 4 DB 제약 | 스키마 | CHECK·UNIQUE·FK·트리거 | wall `0001_core_schema.sql:107-128` |
- **GO-API-11 [공통]** (규율) 디코드는 리소스를 조회하기 **전에** 한다(scan `mutate[In]` `routes.go:27-46`).
  - 본문 상한은 라우트군별 상수로 둔다(scan 1MiB, vault 16KB, access 4KiB). 상한 적용에는 `MaxBytesReader`를 쓴다(wall).
  - 취약점을 피하려고 우회 코드를 쓸 때는 사유와 수정 버전을 주석에 남긴다. 툴체인은 go1.27.4 이상으로 고정한다. access는 GO-2026-6859를 피하려고 LimitReader를 쓰고 사유를 주석에 남겼는데(`server.go:375-377`), 이 취약점은 go1.27.4에서 수정됐다.

## 5. 낙관적 잠금·장기 작업
- **GO-API-12 [공통]** (제안) 변경 API는 ETag를 내보내고 If-Match를 요구한다(wall `firewall.go:151-164`). 선례 1곳이고 malgn-go 지원이 없다 — 채택을 선언한 저장소만 건다. [서비스]에 428을 기본으로 강제하지 않는다.
  - If-Match가 없으면 428, 값이 다르면 412다.
  - 412를 받은 프런트는 최신본을 다시 받아 병합한다. 그대로 다시 저장하면 필드가 유실된다(wall fix 사례).
  - 이 흐름에는 회귀 테스트를 둔다.
- **GO-API-13 [공통]** (제안) 장기 작업은 202와 job 리소스로 처리한다.
  - job 상태: running/succeeded/failed/rolled_back/rollback_failed/interrupted(wall `apply.go:18-31`).

## 6. Nuxt 계약 동기화 (API 계약 범위만)
- **GO-API-14 [서비스]** (강제: 생성물 diff 게이트, P1) `openapi-typescript` + `openapi-fetch`로 TS 타입을 생성하고, 생성물은 diff로 검증한다(kc `web/package.json:14,19`, `check-contract.sh`).
- **GO-API-15 [장비]** (규율) TS 타입은 손으로 써도 된다.
  - 에러 봉투·CSRF·If-Match 계약은 API 래퍼 한 곳에 둔다(wall `ui/app/utils/api.ts:1-24`).
  - 수기 타입이 실제와 맞는지는 Go 계약 시험(vpn `m2a_contract_test.go`)이나 브라우저 e2e로 확인한다.
  - API 호출은 같은 출처 `/api/`만 허용한다(cloud `useApi.ts:17-19`).
