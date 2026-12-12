# PREREG U2b: more photos, plant-level splits (follow-up to U2, PREREG.md / RESULTS.md)

Written 2026-12-11 after the metadata harvest and label counts, before any new photo was embedded or any U2b scoring ran.
The synthetic harness check (`scripts/synth_U2b.py`, below) is the only thing scored so far. U2 files stay unchanged.

## Why
U2 called lip color SIGNAL. A post-hoc same-plant check left the pattern axes unconfirmed: lip pattern became untestable
and petal uninformative. That check also merged groups on quoted form words ('carnea', 'flamea' are among the top quoted
strings), which wrongly joins unrelated plants. U2b adds photos and makes plant-level grouping the primary split.

## Data (all U2 rules kept; additions marked +)
- Flickr metadata: U2 harvest + `scripts/harvest_U2b.py` (+20 text queries incl. Portuguese spellings; +8 group pools:
  the survey's 3 plus 5 broader Cattleya pools found by `flickr.groups.search`; 2 pools hit Flickr's 10k pagination
  limit, so text search inside those pools was added). Same 1.5 s spacing, same extras, license stored per photo.
- Labels `scripts/label_U2b.py`: U2's regexes, title filters and `norm()` unchanged (`exec` of label.py). + species
  named in tags when the title names none (hybrid/other-genus/other-species filters then run on title + tags).
  + label source per axis: title, else tags, else description (first source with a class on that axis). + *C. intermedia*
  axes: color (alba, coerulea, tipo, amethystina, vinicolor, suave) and pattern (aquinii incl. flamea, orlata,
  marginata). The AOS species page calls aquinii "also known as flamea", so the two are one class.
- Rows: 5,976 photos with a label (2,903 U2 + 3,073 new). All are downloaded to `/mnt/c/advent-bulk/purpurata` (as U2)
  and embedded. U2 embeddings (`data/emb.npz`) are reused unchanged; new photos go through `scripts/embed.py`, unchanged.
- Near-duplicates: U2 rule (dHash Hamming ≤ 6), collapsed to one photo.

