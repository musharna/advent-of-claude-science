# Day 18: a correction to Days 6, 8, 15 and 16

Those days asked image models to choose between two labels, e.g. "a photo of a twig" or "a photo of an insect", and
called a disguise convincing when the disguised animal got the object label far more often than its relatives. The
second label was a broad word, never the animal's own name. Offered the name, the models mostly pick it.

## Results

CLIP ViT-L/14, "a photo of a {}", share of photos given the disguise or imitated label, disguised vs relatives. Full
list: every animal, object and distractor name in the system; "without its name" drops the names that belong only to
the photo's own taxon.

| Disguise | Two labels (published) | Full list | Full list without its name |
|---|---|---|---|
| Stick insects "twig" (Day 16) | 76 vs 4% | 0 vs 1% (93% "stick insect") | 58 vs 1% |
| Bee orchids "bee" (Day 6) | 10.8 vs 0.3% | 0 vs 0% (98% an orchid) | 0.9 vs 0% |
| Dead-leaf mantises "dead leaf" (Day 16) | 38 vs 2.5% | 12 vs 0% | 28 vs 0% |
| Ant-mimic spiders "ant" (Day 8) | 70 vs 3% | 50 vs 0.6% | 82 vs 0.6% |
| Clearwing moths "wasp" (Day 8) | 90 vs 2.5% | 44 vs 0.6% | 72 vs 0.6% |
| Coral snake mimics "coral snake" (Day 8) | 90 vs 27.5% | 54 vs 3% | 85 vs 9% |

Fooled (ratio 95% CI low end over 2, and at least 10% of disguised photos) out of 38 systems: CLIP 13 with the full
list, 19 without each photo's own name; BioCLIP 2 0 and 9. BioCLIP 2's 0 also needs Latin names on the list (6
fooled without them). Day 8's hoverfly result (more wasp-like species called "wasp" more often) holds under 2 of 5
prompt wordings.

What stands: CLIP takes ant-mimic spiders for ants, clearwing moths for wasps and coral snake mimics for coral snakes
even when offered their names. What falls: stick insects (Day 16), bee orchids (Day 6's naming test; its image-only
and detector results are unaffected), and every BioCLIP 2 "fooled" verdict on Days 8, 15 and 16. The Day 15 fix was
trained and scored on the two-label question; its results hold only for that question.

## Files

| Path | What it is |
|---|---|
| `panel7/` | Two-label rescoring with other words for the animal and the object (`results.txt`, `A2_*.csv`); `day06/`, `day08/` the same for those days |
| `panel8/` | Full-list test: `main_table.csv` per system and model, `results.txt`, `test1_rows.csv` per photo, `hover_rho.csv` |
| `critic8/` | Independent check: equal-size label groups (`fair.csv`), own names removed (`giveaway.csv`) |

Each folder's `PREREG.md` holds the word lists, fixed before scoring. Text embeddings: open_clip 3.3.0 on CPU; image
embeddings come from the Day 6, 8 and 15 data (not included).

## Known issues

- Prompt wording changes 15 of 76 system/model verdicts in `panel8/`; dead-leaf mantises are fooled under 3 of 5.
- "Named correctly" counts the photo's group name, and some names contain the disguise word ("asian dead leaf
  mantises"); `critic8/giveaway.csv` gives the result without them.
- Scripts read inputs from absolute paths set at the top of each.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
