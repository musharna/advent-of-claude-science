# Day 4 (tree height from one photo): fair-question audit, 2026-12-16

**Claims as posted** (`post_day4_v6.txt`, README):
1. Photos rank trees well against LiDAR (Spearman 0.86 / 0.74 / 0.80, 478 trees, 3 cities).
2. ...but miss by about 30% (typical error 25 / 29 / 33%).
3. Small trees read tall, tall trees read short (under 5 m 1.43-1.88x; over 20 m 0.72-0.77x; slope 0.70-0.73).
4. Depth Pro 2 ranked a bit better than MoGe-2, but was no closer in meters.

**Alternatives considered**
- Claim 1: (a) a trivial cue ranks just as well: mask pixel fraction (this null is stubbed in a `score_sites.py` comment but was never run), or where the crew stood (camera-to-base distance); (b) knowing the species ranks as well; (c) the 1.4-39 m spread inflates rho; (d) the usable-photo filter keeps only the easy photos (stated: 12-24% of tall trees).
- Claim 2: (a) the bar is weak: the "20 reference trees win" test only beats a median guess; (b) a species lookup is closer in meters.
- Claim 3: (a) regression to the mean: binning on LiDAR, which has its own error, makes small-LiDAR trees look tall; (b) LiDAR misses small treetops (README flags this); (c) the refs-within-2x filter truncates the data.
- Claim 4: (a) unequal readouts: the README compares DP2 *plane* height against MoGe-2 *top-to-base*, so the formula, not the model, could be the gain; (b) the best of 5 variants was picked; (c) the CIs barely clear 0.

**Positive control:** reran `score_sites.py` and `cross_city.py` (repo copies, original settings) on the working data. `sites.csv` and `per_tree.csv` are byte-identical to the published files (rho 0.856 / 0.742 / 0.803).

**Tests** (scripts `audit.py`, `species_err.py`, output `audit_out.txt`; 2000 bootstrap draws)
- Claim 3, compression, using the inventory as an instrument for LiDAR. This removes LiDAR-error attenuation. Photo-vs-LiDAR slope, OLS then IV: 0.63 then 0.66 (VT), 0.50 then 0.61 (WL), 0.54 then 0.59 (PDX); pooled IV 0.60 (0.55-0.65). Inventory-vs-LiDAR IV slope 0.95 (0.91-0.99), so the two references agree on scale. Binned on the geometric mean of LiDAR and inventory: under 5 m 1.28 / 1.57 / 1.47x, over 20 m 0.75 / 0.85 / 0.70x.
- Claims 1-2, trivial cues (rho vs LiDAR): pixel fraction 0.11 / 0.02 / 0.25. Camera-to-base distance alone 0.80 / 0.69 / 0.72, so most of the ranking is the depth model's distance to the base. Species leave-one-out median of conspecific LiDAR heights (at least 3): rho 0.68 / 0.18 / 0.66, against photo 0.83 / 0.73 / 0.84 on the same trees. Partial rho(photo, LiDAR | species) 0.75 / 0.72 / 0.78. In meters on those trees, species 23% / 47% / 22% vs photo uncalibrated 28 / 25 / 32%, photo with 20 reference trees 22 / 29 / 27%.
- Claim 4, like for like (plane readout for both): DP2 minus MoGe-2 d_rho +0.061 (0.03-0.10) VT, +0.036 (-0.00-0.08) WL, +0.042 (0.02-0.06) PDX; d_err CIs include 0 in all three. With top-to-base for both, DP2 is far worse in VT (d_rho -0.25, -0.37 to -0.13).

**Verdicts**
1. HOLDS. The pixel-fraction null is about 0. The photo beats a species lookup on rank and adds information beyond species (partial rho about 0.75). The ranking comes mostly from the depth to the tree base, i.e. how far back the crew stood to fit the whole tree, and only on the usable 12-44% of photos.
2. HOLDS as stated. It is an honest negative, but the README's "20 reference trees won 85-100%" bar is weak: a species-median lookup is as close or closer in meters in Blacksburg and Portland (23 vs 22-28%, 22 vs 27-32%).
3. HOLDS, and is stronger than posted: the IV slope (about 0.60) is below the Deming 0.70-0.73. The under-5 m excess is partly a reference artifact: binned on both references it is 1.28-1.57x, not 1.43-1.88x.
4. HOLDS on a same-readout comparison (Springfield's CI touches 0). The gain holds only with the plane readout. "Depth Pro 2 ranked better" without that qualifier is false for top-to-base in Blacksburg.
