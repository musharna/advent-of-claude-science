# Day 12: How much of a vanilla pod's RNA is virus?

A 2025 study sequenced vanilla pods to find vanillin genes. This counts the reads in public orchid RNA-seq
libraries that come from orchid viruses, and finds most of the vanilla pod reads are Cymbidium mosaic virus.

![Final frame of the video](media/still.png)

Video: [`media/video.mp4`](media/video.mp4), the first 2,000 reads of one pod sorted by the pipeline (30 s).

## Data

- 1,496 runs from 118 public orchid RNA-seq studies in NCBI SRA (`data/groups_all.tsv`, `data/runinfo.csv`);
  the first 1M spots (2M reads) of each.
- Vanilla pods: PRJNA974693, 36 runs (Gastelbondo et al. 2025, doi 10.1186/s12870-025-06360-w).
- Virus panel: 1,055 sequences of 167 orchid viruses, the curated contigs of Pérez et al. 2026
  (doi 10.1128/jvi.00624-26) plus RefSeq Cymbidium mosaic virus (CymMV, NC_001812) and Odontoglossum ringspot
  virus (NC_001728) (`data/panel/panel.fa`).
- Control: SRR40065722, an *Arabidopsis* library run the same way (`media/data/pipeline.json`).

## Results

- 60 of 1,496 runs are over half virus reads, all mainly CymMV; 34 of them are vanilla pods.
- All 36 vanilla runs are 43–83% virus, almost all CymMV; the vanilla study ranks 2nd of 118 by its highest run.
- The vanilla paper: "The unmapped reads were identified as viral RNA contamination according to NCBI blast and
  subsequently removed from downstream analysis." It reports 791.7M of 2.23B reads mapped to vanilla (36%).
- A 2026 paper from the same lab (Potts et al., doi 10.3389/fpls.2026.1795375) reuses these libraries as
  fruit-development data.
- Control: no virus passes; its top hit (12,115 reads per million) covers 0.9% of the matched sequence.

## Methods

fastq-dump 3.4.1 (`-X 1000000 --split-spot`) → minimap2 2.31 (`-ax sr`) → samtools 1.25 (primary mapped
reads) → `count_sam.py`: alignments ≥ 50 bp; per virus, reads, reads per million (RPM) and breadth (share of
its most-hit sequence covered). A virus is called at RPM ≥ 100 and breadth ≥ 0.20. Virus share = reads of
called viruses / all reads (`41_virus_share.py`).

## Files

| Path | What it is |
|---|---|
| `scripts/01`–`07`, `23_freeze_groups2.py` | Find runs, fetch metadata, group samples → `data/groups_all.tsv` |
| `scripts/08_build_panel.py` | Builds the virus panel |
| `scripts/run_one.sh`, `count_sam.py`, `ov_screen_one.sh`, `run_batch.sh`, `24_ov_screen_batch.sh` | Download, map and count one run; batch drivers → `data/counts/` |
| `scripts/41_virus_share.py` | Per-run virus share → `results/test3_share.tsv` |
| `media/mock2d_v2_sort_anim.R` | Draws the video frames (R + ggplot2; `ffmpeg` joins them); data via `mock2d_v2_data.R`, `mock2d_common.R` |
| `media/depth.py`, `extract_units.py` | Per-letter depth, the 2,000 reads and the read pile in the video → `media/data/` |

`data/counts/<run>.tsv`: run, total_reads, virus, family, reads, rpm, top_contig_len, breadth (one row per
virus with any reads).

`results/test3_share.tsv`:

| Column | Meaning |
|---|---|
| bioproject, species, group, run | Study, species, sample group, SRA run |
| virus_share | Reads of called viruses / all reads (first 1M spots) |
| top_virus, called | Called virus with most reads; all called viruses |

## Known issues

- Shares use the first 1M spots of each run, not the whole run (vanilla runs have 28-32M spots). Full-depth recounts of three vanilla runs gave the same shares to within 0.05 points (first 1M vs all reads: 43.49 vs 43.52, 66.80 vs 66.76, 83.20 vs 83.19).
- Scripts are as run and use the absolute paths of the working directory; `count_sam2.py`, called by
  `ov_screen_one.sh`, writes a count not used here.

Jaret Arnold. Code, analysis and video by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
