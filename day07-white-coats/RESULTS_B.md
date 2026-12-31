# PREREG B results: white forms photographed outside the aberrant project (2026-12-06)

Frozen pilot direction w (rebuilt; reproduces the pilot AUCs to 1e-6, and fails on a wrong observer split). Off-project candidates: wild iNat obs not in project 4388 whose description or tags say leucistic/albino, open-licensed first photo, up to 120 per species; squirrel observers who built w excluded. Labels by eye on numbered contact sheets, blind to scores, frozen before scoring (`data/labels_b.json`, sha256 a56f9ab1…): 306 Y, 99 N, 255 U of 660. Normals: the pilot's random research-grade photos (squirrel: half B).

| species | off-project white / normal | AUC w | pilot project AUC w |
|---|---|---|---|
| gray squirrel | 63 / 198 | 0.981 | 0.962 |
| American robin | 47 / 150 | 0.848 | 0.815 |
| red-tailed hawk | 46 / 150 | 0.982 | 0.962 |
| house sparrow | 45 / 150 | 0.925 | 0.851 |
| American crow | 30 / 150 | 0.853 | 0.728 |

Primary: pooled within-species centered AUC 0.905, 95% CI [0.886, 0.923]. **PREREG verdict: COAT** (not project photo style).

Secondary: on photos with a SAM 3 mask (n 838), centered AUC w 0.903 vs mask-whiteness 0.883; difference CI [−0.011, +0.050]. On these visibly white animals the embedding does not beat a whiteness measure, unlike the pilot (+0.07 to +0.12).

Melanistic: off-project black squirrels (Y 75) vs normals, AUC w 0.840. w ranks atypical coats in both directions, so it reads as "unusual coat for the species", not "white".

Correction (Day 18 audit): normal-looking animals from the same text search also score above the random normals (pooled AUC 0.65), so whether w responds to black coats is untested.

Known issues: labels keep only visibly white animals, so AUCs here are higher than the pilot's, which included minor leucism. The labeler flagged 3–4 likely repeat animals (2 hawks, 1 sparrow) and 3 possible wrong-species squirrels (marked N); all were kept per the plan.

Files: `PREREG_B.md`, `results_b.json`, `scripts/11–13`, `data/manifest_b.json`. The contact sheets are not included.
