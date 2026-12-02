#!/bin/bash
# T8 B(엔진): A 생존·환경오류 변이를 보강 시험(QA1·Fuzz 시드, DB 불필요)만으로 다시 돌린다. A 생존 변이는 기존 시험을 이미 통과했다.
S="$(cd "$(dirname "$0")/.." && pwd)"; L=$1; R=$S/$2; shift 2
rsync -a --delete --exclude .git --exclude testdata/fuzz "$S/malgngo-core/" "$R/"
for spec in "$@"; do  # <A라벨>=<파일>
  A=${spec%%=*}; f=${spec#*=}; tag=$(echo "$f" | tr '/' '_'); : > $S/t8/$L-$tag.jsonl
  ids=$(python3 -I -c 'import json,sys; print(",".join(str(r["id"]) for r in map(json.loads,open(sys.argv[1])) if r["status"] in ("survived","env")))' $S/t8/$A-$tag.jsonl)
  [ -z "$ids" ] && continue
  DB=postgres://nobody@127.0.0.1:1/none
  MALGNGO_TEST_PG_DSN=$DB $S/mut/qa1mut -repo $R -file "$f" -pkgs ./route/internal/engine -run 'QA1|Fuzz' -only "$ids" -out $S/t8/$L-$tag.jsonl > $S/t8/$L-$tag.log 2>&1
  tail -1 $S/t8/$L-$tag.log >> $S/t8/$L-summary.txt
done
echo DONE >> $S/t8/$L-summary.txt
