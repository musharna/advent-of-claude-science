#!/bin/bash
# Embed the round-2 photo list in 3 chunks (embed_gpu.py has a 4 h guard and saves only at the end).
cd /home/mjarnold/advent-work/color-forms-r2
for j in 0 1 2; do
  [ -f data/emb_r2_$j.npz ] && continue
  DEV=cpu NT=8 /home/mjarnold/miniconda3/envs/plantcad2/bin/python -s /home/mjarnold/advent-work/purpurata-forms/transfer/embed_gpu.py data/manifest_embed_$j.csv data/emb_r2_$j.npz || { echo "CHUNK $j FAILED"; exit 1; }
  echo "CHUNK $j DONE $(date +%H:%M)"
done
echo "ALL CHUNKS DONE"
