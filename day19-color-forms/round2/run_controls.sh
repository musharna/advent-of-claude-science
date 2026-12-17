#!/bin/bash
# Planted then null control for round 2 (score_r2.py); stops at the first failure.
cd /home/mjarnold/advent-work/color-forms-r2
for m in planted null; do
  /home/mjarnold/miniconda3/envs/plantcad2/bin/python -u score_r2.py $m > results_$m.log 2>&1 || { echo "$m FAILED rc=$?"; exit 1; }
  echo "$m DONE $(date +%H:%M)"
done
echo "CONTROLS DONE"
