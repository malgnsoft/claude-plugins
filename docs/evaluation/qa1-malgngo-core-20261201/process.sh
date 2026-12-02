#!/bin/bash
# T6: 실제 샘플 바이너리로 설정 거부·DB 불가·migrate up·serve·SIGTERM·포트 충돌·하위 명령·비밀값 비노출을 확인한다.
# 사용: process.sh <샘플 저장소> (go.work 가 코어를 가리켜야 한다). 자기 전용 스키마 t_qa1proc_* 하나만 만들고 지운다.
set -u
SAMPLE=${1:?샘플 저장소 경로}
WORK=$(mktemp -d); BIN="$WORK/sample"
(cd "$SAMPLE" && GOMAXPROCS=6 go build -o "$BIN" ./cmd/sample) || { echo "FAIL build"; exit 2; }
SCHEMA="t_qa1proc_$(od -An -N4 -tx1 /dev/urandom | tr -d ' \n')"
BASE="${MALGNGO_TEST_PG_DSN:-postgres://malgngo_test@localhost:5432/malgngo_test}"
psql "$BASE" -qAtc "CREATE SCHEMA $SCHEMA" || { echo "FAIL schema"; exit 2; }
trap 'psql "$BASE" -qAtc "DROP SCHEMA $SCHEMA CASCADE" >/dev/null 2>&1' EXIT
DSN="${BASE}?search_path=$SCHEMA"
PASS=0; FAILN=0
ok()  { echo "PASS  $*"; PASS=$((PASS+1)); }
bad() { echo "FAIL  $*"; FAILN=$((FAILN+1)); }
check() { if eval "$2"; then ok "$1"; else bad "$1 (rc=$RC) $(echo "$OUT" | tail -3 | cut -c1-300)"; fi; }
freeport() { python3 -I -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])'; }
run() { local t=$1; shift; local envs=(); while [ "$1" != "--" ]; do envs+=("$1"); shift; done; shift
  OUT=$(env "${envs[@]}" perl -e 'alarm shift; exec @ARGV' "$t" "$BIN" "$@" 2>&1); RC=$?; }
