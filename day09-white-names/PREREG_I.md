# PREREG I: does a trained adapter fix the axes that hurt? (written 2026-12-08, before any training)

Fix = one shared linear adapter on BioCLIP 2 image embeddings, x' = normalize(x + xA), A 768×768 initialized at 0,
scored against the unchanged name embeddings (`text_d.npy`, all 1,431 species). Trained by cross-entropy on
100·x'·T, loss = mean over atypical photos + mean over normal photos; AdamW, lr 1e-3, weight decay 0.1, 300
full-batch steps, seed 20261210. Settings fixed now; none is tuned.

## Data (already embedded and labeled)
Atypical photos of white, dead, female, tracks, eggs and bones (as PREREG H); every unique normal photo, excluding any
atypical photo.

## Main test: held-out species
Every species (atypical or normal) goes to one of 5 folds at random (seed 20261210). For each fold, train on the other
folds' photos, dropping any photo by an observer who has a photo in the held-out fold; score the held-out fold.
- Fix, per axis: gain = top-1 on atypical photos with adapter − without, per species, pooled mean over species; 95% CI
  by paired bootstrap over photos within species (2,000 draws). FIXES: gain ≥ 0.10 and CI lower > 0. NO HELP: CI
  upper < 0.05. UNCLEAR: otherwise.
- Harm, held-out normals pooled: drop = top-1 without − with; bootstrap over photos. SAFE: CI upper < 0.02. HARMS:
  drop ≥ 0.02 and CI lower > 0. UNCLEAR: otherwise.

## Controls (run first; failing any = harness broken, no verdicts)
1. Capacity: trained and scored on all photos (in sample), gain ≥ 0.30 on every axis.
2. Shuffled: atypical photos' species labels permuted within axis (a derangement of species) in training; held-out
   pooled gain over all axes ≤ 0.05.
3. No-adapter top-1 on the normals ≥ 0.60.

Reported, not judged: share of the gap recovered; held-out observers of the same species (observers split 50/50,
train on one half's photos of all species, score the other half); what fixed photos had been called; which species
took the normals that were lost.

## Amendment (12-08, after control 1 failed, before any held-out fix or harm score)
Control 1 asked for an in-sample gain ≥ 0.30, which cannot be met where top-1 before is above 0.70: female photos
start at 0.83, so 0.17 is the most possible, and the adapter reached 0.17 (white: 0.31 of a possible ~0.32). The
check was meant to show the adapter can learn the mapping, so it becomes: in-sample top-1 on atypical photos after
training ≥ 0.90 on every axis. Shuffled control (−0.18) and normal top-1 (0.81) were already within bounds. No other
change; if the run fails again, no verdicts.
