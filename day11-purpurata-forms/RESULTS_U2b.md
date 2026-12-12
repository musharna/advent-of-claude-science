# RESULTS U2b: more Flickr photos, plant-level splits (2026-12-11; plan in PREREG_U2b.md)

**Pre-registered verdict: BLOCKED.** The union rule (photographer + cultivar + series + near-duplicate) put 3,648 of
5,664 photos in one group, so no class passed the ≤ 50% dominance rule. **Amendment A** (frozen before any axis score
was read): *C. purpurata* **SIGNAL** on a reduced class set, *C. intermedia* **UNCLEAR**. **Rule B (post-hoc)**:
**SIGNAL for both species, every axis passes.** The pattern axes pass only under a rule chosen after seeing data.

Data: 5,976 labeled photos. U2 had 2,903. The 3,073 new ones are 2,416 from U2's harvest that U2 never downloaded,
304 from new text queries and 353 seen only in group pools; 159 of them are labeled from tags or descriptions.
After 312 near-duplicates were collapsed and the per-plant cap applied, 4,667–4,788 remain. BA = macro balanced
accuracy, held out by group, [95% group-bootstrap CI]; Δ = OrchidCLIP − color histogram. Shuffled-label and K-group
(plant-leak) controls sat at chance on every tested axis. The K-group positive arm was 0.37–0.69 and K-plant 0.99.

| axis (rule B classes) | n / groups | OrchidCLIP BA | Δ vs histogram | BioCLIP 2 | histogram | U2 BA |
|---|---|---|---|---|---|---|
| *purpurata* lip color (12) | 1,839 / 327 | 0.69 [0.64, 0.74] | +0.36 [+0.31, +0.41] | 0.58 | 0.33 | 0.74 (11) |
| *purpurata* petal pattern (3) | 632 / 122 | 0.58 [0.52, 0.63] | +0.10 [+0.03, +0.16] | 0.53 | 0.48 | 0.57 |
| *purpurata* lip pattern (4) | 196 / 37 | 0.68 [0.60, 0.79] | +0.42 [+0.34, +0.57] | 0.55 | 0.26 | 0.92 (3) |
| *intermedia* color (6) | 1,121 / 245 | 0.71 [0.66, 0.78] | +0.32 [+0.25, +0.38] | 0.65 | 0.39 | n/a |
| *intermedia* pattern (3) | 1,029 / 210 | 0.64 [0.60, 0.69] | +0.27 [+0.21, +0.34] | 0.58 | 0.37 | n/a |

**Amendment A** uses U2's photographer groups, which still chain 75 photographers into one 3,149-photo group:
- Lip color keeps 5 classes (carnea, roxo, rubra, semi-alba, slate): 0.83 [0.77, 0.86], Δ +0.19 [+0.16, +0.23].
- Petal flammea vs striata: 0.73, Δ +0.06 [+0.02, +0.13], a marginal PASS (the grid-histogram CI touches 0).
- *C. intermedia* color, alba vs vinicolor: 0.97, Δ +0.20. Lip pattern and *C. intermedia* pattern are untestable.

## Why the groups chained
- 40 shared quoted cultivar names ('Pedreira', 'Cindarosa') join prolific photographers.
- U2's dHash rule (Hamming ≤ 6) finds 160 cross-photographer matches (U2: 32). Many are not duplicates: in U2, 5% of
  dHash pairs had cosine < 0.71. These matches tie Varella, Rosim and 澎湖小雲雀 to 72 other photographers.
- Cosine is not a same-plant test. Same-cultivar pairs from different photographers (median 0.86) score like unrelated
  same-color pairs (0.88), so 0.97 replaced 0.95 before scoring (0 merges). The 0.95 secondary leaves every axis untestable.
- Rule B: groups = Flickr owner. Duplicate photos are dropped, not merged, and each named plant is kept with one owner
  (123 photos dropped). K-group grouped arm 0.09 / 0.31 / 0.24 / 0.16 / 0.33 vs chance 0.09 / 0.33 / 0.25 / 0.17 / 0.33:
  no plant leak shows. Show plants shot by many photographers are uncontrolled under every rule.

## Counts per form, rule B (capped photos / photographers; U2 in parentheses)
- Lip color: carnea 492/185 (437/167), slate 326/100 (264/80), sanguinea 184/44 (156/38), tipo 141/40 (100/35),
  alba 135/43 (107/40), semi-alba 135/49 (123/42), roxo 127/48 (112/44), russelliana 87/25 (50/18),
  rubra 77/19 (67/16), roxo-bispo 62/17 (52/13), vinicolor 52/16 (51/15), suave 21/7 (10/4, new class).
- Petal: striata 291/79 (232/67), flammea 253/66 (212/59), venosa 88/22 (74/19). Lip pattern: anellata 88/21 (74/18),
  mandaiana 48/16 (32/12), oculata 36/11 (39/10), argolão 24/6 (8/3, new class); marginata 25/5 still too few.
- *C. intermedia*: aquinii incl. flamea 563/134 (112/26), orlata 403/120 (119/50), coerulea 375/106 (113/49),
  alba 338/117 (117/61), tipo 195/49 (114/37), marginata 63/13 (52/13); new: vinicolor 104/44, suave 59/17, amethystina 50/16.
- Most *C. purpurata* forms gained 10–30% (russelliana +74%, oculata −8%); the extra photos went mainly to *C. intermedia*.

## Recall and confusions (OrchidCLIP, rule B)
- Lip color: vinicolor 0.98, carnea 0.95, slate 0.86, sanguinea 0.82, alba 0.80, roxo-bispo 0.77, russelliana 0.74,
  roxo 0.70, semi-alba 0.55, tipo 0.47, suave 0.38, rubra 0.32. rubra→sanguinea 45, tipo→semi-alba 39, slate→roxo 24.
- Petal: striata 0.66, flammea 0.63, venosa 0.44; striata↔flammea 62/57; each goes to venosa about 40 times.
- Lip pattern: oculata 0.91, mandaiana 0.89, anellata 0.56, argolão 0.38; anellata→argolão 33. Without argolão
  (title-only labels, or U2 rows with named plants kept to one owner) the 3-class BA is 0.90–0.91.
- *C. intermedia*: alba 0.92, coerulea 0.86, vinicolor 0.83, tipo 0.76, amethystina 0.47, suave 0.45; aquinii 0.88,
  orlata 0.85, marginata 0.21 (marginata→orlata 40).

## Deviations
1. Cosine 0.97, not 0.95: set before scoring, from image pairs only. 2. Primary BLOCKED; Amendment A, then post-hoc
Rule B. 3. Five broader Cattleya pools were added to the survey's three. In the two that hit Flickr's 10k pagination
limit, text search inside the pool filled the gap. 4. Secondary runs (no cap, title-only, U2 rows) match rule B
within CIs, except lip pattern without argolão. No plot was made. Files: `results/{results,report}_U2b{,A,B}.{json,txt}`, `scripts/*_U2b*`, images `/mnt/c/advent-bulk/purpurata`.
