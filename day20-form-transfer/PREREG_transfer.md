# PREREG transfer: do C. purpurata form directions find the same named forms in other species?

Written 2026-12-12, before any transfer-test photo is downloaded or embedded. Labels (titles only) were counted.

## Question
Directions learned from Flickr photos of *Cattleya purpurata* labeled with grower form names: do they rank photos
of OTHER species labeled with the same form name above that species' typical photos?

## Directions (training side, unchanged U2b data)
- Rows: the U2b rule-B *C. purpurata* rows (`results/results_U2bB.json` primary `_idx`, lip color and petal axes),
  groups `G2` (`results/results_U2bB_groups.npz`), features from `data/emb_U2b.npz`.
- Group-balanced mean gb(S) = mean over groups of the mean feature of that group's rows in S.
- Species mean m = gb(all lip color ∪ petal rule-B rows). Direction for class c: w_c = gb(rows of c) − m, L2-normed.
- Map: coerulea ← slate (ardósia/werkhauseri/coerulea), semialba ← semialba, alba ← alba, rubra ← rubra,
  sanguinea ← sanguinea, carnea ← carnea, vinicolor ← vinicolor, suave ← suave, flammea ← flammea (petal),
  striata ← striata (petal).
- Features: OrchidCLIP (primary), global HSV histogram (color baseline), BioCLIP 2 (secondary).

## Test side
- Flickr metadata harvest (`transfer/queries.txt`, 48 queries, 40+ species), labels from titles by
  `transfer/label_transfer.py` (title must name the species, no other epithet, no hybrid; form words as in
  FORMS; photos with no form word = plain; plain and tipo = negatives).
- Unit = (species, form) with ≥ 5 form photos from ≥ 2 owners and ≥ 10 negatives. At most 10 photos per owner per
  (species, class), chosen with seed 0; negatives capped at 200 per species (seed 0). Only the forms above.
- No test photo is a training photo (different species; Flickr ids checked against U2b ids anyway).

## Statistics
- Score = x · w_f (x = L2-normed feature). AUC(unit) = P(form photo scores above a negative of the same species).
- Per form f: A_f = mean AUC over its units. 95% CI: owner-cluster bootstrap within each unit (2,000 reps).
- Null: 200 label permutations of the *C. purpurata* rows within each axis → w_f recomputed → A_f; q95.
- Control (generic shift): w_gen = m − (mean of all test negatives); A_gen per form reported, expected ≈ 0.5.
- Color baseline: the same pipeline on the HSV histogram; Δ_f = A_f(OrchidCLIP) − A_f(histogram), bootstrap CI.

## Verdicts (per form, forms with ≥ 3 units)
- TRANSFERS: CI lower bound > 0.5 and A_f > permutation q95.
- BEYOND COLOR (additional): Δ_f CI lower bound > 0.
- DOES NOT TRANSFER: CI upper bound < 0.6.
- Otherwise UNCLEAR.
- Overall: SIGNAL if ≥ 2 forms TRANSFER; NULL if no form transfers and every tested form is DOES NOT TRANSFER;
  else UNCLEAR. BLOCKED if the harness fails.

## Harness (before real scoring)
- Planted: negatives' features copied to fake positives, plus 0.5·w_f in OrchidCLIP only → OrchidCLIP should
  TRANSFER and beat color.
- Null: labels shuffled within species → no form TRANSFERS, A_f ≈ 0.5.

## Descriptive (no verdict)
- Forms with < 3 units, per-unit AUCs, BioCLIP 2.
- Nearest form: for tested-form photos, argmax over tested forms of (x − c_s) · w_f, c_s = species negative mean.
- Gallery: OrchidCLIP gallery photos (rank < 256 per species) ranked along w_f within species; top photos shown
  only if openly licensed.

## Freeze (2026-12-12 12:13 EST, before any download or embedding of transfer photos)
- Harvest: 53,543 records, 48 queries. Labels: 9,537 form + 22,672 plain rows. Manifest: 12,916 photos,
  123 units (coerulea 31, alba 36, semialba 23, rubra 11, flammea 7, suave 6, striata 5, vinicolor 3, carnea 1);
  sanguinea has no unit (no other species is labeled sanguinea), so it is illustration-only.
- Species names are written "Cattleya <epithet>" for Laelia queries too (anceps, lobata...); naming only.
- Embeddings by transfer/embed_gpu.py (GPU copy of scripts/embed.py; device is the only change). Before use, it is
  checked against CPU scripts/embed.py on a sample (cosine ≥ 0.999 required).
- sha256 prefixes:
  - transfer/label_transfer.py 29aa0377dc627b64
  - transfer/manifest_transfer.py 70bbe09e52dc7d38
  - transfer/score_transfer.py 8664de587054dfd8
  - transfer/embed_gpu.py f4874cceff8d6767
  - transfer/data/manifest.csv 57018451b8b3fef0
