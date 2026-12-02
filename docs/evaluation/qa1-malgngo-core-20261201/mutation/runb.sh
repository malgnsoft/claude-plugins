#!/bin/bash
# T8 B 라운드: A 라운드의 생존·환경오류 변이만, QA 시험을 포함한 작업 사본에서 다시 돌린다.
# 사용: runb.sh <라벨> <사본이름> <A라벨> <파일>...
S="$(cd "$(dirname "$0")/.." && pwd)"; L=$1; R=$S/$2; A=$3; shift 3
rsync -a --delete --exclude .git --exclude testdata/fuzz "$S/malgngo-core/" "$R/"
for f in "$@"; do
  dir=$R; case "$f" in
    route/internal/engine/engine.go|route/internal/engine/openapi.go) p="./route/internal/engine ./route";;
    route/internal/engine/*) p="./route/internal/engine";;
    server/server.go) p="./server ./app";;
    check/*) p="./internal/checks"; dir=$R/check;;
    *) p="./$(dirname $f)";;
  esac
  tag=$(echo "$f" | tr '/' '_'); : > $S/t8/$L-$tag.jsonl
  ids=$(python3 -I -c 'import json,sys; print(",".join(str(r["id"]) for r in map(json.loads,open(sys.argv[1])) if r["status"] in ("survived","env")))' $S/t8/$A-$tag.jsonl)
  [ -z "$ids" ] && { echo "SUMMARY $f (A 생존 없음)" >> $S/t8/$L-summary.txt; continue; }
  $S/mut/qa1mut -repo $R -file "$f" -pkgs "$p" -dir "$dir" -only "$ids" -out $S/t8/$L-$tag.jsonl > $S/t8/$L-$tag.log 2>&1
  tail -1 $S/t8/$L-$tag.log >> $S/t8/$L-summary.txt
done
echo DONE >> $S/t8/$L-summary.txt
