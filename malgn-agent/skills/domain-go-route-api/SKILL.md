---
name: domain-go-route-api
description: malgngo-core를 쓰지 않는 기존 Go 웹 저장소의 라우트·API 계약·보안 체크리스트(GO-API-*·GO-SEC-*) — 라우트 등록, OpenAPI 대조, 에러 봉투, 입력 검증, 인증·세션·인가·시크릿·감사. Go 웹 작업이면 먼저 domain-go-new-repo(적용 대상·코어 게이트·트랙 판정)를 거치고, 기존 저장소 트랙으로 판정되면 backend-dev·architect·security가 사용한다.
---

# Go 라우트·API·보안 작업

**전제**: 같은 워크스페이스에 malgngo-core가 있을 때만 쓴다 — 먼저 Skill `domain-go-new-repo`의 적용 대상 판정·코어 가용성 게이트·트랙 판정을 거친다(코어가 없으면 그 게이트가 멈춤을 정하고, 이 스킬은 쓰지 않는다). 이 스킬은 **기존 저장소 트랙 전용**이다: malgngo-core 프로젝트면 이 스킬을 따르지 않고 `domain-go-new-repo`의 `core-track.md`를 따른다.

**원칙(AIF)**: 기능을 끼울 자리는 라우트 표 한 곳이다(AIF-02). 정책 인자 없이 등록하는 경로를 두지 않고, 비면 기동 시 panic한다(AIF-03). 인증 백엔드·재인가 조회가 불확실하면 거부한다(AIF-07).

규칙 본문·이유·선례는 knowledge에 있다. 이 체크리스트는 확인 항목 색인이다 — 걸리는 항목은 해당 문서를 Read해서 적용한다. 표시(`(강제)`·`(규율)`·`(제안)`·`(미결 N)`)와 `[공통]/[서비스]/[장비]` 태그의 뜻은 `principles.md` "표기" 절이다.

## Read 지시
- 라우트 등록·스펙·에러·검증을 만지면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/api-contract.md`
- 인증·세션·비밀번호·권한·IDOR·시크릿·프록시 헤더·감사를 만지면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/security.md`
- 표기를 모르거나 malgn-go 공백(문자열 에러 봉투 등)을 확인할 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/principles.md` "표기"·"malgn-go 현재 공백" 절. 정책 필수 등록 헬퍼가 없는 공백과 그 대안은 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/api-contract.md` GO-API-01에 있다
- 매트릭스·IDOR 테스트를 쓸 때 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/testing-gates.md`
- 쓰기 관문·Tx가 함께 바뀌면 → `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/db-migrations.md`
- 그 밖의 작업 유형(구조·운영·작업 절차)은 `${CLAUDE_PLUGIN_ROOT}/skills/domain-go-new-repo/legacy-index.md`의 "go-web knowledge 지도"를 본다(지도의 파일은 모두 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/` 폴더에 있다).

## 절차
1. 저장소 형태(서비스형/장비형)와 malgn-go 모드를 저장소 `CLAUDE.md`에서 확인한다. 태그가 다른 형태의 규칙은 적용하지 않는다.
2. **스펙 먼저**: `api/openapi.yaml`에 operation을 쓰고(GO-API-03) 라우트 표에 정책과 함께 등록한다(GO-API-01·02).
3. handler는 디코드·형식 검증까지, 규칙·소유권은 service, 불변량은 DB 제약(GO-API-10).
4. 아래 체크리스트를 돌리고, 매트릭스·대조 테스트를 갱신한다.
5. 완료 전 security 리뷰를 생략하지 않는다(GO-WF-03) — AI가 구현한 라우트는 리뷰마다 보안 Major가 실제로 나온다.
6. 체크 항목의 검사기·게이트가 저장소에 없으면 통과로 적지 않고 미실행으로 따로 보고한다(GO-WF-02).

## 체크리스트 — 라우트·계약 (`api-contract.md`)
- [ ] GO-API-01 선언형 표 한 곳에 등록, 공개는 `Public(...)`만, 정책이 비면 등록 시 panic. [서비스] malgn-go에 정책 필수 헬퍼가 없으니 앱 헬퍼 + "무가드 라우트 금지" 테스트.
- [ ] GO-API-02 `routes.go`에서 경로·핸들러·정책이 한눈에. 권한 상승 판정은 service, 위험 변경은 최근 재인증.
- [ ] GO-API-03 수기 `api/openapi.yaml` 정본 ↔ 라우트 표 **양방향** 대조(메서드·경로·공개 여부·권한 필드·에러 enum·상한).
- [ ] GO-API-04 라우트 0개·스펙 0개로 통과하면 FAIL(공허성 역테스트).
- [ ] GO-API-06 에러 응답은 `writeError` 하나로. [서비스] `http.Error` 금지(R-RESPONSE). DB 에러는 센티널로, 문자열 `Contains` 매핑 금지, 500은 `internal_error`만.
- [ ] GO-API-07 봉투 형식 `{"error":{code,message,request_id,fields}}` (미결 2). [서비스]는 `malgn.WriteError`의 프레임워크 봉투 하나만 — 구조화 봉투를 섞지 않고 code·fields 부재는 미충족으로 보고.
- [ ] GO-API-08 code 어휘 정본은 패키지 하나, 스펙 enum과 대조 테스트.
- [ ] GO-API-09 없는 경로와 타 조직 id는 똑같이 404. 미등록 /api도 JSON 404·405.
- [ ] GO-API-10 검증 4단계(디코드 → 형식 → 규칙 → DB 제약).
- [ ] GO-API-11 디코드는 리소스 조회 **전**. 본문 상한은 라우트군별 상수 + `MaxBytesReader`.
- [ ] [서비스] GO-API-14 TS 타입 생성물 diff 게이트(P1). [장비] GO-API-15 TS 수기 허용 — 봉투·CSRF·If-Match는 API 래퍼 한 곳, 같은 출처 `/api/`만.

