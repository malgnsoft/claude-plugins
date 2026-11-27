# 04. API 계약·라우트·에러·검증

## 1. 라우트 등록
- **GO-API-01 [공통]** 라우트는 선언형 표 한 곳에서 등록한다. 공개 라우트는 `Public(...)`으로만 등록한다. 그 밖의 라우트는 정책 인자가 비어 있으면 **등록 시점에 panic**한다.
  - 강제: 기동 실패.
  - 인증 정책을 필수로 하는 사례: vault `Policy.Auth`(`server.go:131-150`). 이 경우 Perm이 비면 `PermSelf`가 기본값이 된다.
  - 권한을 필수로 하는 사례: wall `auth.go:62-67`, access `Guarded` `server.go:131-147`.
  - 표 형식 사례: scan `Route{Method,Path,MinRole,TokenScope,Public}`(`server.go:38-45`).
- **GO-API-02 [공통]** 라우트 등록 파일(`routes.go`) 한 곳에서 엔드포인트·핸들러·권한 정책이 함께 보여야 한다. 핸들러 안에서 역할에 따라 다시 분기하지 않는다(vpn `routes.go:9-11`). 요청 내용에 따른 권한 상승은 서비스가 판정한다.
  - 위험한 변경은 권한 확인 뒤 최근 재인증을 요구한다(wall `HandleSensitive` `auth.go:74-82`, vault step-up).
  - 엔드포인트와 구현 파일의 대응은 GO-ST-11(제안)을 따른다.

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
- **GO-API-03 [공통 — 장비형은 권고 채택]** `api/openapi.yaml`을 정본으로 손으로 쓰고, 라우트 표와 **양방향**으로 대조한다. 스펙에만 있는 라우트도, 코드에만 있는 라우트도 FAIL이다.
  - 대조 대상은 메서드·경로, 공개 여부, 권한 확장 필드(vault `x-mv-auth/permission/step-up`, scan MinRole·scope), 에러 enum, 상한이다.
  - 강제 사례: vault `openapi_test.go:13-60`, scan `openapi_test.go:102-129,246,262`, kc `routes_test.go:161`.
- **GO-API-04 [공통]** 대조 테스트에는 공허성 역테스트를 붙인다. 라우트가 0개이거나 스펙이 0개인 상태로 통과하면 FAIL이다(kc `routes_test.go:172`).
- **GO-API-05 [서비스] (제안)** 런타임 요청 검증 미들웨어(kc `httpkit/validate.go:17-64`)는 TS 생성(GO-API-14)과 함께 검토한다. kc는 생성 정본 스펙 10,172줄을 유지하는 비용을 치르고 있다.

## 3. 에러 봉투
```json
{"error":{"code":"validation_failed","message":"…","request_id":"01J…","fields":[{"field":"email","code":"invalid"}]}}
```
- **GO-API-06 [공통]** 에러 응답은 함수 하나(`writeError`)로만 낸다.
  - 도메인 에러의 `Kind`를 HTTP 상태에 매핑한다(vpn `respond.go:47-80`).
  - DB 에러는 저장 계층에서 드라이버 에러 코드나 센티널로 변환한다. 문자열 `Contains` 매핑(vpn `errors.go:81-93`)은 금지한다.
  - 500 응답은 `internal_error`만 내보낸다. 상세는 로그에만 남긴다(8곳 공통).
  - [서비스] 강제: `malgn check` R-RESPONSE. `http.Error`를 쓰면 위반이다.
- **GO-API-07 [공통] (권고 채택)** 봉투 형식은 vpn 형식을 쓴다.
  - 필드 이름을 옮겨야 하는 저장소: scan(`reason_code`·`details`), vault(`request_id`가 error 밖에 있음), access(`{ok,data}`).
  - 문자열 봉투를 쓰는 저장소: go·cloud `{"error":"..."}`, kc `CODE:detail`(M-03 우회). 문자열에는 안정적인 code가 없어 i18n이나 테스트와 기계적으로 대조할 수 없다. 09 §3 선결 과제다.
