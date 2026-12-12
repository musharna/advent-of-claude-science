#!/bin/bash
# U2b jobd job: finish downloads (resumable), CPU embeddings of new photos, merge with U2 embeddings, scoring, report.
set -euo pipefail
cd /home/mjarnold/advent-work/purpurata-forms
PY=/home/mjarnold/miniconda3/envs/plantcad2/bin/python
timeout 7200 python3 -u scripts/download.py data/manifest_U2b_new.csv
NT=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 timeout 21600 $PY -s -u scripts/embed.py data/manifest_U2b_new.csv data/emb_U2b_new.npz
$PY -s scripts/merge_emb_U2b.py data/emb.npz data/emb_U2b_new.npz data/manifest_U2b.csv data/emb_U2b.npz
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 timeout 14400 $PY -s -u scripts/analyze_U2b.py data/manifest_U2b.csv data/emb_U2b.npz results/results_U2b.json
python3 scripts/report_U2b.py results/results_U2b.json results/results.json > results/report_U2b.txt
