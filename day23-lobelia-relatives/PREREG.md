# Day 23 rules, fixed before outlines and DNA are compared (2026-12-29)

**Question.** Do *Lobelia* species that are close by DNA have similar plant outlines?

**Outlines.** All 39 restored outlines (27 species), plants only, scaled to the same height. Shape distance: 1 - cosine
between DINOv2-base embeddings (class token + mean patch token, averaged over the outline and its mirror image, mean
removed). It was picked from nine measures by one test that uses species names only: does each outline's nearest
neighbor belong to its own species? 18 of 19 (next best 14 of 19). Species with several outlines are averaged.
Outlines of one species come from one herbarium sheet, so this shows the measure sees fine shape, not that it holds
across plants from different places.

**DNA.** Godden et al. 2025 public reads (target capture). Up to four plants per species in two separate sets, A and B
(`dna/plants.tsv`); distances from shared 21-letter words (`dna/dna.py`). A plant with under 300 words is dropped. Check before
the test: the nearest plant is the same species for 86 of 88, sets A and B agree (rank correlation 0.986), and the hybrid's two
nearest species are its published parents.
The published tree file was not reachable, so this is not the paper's tree.

**Species.** Every species with an outline and DNA, except the hybrid *L. x rogersii* (a tree has no place for it).
Expected: 24.

**Main test.** Multivariate K (share of shape variation that follows an average-linkage tree of the DNA distances)
against 99,999 shuffles of the species, one-sided. Chosen over two Mantel tests and a closest-relative rank because it
found planted links most often on pilot DNA. With the final 24 species it finds them 57% of the time when 0.3 of the
shape variation follows the tree, 90% at 0.5, 99% at 0.7, and 6% with no link (200 runs each).

**Reading.**
- *Relatives share a shape*: main p <= .05, and p <= .05 also for the second shape measure (six traits measured from
  the outline) or for both plant sets A and B with the main measure, and p <= .05 in at least 90% of the
  leave-one-species-out runs.
- *Unclear*: main p <= .05 without the rest.
- *No link found*: main p > .05. Then a strong link (half of the variation or more) is unlikely, a weak one is not
  ruled out; both are said in the post.

**Reported whatever happens.** How many species have their closest DNA relative as their closest outline, and the mean
place of the closest relative among the others (chance: n/2); height alone; the run with the hybrid.

**Known limits.** One sheet per species; hand-restored outlines by one person; outlines carry growth stage and missing
leaves.
