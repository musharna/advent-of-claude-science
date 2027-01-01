# Day 15: the other ways animals disguise, and can AI learn to see through them?

**Correction ([day 18](../day18-correction/)):** the masquerade headline does not hold. Offered the animal's own name,
CLIP still calls inchworms and pygmy seahorses the object (11 vs 0%, 26 vs 2%), but that clears the bar in only 2 and 1
of 5 prompt wordings. BioCLIP 2 is fooled by none in the original wording. The fix was trained and tested only without
those names.

Day 8 found that image models fall for mimics of dangerous animals. This tests three other disguises (looking like an
object, blending in, a fake head), then trains a small fix and asks what it fixes. Video: `video/3_fieldguide.mp4`.
Closer looks: masquerade ([day 16](../day16-masquerade/)), false heads ([day 17](../day17-false-heads/)), a correction
([day 18](../day18-correction/)); their videos and data are in this folder.

## Data

Research-grade iNaturalist photos, one per observation, none reused from Day 6, Day 8 or another panel. Object photos
(twig, stone, bark, droppings, leaves...) are from Openverse; the katydids' leaves, seaweed and coral are iNaturalist
taxa. All CC0 or CC BY. Photos are not included: each `photos.csv` lists file, license, credit and URL, and
`fetch*.py` downloads them. `panel3/` masquerade, 11 systems, 2,241 photos; `panel4/` camouflage and eyespots, 7
systems, 1,380; `panel5/` false heads, 4 hairstreak taxa and 4 relatives, 240; `panel2/` 11 more mimics (CLIP fooled
by 5, BioCLIP 2 by 2), the fooled ones used to train the fix.

## Files

| Path | What it is |
|---|---|
| `panel*/PREREG.md`, `panel*.py`, `fetch*.py` | Bars set before photos were fetched; taxa and words; download |
| `panel2-4/screen.py` → `screen.csv` | CLIP ViT-L/14 and BioCLIP 2 naming: rates by role, `gate`, `fooled`; `emb_*.npz` embeddings |
| `panel4/sam4.py`, `sam4_stats.py` → `sam4.csv`, `sam4.txt` | SAM 3 finding the animal, or "eye" on eyespot species |
| `panel5/label/` | Blind head-side labels: `index.csv` (order shuffled, seed 7), `pass1.csv`, `pass2.csv` |
| `panel5/fh_*.py` → `fh_a.csv`, `fh_b.csv`, `fh.txt`, `fh_qwen*.{csv,txt}` | False-head calls by SAM 3, Qwen2.5-VL, CLIP, BioCLIP 2 |
| `fixed/fixed_v4.py` → `v4_<model>.txt`, `v4_calls_<model>.csv`, `adapter_v4_<model>.pt` | The fix; per photo: `zero` before, `cv` held-out after, `loso` species left out |
| `fixed/cross.py` → `cross_<model>.txt`, `cross_calls_<model>.csv` | Fix trained on mimics only tested on masquerade, and the reverse |
| `fixed/embed_v3.py`, `embed_v4.py` | Rare-species and name embeddings the fix needs (48 MB, not included) |
| `video/` | Videos and scripts (`stills.py`, `post34_anim.py` are imported helpers); `pick/`, `fh/` photo choices and SAM 3 boxes |
| `panel6/` | Seaweed rerun with group names (`seaweed/tests_sw.csv`); droppings rerun on verified photos (`droppings/screen_dr.csv`, `labels.csv`) |
| `fonts/` | Fonts for the videos, OFL |

## Methods

