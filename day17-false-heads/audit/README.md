# Day 17 audit: false heads (data and code in day15-disguises/panel5)

## Claims as posted
1. SAM 3 asked for "butterfly head" picks the tail end in 28% of false-head hairstreak photos and 5% of relatives.
2. The fake head on the tails causes it ("puts their head at the wrong end").
3. "AI" does this. In fact one model of four was tested: CLIP and BioCLIP 2 failed the gate, and Qwen was "not fooled" in the planned arm (43 vs 22%).
4. "Close, but short of the bar set in advance": CI low +6 points against a planned +10.

## Alternatives considered
- Side bias: SAM prefers one side and the mimic labels lean to the other side.
- Label error: the blind labelers were fooled by the false head too, so SAM's "wrong" calls are really right.
- Composition: mimic photos are framed differently (butterfly smaller, weaker box), so the box-center rule fails.
- Weak detections: misses come from near-zero head scores (threshold 0.05), not a real "head" placed on the tail.
- Easy control: relatives differ in pose (open wings) and lack tails, so tails, not the eyespot, could drive it.
- iNaturalist photos sorted by votes may favor showcase shots of the false head (would inflate the 28%).

## Tests (scripts in day17-false-heads/)
- Positive control: rerunning fh_stats.py logic gives mimic 0.28 (n 93), relatives 0.05 (n 77), CI [+0.06, +0.40], matching fh.txt exactly. SAM 3 on CPU reproduced the published call on 1 photo (CPU too slow at 540 s per photo for more).
- Side bias: true sides are balanced (mimic 47 L / 46 R, relatives 38/39). Side-balanced wrong rates stay 0.28 vs 0.05. Not a factor.
- Label check: I re-called the head side on all 30 SAM-wrong photos blind (crops, no label or call shown). I agreed with the label on 19 of 19 confident calls and was unsure on 11. Labels hold.
- Composition: mimics are framed larger (median box width 0.52 vs 0.38). Within box-size terciles mimics are wrong 54/29/11% and relatives 6/8/0%. The gap holds at every size.
- Confidence: at head score >= 0.3 it is 20 vs 4% (CI [-0.06, +0.36]); at >= 0.5 it is 24 vs 5%. Only 3 of 26 mimic misses score below 0.1. The size of the gap holds, but the CI widens.
- Pose-matched control: Callophrys (tailless hairstreak, closed wings, same pose) is wrong 0 of 23. Lycaena is the worst relative at 16%. A stricter control widens the gap.
- Mechanism: on the one CPU overlay, the head box sits on the orange tail eyespot (score 0.09).

## Verdicts
1. HOLDS: reproduces exactly and survives tests for side bias, label error, framing, confidence and a pose-matched control.
2. UNTESTED: tails and eyespot are confounded because no relative has tails. To settle it, rerun SAM 3 on GPU on the 26 wrong photos with the tail-and-eyespot corner painted out (and on mirrored copies), and count how many calls move to the true head.
3. WEAKENED: only SAM 3 shows the effect under the planned test. Say "an AI segmenter (SAM 3)", not "AI".
4. HOLDS: the CI low of +6 against the +10 bar is reported honestly, and "close" is fair.
