# Day 2 narration v5 (approved edits 12-04: line 1 trimmed, gallery-map lines, 26% line; island line reworded after UMAP rerun)

1. This is the pink lady's slipper, *Cypripedium acaule*.
2. Once in a while, a plant flowers white. This is the alba form, *C. acaule* f. *albiflorum*. It lacks anthocyanin, the pigment that makes the flower pink.
3. I trained an image model to identify orchid species from photos. Color forms were never among its labels.
4. The model turns each photo into 1,792 numbers. Here are photos of all 25,310 species it knows, flattened to two dimensions. The pink lady's slipper's photos sit mostly in one tight island. Flattened on their own, its 3,185 photos spread out. The projection never saw the alba labels.
5. Colored by iNaturalist IDs of the alba form, they split along the first axis, which holds 26% of the variation in this sample: flower color.
6. The average alba minus the average pink photo gives a direction in the model's embedding space. Every photo gets a score along it.
7. On a species not used to build it, *Cypripedium macranthos*, the three albas score with the pink lady's slipper albas.
8. With Claude Code, I ranked photos along this direction in the 1,616 species with enough photos to rank. SAM 3 measured flower pigment in the top-ranked ones, and I reviewed the candidates.
9. That turned up albas in 118 species across 37 genera, already filed under their species names.

217 words, 1265 characters (the day 8 line was cut from the audio, not re-voiced).
