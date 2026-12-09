# PREREG D: does BioCLIP 2 name white animals' species less often? (written 2026-12-07, before scoring)

Question: on iNaturalist photos, is BioCLIP 2's zero-shot species ID worse for white (pale) individuals than for
normal ones of the same species? If yes, the orchid fix (white-form references) is worth testing next.

Data (all embeddings already computed, `03_embed.py`):
- White: off-project Y photos (`labels_b.json`, frozen) of 5 species: squirrel 63, robin 47, hawk 46, sparrow 45,
  crow 30.
- Normal: the pilot's random research-grade photos of the same species (`manifest.json` label 0; all of them).
- Source control: off-project N photos (text-flagged as leucistic/albino, but look normal by eye): hawk 28,
  robin 25, sparrow 25, crow 11, squirrel 7.
- Secondary: pilot project whites (observer labels, incl. minor leucism) for 8 species (adds deer, raccoon,
  chipmunk); off-project melanistic squirrels (Y 75).

Label set (fixed before scoring): iNaturalist species_counts, United States (place_id 1), research grade,
Aves top 1,000 and Mammalia top 500 by observations, plus any study species not already in. Text per species:
the mean of the normalized BioCLIP 2 text embeddings of "a photo of {scientific name}." and
"a photo of {common name}." Prediction = label with the highest cosine to the image embedding.

Metric: top-1 accuracy (also top-5, reported). Per species, gap = acc(normal) − acc(white). Pooled gap = mean of
the 5 species gaps; 95% CI by bootstrap over photos within species and group (2,000 draws, seed 20261207).

Controls (run first; failing any = harness broken, no verdict):
1. Positive: pooled top-1 on the normals ≥ 0.70.
2. Planted gap: replacing the white photos' embeddings with those of random normal photos of *other* study
   species must give a pooled gap ≥ 0.50 with CI lower bound > 0.
3. Shuffled labels: species labels permuted across all normals gives top-1 ≤ 0.25.

Verdict (primary, pooled gap over 5 species):
- WHITE HURTS: gap ≥ 0.10 and CI lower bound > 0.
- NO GAP: CI upper bound < 0.05.
- UNCLEAR: otherwise.
Source check (descriptive): acc(N) vs acc(Y) for the 4 bird species; if N is also well below normal, part of the
gap is photo source (text-flagged observations), not coat.

Reported, not judged: top-1 by species; most common wrong names for white photos; secondary sets.
