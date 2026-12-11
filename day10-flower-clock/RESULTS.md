# RESULTS: Linnaeus's flower clock from iNaturalist photo times

The plan is `PREREG.md`, the code is `fetch.py` and `analyze.py`, and the numbers are in `results.json`.
Claude (Opus 5.5) wrote and ran this for Jaret Arnold.

**Controls pass.**
- *Tragopogon pratensis*: −1.25 h [−1.74, −0.74].
- *Mirabilis jalapa*: +1.04 h [+0.32, +1.75].
- Null: +0.04 h [−0.03, +0.11].
- Planted morning bloomer: −2.37 h.

**Main result: UNCLEAR.** Linnaeus's open-window midpoint against the photo-hour shift, over 23 species:
Spearman .39 [−.10, .70]. That is just under the .40 bar, and the CI includes 0.

**Secondary.** Linnaeus's opening time against the shift, over 33 species: Spearman .43 [.06, .69].
- Species he lists as opening by 5 am mostly come out early. Examples: *Tragopogon pratensis* −1.25 h,
  *T. hybridus* −1.41 h, chicory −0.98 h, *Convolvulus tricolor* −1.00 h.
- His 10 am openers come out late: *Modiola caroliniana* +0.84 h, *Mesembryanthemum crystallinum* +0.78 h.

**Reported only.**
- *Ipomoea purpurea* (morning): −1.23 h.
- *Oenothera biennis* (dusk): −0.32 h [−0.91, +0.24], not late.
- Dandelion: +0.26 h. Its "8•9" closing time was read as morning, as printed.

**Known limits.**
- Shifts are under 1.5 h because people photograph flowers mostly while they are open, at their own hours.
- The table's Linnaeus/modern name split comes from the page layout.
- Single-value rows don't state whether the time is opening or closing.

## B: flowering photos only

The plan is `PREREG_B.md` and the numbers are in `results_b.json`. The one change from A: focal photos
must carry the iNaturalist annotation Flowers.

**Controls pass.** *Tragopogon pratensis* −1.77 h [−2.18, −1.34]; *Mirabilis jalapa* +1.18 h [+0.52, +1.83];
null +0.04 h [−0.05, +0.13]; planted morning bloomer −2.51 h.

**Main result: CLOCK HOLDS.** Midpoint against shift, over 15 species: Spearman .64 [.05, .90]. The CI
lower bound only just clears 0. Eight of A's 23 species had fewer than 50 flowering photos and dropped out.

**Secondary.** Opening time against shift, over 25 species: Spearman .34 [−.10, .69], weaker than in A.

**Reported only.** *Ipomoea purpurea* −0.99 h; *Oenothera biennis* +0.10 h [−0.66, +0.81].

**Exploratory, not in the plan.** On the 15 species in both runs, A's shifts give Spearman .38 and B's
give .63, so the rise comes from the flowering filter, not from the smaller species set.

## C: early edge of the day, fresh photos

The plan is `PREREG_C.md` (with one revision made before any C data was read), the code is `analyze_c.py`,
and the numbers are in `results_c.json`. There are 5,901 flowering photos, none used in A or B.
E is a species' early edge: the 10th percentile of its photos' shift against nearby flowers.

**Controls pass.** Null E −3.73 h. *Tragopogon pratensis* E −5.40 h [−5.95, −4.76]; planted morning
bloomer −5.00 h; planted afternoon bloomer −0.38 h; null mean −0.07 h [−0.14, +0.01].

**Main result: CLOCK HOLDS.** Linnaeus's opening time against E, over 26 species: Spearman .68 [.33, .85].
- His 3-5 am openers have E from −6.4 to −3.5 h (chicory −4.79, sow thistle −5.02, *Crepis tectorum* −6.37).
- His 10 am openers have E from −2.9 to −2.6 h (*Modiola* −2.89, *Spergularia rubra* −2.58,
  *Mesembryanthemum crystallinum* −2.70).

**Secondary.** Closing time against the late edge (90th percentile), 17 species: Spearman .44 [−.05, .78].

**Reported only.**
- B's midpoint test on these fresh photos: Spearman .61 [.13, .87], 16 species. B replicates.
- B and C photos pooled: opening vs E .63 [.24, .79], 31 species; closing vs late edge .51 [.12, .78], 22 species.
- *Mirabilis jalapa* E −4.42 h: its photos start early, most likely flowers still open from the evening before.
