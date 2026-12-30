# Day 21 audit: white flowers, DFR and ANS (2026-12-22, 17:40-18:15 EST)

**Verdict: fix the wording, and fix two species, before posting.** The pattern (some white flowers have far less DFR or ANS RNA, others do not) holds.
The sentence "in the other 10, neither step had dropped that far" does not.

## 1. What each study's own paper says
Our numbers: times less RNA in white (below 1 = more in white), 1M reads, `sensitivity.txt`.

| species | our call | ours DFR / ANS | the paper | result |
|---|---|---|---|---|
| Orychophragmus | ANS | 1.5 / 10.8 | ANS nearly absent in white; DFR not among the changed genes (10.1186/s12870-025-07412-x) | agrees |
| potato | ANS | 3.9 / 12.5 | ANS 28x lower (Table S2); DFR not in its list of 78 changed genes (10.1534/g3.120.401684) | agrees |
| Glossodia | DFR | 16 / 0.9 | DFR1 lower, plus a frameshift (10.1111/mec.17334) | agrees |
| Nicotiana | DFR | 22 / 2.3 | DFR more than 8x higher in colored (10.3390/genes12121976) | agrees |
| radish | DFR | 12 / 6.3 | DFR and F3'H higher in purple; one of two ANS genes is higher in WHITE (10.3389/fpls.2021.643579) | agrees |
| chrysanthemum | both | 33 / 44 | heatmap: 2 of 3 DFR and all 4 ANS genes high in pink only (10.1038/s41467-023-37730-3, Supp. Fig. 30d) | agrees |
| sainfoin | both | 14 / 193 | DFR and ANS both lower (10.1186/s12870-021-02827-8) | agrees |
| Verbena | both | 105 / 14 | DFR and ANS both lower (10.3390/genes15121496) | agrees |
| dogwood | neither | 0.7 / 4.3 | "late biosynthetic genes were not detected as significantly" changed; both red cultivars pooled (10.1002/pld3.70104) | agrees |
| cotton | neither | 1.0 / 1.0 | no key pathway gene differs; cause is a GST (10.1111/pbi.14468) | agrees |
| Iris | neither | 1.05 / 1.84 | FPKM table gives 1.1 and 1.8, "no difference" (10.1155/2023/7407772) | agrees |
| Rosa rugosa | neither | 1.1 / 0.5 | DFR not in the list of changed genes; ANS-type genes mixed, LDOX up and LDO2 down in white (10.48130/OPR-2021-0005) | agrees (ANS mixed) |
| skullcap (Scutellaria) | neither | 3.2 / 0.9 | DFR "significantly lower" in white, and named as a likely cause with a splice-site change (10.1186/s12870-023-04591-3) | **disagrees** |
| Prunus mume | neither | 0.3 / 0.4 | ANS higher in purple-red, by RNA-seq and RT-qPCR; DFR higher in white (10.3390/plants13081077) | **disagrees on ANS** |
| Rhododendron dauricum | neither | 0.8 / 1.4 | abstract: DFR and ANS both higher in purple (10.1016/j.plaphy.2024.108438) | **disagrees** (abstract only) |
| Platycodon | ANS | 1.5 / 7.7 | DFR and ANS not mentioned (checked: full text, PMC8044237) | not reported |
| Macadamia | neither | 0.35 / 0.34 | ANS shown across red stages only, no white vs red value (checked: full text, PMC9931397) | not reported |
| lotus (Nelumbo) | neither | 1.3 / 3.95 | terpenoid paper (checked: full text, PMC9320166) | not reported |
| Rhododendron x pulchrum | neither | 0.7 / 1.1 | bHLH paper; DFR only in the introduction (checked: full text, PMC12157016) | not reported |

**Agrees 12, disagrees 3, not reported 4, unread 0** (R. dauricum: abstract only, full text closed). Of the 9 called lower, 8 are confirmed and none is contradicted.

The disagreements:
- **Skullcap: same number, different cut-off.** The paper's Table S3 FPKM gives DFR 3.5x lower than rose and 2.7x lower than purple. We get 3.2x. (Its "ANS" is annotated as JOX2, a different enzyme.)
- **Prunus: they follow one gene copy, we add two.** Their PmANS (Chr7_0046) is about 1.5x higher in red (about 27 vs 17.5 FPKM, read from Fig. 3; RT-qPCR 3.6x). Their Table S4 has a second ANS gene (Chr7_0031) at 82 FPKM in white and 3.9 in red. The sum is about 3x higher in white; we get 2.7x. No copy is 4x lower in white, so "neither" stands.
- **R. dauricum: unresolved.** Ours is 1.4x for ANS at every identity floor and in both read slices. A second study of white and purple R. dauricum buds found DFR higher in white and no ANS change listed (10.3390/horticulturae9101071).

