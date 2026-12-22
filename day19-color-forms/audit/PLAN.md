# Day 19 audit plan (written 2026-12-21, before any new model is scored)

Trigger: Day 11's audit found its whole-crop color histogram too weak a bar; Day 19 uses the same one. User: "Do the audit yes."
Goal: decide whether "the image model beat colors alone in 36 of 39, by 10 points or more in 28" can be posted.

Same training photos, test photos, leakage drops, units, class lists and plant bootstrap (2,000) as the shipped scorers.
Only the color model changes.

## Color bars
- A. Day 11 audit model, unchanged: flower pixels only (V >= .18, green removed), 18x4x4 HSV histogram of crop + center
  box, square root, RBF SVM (C = 10, gamma = scale, balanced).
- B. Picked per species by 3-fold CV (photographers as groups) on the Flickr training photos, never on test photos.
  Features: flower; flower + 8 color scalars; whole crop; whole crop + 3x3 grid; all of them. Models: RBF SVM with
  C = 1, 10, 100; the shipped PCA + logistic recipe.
- C. Upper bound: the single feature + model pair from B with the best mean score on the test photos themselves.
  Biased toward color on purpose; reported, not used for the verdict.

## Verdict, for each of: round 1 named forms (9), round 2 named forms (4), form vs typical (30)
Gain = mean over species of (image model - color bar), balanced accuracy.
- HOLDS: 95% CI above 0 against A and B, and at least half of the shipped gain is left against both.
- WEAKER: CI above 0 against at least one bar, but not HOLDS.
- FAILS: CI reaches 0 against both.
Also recount "beats colors" and "by 10 points or more" over the 39 species, and count species whose own CI excludes 0.

## Controls, before the real scoring
- The shipped image-model and histogram calls are reproduced exactly (`preds_real.csv`, both rounds).
- Planted (test photo swapped for a training photo of its class): image model and both bars >= .8.
- Null (training labels shuffled): image model and both bars <= mean guessing rate + .05.

## Side check
- Stock BioCLIP 2 in place of OrchidCLIP: OrchidCLIP was fine-tuned on orchid photos and could have seen test photos
  or form names; BioCLIP 2 was not fine-tuned here.

## Amendment, 2026-12-21, after round 1 ran and before round 2 or any summary was seen
One shipped histogram call (round 2, *C. intermedia* 40203, true label "pattern") reads "concolor" here and "flammea"
as shipped. It depends on the number of math threads (1-2 vs 8-24, `diag_repro.py`) and is wrong both ways, so no score
changes. The exact-match check now allows that call only.
