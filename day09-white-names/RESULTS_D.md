# PREREG D results: BioCLIP 2 species ID on white vs normal photos (2026-12-07)

Zero-shot over 1,431 US bird and mammal species (iNat research-grade top lists). Controls pass: normal top-1 0.81
(bar 0.70); planted gap 0.81 [0.78, 0.84]; shuffled labels 0.13 (bar ≤ 0.25).

| species | normal top-1 | white (off-project Y) | looks-normal (N, same source) | project whites |
|---|---|---|---|---|
| gray squirrel | 0.90 (400) | 0.92 (63) | 0.71 (7) | 0.82 (695) |
| American robin | 0.87 (150) | 0.91 (47) | 1.00 (25) | 0.86 (150) |
| red-tailed hawk | 0.78 (150) | 0.43 (46) | 0.86 (28) | 0.42 (67) |
| house sparrow | 0.88 (150) | 0.53 (45) | 0.96 (25) | 0.60 (119) |
| American crow | 0.63 (150) | 0.63 (30) | 0.55 (11) | 0.75 (117) |

Pooled gap (5 species) 0.124, 95% CI [0.060, 0.187]: **PREREG verdict: WHITE HURTS.** The gap is in hawks
(−35 points) and sparrows (−35); squirrels, robins and crows show none. Same-source looks-normal photos of hawks and
sparrows are named right (0.86, 0.96), so the gap follows the coat, not the photo source.
Secondary, project whites: raccoon 0.83 → 0.60, chipmunk 0.89 → 0.50 (n 20), deer 0.79 → 0.76. Melanistic squirrels 0.95.
What white photos are called: hawks → Hawaiian Hawk 10, Salmon-crested Cockatoo 5, Snowy Owl 3; sparrows → Island
Canary 7, Zebra Finch 2, McKay's Bunting 2, Laysan Finch 2. The label list includes Hawaiian and escaped species.

Files: `PREREG_D.md`, `scripts/01_labelset.py`, `scripts/02_species_id.py`, `results_d.json`, `data/labelset_d.json`.
