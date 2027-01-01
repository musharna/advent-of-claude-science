# Day 18: a correction to Days 6, 8, 15 and 16, and an audit of days 1-17

Those days asked image models to choose between two labels, e.g. "a photo of a twig" or "a photo of an insect", and
called a disguise convincing when the disguised animal got the object label far more often than its relatives. The
second label was a broad word, never the animal's own name. Offered the name, the models mostly pick it.

## Results

CLIP ViT-L/14, "a photo of a {}", share of photos given the disguise or imitated label, disguised vs relatives. Full
list: every animal, object and distractor name in the system; "without its name" drops the names that belong only to
the photo's own taxon.

| Disguise | Two labels (published) | Full list | Full list without its name |
|---|---|---|---|
| Stick insects "twig" (Day 16) | 60 vs 0% | 0 vs 0% (96% "stick insect") | 42 vs 0% |
| Bee orchids "bee" (Day 6) | 10.0 vs 1.3% | 0.2 vs 0% (97% an orchid) | 0.8 vs 0% |
| Dead-leaf mantises "dead leaf" (Day 16) | 22 vs 0% | 0 vs 0% (97% a mantis) | 8 vs 0% |
| Ant-mimic spiders "ant" (Day 8) | 78 vs 6% | 31 vs 0.6% | 87 vs 1.2% |
| Clearwing moths "wasp" (Day 8) | 90 vs 2% | 40 vs 0% | 82 vs 0% |
| Coral snake mimics "coral snake" (Day 8) | 88 vs 12% | 35 vs 4% | 79 vs 8% |

Fooled (ratio 95% CI low end over 2, and at least 10% of disguised photos) out of 38 systems: CLIP 9 with the full
list, 15 without each photo's own name; BioCLIP 2 0 and 9. BioCLIP 2's 0 also needs Latin names on the list (6
fooled without them). With every animal's name on the list, Day 8's hoverfly result for CLIP (more wasp-like species
called "wasp" more often) holds under 1 of 5 prompt wordings, not the original one (rank correlation 0.32, 95% CI −0.16 to 0.71).

What stands: CLIP takes ant-mimic spiders for ants, clearwing moths for wasps and coral snake mimics for coral snakes
even when offered their names, under all 5 prompt wordings. It also still takes inchworms for twigs (11 vs 0%) and pygmy
seahorses for coral (26 vs 2%), but that clears the bar under only 2 and 1 of the 5. The other 4 of its 9 are extra wasp and bee mimics from
Day 15 (`panel2/`). What falls: stick insects and dead-leaf mantises (Day 16), bee orchids (Day 6's naming test; its
detector results are unaffected, its image-only results are weaker for other reasons, see its Known issues), and every
BioCLIP 2 "fooled" verdict on Days 8, 15 and 16 in the original wording (ant-mimic spiders and pygmy seahorses still
pass in 2 of the other 4). The Day 15 fix was trained and scored on the two-label question; its results hold only for
that question.

## Audit of days 1-17

Every day but Day 12 was then audited (`figures/audit.png`, `audit/scorecard.csv`): 6 headlines hold, 8 hold in a
weaker form, 2 fail (Days 15 and 16). Each day's Known issues lists what changed.

| Check | What it does |
|---|---|
| Question audits | Claude, Codex and DeepSeek each look for the fairest test that could sink each headline; Codex and DeepSeek read the READMEs without their Known issues |
| Model builds | Each model compared with its reference build: activation, loaded weights, image preprocessing |
| Planted answers | A known answer and a shuffled null run through each day's headline test |
| Photos and labels | Duplicates, train/test overlap, wrong species; photos an AI judge flagged were checked by eye |

The question audits found none of three setup bugs: CLIP ViT-L/14 built with GELU instead of QuickGELU (Days 6, 8,
15-17), OWLv2 images padded black instead of gray, and Grounding DINO's box head loaded untrained under transformers
5.17 (Days 6, 8). Those days are rerun with the fixed builds.

## Files

| Path | What it is |
|---|---|
| `panel7/` | Two-label rescoring with other words for the animal and the object (`results.txt`, `A2_*.csv`); `day06/`, `day08/` the same for those days |
| `panel8/` | Full-list test: `main_table.csv` per system and model, `results.txt`, `test1_rows.csv` per photo, `hover_rho.csv` |
| `critic8/` | Independent check: equal-size label groups (`fair.csv`), own names removed (`giveaway.csv`) |
| `audit/scorecard.csv` | Per audited day: headline, status (holds, weaker, fails), what changed |
| `fig_audit.py` | Draws `figures/audit.png` from the scorecard (`fonts/`: Inter, OFL) |

Each folder's `PREREG.md` holds the word lists, fixed before scoring. Text embeddings: open_clip 3.3.0 on CPU; image
embeddings come from the Day 6, 8 and 15 data (not included).

## Known issues

- Prompt wording changes 11 of 76 system/model verdicts in `panel8/` (13 counting a second name list); dead-leaf
  mantises are fooled under 0 of 5.
- CLIP ViT-L/14 was first built with GELU instead of the QuickGELU its weights were trained with (open_clip warns, it
  doesn't fail); numbers here are rerun with QuickGELU.
- CLIP's control fails for hoverflies with the full list: their fly relatives are named correctly 26% of the time
  (`panel8/control2.txt`).
- "Named correctly" counts the photo's group name, and some names contain the disguise word ("asian dead leaf
  mantises"); `critic8/giveaway.csv` gives the result without them.
- Scripts read inputs from absolute paths set at the top of each.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
