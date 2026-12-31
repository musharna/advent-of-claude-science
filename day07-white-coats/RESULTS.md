# BioCLIP 2 white direction on iNat white-form animals: pilot results (2026-12-04)

Labels: project 4388 field "Aberrant type" = leucistic / minor leucistic / albinistic, wild, first photo, open license. w built on half the gray squirrels (split by observer). Harness checks passed (PREREG); species sanity check 0.97. AUC = white vs normal within species. Brightness is whole-image mean gray; mask-white = fraction of white pixels in the SAM 3 "animal" mask, scored only on photos with a mask, with w rescored on that same subset (w|m). Δ CI = 95% bootstrap CI of AUC(w) − AUC(mask-white).

| species | white/normal | AUC w | null pct (max) | brightness | mask-white | w\|m | Δ CI | mask cov |
|---|---|---|---|---|---|---|---|---|
| gray squirrel (held-out) | 349/198 | **0.962** | – | 0.452 | 0.869 | – | – | 88% |
| white-tailed deer | 150/150 | 0.844 | 100 (0.76) | 0.443 | 0.795 | 0.872 | [+.01, +.14] | 93% |
| raccoon | 150/149 | 0.837 | 100 (0.82) | 0.356 | 0.594 | 0.892 | [+.23, +.37] | 83% |
| eastern chipmunk | 20/150 | 0.903 | 100 (0.88) | 0.375 | 0.870 | 0.911 | [−.03, +.11] | 93% |
| American robin | 150/150 | 0.815 | 100 (0.78) | 0.484 | 0.826 | 0.849 | [−.04, +.08] | 86% |
| red-tailed hawk | 67/150 | 0.962 | 100 (0.83) | 0.399 | 0.848 | 0.960 | [+.05, +.18] | 92% |
| house sparrow | 119/150 | 0.851 | 100 (0.78) | 0.445 | 0.738 | 0.898 | [+.09, +.24] | 61% |
| American crow | 117/150 | 0.728 ✗ | 97 (0.78) | 0.467 | 0.825 | 0.747 | [−.14, −.01] | 89% |
| red-backed salamander* | 6/150 | 0.322 | 20 | 0.693 | no masks | – | – | 3% |

*Underpowered (no reptile, amphibian or fish species has ≥15 labeled white obs in the project) and left out of the pass rules. 4 of the 6 white-labeled photos look normal.

Tests 1–2: pass. Held-out squirrel AUC 0.96. Transfer: 6 of 7 species pass. The crow fails, mostly because of minor leucism: without minor-leucistic obs, its w AUC is 0.85 and its mask-white AUC 0.90. Brightness scores below 0.5 for every species: white-form photos are darker overall, so brightness does not detect white forms here.

Test 4, hard negatives: neither of the PREREG outcomes. Pooling transfer white forms against the naturally white species gives AUC 0.62 on w (between the 0.60 and 0.75 cutoffs) and 0.46 on mask-white. By species, the median w score sits at these percentiles of the transfer normals: snowy egret 98th, mute swan 94th, snowshoe hare 90th, arctic fox 44th, great egret 6th. So raw w partly means "white animal", though not consistently. On mask-white, all five species overlap the transfer white forms (21st–87th percentile).

Test 5, pooled across 7 species plus the hard negatives, raw vs within-species centered AUC: w 0.734 vs 0.833; brightness 0.450 vs 0.436; on masked photos, mask-white 0.652 vs 0.764 and w 0.764 vs 0.861. Centering on the species median fixes most of the hard-negative problem.

Primary comparison: centered AUC(w) − AUC(mask-white) has 95% CI [+0.071, +0.123]. In the leave-one-species-out model, adding w to mask-white raises AUC from 0.730 to 0.868 (adding brightness instead gives 0.738). **PREREG verdict: ADDS.**

Post-hoc (not preregistered): w also ranks the project's **melanistic** gray squirrels above normal ones (AUC 0.86, n=113; melanistic deer 0.59, n=56). Subject size does not explain the gain: white forms are not smaller in frame, and adding log mask area to mask-white gives 0.739, with w still lifting it to 0.872. Within normal squirrels, w does favor small, distant subjects (ρ = −0.35 with mask area).

Verdict: yes, the embedding adds something over whiteness. Within a species, w beats a careful SAM 3 whiteness measure by about 0.1 AUC and clearly beats brightness. It also transfers from squirrels to deer, raccoons and birds well above 200 random directions. But it does not purely measure "white". It scores naturally white species high unless scores are centered per species. It also scores project melanistic squirrels high, so part of what it adds is "atypical coat for the species", or the style of photos people submit to an aberrant project. These data cannot separate those two. The robin and crow tops of the contact sheet (tiny distant birds; a crow with white prey) show the same thing. For a hunt, use the centered w score as a ranker and mask-whiteness as a check, not w alone.

Files: `PREREG.md`, `results.json`, contact sheets (written by `scripts/06` and `07`; not included, as many of their photos have licenses that limit reuse), `scripts/00–10`, `data/manifest.json` (obs, photo, license, user, species for every photo).
