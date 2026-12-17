# Day 1 audit: unfolding pressed *Lobelia* (fair-question review, 2026-12-16)

**Claims (README + X post "could Claude Code do it? ...mostly!")**
- C1: background remover alone reproduces 25 of 39 hand silhouettes (F1 ≥ 0.85); all 14 misses are bent on the sheet.
- C2: the pipeline reproduces 22 of 24 straight plants.
- C3: bent plants are 1 of 7 at the code's own fold angle and 5 of 7 with the angle left free (±30° per fold, tuned to the hand silhouette).
- C4: planted-fold controls are 9 of 12 cases, with the fold found within 1.5 cm in 3 of 3.

**Alternatives considered**
- C1: a 0.85 bar a wrong plant can clear; free placement landing on a sibling plant on the same sheet; "bent" labels assigned after seeing the scores.
- C2: "straight" is *defined* as cutout F1 ≥ 0.85 (run_all.py docstring); the root and tip are taken from the hand silhouette; the right comparison is the cutout baseline on the same 24.
- C3: the angle-free search uses the answer and could rescue any unfold (wrong hinge, wrong plant); the 1 own-angle pass may be the plant the pipeline was developed on; the bar may sit near the no-unfold baseline.
- C4: the "9 of 12" wording hides gates that failed.

**Tests** (CPU, copy of repo code in `day01-lobelia-silhouettes/`, project venv matching README versions; logs in `chainA.log` and `chainB.log`)
- Positive control: Boykinii1 rerun gave strict 0.750, angle-free 0.928, angle moved +14°. This exactly matches results/bent_plants.csv.
- Hinge moved along the stem, with the code's own angle kept and then the ±30° search: angle-free 3 cm off gave Boykinii1 0.811, Boykinii2 0.845, Puberula1 0.821, Glandulosa1 0.793, Paludosa1 0.690 (0 of 5 pass, against 0.808–0.981 published). At 1.5 cm off: 0.835, 0.865, 0.826 (1 of 3 pass). At the **code's own angle**, though, the misplaced hinge scored **higher** than the found hinge in 6 of 8 runs (e.g., Boykinii2 0.813 vs 0.765).
- Wrong hand silhouette with the ±30° search: Boykinii1↔Boykinii2 (same species, same sheet) gave 0.744 and 0.805. Puberula1↔Boykinii2 gave 0.496 and 0.491. Boykinii1 vs Spicata1 gave 0.559. Glandulosa1 vs Elongata1 gave 0.454. None pass.
- From existing files:
  - Wrong-sheet null (day01-cutout/out/null.csv): 0 of 195 reach 0.85, max 0.836.
  - 12 of 14 cutout misses have hand height ≥ 46 cm, taller than a sheet, so they are bent or in pieces regardless of eye judgment.
  - Siphilitica1 (61 cm, bent) passes cutout alone at 0.874 with no unfolding. The X post itself called this a wrong match.
  - Siphilitica1 was the pilot plant and the round 5–8 development plant (day02-unfold/out/round5–8_Siphilitica1.*). Puberula1 and Glandulosa1 were also pilot plants.
  - Planted-fold controls file ends `FAIL`: own-angle F1 was 0.609 and 0.873 for Canbyi1 and Cardinalis2, below the 0.90 gate, even though the true angle was known.

**Verdicts**
- C1 **HOLDS**, corrected to 24 of 39. The null tops out at 0.836, and the misses are tall plants. The README's 25 counts Siphilitica1, which is a bent plant matched with no unfolding.
- C2 **WEAKENED**. The straight set was selected by cutout F1 ≥ 0.85, so cutout alone scores 24 of 24 on it. The pipeline is 22 of 24 because of false folds on Berlandieri1 and Nuttalli3. It adds nothing on straight plants and slightly harms them.
- C3 own angle (1 of 7) **WEAKENED**. The one pass is the development plant, which already passes without unfolding. Held-out plants are 0 of 6. The strict score can't tell the found fold from one 3 cm off.
- C3 angle-free (5 of 7) **WEAKENED**. The search does not manufacture passes: wrong silhouettes are 0 of 6, and hinges 3 cm off are 0 of 5. So the fold location is real. But the angle comes from the answer, 3 of the 5 passes are pilot or development plants, and 1 of them passes without unfolding. Plants never used in development score 2 of 4 (Boykinii1 and Boykinii2).
- C4 **WEAKENED**. The run's own gates failed: own-angle reproduction is 1 of 3 even with a fold of known angle. "9 of 12" reports that failure as a success rate.
- Post headline ("...mostly!") **WEAKENED**. Code alone unfolds 0 of 6 held-out bent plants. With the hand's angle supplied (±30°), it unfolds 5 of 7.
- **UNTESTED**: whether the hand's straightening angle is arbitrary, which is what the README uses to justify the angle-free score. To settle it, re-straighten 3 bent plants by hand blind to the code. If two hand versions differ by about 15–30° per fold, the angle-free score is fair. If they agree to within about 5°, the own-angle score is the honest one.
