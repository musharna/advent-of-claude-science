# PREREG: do vision embeddings reproduce grower form names in *Cattleya purpurata*?

Written before any embedding or scoring of real photos. Label counts (below) were read first; they are data description, not outcomes.

## Question
Within one species, do image embeddings separate the grower-named forms of *C. purpurata*, along the growers' axes
(lip/flower color, petal pattern, lip pattern), or only along color?

## Data
- Flickr API text search (metadata, then 640 px images), queries in `logs/harvest.log` / `scripts/harvest.py`.
  All licenses analyzed; license stored per photo; showable = CC0/PDM (9, 10), BY (4, 11), BY-SA (5, 12) (`data/flickr_licenses.json`).
- Label = form words in the photo **title** only (descriptions often list a whole show). Title must contain
  "purpurata" (or "intermedia" plus a genus word for the control species). Dropped: hybrids/seedlings
  (`x`, `×`, hybrid genera), titles naming a second species. Rules: `scripts/label.py`.
- Axis definitions follow the South Coast Orchid Society (2020) blog "Judging the purpuratas at the 80th Festa das
  Flores, Joinville" (local copy `~/.claude/jobs/eb2df07e/tmp/cattleya_count/scos_2020_05.html`), which summarizes
  José Carlos Budny's catalog: lip color (tipo, carnea, alba, semi-alba, rubra, sanguinea, vinicolor, russelliana,
  roxo-violeta = aço, werkhaeuseri/ardósia, …), lip pattern (anellata, oculata, marginata, reginae, mandaiana, …),
  petal pattern (flammea, striata, venosa). Note: that source puts **striata on the petals**, not the lip.
  Merges: slate = werkhaeuseri + coerulea + ardósia; roxo = aço + roxo-violeta + schusteriana (SCOS places
  schusteriana there); russelliana includes "delicata". Compound titles give one label per axis.
- Harvest (12-10): 23,906 records, 16,884 unique photos → 4,153 *C. purpurata* titles kept (6,431 without a species
  in the title, 1,215 hybrid/seedling, 239 other genus or illustration dropped). Single-label lip-color counts
  (photos/owners): carnea 568/179, slate 345/84, sanguinea 196/43, tipo 138/37, roxo 136/48, semialba 133/46,
  alba 130/43, rubra 103/19, rosea 68/3, roxobispo 53/15, vinicolor 53/17, russelliana 50/20. Petal: striata 307/73,
  flammea 283/66, venosa 93/21. Lip pattern: anellata 108/21, oculata 39/11, mandaiana 32/13, others < 15.
  Full table `logs/label.log`.
- Label fix before any embedding: a title spot-check found *Epipactis purpurata* f. rosea and *Alpinia purpurata*
  'Rosea' inside "rosea" (272 → 68 photos, 3 owners); other genera and illustrations (Lindenia, plates) now dropped.
- Download cap: ≤ 10 photos per (owner, label combination), random (seed 0) → 2,245 *C. purpurata* + 658
  *C. intermedia* (≤ 120 per form) photos. `scripts/manifest.py`.
- Near-duplicates (dHash Hamming ≤ 6 on 9×8 gray) collapse to one photo; their owners merge into one group.
  Group = photographer (Flickr owner), merged as above. All splits are by group.

## Primary test (per axis; primary model = OrchidCLIP, the app's fused v8 + v9cw05 embedding)
- Rows: *C. purpurata* photos with exactly one label on that axis. Classes kept if ≥ 20 photos from ≥ 6 groups.
  Axis untestable if < 2 classes qualify.
- Classifier: standardize → PCA(≤128) (both fit on the outer-train rows, no labels) → L2 logistic (balanced class
  weights), C from {0.001, 0.01, 0.1, 1} by inner 3-fold grouped CV on BA. Outer 5-fold StratifiedGroupKFold,
  3 repeats. Metric: macro balanced accuracy (BA). Harness checked on synthetic data (planted signal found, noise
  features at chance, shuffled at chance) before any real scoring.
- Baseline B1: same classifier on a global HSV joint histogram (12×4×4) of the same 224 px center crop the model sees.
- 95% CIs: group-cluster bootstrap (2,000) on repeat-averaged per-photo correctness; Δ = BA(emb) − BA(B1), paired.
- **Axis PASS**: Δ ≥ 0.05 AND Δ CI lower > 0 AND BA(emb) > 95th percentile of 30 shuffled-label runs.
- **Axis clean fail**: Δ CI upper < 0.05.

## Controls
- K-shuffle: labels permuted at photo level (fixed C 0.1); mean shuffled BA must be ≤ chance + 0.05 on every tested axis.
- K-plant (known split must be recovered): *C. purpurata* vs *C. intermedia*, balanced, same harness: OrchidCLIP BA ≥ 0.90.
- K-alba (descriptive): alba vs any colored lip (the day-2 binary) on the same rows.

## Verdict
- BLOCKED: a control fails, or the lip-color axis is untestable.
- SIGNAL: lip color PASS and at least one pattern axis (petal or lip pattern) PASS.
- NULL: lip color clean fail; or lip color PASS and every testable pattern axis clean fail ("color only").
- UNCLEAR: anything else (e.g., wide CIs, pattern axes untestable).

## Secondary / descriptive (no verdict weight)
BioCLIP 2 (stock) on the same tests; stronger baseline B2 (3×3 grid HSV histogram); photo-level (not grouped) split BA
to show the photographer leak; confusion tables; petal pattern within the largest lip-color class
(≥ 10 photos / 4 groups per class) to separate pattern from color; *C. intermedia* named forms (alba, coerulea, tipo,
aquinii, orlata, marginata; ≤ 120 photos each downloaded, same class rule) on the same harness.

## Deviations
Any change after the first real scoring run is reported as a deviation in RESULTS.md with its reason.

## Frozen code (sha256, 2026-12-10 07:48 EST, after the label fix, before embedding real photos)
- `scripts/label.py` bb9cfb762c772a2f
- `scripts/manifest.py` 6324317739413033
- `scripts/embed.py` 9d7dbfdff1592820
- `scripts/analyze.py` 4cbc14e8b2c03f9a
- `scripts/run_embed.sh` 58378d983b3e0a9b (08:20 + 10:00: appended the run_analyze.sh and report.py calls so scoring runs in the same jobd job; no other change)
- `scripts/run_analyze.sh` 1f9d8347688a8c97
- `scripts/report.py` fb0b5299e5161b58 (summary printer, no scoring)
