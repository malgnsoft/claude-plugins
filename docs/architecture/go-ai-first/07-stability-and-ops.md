# 07. 안정성·운영

## 1. 타임아웃
- **GO-OPS-01 [공통]** `http.Server`에 타임아웃 4종과 헤더 상한을 모두 설정한다. 타임아웃 4종은 `ReadHeaderTimeout`·`ReadTimeout`·`WriteTimeout`·`IdleTimeout`이고, 헤더 상한은 `MaxHeaderBytes`다.
  - 근거:
    - vpn 5/30/60/60s·64KiB(`main.go:311-312`)
    - wall 5/15/30/60s(`server.go:10-19`)
    - vault 10/30/30/60s·16KiB(`appsrv.go:358-361`)
    - access(`serve.go:623-624`)
    - scan(`main.go:99-100`)
  - 공백: malgn-go에는 ReadHeader·Idle·MaxHeaderBytes만 있다(`server.go:39-44`). 09 §3 선결 항목이다.
  - 상한 값은 값마다 정본을 1곳에 둔다. 파일은 패키지별 `limits.go`다(kc `httpkit/limits.go`, scan `safety/limits.go`, wall `events/limits.go`). 값을 바꿀 때 같이 고칠 파일을 주석에 적는다(scan `timeouts.go:16`).
  - 강제 수단은 **(제안)**이다. 아키텍처 테스트로 `&http.Server{` 리터럴에 필드가 빠졌는지 검사한다.
- **GO-OPS-02 [공통]** 타임아웃 사이에는 `외부 호출 < 요청 데드라인 < WriteTimeout` 관계가 성립해야 한다. 이 순서를 넘는 작업은 워커나 202 job(GO-API-13)으로 보낸다.
  - 위반 사례: kc는 LLM 호출이 90s(`limits.go:37`)인데 요청 데드라인은 30s(go `middleware.go:174-182`)다.
  - **규율**이다.

## 2. 종료·장애 격리
- **GO-OPS-03 [공통]** 종료 순서는 다음과 같다(go `app.go:221-277`, 8곳 모두 NotifyContext 사용).
  1. `signal.NotifyContext`로 신호를 받는다.
  2. `/readyz`를 실패로 바꾼다.
  3. drain 15s를 기다린다.
  4. `Shutdown` 30s를 실행한다.
  - 워커는 새 claim을 멈추고, 진행 중인 작업은 상한 시간까지 기다린다(cloud `main.go:127-128`).
  - 202로 받은 job도 기다리고, 끝나지 못한 것은 `interrupted`로 둔다(wall `shutdown.go:24-32`).
- **GO-OPS-04 [공통]** panic은 잡 단위와 HTTP 단위에서 recover한다(kc `worker/loop.go:22,163`, scan, access). **규율**이다.

## 3. 멱등·재시도
- **GO-OPS-05 [공통]** 생성 요청은 `idempotency_key`를 받는다. 같은 키에 다른 내용이 오면 409를 낸다(kc `service.go:168-171`, vpn `request_id`). 웹훅 이벤트는 UNIQUE 제약으로 중복을 막는다(kc `:419-427`).
- **GO-OPS-06 [공통]** 돈·권한 상태 전이는 **단일 함수**로만 한다(kc `applyEvent` `:392`).
  - 재시도해도 결과가 같은 불일치 입력은 지급하지 않고, audit에 남긴 뒤 200을 낸다(kc `:445-491`).
  - 메일·푸시는 같은 Tx에서 outbox로 보낸다(kc).
  - 외부 반영에 실패하면 상태 컬럼에 기록하고 재조정기가 다시 시도한다(vpn `service.go:4-10`).
- **GO-OPS-07 [공통]** 큐는 lease 방식으로 처리한다(scan, vault `jobs.go:306,1241,1322`).
  - lease_token으로 fencing한다.
  - lease가 만료되면 LEASE_LOST로 처리한다.
  - 결과를 모르면 UNKNOWN과 hold로 둔다.
  - 재시도에는 백오프를 둔다.

## 4. 분산 속도 제한 (00 미결 3)
- **GO-OPS-08 [서비스] (제안)** 속도 제한 방식을 저장소마다 명시한다.
  - 현재 go·kc는 프로세스 로컬 토큰버킷이라 N노드면 한도가 N배가 된다(go `ratelimit.go:15-18`, kc 18종 `routes.go:93-114`). 운영 영향은 미확인이다.
  - 선택지는 둘이다.
    - (a) 단일 노드로 선언하고 설정 검사로 고정한다.
    - (b) 로그인·결제 버킷만 PG 공유 카운터로 바꾼다.

