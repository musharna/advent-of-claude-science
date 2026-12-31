# Day 1: unfolding pressed *Lobelia*

Can code redo a set of plant silhouettes that were restored from herbarium sheets by hand, including
the plants that were folded to fit the sheet?

![all 39 silhouettes, by hand and by code](figures/all39_hand_and_code.png)

Rechecked on [Day 18](../day18-correction/): holds in a weaker form. On its own the code unfolds 0 of 6 bent plants it was not
developed on; given the fold angle from the hand silhouette, 2 of 4.

## Data

- 39 true-scale silhouettes of 27 *Lobelia* species, made by hand in Photoshop in 2018 (Jaret Arnold)
  from photographs of 27 herbarium sheets.
- Neither the sheet photographs nor the silhouette files are in this folder. The silhouettes are on
  [Zenodo](https://doi.org/10.5281/zenodo.21764522); the sheets belong to the herbaria that hold them.
  The figures here show masks only.

## Files

| Path | What it is |
|---|---|
| `cutout/cutout_score.py` | Cuts plants from a sheet photo and scores them against the hand silhouettes |
| `cutout/out/scores.csv` | Score and placement of each silhouette on its sheet, background remover alone |
| `unfold/sam3/sam3_labels.py` | Stem, leaf, flower and tape masks from SAM 3 text prompts |
| `unfold/unfold.py` | The unfolding pipeline (stem line, folds, leaf assignment, rotation) |
| `unfold/planted_fold.py` | Plants a fold of known angle in a straight plant's sheet photo, as a control |
| `unfold/run_all.py`, `lineup_fig.py` | Runs every plant and draws the figure above |
| `results/all39.csv` | One row per silhouette: score at the code's own fold angle, and with the angle left free |
| `results/planted_fold_controls.txt` | Scores of the planted-fold controls |
| `results/bent_plants.csv` | Six of the seven bent plants run: background remover alone, own angle, angle left free. The seventh, Siphilitica1, is in `all39.csv` |

## Methods

1. BiRefNet-general (rembg 2.0.88) separates plant from sheet; its edges supply the pixels.
2. SAM 3 (`facebook/sam3`, prompts "stem", "leaf", "flower", "tape", threshold 0.4) says which pixels are
   which part. Tape is removed.
3. The stem is the cheapest path from the root end to the tip that stays on stem pixels
   (scikit-image 0.26.0). A change of direction of 60 degrees or more between 3 cm stretches of that line is a fold.
4. Everything past a fold is rotated so the stem continues straight. Each leaf moves whole with the stem
   it attaches to. Leaves fully detached from the plant are left off.
5. Score: F1 over filled pixels at 1.5 mm tolerance (precision counts only cutout pixels within 1 cm of the
   silhouette), after the best rotation, scale and shift onto the hand silhouette. A plant counts as reproduced
   at 0.85 or more.

Python 3.12.3, numpy 2.5.5, opencv 5.1.0, scipy 1.18.1.

## Results

| | Reproduced (F1 at or over 0.85) |
|---|---|
| Background remover alone | 24 of 39, plus 1 bent plant that passes without being unfolded; all 14 misses are bent on the sheet |
| Pipeline, plants straight on the sheet | 22 of 24 |
| Pipeline, bent plants, code's own fold angle | 1 of 7 |
| Pipeline, bent plants, fold angle left free | 5 of 7 |
| Bent plants not run (in pieces, or stems cross) | 8 |
| Planted-fold controls (3 plants, 4 cases each) | 9 of 12 cases; the fold was found within 1.5 cm in 3 of 3 |

## Known issues

- The root end and the tip of each plant are given to the code. For bent plants they were marked by eye;
  for straight plants they are the two ends of the hand silhouette, so `f1_own_angle` for straight plants
  in `results/all39.csv` is for a plant whose position was known.
- The hand silhouettes were straightened by eye, and the code's fold angle differs from them by 8 to 30
  degrees on six plants. `f1_angle_free` removes that difference; `f1_own_angle` includes it.
- Folds are found on two plants that are straight (`folds_found` above 0 with `on_sheet` = straight).
- Stems one or two pixels wide break up in the cutout; those plants score low.
- The bent plant that passes on the background remover alone is Siphilitica1 (61 cm, 0.874 without being unfolded),
  so it is not a true match (`audit/`).
- Plants count as straight when the background remover alone reproduces them, so it scores 24 of 24 on them; the
  pipeline's 22 of 24 is lower only because of the false folds on Berlandieri1 and Nuttalli3 (`audit/`).
- The one bent plant reproduced at the code's own angle is Siphilitica1, the plant the pipeline was developed on,
  which passes without unfolding: the other bent plants are 0 of 6. At this angle a fold moved 1.5 to 3 cm along
  the stem scores higher than the found fold in 6 of 8 runs (`audit/`).
- With the angle left free, 3 of the 5 passes are plants used to develop the pipeline (Siphilitica1, Puberula1,
  Glandulosa1); the other plants score 2 of 4. The fold positions are real (folds moved 3 cm pass 0 of 5, wrong
  silhouettes 0 of 6), but the angle comes from the hand silhouette, and whether that angle is arbitrary is
  untested (`audit/`).
- The planted-fold controls fail their gate: at the known angle 1 of 3 plants is reproduced (Canbyi1 0.609,
  Cardinalis2 0.873, gate 0.90) and `results/planted_fold_controls.txt` ends `FAIL`, so "9 of 12 cases" is not a
  success rate (`audit/`).

## Run

Put the sheet photographs in `archive/Lobelia Silhouettes/Reference Files/` and the silhouettes in
`archive/Lobelia Silhouettes/`, then: `python cutout/cutout_score.py`, `python unfold/sam3/sam3_labels.py`,
`python unfold/run_all.py`, `python unfold/lineup_fig.py`.

Hand silhouettes by Jaret Arnold. Code and analysis written by Claude (Anthropic) in Claude Code,
directed and checked by Jaret Arnold.
