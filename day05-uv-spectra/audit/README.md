# Audit: day05-uv-spectra (2026-12-16)

**Claims as posted**
- C1. A camera's three colors predict floral UV poorly (held-out r 0.20-0.51); the visible spectrum predicts it better (0.40-0.64; within FReD +0.30).
- C2. One extra filter (480-490 nm, 10 nm wide) closes a median 55% of the camera-to-spectrum gap on unseen sets, and 97% on the new Dryad sets (card 2: "closes half the UV gap").
- C3. A second filter adds little (median +0.02). C4 (card 1): some pairs that match to people differ to a bee. This is labeled as the 4 most-separated of 12 pairs, so it is an illustration, not a rate.

**Alternatives considered**
1. Model capacity: "camera" is 3 numbers through a *linear* ridge, while the spectrum gets 28 linear inputs. Hue is nonlinear in XYZ, so the gap may come from the linear readout and not from missing information.
2. CIE XYZ is a human observer, not a camera.
3. The 97% figure is a ratio of two small differences (0.12/0.12) on data that is 91% Ohashi, so it may be noise.
4. The spectrum's 420-450 nm bins sit next to the UV band. The study partly tested this: from 450 nm, FReD keeps 2/3 of the gain.
5. The four old sets share species, so leave-one-set-out leaks. This affects both arms. Not tested.
6. The picked band ranked 14-34 of 116 on each held-out set (from the study's own band_scores.csv), so the 480 nm band is not uniquely good.

**Tests** (scripts and logs in `day05-uv-spectra/`; same splits, data loaders and seeds as the study)
- Positive control: every published ridge r reproduced exactly: XYZ/band/spectrum 0.242/0.356/0.403 (Savanna), 0.204/0.388/0.497 (FReD), 0.435/0.525/0.628 (Ishii), 0.409/0.515/0.640 (Dorin+Shrestha), 0.514/0.633/0.637 (Dryad). Also within FReD 0.239/0.538, and the Dryad interval +0.004 to +0.224.
- T1 capacity (`capacity_test.py`). The same 3 XYZ numbers through a cubic ridge give held-out r of 0.150 / 0.370 / **0.663** / 0.463 / **0.619** (Savanna, FReD, Ishii, Dorin, Dryad). The cubic alone closes a median 40% of the published gap on the old sets (-57%, 57%, 118%, 23%) and 85% on Dryad, with no filter. Against the best 3-channel model, the filter adds +0.114 / +0.018 / +0.036 / +0.078 / +0.014 r (median +0.036). On Dryad, cubic XYZ reaches 0.619 against 0.633 for the filter. The spectrum still beats the best camera model in every set (+0.21 / +0.17 / +0.02 / +0.17 / +0.09; boosted trees on the spectrum reach 0.455-0.711). Within FReD (10 family folds), cubic XYZ gives 0.418 against 0.538 for the spectrum, so the gap is +0.12 rather than +0.30. Caveat: picking the best of 2-3 models per set is post hoc, but it was done the same way for both arms.
- T2 camera curves (`camera_test.py`). Swapping XYZ for measured Nikon 5100 or Sigma camera curves moves camera r by at most 0.03. Ruled out.
- T3 gap-ratio interval (`gap_ci.py`, family bootstrap of the study's Dryad predictions). Gap closed 0.97, 95% interval **0.37 to 1.90**. On Ohashi alone, the spectrum's edge over the camera has an interval that includes zero (-0.021 to +0.226).

**Verdicts**
- C1, spectrum beats camera: **HOLDS**. It wins in all 5 held-out sets even when the camera gets a nonlinear model.
- C1, camera r 0.20-0.51 and +0.30 within FReD: **WEAKENED**. These are linear-readout numbers. A cubic model on the same 3 channels gets 0.37-0.66 in 4 of 5 sets, and the FReD gap shrinks to +0.12.
- C2, filter closes 55% / 97% of the gap: **WEAKENED**. The "gap" mostly measures the linear camera model. A flexible 3-channel model gets most of the filter's gain (median filter increment +0.036 r). The 97% figure has a 0.37-1.90 interval, and against cubic XYZ the filter closes only 15% of the remaining Dryad gap.
- C3, second filter adds little: **UNTESTED**. To settle it, rerun band2_fit with a nonlinear baseline and model.
- C4, bee-vs-human pairs: **HOLDS as an illustration**. The caption states the selection, and no rate is claimed.
