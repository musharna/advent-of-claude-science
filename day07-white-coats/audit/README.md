# Fair-question audit: day07-white-coats (2026-12-16)

**Claims as posted** (README, `coat-direction/post_kit/post_day7.txt`)
1. A BioCLIP 2 direction w built only from white vs normal gray squirrels picks out white robins, hawks, sparrows and crows: on photos not used to build it, a white animal outranks a normal one 85–98% of the time (pooled within-species AUC 0.905).
2. Black squirrels get their own direction b, but they also outscore gray ones on w, "so part of it means unusual coat."

**Alternatives considered**
- Source confound: the whites are text-flagged ("leucistic/albino") observations, but the normals are random research-grade photos. w could be detecting "an observation someone flagged as unusual" (photo style, framing, the observer) rather than the coat. This is the most threatening one. PREREG B only ruled out *project-4388* style.
- Label filter: only by-eye Y whites are kept. The normals are not filtered for visibility.
- Repeat animals or observers inflate n and narrow the CI.
- Season or snow background: whites could be photographed more in winter.
- w is not white-specific: it scores naturally white species and melanistic squirrels high. This is disclosed, and scores are centered per species.
- Bar too weak: chance. The fairer bar is a SAM 3 whiteness mask, which w ties (disclosed).

**Tests** (`day07-white-coats/audit.py`, read-only on the repo data)
- Positive control: the rebuilt w equals `data/w.npy`. All 5 per-species AUCs and the pooled 0.905 reproduce exactly.
- Same-source control: the off-project photos that came from the same text search but look normal by eye (N; hawk 28, robin 25, sparrow 25, crow 11, squirrel 7).
  - N vs random normals, pooled: 0.646 [0.601, 0.689], so the source carries some signal. Part of it is real paleness: the N photos' mask-white sits above the random normals' (hawk 0.13 vs 0.04, squirrel 0.25 vs 0.09).
  - Y vs N within the same source, pooled: 0.856 [0.818, 0.895]. By species: robin 0.847, hawk 0.944, sparrow 0.879, crow 0.806, squirrel 0.574 (only 7 N, and those are pale by mask).
  - U photos (can't tell by eye) vs random normals: 0.77–0.96, so the Y filter does not manufacture the result.
- One photo per observer: pooled 0.909, with per-species values unchanged or higher.
- Season: Apr–Nov 0.894, Dec–Mar 0.939. Snow season does not drive the result.

**Verdicts**
1. HOLDS. Against same-source, normal-looking photos, w still ranks whites higher (0.86 pooled; birds 0.81–0.94). The posted "85–98%" is about 0.05 high: the source flag contributes some of the gap against random normals.
2. UNTESTED as worded. White vs black (w 0.969) is a fair same-source test and holds. But "black squirrels outscore normals on w (0.84)" compares flagged photos to random ones, and flagged normal-looking photos also score above random (0.65), so "unusual coat" vs "flagged-photo look" is not separated (RESULTS_C says so; the post drops that hedge). Settling test: score by-eye-labeled black squirrels drawn from *unflagged* random research-grade photos in melanistic-rich areas (e.g., Ontario) against random gray normals. This needs new photos plus labeling, not run.
