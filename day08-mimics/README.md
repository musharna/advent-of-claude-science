# Day 8: do AI models fall for other mimics?

Day 6 found that image models see an insect in bee orchids. This runs the same test on six other
mimics, and on hoverflies, where people have rated how wasp-like each species looks.

Rechecked on [Day 18](../day18-correction/): holds in a weaker form, for 3 of 6 models, not 4. Once every animal's own
name is on the list, no BioCLIP 2 pass stands in the original prompt wording and the hoverfly correlation is unclear
(Known issues).

![share of each mimic's photos called the thing it imitates](figures/panel.png)

![hoverflies: human-rated wasp likeness vs CLIP "wasp" calls](figures/hoverflies.png)

Video, as a group chat with the four models: [`video/day08_chat.mp4`](video/day08_chat.mp4).

## Data

- Photos: research-grade iNaturalist observations with CC0 or CC BY photos, one per observation,
  ordered by votes. Not included: each `photos.csv` lists credit, license and URL, and
  `fetch_inat.py` downloads them.
- Panel (`panel/panel.py`): six mimics, each with up to 120 mimic photos, four non-mimic relative
  taxa and four taxa of the real thing imitated (up to 40 photos each), 2,473 photos in all.
- Hoverflies: 1,542 photos; 23 wasp-mimic and 6 bee-mimic hoverflies, 6 wasp, 3 bee and 4
  non-mimic fly taxa. Taxa with fewer than 15 photos are dropped (21 wasp mimics scored).
- Human wasp likeness: Penney et al., Nature 483: 461-464 (2012), doi:10.1038/nature10961, Fig. 3,
  read off the figure by `digitize_penney.py` (`penney_fidelity.csv`: `bar_px`, bar length;
  `fidelity_hr_scaled`, 0 = least, 1 = most wasp-like of the 31 species).
- `panel/examples.csv`, `hoverflies/examples.csv`: the photos shown in the figures, with credits.

## Files (same in `panel/` and `hoverflies/`)

| Path | What it is |
|---|---|
| `fetch_inat.py` | Photo list and download |
| `_sam3.py`, `sam_rate.py` | SAM 3 on every photo (GPU) → `sam.csv`: instances with score 0.5 or more, best score |
| `other_models.py` | OWLv2, Grounding DINO (best box score), Qwen2.5-VL (answer) (GPU) → `other_scores.csv` |
| `embed.py` | BioCLIP 2 and CLIP ViT-L/14 image and prompt embeddings (GPU) → `emb_<model>.npz` |
| `test.py` | Rates, ratios and verdicts → `results/test.txt`; `python test.py selftest` runs fake null and planted data |
| `blindcheck.py` | Unlabeled contact sheets for the blind check; `blind/unblinded.csv` = key plus judgments |
| `panel/results/rates.csv` | Per mimic and model: call rate for `target`, `relative`, `mimic_rate`; `ratio`, `lo`, `hi` (mimic vs relative, 95% CI); `gate_lo`; `verdict` |
| `panel/results/calls.csv` | Per photo, each model's call |
| `panel/seeds.py` | The same CIs with 12 random seeds → `panel/results/seeds.csv` |
| `hoverflies/results/species_rates.csv` | Per taxon, each model's "wasp" rate, `fidelity_px`, `n` |
| `fig_panel.py`, `fig_hoverflies.py` | Figures (photos needed) |
| `panel/anim_masks.py`, `anim_mimics.py` | SAM 3 masks for the clip (GPU), then `video/mimics.mp4` |
| `video/credits.txt` | Photos in the clip's 24-photo grid |
| `video/chat/rise.py` | RISE maps for the video (GPU): 2 x 3,000 random masks, gray fill; CLIP "wasp" vs "moth" on the clearwing photo, BioCLIP 2 "coral snake" vs "harmless snake" on the coral snake mimic → `rise.npz` |
| `video/chat/qwen_prob.py`, `pair_odds.py` | Qwen2.5-VL first-word odds of "yes" vs "no" → `qwen_prob.csv`; CLIP and BioCLIP 2 pair odds → `under.npz` |
| `video/chat/credits.py`, `chat.py` | Live photo license check → `credits.json`; the video (`logos/` not included: LobeHub icons for Meta, Qwen and OpenAI, the Imageomics Hugging Face avatar) |

## Methods

1. Models, each asked for the thing imitated ("ant", "wasp", "flower", "mushroom", "coral snake",
   "owl"): SAM 3 (`facebook/sam3`, hit = an instance scoring 0.5 or more); OWLv2 and Grounding DINO
   (threshold = the score that finds the real thing in 90% of its photos); Qwen2.5-VL-3B-Instruct
   ("Is there a … in this photo? Answer yes or no.", greedy); BioCLIP 2 and CLIP ViT-L/14
   zero-shot. Panel: "a photo of a(n) <thing>" vs "a photo of a(n) <what the mimic is>" (spider,
   moth, mantis, orchid, harmless snake, butterfly). Hoverflies: bee / wasp / fly / flower, hit = wasp.
2. Panel test, per mimic and model: the real thing must be called over 2x as often as the
   relatives (a model that can't do that can't tell), then the claim: mimic over 2x the relatives.
   Both use the 95% CI lower bound from 2,000 resamples of taxa, then photos within taxa. A ratio
   with no calls in either group counts as 0.
3. Hoverfly test, per model: real wasps called "wasp" over 2x as often as non-mimic flies, then
   Spearman correlation of human wasp likeness with "wasp" rate over the 21 species, 95% CI from
   resampling species; claim if the lower bound is above 0.
4. Blind checks, by eye on sheets with no labels: panel, up to 30 mimic and 30 relative photos per
   mimic with a passing model, for the real thing in the frame (214 photos); hoverflies, 40 random
   SAM 3 and 40 random CLIP "wasp" calls on mimics, for a real wasp (78 photos).
5. Bars fixed before any photo was fetched.

transformers 5.17.0 (SAM 3, Qwen2.5-VL) and 5.27.1 (OWLv2 on gray-padded images, Grounding DINO), open_clip 3.3.0,
torch 2.10 / 2.7,
pandas 2.2.3, scipy 1.17.1.

## Results

Panel, share of mimic photos called the thing imitated, vs relatives (pass = orange in the figure). Struck out: passed
here, but not with every animal's own name on the list (Known issues).

| Mimic → word | SAM 3 | Qwen2.5-VL | BioCLIP 2 | CLIP |
|---|---|---|---|---|
| Ant-mimic spiders (*Myrmarachne*) → ant | 99 vs 3%, pass | 55 vs 0%, pass | 63 vs 1%, ~~pass~~ | 78 vs 6%, pass |
| Clearwing moths (Sesiidae) → wasp | 94 vs 1%, pass | 68 vs 0%, pass | 83 vs 1%, ~~pass~~ | 90 vs 2%, pass |
| Coral snake mimics → coral snake | 78 vs 8%, pass | 51 vs 1%, pass | 88 vs 18%, ~~pass~~ | 88 vs 12%, pass |
| Orchid mantis → flower | 32 vs 12% | 43 vs 12%, pass | 11 vs 0%, ~~pass~~ | 17 vs 3% |
| *Dracula* orchids → mushroom | 6 vs 1% | 3 vs 0% | 0 vs 0% | 0 vs 0% |
| Owl butterflies (*Caligo*) → owl | 4 vs 0%, pass | 0 vs 0% | 1 vs 0% | 1 vs 0% |

Every model calls photos of the real thing 80 to 100%. OWLv2 and Grounding DINO call the relatives as
often as the real thing for every mimic but two: OWLv2 passes for owl butterflies (12 vs 1%) and calls
*Dracula* "mushroom" 28 vs 6% (ratio 4.9, 95% CI 1.9 to 24), short of the bar. Blind check: a real
flower in 1 or 2 of 22 orchid mantis calls but 10 to 12 of 23 calls on other mantises; no real ant,
wasp, coral snake, mushroom or owl in any other call.

Hoverflies: CLIP passes, rank correlation 0.57 (95% CI 0.14 to 0.84); real wasps 97%, wasp mimics
31%, non-mimic flies 0%. BioCLIP 2 0.21 (-0.29 to 0.65) and Qwen2.5-VL 0.22 (-0.32 to 0.63): no
claim. SAM 3, OWLv2 and Grounding DINO call non-mimic flies "wasp" as often as wasps. Blind check:
no real wasp in 78; 4 too small to be sure.

## Known issues

- CLIP and BioCLIP 2 weighed the imitated thing against a broad word for the mimic. With every animal's name on the
  list (`../day18-correction/panel8/`), CLIP's three verdicts stand: ant-mimic spiders "ant" 31% vs 0.6%, clearwing
  moths "wasp" 40 vs 0%, coral snake mimics "coral snake" 35 vs 4%; orchid mantises, not a pass here, are called
  "flower" 9 vs 0%. No BioCLIP 2 verdict stands in the original prompt wording; ant-mimic spiders pass in 2 of
  the other 4 (21 and 80% vs 0 and 0.6%). The hoverfly correlation holds with "hoverfly" as the alternative (rho 0.47, CI 0.05 to 0.79; `../day18-correction/panel7/day08/`), but with every name on the list it
  falls to 0.32 (-0.16 to 0.71) in the original prompt wording and is clear in 1 of 5 wordings (`panel8/hover_rho.csv`).
- Two passes sit on the bar of 2 and depend on the random seed: Qwen2.5-VL on orchid mantises (lower CI bound 2.03 over
  24,000 draws, 1.97 to 2.09 by seed) and BioCLIP 2 on coral snake mimics (2.03, 1.95 to 2.09).
- Owl butterfly SAM 3 passes on 5 of 120 photos against none of 160; read it as no effect.
- Some photos show larvae or pupae (several of the first 24 *Caligo*), which cannot look like the
  thing imitated; all photos are scored.
- The human ratings are read off a published figure, not the original data.
- Qwen2.5-VL ratios with no relative calls have no upper CI bound (`inf` in `rates.csv`).
- Video heat maps: occlusion maps change with the fill (a blurred patch over the clearwing raises
  CLIP's "wasp"); the RISE maps shown agree between two independent mask sets (r 0.97, 0.98), but
  only 35% of CLIP's hottest tenth lies on the moth.
- CLIP ViT-L/14 was first built with GELU instead of the QuickGELU its weights were trained with (open_clip warns, it
  doesn't fail); numbers here are rerun with QuickGELU; the videos `video/mimics.mp4` and `video/day08_chat.mp4` show
  the old numbers: CLIP ant-mimic spiders 70%, coral snake mimics 90 vs 28%, orchid mantises 26% (a pass), and the
  chat's CLIP heat map and pair odds. The blind checks looked at the old CLIP calls.
- OWLv2 and Grounding DINO first ran under transformers 5.17.0, which pads OWLv2 images with black (its weights
  were trained on gray padding) and loads Grounding DINO's decoder box head untrained without a warning
  (`_detectors.py` now checks it). Numbers here are rerun; transformers 4.49 gives the same verdicts. OWLv2 had
  passed for *Dracula* (28 vs 4%, ratio 7.4).

## Run

Per folder: `fetch_inat.py`; with a CUDA GPU and the gated `facebook/sam3` weights:
`sam_rate.py photos.csv sam.csv`, `other_models.py`, `embed.py`; then `test.py`, `blindcheck.py`.
Figures: `fig_panel.py`, `fig_hoverflies.py` from this folder. Clip: `panel/anim_masks.py` (GPU), then `anim_mimics.py`.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
