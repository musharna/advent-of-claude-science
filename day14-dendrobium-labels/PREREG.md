# PREREG: are public Dendrobium datasets the species they are labeled as?

Written 2026-12-12, before the full run. Claude (Opus 5.5) wrote this for Jaret Arnold. Approved by Jaret 2026-12-12.

**Question.** What share of species-labeled *Dendrobium* samples in the NCBI Sequence Read Archive have a
chloroplast (maternal line) that contradicts the label?

**Samples.** SRA, `Dendrobium[Organism]`, listed 2026-12-12 (`data/runinfo_h.csv`, 2,843 runs). Short-read
platforms only (Illumina, BGISEQ, DNBSEQ). Unit = BioSample (2,101 with a species-level label, 200 projects). One
run per BioSample: the one with the most spots. First 2M spots streamed. Genus-only and hybrid labels are not in
the rate; their plastid mothers are listed.

**Names.** Labels and panel species are mapped to GBIF backbone accepted names (fetched at run start, saved to
`data/names.tsv`), so *catenatum* = *officinale*, *primulinum* = *polyanthum*, *aurantiacum* = *chryseum*.
A label and a call are *linked* if either name's GBIF synonyms include an infraspecific name under the other
species (e.g. *D. aurantiacum* var. *denneanum*). *D. candidum* is ambiguous (GBIF: *moniliforme*; Chinese usage:
*officinale*, where the panel's *candidum* records fall): its panel records are dropped and its 22 samples listed.

**Reference panel.** The 425 OK records of `results/panel_clean.tsv` (455 complete *Dendrobium* plastomes; outliers,
low-coverage and unresolved records removed), 26,914 variable sites on NC_024019.1 without IRa. A label is testable
only if its species has ≥1 OK record; others are listed, not counted.

**Call.** Per run, discordance against every OK record (`pilot_call.py`, sites with ≥3 reads, MAPQ ≥ 20). The best
record is the lowest discordance; the label record is the label species' best. At sites where those two records
differ, f_label = label-allele reads / (label + best allele reads), over n_label sites.
- NOT_CALLABLE: the best record has < N_min covered sites (N_min set by control 2 before any real call).
- NO_CLOSE_REF: best discordance > 0.02.
- MATCH: the best record's species is the label species.
- MISMATCH: best species ≠ label, n_label ≥ 100, f_label ≤ 0.05, and the called species has ≥ 2 OK records.
- LINKED: would be MISMATCH, but label and call are linked names. Reported, not in the rate.
- UNCERTAIN: everything else. Close complexes (e.g. *nobile*/*linawianum*, < 40 diagnostic sites) land here.

**Main readout.** Mislabel rate = MISMATCH / (MATCH + MISMATCH + UNCERTAIN), Wilson 95% CI, with counts. Also the
number of BioProjects with ≥ 1 MISMATCH out of those with a callable sample, and the rate among samples labeled
*officinale* (the medicinal species; 1,036 BioSamples labeled *officinale* or *catenatum*).

**Independent check.** Each MISMATCH: consensus of the run's reads over *matK*, *rbcL* and *ycf1*, BLAST against
GenBank nt. Per gene, CONFIRMED if the top species hit is the called species and not the label. A sample is
CONFIRMED if every gene with coverage ≥ 0.5 is CONFIRMED (at least one covered). The confirmed count is reported
next to the rate.

**Controls.** All must pass before the main result is read. Control runs are pilot WGS runs that matched their
label: *aduncum* SRR32941079, *falconeri* SRR32941086, *sinense* SRR18178398, *brymerianum* SRR36843456,
*chrysotoxum* SRR32941099, *capillipes* SRR32941107.
1. Own species: each control run MATCHES.
2. Depth: subsample each control run to 50, 100, 150, 200, 300 and 500 covered sites, 20 draws each.
   N_min = the smallest level with 120/120 MATCH.
3. Leave one out: re-call each control run with its best record removed from the panel; none may be MISMATCH.
   Then for every OK record of a species with ≥ 2 OK records, simulate reads from it, remove it from the panel, and
   call 10 draws at N_min sites. No draw may be MISMATCH (within-species variation must not read as mislabeling).
4. Label swap: each control run relabeled as its nearest other species (*linawianum*, *linawianum*, *christyanum*,
   *lohohense*, *denneanum*, *hancockii*; 295-1,106 diagnostic sites) must be MISMATCH at full depth.
   At N_min, the share of 20 draws called MISMATCH is reported (power).

**Reported only.** Plastid mixtures (minor fraction ≥ 0.2 over ≥ 50 sites); mothers of hybrid-labeled samples;
results by library type.

**Pilot calls are not reused.** The 99 pilot runs (7 exploratory MISMATCH) are re-called under these rules.

**Compute.** jobd CPU job, 4 parallel runs, ~10 h (pilot: 99 runs in 28 min), ~150 GB streamed; only
plastid-mapped BAMs are kept (~13 GB; 79 GB free).

## Amendment 1 (2026-12-12, after control runs, before any real call; approved by Jaret)

Under the rule as written, controls 1, 2 and 3a passed (N_min = 500) and controls 3b and 4 failed
(`results/controls_prereg_rule.txt`):
- 3b: LC727398.1 (deposited as *henanense*, which GBIF merges into *flexicaule*) reads as *huoshanense*. Its
  plastid is 0.0027 from *huoshanense* and 0.023 from *flexicaule*: the merge, not within-species variation.
- 4: falconeri→linawianum (f 0.083) and capillipes→hancockii (f 0.052) came out UNCERTAIN. Sites where two single
  records differ include record-private sites, and WGS runs carry a 5-50% background allele at ~15% of sites.
GBIF merges *sinense* into *christyanum*, so the *sinense* control run's swap label is *wattii*, its nearest other
accepted species.

Changes:
- f_label is computed at sites fixed within all OK records of the called species and of the label species and
  different between them; MISMATCH needs ≥ 100 such sites and f_label ≤ 0.10 (label swaps at fixed sites:
  0.015-0.057).
- A GBIF synonym is merged into its accepted name only if its OK records are nearer that species than any other
  species with panel records. This keeps *henanense* as given; the other merges stand.
- N_min = 500 (control 2).

All four controls pass under these rules (`results/controls.txt`). The 0.10 was chosen after seeing control 4, so
two held-out checks use the pilot's other MATCH runs (not the 6 control runs), criteria fixed before running:
5. Leave one out: each run re-called with its best record removed. Pass: no MISMATCH.
6. Label swap: each run relabeled as its nearest other species with ≥ 100 fixed sites. Pass: ≥ 80% MISMATCH.
Results by library type (WGS, RNA) are reported.
Held-out results (`results/held_out.txt`): 5 PASS, 0/60 MISMATCH. 6 PASS, 47/57 (WGS 33/43, RNA 14/14); the 10 not
called are close pairs at f 0.10-0.22 (e.g. *aphyllum*/*loddigesii*), so mislabels between very close species are
under-detected.
