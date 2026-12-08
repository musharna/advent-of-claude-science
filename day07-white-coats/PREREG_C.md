# PREREG C: one "unusual coat" axis, or separate white and black directions? (written 2026-12-06, before any black-squirrel direction was built)

Gray squirrel only (the one species with enough labeled black forms).

## Data
- Build (observer half A only, `observer_split`, seed 20261204, applied to each set's own users): project white squirrels and normals from the pilot; project melanistic squirrels from `data/dark_manifest.json` (113), embedded with `03_embed.py`.
- Test (never used to build): off-project white (63) and black (75) squirrels labeled Y in `data/labels_b.json`; pilot half-B normals (198).
- Positive control: 16 pilot photos re-embedded in the same job match `data/emb.npz` at cosine > 0.99.

## Directions
- w = white_A − normal_A (the pilot's, unchanged); b = black_A − normal_A (same `direction()`).
- Cosine(w, b) reported, with a reference: cosine of b with b' built from the other observer half of the melanistic set (how similar two estimates of the same trait are).

## Tests (on the test set)
1. AUC of w: white vs black. 2. AUC of b: black vs white. 3. AUC of b: white vs normal; AUC of w: black vs normal.

## Verdict
- ONE AXIS: tests 1 and 2 both <= 0.65 (neither direction tells white from black).
- SEPARATE TRAITS: tests 1 and 2 both >= 0.80. Add "with a shared part" if both test-3 AUCs >= 0.70.
- Otherwise MIXED.
