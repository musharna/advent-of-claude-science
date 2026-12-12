# RESULTS confirm: Flickr-trained form classifiers on judged, held-out plants (2026-12-12; plan in PREREG_confirm.md)

**Verdict (pre-registered, with Amendment 1 written before scoring): CONFIRMED for *C. purpurata* and *C. intermedia*.**
All four testable axes PASS with OrchidCLIP; lip pattern is untestable (anelata is the only form with ≥ 5 plants).

Training used the U2b rule-B Flickr rows, unchanged. Testing was done once, on 477 photos labeled by AOS judges, CAOB
podium captions and Smithsonian Gardens records. No test plant shares a clone name with any Flickr photo, and no test
photo is a hash duplicate of one.

BA is macro recall over the evaluated classes, while the model predicts over all of its training classes. The 95% CI
comes from a plant-cluster bootstrap. Δ is OrchidCLIP minus the global HSV histogram trained on the same rows.

| axis (eval classes / trained) | photos / plants | OrchidCLIP BA | Δ vs histogram | BioCLIP 2 | histogram | U2b rule-B (Flickr CV) |
|---|---|---|---|---|---|---|
| *purpurata* lip color (8 / 12) | 195 / 133 | 0.76 [0.67, 0.83] | +0.38 [+0.26, +0.48] | 0.69 | 0.38 | 0.69 |
| *purpurata* petal (3 / 3) | 111 / 81 | 0.75 [0.63, 0.84] | +0.15 [+0.02, +0.31] | 0.58 | 0.60 | 0.58 |
| *intermedia* color (2 / 6) | 48 / 30 | 0.69 [0.46, 0.89] | +0.44 [+0.18, +0.71] | 0.62 | 0.25 | 0.71 |
| *intermedia* pattern (2 / 3) | 127 / 82 | 0.92 [0.87, 0.97] | +0.44 [+0.34, +0.56] | 0.82 | 0.48 | 0.64 |

**Controls.**
- Species positive control: 0.993 on 806 photos.
- Shuffled training labels give test BA at the label-blind level (excess −0.004 to +0.017), and every real BA is above the shuffle 95th percentile.
- Harness before scoring: the planted run gave SIGNAL and the null run passed no axis.

**Caveats.**
- Petal is the weakest pass. Against the 3×3 grid histogram its Δ CI touches 0 (+0.12 [−0.01, +0.24]), and BioCLIP 2 does not beat the histogram. U2b showed the same pattern.
- *intermedia* color has only 7 alba plants, so its CI is wide.
- Scores are higher on AOS studio photos than on CAOB/SI (lip color 0.81 vs 0.70, petal 0.90 vs 0.61). For lip color the histogram scores worse on AOS (0.32 vs 0.56), so that gain is not a shared background effect. For petal the histogram also rises on AOS (0.63 vs 0.52).
- Plant-weighted BA matches photo BA (0.72–0.92).

**Recall and confusions (OrchidCLIP).**
- Lip color recall: slate 1.00, carnea 0.97, alba 0.93, russelliana 0.88, semi-alba 0.69, then roxo, rubra and sanguinea at 0.53 each.
- The same Flickr confusion holds: rubra and sanguinea swap (9 and 17 photos). Roxo goes to slate or semi-alba.
- Petal recall: venosa 0.89, flammea 0.73, striata 0.62. Both flammea and striata lose about 12 photos each to venosa.
- *intermedia*: aquinii 0.96, orlata 0.89, alba 0.73, coerulea 0.65 (9 coerulea predicted amethystina).

**Descriptive (`scripts/secondary_confirm.py`).**
- Anellata (9 photos, 5 plants): 8 predicted anellata, 1 oculata. There are no argolão test photos.
- AOS *intermedia* "Flamea" rows are scored as aquinii (U2b class): 22/23 predicted aquinii, vs 24/25 for "Aquinii" rows. The model does not separate the two names.
- Marginata (7 photos, 3 plants): orlata 3, marginata 2, aquinii 2. Merged orlata+marginata recall is 0.93.
- Classes with fewer than 5 plants: vinicolor 6/7 correct, tipo 2/2.

**Deviations.** Amendment 1 changed two things before any real photo was scored: the K-shuffle reference became each
run's label-blind BA, and the planted harness now plants the label in the CLIP features only. The reasons are in
PREREG_confirm.md. Scoring ran once, as job 10814. Files: `results/results_confirm.json`, `scripts/score_confirm.py`,
`scripts/secondary_confirm.py`. Embeddings are in `data/emb_confirm.npz` (job 10807).
