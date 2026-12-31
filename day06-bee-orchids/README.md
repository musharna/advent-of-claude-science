# Day 6: do bee orchids fool AI models too?

Bee orchids (*Ophrys*) get pollinated by male bees that mistake the flower's lip for a female insect.
This checks whether general image models, asked for an insect, also pick out the lip.

![SAM 3 "insect" outlines on bee orchids, and hit rates](figures/sam_insect.png)

Rechecked on [Day 18](../day18-correction/): the SAM 3 result holds; CLIP's pass in the naming test does not (Known issues).

## Data

- Photos: research-grade iNaturalist observations with CC0 or CC BY photos, one photo per
  observation. First set: 1,965 photos of 39 *Ophrys* species (20 or more observations, at most 60
  photos each), 360 of six non-mimic orchid genera (*Anacamptis*, *Cephalanthera*, *Dactylorhiza*,
  *Himantoglossum*, *Orchis*, *Serapias*), 342 of six genera of the bees and wasps that *Ophrys* mimics
  (*Andrena*, *Eucera*, *Colletes*, *Osmia*, *Argogorytes*, *Bombus*). Held-out set: observations 61
  to 90 per taxon, same order: 640 photos of 26 *Ophrys* species, 298 of 10 other orchid genera (adds
  *Neotinea*, *Gymnadenia*, *Platanthera*, *Epipactis*). The photos are not included: `photos.csv` and
  `heldout.csv` list credit, license and URL, and `fetch_inat.py` / `fetch_heldout.py` download them.
- Pollinators: Joffard et al., Journal of Ecology 107: 478-490 (2019),
  doi:10.1111/1365-2745.13013; data on Dryad, doi:10.5061/dryad.58n11j4 (CC0), in `joffard2018/`.

## Files

| Path | What it is |
|---|---|
| `fetch_inat.py`, `fetch_heldout.py` | Photo lists and downloads |
| `_sam3.py`, `sam_rate.py`, `sam_test.py` | SAM 3 "insect" and "bee" on every held-out photo (GPU); the held-out test |
| `other_models.py`, `other_test.py` | Five other models on the same photos (GPU); their test |
| `embed.py`, `analyze.py` | BioCLIP 2 and CLIP embeddings (GPU); embedding scores and the pollinator test |
| `crop.py`, `make_crop_csv.py`, `overlay.py` | Crop check (GPU); contact sheet of what SAM 3 called an insect |
| `fig_candidates.py`, `fig_main.py`, `fig_models.py` | Figures |
| `anim_masks.py`, `anim_sam.py`, `anim_models.py` | Clips `video/sam_insect.mp4` and `video/models.mp4`; the photos in the first one's grid are listed in `video/credits.txt` |
| `fonts/` | Inter (SIL Open Font License, `OFL.txt`) |
| `heldout_sam.csv` | One row per held-out photo: `n_insect`, `n_bee` (SAM 3 instances with score 0.5 or more), `s_insect`, `s_bee` (best score) |
| `other_scores.csv` | `set` (`first`: bee and wasp photos, for thresholds; `heldout`), `owl`, `gdino` (best box score), `qwen` (answer) |
| `emb_<model>_heldout.npz` | Held-out image embeddings (`img`, `heldout.csv` order) and the four prompt embeddings (`txt`) |
| `crops.csv` | `insect_on_orchid` (SAM 3 found an insect on an orchid photo), `crop` (crop path) |
| `results/sam_heldout.txt`, `results/other_models.txt` | Rates, ratios with 95% CI, verdicts; SAM 3 rates per taxon |
| `results/summary.txt`, `results/summary_crop.txt` | Embedding scores, full photos and crops |
| `results/scores_<model>.csv`, `results/species_<model>.csv` | Per photo and per taxon: `score` (image-only insect score), `p_bee`, `p_wasp`, `p_fly`, `p_insect` (zero-shot), `cos_<genus>` (cosine to the genus mean) |
| `results/blind_check_key.csv` | The 60 photos of the blind check |

## Methods

1. SAM 3 (`facebook/sam3`), prompt "insect": a photo is a hit if any instance scores 0.5 or more.
   Ratio of hit rates, bee orchids over other orchids, with a 95% CI from 2,000 resamples of taxa.
   Pass: lower bound over 2, fixed before the held-out photos were fetched. "bee" is reported alongside.
2. Other models, same photos and rule. OWLv2 (`google/owlv2-base-patch16-ensemble`) and Grounding
   DINO (`IDEA-Research/grounding-dino-base`), query "an insect", threshold = the best-box score that
   finds an insect in 90% of first-set bee and wasp photos. Qwen2.5-VL-3B-Instruct, "Is there an
   insect in this photo? Answer yes or no.", greedy. BioCLIP 2 (`imageomics/bioclip-2`) and CLIP
   ViT-L/14 (OpenAI), zero-shot over "a photo of a bee / wasp / fly / flower"; a hit is any answer
   but flower.
3. Blind check: 60 random held-out bee orchid photos with a SAM 3 hit, species hidden, looked at by
   eye for a real insect.
