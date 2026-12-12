# RESULTS: grower form names in *Cattleya purpurata* vs vision-model geometry (pilot U2, 2026-12-10)

**Verdict: SIGNAL (pre-registered rule) for lip color, robust. The two pattern axes pass the pre-registered test, but a
post-hoc same-plant check could not confirm them, so treat them as UNCLEAR.**

Data: Flickr titles, 16,884 unique photos searched. After hybrid, other-genus and illustration filters, 2,903 photos
(2,245 *C. purpurata*, 658 *C. intermedia*) were downloaded and embedded, all licenses. 71 near-duplicates were collapsed
(32 of them across owners), leaving 435 photographer groups. Splits are always by photographer. BA = macro balanced
accuracy, with 95% CIs from a photographer-cluster bootstrap. Δ = model BA minus a color-histogram baseline (global HSV,
same 224 px crop). OrchidCLIP = the app's fused v8 + v9cw05 embedding.

| axis (classes) | n / groups | OrchidCLIP BA | Δ vs histogram | BioCLIP 2 BA | histogram BA | shuffled |
|---|---|---|---|---|---|---|
| lip color (11) | 1,519 / 294 | 0.74 [0.70, 0.77] | +0.34 [+0.30, +0.38] | 0.64 [0.58, 0.69] | 0.40 | 0.09 (chance 0.09) |
| petal pattern (3) | 518 / 106 | 0.57 [0.52, 0.62] | +0.12 [+0.04, +0.19] | 0.52 [0.49, 0.57] | 0.45 | 0.33 (chance 0.33) |
| lip pattern (3) | 145 / 30 | 0.92 [0.83, 0.98] | +0.54 [+0.44, +0.65] | 0.74 [0.63, 0.84] | 0.38 | 0.32 (chance 0.33) |

Controls passed: shuffled labels at chance on every axis; planted split (*C. purpurata* vs *C. intermedia*) BA 0.99
(bar 0.90); alba vs colored 0.92 (histogram 0.81). A 3×3 grid histogram baseline changes nothing (Δ +0.36, +0.11, +0.49).

Per-form recall, OrchidCLIP / histogram (photos / groups):
- **Lip color:** carnea 0.95/0.73 (437/167), vinicolor 0.95/0.36 (51/15), alba 0.86/0.69 (107/40), slate
  (werkhaeuseri/coerulea/ardósia) 0.86/0.64 (264/80), sanguinea 0.84/0.46 (156/38), russelliana 0.84/0.24 (50/18),
  roxo-bispo 0.81/0.10 (52/13), roxo/aço 0.70/0.39 (112/44), semi-alba 0.58/0.20 (123/42), tipo 0.47/0.32 (100/35),
  rubra 0.30/0.32 (67/16).
- **Petal pattern:** flammea 0.68/0.59, striata 0.66/0.51, venosa 0.39/0.25.
- **Lip pattern:** anellata 0.92/0.50, oculata 0.97/0.41, mandaiana 0.86/0.23.
- **Main confusions** match grower arguments: rubra → sanguinea 37/67, sanguinea → rubra 24, tipo ↔ semi-alba 24/18.
- **C. intermedia (secondary):** 6 forms, BA 0.69 [0.65, 0.75] vs histogram 0.32. Alba 0.97, coerulea 0.88, orlata
  0.80, tipo 0.75, aquinii 0.54, marginata 0.18.

## Post-hoc check (not pre-registered): is it the form or the same plant?
Groups were merged when titles shared a quoted cultivar name, or when two photos from different groups had OrchidCLIP
cosine ≥ 0.95. This over-merges on purpose: 294 → 150 groups for lip color.
- **Lip color holds:** 7 classes, BA 0.71 vs 0.42, Δ CI [+0.19, +0.34]; BioCLIP 2 the same.
- **Lip pattern becomes untestable** (no class keeps 6 groups): its 0.92 may be a few famous plants ('Pedreira' oculata…)
  photographed by many people. **Petal is uninformative:** 31 groups, Δ CI [+0.06, +0.41].
- Cosine 0.90 merges everything into 15 groups (says nothing). Petal within one color is untestable: 451/532 petal
  titles carry no lip-color word ("flamea" is used standalone). File `results/posthoc_plant.json`.

## Notes
- **Deviations:** none in frozen scoring code (wrapper only gained analysis/report calls); label fix (Epipactis/Alpinia
  in "rosea") made before any embedding. Δ CIs bootstrap photographers, not refit variance.
- **Leak size:** photo-level splits read higher (lip color 0.81, lip pattern 0.98); photographer-held-out is the honest number.
- **Showable photos** (CC0/PDM/BY/BY-SA) are scarce: slate 11, flammea 11, sanguinea 10, semi-alba 4, carnea 2,
  alba 2, every other form ≤ 1. Most photos are All Rights Reserved: fine for analysis, not for display.
- **Naming source:** South Coast Orchid Society blog, May–June 2020 (summarizes J. C. Budny's catalog; copy path in PREREG.md); striata = petals.
- **Prior art** (checked live on OpenAlex; author + year match the DOI): Apriyanti et al. 2021, 10.1371/journal.pone.0259036
  (orchid color labels); Peng et al. 2024, 10.1186/s13007-024-01252-w (cultivar-level *Cymbidium*, closest analog).
- **Not used:** OrchidRoots, which returns 403 to scripts. Ask the OrchidRoots team for an export of the
  spcimages `variation`/`form` fields for *purpurata*/*intermedia*: an independent, curated label set. Also not used:
  Commons (1–3 plants per form) and AOS virtual judging (3 plants).

## One-post version
"Growers name *C. purpurata* forms by lip color. An orchid ID model trained to name species sorts 11 of
them at 74% balanced accuracy, on photographers it never saw (chance is 9%; a color histogram gets 40%). It confuses
the same pairs growers fight over: rubra/sanguinea and tipo/semi-alba." The figure would be the confusion matrix
(R/ggplot2). Pattern names (flammea, anellata) look learnable too, but this data can't yet rule out "same famous
plant". That needs OrchidRoots/AOS plant-level labels.
