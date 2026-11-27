# 07. 안정성·운영

## 1. 타임아웃
- **GO-OPS-01 [공통]** (규율 — 강제 후보: `&http.Server{` 필드 누락 아키텍처 테스트) `http.Server`에는 타임아웃 4종(`ReadHeaderTimeout`·`ReadTimeout`·`WriteTimeout`·`IdleTimeout`)과 헤더 상한 `MaxHeaderBytes`를 모두 설정한다.
  - 선례:
    - vpn 5/30/60/60s·64KiB(`main.go:311-312`)
    - wall 5/15/30/60s(`server.go:10-19`)
    - vault 10/30/30/60s·16KiB(`appsrv.go:358-361`)
    - access(`serve.go:623-624`)
    - scan(`main.go:99-100`)
  - [서비스] 프레임워크 공백: malgn-go는 `http.Server`를 내부에서 만들고(`app.go:224`, `server.go:39-44`) 서버 필드를 여는 `Option`이 없다(`app.go:54-71`). ReadHeader·Idle·MaxHeaderBytes만 있다. 앱은 `ReadTimeout`·`WriteTimeout`을 채울 수 없으므로 우회하지 않고 미충족으로 보고한다. 09 §3 선결 3에서 다룬다.
  - 스트리밍(SSE·대용량 다운로드) 응답은 예외다. 그 핸들러에서만 `http.ResponseController`로 쓰기 데드라인을 늘리고 사유를 주석에 적는다(제안).
  - 한계값은 값마다 정본 1곳에 둔다. 패키지별 `limits.go`가 그 자리다(kc `httpkit/limits.go`, scan `safety/limits.go`, wall `events/limits.go`).
  - 값을 바꿀 때 함께 고칠 파일은 주석에 적는다(scan `timeouts.go:16`).
- **GO-OPS-02 [공통]** (규율) 타임아웃 사이에는 `외부 호출 < 요청 데드라인 < WriteTimeout` 관계가 성립해야 한다([서비스]는 `WriteTimeout`이 없으니 `외부 호출 < 요청 데드라인(기본 30s)`까지만). 이 범위를 넘는 작업은 워커나 202 job(GO-API-13)으로 보낸다.
  - 위반 사례: kc는 LLM 호출 타임아웃이 90s인데(`limits.go:37`), go 요청 데드라인은 30s다(`middleware.go:174-182`).

## 2. 종료·장애 격리
- **GO-OPS-03 [공통]** (규율) 종료 순서는 `signal.NotifyContext` → `/readyz` 실패 → drain 15s → `Shutdown` 30s다(go `app.go:221-277`). 8곳 모두 NotifyContext를 쓴다.
  - 워커는 새 claim을 멈추고, 진행 중인 작업은 상한까지 기다린다(cloud `main.go:127-128`).
  - 202로 받은 job도 기다린다. 끝나지 못한 job은 `interrupted`로 남긴다(wall `shutdown.go:24-32`).
- **GO-OPS-04 [공통]** (규율) panic은 잡 단위와 HTTP 요청 단위에서 recover한다(kc `worker/loop.go:22,163`, scan, access).

## 3. 멱등·재시도
- **GO-OPS-05 [공통]** (강제: DB UNIQUE 제약) 생성 요청은 `idempotency_key`를 받는다.
  - 같은 키로 다른 내용이 들어오면 409를 낸다(kc `service.go:168-171`, vpn `request_id`).
  - 웹훅 이벤트는 UNIQUE 제약으로 중복을 막는다(kc `:419-427`).
- **GO-OPS-06 [공통]** (규율) 돈·권한 상태 전이는 **단일 함수**에서만 일어나게 한다(kc `applyEvent` `:392`).
  - 재시도해도 결과가 같은 불일치 입력은 지급하지 않는다. audit에 남기고 200을 낸다(kc `:445-491`).
  - 메일·푸시는 같은 Tx 안에서 outbox에 넣는다(kc).
  - 외부 반영이 실패하면 상태 컬럼에 남기고 재조정기가 다시 시도한다(vpn `service.go:4-10`).
- **GO-OPS-07 [공통]** (규율) 큐는 lease로 처리한다(scan, vault `jobs.go:306,1241,1322`).
  - lease_token으로 fencing한다.
  - lease가 만료되면 LEASE_LOST로 처리한다.
  - 결과를 알 수 없으면 UNKNOWN과 hold로 둔다.
  - 재시도에는 백오프를 둔다.

