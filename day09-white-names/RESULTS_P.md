# RESULTS P: do wrong answers on white animals name white species?

Plan: `PREREG_P.md`. Code: `scripts/07_white_guesses.py`, exploratory CI `scripts/07b_tail_ci.py`. Numbers: `results_p.json`.

## Controls (all pass)
- Whiteness score (Day 7's w on species text embeddings) separates 20 white species from the rest: AUC 0.957.
- Planted (half of normal-photo wrong answers swapped for white species): +17.1 points [12.6, 21.7].
- Null (random halves of normal-photo wrong answers): +3.0 [−2.7, 8.6].

## Main test: UNCLEAR
Mean whiteness percentile of wrong answers, white photos 63.8 vs normal photos 60.1: +3.7 points [−2.5, 10.0].
Most wrong answers on white hawks are near misses ("Hawaiian Hawk", 10 of 26, percentile 52), as on normal hawks.

## Secondary and exploratory
Share of wrong answers among the whitest 10% of the 1,431 species: white photos 27% (18 of 67), normal photos 10%
(17 of 168). Exploratory CI (not in the plan), bootstrap within species and group: +17 points [7, 27].

| species | named right, normal / white | most common wrong answers on white photos (whiteness percentile) |
|---|---|---|
| red-tailed hawk | 0.78 / 0.43 | Hawaiian Hawk 10 (52), Salmon-crested Cockatoo 5 (100), Snowy Owl 3 (99) |
| house sparrow | 0.88 / 0.53 | Island Canary 7 (53), Zebra Finch 2 (24), McKay's Bunting 2 (96), Laysan Finch 2 (23) |
| American crow | 0.63 / 0.63 | Chihuahuan Raven 2, House Crow 2 |
| American robin | 0.87 / 0.91 | Rufous-backed Robin 2 |
| gray squirrel | 0.90 / 0.92 | Abert's Squirrel 2 |

Reading: no average shift toward white species; a tail of wrong answers (cockatoo, snowy owl, McKay's bunting) are
white species more often than on normal photos.
