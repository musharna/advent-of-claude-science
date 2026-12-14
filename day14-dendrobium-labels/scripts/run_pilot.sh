#!/bin/bash
# map every pilot run (4 at a time); a failed run is logged, not fatal
cd /home/mjarnold/advent-work/dend-identity
xargs -P 4 -I{} bash -c './scripts/map_run.sh {} || echo "{} FAILED"' < data/pilot_runlist.txt
echo ALLDONE $(ls counts/*.counts.tsv | wc -l)
