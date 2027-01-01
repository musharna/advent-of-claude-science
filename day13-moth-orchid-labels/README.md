# Day 13: Does a moth orchid's chloroplast DNA agree with its species label?

Orchids get their chloroplasts from the seed plant, so chloroplast DNA names the species of a plant's mother
line. This checks public *Phalaenopsis* sequencing samples in NCBI's SRA against the label each was
deposited with, under rules written down before any sample was called.

Rechecked on [Day 18](../day18-correction/): holds in a weaker form. 13 of the 16 mismatches come from one submitter; without it
the rate is 0.9% (Known issues).

![Cover frame of the video](media/cover.png)

![One sample's reads at six sites, and its disagreement with each reference](media/still_verdict.png)

Video: [`media/video_sound.mp4`](media/video_sound.mp4), one camera move from a labeled flower down to single
DNA letters and back out to all samples (54 s, with music and sound).

## Data

- 549 SRA BioSamples labeled *Phalaenopsis*; the first 2 million spots of one run each (`data/samples.tsv`,
  `data/runlist.txt`, `data/runinfo.csv`).
- Reference panel: 20 *Phalaenopsis* chloroplast genomes, 1 outgroup and 8 marker sets; 8,050 sites where
  they differ (`data/table2.json`, `data/sites.bed`), in the coordinates of the *P. aphrodite* chloroplast
  genome with one inverted repeat removed, which reads are mapped to (`ref/aph_noIRa.fa`).

## Results

| Call | Samples |
|---|---|
| Label matches mother line | 339 |
| Mismatch | 16 |
| Not callable (too few sites, no close reference, genus-only or hybrid label, no reference for the label) | 194 |

- 16 of 355 callable samples (4.5%, Wilson 95% CI 2.8–7.2%; 0–17.7% resampling BioProjects), all in 3 of 42
  BioProjects: 9 of 9 callable "*aphrodite*" in PRJNA1185114 and 4 of 4 in PRJNA1140195 carry *P. pulcherrima*
  chloroplasts; 3 of 11 "*equestris*" in PRJNA288388 (the seed samples) carry the *aphrodite* group's
  (*aphrodite*, *amabilis*, *sanderiana*, not separable here).
- Gene check (*matK*, *rbcL*, *ycf1*, BLAST): 2 of 16 confirmed per sample (most lacked gene coverage); with
  reads pooled per project, added after the calls, all 3 projects confirmed. Not independent of the calls (Known
  issues).
- The data cannot say why: a hybrid with a different mother species, a mix-up, or something else.

Full rules, controls and per-project table: `PREREG.md`, `RESULTS.md`.

## Methods

fastq-dump 3.4.1 → minimap2 2.31 (`-x sr`) → samtools 1.25 mpileup (base and map Q ≥ 20) → per-site base
counts. Score per reference = mean share of reads that disagree with its base, at sites with ≥ 3 reads. Call
needs ≥ 150 sites and a best reference within 0.05; MISMATCH if the best is outside the label's species group
and that group's best is ≥ 0.05 worse. BLAST 2.17.0 against a local database of 920 GenBank records.

## Files

| Path | What it is |
|---|---|
| `scripts/map_run.sh`, `counts.sh`, `run_all.sh` | Download, map and count one run; the batch driver |
| `scripts/call.py` | Scores and calls → `results/calls.tsv` (scoring as in the pilot's `caller.py`) |
| `scripts/controls.py`, `c1_full.py`, `sim.sh` | Controls → `results/controls*.txt` |
| `scripts/confirm.py`, `cons.sh` | Gene check → `results/confirm/`, `results/confirm_pooled/` |
| `scripts/mixtures.py`, `segments_posthoc.py`, `pair_posthoc.py` | Reported-only and post-hoc checks → `results/mixtures.tsv`, `results/posthoc/` |
| `counts/SRR31313217.counts.tsv` | Base counts for the sample shown in the video |
| `media/video.py` | Draws the video (`video.mp4`, no sound) and `cues.json`; helpers in `phal_video.py`; fonts Lato (SIL OFL) |
| `media/audio/` | `bed.yaml` (music, rendered with FluidSynth), `sfx.py` and `sfx_*.wav`, `mix.py` (cues + music → final mix) |

Python 3; the video uses Python 3.14 with skia-python 144. Scripts are as run and use the absolute paths of
the working directory.

## Known issues

- PREREG and RESULTS name scripts without `scripts/`.
- 60 samples with no close reference were not tested, including 15 *amabilis*.
- The video's read counts on the genome ring and its read lengths are drawn for visibility, not to scale.
- Samples are clustered by project: resampling BioProjects gives a 95% CI of 0-17.7%, not 2.8-7.2%. One RAD-seq
  project (PRJNA1320963, all *aphrodite* group, no mismatches) supplies 173 of the 355; without it the rate is 16
  of 182 (8.8%, 5.5-13.8%). 287 of the 355 are labeled within the *aphrodite* group, where swaps can't be seen,
  so a high match rate is partly built in (`audit/`).
- The BLAST database holds the 21 panel genomes the calls are made against, so the gene check is not independent of
  the call.
- The two *aphrodite* projects (13 of the 16 mismatches) have one submitter (`CenterName` in `data/runinfo.csv`);
  without it the rate is 3 of 342 (0.9%).

Photo, music and font credits: `media/credits.txt`.

Jaret Arnold. Code, analysis and video by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