P=$(freeport); C=(APP_COOKIE_SECURE=false "APP_ADDR=127.0.0.1:$P" "APP_DATABASE_URL=$DSN"); SECRET="Zq9-very-secret-pw-12345"
run 10 "${C[@]}" -- frobnicate; check "알 수 없는 명령: rc=1+사용법" '[ $RC -eq 1 ] && echo "$OUT" | grep -q "사용법"'
run 10 APP_ENV=prod APP_COOKIE_SECURE=false APP_READ_TIMEOUT=0s APP_WRITE_TIMEOUT=-5s APP_MAX_BODY_BYTES=abc APP_TIMEZONE=Mars/Base "APP_DATABASE_URL=postgres://u:$SECRET@h/db" APP_TRUSTED_PROXIES=300.1.1.1 -- serve
check "설정 오류 일괄 보고" '[ $RC -eq 1 ] && for k in APP_COOKIE_SECURE APP_READ_TIMEOUT APP_WRITE_TIMEOUT APP_MAX_BODY_BYTES APP_TIMEZONE APP_TRUSTED_PROXIES; do echo "$OUT" | grep -q $k || exit 1; done'
check "설정 오류 출력에 비밀번호 없음" '! echo "$OUT" | grep -q "$SECRET"'
run 10 APP_ENV=prod "APP_DATABASE_URL=postgres://u:changeme@h/db" -- serve; check "prod 기본 시크릿 거부" '[ $RC -eq 1 ] && echo "$OUT" | grep -q "기본"'
DP=$(freeport); T0=$SECONDS; run 40 "${C[@]}" "APP_DATABASE_URL=postgres://u:$SECRET@127.0.0.1:$DP/db" -- serve; EL=$((SECONDS-T0))
check "DB 닫힌 포트: rc=1, 15초 이내(${EL}s), 비밀 없음" '[ $RC -eq 1 ] && [ $EL -le 15 ] && ! echo "$OUT" | grep -q "$SECRET"'
run 10 "${C[@]}" "APP_DATABASE_URL=postgres://u:$SECRET@h:notaport/db" -- serve; check "접속 문자열 오류에 비밀 없음" '[ $RC -eq 1 ] && ! echo "$OUT" | grep -q "$SECRET"'
run 20 "${C[@]}" -- serve; check "migrate 전 serve 거부" '[ $RC -eq 1 ] && echo "$OUT" | grep -q "기동 거부"'
run 30 "${C[@]}" -- migrate up; check "migrate up" '[ $RC -eq 0 ] && echo "$OUT" | grep -q "core 적용"'
run 30 "${C[@]}" -- migrate up; check "migrate up 멱등" '[ $RC -eq 0 ] && echo "$OUT" | grep -q "적용: \[\]"'
env "${C[@]}" "$BIN" >"$WORK/serve.log" 2>&1 & PID=$!
for i in $(seq 1 100); do curl -fs "http://127.0.0.1:$P/readyz" >/dev/null 2>&1 && break; python3 -I -c 'import time;time.sleep(0.1)'; done
RC=0; OUT=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$P/readyz"); check "readyz 200" '[ "$OUT" = 200 ]'
OUT=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$P/api/v1/me/memos"); check "보호 경로 401" '[ "$OUT" = 401 ]'
env "${C[@]}" perl -e 'alarm 15; exec @ARGV' "$BIN" >"$WORK/dup.log" 2>&1; RC=$?; OUT=$(cat "$WORK/dup.log"); check "포트 충돌: rc=1+원인" '[ $RC -eq 1 ] && echo "$OUT" | grep -q "address already in use"'
kill -TERM $PID; wait $PID; RC=$?; OUT=$(cat "$WORK/serve.log"); check "SIGTERM 정상 종료 rc=0" '[ $RC -eq 0 ] && echo "$OUT" | grep -q "shutdown complete"'
env "${C[@]}" APP_SHUTDOWN_GRACE=2s "$BIN" >"$WORK/serve2.log" 2>&1 & PID=$!
for i in $(seq 1 100); do curl -fs "http://127.0.0.1:$P/readyz" >/dev/null 2>&1 && break; python3 -I -c 'import time;time.sleep(0.1)'; done
python3 -I -c 'import socket,sys,time; s=socket.create_connection(("127.0.0.1",int(sys.argv[1]))); s.sendall(b"GET /healthz HTTP/1.1\r\nHost: x\r\nX-Slow: "); time.sleep(8)' "$P" & SLOW=$!
python3 -I -c 'import time;time.sleep(0.5)'; T0=$SECONDS; kill -TERM $PID; python3 -I -c 'import time;time.sleep(0.3)'; kill -TERM $PID; wait $PID; RC=$?
echo "INFO  이중 SIGTERM+미완성 헤더 연결: rc=$RC, 약 $((SECONDS-T0))s(유예 2s), 마지막 출력: $(tail -1 "$WORK/serve2.log" | cut -c1-80)"
kill $SLOW 2>/dev/null; wait $SLOW 2>/dev/null
OUT=$(cd "$SAMPLE" && env "${C[@]}" perl -e 'alarm shift; exec @ARGV' 180 "$BIN" check 2>&1); RC=$?; check "check 하위 명령" '[ $RC -eq 0 ]'
mkdir "$WORK/empty"; OUT=$(cd "$WORK/empty" && env "${C[@]}" "$BIN" check 2>&1); RC=$?; check "go.mod 없는 곳의 check" '[ $RC -eq 1 ] && echo "$OUT" | grep -q "go.mod"'
OUT=$(env APP_DATABASE_URL= "$BIN" openapi 2>&1); RC=$?; check "openapi 는 DB 없이 유효한 JSON" '[ $RC -eq 0 ] && echo "$OUT" | python3 -I -c "import json,sys; assert json.load(sys.stdin)[\"openapi\"].startswith(\"3.\")"'
echo "합계: PASS=$PASS FAIL=$FAILN"; [ $FAILN -eq 0 ]
