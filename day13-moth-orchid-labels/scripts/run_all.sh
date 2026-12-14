#!/bin/bash
# Map every BioSample's chosen run (data/runlist.txt), 4 at a time.
cd /home/mjarnold/advent-work/phal-identity
xargs -P 4 -I{} bash -c 'scripts/map_run.sh {} || echo "{} FAILED"' < data/runlist.txt
echo ALLDONE $(ls counts/*.counts.tsv | wc -l)
