# Transfer test results (PREREG_transfer.md; one real run, 2026-12-12)

Directions: C. purpurata form mean − species mean (OrchidCLIP), applied to 12,916 Flickr photos of 32 other
Cattleya/Laelia and 4 Phalaenopsis species, labeled by growers' form names. 123 (species, form) units.
Harness: within-species label shuffle → NULL (all A 0.44-0.52). Planted answer → TRANSFERS for the six lip forms;
flammea and striata UNCLEAR (every shuffled petal direction also scores A = 1.0), so the petal forms are BLOCKED.

## Pre-registered verdicts (OrchidCLIP; AUC form vs plain, same species; null = 200 purpurata label shuffles)

| form | units | A | 95% CI | null q95 | histogram A | verdict |
|---|---|---|---|---|---|---|
| alba | 36 | .958 | .941-.966 | .945 | .750 | TRANSFERS |
| coerulea | 31 | .855 | .836-.873 | .809 | .683 | TRANSFERS |
| rubra | 11 | .809 | .760-.846 | .664 | .706 | TRANSFERS |
| striata | 5 | .601 | .509-.728 | .541 | .525 | BLOCKED (scorer: TRANSFERS) |
| semialba | 23 | .797 | .762-.824 | .811 | .693 | UNCLEAR |
| flammea | 7 | .601 | .548-.701 | .650 | .605 | BLOCKED (scorer: UNCLEAR) |
| suave | 6 | .596 | .507-.642 | .777 | .591 | UNCLEAR |
| vinicolor | 3 | .507 | .446-.586 | .644 | .505 | DOES NOT TRANSFER |

Overall: SIGNAL (3 lip forms transfer). The shuffle null is high (mean .48-.79) because the species mean includes the
pigmented petal-labeled photos, so every lip direction carries a "paler flower" component (`audit/axis_mean.py`).
Against the best of four color models (`audit/audit_results.json`, `audit/trained_color.json`), the gain is coerulea
+.049 [.030, .074], alba +.004 [−.008, .012], rubra +.025 [−.014, .062].
A follow-up (`followup_one_coerulea/`; coerulea vs alba/semialba on held-out AOS plants, a different contrast) found
that in grayscale the coerulea direction falls to or below the best color-only models (post-hoc audit). For coerulea, the lead
over color models looks like better color reading; this was not tested on the contrast above.

## Post hoc (not pre-registered): nearest form
For each form-labeled photo, which of the 8 directions it moves furthest along (centered on its species' plain
mean). Recall per form vs the 95th percentile of the same with shuffled purpurata labels (100 shuffles).

| form | OrchidCLIP | null q95 | BioCLIP 2 | null q95 | histogram | null q95 |
|---|---|---|---|---|---|---|
| alba | .88 | .54 | .93 | .62 | .23 | .32 |
| semialba | .71 | .64 | .56 | .46 | .23 | .31 |
| rubra | .64 | .23 | .60 | .21 | .51 | .24 |
| coerulea | .54 | .40 | .54 | .45 | .22 | .31 |
| flammea, striata, suave, vinicolor | ≤ .19 | ≥ .26 | ≤ .21 | ≥ .29 | ≤ .25 | ≥ .24 |

Alba, semialba, coerulea and rubra are form-specific in both CLIP models and beat the whole-image histogram (rubra
only partly). Petal forms and the rare lip forms are not recovered.
Sanguinea has no test unit (no other species in the harvest is labeled sanguinea).

Files: results/transfer_real.json, harness_planted.json, harness_null.json, nearest_form_posthoc.json.
