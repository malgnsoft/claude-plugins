# Go 스킬 코어 전용 개편 — GO-* 규칙 처분 표

- 대상: 개편 전 `malgn-agent/knowledge/go-web/` 8종의 규칙(GO-ST·DB·API·SEC·TST·OPS·WF, AIF, principles 절)과 작업 스킬 4종(`domain-go-route-api`·`schema-change`·`gates`·`ops`)·`legacy-index.md`. 원문은 커밋 `56bd678`에서 볼 수 있다.
- 대조 기준: malgngo-core `README.md`("규칙 요약"·"알려진 한계"·"시험 방법"), `docs/guide/*.md`(rules·add-table·add-endpoint·naming·auth·audit·external-calls·new-project), `docs/guide/templates/CLAUDE.md`, `docs/TESTING.md`, 코어 코드의 recover·slog 존재(`app/app.go`).
- 처분: **가** 코어가 강제·문서화 → 삭제 / **나** 코어에 없고 플러그인 고유 가치 → 코어 맥락으로 재작성해 유지 / **다** 코어와 모순(malgn-go·장비형·멀티테넌트 전제 포함) → 삭제.
- 유지 위치: `skills/domain-go-new-repo/` 의 `workflow.md`(§1 명령 찾는 순서, §2 진행·멈춤 기준, §3 작업 단위, §4 완료·판정 근거·보고, §5 리뷰 라운드, §6 역할) · `ops.md`(§1 배포 전 증거, §2 마이그레이션·롤백, §3 백업·복구, §4 그 밖의 운영 요구).
- "코어 밖 요구"는 예시 목록을 두지 않고 `workflow.md` §2 기준 하나("코어·참조 프로젝트를 고치거나 검사·시험을 약화하지 않고 가이드가 허락한 모양 안에서 만들 수 있는가")로 처리한다. 아래 표에서 "§2 기준"은 그 뜻이다.

## principles.md
| 항목 | 처분 | 이유 |
|---|---|---|
| 표기(강제/규율/제안·태그) | 다 | `[서비스]/[장비]` 태그와 malgn-go 강제 장치 전제 — 코어는 단일 베이스 |
| 채택된 기본 결정 | 다 | malgn-go·장비형 저장소 조사 기반 결정 — 코어 결정과 별개 |
| 미결 1~5 | 다 | malgn-go 러너·봉투·CI 등 malgn-go 과제 |
| malgn-go 모드 현황·현재 공백 | 다 | malgn-go 전용 |
| AIF-01 규칙은 검사기에, 메시지에 대안 | 가 | 코어 rules.md 머리말·"새 사실은 검사기·시험으로 먼저" |
| AIF-02 끼울 자리 하나 | 가 | 코어 라우트 등록·db 메서드 선택 규칙 |
| AIF-03 누락 구조적 불가 | 가 | 코어 라우트 등록 거부·check |
| AIF-04 검사기 자기시험 | 가 | 코어 검사기 차분 게이트(TESTING.md) |
| AIF-05 실행 안 한 것은 통과 아님·메타 | 나 일부 | skip 0은 코어(rules). 실행 결과 + 커밋·트리 메타는 `workflow.md` §4 판정 근거 |
| AIF-06 값마다 정본 한 곳 | 가 | 코어 config·환경 변수 규칙 |
| AIF-07 불확실하면 닫힌 쪽 | 가 | 코어 소유권 fail-closed·설정 거부 |
| AIF-08 의존 최소 | 가 | 코어 층별 import 허용 목록 |
| AIF-09 시각·순번은 DB가 정본 | 다 | 코어는 주입한 시계로 앱이 시각을 넘긴다(rules "시각") |

