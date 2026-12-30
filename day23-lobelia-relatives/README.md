# Day 23: do related Lobelias look alike?

Outlines of pressed plants from 24 North American *Lobelia* species, compared with how closely the species are related
by DNA. Video: [video/day23.mp4](video/day23.mp4)

## Data

- Outlines: 39 restored outlines of 27 species, by Jaret Arnold ([Zenodo](https://doi.org/10.5281/zenodo.21764522),
  CC BY 4.0). 33 outlines of 24 species enter the main test. Outlines of one species come from one herbarium sheet.
- DNA: 90 plants of 25 species, up to four per species, from the public reads of Godden et al. 2025
  ([paper](https://doi.org/10.1016/j.ympev.2025.108410), PRJNA1248963). Runs are in `dna/plants.tsv`.
- Published heights: McVaugh 1943 and three other sources, with page links, in `heights_published.tsv`.

## Method

Each outline is scaled to the same height and described by an image network (DINOv2-base). DNA distance between two
plants comes from the 21-letter words their reads share. The test (multivariate K) asks how much of the shape variation
follows a tree built from the DNA distances, against the same species shuffled at random.

## Results

| Follows the DNA tree? | Species | K | K by chance | p |
|---|---|---|---|---|
| Shape, image network (main test) | 24 | 0.69 | 0.65 | 0.025 |
| Shape, six measured traits | 24 | 0.80 | 0.65 | 0.034 |
| Height on the herbarium sheets | 24 | 1.11 | 0.64 | 0.006 |
| Height in McVaugh 1943 | 19 | 0.91 | 0.69 | 0.097 |

- **Shape: unclear.** The bar set in advance also asked for p of 0.05 or less in 90% of the runs that leave one species
  out; it held in 20 of 24. The closest relative is on average the 8.3rd most similar outline of 23 (chance: 12).
- **Height: a hint.** It follows the tree on the sheets with any one species left out, but published heights do not
  confirm it. The tall branch shown in the video was picked after seeing the heights.
- On planted data the main test finds a link 57% of the time when 0.3 of the variation follows the tree, 90% at 0.5.

## Files

| Path | What it is |
|---|---|
| `PREREG.md`, `DEVIATIONS.md` | The rules set before the test, and what changed after it |
| `shape/` | Outline measures and the choice of the network, made with species names only |
| `dna/` | Download and DNA distances |
| `test.py`, `result.json` | The tests above; `python test.py planted` runs them on planted data |
| `heights.csv` | Height of each outline from its own scale bar |
| `video/` | The video and the code that draws it |

## Known issues

- One sheet per species: a sheet can be unusual. The *L. brevifolia* plant (134 cm) is taller than any published height
  found (90 cm).
- `size` in `shape/measures.npz` and `shape/candidates.npz` assumes 30 pixels per cm for every outline and is not a
  height. Use `heights.csv`.
- The video draws one outline per species, scaled to the mean height of its outlines (*L. cardinalis*: a 47 cm outline drawn
  at 39 cm).
- The DNA tree is built here from part of the reads; it is not the tree of the paper.
- *L.* × *rogersii*, described as a hybrid, is left out of the main test.

## Run

Python 3.10 with numpy, scipy, scikit-image, torch and transformers; skia-python 144 for the video. `OUTLINES` is the
folder with the Zenodo outlines.

```
cd dna && mkdir -p fq && cut -f1 plants.tsv | xargs -P 4 -n 1 ./fetch.sh && python dna.py
cd ../shape && export OUTLINES=/path/to/outlines && python measures.py && python choose.py
cd .. && python test.py
cd video && python prep.py && python day23.py
```

Code and analysis by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
