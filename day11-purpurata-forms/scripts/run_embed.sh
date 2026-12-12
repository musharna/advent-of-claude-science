#!/bin/bash
# jobd step 1: finish any missing downloads (resumable), then CPU embeddings + histograms.
set -euo pipefail
cd /home/mjarnold/advent-work/purpurata-forms
timeout 7200 python3 -u scripts/download.py data/manifest.csv
NT=8 OMP_NUM_THREADS=8 MKL_NUM_THREADS=8 timeout 14000 /home/mjarnold/miniconda3/envs/plantcad2/bin/python -s -u scripts/embed.py data/manifest.csv data/emb.npz
# step 2 in the same job (avoids a second queue wait): pre-registered scoring
bash scripts/run_analyze.sh
# step 3: plain-text numbers for RESULTS.md
python3 scripts/report.py data/manifest.csv results/results.json > results/report.txt