## structure.md (GO-ST)
| 규칙 | 처분 | 이유 |
|---|---|---|
| ST-01 디렉터리 | 다 | malgn-go 서비스형 배치 — 코어 층 구조와 다름 |
| ST-02 신뢰 경계별 바이너리 | 다 | 장비형 전제 |
| ST-03 handler→service→저장소 | 다 | 코어는 api→flow→model→sqlc |
| ST-04 package main은 cmd/ | 가 | 코어 틀·check |
| ST-05 DB 연결 소유 | 가 | 코어 층별 import 허용 목록 |
| ST-06 의존 허용 목록 | 가 | 코어 import 허용 목록 |
| ST-07 크기·복잡도 | 가 | 외부 자료 미검증 제안. 구조 기준은 코어 소관(필요하면 코어 피드백) |
| ST-08 DI 컨테이너 없음 | 가 | 코어 조립(deps) 모양 |
| ST-09 버전 고정 | 가 | 코어 틀 go.mod·VERSIONING |
| ST-10 업무 명칭 통일 | 가 | 코어 naming·glossary |
| ST-11 엔드포인트당 파일 | 가 | 코어 naming(파일 단위) |

## db-migrations.md (GO-DB)
| 규칙 | 처분 | 이유 |
|---|---|---|
| DB-01 sqlc + pgx | 가 | 코어 쿼리 허용 목록 |
| DB-02 pgx 직접 SQL 이행 | 다 | malgn-go 이행 과제 |
| DB-03 장비 database/sql | 다 | 코어는 SQLite도 sqlc |
| DB-04 키셋 커서·상한 | 가 | 코어 페이지 규칙 |
| DB-05 쓰기 관문 하나 | 가 | 코어 db 메서드 선택 규칙 |
| DB-06 malgn.Tx 시그니처 | 다 | malgn-go 전용 |
| DB-07 Tx 안 외부 호출 금지 | 가 | 코어 external-calls(flow가 DB 쓰기 뒤 호출, model은 외부 호출 없음) |
| DB-08 관문 안 순서 | 가 | 코어 Tx 규칙 |
| DB-09 테넌트 모드 | 다 | 코어는 테넌트 없음 |
| DB-10 접속 역할 검증 | 다 | 멀티테넌트 전제 |
| DB-11 SQLite 연결 | 가 | 코어가 SQLite 세션을 고정(README "세션 고정") |
| DB-12 번호 연번 | 가 | 코어 마이그레이션 순서 |
| DB-13 serve는 검증만 | 가 | 코어 README "마이그레이션 순서" |
| DB-14 러너 규칙 | 가 | 같음 |
| DB-15 동결 | 가 | 코어 이력 대조(수정·삭제 거부) |
| DB-16 운영 DDL·롤링 | 나 | `ops.md` §2 — 코어 마이그레이션 규칙 먼저 확인, §2 기준 |

## api-contract.md (GO-API)
| 규칙 | 처분 | 이유 |
|---|---|---|
| API-01 선언형 등록·panic | 가 | 코어 라우터 정책 |
| API-02 등록 파일 한눈에 | 가 | 코어 등록 모양 |
| API-03 스펙↔라우트 대조 | 가 | 코어 표준 시험의 openapi.json 일치 |
| API-04 공허성 역테스트 | 가 | 코어 표준 묶음(등록 누락 검출) |
| API-05 런타임 요청 검증 | 다 | malgn-go 서비스형 제안 |
| API-06 에러 함수 하나 | 가 | 코어 errs |
| API-07 봉투 형식 | 가 | 코어 errs 봉투 |
| API-08 code 어휘 정본 | 가 | 코어 errs 종류 |
| API-09 없는 경로·남의 id 404 | 가 | 코어 표준 시험 "남의 객체 404"·비정규 경로 404 |
| API-10 검증 4단계 | 가 | 코어 validate 닫힌 목록·등록 거부·DB 제약 |
| API-11 조회 전 디코드 | 가 | 코어 요청 디코드 |
| API-12 ETag/If-Match | 나 | 코어 가이드에 모양이 없으면 `workflow.md` §2 기준 |
| API-13 장기 작업 202 | 나 | 같음(`ops.md` §4) |
| API-14 TS 타입 생성 | 다 | 수기 openapi.yaml 전제. 계약 정본은 코어가 만드는 openapi.json, 프런트 타입 생성은 Go 스킬 범위 밖(폐기 수용) |
| API-15 장비 TS 수기 | 다 | 장비형 전제 |

