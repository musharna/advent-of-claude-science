# PREREG: Linnaeus's flower clock from iNaturalist photo times

Written 2026-12-09, before the main fetch. Claude (Opus 5.5) wrote this for Jaret Arnold.

**Question.** Linnaeus (Philosophia Botanica, 1751) listed 43 species with the hours their flowers open and
close at Uppsala. Do people photograph these species at hours that follow his order?

**Truth.** The table as printed by the Uppsala Linnaeus Garden (`data/linnaeus_1751.csv`). "•" marks are dropped
and "a•b" is read as (a+b)/2. Rows with two times give opening and closing; the midpoint is the predicted
center of the open window.

**Species.** The 38 rows with a species-level modern name and at least 300 research-grade observations
(`data/inat_counts.json`). Not used: *Crepis alpina*, *Phaecasium lampsanoides*, *Trichodiadema barbatum*,
*Glottiphyllum linguiforme*, and *Hieracium* (genus only).

**Measure.** For each species, take up to 13 research-grade observations per calendar month (most recent first;
150 at most), each with a time and a location.
- For each photo, take the other angiosperm observations (research grade) within 25 km in the same calendar
  month, any year, up to 50, most recent first, at least 10 with a time.
- Local solar hour = UTC time + longitude/15. Photos and neighbors outside 03:00-22:00 solar are dropped, since
  most "night" times are clock errors.
- d = the photo's solar hour minus the mean solar hour of its neighbors. A species' shift is the mean d over its
  photos; species with fewer than 50 photos are dropped.

**Main test.** Spearman correlation between Linnaeus's midpoint and the shift, over two-time species. The CI
is a bootstrap (2,000 draws, seed 20261209), resampling photos within each species and species.
- CLOCK HOLDS: rho ≥ .40 and CI lower > 0.
- NO CLOCK: CI upper < .20.
- Otherwise UNCLEAR.

**Secondary.** The same correlation with the opening time, over every row with an opening value. Rows 1-5, 13,
18, 28, 30 and 31 have a single morning value, read as the opening.

**Controls.** All must pass before the main result is read.
1. Real positive controls, not in the table: *Tragopogon pratensis* shift < 0 and *Mirabilis jalapa* shift > 0,
   each with its 95% CI excluding 0. *Mirabilis* opens in the late afternoon.
2. Null: for each photo, one random neighbor stands in as the photo against the other neighbors. The pooled
   shift CI must include 0.
3. Planted: the null photos are kept with weight exp(−(h−8)²/8), a morning bloomer. The pooled shift must be
   ≤ −1 h.

**Reported only.** Shift curves per species, and *Oenothera biennis* and *Ipomoea purpurea* (dusk and morning
flowers not in the table).