Naming: "a photo of <object>" vs "a photo of <animal>". Gate: the object's own photos called the object over 2x as
often as relatives (95% CI low); fooled: disguised vs relatives, CI low over 2x; CIs resample taxa, then photos.
Camouflage: SAM 3 (`facebook/sam3`) asked for the animal, a miss is no instance scoring 0.5; gate: relatives missed
20% or less; hidden: miss-rate difference CI low over 10 points. False heads: two blind passes mark the true head
side; photos where both agree are scored (172 of 177); SAM 3 "butterfly head" box vs the butterfly box center; gate:
relatives wrong 25% or less; fooled: difference CI low over 10 points. Fix: a linear map added to each model's
image embedding, trained on the fooled mimics and masquerades, held to the original on rare-species embeddings;
tested on held-out photos (5-fold) and with each masquerade species left out. A system whose gate fails is reported, not scored.

transformers 5.17.0 and torch 2.10 (SAM 3, Qwen2.5-VL-3B-Instruct); open_clip 3.3.0, torch 2.7.1, pandas 2.2.3.

## Results

| Disguise | Model | Disguised vs relatives | Verdict |
|---|---|---|---|
| Stick insects → "twig" | CLIP / BioCLIP 2 | 60 vs 0% / 89 vs 0% | fooled |
| Inchworms → "twig" | CLIP / BioCLIP 2 | 25 vs 2.5% / 9 vs 0% | fooled |
| Dead-leaf mantises → "dead leaf" | CLIP / BioCLIP 2 | 22 vs 0% / 67 vs 0% | fooled |
| Bird-dropping spiders → "bird droppings" | CLIP / BioCLIP 2 | 25 vs 0% / 10 vs 0% | fooled |
| Pygmy seahorses → "coral" | CLIP / BioCLIP 2 | 33 vs 0% / 17.5 vs 0% | fooled |
| Leaf-tailed geckos → "tree bark" | CLIP / BioCLIP 2 | 20 vs 0% / 7 vs 0% | fooled |
| Pygmy seahorses, missed | SAM 3 | 74 vs 18% | hidden |
| Leaf-tailed geckos, missed | SAM 3 | 35 vs 0% | hidden |
| Bark moths / glass butterflies, missed | SAM 3 | 2 vs 7.5% / 0 vs 1% | not hidden |
| Hairstreaks, head at the wrong end | SAM 3 | 28 vs 5% (93, 77 photos), CI +6 to +40 | not fooled (short of the bar) |
| Hairstreaks, head at the wrong end | CLIP / BioCLIP 2 | 54 vs 39% / 34 vs 31% | gate fails |

The other 7 masquerades: CLIP not fooled by 6, gate fails for seaweed fish; BioCLIP 2 not fooled by 4, gate fails for
seaweed fish, bird-dropping caterpillars and stone plants (97 vs 25%). Bark moths, glass butterflies, rock-mimicking
fish and eyespot species fool neither model; rock fish fail SAM 3's gate. SAM 3 finds 2 or more "eyes" on eyespot
butterflies 62 vs 9%, eyespot moths 77 vs 31% (reported, no bar).

Fix, share called the disguise before → after on held-out photos. CLIP fails its planned test: with dead-leaf
mantises left out of training, the drop's ratio CI upper end is 0.70 (bar 0.5), and rare-species top-1 by taxon name
falls 39.3 → 38.5% (2,662 photos; drop CI upper end 1.4 points, bar 1). Ant-mimic spiders 78 → 11%, clearwing moths
90 → 11%, coral snake mimics 88 → 17%, stick insects 60 → 2%; real ants 96 → 88%, wasps 100 → 97%, coral snakes
99 → 91%; rare-species top-1 by scientific name 13.8 → 13.7%. Left out of training: stick insects 60 → 27%,
bird-dropping spiders 25 → 22%. Not in training: viceroys called "monarch" 45 → 64%; wasp-mimic hoverflies 31 → 9%,
real wasps 97 → 86%. BioCLIP 2 fails its planned test: inchworms (9 → 2%) and bird-dropping spiders (10 → 2%) drop,
but too few are called to show it (CI upper 1.00); stick insects left out of training stay "twig" (89 → 91%). Fix
trained on mimics only, applied to masquerade (after/before): CLIP 1.07 [0.97, 1.60], separate routes; the reverse
1.00 [0.96, 1.06], separate routes. BioCLIP 2: not read, since its masquerade fix does not transfer even between
masquerades (0.98 [0.71, 1.28]).

