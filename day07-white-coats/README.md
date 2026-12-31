# Day 7: one direction for white animals, learned from squirrels

Day 2 found white orchids by a direction in an orchid model's embedding. This asks the same of animals:
does the average white or pale (color-aberrant) gray squirrel minus the average normal one, in BioCLIP 2's image
embedding, also rank white robins, hawks, sparrows and crows above normal ones?

![Five species, a normal and a white animal each, and how often the white one ranks higher](figures/cover.png)

Rechecked on [Day 18](../day18-correction/): holds, a little lower against a fairer comparison (0.86, not 0.91; Known issues).

## Data

- Model: [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2) image embeddings, no training.
- Build and pilot set: iNaturalist project 4388 (aberrant coloration), field "Aberrant type", wild
  observations with a Creative Commons first photo (any CC license; analysis only), plus random
  research-grade normal photos (`data/manifest.json`). The direction w uses half the gray squirrels, split by observer.
- Test set: wild iNaturalist observations outside that project whose text says leucistic or albino,
  labeled by eye on contact sheets blind to scores before scoring (`data/labels_b.json`, sha256 in
  `labels_b.sha256`; Y = visibly white, N = looks normal, U = can't tell). Observers who built w are
  excluded.
- "White" means pale by eye, not a diagnosis: it may be leucism, albinism, or (in birds) the brown or ino
  mutations (van Grouw 2021, doi:10.25226/bboc.v141i3.2021.a5); no photo was diagnosed.
- Photos are not included; manifests list observation, photo, license and URL. Figures use only
  CC BY and CC0 photos, licenses checked live on iNaturalist.

## Results

| species | test white / normal | AUC of w |
|---|---|---|
| gray squirrel | 63 / 198 | 0.981 |
| American robin | 47 / 150 | 0.848 |
| red-tailed hawk | 46 / 150 | 0.982 |
| house sparrow | 45 / 150 | 0.925 |
| American crow | 30 / 150 | 0.853 |

Pooled within-species AUC 0.905 (95% CI 0.886 to 0.923). AUC = how often a white animal scores above a
normal one of its species; chance is 0.5. Melanistic (black) squirrels also score above normal ones on w (0.840).
A black direction b built the same way tells black from white (0.926), and w tells white from black
(0.969); cos(w, b) = 0.47. Details: `RESULTS.md` (pilot), `RESULTS_B.md` (test set), `RESULTS_C.md`
(white vs black), with the plans written before each run (`PREREG*.md`).

## Files

| Path | What it is |
|---|---|
| `scripts/00`–`10` | Pilot: project photos, embeddings, SAM 3 whiteness, checks, analysis |
| `scripts/11`–`13` | Test set outside the project: fetch, blind label sheets, analysis |
| `scripts/14_one_axis.py` | White vs black directions |
| `data/w.npy`, `b.npy` | The white and black directions (768 numbers each) |
| `data/emb*.npz` | BioCLIP 2 embeddings by photo id |
| `results*.json` | All numbers in the RESULTS files |
| `display/` | Photo choice for the figures (`pick_photos.py`, `bbox.py`, `choose2.py`, eye exclusions in `data/exclude.json`), live license check (`credits.py`), video (`coats.py`) and cover (`cover.py`) |
| `figures/`, `video/` | Cover, stills and the 37 s video; photos listed in `figures/credits.txt` |

## Known issues

- w is not purely "white": uncentered, it also ranks naturally white species high (egrets, swans). Scores are centered on each species' normal median.
- The test set keeps only visibly white animals; with the pilot's minor leucism included, AUCs are
  lower (crow 0.73).
- On these visibly white animals w does not beat a SAM 3 whiteness measure (0.903 vs 0.883, difference
  CI −0.011 to +0.050); in the pilot it did (+0.07 to +0.12).
- Scripts are as run and read photos and embeddings from local paths.
- Test whites come from a text search, test normals are random photos. Against normal-looking photos from the same
  search, w ranks whites higher with pooled AUC 0.856 (0.818 to 0.895; birds 0.81 to 0.94), about 0.05 below
  0.905 (`audit/`).
- The melanistic squirrels (0.840) are also flagged photos scored against random ones, and flagged normal-looking
  photos score above random ones too (0.65), so whether w responds to black coats is untested; white vs black
  (0.969) is not affected (`audit/`).
- Most of w comes without labels: the first principal component of the build photos (63% white), its sign set to
  match w, scores 0.843 pooled on the test set. Directions built from shuffled squirrel labels score 0.80 or more in
  11% of 1,000 draws; w beats 99.8% of them.

Jaret Arnold. Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
