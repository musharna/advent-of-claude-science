#!/bin/bash
cd /home/mjarnold/advent-work/audit-2026-12-16/day01-lobelia-silhouettes
PY=/home/mjarnold/lobelia-silhouettes/.venv/bin/python
for a in "hinge Boykinii1 3" "hinge Boykinii2 3" "hinge Puberula1 3" "hinge Glandulosa1 3" "hinge Paludosa1 3" "hinge Boykinii1 1.5" "hinge Puberula1 1.5"; do
  HEAVY_RUN_MEM=4G timeout 600 heavy-run $PY audit_tests.py $a 2>&1 | tail -3
done
