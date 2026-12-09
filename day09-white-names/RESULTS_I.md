# PREREG I results: a trained adapter on the axes that hurt

Controls pass (after the pre-score amendment to control 1): in-sample top-1 after training 1.00 on every axis;
shuffled labels −.18 [−.20, −.16] (≤ .05 needed); normal top-1 .81.

Main test, species the adapter never saw (5 folds over 66 species):

| axis | gap | gain [95% CI] | verdict | same species, new observers (reported only) |
|---|---|---|---|---|
| white | .14 | .10 [.05, .16] | FIXES | .34 |
| dead | .10 | −.03 [−.07, .01] | NO HELP | .20 |
| female | .08 | .04 [.01, .08] | UNCLEAR | .11 |
| tracks | .45 | −.14 [−.18, −.10] | NO HELP (worse) | .37 |
| eggs | .33 | −.44 [−.49, −.39] | NO HELP (worse) | .31 |
| bones | .34 | −.36 [−.41, −.31] | NO HELP (worse) | .29 |

Harm on held-out species' normals: HARMS, drop .065 [.055, .074] (710 lost, 299 gained; deer 297 of the lost).
Same species, new observers: normals improve by .13, but the adapter was trained on those species, so this is not a
harm test.

Reading: the adapter learns which species each form belongs to, not how to see past the form. On species it was
trained on it closes most of each gap for new observers; on unseen species it sends eggs, bones and tracks to the
species it was trained on (eggs .60-.82 → .00-.10 for cardinal, finch, bluebird, wren, robin) and shifts normals
too. Only white coat transfers to unseen species. Trained on 66 species here; a far larger training set was not tested.

Files: `PREREG_I.md` (with amendment), `scripts/06_adapter.py`, `results_i.json`.
