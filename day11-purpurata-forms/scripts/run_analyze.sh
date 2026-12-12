#!/bin/bash
# jobd step 2: pre-registered scoring.
set -euo pipefail
cd /home/mjarnold/advent-work/purpurata-forms
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 timeout 7200 /home/mjarnold/miniconda3/envs/plantcad2/bin/python -s -u scripts/analyze.py data/manifest.csv data/emb.npz results/results.json
