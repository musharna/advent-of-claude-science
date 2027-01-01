# Day 23: what color was a pressed flower when it was alive?

142 pressed flowers, each paired with a photo of a living flower of the same species, taken the same day within
200 m. How does pressing change the color, and can a filter guess it back? Video: [video/day23.mp4](video/day23.mp4)

## Data

- Pressed: photos of herbarium sheets on [GBIF](https://www.gbif.org), pressed 2018 to 2025.
- Living: the iNaturalist photos GBIF links to those sheets, up to three per plant.
- 158 pairs passed a picture check; 142 (126 species) are left after 16 bad ones were dropped.

## Results

| | Flowers | What they had been alive |
|---|---|---|
| Pressed tan or pale yellow | 62 | 27 white, 14 yellow, 10 purple-blue, 7 pink, 4 orange-red |
| Pressed bright yellow | 24 | 24 yellow |

| Guess at the living color | Mean error (CIEDE2000), 142 pairs | All 158 pairs |
|---|---|---|
| Filter | 16.8 | 18.0 |
| Pressed color as it is | 21.8 | 23.5 |
| One best color for every flower | 23.7 | 23.2 |

The filter's error is 23% lower than the better of the other two guesses (p = 0.0001). It was closer than the pressed
color for 107 of 142 flowers. Two photos in the same iNaturalist record differ by 9.7 on average (177 photo pairs).

## Methods

SAM 3 outlined the flowers. AI readers who saw one picture at a time kept those outlined on open petals. Petal color is
the largest of three color groups inside the outline, green left out. The filter is a kernel ridge regression from
pressed to living color (Lab); every flower is guessed by a filter that never saw its genus.

## Files

| Path | What it is |
|---|---|
| `pairs.csv` | One row per pair: GBIF ids, both colors, the filter's guess, the color name given by an AI reader |
| `picture_checks.csv` | The 902 pictures checked and which were kept |
| `analyze.py`, `result.txt` | The test and its output |
| `side_checks.py`, `side_checks.txt`, `living_photos.csv` | The straight-line rule, same-species guide, photo differences and color cutoffs below; the petal color in each living photo |
| `scripts/` | Finds the pairs, downloads and outlines the pictures, measures the petals |
| `video/` | `cards.py` cuts the pictures and adds the filter; `day23.py` draws the video |
| `PREREG.md`, `DEVIATIONS.md` | Rules set before the colors were compared, and changes |

## Known issues

- The line between pale and bright yellow (chroma 40) was chosen after seeing the data. At 35, 26 of 27 bright yellow
  flowers had been yellow; at 30, 29 of 35. Tan or pale yellow ones were more often white than yellow at every line from
  30 to 50.
- The living photo may show another plant, and neither picture has a color chart.
- The filter has no edge over a straight-line rule (18.0 on all pairs). Where another plant of the same species is in
  the set (31 pairs), its color is the better guide: 15.9 against 19.8.
- It hardly helps with reds and oranges (19.1 against 21.6, 12 flowers).
- Every sheet is recent. Nothing here says it works on old specimens.
- *Lupinus polyphyllus* (5082872332): the living color was measured on shaded petals and is too dark.

## Pictures in the video

All CC BY 4.0, cropped; the filter is added where marked. Sheets: Museum of New Zealand Te Papa Tongarewa, and the
National Herbarium of New South Wales (*Aristea*).

| Flower | Sheet | Living photo |
|---|---|---|
| Great willowherb, *Epilobium hirsutum* | [SP123611](https://collections.tepapa.govt.nz/object/2405747) | naturewatchwidow, [iNaturalist 264610214](https://www.inaturalist.org/observations/264610214) |
| White ramping-fumitory, *Fumaria capreolata* | [SP112193/A](https://collections.tepapa.govt.nz/object/2006956) | naturewatchwidow, [iNaturalist 93232134](https://www.inaturalist.org/observations/93232134) |
| Blue stars, *Aristea ecklonii* | [NSW1248175](https://www.gbif.org/occurrence/5210323349) | Thomas Mesaglio, [iNaturalist 258437205](https://www.inaturalist.org/observations/258437205) |
| Scarlet river lily, *Hesperantha coccinea* | [SP123682](https://collections.tepapa.govt.nz/object/2414014) | naturewatchwidow, [iNaturalist 269890796](https://www.inaturalist.org/observations/269890796) |
| Matted pratia, *Lobelia pedunculata* | [SP127304](https://collections.tepapa.govt.nz/object/2495749) | Leon Perrie, [iNaturalist 325152193](https://www.inaturalist.org/observations/325152193) |

## Run

`python analyze.py` (2 minutes) and `python side_checks.py` (under 1 minute), with numpy, scikit-image and scikit-learn.
The video needs OpenCV, skia-python 144 and ffmpeg.

Code and text by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
