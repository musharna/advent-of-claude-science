# RESULTS Q: a white reference per species

The prereg is PREREG_Q.md, the script is scripts/08_white_reference.py, and the numbers are in results_q.json.
Claude (Opus 5.5) wrote and ran this for Jaret Arnold.

**Controls pass.**
- Self reference names .996 of white photos right.
- Rotated references: gain −.54.
- Normal baseline is .8088.

**Main result: UNCLEAR (just under the FIXES bar).** White photos named right rose +.085 [.051, .123] pooled
over 5 species (231 photos).

| species | white photos | before | after |
|---|---|---|---|
| Red-tailed hawk | 46 | .43 | .61 |
| House sparrow | 45 | .53 | .67 |
| American crow | 30 | .63 | .73 |
| Gray squirrel | 63 | .92 | .94 |
| American robin | 47 | .91 | .91 |

**Cost: NO COST.** On 6,344 normal photos of 66 species, named right went from .809 to .811 (18 photos gained,
2 lost; change +.0025 [+.0013, +.0039]).

**Reported only.**
- A reference built from normal photos instead of white ones never changes an answer (gain 0).
- Day 7's cover hawk is still named Hawaiian Hawk.

**Compared with the PREREG I adapter**, which was trained on other species and needs no photos of the target
species: white +.101 [.046, .157], but normal photos .809 → .744. The per-species reference gains a little less
on white photos and costs nothing, but it needs white photos of each species.
