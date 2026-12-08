# PREREG: BioCLIP 2 "white direction" for white-form animals (written 2026-12-04, before any embedding or score was computed)

## Data (frozen in `data/manifest.json` by `scripts/01_fetch_meta.py`)
- White form (label 1): iNat project 4388 obs, wild (`captive=false`), observation field 7878 "Aberrant type" in {leucistic, minor leucistic, albinistic}; obs that also carry a non-white value dropped. Melanistic, erythristic, xanthic, axanthic, other: excluded. Unlabeled project obs (field empty, about half the project): excluded.
- Normal (label 0): random research-grade wild obs of the species, not in project 4388.
- First photo per obs, kept only if openly licensed (open-data S3 bucket), `medium` size.
- Build: *Sciurus carolinensis* all white + 400 normal. Transfer (white capped at 150, 150 normal): white-tailed deer, raccoon, eastern chipmunk, American robin, red-tailed hawk, house sparrow, American crow, eastern red-backed salamander. No reptile/amphibian/fish species has >= 15 labeled white obs in the project (checked: species_counts for Reptilia/Amphibia/Actinopterygii, captive included); *Plethodon cinereus* (9 leucistic) is included as an underpowered herp and reported but not counted toward any pass rule. Hard negatives (100 normal each): great egret, snowy egret, mute swan, snowshoe hare (Dec-Feb), arctic fox (Dec-Mar).
- A contact sheet of the white-form filter is inspected before embedding; if it shows the field is unreliable, stop.

## Model and scores
- `hf-hub:imageomics/bioclip-2` via open_clip, eval preprocess, L2-normalized image embedding e.
- Squirrel split: white and normal obs each split ~50/50 **by observer (user_id)**, seed 20261204, so one person's repeat photos of one animal cannot straddle halves. w = mean(e | white, half A) - mean(e | normal, half A), unit-normalized. score = e . w.
- Brightness: mean of the grayscale (PIL "L") image / 255.
- Mask-whiteness: SAM 3 (transformers Sam3Model, prompt "animal", threshold 0.5, mask 0.5, image thumbnailed to 1024), focal instance = max(area fraction x centrality), as in `alba_2026-11/meta/step4_color.py`; whiteness = fraction of masked pixels with HSV S < 0.20 and V > 0.55. No mask -> missing; mask coverage reported per species; mask-based comparisons use photos with a mask, all scores on that same subset.
- Random null: 200 directions ~ N(0, I) in embedding space, unit-normalized, seed 7.

## Tests
1. Held-out squirrel AUC (half B) of w-score. Pass: AUC >= 0.90.
2. Transfer AUC per species; null percentile = share of the 200 random-direction AUCs below w's AUC. Pass (per species): AUC >= 0.75 and percentile >= 95. Overall transfer pass: >= 5 of the 7 powered transfer species.
3. Per-species AUC of brightness and mask-whiteness on the same photos; per-species paired bootstrap (1000 resamples, stratified by label) of AUC(w) - AUC(mask-whiteness).
4. Hard negatives: AUC of transfer white forms (all 7 powered species pooled) vs hard-negative normals, on raw w-score and on raw mask-whiteness. "w encodes unusual-for-species" if AUC_w >= 0.75 while AUC_maskwhite <= 0.60; "w encodes plain white" if AUC_w <= 0.60.
5. Pooled set = 7 powered transfer species (white + normal) + hard-negative normals. AUC raw vs within-species centered (score minus the median score of that species' **normal** photos; in a real collection white forms are rare, so species median ~ normal median). For w, brightness, mask-whiteness.

## Verdict rule ("does the embedding add anything over whiteness?")
- Primary: on the Test 5 pooled set, centered AUC(w) - centered AUC(mask-whiteness), 1000-resample bootstrap 95% CI. Secondary: leave-one-species-out logistic regression on centered [mask-whiteness] vs [mask-whiteness, w] (standardized), pooled out-of-fold AUC.
- ADDS: primary CI lower bound > 0 and secondary gains >= 0.02 AUC. DOES NOT ADD: primary CI upper bound < 0.02 and secondary gain < 0.02. Otherwise INCONCLUSIVE. Same comparison against brightness reported.

## Harness checks (must pass before any real result is read)
- AUC code: perfectly separated toy = 1.0, reversed = 0.0, all-tied = 0.5, random data matches sklearn `roc_auc_score` to 1e-9.
- Direction pipeline: synthetic embeddings with a planted shift along a known axis -> recovered w has cosine > 0.9 with it and held-out AUC > 0.99; with no planted shift, held-out AUC within 0.5 +/- 0.1.
- Null percentile (share of null strictly below): above the null max gives 100, below the min gives 0.
- Mask-whiteness: synthetic white square = 1.0, saturated red square = 0.0.
- Embedding sanity (positive control on real data): nearest-centroid species accuracy over all 14 species (normal photos, 5-fold) >= 0.90; fails -> embedding or image order is broken, stop.
