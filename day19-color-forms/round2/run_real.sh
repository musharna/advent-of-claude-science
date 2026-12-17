#!/bin/bash
cd /home/mjarnold/advent-work/color-forms-r2
/home/mjarnold/miniconda3/envs/plantcad2/bin/python -u score_r2.py real > results_real.log 2>&1 && echo "REAL DONE $(date +%H:%M)" || echo "REAL FAILED rc=$?"
