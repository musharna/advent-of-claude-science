# Day 3: can a model see a flower's ultraviolet pattern in an ordinary photo?

Bees see ultraviolet (UV); people don't, and many flowers carry UV patterns, such as dark centers,
that are invisible to us. This trains a model on flowers photographed in both visible light and UV
and asks whether it can draw the UV pattern of flowers it has not seen.

![flowers as we see them, their real UV and the model's guess](figures/answer.png)

Rechecked on [Day 18](../day18-correction/): holds, for this model trained on 45 photos. Plain color does as well as brightness or
better.

## Data

- 48 visible/UV/IR comparisons by Dave Kennard, Wikimedia Commons, Category:Ultraviolet images of
  flowers (39 CC BY-SA 3.0, 8 CC BY-SA 4.0, 1 CC BY 3.0), 43 genera. UV = mean of the false-color
  panel's R, G, B.
- 13 visible/UV-A pairs by Lasse Ylianttila, uv4plants.org (CC BY-SA 4.0), UV = camera red channel.
- `fetch_photos.py` downloads the 74 files and checks `md5_photos.txt`. Category files left out
  (single images, fluorescence, a rendering, a fern, duplicates, a pair from different views) are
  listed in `SKIP` in `make_pairs.py`. The figures contain the photos and are CC BY-SA 4.0.

## Files

| Path | What it is |
|---|---|
| `make_pairs.py`, `masks.py` | Panels split and aligned (OpenCV); flower masks (SAM 3, prompt "flower") |
| `train.py`, `verdict.py` | Model, tests, baselines, controls; the rule below |
| `question_fig.py`, `answer_fig.py`, `results_fig.R` | The figures |
| `results/pairs.csv` | One row per pair: `source`, `genus`, `align_before`, `align_after`, `license`, `author`, `page` |
| `results/scores.csv` | One row per test photo and run (`A`, `B0`-`B4`, `planted*`, `shuffled*`): Pearson r inside the flower for `unet`, `brightness`, `color_only`, `position_only` |
| `results/summary.txt` | Verdicts, controls, alignment per pair |
| `explore*.py`, `partial_r.py`, `results/checks/` | Checks below; same columns as `scores.csv`, plus `variant`, `seed`, `frac` (share of training photos) and `*_bullseye` (center minus rim) |

## Methods

1. Visible aligned to UV (ECC, affine); pairs kept if edge maps correlate 0.3 or more after
   alignment: 45 of 48 Commons, 13 of 13 uv4plants.
2. 256 px crop around the flower mask. Target: UV brightness standardized within the mask, so the
   score is the pattern, not overall brightness, which differs with exposure.
3. U-Net, ImageNet ResNet-18 encoder (torchvision); squared error in the mask; flips and 90° turns;
   1500 steps of 8, AdamW, one-cycle learning rate 3e-4, seed 0.
4. Test A: train on Commons, test on uv4plants. Test B: Commons, 5 folds, genus held out.
5. Baselines: visible brightness; per-pixel linear fit of UV on R, G, B; mean UV by distance from
   the flower's center.
6. "Sees UV patterns" if median r is 0.5 or more, 0.1 above every baseline, and beats every baseline
   on 9 of 13 photos (A) or two thirds (B); "does not" if less than 0.1 above the best baseline.
   Controls: a planted target (blur of blue minus red) learned to median r 0.8; UV shuffled among
   training photos at most the position baseline plus 0.05.

Python 3.12.13, torch 2.11.0, torchvision 0.26.0, transformers 5.25.1, OpenCV 5.1.0, numpy 2.5.5,
scipy 1.18.1, pandas 3.1.2, Pillow 13.0.0; R 4.5.3, ggplot2 4.0.2.

## Results

| Median r inside the flower | Model | Brightness | Color only | Position only |
|---|---|---|---|---|
| A: other photographer (13) | 0.27 | 0.38 | 0.35 | 0.03 |
| B: genus held out (45) | 0.43 | 0.50 | 0.45 | 0.08 |

Does not: brightness alone beat the model on 11 of 13 photos in A and 30 of 45 in B. Planted target
learned (0.93); shuffled UV -0.01. In A the model beat every baseline on two yellow daisy-like
flowers (r 0.78, 0.73). Per flower: `figures/model_vs_brightness.png`.

## Checks chosen after the result

- Seeds 0-2: model median r 0.27-0.29 (A), 0.42-0.45 (B). Starting from brightness and learning a
  correction: 0.45 vs 0.38 in A but better on only 6 of 13; 0.42 vs 0.50 in B. Random lighting in
  training, a frozen encoder, or test A blurred to the Commons resolution: no gain.
- More photos (B, 12 / 23 / 45 training photos): gap to brightness -0.12 / -0.11 / -0.07, or
  -0.08 / -0.06 / -0.03 when starting from brightness.
- Planted rule (UV = brightness, with a dark center on yellow flowers): the U-Net does not learn it
  from 45 photos (r 0.84 vs brightness 0.89); kNN and ridge models that predict each flower's
  center-to-rim UV profile from its colors do (0.99). On the real UV they add nothing beyond
  brightness (partial r: ridge 0.02 in A and B, kNN −0.07 in A and 0.01 in B), the same as with the colors
  shuffled.
- Beyond brightness (partial r, brightness regressed out of prediction and UV): U-Net +0.12 in B
  (above 0 on 33 of 45), +0.06 in A (9 of 13).

## Known issues

- The alignment cutoff can drop flowers whose UV looks least like their visible photo (dropped:
  *Aquilegia*, two *Chrysanthemum*).
- The score ignores overall UV brightness: a flower dark all over in UV (the primroses in A) is
  scored on its faint pattern.
- *Campanula* and *Viola* are in both the Commons training set and test A.
- The camera's UV band is not a bee's UV receptor; JPEGs, not calibrated reflectance.
- `*_added` in `results/checks/round2_scores.csv` and `round3_scores.csv` ("added-pattern r" in
  `round3_summary.txt`) overstates what a prediction not built on brightness adds beyond it (pure
  noise scores about 0.4); use `results/checks/partial_r.csv`.
- "Does not" is the answer for this U-Net trained on 45 pairs, not for models in general: the gap to brightness
  narrows with more training photos, and a model trained on more pairs, tested on a matching UV band, is untested
  (`audit/`).
- The Color only column fits raw R, G and B pooled over photos. Standardized within each photo first, the same
  linear fit scores median r 0.58 in A (brightness 0.38; better on 10 of 13) and 0.51 in B (brightness 0.50), so
  color alone beats brightness in A and the model trails both.
- The U-Net's partial r beyond brightness (+0.12 in B, +0.06 in A) falls to 0.05 in B (above 0 on 30 of 45) and
  0.00 in A when per-pixel color, blurred brightness and edges are also regressed out.

## Run

`python fetch_photos.py`, `make_pairs.py`, `masks.py`, `train.py`, `verdict.py`, then the figure
scripts. `masks.py` and `train.py` need a CUDA GPU (about 10 minutes on an RTX 5090) and access to
the gated `facebook/sam3` weights on Hugging Face. Model scores can differ slightly between GPUs.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
