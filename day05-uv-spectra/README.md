# Day 5: does a flower's visible color carry its UV?

Day 3's model could not see a flower's UV pattern in an ordinary photo. This asks the question with
measured reflectance spectra instead of photos: how well do a camera's three colors, or the whole
visible spectrum, predict how much UV (300-380 nm) a flower reflects, and which one extra camera
filter would help most.

![pairs that match to us but not to a bee](figures/card1_pairs.png) ![one extra filter](figures/card2_filter.png)

The filter's 55% is measured against a simple linear fit of the camera's three colors. Against the best camera
model tried, the filter adds little (a median 0.036 to r; Known issues).

Rechecked on [Day 18](../day18-correction/): holds in a weaker form, for that reason.

## Data

| Set | Spectra | Source | How to get it |
|---|---|---|---|
| Savanna | 116 | Tunes et al. 2021, doi 10.3389/fpls.2021.618028, CC BY 4.0 | Digitized from the 55 supplement plots: `data/savanna_curves.csv` |
| FReD | 1,946 | Arnold et al. 2010, doi 10.1371/journal.pone.0014287 | `fred_fetch.py` (3 s per request) |
| Ishii 2025 | 676 | figshare item 25303339 | `DataSheet.xlsx` to `raw/extra/ishii2025/` |
| Dorin 2024 + Shrestha 2022 | 294 | doi 10.5061/dryad.fn2z34v2c; figshare item 21081025 | Unzipped to `raw/extra/dorin2024/`, `raw/extra/shrestha2022/` |
| New test: 6 Dryad sets | 8,559 | doi 10.5061/dryad.{8fh42, v41ns1rtq, 1k09d, 4pn6413, 6djh9w1gz, c47vc} | `dryad_fetch.sh` (needs a Dryad API key) |

Counts are after filtering: flower parts only, 300-700 nm, a GBIF family for the genus. In the new
test, species already in the other sets are left out (Ohashi 7,766, LeCroy 451, Kemp & Ellis 158,
Coetzee 103, Dalrymple 70, Shrestha 2016 11).

## Files

| Path | What it is |
|---|---|
| `digitize.py`, `synth_plots.R`, `synth_check.py` | Savanna plot digitizer and its accuracy check on synthetic plots |
| `spectra_fit.py`, `fred_fit.py`, `ishii_fit.py`, `more_fit.py` | Spectrum vs camera colors within each set, families held out |
| `band_fit.py`, `band2_fit.py` | Best one (and second) extra filter, each dataset held out in turn |
| `dryad_load.py`, `dryad_fit.py` | New-data test: everything chosen on the other sets first |
| `bee_hexagon.py`, `post_spectra_data2.py`, `flowers.R`, `post_spectra_*.R` | Figures and animations |
| `results/` | Logs and scores; `band_scores.csv`: per held-out set `xyz`, `band`, `spectrum` r, `gap_closed` |

## Methods

- Target: mean reflectance 300-380 nm. Camera colors: CIE 1931 XYZ from 420-700 nm. Spectrum: 28 bins
  of 10 nm, 420-700 nm. Filter: a Gaussian band (center 420-700 nm, width 10-80 nm) added to XYZ.
- Ridge regression on standardized inputs, penalty by inner cross-validation (scikit-learn).
- Within a set: families held out; 200 shuffles of the target as the null; family bootstrap (2,000)
  for intervals. Across sets: each set held out in turn; the filter is chosen on the training sets.
- The rules for each test were fixed before it was run, including the thresholds below.
- Bee view: honeybee color hexagon (Chittka 1992, doi 10.1007/BF00199331), receptors at 344, 436,
  544 nm (template of Govardovskii et al. 2000, doi 10.1017/S0952523800174036), D65 light, leaf background.

## Results

| Held out (r with measured UV) | Camera (XYZ) | XYZ + one filter | Spectrum |
|---|---|---|---|
| Savanna | 0.24 | 0.36 | 0.40 |
| FReD | 0.20 | 0.39 | 0.50 |
| Ishii 2025 | 0.43 | 0.53 | 0.63 |
| Dorin + Shrestha | 0.41 | 0.51 | 0.64 |
| New Dryad sets (pooled) | 0.51 | 0.63 | 0.64 |

- The filter picked was 480-490 nm (10 nm wide) in 3 of 4 held-out sets, and 480 nm when picked on all
  four for the new test. It closed a median 55% (46-71%) of the camera-to-spectrum gap; 97% on the new sets. A second filter
  added a median 0.02, under the 0.03 required.
- New sets: spectrum minus camera +0.12 (95% +0.004 to +0.22); filter minus camera +0.12 (+0.008 to +0.22).
- Within FReD: spectrum 0.54 vs camera 0.24 (+0.30, 95% +0.20 to +0.41). Within Ishii the camera did
  about as well (0.54 vs 0.57). FReD with center records dropped: +0.32; one record per species: +0.28.

## Known issues

- Camera colors are computed from spectra; no real photos were taken through the filter.
- Ohashi is 91% of the new-test spectra.
- FReD does not define its "calyx" label; the records read as the flower center, not sepals (6 of 164 green).
- Each spectrum is one measured spot: the figures color a whole flower from it, so they show no pattern.
- Camera r is from a linear fit of X, Y and Z. A cubic ridge on the same three numbers gives 0.15, 0.37, 0.66,
  0.46 and 0.62 (rows of the table) and 0.42 within FReD, so the spectrum's edge there is +0.12, not +0.30. The
  spectrum still beats the best camera model in every set (`audit/`).
- The filter's 55% and 97% of the gap are against that linear fit. Over the best of linear, cubic and boosted-tree
  camera models the filter adds a median +0.036 r; on the new sets it closes 15% of the gap between cubic XYZ and
  the best spectrum model. The 97% has a 95% interval of 37 to 190% (`audit/`).
- The second filter's median 0.02 depends on how it is picked. `band2_fit.py` picks it by family folds over the
  pooled training sets (gains 0.006, 0.010, 0.034, 0.063); picked by holding out each training set in turn, as the
  first filter is tested, it adds 0.006, 0.055, 0.028 and 0.063 (median 0.04, over the 0.03 bar). On the new Dryad
  sets a second filter adds nothing (−0.001 to −0.027).

## Run

`fred_fetch.py`, `fred_families.py`, `dryad_fetch.sh <set names>`, `dryad_load.py`, then the fit scripts in
the order of the Files table, then `post_spectra_data2.py`, `bee_hexagon.py`, `post_spectra_cards.R`,
`post_spectra_anim.R`. Python 3.12.13, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1, colour-science 0.4.7,
scipy 1.18.1, PyMuPDF 2.2; R 4.5.3, ggplot2 4.0.2.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
