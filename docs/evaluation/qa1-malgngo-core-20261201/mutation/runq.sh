#!/bin/bash
# T8 Q: 파일의 모든 변이를 보강 시험(QA1·Fuzz 시드, DB 불필요)만으로 돌린다. 생존분은 기존 시험(DB)으로 다시 돌려 합집합을 낸다.
S="$(cd "$(dirname "$0")/.." && pwd)"; L=$1; R=$S/$2; shift 2
rsync -a --delete --exclude .git --exclude testdata/fuzz "$S/malgngo-core/" "$R/"
for f in "$@"; do
  tag=$(echo "$f" | tr '/' '_'); : > $S/t8/$L-$tag.jsonl
  MALGNGO_TEST_PG_DSN=postgres://nobody@127.0.0.1:1/none $S/mut/qa1mut -repo $R -file "$f" -pkgs ./route/internal/engine -run 'QA1|Fuzz' -out $S/t8/$L-$tag.jsonl > $S/t8/$L-$tag.log 2>&1
  tail -1 $S/t8/$L-$tag.log >> $S/t8/$L-summary.txt
done
echo DONE >> $S/t8/$L-summary.txt