## security.md (GO-SEC)
| 규칙 | 처분 | 이유 |
|---|---|---|
| SEC-01 전역 게이트·공개 경로 집합 | 가 | 코어 라우터 정책·공개 라우트 스냅샷 시험 |
| SEC-02 이중 방어 | 가 | 같음 |
| SEC-03 세션 토큰 | 가 | 코어 인증(auth.md) |
| SEC-04 세션 만료 | 가 | 같음 |
| SEC-05 CSRF | 가 | README "보안 기본값은 프로젝트가 끌 수 없다" |
| SEC-06 보안 헤더 | 가 | 같음 |
| SEC-07 CORS 미발행 | 가 | 같음 + Handler 비공개라 프로젝트가 낼 자리 없음 |
| SEC-08 관리자 MFA·step-up | 나 | 코어 가이드에 없으면 `workflow.md` §2 기준 |
| SEC-09 dev 심볼 | 가 | 코어 dev 빌드 제약·prod 거부 |
| SEC-10 권한 두 장치 | 가 | 코어 표준 시험 401 전수·남의 객체 404·소유권 |
| SEC-11 관문 안 재인가 | 가 | 코어 소유 조건 |
| SEC-12 tenant id는 principal에서 | 가 | 코어 소유 값 출처 검사 |
| SEC-13 사용자 URL 3단계 | 가 | 코어 adapters 허용 목록·연결 시점 IP 검사 |
| SEC-14 웹훅·외부 프로세스 | 가 | 코어 external-calls·층 규칙 |
| SEC-15 시크릿 | 가 | 코어 config 시크릿·_FILE |
| SEC-16 비밀 누출 시험·스캔 | 나 | `workflow.md` §4 보고 "커밋 diff 비밀 값 없음 확인", §6 security 확인. 스캔 도구 게이트는 코어 피드백 요청 후보 |
| SEC-17 프록시 헤더 | 가 | 코어 신뢰 프록시 설정 |
| SEC-18 감사 append-only | 가 | 코어 audit.md |
| SEC-19 감사 같은 tx | 가 | 같음 |
| SEC-20 보존 guard | 가 | 코어 audit.md "한계"에서 다룸(필요하면 코어 피드백) |
| SEC-21 로그인 실패 제한 | 가 | 코어 인증 속도 제한 자동 |
| SEC-22 비밀번호 해시 | 가 | 코어 인증 제공 |

## testing-gates.md (GO-TST)
| 규칙 | 처분 | 이유 |
|---|---|---|
| TST-01 실DB | 가 | 코어 TESTING 엔진 |
| TST-02 외부 경계 fake | 가 | 코어 external-calls 시험 |
| TST-03 skip 0 | 가 | 코어 rules(t.Skip 금지) |
| TST-04 일회용 DB | 가 | 코어 TESTING |
| TST-05 example.com 값 | 가 | 선례 1곳 제안. 시험 값은 코어 시험 도구 소관 |
| TST-06 시계 주입 | 가 | 코어 rules(clock 주입) |
| TST-07 골든 | 다 | 계약 고정은 코어 openapi 스냅샷. 일반 골든 규칙은 근거가 약한 제안(폐기 수용) |
| TST-08 역할×경로 매트릭스 | 가 | 코어 표준 묶음 401 전수 |
| TST-09 IDOR 매트릭스 | 가 | 코어 남의 객체 404·목록 격리 |
| TST-10 검사기 자기시험 | 가 | 코어 차분 게이트 |
| TST-11 지적 → 회귀 시험 | 나 | `workflow.md` §5 |
| TST-12 make gate | 다 | 코어는 check + go test 명령 |
| TST-13 도구 버전·게이트 잠금 | 가 | 코어 틀 "명령" 절의 Go 버전·sqlc |
| TST-14 결과 메타·판정 주체 | 나 | `workflow.md` §4 판정 근거 |
| TST-15 실기 증빙 | 나 | `ops.md` §1 |
| TST-16 커버리지 임계 없음 | 가 | 규칙이 필요 없는 부정 제안 |
| TST-17 래칫 | 다 | 기존 저장소 이행 전제 |
| TST-18 검사 예외 절차 | 다 | 코어에는 예외 절차가 없고, 검사 약화는 금지된 우회 |

