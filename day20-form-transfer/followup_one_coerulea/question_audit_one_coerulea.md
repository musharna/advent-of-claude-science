# Question audit: "one coerulea or many?" (2026-12-19)
Checks: `question_audit_one_coerulea_checks.py` → `question_audit_checks.log` (OrchidCLIP fused embeddings of the 12,916-photo
Day 20 manifest; flower-pixel scalars from `audit-day20/science/fg_feats.npz`). Exploratory, not preregistered. Plain AUCs
with no photographer-resampled CIs. Directions are photographer-balanced form mean minus plain mean, as in the plan.
18 coerulea species have ≥30 embedded photos (1,720 coerulea, 3,545 plain), giving 306 ordered pairs.

## 1. Coerulea is not one visual target, and coerulea vs plain is mostly "paler"
- Flower-pixel medians: in 12 of 18 species the coerulea flower is mostly near-white pixels (white fraction .43-.66
  vs .01-.16 in plain; saturation .14-.20 vs .29-.47). Those are the labiata group plus anceps, maxima, sincorana and
  walkeriana. In the other 6 (guttata, lobata, schilleriana, P. bellina, P. pulcherrima, P. violacea) the color
  shifts instead (white .09-.24; blue-violet fraction .08-.28 in 4 of them).
- Within species, "less red-magenta" alone separates coerulea from plain at mean AUC .765, and "less saturated" at .748.
  "More blue-violet" scores only .523 (above .60 in 5 of 18). By pixels, coerulea vs plain is mostly decoloring.
- The embedding does carry more than that. Across species, coerulea directions agree with each other (cosine .413)
  more than with other species' alba (.168) or semialba (.266) directions. A source species' alba direction scores .719
  on target coerulea vs plain; its coerulea direction scores .838.
- **Fairer contrast: coerulea vs the same species' light forms (semialba + alba).**
  - The raw coerulea direction falls to .606 (68% of 306 pairs above .5).
  - The coerulea direction made orthogonal to the source alba direction scores .767 (92% of 289 pairs).
  - The alba direction scores .186, the expected inversion.
  - **A single blue-violet-fraction pixel scalar scores .777** on this contrast. Once paleness is removed, a hue number
    matches the embedding. So "beyond hue" is open, and testing it against plain photos is the wrong test.

## 2. Confounds
- Photographers: 1,339 of 1,720 coerulea photos (78%) come from the 108 of 286 owners who post coerulea in ≥2 of the
  18 species. One owner posts coerulea in 16 species; four more post it in 11-14. Plain is similar (76%). On average,
  32% of a target's coerulea photos come from owners who also posted coerulea in the source species, and 191 of 306
  pairs are above 25%. Dropping every source-species owner from the target moves the mean A only from .838 to .828.
  The overlap is real but does not drive raw transfer. Keep the exclusion as the primary analysis anyway.
- Clonal and repeat photos: near-duplicate pairs (cosine >.95) occur at 0.57 per coerulea photo vs 0.37 per plain
  photo (981/1,720 vs 1,323/3,545). This fits the clonal coerulea stock (Picolo 2016). Collapse near-duplicates before
  computing the means.
- Labels: titles naming two forms are dropped (`label_transfer.py:89`), so "semialba coerulea" plants are absent and the
  coerulea class leans toward whole-flower forms. Only 20 of 2,573 coerulea titles use "azul" and 0 use werkhauseri.
- "Cattleya anceps" is Laelia anceps in the prior-art tiers. It is the plan's only Laelia, so that tier has 1 species.

## 3. Taxonomic tiers: underpowered, and confounded with phenotype type
- Tier proxy, *not* van den Berg 2014 ranks: genus plus the horticultural labiata group (8 species). Mean A is .890 for
  labiata→labiata (56 pairs), .839 for other Cattleya pairs (126), .810 across genera (118) and .865 for Phal→Phal (6).
  That looks like a distance gradient.
- It is phenotype type instead. Pale-type→pale-type pairs score .898 (132), hue-type→hue-type .838 (30), mixed .782
  (144). Among pale-type species only, labiata→labiata minus other pale pairs is −.013 (species-permutation p = .80).
  Across all 18 it is +.065 (p = .074). The "pale" cut, white ≥.40, was set after seeing the data, but it falls in a
  clean gap between .24 and .43.
- Incoming A rises with the number of coerulea owners in the target (Spearman +.43) and photo count (+.38). How blue
  plain already is does not matter (+.01), because plain blue-violet fraction is ≤.09 in every species.
- Effective N is 18 species, not 306 pairs. The Phalaenopsis tier has 3 species (bellina and violacea were long treated
  as one), and Laelia has 1. Prior art says the labiata group is unresolved, so ties are the norm. A tier contrast can
  only be tested by permuting species, and with 18 species it cannot separate relatedness from phenotype type, which
  tracks clade.

## 4. Alba is not a control
Alba directions are nearly identical across species (cosine .667), so alba transfer is guaranteed (white is white).
It shows the pipeline runs, but it controls nothing about the risk here: that coerulea transfer is just partial
decoloring. The matched foil is semialba, also a partial decolor and with ≥10 photos in 12 of the 18 species, plus
"apply the alba direction to coerulea" (.719 vs .838 above).

## 5. Foregone answers
- Raw coerulea-vs-plain transfer is foregone positive. Here 98% of 306 pairs are above .5, Day 20 found transfer from
  purpurata to 31 species, and Day 19's pooled leave-one-species-out model already named coerulea in .67-.87 of photos.
- Alba is foregone positive.
- The tier test is foregone confounded, because phenotype type is clustered by clade.
- So as planned, only the tier comparison is new, and that is the part that cannot be read.

## Verdict: FIXABLE with named changes
1. Primary contrast: coerulea vs the same species' light forms (semialba ∪ alba). If plain must be used, project out
   the source species' alba/decolor direction first.
2. Pre-registered color competitor: flower-pixel blue-violet fraction plus hue scalars on the same contrast. The
   current .777 is the bar to beat, and the direction-rule histogram is too weak a competitor.
3. Replace taxonomic tiers with phenotype type (pale-slate vs hue-shift) as the pre-declared moderator, with
   species-level permutation. Report relatedness only within a type, and say it is underpowered.
4. Drop every source-species photographer from the target, collapse near-duplicates, and use semialba as the
   specificity foil with alba only as the plumbing check.

**Strongest fairer framing:** "Within each species, the difference between coerulea and the same species' other pale
forms (what is blue, not what is pale): does it point the same way in every species, above a flower-pixel hue scalar?
Does it split into the two visual kinds of coerulea (pale slate Cattleya vs hue-shifted Phalaenopsis and C. lobata)
rather than by taxonomy?" My quick numbers say: shared, yes (.767); above hue, not yet (.777 for the scalar);
two kinds, yes (.898/.838 within a type vs .782 across).
