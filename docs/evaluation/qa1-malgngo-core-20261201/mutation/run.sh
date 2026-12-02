#!/bin/bash
# T8 실행기. 사용: run.sh <라벨> <사본이름> <base|work> <파일>...
#   base: 현재 HEAD 의 기존 시험만(git archive HEAD), work: QA 시험을 포함한 작업 사본
S="$(cd "$(dirname "$0")/.." && pwd)"; L=$1; R=$S/$2; SRC=$3; shift 3
if [ "$SRC" = base ]; then mkdir -p "$R"; (cd "$S/malgngo-core" && git archive HEAD) | tar -x -C "$R"
else rsync -a --delete --exclude .git --exclude testdata/fuzz "$S/malgngo-core/" "$R/"; fi
for f in "$@"; do
  dir=$R; case "$f" in
    route/internal/engine/engine.go|route/internal/engine/openapi.go) p="./route/internal/engine ./route";;
    route/internal/engine/*) p="./route/internal/engine";;
    server/server.go) p="./server ./app";;
    check/*) p="./internal/checks"; dir=$R/check;;
    *) p="./$(dirname $f)";;
  esac
  tag=$(echo "$f" | tr '/' '_'); : > $S/t8/$L-$tag.jsonl
  $S/mut/qa1mut -repo $R -file "$f" -pkgs "$p" -dir "$dir" -out $S/t8/$L-$tag.jsonl > $S/t8/$L-$tag.log 2>&1
  tail -1 $S/t8/$L-$tag.log >> $S/t8/$L-summary.txt
done
echo DONE >> $S/t8/$L-summary.txt