## ops.md (GO-OPS)
| 규칙 | 처분 | 이유 |
|---|---|---|
| OPS-01 서버 타임아웃 | 가 | README "보안 기본값"(서버 타임아웃 무조건 적용) |
| OPS-02 타임아웃 관계 | 가 | README "기한"·adapters 시간 선언. 기한을 넘는 작업은 나(`ops.md` §4) |
| OPS-03 종료 순서 | 가 | 코어 app이 수행(코드 확인. 문서 서술은 없어 `ops.md`에 코어 사실로 적지 않음) |
| OPS-04 panic recover | 가 | 코어 app·라우트 엔진 recover(코드 확인) |
| OPS-05 생성 요청 멱등 키 | 나 | `workflow.md` §2 기준(프로젝트 결정으로 가능하면 진행) |
| OPS-06 돈·권한 전이 단일 함수·outbox | 나 | 상태 전이 모양은 코어 add-endpoint. 나머지는 §2 기준 |
| OPS-07 큐 lease | 나 | §2 기준 |
| OPS-08 속도 제한 방식 | 나 | 인증 속도 제한은 코어. 그 밖은 §2 기준 |
| OPS-09 헬스 분리 | 가 | 코어 틀 "명령" 절의 헬스 경로 |
| OPS-10 기동 시 설정 검증 | 가 | README 환경 변수 거부 규칙 |
| OPS-11 slog 로그 | 가 | 코어 app이 slog 사용(코드 확인. 문서 서술은 없어 코어 사실로 적지 않음) |
| OPS-12 배포·릴리스 | 나 | `ops.md` §1·§2(이미지·러너 세부는 malgn-go 전제라 뺌) |
| OPS-13 백업·복구 | 나 | `ops.md` §3 |
| OPS-14 fast 배포 | 다 | 특정 프로젝트 관행, 프로젝트 CLAUDE.md 몫 |

## ai-workflow.md (GO-WF)
| 규칙 | 처분 | 이유 |
|---|---|---|
| WF-01 슬라이스 | 나 | `workflow.md` §3 |
| WF-02 완료 조건 | 나 | `workflow.md` §4(코어 맥락 세 항목 + 보고 목록) |
| WF-03 리뷰 라운드 | 나 | `workflow.md` §5(투입 여부는 작업 등급 판정) |
| WF-04 지적 닫기 | 나 | 같음 |
| WF-05 판정 근거 재판정 | 나 | `workflow.md` §4 |
| WF-06 워크트리·병렬 | 나 일부 | 워크트리 위치·방법은 코어 new-project "워크트리에서 작업하기"(가). 병렬 시 공유 지점 사전 조정은 `workflow.md` §3에 한 줄 복원 |
| WF-07 CLAUDE.md 형식 | 가 | 코어 틀 CLAUDE.md |
| WF-08 구조 수치 금지 | 가 | 코어 틀("규칙을 다시 적지 않는다") |
| WF-09 모듈 문서 | 다 | 외부 자료 미검증 제안. 문서 구조는 코어 틀 |
| WF-10 새 사실은 검사로 | 가 | 코어 rules 마지막 줄 |
| 드리프트 대조 표 | 가 | 코어 check doc-paths·참조 프로젝트 guide_test·openapi 일치 시험 |

## 스킬·색인
| 대상 | 처분 | 이유 |
|---|---|---|
| `legacy-index.md` | 다 | 기존 저장소 트랙 색인. 코어를 쓰지 않는 기존 저장소에는 스킬을 적용하지 않고 그 저장소 CLAUDE.md를 따른다 |
| `domain-go-route-api`·`schema-change`·`gates`·`ops` | 가·다 | 위 GO-* 체크리스트의 색인. 고유 가치 항목은 `workflow.md`·`ops.md`로 옮김 |
