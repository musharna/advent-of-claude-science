# Day 10: Does Linnaeus's 1751 flower clock still keep time in iNaturalist photos?

In *Philosophia Botanica* (1751) Linnaeus listed the hours at which flowers open and close at Uppsala, a
"flower clock". This checks whether the times people photograph those species follow his order.

Rechecked on [Day 18](../day18-correction/): holds in a weaker form. Without misidentified photos the rank correlation is .63, not
.68, and the *Tragopogon* control fails (Known issues).

![Post still](media/flower_clock.png)

![Opening hour against early edge, with 95% CIs](fig/edge_scatter.png)

Video: [`media/flower_clock.mp4`](media/flower_clock.mp4).

## Data

- Linnaeus's table as printed by the Uppsala Linnaeus Garden, with modern names (`data/linnaeus_1751.csv`).
- iNaturalist research-grade observations of each species, and for each photo up to 50 other angiosperm
  observations within 25 km in the same month (`data/pairs*/`, one JSON per species: id, solar hour,
  location, month, neighbor ids and hours). A used all photos, B and C only photos annotated Flowers;
  C's photos are new, none from A or B.
- Shift d = a photo's local solar hour minus the mean of its neighbors'. C's early edge E = the 10th
  percentile of d for a species, minus the same for random neighbors.

## Results

| Test | Question | Spearman (95% CI) | Species | Verdict |
|---|---|---|---|---|
| A | open-window midpoint vs mean shift, all photos | .39 (−.10, .70) | 23 | unclear |
| B | same, flowering photos only | .64 (.05, .90) | 15 | holds narrowly; unclear without other species (Known issues) |
| C | opening hour vs early edge, new photos | .68 (.33, .85) | 26 | holds |

- C uses 4,717 photos of the 26 species. Of 8 species Linnaeus lists as opening at 3-5 am, 6 have early
  edges 0.9-2.6 h before nearby flowers' (`fig/species_c.csv`, column `rel`); his three 10 am openers are
  0.8-1.1 h after.
- B's test on C's photos: .61 (.13, .87), 16 species. Closing hour vs the late edge (90th percentile): .44
  (−.05, .78), 17 species.
- Controls passed in every run on the photos as labeled (not without misidentified ones, Known issues):
  *Tragopogon pratensis* (morning) early, a random-neighbor null near 0, planted morning bloomer (and in C an
  afternoon one) recovered.

Each test was written down before its data were read (`PREREG.md`, `PREREG_B.md`, `PREREG_C.md`); B and C
were designed after seeing the earlier results. Details: `RESULTS.md`, numbers in `results*.json`.

## Files

| Path | What it is |
|---|---|
| `scripts/count_inat.py` | Observation counts used to choose species |
| `scripts/fetch.py` | Photos and neighbors from the iNaturalist API (`--flowering` B, `--fresh` C) |
| `scripts/analyze.py` | A and B (`--flowering`) → `results.json`, `results_b.json` |
| `scripts/analyze_c.py`, `analyze_lib.py` | C → `results_c.json` |
| `fig/` | `make_csv_c.py` → `species_c.csv`; `fig_edge.R <../theme_lobelia.R>` → `edge_scatter.png` |
| `media/make_media.py` | Post still and video; downloads its 6 CC BY photos and checks their licenses |

Run everything from this folder. Python 3.11 with numpy 2.4; R 4.5 with ggplot2; skia-python 144.

## Known issues

- PREREG and RESULTS files are kept as written and name the scripts without `scripts/`.
- Photo times are when people photograph a flower, not when it opens; the comparison with nearby flowers
  removes when people are out, not why they photograph a given flower.
- *Mirabilis jalapa*, the evening control in A and B, failed as an early-edge control (photos of flowers
  still open from the night before) and was replaced before C's data were read (`PREREG_C.md`).
- B is mostly composites (Cichorieae) against other families: on C's photos its .61 falls to .33 within composites
  and .12 within the others (8 species each), a two-group contrast, not an order by hour (`audit/`).
- In C, composites against all other families give .65 on their own. Order within each group is weaker and neither is clear
  alone: .39 (−.21, .79) in 16 composites, .44 (−.37, .89) in 10 others (`audit/`).
- Against each species' own neighbors (its places and months) rather than the pooled null, 5 of the 8 early
  openers have edges 1.2-2.9 h early, not 6 at 0.9-2.6 h; *Convolvulus*, dandelion and *Leontodon* are 0.2-0.7 h
  early. The 10 am openers are unchanged (`audit/`).
- Several photo sets hold other species by current iNaturalist identification: in C, *Lactuca sativa* 174 of 175
  photos are *L. serriola*, *Tragopogon pratensis* 188 of 212 are other *Tragopogon*, *Nymphaea alba* 176 of 292
  are other *Nymphaea*. Without them B's *Tragopogon* control fails and B is .52 (−.10, .87), 14 species. C is .66
  (.28, .83) keeping *T. orientalis* as *T. pratensis*, and .63 (.25, .84) without it, where the *Tragopogon*
  control also fails.

Photo credits (the video's "credits in reply"): `media/credits.txt`. Related work: Idec et al. 2025, PLOS ONE,
doi:10.1371/journal.pone.0335856, used iNaturalist times for butterfly daily activity.

Jaret Arnold. Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
