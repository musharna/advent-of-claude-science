# PREREG round 2: grower color-form names in 76 more orchid species, with a typical arm

Draft 2026-12-14, written while Flickr metadata and AOS photos download and before any test photo is embedded or
scored. Frozen by the SHA-256 of this file and the scorer, recorded in `PREREG_r2.sha256` before the first scoring run.
Round 1 (`~/advent-work/color-forms-family`, 9 species) is not rescored here.

## Data
- Species: the 76 in `species.tsv`: every species in the AOS census (`census_lexicon.py`) with at least one color
  class at ≥ 5 awards with photos, except the 10 already scored (C. purpurata and the 9 round-1 species).
- Color classes (`lexicon.py`, built from every word AOS writes after a species epithet): alba, semialba, coerulea,
  flammea, yellow, green, pink, rubra, dark, concolor, delicata, suave, pattern. An epithet with two classes is left out.
- Training: Flickr photos whose title names the species (and genus when another listed species shares the epithet),
  no other listed species and no hybrid word (`label_r2.py`, same title rules as round 1, same classes). No form
  word = plain; plain + tipo = "typical". At most 10 photos per photographer per (species, label); at most 200
  typical photos per species (random, seed 0). Only species with ≥ 2 labels meeting the training bar below go on
  (44 of 76, `data/species_enter.txt`); the others cannot form a unit, and their AOS photos are not fetched.
- Test: AOS OrchidPro awards (`crawl_r2.py`), primary photo only: every award whose epithet names one color class,
  and one award for each of up to 20 plants per species whose epithet names no form; those are labeled "typical".
  A plant = species + cultivar name; awards without a cultivar name are one plant each.
- Leakage checks before scoring (round-1 rules): drop AOS photos within dHash Hamming distance 6 of any training
  photo, and plants whose cultivar name appears in a same-species training photo's title.

## Units
- A class enters a species' test if it has ≥ 5 test plants and ≥ 30 training photos from ≥ 8 photographers in that
  species. A species enters if at least 2 of its classes enter.
- Training classes per species: every label meeting the training bar. The model picks among all of them; balanced
  accuracy (BA) = mean recall over the species' test classes.

## Model (Day 11 recipe, unchanged)
StandardScaler → PCA (≤ 128) → logistic regression (balanced weights), C by inner 3-fold CV grouped by photographer
on BA. Features: OrchidCLIP (fused, 1,792); baseline: global HSV color histogram (192), same recipe.

## Tests
1. Named forms (primary). Units and test classes as above but with "typical" left out of the test classes (it stays
   a training class). Pooled effect = mean over species of (OrchidCLIP BA − histogram BA); 95% CI by resampling
   plants within species (2,000). HOLDS if the CI lower bound > 0.
2. Typical arm. Same statistic on every unit whose test classes include "typical" (named form vs typical). HOLDS if
   the CI lower bound > 0. Reported separately from test 1.
3. Shared names. One model on the training photos of every round-2 species that goes on (above), classes = color classes plus typical that
   pass the training bar pooled over species. Leave-one-species-out on the test-1 and test-2 units. SHARED if the mean
   LOSO BA CI lower bound > guessing (1 / number of classes the model picks from).

## Controls (run before the real scoring)
- Planted: each test photo's features replaced with a training photo of its class (same species) → in tests 1 and 2
  the mean BA of both OrchidCLIP and the histogram ≥ 0.8, and test 3 reads SHARED.
- Null: training labels shuffled within species → in tests 1 and 2 the mean BA of both OrchidCLIP and the histogram
  ≤ the mean guessing rate (1 / number of training classes) + 0.05, and the test-3 LOSO BA ≤ its guessing rate.

Amendment, 2026-12-15, after both controls had run and before any real scoring. The first gates were: planted →
all three tests read HOLDS / SHARED; null → effects' CIs include 0. They checked the wrong thing. With planted training
photos the histogram also succeeds (BA 0.92 / 0.89), so an OrchidCLIP − histogram gap is not built in (test 1 read
+0.03 [−0.04, 0.09]). With shuffled labels and only 4 test-1 species (5–8 plants per class in two of them), the gap
fell to −0.12 [−0.23, −0.01] by chance while every BA sat at or below guessing. The gates above check what the
controls are for: the pipeline recovers planted labels, and shuffled labels give no signal.

## Run once
The real test is scored once after the controls pass. Anything added later is labeled post hoc.