4. Embeddings, first set: image-only insect score = cosine to the mean insect photo minus cosine to
   the mean non-mimic orchid photo, each photo's own genus left out; AUC bee orchid vs other orchid,
   95% CI from resampling taxa. Pollinators: species pollinated only by *Andrena* (11) vs only by
   *Eucera* (11), cosine to the own pollinator's mean minus the other's, 10,000 label permutations.
5. Crop check: orchids cropped to SAM 3's largest "flower" (box plus 15% a side); orchid photos with
   an "insect" on the flower dropped.

transformers 5.17.0 (SAM 3, Qwen2.5-VL) and 5.27.1 (OWLv2 on gray-padded images, Grounding DINO), open_clip 3.3.0,
torch 2.10 / 2.7,
pandas 2.2.3, scipy 1.17.1.

## Results

| Model | Bee orchids | Other orchids | Ratio (95% CI) | Pass |
|---|---|---|---|---|
| SAM 3, "insect" | 49% (316/640) | 12% (35/298) | 4.2 (2.7-7.1) | yes |
| BioCLIP 2 | 41% | 12% | 3.4 (1.6-11) | no |
| Grounding DINO | 36% | 48% | 0.75 (0.59-0.96) | no |
| CLIP ViT-L/14 | 10% | 1.3% | 7.5 (2.5-) | yes |
| Qwen2.5-VL-3B | 7% | 3% | 2.6 (1.3-5.5) | no |
| OWLv2 | 4% | 0.3% | 13 (2.8-) | yes |

SAM 3 "bee": 27% vs 9%, ratio 2.8 (1.8-4.8). SAM 3 hit rate per species with 12 or more photos:
14% (*O. fusca*) to 100% (*O. cretica*). Blind check: no real insect in 60 of 60 (95% upper bound
about 5%). First-set embedding AUC, bee orchid vs other orchid: CLIP 0.83 (0.79-0.86), crops 0.82;
BioCLIP 2 0.77 (0.65-0.87), crops 0.74 (0.56-0.86). Pollinator test: p 0.0004 (BioCLIP 2), 0.014
(CLIP), but sets of random photos also pass 15-29% of the time (Known issues).

![six models on the held-out photos](figures/models.png)

## Known issues

- The CLIP and BioCLIP 2 naming test sets "bee", "wasp" and "fly" against "flower". Against "orchid" or the photo's
  own genus, CLIP calls 0.5-3% of bee orchids an insect, no more than other orchids; with a full list of names it names
  97% as orchids and 0% as insects (`../day18-correction/panel7/day06/`, `panel8/`). The detector results do not
  weigh one word against another and are unaffected.
- CLIP ViT-L/14 was first built with GELU instead of the QuickGELU its weights were trained with (open_clip warns, it
  doesn't fail); numbers here are rerun with QuickGELU; the posted clip shows the old numbers: CLIP 11% vs 0.3%.
- OWLv2 and Grounding DINO first ran under transformers 5.17.0, which pads OWLv2 images with black (its weights
  were trained on gray padding) and loads Grounding DINO's decoder box head untrained without a warning
  (`_detectors.py` now checks it). Numbers here are rerun; transformers 4.49 gives the same verdicts. The posted
  clip shows Grounding DINO 38% vs 53%.
- No upper CI bound for CLIP and OWLv2: some resamples have no other-orchid hits.
- *Andrena*- and *Eucera*-pollinated species fall mostly in different *Ophrys* clades, so the
  pollinator test does not separate pollinator from relatedness.
- The crop check's insect filter removed 44% of bee orchid photos against 10% of other orchids, and
  most of those removed were the lip called an insect; `summary_crop.txt` scores the photos left.
- Wasp-pollinated species with photos: 2, too few to test.
- The embedding AUC (0.83, 0.77) reads how unlike other orchids a photo is, not how like an insect: orchid photos
  blended toward snake photos pass it too (CLIP at a 20% blend, BioCLIP 2 at 50%). Cosine to the insect photos alone
  gives AUC 0.76 (CLIP) and 0.47 (BioCLIP 2).
- The pollinator test passes (p < 0.05) in 15% (CLIP) and 29% (BioCLIP 2) of draws with two random sets of 30
  non-*Ophrys* photos in place of the bee genera. Its p is a shift between the two groups, not species sitting nearer
  their own pollinator: with CLIP, 0 of 11 *Andrena*-pollinated species are nearer *Andrena* than *Eucera*; with
  BioCLIP 2, 4 of 11 *Eucera*-pollinated species are nearer *Eucera*.

## Run

`fetch_inat.py`, `fetch_heldout.py`; then with a CUDA GPU and the gated `facebook/sam3` weights:
`sam_rate.py heldout.csv heldout_sam.csv`, `other_models.py`, `embed.py`, `embed.py heldout.csv
_heldout`, `crop.py`, `make_crop_csv.py`, `embed.py photos_crop.csv _crop`. No GPU: `sam_test.py
heldout_sam.csv`, `other_test.py`, `analyze.py`, `analyze.py photos_crop.csv _crop`, `fig_models.py`,
`anim_models.py`. Figures and clip 1: `fig_candidates.py`, `anim_masks.py` (GPU), `fig_main.py`,
`anim_sam.py`.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
