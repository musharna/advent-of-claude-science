# Adversarial audit: one coerulea, real run (2026-12-19)
Scripts beside this file (`core.py` = the scorer's loading code copied unchanged; `a*.py` → `a*.log`). PREREG and score
hashes match `PREREG.sha256`. `a1` reproduces every per-species A in `results/real.json` exactly.

## Verdict: WEAKENED
The prereg verdict BEYOND COLOR is computed correctly, and no leak or photo confound explains it. But the win comes
from coerulea vs **alba**: 5 of the 8 targets have no semialba plants. On the matched foil, coerulea vs semialba (both
have colored lips), the gap over color is not shown. Stated narrowly, the claim holds: "beats these flower-pixel
features". The broad claim, "beyond flower color", is not supported.

## 1. Flickr .77 vs AOS .97 is mostly not like with like (`a3`)
- The .767 in the question audit came from a different direction: coerulea minus **plain**, made orthogonal to alba.
  The prereg direction is coerulea minus light. The exact scorer rule on held-out Flickr photos gives **.911**
  (14 species), with flower_hist .853 and blue-violet .742. That is the same order as on AOS, so there is no
  contradiction.
- What is left of the gap (.90 on Flickr for the 8 targets vs .975 on AOS) fits cleaner labels and per-plant
  averaging. Per photo, AOS gives .968.
- By subset on Flickr (8 targets): alba .994 vs hist .914; **semialba .769 vs hist .790**.

## 2. Light class split (`a1`, `a9`; bootstrap as prereg, 2,000 resamples)
The light class is 66 alba + 55 semialba plants, but semialba appears only in mossiae (31), walkeriana (18) and
warscewiczii (6). The other 5 targets are alba only, and every one of them has A = 1.000.
| contrast | species | OrchidCLIP | flower_hist | blue-violet | Flickr color LR | Δ CI (prereg bar) | Δ CI (bar + LR) |
|---|---|---|---|---|---|---|---|
| vs alba | 7 | 1.000 | .920 | .778 | .900 | [.034, .132] | [.034, .125] |
| vs semialba | 3 | .922 | .788 | .664 | .906 | [−.002, .260] | [−.067, .103] |
On coerulea vs semialba the prereg rule reads NOT SHOWN. The gap over a color model trained on Flickr is .016. Coerulea
vs alba is a contrast that the eye settles by color (alba is white), so its 1.000 vs .92 measures how weak the
pixel instrument is, not something beyond color.

## 3. Confounds in the AOS photos (`a4`, `a4_plants.tsv`)
- Metadata and style barely separate the classes. Within-species AUC: award year .59, photos per plant .58, width
  .54, border brightness .48, border saturation .55. The classes look alike by country (US 63/69) and award type.
- The OrchidCLIP A holds within strata: US only .947, year ≥2015 .963, year <2015 .989, dark background .977,
  one photo per plant .975, AM/HCC/FCC only .966.
- Within species and class, the score is uncorrelated with style (median Spearman: border V −.08, S +.05, year
  +.06, width +.12).
- Cultivar duplicates: only blank and "HF…" cultivar names map to more than one plant.
- Spot check (item 6): 2 of 15 light plants are whole-exhibit shots. Dropping exhibit and medal awards gives .974. No
  confound found.

## 4. Leakage (`a5`, `a5b`)
- By construction, w_t uses no photo of species t. AOS→Flickr nearest-neighbor cosine: max .965, median .941; Flickr
  walkeriana across different photographers has a median NN of .936, so this scale is compressed.
- No AOS photo has a dHash ≤ 6 match among its 5 nearest Flickr neighbors (minimum Hamming distance 8). The gap
  between the 1st and 2nd NN is at most .036, so no outlier stands out as a copy.
- Dropping every plant with a photo > .90 leaves 3 species, all at A = 1.0. No sign of leakage.

## 5. Is the color bar fair? (`a2`, `a8`)
- The sign of red-magenta is backwards only on alba: −red-magenta scores .13 vs alba and .48 vs semialba.
  +red-magenta (`s_red_magenta`) scores .759, which is still below .874. Fixing the sign would not have changed the
  bar.
- Missing from the prereg: every flower-pixel scalar with its sign taken from Flickr. The best is Ssin at .784.
- Stronger color models (Flickr sources, t left out): LR on the 586 flower features .886, on the 8 scalars .863, on
  whole-image HSV histograms .900 / .871 (global / grid). AOS-internal leave-one-plant-out color oracle: .919 (histogram)
  and .774 (scalars). None reaches .975, so the pooled win survives every pixel model tried.
- Stock BioCLIP 2 under the same rule scores .976. The effect is generic to CLIP-type embeddings, not specific to
  OrchidCLIP.
- Color vs non-color inside the embedding (`a6`, jobd 11449; orig reproduces `emb_family`, cosine min 1.000):
  the same Flickr directions on grayscale AOS photos give .822 overall (alba .904, semialba .717); on blurred photos
  .908 (alba .962, semialba .790). Without color the semialba contrast falls from .922 to .717, so color does most
  of the work there; on alba, grayscale (lightness/shape) still gives .90.
- Harness (`results/`): null NO SIGNAL 97/100, BEYOND COLOR 0; planted answers read as specified.

## 6. Labels by eye (`a7_contact.py`; 15 per class, seeded; sheets kept in /tmp and deleted)
- Coerulea: 11 of 15 clearly blue or slate. Doubtful: mossiae "Mothers Finest" (white, yellow lip) and "Juan Pablo"
  (cream-pink); lueddemanniana "Saki" and "Krull's Moody Blues" (magenta-purple lip, close to semialba).
- Light: 14 of 15 fit; P. violacea "Jayne Garrison" (alba) has a lavender flush. Exhibit shots: see item 3.
- This label noise works against the model, so it cannot inflate A.
