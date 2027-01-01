# Audit: day11-purpurata-forms (2026-12-16)

## Claims as posted
1. Flickr-trained OrchidCLIP classifiers name growers' forms on held-out award/show/garden plants: balanced accuracy (BA) .76 lip color (8 forms), .75 petal, .69 *intermedia* color, .92 *intermedia* pattern, all far above chance.
2. This goes beyond color: OrchidCLIP beats a color histogram by +.38 / +.15 / +.44 / +.44 (the pre-registered PASS gate).
3. Pre-registered verdict: CONFIRMED for both species (needs color PASS + at least one pattern PASS, each judged on Δ vs the histogram).

## Alternatives considered
- Strawman baseline: the color histogram covers the whole 224 px crop, so the black AOS backdrops and green leaves dominate it. It gets purpurata alba right only 40% of the time and intermedia alba 9% (1/11), so it can't recognize a white flower.
- Linear-on-histogram handicap: a PCA + logistic model on joint HSV bins is a weak color model. A nonlinear model on flower pixels is the fairer "color can do this" bar.
- Easy-class averaging: slate, carnea and alba are visually obvious, and the hard grower calls (rubra, sanguinea, roxo) could be carrying none of the .76.
- Domain/source confound (AOS studio shots on black vs Flickr). CAOB+SI scores are lower but still above chance. Not pursued further.
- Text in the photo (show placards a CLIP model could read): the CAOB/AOS photos checked had no visible text, and CAOB scores below AOS. Ruled low.

## Tests (scripts: `day11-purpurata-forms/`; cwd = working-data dir, read only; plantcad2 env, heavy-run 4G)
- Positive control: refit with the original settings reproduces the published confusion matrices exactly (asserted) for OrchidCLIP and the histogram on all 4 axes. Lip color BA is .757 / .379, as published.
- Fairer color baseline, set once before scoring: an 18×4×4 HSV histogram over flower pixels only (dropping V<.18 and green hue 65-170° with S≥.2), whole crop plus a center box. It was scored with (a) the original PCA + logistic and (b) an RBF SVM (C=10, gamma=scale, balanced, Hellinger), no tuning. A gradient-boosting try hit the walltime before scoring anything, so no result was seen from it. Same training rows, same test rows, plant bootstrap of 2,000.

| Axis | OrchidCLIP | Old hist | Flower-hist linear | Flower-hist SVM | Δ OrchidCLIP − SVM [95% CI] |
|---|---|---|---|---|---|
| purpurata lip color | .76 | .38 | .46 | .53 | +.23 [+.12, +.33] |
| purpurata petal | .75 | .60 | .55 | .61 | +.14 [−.05, +.30] |
| intermedia color | .69 | .25 | .32 | .72 | −.04 [−.21, +.15] |
| intermedia pattern | .92 | .48 | .56 | .68 | +.25 [+.16, +.33] |

- Easy vs hard lip colors (OrchidCLIP): .89 BA on the 5 easy forms, .53 on rubra/sanguinea/roxo. 90% of the hard-form photos are called one of those three, so within that group the model is right about .59 of the time, against 1/3 by chance. The flower-hist SVM scores .40 on the hard three.
- Under the pre-registered rule with the SVM color bar: purpurata color passes and petal does not (its CI crosses 0), so purpurata is UNCLEAR, since lip pattern is untestable. Intermedia color does not pass, so intermedia is UNCLEAR too.

## Verdicts
- Claim 1 (forms recognized above chance on held-out plants): HOLDS. All four BAs reproduce and sit far above chance. The hard forms are weaker (.53) but still above chance.
- Claim 2 (gain beyond color): WEAKENED. It holds for lip color (+.23) and intermedia pattern (+.25). For petal the CI crosses 0. For intermedia color it FAILS: a flower-pixel color SVM ties OrchidCLIP (.72 vs .69).
  With only the two tested names on offer (`two_choice.py`, post hoc), OrchidCLIP gets all 48 *intermedia* color photos right and the SVM .81, or .86 refit on the two (gain CIs .035 to .319 and .035 to .238), so the tie comes from the four untested names.
- Claim 3 (CONFIRMED for both species): WEAKENED. It rests on a whole-image histogram that can't see a white flower. Against a fair color bar, both species come out UNCLEAR under the study's own rule.
