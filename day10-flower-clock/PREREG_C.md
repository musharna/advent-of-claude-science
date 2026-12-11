# PREREG C: the edges of the day, on fresh photos

Written 2026-12-10, before the fetch. Claude (Opus 5.5) wrote this for Jaret Arnold.

**Why.** B passed on the open-window midpoint (rho .64 [.05, .90], 15 species). Linnaeus recorded when
flowers open and close, and the mean photo hour mixes the whole open window. The earliest photos of a species
should track its opening and the latest its closing. Edges also let species with only one time count.

**Photos.** Fresh photos only: no observation used in A (`data/pairs/`) or B (`data/pairs_flowering/`).
- Focal photos carry the Flowers annotation, as in B.
- Up to 25 per calendar month, most recent first after removing A and B photos; 300 at most.
- Species: B's 38 table species plus the controls *Tragopogon pratensis* and *Mirabilis jalapa*.

**Neighbors.** As in A and B, except to save requests: the 25 km query is centered on the photo's location
rounded to 0.05° (at most ~3.5 km away), and photos of the same species in the same cell and month share
one query.

**Measure.** d per photo exactly as in A and B (solar hour minus the neighbors' mean, 03:00–22:00, at least
10 neighbors). Species with fewer than 50 photos are dropped.
- Early edge E = 10th percentile of a species' d. Late edge L = 90th percentile.

**Main test.** Spearman of Linnaeus's opening time vs E, over every species with an opening time (same
reading as A's secondary test: rows 1-5, 13, 18, 28, 30, 31 are opening times). Bootstrap 2,000 draws,
resampling species and photos within species, seed 20261211.
- CLOCK HOLDS: rho ≥ .40 and CI lower > 0. NO CLOCK: CI upper < .20. Otherwise UNCLEAR.

**Secondary.** Spearman of Linnaeus's closing time vs L, over species with a closing time.

**Controls.** All must pass before the main result is read. The null is the neighbor-swap null of A and B
(one random neighbor stands in as the photo), pooled over all photos.
1. *Tragopogon pratensis*: E CI upper < the null's E.
2. *Mirabilis jalapa*: E CI lower > the null's E.
3. Null: pooled mean d CI includes 0.
4. Planted morning bloomer (null photos kept with weight exp(−(h−8)²/8)): E at least 1 h below the null's E.

**Reported only.**
- The B midpoint test rerun on these fresh photos (a held-out replication of B).
- E and L tests on B and C photos pooled.

**Outputs.** `fetch.py --fresh` → `data/pairs_c/`; `analyze_c.py` → `results_c.json`.

## Revision 1 (2026-12-10, before any C data was read)

A pipeline test of `analyze_c.py` on B's photos showed only its controls: *Mirabilis jalapa*'s early edge was
−4.43 h [−5.04, −3.33] against the null's −3.51 h, so control 2 failed, while *Tragopogon*, the null and the
planted control passed. Its mean is late (+1.18 h in B), so the early edge most likely catches flowers still
open from the evening before. Mirabilis cannot test an early edge.
- Control 2 is now a planted afternoon bloomer: null photos kept with weight exp(−(h−16)²/8); its E must be
  at least 1 h above the null's E. *Mirabilis*'s E is reported only.
- Nothing else changes. No main, secondary or species-level number from B or C was looked at.
