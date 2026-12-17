# Fair-question audit: day14-dendrobium-labels (2026-12-16)

Scripts and outputs: `day14-dendrobium-labels/` (stats.py, reblast.py, reblast2.py, its_vote.py + its_results.txt, off_ncr.py, off_gene.py).

**Claims as posted (README + video)**
- C1. 24 of 1,753 callable *Dendrobium* SRA samples (1.4%, CI 0.9–2.0%) have a chloroplast that doesn't match the label; "the labels got crossed."
- C2. Medicinal *D. officinale*: only 2 of 926 don't match.
- C3. PRJNA596360: 9 samples labeled *nobile*, study says *officinale*, chloroplasts read *officinale*.
- C4. Gene check (*matK*, *rbcL*, *ycf1*, BLAST) agrees: 20 of 24.

**Alternatives considered**
- C1: plastid capture or hybrids (mother ≠ species), so mismatch ≠ mislabel; samples cluster by project, so the Wilson CI is too narrow; the denominator drops 431 untested samples; 53% of the denominator is *officinale*.
- C2: the samples most likely to be wrong drop out as NO_CLOSE_REF; mapping reference and 29 panel records favor *officinale*.
- C3: RNA contamination; reference bias toward the *officinale* mapping reference; a project-level metadata quirk.
- C4: the BLAST DB contains the panel plastomes (circular); the top-bitscore rule rewards alignment length, not identity.

**Tests (CPU, existing BAMs/counts + 50k-spot SRA streams + 3,179 GenBank ITS records)**
- Positive controls: 24/1,753 reproduced from calls.tsv; 59/59 per-gene BLAST verdicts reproduced with the shipped DB; call.py re-call reproduced 38/38 *officinale* NO_CLOSE_REF rows.
- T1 gene check without plastomes (2,471 gene records; panel and >20 kb records removed). The shipped top-bitscore rule gives 4/24 CONFIRMED and 0/7 on WGS MATCH runs of the called species, so it only works through the panel plastomes. An identity rule (≥80% coverage) gives 15/24 CONFIRMED, against 4/7 for those known-good controls. The label species is the top hit in 0/24 (1 tie).
- T2 nuclear ITS read vote (label vs called species), all 8 WGS mismatches: reads favoring label:called = 0:117, 0:16, 0:24, 0:59, 0:96, 0:28, 0:20, 0:3. Controls (11 WGS MATCH runs, 7 from the same project as 4 of the mismatches) favor their own species: 11/11, e.g. *lituiflorum* 18:0, *stuposum* 48:0, *brymerianum* 48:0, weakest *devonianum* 15:3. No mismatch shows the two-parent ITS pattern a hybrid would.
- T3 framing: project-cluster bootstrap CI 0.4–2.8% (vs 0.9–2.0); 14 distinct project×label×call events; non-*officinale* labels 22/827 = 2.7%.
- T4 *officinale* NO_CLOSE_REF: 18 runs in PRJNA1366085 (RNA-seq, 1.4k–15k sites) sit 0.054–0.075 from every one of 29 *officinale* records. MATCH runs have a median of 0.004–0.005. Their nearest record is *kingianum*. Gene consensus (SRR37295274): *matK* 98.0%, *rbcL* 99.0% to the best *officinale* record; the control run scores 100/100/100.

**Verdicts**
- C1 HOLDS as a floor. Nuclear ITS backs the plastid call in 8/8 WGS mismatches, so these are not plastid capture. The CI is understated by clustering (0.4–2.8%), and the 15 RNA-seq mismatches have no nuclear test.
- C2 WEAKENED. "2 of 926" holds only because NO_CLOSE_REF samples are dropped. Counting the 18 PRJNA1366085 runs whose plastid is not *officinale* gives ≥20/944 = 2.1% (1.4–3.2), about 10× the posted figure, mostly from one project.
- C3 HOLDS. f_label ≈ 0; the independent identity check confirms 9/9; the project title agrees.
- C4 WEAKENED. The 20/24 depends on panel plastomes in the DB. The independent check gives 15/24, with 4/7 for known-good controls. The calls are better supported by nuclear ITS than by the gene check as posted.
- UNTESTED: nuclear check of the RNA-seq mismatches. Rerunning ITS on a larger stream (total-RNA libraries carry pre-rRNA) would settle it.
