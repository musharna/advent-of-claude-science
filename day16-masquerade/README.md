# Day 16: do animals that pretend to be objects fool AI that names photos?

**Correction ([day 18](../day18-correction/)):** the posted claim that they do does not hold. It came from offering only
two labels, the object or a broad word like "insect". With the animal's own name on the list, only CLIP on inchworms is
still fooled (11% vs 0%), and that clears the bar in only 2 of 5 prompt wordings.

Part 2 of [day 15](../day15-disguises/): a closer look at masquerade, animals that look like twigs, dead leaves and
bird droppings. CLIP ViT-L/14 and BioCLIP 2 were asked "a photo of <object>" vs "a photo of <animal>", on disguised
species and undisguised relatives.

Video: [`../day15-disguises/video/1_masquerade.mp4`](../day15-disguises/video/1_masquerade.mp4), 60 s.

| Disguise | CLIP | BioCLIP 2 |
|---|---|---|
| Stick insects → "twig" | 60 vs 0% | 89 vs 0% |
| Inchworms → "twig" | 25 vs 2.5% | 9 vs 0% |
| Dead-leaf mantises → "dead leaf" | 22 vs 0% | 67 vs 0% |
| Bird-dropping spiders → "bird droppings" | 25 vs 0% | 10 vs 0% |

Disguised vs relatives, two-label question; all fooled on that question only. Data, scripts, methods and the other 7 masquerades: `../day15-disguises/panel3/`
and its [README](../day15-disguises/README.md).

## Known issues

- "Fooled" here means the object label beat a broad word for the animal ("insect", "spider"). With the animal's own
  name also offered ([day 18](../day18-correction/)), CLIP names stick insects 96% of the time (0% "twig") and BioCLIP 2
  is fooled by none; CLIP still calls inchworms the object (11% vs 0%), but dead-leaf mantises and bird-dropping
  spiders drop to 0%.
- CLIP ViT-L/14 was first built with GELU instead of the QuickGELU its weights were trained with (open_clip warns, it
  doesn't fail); numbers here are rerun with QuickGELU; the posted video and caption show the old numbers: stick insects
  76% vs 4%, inchworms 32%, dead-leaf mantises 38%, bird-dropping spiders 35%, and the fix's after-values.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