- **GO-API-08 [공통]** code 어휘의 정본은 패키지 하나에 둔다(scan `apierr` `:16-71`).
  - 강제: 스펙 enum 대조(kc `TestErrorCodesMatchSpec` `routes_test.go:219`). 프런트 i18n 키도 같은 enum과 대조한다(kc).
- **GO-API-09 [공통]** 없는 경로와 다른 조직의 id에는 똑같이 404를 낸다(scan `server.go:160-162`). 등록되지 않은 /api 경로도 JSON 404·405로 응답한다(wall `router.go:72-85`). **규율**.

## 4. 입력 검증 4단계
- **GO-API-10 [공통]** 검증은 아래 4단계로 나눈다.

| 단계 | 위치 | 내용 | 근거 |
|---|---|---|---|
| 1 디코드 | handler 진입 | JSON Content-Type(415), 크기 상한, 미지 필드·후행 토큰 거부, 쿼리 중복 키·세미콜론 거부 | wall `auth.go:263-281`, vpn `server.go:121-171` |
| 2 형식 | handler | 길이·형식·enum, `fields[]`로 반환 | cloud `console.go:24-36` |
| 3 규칙 | service | 상태 전이·소유권·한도 | kc `checkout/service.go` |
| 4 DB 제약 | 스키마 | CHECK·UNIQUE·FK·트리거 | wall `0001_core_schema.sql:107-128` |
- **GO-API-11 [공통]** 디코드는 리소스를 조회하기 **전에** 한다(scan `mutate[In]` `routes.go:27-46`).
  - 본문 상한은 라우트군별 상수로 둔다(scan 1MiB, vault 16KB, access 4KiB).
  - 상한은 `MaxBytesReader`로 건다(wall).
  - 툴체인은 go1.27.4 이상으로 고정한다. access가 쓰는 LimitReader는 GO-2026-6859 우회책이었고, 이 취약점은 1.27.4에서 수정됐다(`server.go:375-377`). 취약점 우회책에는 이처럼 사유 주석을 다는 관행만 따른다.

## 5. 낙관적 잠금·장기 작업
- **GO-API-12 [공통]** 변경 API는 ETag를 내보내고 If-Match를 요구한다. 헤더가 없으면 428, 값이 다르면 412다(wall `firewall.go:151-164`).
  - 412를 받았을 때 프런트는 최신본을 다시 받아 병합한다. 그대로 재저장하면 필드가 유실된다(wall fix 사례).
  - 이 동작에는 회귀 테스트를 둔다.
  - 선례가 1곳이라 **규율**이다.
- **GO-API-13 [공통] (제안)** 오래 걸리는 작업은 202와 job 리소스로 처리한다. 상태 머신은 정직하게 남긴다: running/succeeded/failed/rolled_back/rollback_failed/interrupted(wall `apply.go:18-31`). 선례가 1곳이다.

## 6. Nuxt 계약 동기화 (API 계약 범위만)
- **GO-API-14 [서비스] P1** 타입은 `openapi-typescript` + `openapi-fetch`로 생성하고, 생성물은 diff 게이트로 검증한다(kc `web/package.json:14,19`, `check-contract.sh`). 현재 생성 방식을 쓰는 곳은 kc 1곳이다.
- **GO-API-15 [장비]** TS 타입은 손으로 써도 된다. 다만 에러 봉투·CSRF·If-Match 계약은 API 래퍼 한 곳에 둔다(wall `ui/app/utils/api.ts:1-24`).
  - 손으로 쓴 타입은 Go 계약 시험(vpn `m2a_contract_test.go`) 또는 브라우저 e2e로 확인한다.
  - API는 같은 출처의 `/api/`만 허용한다(cloud `useApi.ts:17-19`).
