# Dendrobium label check: results

Plastid (maternal-line) calls for 2,347 SRA BioSamples labeled *Dendrobium* (first 2M spots of one run each),
under the rules in PREREG.md (Amendment 1). Analysis and text by Claude (Anthropic), directed by Jaret Arnold.

## Main result (pre-registered)

| call | n |
|---|---|
| MATCH | 1,643 |
| MISMATCH | 24 |
| UNCERTAIN | 86 |
| NO_CLOSE_REF (best reference > 0.02 discordant) | 213 |
| NOT_CALLABLE (< 500 covered sites) | 218 |
| UNLABELED (genus-only, hybrid, x, sp.) | 134 |
| AMBIGUOUS (*candidum*) | 22 |
| UNTESTABLE (no panel record for the label) | 3 |
| LINKED | 0 |
| NOT_MAPPED (3 Hi-C runs with no reads in SRA; SRR7122139 fails to download) | 4 |

- Mislabel rate 24 / 1,753 = 1.4% (Wilson 95% CI 0.9–2.0%).
- BioProjects with at least one MISMATCH: 10 of 167 with a callable sample.
- Samples labeled *officinale* (or *catenatum*): 2 / 926 = 0.2% (0.1–0.8%).
- Independent check per sample (consensus over *matK*, *rbcL*, *ycf1*, BLAST): 20 of 24 CONFIRMED.

| BioProject (title) | label | plastid | samples | check |
|---|---|---|---|---|
| PRJNA596360 (*D. catenatum* raw reads) | *nobile* | *officinale* | 9 | 9 CONFIRMED |
| PRJNA1245000 (*Dendrobium* resequencing) | 4 species | 4 others | 4 | 2 CONFIRMED |
| PRJNA439150 (*D. officinale* transcriptome) | *officinale* | *nobile* | 2 | 2 CONFIRMED |
| PRJNA1491142 (three Dabie Mountains species) | *huoshanense* | *officinale* | 2 | 2 CONFIRMED |
| PRJNA1107703 (Asparagales phylotranscriptomics) | *lituiflorum*; *spatella* | *fimbriatum*; *terminale* | 2 | 1 CONFIRMED |
| PRJNA330594 | *lituiflorum* | *aphyllum* | 1 | NOT_CONFIRMED |
| PRJNA747120 (*D. nobile* GBS) | *nobile* | *aphyllum* | 1 | CONFIRMED |
| PRJNA822843 (mitochondrial sequencing) | *brymerianum* | *nobile* | 1 | CONFIRMED |
| PRJNA1194330 (*D. chrysotoxum* raw reads) | *chrysotoxum* | *nobile* | 1 | CONFIRMED |
| PRJNA1489383 (*D. devonianum* mitogenome) | *devonianum* | *officinale* | 1 | CONFIRMED |

- PRJNA596360 is titled *D. catenatum* (a synonym of *officinale*) at the project level, while its runs are
  labeled *nobile*; the plastid agrees with the project title.
- NOT_CONFIRMED: SRR32941076 (*gratiosissimum*→*polyanthum*, *matK* top hit *parishii*), SRR32941110
  (*stuposum*→*christyanum*, no gene agrees), SRR3932145 (*lituiflorum*→*aphyllum*, *rbcL* top hit
  *polyanthum*), SRR29002513 (*lituiflorum*→*fimbriatum*, *matK* top hit *harveyanum*). None returned the label.
  The first two are also flagged as plastid mixtures (0.45) toward the species BLAST names, and sit near the
  rule's edges (f_label 0.095 and best_dis 0.0199).
- Per-sample table: results/calls.tsv; gene checks: results/confirm/.

## Reported only

- By library type (MATCH / MISMATCH / UNCERTAIN): RNA-seq 1,115 / 15 / 62; WGS 191 / 8 / 13; RAD-seq 262 / 1 / 8;
  amplicon 69 / 0 / 1; Hi-C 3 / 0 / 1; other 3 / 0 / 1.
- Mothers of unlabeled samples (134): *nobile* 26, *officinale* 13, *capillipes* 12, *parishii* 8, 30 other
  species with 1–4 each.
- Plastid mixtures (minor ≥ 0.2 over ≥ 50 sites): 147 flagged, 115 of them NO_CLOSE_REF (a lineage missing from
  the panel looks like a mixture). Callable: 20 MATCH, 4 UNCERTAIN, 2 MISMATCH.

## Controls

All pass under Amendment 1 (results/controls.txt, results/held_out.txt): six reference runs MATCH; depth sets
N_min = 500; leave-one-out on 412 simulated panel records gives no MISMATCH; the six label swaps are MISMATCH at
full depth but 0/20 at 500 sites, so only deeply covered samples can be called MISMATCH. Held out: 0 of 60
pilot MATCH runs become MISMATCH; 47 of 57 label swaps are caught (the 10 missed are close pairs). GenBank
check: SRR32941079 (*aduncum*) with label and call swapped gives CONFIRMED on all three genes, unswapped
NOT_CONFIRMED.

## Known issues

- The rate is a floor: close species pairs (f 0.10–0.22) are UNCERTAIN, not MISMATCH, and 431 samples
  (NO_CLOSE_REF, NOT_CALLABLE) are untested, including 38 labeled *officinale* with best reference 0.020–0.081
  discordant (18 in PRJNA1366085).
- MISMATCH samples cluster: 9 of 24 come from one project (PRJNA596360).
- The BLAST database (blastdb/, 2,942 GenBank *Dendrobium* *matK*/*rbcL*/*ycf1* records) includes the panel
  plastomes, so the gene check is not fully independent of the call.
- Names follow the GBIF backbone (data/names.tsv); *henanense* is kept separate from *flexicaule*.

## Files

results/calls.tsv (per sample), results/summary.txt, results/confirm/ (per-sample gene check),
results/mismatch_projects.tsv, results/controls.txt, results/held_out.txt, data/names.tsv, data/linked.tsv,
scripts/ (call.py, call_all.py, confirm.py, controls.py, held_out.py, names.py).