## 체크리스트 — 보안 (`security.md`)
- [ ] GO-SEC-01 `/api/*` 앞 전역 게이트 + 공개 경로 **정확 집합** 단언 테스트.
- [ ] GO-SEC-02 핸들러 래퍼가 principal 없음을 한 번 더 거부, 인증 백엔드 오류는 503.
- [ ] GO-SEC-03 토큰 32B 랜덤·DB엔 sha256, 로그인 시 기존 세션 폐기 후 재발급(회전), 쿠키 HttpOnly·Secure·SameSite·host-only.
- [ ] GO-SEC-04 idle + absolute 만료 둘 다.
- [ ] GO-SEC-05 `http.NewCrossOriginProtection`, Bearer 경로는 별도 인증.
- [ ] GO-SEC-06 CSP·HSTS·nosniff·frame-ancestors·`/api/*` no-store 일괄 부착.
- [ ] GO-SEC-07 CORS 헤더 미발행 + 부재 단언 테스트.
- [ ] GO-SEC-08 관리자 MFA 필수, 위험 변경은 step-up.
- [ ] GO-SEC-10 등록 panic(누락) + 역할×경로 매트릭스(판정 오류), 권한명 `<자원>.<동작>`, 거부도 감사.
- [ ] GO-SEC-11 쓰기 관문 안 재인가, 행 없음·조회 오류는 거부.
- [ ] GO-SEC-12 org/tenant id는 principal에서만, 소유권은 WHERE, 비소유 행은 404. [서비스] IDOR 매트릭스(GO-TST-09). [장비] RBAC + `HandleSelf`.
- [ ] GO-SEC-14 웹훅 서명 상수시간 검증 후 상태 재조회, 외부 프로세스는 셸 없이 인자 배열·env 비상속.
- [ ] GO-SEC-15 설정엔 DSN env 이름만, DB 비밀은 AES-256-GCM(AAD `tenant|table|row`). [서비스] R-SECRET은 DSN 규칙만 잡는다.
- [ ] GO-SEC-16 로그·URL 비밀 누출 테스트, 게이트에 비밀 스캔.
- [ ] GO-SEC-17 `X-Forwarded-*`·프록시 주입 인증 헤더는 신뢰 프록시일 때만(직접 연결 헤더 위조로 인증이 우회된다). Host 허용 목록이 비면 기동 거부.
- [ ] GO-SEC-18~20 감사는 append-only(트리거·GRANT), 변경과 같은 tx, 보존은 delete guard + CHECK 하한.
- [ ] GO-SEC-21 실패 제한 계정 5회/15분·IP 30회/15분, 없는 계정도 더미 해시, 잠금 DoS 대책 선택.
- [ ] GO-SEC-22 비밀번호 해시. [서비스] `malgn.HashPassword`·`CheckPassword`만(R-PASSWORD가 bcrypt·md5·sha1 import FAIL). [장비] argon2id PHC 문자열, 저장 해시에서 읽은 비용 값에 상한.
- [ ] [장비] GO-SEC-09 dev 인증은 빌드 태그 분리 + 출시 산출물 심볼 검사(자기시험 포함).

## 채택을 선언한 경우에만 (확정 규칙 아님)
- (제안) GO-API-05 런타임 요청 검증 미들웨어 · GO-API-13 장기 작업 202 + job 리소스 · GO-API-12 변경 API ETag + If-Match(없으면 428, 다르면 412), 412 후 프런트 재조회·병합(선례 1곳 — [서비스]에 428을 기본 강제하지 않는다).
- (제안, 외부) GO-ST-10 업무 명칭 통일(경로·파일·테이블·프런트가 같은 용어) · GO-ST-11 메서드+경로 하나에 대표 구현 파일 하나 — 본문은 `${CLAUDE_PLUGIN_ROOT}/knowledge/go-web/structure.md`.
- (제안) GO-SEC-13 사용자 지정 URL 3단 차단(등록 시·dial 시 재검사·리다이렉트 불추종).
- GO-SEC-03의 세션 전체 폐기 범위, GO-SEC-06의 [장비] 헤더 집합 테스트, GO-SEC-08의 관리자 CLI 전용 생성은 각 규칙 안의 (제안) 부분이다.
