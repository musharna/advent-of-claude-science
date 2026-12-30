# Changes after the first run (2026-12-29)

1. **Height was computed with the wrong scale.** `shape/load.py` takes 30 pixels per cm for every outline, but each
   outline has its own 10 cm bar (300 to 850 pixels). The first height result (K 0.73, p .22) is wrong. Height now
   comes from the outline set's own list (Zenodo `MANIFEST.csv`), as the mean log height per species. The main test and
   the six traits use outlines at equal height and do not change.
2. **Check added for height**, fixed before any published height was seen: heights printed in one flora (the source
   that covers the most of the 24 species), log of the geometric mean of the usual lowest and highest height, same tree
   and same test, one-sided. Height is said to follow the DNA only if this also gives p <= .05.
3. "Closest relative is the closest outline" (1 of 24) is not used as evidence: chance is about 1, and a perfect link
   would give only about 4. The mean place of the closest relative (chance 12) is used instead.

Outcome of 2: McVaugh 1943 (North American Flora 32A) covers 21 of the 24 species, 19 with a lowest and a highest
height. K 0.91 (chance 0.69), p = .097: **not confirmed**. Other readings, not planned: highest height only, 21 species,
p = .037; all 24 species with gaps filled from two other papers, p = .017; Small 1933, ranges .027, highest only .18.
The post therefore says that height *may* be the better clue.

The *L. brevifolia* outline (134 cm by its own 10 cm bar) is taller than any published height found (90 cm).
