# Day 14: Does a *Dendrobium* sample's chloroplast DNA agree with its species label?

Part 2 of [day 13](../day13-moth-orchid-labels/): the same chloroplast (mother line) check, run on public
*Dendrobium* sequencing samples in NCBI's SRA, under rules written down before any sample was called.

Rechecked on [Day 18](../day18-correction/): holds, as a lower bound: for *D. officinale* it is at least 20 of 944, not 2 of 926
(Known issues).

![Cover frame of the video](media/cover.png)

Video: [`media/video_sound.mp4`](media/video_sound.mp4), 30 s with music and sound.

## Data

- 2,347 SRA BioSamples labeled *Dendrobium*; the first 2 million spots of one run each (`data/full_runs.tsv`,
  `data/full_runlist.txt`, `data/runinfo_h.csv`).
- Reference panel: 425 *Dendrobium* chloroplast genomes from GenBank after QC (`results/panel_clean.tsv`,
  `results/panel_qc.tsv`); 26,914 sites where they differ (`data/sites.bed`), in the coordinates of NC_024019.1
  (*D. officinale*) with one inverted repeat removed, which reads are mapped to (`ref/ref_noIRa.fa`).
- Names follow the GBIF backbone (`data/names.tsv`), so *catenatum* = *officinale*.

## Results

| Call | Samples |
|---|---|
| Label matches mother line | 1,643 |
| Mismatch | 24 |
| Uncertain (close species pairs) | 86 |
| Not tested (no close reference, too few sites, genus-only or hybrid label, *candidum*, no reference, not mapped) | 594 |

- 24 of 1,753 callable samples (1.4%, Wilson 95% CI 0.9–2.0%), in 10 of 167 BioProjects. Samples labeled
  *officinale* (or *catenatum*): 2 of 926.
- 9 of the 24 are one study, PRJNA596360: titled *D. catenatum*, described as three *D. officinale*
  cultivars, its 9 BioSamples labeled *D. nobile*; all 9 chloroplasts read *officinale*.
- Gene check (*matK*, *rbcL*, *ycf1* consensus, BLAST, part of the pre-set rules): 20 of 24 agree with the call,
  but only 4 or 15 of 24 without the panel genomes in the database (Known issues).
- The data cannot say how the labels got crossed.

Full rules, controls and per-project table: `PREREG.md`, `RESULTS.md`.

## Methods

fastq-dump 3.4.1 → minimap2 2.31 (`-x sr`) → samtools 1.25 mpileup (base and map Q ≥ 20) → per-site base
counts. Score per reference = share of reads that disagree with it, at sites with ≥ 3 reads. A call needs ≥ 500
sites and a best reference within 0.02; MISMATCH if the best is another species and, at sites fixed within and
different between the two species, ≤ 10% of reads carry the label's letter (≥ 100 sites), and the called
species has ≥ 2 references. BLAST 2.17.0.

## Files

| Path | What it is |
|---|---|
| `scripts/make_runlist.py`, `map_run.sh`, `counts.sh`, `run_full.sh` | Run list; download, map and count one run; batch driver |
| `scripts/build_table.py`, `species_medoids.py`, `panel_qc.py`, `names.py` | Reference panel, its QC and GBIF names |
| `scripts/call.py`, `call_all.py` | Calls → `results/calls.tsv`, `results/summary.txt`, `results/mismatch_projects.tsv` |
| `scripts/controls.py`, `held_out.py`, `sim_one.sh` | Controls → `results/controls*.txt`, `results/held_out.txt` |
| `scripts/confirm.py`, `cons.sh` | Gene check → `results/confirm/` (per sample `.tsv`, gene consensus `.fa`) |
| `media/dend_video.py` | Draws the video (`dend.mp4`, no sound), `cues_dend.json`, `contact_sheet.png`; reads `results/` |
| `media/audio/` | `bed.yaml` (music), `sfx.py` and `sfx_*.wav`, `mix_dend.py` (cues + music → final mix) |

Python 3; the video uses Python 3.14 with skia-python 144. Scripts are as run and use the absolute paths of
the working directory.

## Known issues

- Not shipped: `data/table.json` (227 MB, panel bases per site; rebuilt by `build_table.py` from the GenBank
  records in `results/panel_clean.tsv`), read alignments and per-run counts.
- The rate is a floor. Samples with under 3,000 covered sites (618 of the 1,753; 334 of the 926 *officinale*)
  cannot be called Mismatch: planted swaps are caught 0 of 109 times at 500-1,000 sites and 13% at 1,000-3,000.
  Over samples with 3,000 or more sites the rate is 24 of 1,135 (2.1%), *officinale* 2 of 592. Swaps between very
  close species land in Uncertain: against the nearest species, 27 of 60 held-out swaps are caught.
- The BLAST database holds the panel genomes, so the gene check is not independent of the call;
  `scripts/confirm.py` and RESULTS.md call it "independent".
- PREREG and RESULTS name scripts without `scripts/`.
- The 0.9–2.0% CI treats samples as independent; resampling BioProjects gives 0.4–2.8%. Nuclear ITS reads agree
  with the chloroplast call in 8 of 8 WGS mismatches; the 15 RNA-seq mismatches have no nuclear check (`audit/`).
- *officinale* 2 of 926 leaves out 18 PRJNA1366085 runs set aside as no close reference: their chloroplasts sit
  0.054–0.075 from all 29 *officinale* records (matches: about 0.005). Counted, the rate is at least 20 of 944
  (2.1%, 1.4–3.2%) (`audit/`).
- The gene check's 20 of 24 depends on the panel genomes in the BLAST database. Without them, the top-bitscore
  rule confirms 4 of 24, and an identity rule 15 of 24 but only 4 of 7 known-good controls (`audit/`).

Photo, music and font credits: `media/credits.txt`.

Jaret Arnold. Code, analysis and video by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
