#!/bin/bash
cd /home/mjarnold/advent-work/audit-2026-12-16/day01-lobelia-silhouettes
PY=/home/mjarnold/lobelia-silhouettes/.venv/bin/python
for a in "wrong Boykinii1 Boykinii2" "wrong Boykinii2 Boykinii1" "wrong Puberula1 Boykinii2" "wrong Boykinii2 Puberula1" "wrong Boykinii1 Spicata1" "wrong Glandulosa1 Elongata1" "hinge Boykinii2 1.5"; do
  HEAVY_RUN_MEM=4G timeout 600 heavy-run $PY audit_tests.py $a 2>&1 | tail -3
done
