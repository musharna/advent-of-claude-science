# Day 2: white orchid forms, found by a model fine-tuned without color labels

Does an orchid ID model fine-tuned only on photos paired with species names set the rare white (alba) form
apart from the usual pink, and can that find albas in other species?

![11 of the forms found, 118 species in all](figures/day2_reply_3_wall.png)

Eleven of the 118 forms found, one per species. About 63 of the 118 are white or near-white; the rest are mostly
yellow, orange or green.

Rechecked on [Day 18](../day18-correction/): holds in a weaker form, for that reason.

## Data

- Model: fused embeddings (768 + 1,024 numbers) of [orchid-clip-v8](https://huggingface.co/musharna/orchid-clip-v8)
  (BioCLIP 2 ViT-L/14 fine-tune) and [orchid-clip-v9cw05](https://huggingface.co/musharna/orchid-clip-v9cw05)
  (BioCLIP 2.5 ViT-H/14 fine-tune). No color or form labels in training.
- 1,695 iNaturalist photos of *Cypripedium acaule* f. *albiflorum* (`hunt/ALBA_OBS_IDS.txt`) and pink
  *C. acaule* photos.
- Gallery: photos of 25,310 orchid species from iNaturalist and other sources. Photos, embeddings and the
  image database are not in this repository; scripts are as run and read them from local paths.

## Files

| Path | What it is |
|---|---|
| `hunt/fetch_alba.py`, `download.py`, `alba_embed.py` | Alba photos and their embeddings |
| `hunt/step4_prep.py` | White direction; ranks photos within each species along it |
| `hunt/step4_color.py` | SAM 3 flower masks and pigment on the top-ranked photos |
| `hunt/spec_*.py`, `review_chooser.py`, `export_forms.py` | Review pages for the candidates |
| `hunt/confirmed_forms.py`, `answers.txt` | Review verdicts to the confirmed list |
| `results/confirmed_forms.csv` | One form low in pink-purple pigment per species: 118 species, 37 genera |
| `video/` | Scores, maps, credits, the video renderer (`render/explainer_day2f.py`) and narration |
| `figures/` | Stills from the video; photo links in `figures/credits.txt` |

## Methods

1. White direction: mean embedding of a random half of the alba photos minus that of pink *C. acaule*.
2. In each of the 1,616 species with 60 or more gallery photos, photos were ranked along the direction;
   the top quarter went on.
3. SAM 3 (`transformers` 5.17.0, prompt "flower") masked the flower. Pigment = fraction of flower pixels
   with hue 270-20 degrees, saturation 0.25 or more, value 0.20 or more. Species with median pigment 0.30
   or more were searched; photos at 0.05 or less became candidates.
4. Candidates were checked by eye in three rounds (`review_round`).
5. Video maps: PCA of 3,185 *C. acaule* photos (847 alba, oversampled): the first axis holds 26% of the
   variance and separates albas (AUC 0.991). UMAP (umap-learn 0.6.0, cosine, 30 neighbors) of 179,653
   gallery photos, up to 24 per species.

Python 3.12.3, numpy 2.5.5, torch 2.10.0. Narration: ElevenLabs (elevenlabs.io), voice Brian.

## Known issues

- `confirmed_forms.csv` is not a count of all albas: species with fewer than 60 photos, unpigmented
  species, and albas outside the top quarter were not searched.
- 44 of the 118 photos are not from iNaturalist (`source`); `inat_link` is empty for 41 of them.
- "Never told about color" holds only for the orchid fine-tune: BioCLIP 2, the base of orchid-clip-v8, starts
  from a CLIP model trained on LAION web captions, which name colors, and replays LAION pairs in training (`audit/`).
- PC1's 26% of variance comes from oversampling albas (847 of 3,185); with albas at 1 to 3% of photos it holds
  11 to 12% and still separates them (AUC 0.96 to 0.98) (`audit/`).
- About 63 of the 118 forms are white or near-white; about 26 are yellow or orange, 16 green, and 13 still look
  pale pink or lilac (one is *C. acaule* itself). Read the list as forms low in pink-purple pigment, of any color,
  called by one reviewer (`audit/`).

Photos in `figures/`: iNaturalist, CC BY or CC0, listed with links in `figures/credits.txt`. Code and analysis
written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
