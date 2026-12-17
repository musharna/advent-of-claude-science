# Day 19: orchid color forms named from photos, 39 species

Day 11 named the forms of *Cattleya purpurata* from photos. This applies the same method to other orchids: trained on
Flickr photos whose titles name a color form (alba, coerulea, flava...), tested once on American Orchid Society
(AOS) award photos whose award names the form. Image model (OrchidCLIP) vs a colors-only baseline.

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
| `round1/crawl_aos_family.py`, `manifest_*.py`, `data/` | AOS test set (`data/aos/records.tsv`: award, form, cultivar) and photo lists |
| `round1/score_family.py` → `results/{planted,null,real}.json`, `preds_*.csv` | Scorer; per-photo calls |
| `round2/PREREG_r2.md`, `PREREG_r2.sha256` | As above, for `score_r2.py` |
| `round2/harvest_all.sh`, `label_r2.py`, `lexicon.py`, `manifest_r2.py` | Flickr search, title labels, photo list |
| `round2/crawl_r2.py`, `manifest_embed_r2.py`, `embed_chunks.sh` | AOS test set and embeddings |
| `round2/score_r2.py`, `run_*.sh` → `results/` | Scorer; `real.json` has tests 1-3, per species |
| `fig/` | `species.csv` (per species, both rounds) → `fig_species.R <../../theme_lobelia.R>`; `fig_shared.R <theme> <preds_real.csv> <manifest_r2.csv>` → `shared_by_name.csv`, `fig_shared.png`; `make_photos.py` → `fig_photos.png`, credits in `photos.csv` |
| `fig/video/` | `day19.py` reads `../species.csv` and `../shared_by_name.csv` (skia-python, ffmpeg) → `day19.mp4`; the photo is Flickr 39770148934 (Motohiro Sunouchi, CC BY 2.0); fonts under the OFL and the DejaVu license |

## Methods

Features: OrchidCLIP fused embedding (1,792 numbers) or an HSV color histogram (192). Model: standardize, PCA to 128,
balanced logistic regression, C chosen by 3-fold group CV with photographers as groups. Score: balanced accuracy over
judged photos (average hit rate per form); 95% CIs from 2,000 resamples of plants. Shared model: trained on all other species
with every form name, tested on the left-out species (13 names in round 2). Controls: planted labels (a known
answer) and shuffled labels, scored before the real test.

Python 3.11, scikit-learn 1.9.0, numpy 2.4.6, open_clip 3.3.0, torch 2.7.1; R 4.5.3, ggplot2 4.0.2.

## Results

| Test | Species | Image model | Colors only | Difference [95% CI] |
|---|---|---|---|---|
| Round 1, named forms | 9 | .89 | .55 | +.34 [.26, .42] |
| Round 2, named forms | 4 | .82 | .49 | +.33 [.20, .48] |
| Round 2, form vs typical | 30 | .84 | .68 | +.16 [.12, .20] |
| Shared model, species left out | 9 / 30 | .76 / .57 | | |

The image model beat colors in 36 of 39 species; colors won for *Encyclia cordigera* pink, *Stanhopea tigrina* dark
and *Vanda tricolor* suave. Giving one answer to every photo scores .45 (round 1) and .47 (round 2). Per form name (`fig/shared_by_name.csv`), the shared model named alba, semialba,
yellow and coerulea in .67-.87 of photos (each trained in 7-27 other species) and pattern, pink, dark, suave, rubra
and flammea in .00-.01 (0-3 other species; rubra and flammea cannot be named).

## Known issues

- Round-2 control bars were changed after the controls ran and before the real test was scored: the planted test
  could not show a gap because colors also find planted labels. `PREREG_r2.md` gives both versions.
- AOS photos and most Flickr photos are all rights reserved: used for analysis, not shown or shared. AOS records here
  omit exhibitor, photographer and award text.
- Scripts are as run and read photos, embeddings and model weights from local paths.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
