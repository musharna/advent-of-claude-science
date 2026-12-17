#!/bin/bash
# One harvest.py process per query (each has its own 1 h guard); skips queries already logged complete.
cd /home/mjarnold/advent-work/color-forms-r2
while read -r q; do
  grep -qx "$q: [0-9]* records" data/harvest.log 2>/dev/null && continue
  echo "start $q" >> data/harvest.log
  python3 -u /home/mjarnold/advent-work/purpurata-forms/scripts/harvest.py data/flickr_raw.jsonl "$q" >> data/harvest.log 2>&1
done < queries.txt
echo "ALL DONE" >> data/harvest.log
