#!/bin/bash
# Subsample one SRA run (first 1M spots), map to virus panel, count; keep only mapped SAM. Usage: run_one.sh RUN [SPOTS]
set -euo pipefail
RUN=$1; SPOTS=${2:-1000000}; W=$HOME/advent-work/orchid-virus; OUT=$W/data/counts; TMP=$W/data/tmp/$RUN
mkdir -p $OUT $W/data/sam $TMP; [ -s $OUT/$RUN.tsv ] && exit 0
source ~/miniconda3/etc/profile.d/conda.sh
conda activate bio
conda activate phyllo; MM=$(which minimap2); SAMT=$(which samtools); conda activate bio
# stream: dump -> count lines (tee) -> minimap2; no raw reads on disk (D3: streaming after OOM in first batch)
timeout 1800 fastq-dump -X $SPOTS --skip-technical --split-spot -Z $RUN 2>$TMP/dump.log \
  | tee >(awk 'END{print NR/4}' > $TMP/n.txt) \
  | $MM -ax sr -t 2 --secondary=no $W/refs/panel/panel.mmi - 2>/dev/null | $SAMT view -h -F 0x904 - | gzip -1 > $W/data/sam/$RUN.sam.gz
sleep 1; N=$(cat $TMP/n.txt); N=${N%.*}
[ "${N:-0}" -gt 0 ] || { echo "FAIL $RUN no reads" >&2; exit 1; }
zcat $W/data/sam/$RUN.sam.gz | python3 $W/scripts/count_sam.py $RUN $N $OUT/$RUN.tsv.part
mv $OUT/$RUN.tsv.part $OUT/$RUN.tsv; rm -rf $TMP
echo "done $RUN $N"
