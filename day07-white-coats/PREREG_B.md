# PREREG B: white forms photographed outside the aberrant project (written 2026-12-06, before any new photo was fetched or scored)

Question: does the pilot's white direction w detect the coat, or the style of photos submitted to iNat project 4388 ("Amazing Aberrants")?

## Data (frozen in `data/manifest_b.json` by `scripts/11_fetch_offproject.py`)
- Candidates: wild (`captive=false`) obs **not in project 4388**, open-licensed first photo, matching `q` = leucistic or albino on `search_on` = description or tags. Species: gray squirrel, American robin, red-tailed hawk, house sparrow, American crow (counts probed 12-06: 14-574 per query; deer, raccoon, chipmunk have < 25 and are dropped). Up to 120 per species, random (seed 20261206). Photo ids already in `data/manifest.json` are dropped.
- Melanistic check (squirrel only): up to 120 obs matching melanistic (description or tags), same filters.
- Gray squirrel: obs by observers in the pilot's half A (the photos that built w) are dropped.
- Normals: the pilot's normal photos (random research-grade, not in 4388); for the squirrel, only half-B normals.

## Labels (frozen before any score is computed)
- Numbered contact sheets, one subagent, blind to scores. Each tile: Y = the main animal visibly has white or very pale fur/feathers beyond the species' normal pattern (for the melanistic set: visibly black/very dark coat); N = looks normal; U = can't tell (too small, no animal, dead/indoor). Only Y tiles are used. Sheets and labels saved (`data/labels_b.json`, `labels_b_sheets/`).
- A species counts as powered if it has >= 25 Y whites.

## Scores
- w = the pilot's direction, rebuilt exactly as in `07_analyze.py` and saved (`data/w.npy`); not refit. Positive control: rebuilt w reproduces the pilot's held-out squirrel AUC (0.962) and the 6 transfer AUCs to 1e-6; fails -> stop.
- Mask-whiteness: same SAM 3 pipeline as the pilot (`04_mask_white.py`).
- Within-species centering: score minus the median score of that species' normal photos.

## Tests
1. Per powered species: AUC(w), off-project Y whites vs normals, next to the pilot's project AUC for that species.
2. Primary: pooled centered AUC(w) over the powered species, 1000-resample bootstrap (stratified by species and label) 95% CI.
   - COAT: point >= 0.80 and CI lower >= 0.75.
   - PHOTO STYLE: point <= 0.65.
   - Otherwise MIXED.
3. Secondary: on photos with a mask, centered AUC(w) - AUC(mask-whiteness), bootstrap CI (as the pilot's primary).
4. Melanistic: AUC(w), off-project Y black squirrels vs half-B normals. No pass rule; reported to say whether w means "white" or "unusual coat".

## Harness
- Reuses the pilot's checks (`05_harness_check.py`) plus the w positive control above.
