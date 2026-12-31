# Day 11: Can a model learn orchid growers' form names from Flickr, and do they hold on award, show and garden plants?

Growers sort *Cattleya purpurata* and *C. intermedia* into named forms by lip color and pattern (carnea,
sanguinea, coerulea, flammea, aquinii...). This trains classifiers on Flickr photos named by the people who
posted them, then tests them once on photos of award, show and garden plants from other sources.

![The map step of the video](media/explainer_learn.png)

![Balanced accuracy, Flickr cross-validation vs held-out test plants](fig/accuracy.png)

Video: [`media/explainer.mp4`](media/explainer.mp4), how the lip-color model was trained and tested, in five steps.

## Data

- Training: 5,976 Flickr photos labeled from titles, tags and descriptions (`data/labels_U2b.csv`,
  `data/manifest_U2b.csv`; all licenses, photos not redistributed).
- Test: 477 photos of plants with a judged or recorded form: AOS OrchidPro awards (325), CAOB show
  winners (139), Smithsonian Gardens (13) (`data/confirm/manifest.tsv`). No test photo is a near-duplicate of
  a Flickr photo, and no test plant shares a clone name with one (`data/confirm/visual_qc.tsv`).
- Exhibitors in `data/confirm/manifest.tsv` are codes (`e001`...), not names, and their towns are left out; the
  plant groups are the same. That file and `label_confirm.py` therefore no longer match the hashes in
  `PREREG_confirm.md`.
- Features: OrchidCLIP (fused [orchid-clip-v8](https://huggingface.co/musharna/orchid-clip-v8) and
  [orchid-clip-v9cw05](https://huggingface.co/musharna/orchid-clip-v9cw05) embeddings), BioCLIP 2, and two
  color baselines (global HSV histogram, 3×3 grid histogram).

## Results (held-out test plants)

| Axis | Photos / plants | OrchidCLIP (95% CI) | Color histogram | Gain |
|---|---|---|---|---|
| *C. purpurata* lip color, 8 forms | 195 / 133 | .76 (.67, .83) | .38 | +.38 (+.26, +.48) |
| *C. purpurata* petal pattern, 3 forms | 111 / 81 | .75 (.63, .84) | .60 | +.15 (+.02, +.31) |
| *C. intermedia* color, coerulea vs alba | 48 / 30 | .69 (.46, .89) | .25 | +.44 (+.18, +.71) |
| *C. intermedia* pattern, aquinii vs orlata | 127 / 82 | .92 (.87, .97) | .48 | +.44 (+.34, +.56) |

- Balanced accuracy = mean per-form recall; CIs from resampling plants. The model chooses among all forms it
  was trained on (12, 3, 6, 3), so guessing scores 1/12 to 1/3.
- Weakest forms: rubra, sanguinea and schusteriana, each .53 recall; rubra and sanguinea swap (9 and 17
  photos). Petal pattern is the weakest axis: against
  the grid histogram its gain is +.12 (−.01, +.24), and BioCLIP 2 does no better than color.
- Controls: species (*C. purpurata* vs *C. intermedia*) .993; shuffled training labels at the guessing level.
- Form names are growers' horticultural names, not published botanical forma. *C. purpurata* coerulea
  includes werkhauseri and ardósia (slate). The schusteriana class (`roxo` in the data files) also holds the
  Brazilian names roxo-violeta and aço, merged as in the SCOS summary of Budny's catalog; its 15 test photos are
  recorded as schusteriana (9), roxo-violeta (4) and aço (2). Descriptions of schusteriana's color vary (purple
  or bluish), and all 3 of the class's photos called coerulea are one Smithsonian schusteriana plant.
- Lip pattern (anelata, argolão...) was not testable: only anelata had 5 or more test plants.

The test was written down before the test photos were scored (`PREREG_confirm.md`, with one amendment made
before scoring) and run once. The Flickr training split (`RESULTS_U2b.md`, "rule B": groups by photographer,
duplicates dropped) was chosen after the planned plant-level grouping chained most photos into one group.
Earlier runs: `PREREG.md`/`RESULTS.md` (2,903 photos), `PREREG_U2b.md`/`RESULTS_U2b.md`.

## Files

| Path | What it is |
|---|---|
| `scripts/harvest*.py`, `label*.py`, `manifest*.py`, `download.py` | Flickr search, form labels, photo lists |
| `scripts/crawl_caob.py`, `crawl_aos.py`, `pull_smithsonian.py`, `label_confirm.py`, `manifest_confirm.py` | Test photos and their labels (AOS needs a member login) |
| `scripts/embed.py`, `analyze*.py` | Embeddings; Flickr cross-validation |
| `scripts/score_confirm.py`, `synth_confirm.py`, `secondary_confirm.py` | The held-out test, its planted/null harness, descriptive extras |
| `scripts/preds_confirm.py` | Per-photo lip-color calls (`results/preds_confirm_lipcolor.csv`), checked against the scored run |
| `results/` | All results JSON; `results_confirm.json` is the held-out test |
| `fig/` | `make_csv.py` → `accuracy.csv`; `fig_accuracy.R <../theme_lobelia.R>` → `accuracy.png` |
| `media/fetch_photos.py` → `mapdata.py` → `explainer.py` | Post video and stills: downloads the 4 shown photos and checks their licenses; refits the lip-color model (reproduces all 195 scored calls) and projects photos to the video's 2-D map (`media/data/`); draws the video. Fonts Inter and IBM Plex Mono in `media/fonts/` (SIL OFL) |

Python 3.11 with scikit-learn 1.9, numpy 2.4; R 4.5 with ggplot2 4.0; skia-python 144. Scripts are as run and
read photos, embeddings and model weights from local paths.

## Known issues

- PREREG and RESULTS files are kept as written and name scripts without `scripts/`.
- AOS, CAOB and most Flickr photos are all rights reserved: used for analysis only, not shown or shared.
- The video's map is a 2-D view (LDA of the model's 128 numbers) drawn to separate the names; for 59 of 195
  test photos its nearest name is not the model's call.
- AOS's *C. intermedia* "Flamea" is scored as aquinii (22 of 23); the model does not separate the two names.
- Test photos were checked against the Flickr training photos only. OrchidCLIP itself was fine-tuned on
  species-labeled (not form-labeled) open-license photos, including Flickr CC and Smithsonian; the 13
  Smithsonian Gardens test photos were not checked against that pool. AOS and CAOB photos are not open-license.
- The color histogram covers the whole crop, mostly backdrop and leaves, and calls 40% of *purpurata* albas and 1
  of 11 *intermedia* albas right. A color model on flower pixels only (RBF SVM) scores .53, .61, .72 and .68, so
  the gains over color are +.23 (+.12, +.33), +.14 (−.05, +.30), −.04 (−.21, +.15) and +.25 (+.16, +.33):
  *intermedia* color is not beyond color, and petal pattern is unclear (`audit/`).
- With that color model as the bar, the planned rule gives unclear for both species, not the confirmed in
  `RESULTS_confirm.md` (`audit/`).
- The color histogram's guessing level is below the model's, because it calls many test photos forms that are not
  scored (54% for *intermedia* color, 21% for pattern), so the Gain column starts ahead. With each model's
  label-blind score subtracted, the gains are +.36, +.15, +.34 and +.37; with test labels shuffled, the *intermedia*
  rows pass the planned rule in 11% (color) and 23% (pattern) of 200 draws.

Photo credits: `media/credits.txt`.

Jaret Arnold. Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
