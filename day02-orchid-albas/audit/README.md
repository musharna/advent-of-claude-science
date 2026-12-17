# Audit: day02-orchid-albas (2026-12-16)

**Claims as posted**
- C1: An orchid ID model "never told about color" sets white (alba) *C. acaule* apart from pink: PC1 holds 26% of variance, AUC 0.991.
- C2: That white direction finds white/alba forms in other species: 118 species, 37 genera.

**Alternatives considered**
- C1: (a) any image feature separates white from pink, so crude pixel color would do as well; (b) PC1 = alba only because albas were oversampled (847/3,185); (c) "never told about color" is too strong, because the base model (BioCLIP 2) starts from LAION-2B CLIP and replays 26M LAION image-caption pairs, and those captions name colors (checked: HF model card imageomics/bioclip-2, arXiv 2505.23883). The fine-tune alone had no color labels.
- C2: (d) the hue filter and the human reviewer find the forms, and the direction only pre-sorts; (e) "alba" is the label, but the review card accepted "white, yellow or green" forms; (f) circular or junk entries (the training species itself, orange read as pigment-free); (g) one reviewer, unblinded, no expert or iNat check (faded, senescent or misidentified flowers).

**Tests** (scripts and outputs in `day02-orchid-albas/`; CPU, heavy-run 4G)
- Positive control: held-out AUC along w = 0.9899 (published 0.9899). Train-half PCA: PC1 AUC 0.991, variance share 0.257 (README 0.991, 26%).
- (a) Same held-out split, no model. Center-crop pink-pixel share: AUC 0.846. Logistic on a 192-bin HSV histogram: 0.939. The embedding (0.990) beats crude pixel color.
- (b) Albas subsampled to natural prevalence (10 draws each). At 10%: PC1 AUC 0.989, variance 17.5%. At 3%: 0.977, 11.8%. At 1%: 0.964, 10.6%. PC1 was the best-separating PC among PC1-5 in 30/30 draws.
- (d) Stage A (15 random photos per species, unbiased in w), 378 pigmented species, 5,267 photos:
  - Pigment-free (≤0.05) rate is 18.2% in the w top quarter vs 1.9% below it: 9.5x enrichment, AUC 0.835. The direction does transfer.
  - About 27% of pigment-free photos (79/288) sit below the cutoff. That is ~900 photos never screened, against 2,553 screened.
  - All 118 confirmed photos have w-pct ≥0.75 (median 0.987), so this is true by construction.
  - Among reviewed photos, w-pct separates real from junk with AUC 0.735 (118 R / 31 J).
- (e, f) Contact sheet of all 118 (`t3_sheet_*.jpg`), my own read at 150 px, approximate:
  - ~63 white or near-white, ~26 yellow or orange, ~16 green, ~13 still visibly pale pink or lilac (e.g. *Anacamptis morio*, *Cypripedium acaule*, *Orchis anatolica*).
  - The SAM-mask white share is under 0.30 for 36/118.
  - The list includes the training species *C. acaule* (a pink-looking photo), plus orange *Masdevallia veitchiana* and *Vanda* (the browse page itself warns that orange reads as pigment-free).

**Verdicts**
- C1, separation: HOLDS. It survives natural prevalence and beats pixel-color baselines. The 26% variance figure is oversampling-inflated (~11% at 1-3%), and the video discloses the oversampling.
- C1, "never told about color": WEAKENED. True only of the orchid fine-tune. The base model saw web captions with color words.
- C2, the direction transfers to other species: HOLDS (9.5x enrichment on random photos).
- C2, "118 albas / white forms": WEAKENED. About half are white. The list counts anthocyanin-free forms of any color, including yellow, green and orange, and ~13 still look pink. Settle it with blinded labels (white / yellow / green / pigmented) by 2+ raters, plus an iNat expert or literature check of each named form.
