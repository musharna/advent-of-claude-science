# PREREG B: the flower clock with flowering photos only

Written 2026-12-10, before the fetch. Claude (Opus 5.5) wrote this for Jaret Arnold.

**Why.** PREREG A was UNCLEAR: midpoint rho .39 [−.10, .70] across 23 species; opening rho .43 [.06, .69].
Its photos were any research-grade observation, so seed heads, leaves and buds were mixed in. This
rerun changes one thing: the focal photos must carry the iNaturalist annotation "Flowers and Fruits:
Flowers" (term 12, value 13).

**Unchanged from PREREG A.**
- Truth table, parsing, and species list.
- 13 photos per month, 150 at most.
- The neighbor rule: all research-grade angiosperms within 25 km in the same month, not filtered by
  annotation.
- Solar time, the 03:00–22:00 window, and the 50-photo minimum.
- The main test and its bars: CLOCK HOLDS = rho ≥ .40 and CI lower > 0; NO CLOCK = CI upper < .20.
- The secondary test and the controls.

**Changes.**
- Bootstrap seed 20261210.
- Output goes to `data/pairs_flowering/` and `results_b.json`.

**Reading.** If B passes and A did not, the A result was diluted by non-flowering photos. If B is
also UNCLEAR, the dilution was not the main cause. A's result stands as reported either way.
