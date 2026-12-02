#!/bin/bash
# T8 C: Q 라운드의 생존 변이를 현재 HEAD 의 기존 시험(DB)으로 다시 돌린다.
S="$(cd "$(dirname "$0")/.." && pwd)"; R=$S/mC1
mkdir -p $R; (cd "$S/malgngo-core" && git archive HEAD) | tar -x -C $R
: > $S/t8/c1-summary.txt
until grep -q DONE $S/t8/q1-summary.txt; do sleep 5; done
for f in route/internal/engine/engine.go route/internal/engine/openapi.go; do
  tag=$(echo "$f" | tr '/' '_'); : > $S/t8/c1-$tag.jsonl
  ids=$(python3 -I -c 'import json,sys; print(",".join(str(r["id"]) for r in map(json.loads,open(sys.argv[1])) if r["status"] in ("survived","env")))' $S/t8/q1-$tag.jsonl)
  [ -z "$ids" ] && continue
  $S/mut/qa1mut -repo $R -file "$f" -pkgs "./route/internal/engine ./route" -only "$ids" -out $S/t8/c1-$tag.jsonl > $S/t8/c1-$tag.log 2>&1
  tail -1 $S/t8/c1-$tag.log >> $S/t8/c1-summary.txt
done
echo DONE >> $S/t8/c1-summary.txt
