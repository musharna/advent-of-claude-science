# Phalaenopsis label check: results

Plastid (maternal-line) calls for 549 SRA BioSamples labeled *Phalaenopsis* (first 2M spots of one run each),
under the rules in PREREG.md (Amendment 1, Note 2). Analysis and text by Claude (Anthropic), directed by Jaret Arnold.

## Main result (pre-registered)

| call | n |
|---|---|
| MATCH | 339 |
| MISMATCH | 16 |
| UNCERTAIN | 0 |
| NO_CLOSE_REF (best reference > 0.05 discordant) | 60 |
| NOT_CALLABLE (< 150 panel sites) | 71 |
| UNLABELED (genus-only, hybrid, x, sp.) | 60 |
| UNTESTABLE_LABEL (no plastome for the label) | 3 |

- Mislabel rate 16 / 355 = 4.5% (Wilson 95% CI 2.8–7.2%).
- BioProjects with at least one MISMATCH: 3 of 42 with a callable sample.
- Independent check per sample (consensus over *matK*, *rbcL*, *ycf1*, BLAST): 2 of 16 CONFIRMED, 14 NOT_CONFIRMED.
  Two (SRR3606718, SRR3606742) had *P. equestris*, the label's class, among tied top *rbcL* hits. The 14 failed for low gene coverage (12 RNA-seq runs with no
  gene ≥ 50% covered) or *rbcL* ties across many species (2).

| BioProject | label | plastid | samples |
|---|---|---|---|
| PRJNA1185114 (flower bud transcriptome) | *aphrodite* | *pulcherrima* | 9 of 9 callable |
| PRJNA1140195 (pedicel transcriptome) | *aphrodite* | *pulcherrima* | 4 of 4 callable |
| PRJNA288388 (*equestris* transcriptome) | *equestris* | Class A | 3 of 11: the 4, 7 and 12 day seed samples; the 8 floral-tissue samples MATCH |

## Post-hoc checks (not pre-registered)

- Reads pooled per BioProject, same gene check: all three projects CONFIRMED (*pulcherrima*: *matK* + *rbcL*,
  and *matK*; Class A: *rbcL* + *ycf1*).
- Pooled *matK* with the 21 panel plastomes removed from the database: top hits are three independent
  *pulcherrima* records (AB217726, EF079282, KJ733593) for both *aphrodite* projects.
- Per-sample 150 bp+ consensus stretches vs non-panel records: the 3 seed samples give 64–89 stretches to
  Class A, 0 to *equestris*. For the *pulcherrima* calls this test is biased (GenBank has no non-panel
  *pulcherrima* plastome); restricted to stretches with both a *pulcherrima* and a Class A record: 9 to 0
  for *pulcherrima*; three Class A MATCH controls gave 1 to Class A, 1 tie, 0 to *pulcherrima*.

## Reported only

- Mothers of unlabeled samples: Class A 48, *pulcherrima* 12 (all 12 in PRJNA1236945, which also has 12 Class A).
  All 3 *P. x intermedia* (PRJNA735394) have a Class A mother.
- Plastid mixtures (minor ≥ 0.2 over ≥ 50 sites): 47 flagged, 39 of them NO_CLOSE_REF. A lineage missing from
  the panel sits between two references and looks like a mixture, so those 39 are not read as mixtures.
  Callable ones: 6 *equestris* MATCH at 0.20–0.22 Class A; 2 *pulcherrima* MISMATCH at 0.25–0.31 *deliciosa*.
- Nuclear heterozygosity: not run (needs a nuclear mapping pass).

## Controls

All pass (results/controls.txt, results/controls_c1_full.txt): six reference runs MATCH their label on the
full-run counts (margins 0.074–0.127); depth sets N_min = 150; other accessions of the same species give no
MISMATCH; planted mixtures 0/10/30/50% read 0.4/9.1/26.9/45.6. GenBank check: SRR827612 (*equestris*) with
label and call swapped gives CONFIRMED on all three genes, unswapped gives NOT_CONFIRMED.

## Known issues

- Remote BLAST to nt timed out (30 min, one query); the check used a local database of the 920 GenBank
  records for *Phalaenopsis*, *Doritis*, *Ornithochilus* matching the genes or plastid titles (blastdb/query.txt).
- 60 NO_CLOSE_REF samples are untested, including 15 *amabilis*, 3 *lueddemanniana*, 2 *bellina*.

## Files

results/calls.tsv (per sample), results/mixtures.tsv, results/confirm/ (per-sample gene check),
results/confirm_pooled/, results/posthoc/, scripts/ (call.py, confirm.py, mixtures.py, segments_posthoc.py,
pair_posthoc.py, c1_full.py).
