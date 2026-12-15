#!/bin/bash
# Process all frozen runs, 4 in parallel.
cd ~/advent-work/orchid-virus
xargs -P 3 -I{} bash -c 'scripts/run_one.sh {} || echo "FAILED {}"' < data/runs_todo.txt
