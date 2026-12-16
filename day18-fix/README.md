# Day 18: can AI learn to see through disguises?

Part 4 of [day 15](../day15-disguises/): a linear map added to each model's image embedding, trained on the mimics
(Day 8) and masquerades (Day 16) that fooled it, held to the original on rare-species photos.

Video: [`../day15-disguises/video/4_fix.mp4`](../day15-disguises/video/4_fix.mp4), 36 s.

CLIP ViT-L/14, share called the disguise before → after, held-out photos:

| | Before → after |
|---|---|
| Stick insects "twig" | 76 → 2% |
| Stick insects, left out of training | 76 → 33% |
| Ant-mimic spiders / clearwing moths / coral snake mimics | 70 → 13% / 90 → 11% / 90 → 16% |
| Real ants / wasps / coral snakes, still named | 94 → 88% / 100 → 97% / 97 → 87% |
| Viceroys "monarch", not in training | 73 → 74% |
| Rare-species top-1 | 11.9 → 11.5% |

A fix trained on mimics only does nothing for masquerade. BioCLIP 2 fails its planned test. Data, scripts and full
results: `../day15-disguises/fixed/` and its [README](../day15-disguises/README.md).

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
