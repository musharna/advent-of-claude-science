#!/bin/bash
# map_run.sh RUN: stream the first 2M spots, keep reads mapping to the officinale plastome (one IR removed)
set -euo pipefail
R=$1; D=/home/mjarnold/advent-work/dend-identity; E=/home/mjarnold/miniconda3/envs/orchidvirus3/bin
[ -s $D/bam/$R.bam.bai ] && exit 0
timeout 3600 $E/fastq-dump -X 2000000 --split-spot -Z $R 2>$D/bam/$R.fd.log \
 | tee >(awk 'NR%4==2{n++;b+=length($0)}END{print n,b}' > $D/bam/$R.nreads) \
 | $E/minimap2 -t 1 -a -x sr --secondary=no $D/ref/ref_noIRa.fa - 2>$D/bam/$R.mm.log \
 | $E/samtools view -b -F 4 -q 20 - | $E/samtools sort -o $D/bam/$R.bam -
$E/samtools index $D/bam/$R.bam
$D/scripts/counts.sh $D/bam/$R.bam $D/counts/$R.counts.tsv
echo "$R done $(cat $D/bam/$R.nreads) mapped=$($E/samtools view -c $D/bam/$R.bam)"