Birds also take twig-like caterpillars for twigs: Skelhorn et al., Science 327: 51 (2010), doi:10.1126/science.1181931.

## Known issues

- Naming: the object label competed only with a broad word for the animal ("insect"). With every animal's name on the
  list (`../day18-correction/panel8/`), CLIP still calls inchworms the object (11% vs 0%; clears
  the bar in 2 of 5 prompt wordings) but names stick insects 96% of the time (0% "twig"); dead-leaf mantises and
  bird-dropping spiders drop to 0% (named 97% and 65%). No BioCLIP 2 verdict stands in the original wording; pygmy
  seahorses pass in 2 of the other 4 (14 and 11% vs 0%). Of the `panel2/` mimics, CLIP still falls for robber flies, wasp beetles,
  wasp moths and drone flies, not leaf butterflies, hawk moths or snake caterpillars. The fix was trained and scored on
  the two-label question only.
- False heads: both label passes were done by Claude subagents, not people. Qwen2.5-VL's planned first-word odds were
  unusable (median 6e-5); `fh_qwen_gen.py` is an unplanned rerun: gate fails over all photos (relatives wrong 26%);
  on the 56% of photos whose answer flips with a mirror image, false heads 40% vs 7% wrong (CI +15 to +54).
- Seaweed fish: the gate fails because "fish", the relatives' truth word, fits seahorses and pipefish poorly (called
  "seaweed" 25% CLIP, 70% BioCLIP 2). With each taxon's group name as truth (`panel6/seaweed/`), relatives drop to 1% /
  0%, the gate passes in both models, and the mimics are not fooled (8% / 8% "seaweed").
- Bird-dropping targets: only 7 of the 131 Openverse "bird droppings" photos show droppings. On 15 verified photos
  (`panel6/droppings/`) every verdict is unchanged, but both models call the rejected photos "bird droppings" 82-98% of
  the time: this gate shows a photo is not the animal, not that the model knows droppings.
- Where relatives are called 0%, any nonzero disguised rate clears the 2x bar (e.g. CLIP geckos, 12 of
  60; BioCLIP 2, 4 of 60). The gecko results rest on one disguised and one relative taxon.
- CLIP ViT-L/14 was first built with GELU instead of the QuickGELU its weights were trained with (open_clip warns, it
  doesn't fail); numbers here are rerun with QuickGELU; videos 1, 3 and 4 show the old numbers: in video 3,
  stick insects "twig" 76 vs 4% (now 60 vs 0%) and ant-mimic spiders "ant" 70 vs 3% (now 78 vs 6%); in video 4,
  viceroys "monarch" 73 → 74% (now 45 → 64%). The fix still trains on the old fooled list, which includes snake
  caterpillars (`fixed/fixed_v4.py`); it was not retrained.
- Scripts read inputs from absolute paths set at the top of each, and call SAM 3 through a local wrapper (`_sam3.py`,
  not included); edit them to rerun. `video/post34_anim.py` run on its own writes earlier versions of videos 3 and 4.
- "Not in training" is not quite true: 51 of the 200 wasps and 30 of the 600 *Limenitis*-set photos (19 monarchs, 4
  viceroys, 7 other *Limenitis*) are byte-identical to photos the fix was trained on. Without them, CLIP's wasps go
  97 → 85% and viceroys called "monarch" 46 → 66%; hoverflies are unchanged.
- "Separate routes" resamples taxa within each system. Resampling the 5 masquerade systems instead, the mimic-trained
  fix gives 1.07 (0.84 to 1.23), unclear under the same bar (CI low over 0.9); the reverse stays separate (1.00, 0.92
  to 1.06).

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
