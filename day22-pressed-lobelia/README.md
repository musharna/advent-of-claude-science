# Day 22: how much of a living plant is left in its pressed outline?

A great blue lobelia (*Lobelia siphilitica*, 61 cm) was picked in Indiana in 1933, folded to fit its herbarium sheet
and pressed. This rebuilds it in 3D: sizes and positions from its outline, the rest from descriptions of the species or
guessed.
Video: [video/day22.mp4](video/day22.mp4)

## Data

- Outline: `measure/Lobelia_Siphilitica1.png`, 30 pixels per cm, made by hand from the sheet in 2018, with the fold
  opened and one loose leaf put back by eye (Jaret Arnold, [Zenodo](https://doi.org/10.5281/zenodo.21764522), CC BY 4.0).
- Specimen: KHD00040086, Denver Botanic Gardens, R. C. Friesner no. 6441.
  [Sheet photo](https://khd.dbg-images.org/KHD00040086.JPG) (CC0), shown in the video's opening; the model does not use it.

## Results

| From the outline | Guessed |
|---|---|
| Stem: length, curve, width | All colors |
| 11 leaves and a leafy bract: height, side, length, most of the shape | Which way each leaf pointed, its tilt and droop |
| 9 flower clusters: height, side, size | Flower shape and count (16 flowers, buds and spent flowers) |
| Size of the root clump | Its roots, and one leaf hidden under another |

| Model pressed flat again, against the outline | Overlap (1 = identical) |
|---|---|
| Stem and leaves | 0.89 |
| Stem and leaves of a typical plant of the same height | 0.20 |
| Flower spike | 0.47 |
| Flower spike with left and right swapped | 0.31 |

On made-up pressed plants, the measuring code found 9 of 9 separate leaves twice, with median errors under 1 mm in
height on the stem and under 2% in length.

## Files

| Path | What it is |
|---|---|
| `measure/extract.py`, `specimen.json` | Measures the outline; every measurement in mm |
| `measure/restore.py`, `specimen_restored.json` | Adds the hidden leaf, flowers and roots; builds the pressed and the standing plant |
| `measure/score_restored.py`, `generic.py`, `test_extract.py` | The overlaps and tests above; needs `score.py` run before `generic.py` |
| `species/` | Flowers, leaf surface, colors and light, from descriptions of the species. Light: Meadow 2, Poly Haven, CC0 |
| `anim/pose.py`, `scene.py` | From pressed to standing, and the Blender frames |
| `anim/fold_pieces.py`, `prep.py` | Unfolding of the outline, from the Day 1 code and masks. The masks are not shared; the output is (`anim/fold.npz`, `video/pieces/`) |
| `video/day22.py` | Puts the video together |

## Known issues

- The video says "using only this outline": no photo of the plant was used, but flower shape, leaf surface and colors
  follow descriptions of the species.
- The overlap compares the model with the outline it was built from. Nothing here tests the standing plant.
- The lowest 19 cm of stem is bare on the sheet, and the model leaves it bare; the living plant may have had leaves there.
- The four plants with different leaf directions are random picks on the side each leaf was pressed to.
- GBIF lists the year as 1931; the label says 1933.

## Run

Python 3.10 with numpy, scipy, scikit-image and OpenCV; skia-python 144 for the video; Blender 5.2.3.

```
python anim/pose.py                          # bakes the motion
BLENDER=/path/to/blender anim/render.sh      # 753 frames, 30 minutes on an RTX 5090
python video/day22.py                        # needs the sheet photo in video/
```
