#!/bin/bash
# Test 2: all new frozen runs, P parallel (default 3).
cd ~/advent-work/orchid-virus
xargs -P ${P:-3} -I{} bash -c 'scripts2/ov_screen_one.sh {} || echo "FAILED {}"' < ${1:-data/runs_todo2.txt}
