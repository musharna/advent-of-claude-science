# PREREG: are public moth orchid datasets the species they are labeled as?

Written 2026-12-11, before the full run. Claude (Opus 5.5) wrote this for Jaret Arnold. Draft until Jaret approves.

**Question.** What share of species-labeled *Phalaenopsis* samples in the NCBI Sequence Read Archive have a
chloroplast (maternal line) that contradicts the label?

**Samples.** SRA, `Phalaenopsis[Organism]`, listed 2026-12-11 (`runinfo.csv`, 704 runs). Unit = BioSample (452
with a species-level label). One run per BioSample: the one with the most spots. First 2M spots streamed.
Genus-only, "hybrid cultivar" and "x intermedia" labels are not in the rate; their plastid mothers are listed.

**Reference panel.** The 20 *Phalaenopsis* plastomes + 1 outgroup and 8 marker sets of the pilot (`table2.json`,
8,050 sites). Classes:
- Class A = *aphrodite* (incl. subsp. *formosana*), *amabilis*, *sanderiana*, and the cultivar plastomes Tiny
  Star and Ning chuang hua jing 5. These cannot be told apart by plastid.
- Every other species is its own class.
- A label is testable only if its class has a full plastome in the panel. Labels known only from markers
  (*bellina*, *celebensis*, *fasciata*, *lueddemanniana*, *schilleriana*) and labels with no reference are listed,
  not counted.

**Call.** Discordance per reference as in the pilot (`caller.py`, sites with ≥3 reads, base and map Q ≥ 20).
- Callable: the best reference has ≥ N_min covered sites (N_min fixed by control 2 before any real call).
- No close reference: best discordance > 0.05.
- MATCH: best reference is in the label's class.
- MISMATCH: best is outside the label's class, and the label class's best discordance exceeds it by ≥ 0.05.
- UNCERTAIN: best is outside the label's class with a margin < 0.05.

**Main readout.** Mislabel rate = MISMATCH / (MATCH + MISMATCH + UNCERTAIN), Wilson 95% CI, with counts. Also the
number of BioProjects with ≥1 MISMATCH, out of those with a callable sample, since labels are set per project.

**Independent check.** Each MISMATCH: build a consensus of the run's reads over *matK*, *rbcL* and *ycf1* and
BLAST it against GenBank nt. CONFIRMED if the top species hit is in the called class and not the label's class.
The confirmed count is reported next to the rate.

**Controls.** All must pass before the main result is read.
1. Own-species runs: genome-project WGS for *equestris* (SRR827612), *pulcherrima* (SRR1762753), *wilsonii*
   (SRR20710656), *zhejiangensis* (ERR7622442) and Class A (SRR5483069) each MATCH with margin ≥ 0.05. RNA
   (SRR3613481, *equestris*) MATCHES.
2. Depth: subsample those 5 WGS runs to 50, 100, 150, 200, 300 and 500 covered sites, 20 draws each.
   N_min = the smallest level with 100/100 correct calls and 0 MISMATCH.
3. Same species, other accession: for every species with a second GenBank plastome not in the panel, simulate
   reads at N_min sites, 10 draws. All must MATCH (within-species variation must not read as mislabeling).
4. Mixtures: simulated Class A + *equestris* at 0/10/30/50% must read back within ±7 points.

**Reported only.** Plastid mixtures (minor fraction ≥ 0.2 over ≥ 50 sites); mothers of hybrid-labeled samples;
nuclear heterozygosity per kb for RNA runs at ≥ 20x (no hybrid calls: the pilot's F1 control was weak).

**Pilot calls are not reused.** SRR31313217 (195 sites, *pulcherrima* 0.010 vs next 0.116) and SRR29992034
(29 sites, *lobbii* 0.000, *pulcherrima* 0.035) are re-called under these rules like every other sample.

**Compute.** jobd CPU job, 4 threads, ~8-10 h, ~50 GB streamed; only plastid-mapped BAMs are kept.

**Next.** *Dendrobium* gets its own pre-registration after this result.

## Amendment 1 (2026-12-11, after control runs, before any real call; approved by Jaret)

Controls 1 and 2 failed as written: *wilsonii*, *braceana* and *stobartiana* plastids are too close to separate
(*wilsonii* genome run margin 0.005). Changes:
- Class B = *wilsonii*, *braceana*, *stobartiana*, treated like Class A.
- N_min = 150 (control 2 with Class B: 100/100 at 150 sites).
- Control 3 passes if no draw is MISMATCH, its stated purpose. Same-species accessions that come out
  NO_CLOSE_REF (MW194929.1 *wilsonii*, MZ681479.1 *difformis* in the what-if run) are reported as a limit:
  within-species plastid variation can exclude a sample, not mislabel it.

## Note 2 (2026-12-12, after the calls, before any BLAST of a MISMATCH)
The independent check gives a verdict per gene. A sample is CONFIRMED if every gene with coverage ≥ 0.5 is
CONFIRMED (at least one gene covered); NOT_CONFIRMED otherwise. confirm.py is tested first on SRR827612
(equestris genome run) with label and call swapped, which must give CONFIRMED.
