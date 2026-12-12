# PREREG confirm: do the Flickr form classifiers hold on judged, held-out plants?

Written 2026-12-12 01:48 EST, before any confirmation photo was embedded or scored. Only the hash checks, label
counts (`COLLECT_CONFIRM.md`) and contact-sheet duplicate checks have touched these photos.

## Why
U2b's form signal is post hoc (rule B) and comes from Flickr owner-labeled photos. This is a single out-of-sample test
on photos labeled by judges or curators (AOS OrchidPro award epithets, CAOB podium captions, Smithsonian records).
No plant shares a clone name with any Flickr photo, and no photo is a hash duplicate of one.

## Data
- Train: the exact U2b rule-B rows and classes per axis (`results/results_U2bB.json` `_idx`, groups = Flickr owner
  from `results_U2bB_groups.npz`), features from `data/emb_U2b.npz`. Nothing about training changes.
- Test: `data/confirm/manifest.tsv` rows with `in_confirm`=1 (477: AOS 325, CAOB 139, Smithsonian 13), single label
  on the axis. Embedded by `scripts/embed.py`, unchanged (same towers, 384 px decode, same histograms).
- Evaluated classes: in the training class list and with ≥ 5 distinct test plants (`plant_id`: AOS/CAOB clone name,
  else award or exhibitor + form; SI accession). Expected from the manifest:
  - *purpurata* lip color (8): carnea, sanguinea, slate, rubra, semi-alba, roxo, alba, russelliana.
  - petal (3): flammea, striata, venosa. Lip pattern: anellata only, so untestable.
  - *intermedia* color (2): coerulea, alba. Pattern (2): orlata, aquinii (aquinii includes AOS "Flamea", as in U2b).

## Model and metric (`scripts/score_confirm.py`)
Per axis and feature (OrchidCLIP primary; BioCLIP 2, global HSV histogram B1, 3×3 grid histogram B2): scaler →
PCA(≤ 128) → balanced L2 logistic, all fit on the training rows only. C comes from {0.001, 0.01, 0.1, 1}, chosen by
inner grouped 3-fold CV on training rows. Each model predicts over all its training classes and is applied once to
the test rows.
- BA = macro recall over the evaluated classes. 95% CI from 2,000 plant-cluster bootstrap resamples of test plants,
  paired across features.
- Δ = OrchidCLIP BA − B1 BA, with its paired bootstrap CI.
- Shuffle: 30 permutations of the training labels (C = 0.1) give the null distribution of test BA.
- Axis PASS: Δ ≥ 0.05, Δ CI lower bound > 0, and BA > the 95th percentile of the shuffles. Clean fail: Δ CI upper
  bound < 0.05.

## Controls (any failure ⇒ BLOCKED for that species)
- K-shuffle: the mean shuffled test BA must be ≤ 1/(number of training classes) + 0.05 on every tested axis.
- Positive control (same domain shift): species, *purpurata* vs *intermedia*. Train on balanced rule-B capped rows,
  test on all usable confirmation photos (not duplicate, not clone match, flower visible, not a cross). OrchidCLIP
  BA must be ≥ 0.90.

## Verdict (per species, OrchidCLIP)
- BLOCKED: a control fails, or the color axis is untestable.
- CONFIRMED: color PASS and ≥ 1 pattern axis PASS.
- NOT CONFIRMED: color clean fail, or color PASS with every testable pattern axis a clean fail.
- UNCLEAR: anything else.

The script prints SIGNAL/NULL for CONFIRMED/NOT CONFIRMED.

## Secondary (descriptive, no verdict weight)
- BioCLIP 2 and grid-histogram scores.
- BA by source (AOS vs CAOB + SI).
- Plant-weighted BA (one vote per plant).
- Per-class recall and confusions.
- Predictions for test rows of training classes with fewer than 5 plants (lip pattern anellata, marginata, vinicolor, tipo …).
- *intermedia* aquinii split by Carlos Gomes term (aquinii vs flamea).
- marginata → orlata rate, reported both separate and merged.
- anelata vs argolão: argolão has 0 test photos, so only anellata's predictions can be reported.

## Known risks, stated up front
AOS photos are mostly studio shots on black, which differ from Flickr's mix. The histogram baseline sees the same
shift, so Δ partly controls for it. The test set is small: 6–55 plants per class. A plant with several AOS photos
counts once in the bootstrap.

## Deviations
Any change after the first real scoring run goes in RESULTS_confirm.md with its reason.

## Frozen (sha256 prefix, 2026-12-12 01:48 EST)
- `scripts/score_confirm.py` b6a6380b9e8d6f3e, `scripts/synth_confirm.py` 1ba3d768a8d067af
- `scripts/embed.py` 9d7dbfdff1592820 (U2)
- `scripts/label_confirm.py` 6df0f51376c2b60b, `scripts/manifest_confirm.py` 0d7cf664ca4b1d83
- `scripts/crawl_aos.py` cd00549a5fd2c0bf
- `data/confirm/manifest.tsv` afa88b6e1e00808a

Harness check (`synth_confirm.py`; jobs 10805/10806, NPERM=5): fake test embeddings copied from Flickr rule-B rows,
with the planted run (same label) expected to PASS and the null run (label ignored) not to. Result appended below
when it lands, before the real scoring job starts.

Harness run 1 (jobs 10805/10806, 02:55 EST; frozen v1 code): the plumbing works. Planted test BA was 0.79–0.97 and null BA near chance (lip color 0.13, petal 0.35, *intermedia* 0.17 / 0.45). The species control scored 0.998 in both runs.
The run found two problems:
(a) *intermedia* came back BLOCKED in both runs. On the null run, shuffled pattern BA was 0.384, just over the 0.383 limit (1/3 + 0.05). The model trains on 3 classes but is tested on 2 (marginata has under 5 plants). The shuffled models seldom predict the untested class, so a label-blind model reaches about 0.38–0.39 instead of 1/3.
(b) The planted test photos were copies of training photos, so the histogram memorized them too. That left the Δ rule with no gap to detect (*purpurata* color Δ CI −0.005 to 0.12).

## Amendment 1 (2026-12-12, after the harness, BEFORE any real confirmation photo was scored)
The real embeddings (`data/emb_confirm.npz`, job 10807) exist, but no score has been computed from them.
- **K-shuffle control:** per shuffle, the excess is shuffled BA minus that run's own label-independent BA (mean over the evaluated classes of the share of test photos predicted as that class). The control passes if the mean excess is ≤ 0.05. This replaces "≤ 1/(training classes) + 0.05". Shuffle q95 in the PASS rule is unchanged.
- **Planted harness:** only the CLIP towers are copied by label. Histogram features come from a random same-species photo.
- Nothing else changes. Hashes (frozen 2026-12-12 02:56 EST): `scripts/score_confirm.py` 54b1fd8699f136a8, `scripts/synth_confirm.py` 743e296338a553ce.

Harness run 2 (jobs 10812/10813, amended code, NPERM=5):
- Planted: SIGNAL for both species. OrchidCLIP BA 0.79–0.97 vs histogram 0.11–0.41; every Δ CI lower bound is ≥ 0.38.
- Null: no axis passes (UNCLEAR for both). BA is at the label-blind level and every Δ CI spans 0.
- Shuffle excess is −0.02 to +0.03 on every axis in both runs. The species control is 0.998.
The harness behaves as intended, so the real scoring job was submitted next.