## 4. 분산 속도 제한
- **GO-OPS-08 [서비스]** (제안) 속도 제한 방식을 저장소마다 명시한다.
  - 현재 go·kc는 프로세스 로컬 토큰버킷이라, 노드가 N개면 실효 한도도 N배가 된다(go `ratelimit.go:15-18`, kc 18종 `routes.go:93-114`). 운영에 주는 영향은 미확인이다.
  - 선택지는 둘이다.
    - (a) 단일 노드로 운영한다고 선언하고 설정 검사로 고정한다.
    - (b) 로그인·결제 버킷만 PG 공유 카운터로 옮긴다.

## 5. 헬스·설정
- **GO-OPS-09 [공통]** (강제(부분): [서비스] malgn-go가 헬스 경로·앱 라우트 충돌 시 기동 실패 / [장비] 규율) 헬스는 생존과 준비를 나눈다. 선례: go `app.go:176-180`.
  - 생존: go `/livez`, scan `/healthz`.
  - 준비: `/readyz`는 DB를 확인하고, 실패하면 503을 낸다(go, scan `routes.go:59-72`).
  - admin은 루프백에서만 받는다(go `config.go:142-150`).
  - [장비] 공개 헬스 경로는 GO-SEC-01의 공개 경로 집합에 넣는다.
- **GO-OPS-10 [공통]** (강제: 기동 시 설정 검증 거부) 설정은 기동할 때 엄격히 검증하고, 오류가 있으면 기동을 중단한다(go `config.go:97-150`, kc `main.go:68-73`).
  - 의존 대상이 nil이면 그 기능 전체를 거부한다(kc `routes.go:128`).
  - 위험 기능은 무장 스위치를 기본으로 닫아 둔다(vault `jobs.go:597-618`).
  - 배포 설정은 Go 테스트로 대조한다(go·cloud `deploy_test.go`, vpn `check-env-docs.sh`).

## 6. 로그
- **GO-OPS-11 [공통]** (규율) 로그는 `slog` JSON으로 남긴다(8곳 공통).
  - 서버 로그는 stdout, CLI 로그는 stderr로 보낸다. cloud에서는 `--json` 출력이 로그와 섞인 사례가 있다(`0b9f49d`).
  - 모든 줄에 `request_id`를 넣고, 에러 봉투에도 같은 값을 쓴다(GO-API-07).
  - 비밀은 로그에 남기지 않는다(GO-SEC-16).
  - 감사 로그는 DB 테이블, 앱 로그는 stdout으로 나눈다.
  - PII 마스킹은 (제안)이다.

## 7. 배포·릴리스·백업
- **GO-OPS-12 [공통]** (규율) 배포와 릴리스 규칙.
  - [서비스] 배포 단계를 고정한다: 빌드 → 업로드 → 백업 → 마이그레이트 → 전환 → 재시작 → readyz 게이트 → 자동 롤백(kc `deploy.sh`).
    - 운영 배포에는 사람 승인 토큰이 필요하다(`deploy.sh:19`). dirty 트리는 거부한다.
    - 이미지는 distroless nonroot(cloud Dockerfile:27,32)이고, `--read-only --cap-drop=ALL`(`:8`)로 띄운다.
    - 롤백할 때는 대상 이미지가 DB 스키마 버전을 아는지 확인한다(제안). 서비스형 러너에는 DB가 더 새 버전인지 막는 검사가 없기 때문이다(GO-DB-14).
  - [장비] `-dirty` 빌드는 거부한다. SHA256SUMS는 대역 외로 전달한다(vpn). 재현 빌드는 `make repro`로 한다(wall).
  - 정식 릴리스 전에 rc를 거친다(vpn rc4.2). 프레임워크는 태그를 붙여 배포한다(09 §3 선결 1).
- **GO-OPS-13 [공통]** (제안) 백업·복구는 공백이다. 8곳 보고서에 정기 백업 주기·보존·**복구 리허설** 규칙이 없다. 근거가 있는 것은 마이그레이션 전 백업(access, kc `deploy.sh`)뿐이다.
  - 최소 요구:
    - 정기 백업과 보존 기간을 선언한다.
    - 릴리스마다 복구 시험을 1회 하고 결과 메타(GO-TST-14)를 남긴다.
    - RPO/RTO를 선언한다.
- **GO-OPS-14 [공통]** (제안) 화면 모양만 바뀐 변경은 fast 모드로 배포할 수 있다.
  - 조건: 정적 산출물만 바뀌어야 한다. Go 코드와 마이그레이션의 diff가 0인지는 게이트가 판정한다.
  - fast 모드에서도 readyz 게이트와 롤백은 그대로 유지한다.
