# PREREG Q: the orchid fix on animals (a white reference per species)

Written 2026-12-09 before any result. Claude (Opus 5.5) wrote and ran it for Jaret Arnold.

**Question.** Day 8 (orchids) fixed white forms by adding one extra reference per species: the average of
that species' own white-form photos. Does the same fix name white animals right in BioCLIP 2 without
costing normal photos?

**Method.**
- For each of the five Day 7 species s, R_s is the normalized mean embedding of its white photos. These
  are the PREREG D/I white sets (231 photos), with every photo by the test photo's observer left out.
- The scores live on different scales (image·image vs image·text). So each reference score is shifted by
  off_s, the mean cos(white photo, R_s) minus the mean cos(normal photo of s, T_s), with the same observer
  left out. Within off_s, each white photo's own observer is also left out of R_s (nested).
- Prediction is the argmax over the 1,431 text scores x·T plus the five shifted reference scores; a
  reference names its own species. No other tuning.

**Main test.** White photos named right, before vs after, pooled over the 5 species (the same bootstrap
as PREREG I, 2,000 draws, seed 20261211).
- FIXES: gain ≥ .10 and CI > 0.
- NO HELP: CI upper < .05.
- Otherwise UNCLEAR.

**Cost.** The 6,344 normal photos of 66 species from PREREG I.
- NO COST: drop CI upper < .01.
- COSTS: CI lower > 0.
- Otherwise UNCLEAR.

**Controls** (all must pass before the main results are read):
1. Reference = the photo itself (offset unchanged): white named right ≥ .95. This checks that the
   reference route works.
2. References rotated among species (each species gets another's): pooled gain ≤ 0.
3. Normal baseline equals PREREG I's (.8088 ± .001).

**Reported only.** Per-species rates; a reference built from normal photos instead of white ones; the
Day 7 cover hawk (photo 30989563), with its observer left out.
