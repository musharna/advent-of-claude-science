# PREREG: do growers' color-form names hold across Cattleya and Phalaenopsis species?

Draft 2026-12-13, written while AOS award photos download and before any of them is embedded or scored.
Frozen by the SHA-256 of this file, recorded in `PREREG.sha256` before the first scoring run.

## Data
- Training: Flickr photos already harvested and embedded (`~/advent-work/purpurata-forms/transfer/data`,
  `emb_transfer.npz`), labeled from post titles, tags or descriptions; at most 10 photos per photographer per
  (species, label). Plus concolor photos fetched the same way (same caps) before scoring.
- Test: AOS OrchidPro awards whose epithet names a form, for the species in `aos_count.py`
  (`crawl_aos_family.py`). Epithet → class: alba; semi-alba/semialba → semialba; coerulea/caerulea →
  coerulea; concolor; flamea/flammea → flammea; rubra. An epithet with two of these classes, or with
  another form word, is left out. A plant = species + cultivar name; awards without a cultivar name are one
  plant each.
- Leakage checks before scoring: drop AOS photos within dHash Hamming distance 6 of any training photo
  (Day 11 rule; no visual check, so every hash match is dropped), and plants whose cultivar name appears in a
  same-species training photo's title. No other photo screening.

## Units
- Species enter if at least 2 test classes have ≥ 5 test plants each. Test classes = those classes; a class
  also needs ≥ 30 training photos from ≥ 8 photographers in that species.
- Training classes per species: every label meeting that training bar, with plain + tipo merged as
  "typical". The model picks among all its training classes; balanced accuracy (BA) = mean recall over the
  species' test classes.

## Model (Day 11 recipe, unchanged)
StandardScaler → PCA (≤ 128) → logistic regression (balanced weights), C by inner 3-fold CV grouped by
photographer on BA. Features: OrchidCLIP (fused, 1,792); baseline: global HSV color histogram (192), same recipe.

## Tests
1. Per species (primary). Pooled effect = mean over species of (OrchidCLIP BA − histogram BA); 95% CI by
   resampling plants within species (2,000). HOLDS if the CI lower bound > 0. Per-species BAs reported with
   plant-resampled CIs, descriptive.
2. Shared names (secondary). One model on the training photos of every Cattleya and Phalaenopsis species in
   the training data, classes = shared names (alba, semialba, coerulea, concolor, flammea, rubra, typical)
   that pass the training bar pooled over species. Leave-one-species-out: for each species, train on
   the others only and score its AOS photos on its test classes. Report mean LOSO BA vs (a) guessing (1 / the
   number of classes the model picks from) and (b) the within-species BA. SHARED if the mean LOSO BA CI lower
   bound (plants resampled within species) > guessing.

## Controls (run before the real scoring)
- Planted: replace each test photo's features with a training photo of its class (same species) → both
  tests must read HOLDS / SHARED.
- Null: shuffle training labels within species → pooled effect CI must include 0; LOSO BA near guessing.

## Run once
The real test is scored once after the controls pass. Anything added later is labeled post hoc.
