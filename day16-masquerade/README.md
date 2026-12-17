# Day 16: animals that pretend to be objects fool AI that names photos

Part 2 of [day 15](../day15-disguises/): a closer look at masquerade, animals that look like twigs, dead leaves and
bird droppings. CLIP ViT-L/14 and BioCLIP 2 were asked "a photo of <object>" vs "a photo of <animal>", on disguised
species and undisguised relatives.

Video: [`../day15-disguises/video/1_masquerade.mp4`](../day15-disguises/video/1_masquerade.mp4), 60 s.

| Disguise | CLIP | BioCLIP 2 |
|---|---|---|
| Stick insects → "twig" | 76 vs 4% | 89 vs 0% |
| Inchworms → "twig" | 32 vs 4% | 9 vs 0% |
| Dead-leaf mantises → "dead leaf" | 38 vs 2.5% | 67 vs 0% |
| Bird-dropping spiders → "bird droppings" | 35 vs 0% | 10 vs 0% |

Disguised vs relatives; all fooled. Data, scripts, methods and the other 7 masquerades: `../day15-disguises/panel3/`
and its [README](../day15-disguises/README.md).

## Known issues

- "Fooled" here means the object label beat a broad word for the animal ("insect", "spider"). With the animal's own
  name also offered ([day 18](../day18-correction/)), CLIP names stick insects 93% of the time (0% "twig") and BioCLIP 2
  is fooled by none; CLIP still calls inchworms, dead-leaf mantises and bird-dropping spiders the object 12-19% vs 0%.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
