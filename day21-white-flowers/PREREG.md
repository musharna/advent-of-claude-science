# Day 21 prereg: white flowers and their colored twins

Frozen 2026-12-22 before any sample outside the pilot and the audit was counted. File hashes are in `FREEZE.sha256`.

**Question.** When a flower is white, which pigment step has less RNA than in its colored twin, and how often does none?

**Already seen when this was written.** Pilot (poinsettia, Parrya, Glossodia, potato, Rosa 'Arctic Road', Scutellaria PRJNA811392) and audit
(Cymbidium ensifolium, Camellia, both Orychophragmus sets, Nicotiana, Dendrobium, Vicia PRJNA995224, Clitoria, radish PRJNA1015409,
sainfoin). Results are also reported without these species.

## Species table (`species.tsv`, built from the label check before counting)
57 studies, 47 species: 24 species graded OK (138 runs), 17 WEAK or UNVERIFIED (99 runs), 3 with unusable labels plus Camellia (white opens
pink), Iris dichotoma (no record says which runs are white), Parrya (40-nt reads).
- Grade OK only in the main result. WEAK and UNVERIFIED are scored and reported apart. BAD is left out.
- One study per species: best grade, then a stage before opening, then closest relatedness (sport or sibling > natural morph > cultivars),
  then more samples, then lowest accession number.
- Stage: last stage before opening with 2 or more biological samples per color; otherwise the earliest open stage.
- Several colored groups: the closest relative of the white one, then the strongest anthocyanin color. Never pooled.

## Counting
First 1,000,000 reads (read 1) per run from ENA; `diamond blastx -k 1 -e 1e-5` against the pilot's bait set (pathway genes, look-alikes,
reviewed Arabidopsis proteome). A read counts for DFR, ANS or F3'H only at 65% identity or more. In the audit's cut-up protein test this
keeps 97, 85 and 87% of true pieces and counts 5, 0 and 19 of about 15,700 pieces of other proteins. Value = reads per million reads with a hit.
If the COLORED mean for DFR or ANS is 3 to 10 reads, every run of that species is recounted at 4,000,000 reads, once.
Parrya (40-nt reads) cannot be read this way and is listed as "cannot tell", not counted.

- **Lower in white** = log2(white/colored) <= -2, every white sample below every colored one, colored mean >= 5 per million and >= 10 reads.
- **Call per species:** DFR, ANS, both, neither (both genes readable, neither lower), or cannot tell (a gene under 10 colored reads and
  the other not lower).
- **Fair-pair gate:** at most 5% of background genes (10 or more colored reads) lower in white. Species over 5% are listed, not counted.
  The draft said 1%. On the 15 pairs already seen that removes 7, so it was changed before the freeze: the matched background below already
  charges each pair for its own general differences. The 1% version is reported beside the main result.

## Main numbers
1. Share of readable, gated species with DFR or ANS lower, and the share with neither (Wilson 95% intervals).
2. DFR alone vs ANS alone: exact McNemar test.
F3'H is reported as secondary. All other steps are exploratory, in the repo only.

## Controls
- **Matched background:** in each species, the share of background genes with 0.5 to 2 times the colored reads of DFR (and ANS) that pass the
  same rule. Combined over species, this gives the number expected from the pair being different plants, and the chance of seeing this many.
- **Reverse:** how often DFR or ANS is lower in the COLORED flower by the same rule.
- **Neighbor steps** not specific to color: PAL, C4H, 4CL, FLS, CCR.
- **Shuffled labels:** every mixed split, both genes.
- **Planted drop:** DFR and ANS counts of the colored samples thinned to one eighth and given to the white side; share detected = power.
- **Known answers:** Glossodia must call DFR. Potato (MYB) must call at least one of the two. Poinsettia (GST) must call neither.

## What may be said
- "Usually lower" only if the share with DFR or ANS lower is over 50% and its lower bound is above the matched-background expectation.
- "DFR (or ANS) more often" only if McNemar p < 0.05; otherwise "neither gene leads".
- The "neither" share is always in the caption or the video.
- Fewer than 15 readable, gated OK species: no share is claimed and the post is rethought.
- If a known answer fails, or the reverse count is at least half the forward count, there is no claim.
- Wording: "has less RNA". Never "switched off", "broke", "because", or "x% of white flowers in nature". The set is published comparisons.

## Reported beside the main result
OK + WEAK + UNVERIFIED; without the species seen before; pre-opening stage only; one vote per family; background at most 1%;
sports, siblings and natural morphs vs cultivars.

Code: `scripts/05_species.py`, `11_count.py`, `score.py`, `20_analyze.py` (dry run on pilot data only).
