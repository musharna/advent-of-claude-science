#!/bin/bash
# After the first harvest process exits, harvest each query not yet logged as complete, one process per query.
cd /home/mjarnold/advent-work/purpurata-forms
while kill -0 3255494 2>/dev/null; do sleep 30; done
while read -r q; do
  grep -qx "$q: [0-9]* records" transfer/data/harvest.log && continue
  echo "start $q" >> transfer/data/harvest.log
  python3 -u scripts/harvest.py transfer/data/flickr_raw.jsonl "$q" >> transfer/data/harvest.log 2>&1
done < transfer/queries.txt
echo "ALL DONE" >> transfer/data/harvest.log