## 5. 헬스·설정
- **GO-OPS-09 [공통]** 헬스 엔드포인트는 생존 확인과 준비 확인으로 나눈다.
  - 생존: go는 `/livez`, scan은 `/healthz`. 경로명은 저장소마다 다르다.
  - 준비: `/readyz`는 DB를 확인하고, 실패하면 503을 낸다(go, scan `routes.go:59-72`).
  - 헬스 경로가 앱 라우트와 충돌하면 기동을 실패시킨다(go `app.go:176-180`).
  - admin 엔드포인트는 루프백에서만 받는다(go `config.go:142-150`).
  - [장비] 공개 헬스 경로도 GO-SEC-01의 공개 경로 집합에 넣는다.
- **GO-OPS-10 [공통]** 설정은 기동 시 엄격하게 검증하고, 오류가 있으면 중단한다(go `config.go:97-150`, kc `main.go:68-73`).
  - 의존 대상이 nil이면 해당 기능 전체를 거부한다(kc `routes.go:128`).
  - 위험한 기능은 무장 스위치를 기본으로 닫아 둔다(vault `jobs.go:597-618`).
  - 배포 설정은 Go 테스트로 대조한다(go·cloud `deploy_test.go`, vpn `check-env-docs.sh`).

## 6. 로그
- **GO-OPS-11 [공통]** 로그는 `slog` JSON으로 남긴다(8곳 공통).
  - 서버 로그는 stdout으로, CLI 로그는 stderr로 보낸다. cloud에서는 `--json` 출력이 로그와 섞여 오염된 적이 있다(`0b9f49d`).
  - 모든 줄에 `request_id`를 붙이고, 에러 봉투에도 같은 값을 넣는다(GO-API-07).
  - 비밀은 로그에 남기지 않는다. 테스트로 확인한다(GO-SEC-16).
  - 감사 로그는 DB 테이블에, 앱 로그는 stdout에 둔다. 둘을 섞지 않는다.
  - PII 마스킹 규칙은 근거가 없으므로 **(제안)**으로 둔다.

## 7. 배포·릴리스·백업
- **GO-OPS-12 [공통]** 배포와 릴리스 규칙.
  - [서비스] 배포 스크립트의 단계를 고정한다. kc `deploy.sh` 단계(보고서 나열 기준): 빌드 → 업로드 → 백업 → 마이그레이트 → 전환 → 재시작 → readyz 게이트 → 자동 롤백.
    - 운영 VM에 배포하려면 사람 승인 토큰이 필요하다(`deploy.sh:19`). dirty 트리면 배포를 거부한다.
    - 이미지는 distroless nonroot로 만들고 `--read-only --cap-drop=ALL`로 실행한다(cloud Dockerfile:7-8).
  - [장비] `-dirty` 빌드는 거부한다. SHA256SUMS는 대역 외로 전달한다(vpn). `make repro`로 재현 빌드를 확인한다(wall).
  - 정식 릴리스 전에 rc 단계를 거친다(vpn rc4.2). 프레임워크에는 태그를 붙인다. malgn-go 태그는 현재 0건이다.
- **GO-OPS-13 [공통] 백업·복구 — 공백(근거 없음)** 8곳 보고서에 정기 백업 주기·보존 기간·**복구 리허설** 규칙이 없다. 서비스형 PG 백업과 PITR 언급도 0건이다.
  - 근거가 있는 것은 마이그레이션 전 백업뿐이다(access, kc `deploy.sh`).
  - **(제안)** 최소 요구사항:
    - 정기 백업과 보존 기간을 선언한다.
    - 릴리스마다 복구 시험을 1회 하고 결과 메타를 남긴다(GO-TST-14 형식).
    - RPO/RTO를 선언한다.
- **GO-OPS-14 (제안)** fast 모드: 화면 모양만 바뀐 변경을 빠르게 배포하는 경로다. 8개 보고서에 근거가 없다.
  - 적용 조건: 대상은 정적 산출물에 한정한다. 게이트가 Go 코드·마이그레이션 diff가 0인지 판정한다.
  - readyz 게이트와 롤백은 그대로 유지한다.
