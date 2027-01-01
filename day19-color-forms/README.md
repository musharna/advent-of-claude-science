# Day 19: orchid color forms named from photos, 39 species

Day 11 named the forms of *Cattleya purpurata* from photos. This applies the same method to other orchids: trained on
Flickr photos whose titles name a color form (alba, coerulea, flava...), tested once on American Orchid Society
(AOS) award photos whose award names the form. Image model (OrchidCLIP) vs colors alone.

## Data

- Census: every AOS species award (40,171) parsed for form words (`census/`); species with forms judged often
  enough to test were picked from it.
- Round 1: 9 *Cattleya* and *Phalaenopsis* species with 2+ named forms. Training: Flickr photos (`flickr/`); test:
  364 photos of 246 AOS-judged plants.
- Round 2: 30 more species in 15 genera, named form vs typical (an award with no form word counts as typical), and
  4 with 2+ named forms. Training: 13,628 Flickr photos; test: 846 plants (form vs typical), 133 (named forms).
- Test photos within dHash distance 6 of a training photo, or whose cultivar name appears in a training title, were
  dropped (round 1: 152 and 64; round 2: 280 and 91).

## Files

| Path | What it is |
|---|---|
| `census/census_all.py`, `census_lexicon.py` → `census_*.json` | Form words per species across all AOS species awards |
| `flickr/` | Round-1 Flickr search (`queries.txt`, `harvest_rest.sh`), title labels, `manifest.csv`, `embed_gpu.py` |
| `round1/PREREG.md`, `PREREG.sha256` | Tests, bars and controls, with hashes of `PREREG.md` and `score_family.py` |
| `round1/crawl_aos_family.py`, `manifest_*.py`, `data/` | AOS test set (`data/aos/records.tsv`: award ID, form, plant code) and photo lists |
| `round1/score_family.py` → `results/{planted,null,real}.json`, `preds_*.csv` | Scorer; per-photo calls |
| `round2/PREREG_r2.md`, `PREREG_r2.sha256` | As above, for `score_r2.py` |
| `round2/harvest_all.sh`, `label_r2.py`, `lexicon.py`, `manifest_r2.py` | Flickr search, title labels, photo list |
| `round2/crawl_r2.py`, `manifest_embed_r2.py`, `embed_chunks.sh` | AOS test set and embeddings |
| `round2/score_r2.py`, `run_*.sh` → `results/` | Scorer; `real.json` has tests 1-3, per species |
| `audit/` | `PLAN.md`; `extract_fg.py`, `rescore.py` (fairer color models), `summarize.py`, `split.py` → `summary_{planted,null,real}.json` |
| `fig/` | `species.csv` (per species, both rounds) → `fig_species.R <../../theme_lobelia.R>`; `fig_shared.R <theme> <preds_real.csv> <manifest_r2.csv>` → `shared_by_name.csv`, `fig_shared.png`; `make_photos.py` → `fig_photos.png`, credits in `photos.csv` |
| `fig/video/` | `day19.py` reads `../species.csv` and `../shared_by_name.csv` (skia-python, ffmpeg) → `day19.mp4`; the photo is Flickr 39770148934 (Motohiro Sunouchi, CC BY 2.0); fonts under the OFL and the DejaVu license |

## Methods

Features: OrchidCLIP fused embedding (1,792 numbers; fine-tunes of BioCLIP 2 and BioCLIP 2.5) or an HSV color
histogram of the whole crop (192). Model: standardize, PCA to 128, balanced logistic regression, C chosen by 3-fold
group CV with photographers as groups. Score: balanced accuracy over judged photos (average hit rate per form); 95%
CIs from 2,000 resamples of plants. Shared model: trained on all other species with every form name, tested on the
left-out species (13 names in round 2). Controls: planted labels (a known answer) and shuffled labels, scored before
the real test.

Python 3.11, scikit-learn 1.9.0, numpy 2.4.6, open_clip 3.3.0, torch 2.7.1; R 4.5.3, ggplot2 4.0.2.

Colors alone (`audit/`, planned after the main run and before its own scoring): leaf-green and dark pixels removed,
18 x 4 x 4 HSV histogram, RBF support vector machine, the model from the Day 11 audit. A second color model was picked
per species by cross-validation on the training photos.

## Results

Balanced accuracy, mean over species; difference from colors alone.

| Test | Species | Image model | Whole-crop colors | Colors alone | Difference [95% CI] | Picked color model |
|---|---|---|---|---|---|---|
| Round 1, named forms | 9 | .89 | .55 | .70 | +.18 [.12, .27] | .68 |
| Round 2, named forms | 4 | .82 | .49 | .56 | +.26 [.14, .39] | .63 |
| Round 2, form vs typical | 30 | .84 | .68 | .74 | +.10 [.06, .13] | .78 |
| ... with an alba, yellow or semialba form | 25 | .90 | .71 | .78 | +.12 [.09, .16] | .82 |
| ... without one | 5 | .51 | .53 | .53 | -.02 [-.12, .07] | .58 |
| Shared model, species left out | 9 / 30 | .76 / .57 | | | | |

The image model beat colors alone in 32 of 39 species, by 10 points or more in 21; 11 of the 39 have a 95% CI above 0
on their own (`fig/species.csv`, column `flower`). Against the picked color model: 29, 18 and 9. Stock BioCLIP 2 scores
.83, .80 and .83 on the first three rows. Giving one answer to every photo scores .45 (round 1) and .47 (round 2).

Per form name in round 2 (`fig/shared_by_name.csv`), the shared model named alba, semialba, yellow and coerulea in
.67-.87 of photos (each trained in 7-27 other species; coerulea tested on one species, semialba on two) and pattern,
pink, dark, suave, rubra and flammea in .00-.01 (0-3 other species; rubra and flammea cannot be named). It called 48% of
typical photos a form.

## Known issues

- The whole-crop color histogram (`hist` in `species.csv` and `preds_real.csv`) counts leaves and backdrop: use `flower`.
  That mask keeps white backgrounds.
- The split by light forms was made after seeing the scores.
- "Left out" in the shared model covers form names only: OrchidCLIP was fine-tuned on species-labeled orchid photos.
- *Encyclia cordigera*: at least 9 of 18 "typical" test photos show the same pink lip as var. *rosea*, so its score does
  not test the models. Judges' text describes a named form in 32 of the 453 "typical" test photos (7%).
- The smallest test class has 5 plants in 11 species; there one plant moves the score by 10 points.
- One test photo (AOS 82532) is also a training photo, cropped past the near-duplicate check.
- Round-2 control bars were changed after the controls ran and before the real test was scored: the planted test
  could not show a gap because colors also find planted labels. `PREREG_r2.md` gives both versions.
- AOS photos and most Flickr photos are all rights reserved: used for analysis, not shown or shared. Clone names
  are replaced by plant codes (`c0001`...), and AOS records keep only the award ID and form. `title` in
  `round2/data/manifest_r2.csv` lists the codes of the plants the Flickr title named, the only part the scorer uses.
- Scripts are as run and read photos, embeddings and model weights from local paths. Round 1's scorer also reads photo
  titles and an `images` column, not included: `in_training_title` in its `records.tsv` marks the plants the titles name.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
