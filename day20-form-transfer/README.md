# Day 20: do Cattleya purpurata form names carry over to other orchids?

Day 11 learned the grower forms of *Cattleya purpurata* (alba, coerulea, rubra...) from photos. Here each form
becomes one direction in OrchidCLIP's features, learned on *C. purpurata* only, and is tried on Flickr photos of 36
other species whose posters named the same form. Colors alone and shuffled labels are the controls.

## Data

- Directions: *C. purpurata* Flickr photos from Day 11 with a form label: 1,839 lip-color and 632 petal photos
  (2,379 photos; some carry both).
- Test: 12,916 Flickr photos of 32 *Cattleya*/*Laelia* and 4 *Phalaenopsis* species, labeled by form words in the
  title; 123 (species, form) pairs. Search, labels and photo list are `../day19-color-forms/flickr/` (same files).
- Negatives ("plain"): posts that name no form, plus 349 "tipo/typica" posts. "Coerulea" on *C. purpurata* includes
  werkhauseri and ardósia.

## Files

| Path | What it is |
|---|---|
| `PREREG_transfer.md` | Tests, verdict rules and controls, with hashes of the scorer and photo list |
| `score_transfer.py` → `results/transfer_real.json` | Scorer; per form: A, CI, shuffled-label bar, colors-only A, per species |
| `results/harness_{planted,null}.json` | The scorer on a planted answer and on labels shuffled within species |
| `nearest_form_posthoc.py` → `results/nearest_form_posthoc.json` | Which direction each form photo moves along most (exploratory) |
| `RESULTS_transfer.md` | Results tables |
| `audit/` | Checks run after the results: flower-color control (`fg_extract.py`, `audit.py` → `audit_results.json`), photographer overlap and centering (`audit2.py`, `axis_mean.py`, `sens.py`, `checks.py`) |
| `fig/photo_scores.py` → `photo_scores.csv`, `photo_scores_purpurata.csv` | Per-photo score on each direction; posters named only for openly licensed photos |
| `fig/video/` | `day20.py` + `data.py` + `style.py` → `day20.mp4`; `REPLY=1` → `reply_s7/s8/s9.png` (skia-python, ffmpeg) |
| `morph/ipa_morph.py`, `bases.csv`, `bases/`, `images/` | Image-generator illustrations |
| `credits.txt` | Title, link and license of every photo shown or used as a morph base |

## Methods

Direction for form f: mean OrchidCLIP embedding (fused [orchid-clip-v8](https://huggingface.co/musharna/orchid-clip-v8)
and [orchid-clip-v9cw05](https://huggingface.co/musharna/orchid-clip-v9cw05), fine-tunes of BioCLIP 2 and BioCLIP 2.5;
1,792 numbers, unit length) of
*C. purpurata* photos labeled f minus the mean of all 2,379 labeled *C. purpurata* photos, each mean taken over
photographer groups. Score: projection on the direction. A: probability that a form photo of a species scores above a
plain photo of the same species, averaged over species. 95% CI: 2,000 resamples of photographers. Bar: 95th percentile
of A over 200 directions learned from shuffled *C. purpurata* labels. Carries over: A above the bar and CI above .50.
Colors only: the same rule on a whole-image 192-bin HSV histogram. Flower colors (audit): the same rule on Day 11's
flower-pixel color features (best of three variants), with photographer-resampled CIs on the difference.

Morphs: the same rule in IP-Adapter's image-encoder features (OpenCLIP ViT-H, h94/IP-Adapter), added k times
(k = 0-4) to a base photo's embedding, rescaled to the base's length and decoded with SDXL 1.0 (img2img strength 0.9,
IP-Adapter scale 0.8, 30 steps, seed 7). k = 1 is the average *C. purpurata* form-vs-all gap; k = 0 is the
generator's redraw. Illustration only.

Python 3.14.4, numpy 2.5.5, scipy 1.18.1, skia-python 144.1 (these reproduce `transfer_real.json` exactly);
morphs: diffusers 0.30.3, torch 2.11.0.

## Results

| Form | Species | A | 95% CI | Bar | Colors only | Flower colors | A − flower colors [95% CI] | Verdict |
|---|---|---|---|---|---|---|---|---|
| alba | 36 | .958 | .941-.966 | .945 | .750 | .934 | +.024 [.006, .036] | carries over |
| coerulea | 31 | .855 | .836-.873 | .809 | .683 | .806 | +.049 [.030, .074] | carries over |
| rubra | 11 | .809 | .760-.846 | .664 | .706 | .784 | +.025 [−.014, .062] | carries over |
| semialba | 23 | .797 | .762-.824 | .811 | .693 | .810 | | unclear |
| suave | 6 | .596 | .507-.642 | .777 | .591 | .854 | | unclear |
| vinicolor | 3 | .507 | .446-.586 | .644 | .505 | .521 | | does not |

All three carry over. Over flower color alone, coerulea gains the most, alba a little, and rubra's gain is within
noise (its CI crosses 0). Petal
forms (flammea, striata) have no verdict: on the planted answer every shuffled petal direction also scored A = 1.0,
so the test cannot pass them (`harness_planted.json`).

## Known issues

- The shared mean includes the pigmented petal-labeled photos, so every lip direction, shuffled ones too, carries a
  "paler flower" component: shuffled bars sit at .48-.79 and `generic_shift_A` is .36-.83. Centered on lip-color photos
  only (`audit/axis_mean.py`), bars fall to .63-.73 and alba, coerulea, rubra and semialba all clear them.
- 8,009 test photos (62%) are from 260 photographers who also posted *C. purpurata* training photos (rubra: 74 of 77
  training photos). Without them: alba .946 (bar .940), coerulea .847 (.806), rubra .789 (.717, 3 species).
- Labels are title words: 5 of 1,928 alba photos are semi-albas ("s/ alba"), 5 rubra are the clone 'Pérola Rubra'.
- Sanguinea has no test: no other species in the harvest is labeled sanguinea.
- Most Flickr photos are all rights reserved: used for analysis, not shown or shared. Scripts read embeddings and
  photos from local paths (training side from Day 11); embeddings are not included.

## License

Code: MIT (repository license). `fig/video/day20.mp4`, the reply images and `morph/images/`: CC BY-SA 4.0 (three
morph bases are CC BY-SA 2.0). Base photos in `morph/bases/`: their owners' licenses, in `credits.txt`. Fonts in
`fig/video/fonts/`: SIL OFL and the DejaVu license.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
