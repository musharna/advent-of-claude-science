# Audit: day03-bee-uv (fair-question review), 2026-12-16

**Claims as posted**
1. A U-Net trained on 45 Commons visible/UV pairs does not draw flowers' UV patterns: visible brightness beats it (median r in flower: A 0.27 vs 0.38, 11/13; B 0.43 vs 0.50, 30/45).
2. Title framing: "can a model see a flower's UV pattern in an ordinary photo?" Answer given: no.
3. Color-based kNN/ridge add nothing beyond brightness on real UV (partial r 0.02).

**Alternatives considered**
- Scale: pixel r at 256 px rewards fine shading and texture that visible and UV share, while the bee-relevant pattern is coarse. A smoother U-Net could lose on detail and still win on pattern.
- Mask: gaps, stems, or background inside SAM masks are dark in both bands, which inflates brightness r.
- Bar: the U-Net alone has to beat brightness, but partial r +0.12 in B (33/45) says it carries extra signal. A brightness+U-Net combination might beat brightness.
- Test A is unfair to any learned model: UV = camera red channel (uv4plants) vs mean of the false-color panel (Commons). The untrained brightness baseline doesn't pay for that domain shift.
- Sample size: n = 45. The gap to brightness shrinks with n (-0.12/-0.11/-0.07 at 12/23/45), so "a model" in the title is broader than "this U-Net at n = 45".
- Overlap: Campanula and Viola are in both training and Test A, which inflates A in the model's favor.

**Tests run** (saved predictions in `~/advent-work/day02-bee-uv-img/out/`, CPU only; scripts in `day03-bee-uv/`)
- Positive control: recomputed per-photo r from `data.npz` + `pred/` matches published `scores.csv` to within 0.0005 (A U-Net 0.27, brightness 0.38; B 0.435 vs 0.50).
- Scale split (blur inside the mask, sigma 4/8/16 px; coarse = blurred, fine = residual). Brightness wins at every scale. Coarse sigma 8: A 0.42 vs 0.56 (U-Net wins 2/13), B 0.56 vs 0.58 (21/45). Fine: B 0.31 vs 0.41 (4/45).
- Mask eroded 6 px: A 0.41 vs 0.55 (5/13), B 0.43 vs 0.51 (16/45).
- Fixed equal-weight z(U-Net)+z(brightness), no fitting: A 0.36 vs 0.38 (3/13), B 0.52 vs 0.50 (26/45, sign test not significant).
- Bullseye (center minus rim) across flowers, post hoc, one of about 10 metrics I tried:
  - A: U-Net r 0.76 vs brightness 0.49; bootstrap 95% CI of the difference +0.06 to +0.60; mean |err| 0.35 vs 0.64, constant prior 0.57.
  - B: 0.60 vs 0.65, CI -0.22 to +0.14, so the A result does not replicate under the genus hold-out.

**Verdicts**
- Claim 1: HOLDS. No fairer scale, mask, or combination flips it. The only pro-model signal is a post hoc coarse bullseye result in A (n = 13, genus overlap) that is absent in B.
- Claim 2: UNTESTED beyond this U-Net at n = 45. Settle it on a GPU: rerun Test B's learning curve with roughly 150-300 genus-diverse pairs (Kennard has more on Flickr, plus other UV photographers). It also needs a Test A whose UV target matches the training band.
- Claim 3: HOLDS (not rerun; already has planted-rule and shuffled-color controls).