## Plant-level groups (PRIMARY split unit)
Union-find over: photographer (Flickr owner); dHash near-duplicates; quoted cultivar names within a species, after
removing form words, genus/species words and award tags ('Jenny', 'Pedreira'; spaces ignored); "cultivo <grower>"
series stems (title minus trailing number, Varella's series); OrchidCLIP cosine ≥ 0.97 between photos of one species.
This over-merges on purpose. All CV splits and bootstrap resamples are by these groups.

Why 0.97, not the requested 0.95 (measured on U2's already-embedded rows, image pairs only, no scoring): cross-photographer
pairs that share a quoted cultivar (very likely the same clone) have median cosine 0.863, the same as unrelated
same-lip-color pairs (0.875), and only 0.6% of them reach 0.95. Among pairs ≥ 0.95, unrelated same-form pairs outnumber
same-clone pairs about 280 to 1. Sampled 0.95 pairs carry different form labels (estriata vs venosa, semi-alba vs tipo).
At 0.95, 640 such pairs chain photographers into one group holding 1,745 of 2,205 *C. purpurata* photos (79%). So
OrchidCLIP cosine is not a same-plant detector. It merges by form, which is the signal under test. At 0.97 it keeps only
near-identical images (dHash duplicate pairs: median 0.991; the largest non-duplicate cross-photographer pair is 0.965).
The 0.95 rule is run as a secondary. Even without cosine, shared cultivar names chain 37 photographers into one group
of 873 / 2,832 U2 photos; that stays (the dominance rule below handles it).

## Cap
≤ 10 photos per (photographer, plant key, label combination), random (seed 0), after near-dup collapse. Plant key =
cultivar name, else series stem, else none (none = U2's per-photographer cap). Reason: under group splits a burst cannot
leak, but it still weighs per-photo BA toward one plant. Where the plant is named, the cap becomes per plant, so a
grower's distinct plants each count. Expected rows after the cap (photos / all / U2): carnea 512/614/447,
slate 338/411/267, striata 304/375/240, flammea 267/316/218, venosa 90/101/74, anellata 90/119/75, mandaiana 50/50/33,
oculata 39/39/39, argolão 24/24/8; *C. intermedia* aquinii 606/892/136, orlata 484/576/113, coerulea 399/422/121.

## Tasks, model, metric (U2 code, unchanged: `task`, `oof`, `score_axis` are `exec`'d from `scripts/analyze.py`)
- *C. purpurata*: lip color, petal pattern, lip pattern. *C. intermedia*: color, pattern. Single-label rows only.
- Class rule: ≥ 20 photos from ≥ 6 plant-level groups (U2), + the largest group holds ≤ 50% of the class's photos.
  Axis untestable if < 2 classes qualify.
- OrchidCLIP (v8 + v9cw05 fused, primary) and BioCLIP 2; standardize → PCA(≤128) → balanced L2 logistic, C by inner
  grouped CV; outer 5-fold StratifiedGroupKFold × 3. Metric: macro balanced accuracy (BA) vs global HSV histogram (B1).
- Axis PASS: Δ ≥ 0.05, Δ CI lower > 0 (2,000 group-cluster bootstrap), BA > 95th pct of 30 photo-level label shuffles.
  Clean fail: Δ CI upper < 0.05.

## Controls (all required; any failure ⇒ BLOCKED for that species)
- K-shuffle (U2): photo-level shuffled mean ≤ chance + 0.05 on every tested axis.
- K-group (new): each group's majority label is permuted among groups (10 runs, OrchidCLIP, C 0.1). Grouped split must
  be ≤ chance + 0.05 on every tested axis (no plant leak across folds); the same labels under a photo-level split must
  be > chance + 0.05 on the color axis (positive arm: the test can see a leak).
- K-plant: *C. purpurata* vs *C. intermedia*, balanced, plant-level groups: OrchidCLIP BA ≥ 0.90.
- Synthetic harness (`scripts/synth_U2b.py`, run 12-11 before real scoring): plant offsets with no class signal ⇒ not
  PASS and K-group grouped ≈ chance, photo arm high; a planted petal signal ⇒ PASS. No synthetic recolor plant (U2 had none).

## Verdict (per species, OrchidCLIP, plant-level groups, capped rows)
BLOCKED: a control fails or the color axis is untestable. SIGNAL: color PASS and ≥ 1 pattern axis PASS. NULL: color
clean fail, or color PASS and every testable pattern axis clean fail. UNCLEAR: anything else. A pattern axis counts as
SIGNAL only under plant-level groups; the secondary runs below cannot upgrade a verdict.

## Secondary (descriptive, no verdict weight)
Photographer-only groups (U2's split) on the same rows; plant-level groups with cosine 0.95; no cap; title-only labels; U2's rows only with plant-level
groups; U2's 6-form *C. intermedia* task; BioCLIP 2; 3×3 grid histogram; photo-level split BA; K-alba; confusion tables.

## Deviations
Any change after the first real U2b scoring run is reported in RESULTS_U2b.md with its reason.

## Frozen code (sha256 prefix, written with this file)
2026-12-11 12:40 EST, before embedding any new photo. `embed.py` and `analyze.py` match U2's frozen hashes.
- `scripts/harvest_U2b.py` 9eca4f528c2d4d53, `scripts/label_U2b.py` 9150a07b50588b30, `scripts/manifest_U2b.py` dc8580ee1151d9e3
- `scripts/download.py` 486a4337b39fb4d7, `scripts/embed.py` 9d7dbfdff1592820, `scripts/merge_emb_U2b.py` 933f316a857731dc
- `scripts/analyze.py` 4cbc14e8b2c03f9a, `scripts/analyze_U2b.py` 1c090f7494d8c7e0, `scripts/synth_U2b.py` a850a69d0fc61e2a
- `scripts/report_U2b.py` 6619c67aeabefff8, `scripts/run_U2b.sh` a902a40d377f4270

Synthetic check result (`logs/synth_U2b.log`): no-signal axes BA 0.25 and 0.35 (chance 0.33), clean fail; planted petal
0.99, PASS; K-group grouped arm 0.32–0.36, photo arm 0.72–0.90. The weak synthetic species offset gave K-plant 0.67, so
the verdict code returned BLOCKED as written (the BLOCKED path fires).

## Amendment A (2026-12-11, written after the primary run returned every axis UNTESTABLE, before any axis score was read)
What happened: on all 5,976 rows the union rule put 3,648 of 5,664 photos into one group, with 40 shared-cultivar links
between photographers and no cosine merges at 0.97. Every class then failed the ≤ 50% dominance rule, so every axis
was untestable and the pre-registered verdict is BLOCKED. Only the K-plant control score (0.99) has been seen; the
job's secondary scores were not read before this amendment was frozen.
Rule A (`scripts/analyze_U2bA.py`): groups = photographer groups (U2). Each named plant (quoted cultivar or "cultivo"
series stem, within species) stays only in the photographer group holding most of its photos, and its photos in other
groups are dropped. Cross-group OrchidCLIP cosine ≥ 0.97 pairs: the later photo is dropped. An assert checks that no
named plant spans two groups. So no named plant sits on both sides of a split, and photographers are not chained. Cap,
class rule (incl. the dominance rule), controls, PASS and verdict rules are unchanged. The verdict reported as
primary is Rule A's, labeled as an amendment. The BLOCKED union result is reported alongside it.
Limit (both rules): an unnamed plant shot by several photographers (show plants) is not controlled, because OrchidCLIP
cosine cannot find same-plant pairs (see "Why 0.97").
- `scripts/analyze_U2bA.py` acdb2c8ae7dec205 (frozen 2026-12-11 15:17 EST)

## Amendment B (POST-HOC, 2026-12-11 15:18 EST, written after the primary run's secondary scores had been read)
The primary run showed that U2's photographer groups also chain. 160 cross-owner dHash matches (U2: 32) merge 75
owners, including Varella, Rosim and 澎湖小雲雀, into one group of 2,424 capped photos. That group holds over 50% of most
classes, so Rule A (which keeps those groups) is expected to leave most axes untestable. Many dHash matches are not
duplicates: in U2, 5% of dHash pairs had OrchidCLIP cosine < 0.71. Rule B (`scripts/analyze_U2bB.py`, b8585550432d0ace): groups =
Flickr owner only. A dHash near-duplicate is still collapsed to one photo but no longer merges owners. Named-plant and
cosine ≥ 0.97 exclusion as in A. Everything else is unchanged. B is post-hoc: it cannot carry a pre-registered
verdict, and its result is reported as "post-hoc, rule B". The K-group control is the empirical check that
owner-only groups do not leak plants across folds.
