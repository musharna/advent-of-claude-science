# Day 17: does a hairstreak's fake head fool AI that finds body parts?

Part 3 of [day 15](../day15-disguises/): hairstreak butterflies grow a fake head on their hindwing tails. SAM 3 was
asked for "butterfly head" on 4 false-head hairstreak taxa and 4 relatives without one (240 photos); the true head side
was marked in two blind passes.

Rechecked on [Day 18](../day18-correction/): weaker than posted. Over all photos only SAM 3 shows it, short of the bar, and whether
the fake head or the tails cause it is untested.

Video: [`../day15-disguises/video/2_falsehead.mp4`](../day15-disguises/video/2_falsehead.mp4), 40 s.

- SAM 3 puts the head at the tail end in 28% of false-head photos and 5% of relatives (CI +6 to +40 points), short of
  the planned bar (CI low over 10 points).
- Qwen2.5-VL, unplanned rerun: fails the gate over all photos (43 vs 26% wrong); 40 vs 7% on the 56% of photos whose
  answer flips with a mirror image.
- CLIP and BioCLIP 2 fail the gate: on relatives they put the head on the wrong side 39% and 31% of the time (bar
  25% or less).

Data, scripts and methods: `../day15-disguises/panel5/` and its [README](../day15-disguises/README.md).

## Known issues

- Only SAM 3 shows the effect; CLIP and BioCLIP 2 fail their gate and Qwen's planned run is not fooled, so read
  "AI" as "SAM 3". Whether the fake head or the tails cause it is untested: none of the relatives has tails
  (`audit/`).
- CLIP ViT-L/14 was first built with GELU instead of the QuickGELU its weights were trained with (open_clip warns, it
  doesn't fail); numbers here are rerun with QuickGELU (CLIP 54 vs 39% wrong, gate still fails;
  `../day15-disguises/panel5/fh.txt`); the posted video shows no CLIP numbers.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
