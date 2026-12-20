# Preregistration: one coerulea or many? (2026-12-19, before the real run)

## Question
Growers call a bluish form "coerulea" in many orchid species. Within a species, coerulea differs from the plain form
mostly by being paler, so the fair contrast is coerulea vs the same species' light forms (alba, semialba): what is
blue, not what is pale. Does that contrast, learned on other species, recognize coerulea on held-out judged plants
better than flower color does?

## Data
- Training: Flickr photos of the Day 20 manifest (`../data/manifest.csv`, OrchidCLIP `../data/emb_transfer.npz`,
  flower-pixel features from the Day 20 audit). Labels are title words. Near-duplicates (OrchidCLIP cosine > .95 to an
  earlier photo of the same species and form) are dropped. Source species: ≥30 coerulea and ≥10 light photos, each
  from ≥3 photographers (14 species, all counts in `results/*.json`).
- Test: Day 19 round-1 AOS award photos (`preds_real.csv`; already filtered against Flickr by dHash ≤6 and cultivar
  name). Plants with the recorded form coerulea vs alba/semialba; species with ≥5 plants of each: 8 species, 108
  coerulea and 121 light plants. A plant's score is the mean over its photos.
- Disclosure: these AOS photos were used on Day 19 for a pooled named-form classifier. This contrast and this rule have
  not been scored on them. The question audit (`../question_audit_one_coerulea.md`) ran this contrast on Flickr photos
  (exploratory): coerulea direction .767, blue-violet fraction .777.

## Rule
- Per source species s: d_s = photographer-balanced mean of coerulea minus that of light photos, unit length.
- For target species t: w_t = unit mean of d_s over sources s ≠ t (nothing from t's own photos).
- A_t = AUC of coerulea vs light plants of t on the projection; A = mean of A_t over the 8 targets.
- Color competitors, all fixed before scoring: (1) the same rule on the flower-pixel histogram (sqrt, 578 bins);
  (2) flower-pixel blue-violet fraction; (3) minus red-magenta fraction. Color bar = the best of the three.
- CI: 2,000 resamples of plants within species and class; Δ = A − color bar, the bar re-picked in every resample.

## Verdicts
- NO SIGNAL: A CI lower bound ≤ .50.
- BEYOND COLOR: Δ CI lower bound > 0.
- COLOR BETTER: Δ CI upper bound < 0.
- NOT SHOWN: otherwise.
- BLOCKED if a harness check fails.

## Harness (run before the real labels are scored)
Planted answer on the model's direction → BEYOND COLOR. Planted answer on blue-violet fraction → COLOR BETTER.
Labels shuffled within species (100 runs) → NO SIGNAL in ≥90%, BEYOND COLOR in ≤5%.

## Reported, no verdict
Per-species A for every feature; own-species direction vs shared direction on targets that are also sources; pale-type
(Flickr median white fraction ≥ .40, a cut set after the question audit saw the data) vs hue-type targets.
One real run. Code: `score_one_coerulea.py`; features: `fg_aos.py`.