## 2. Second measurement
Read 2 files, first 500,000 reads (Platycodon 1,000,000), same bait set and rule. **Same call in 5 of 5:** Platycodon ANS (7.3x), lotus neither (3.1x), dogwood neither (3.6x), cotton neither (0.97x), R. dauricum neither (1.4x).
Read 2 comes from the same fragments as read 1, so this tests the counting, not the biology.

## 3. Calls that do not hold up
- **Lotus is miscalled.** About two thirds of the white reads scored as ANS (75 of 110, read 2) come from other genes, against 54 of 353 in red. Mapped to lotus's own proteins (UniProt), ANS1 is 38, 69, 33 per million in white and 341, 398, 493 in red: **about 9x lower, no overlap**. With an identity floor of 75% or more, the frozen rule itself calls ANS lower, in both slices (`floors_main.txt`). Deng 2015 (10.1093/pcp/pcv077, other cultivars) also names ANS as the likely key gene in white lotus.
- **Platycodon does not repeat.** The call rests on 2 buds per color; the closest pair is 8 vs 13 reads. In the same study's open petals, 4 per color, ANS is 5, 692, 5, 83 in white and 76, 61, 38, 73 in violet: not lower.
- **Dogwood breaks the caption.** ANS is 4.3x lower on average. It fails only because one red sample has 2 reads. The planted-drop control finds 0% there, so this species could never have been called for ANS.
- **Skullcap** is a 3.2x miss, with no overlap between colors.
- **Cotton is sound.** GSTF12-type reads: 6, 8, 6 in white and 108, 70, 107 in pink, which matches the paper's causal GST. The pair is real and its labels are right.
- Potato is "ANS" only at the 65% floor. At 75% DFR is 10.7x lower too, so it becomes "both".
- The other seven "neither" species stay under 2.4x at every floor from 65 to 90% (highest: Iris ANS, 1.8x at the frozen floor, 2.35x at 85%). A silent copy inside a sum was checked only in lotus and Prunus.
- Stage: only 5 of the 19 were sampled before opening. In open flowers a drop may already have passed, so "neither" is weaker than "lower".

Corrected split: **9 lower** (8 confirmed by their papers, plus lotus), **7 with neither step even 2x lower** (cotton, Iris, Macadamia, Prunus, both Rhododendrons, Rosa), **3 unclear** (Platycodon, dogwood, skullcap). The frozen rule gives the same 9 / 7 / 3, with Platycodon and lotus swapped.

## 4. "The last two pigment-making steps"
Not accurate. ANS makes the first colored molecule, then UFGT adds the sugar that makes it stable. Iris shows why it matters: its paper has the sugar step (3GT) about 890x lower in white, while we file Iris under "neither".
Use: **"two late steps in making the pigment (DFR and ANS)"**.

## 5. The question and the claim
Worth asking, but not as "Why is a white flower white?". That promises a cause.
- Published causes often lie elsewhere: a MYB regulator (potato), the RsPP gene (radish), a GST (cotton). A reader would take the 9 as "caused by low RNA" and the 10 as "RNA is normal".
- "Neither" does not mean RNA is unchanged. By the same rule (exploratory), dogwood has CHI 9x lower, and both Rhododendrons have GST-type reads 6 to 8x lower (`others_neither.txt`).
- Not a rate in nature. All 5 scored species already seen in the pilot and audit came out "lower", against 4 of the 14 new ones (Fisher p = 0.01).

## 6. Video
Four bins mislead. The DFR / ANS / both split depends on the cut-off (radish ANS is 6.3x lower but filed under "DFR"; potato moves to "both").
Use three groups: "much less", "no real drop", "unclear". Show the 5 "cannot tell" species too. Several photos are not the study plants (`photos/credits.tsv`), so say so.

## Caption
"What's different inside a white flower? I compared public RNA data from white and colored forms of 19 plant species. In 9, white had at least 4x less RNA for DFR or ANS, two late pigment steps. In 7, neither had even halved; 3 were unclear. Less RNA isn't proof of the cause."

If lotus and Platycodon are swapped in the figure, log it in DEVIATIONS.md as a change made after the result was seen.

## Not done
R. dauricum full text. Copy-level check of the other "neither" species. Second slice for the other 14 species. For short periods a paper download ran beside the two archive downloads, so three were open at once.
