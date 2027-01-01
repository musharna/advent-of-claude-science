# Day 9: BioCLIP 2 can tell an animal is white. Can it still name it?

Day 7 found a direction in BioCLIP 2's embedding that picks out white animals. This asks whether the model
still names white animals right, and what helps when it doesn't.

Rechecked on [Day 18](../day18-correction/): holds. With only contiguous-US species on the name list, white hawks are named
right 52% of the time, not 43% (normal hawks 81%; Known issues).

![Day 7's white animals: named right, normal vs white photos](figures/before.png)

![Two fixes compared](figures/two_fixes.png)

Video: [`video/white_names.mp4`](video/white_names.mp4).

## Data

- Model: [BioCLIP 2](https://huggingface.co/imageomics/bioclip-2), zero-shot over 1,431 US bird and mammal
  species (iNaturalist research-grade top lists, `data/labelset_d.json`).
- White and normal photos of gray squirrel, American robin, red-tailed hawk, house sparrow and American crow:
  Day 7's test set and random normals, reused from `../day07-white-coats/data/` (231 white, 150-400 normal each).
- Fix test set: 6,344 normal photos of 66 species, plus atypical photos (dead, female, tracks, eggs, bones)
  used only to train the general fix (`data/manifest_e.json`, `manifest_f.json`, embeddings `emb_ef.npz`).
- Photos are not included; manifests list observation, photo, license and URL. Figures use only CC BY and CC0
  photos, licenses checked live on iNaturalist; the shown photos are cropped and levels-adjusted.

## Results

| species | normal | white | white, same-species reference | white, general fix |
|---|---|---|---|---|
| gray squirrel | .90 | .92 | .94 | .86 |
| American robin | .87 | .91 | .91 | .98 |
| red-tailed hawk | .78 | .43 | .61 | .72 |
| house sparrow | .88 | .53 | .67 | .56 |
| American crow | .63 | .63 | .73 | .83 |

Share named right. White hawks are most often called Hawaiian Hawk (10 of 46), which has no records in the contiguous
US (Known issues), and white sparrows Island Canary (7 of 45).

- Same-species reference: one extra reference per species, the mean of its white photos by other observers.
  Pooled gain +.085 (95% CI .051 to .123), just under the +.10 set in advance; normal photos .809 → .811.
- General fix: one linear adapter trained on other species, needing no white photos of the test species.
  Pooled gain +.101 (.046 to .157); normal photos .809 → .744 (710 newly wrong, 299 newly right).
- Do wrong answers lean toward white species? Unclear (+3.7 percentile points, CI −2.5 to 10.0; bar +10).

Details: `RESULTS_D.md` (normal vs white), `RESULTS_I.md` (general fix), `RESULTS_P.md` (wrong answers),
`RESULTS_Q.md` (same-species reference), each with its plan written before the run (`PREREG_*.md`).

## Files

| Path | What it is |
|---|---|
| `scripts/01`–`02` | Label set, text embeddings, normal vs white (D) |
| `scripts/03`–`05` | Fix test set: fetch, BioCLIP 2 image embeddings |
| `scripts/06_adapter.py` | General fix (I) |
| `scripts/07`, `07b` | Wrong answers vs whiteness (P) |
| `scripts/08_white_reference.py` | Same-species reference (Q) |
| `results_*.json` | All numbers in the RESULTS files |
| `video/`, `figures/` | 40 s video, stills; `video/src/` builds them |

## Known issues

- The PREREG files are kept as written and use working names: `15a`/`15_species_id` = `01`/`02`,
  `09_adapter` = `06`, `20_white_guesses` = `07`, `21_white_reference` = `08`; `albino-pilot/data/` and
  "the pilot" = `../day07-white-coats/data/`; PREREG Q's "Day 8 (orchids)" is unposted orchid work.
- The same-species reference needs white photos of each species; 30-63 were used here.
- `video/src/` reads fonts and photos from local paths.
- The label set includes Hawaii-only and cage birds (Hawaiian Hawk and Laysan Finch have no records in the
  contiguous US). Limited to species with 10 or more such records, the pooled white-normal gap is .104 (.042 to
  .167), not .124; white hawks are named right .52 of the time (normal .81), and their wrong names become Snowy Owl and other
  hawks (`audit/`).
- The general fix's +.101 rests on those labels: over that limited label set it gains +.075, under the +.10 bar,
  mostly from hawk and crow (+.20 each), with a similar cost to normal photos (.852 → .777) (`audit/`).
- Wrong answers on white photos: weighting each species equally, the lean is +10.6 (4.5 to 16.6) and meets the +10
  bar, but that weighting was chosen after the result and squirrel and robin have only 5 and 4 wrong answers. The
  tail of wrong answers leans white (+17, 7 to 27) (`audit/`).
- The general fix's white gain sits on its +.10 bar. Of the 206 photos it uses that were checked by eye, 79 failed
  (2 of 14 white, 77 of 192 normal); without them the gain is +.099 (.045 to .150), under the bar, and with the 16
  unsure photos also dropped it is +.109 (.053 to .164). The cost to normal photos holds (.811 → .750).

Jaret Arnold. Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
