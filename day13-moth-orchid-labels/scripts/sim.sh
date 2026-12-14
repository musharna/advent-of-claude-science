#!/bin/bash
# sim.sh A.fa B.fa fracB NPAIRS NAME: simulated read pairs from two plastomes -> plastid counts
set -euo pipefail
D=/home/mjarnold/advent-work/phal-identity; E=/home/mjarnold/miniconda3/envs/orchidvirus3/bin; W=$D/controls/sim
A=$1; B=$2; F=$3; N=$4; NM=$5
NB=$(awk -v n=$N -v f=$F 'BEGIN{printf "%d", n*f}'); NA=$((N-NB))
: > $W/$NM.fq
if [ $NA -gt 0 ]; then $E/wgsim -S 11 -e 0.005 -r 0 -R 0 -N $NA -1 150 -2 150 $A $W/$NM.a1.fq $W/$NM.a2.fq >/dev/null 2>&1; cat $W/$NM.a1.fq $W/$NM.a2.fq >> $W/$NM.fq; fi
if [ $NB -gt 0 ]; then $E/wgsim -S 12 -e 0.005 -r 0 -R 0 -N $NB -1 150 -2 150 $B $W/$NM.b1.fq $W/$NM.b2.fq >/dev/null 2>&1; cat $W/$NM.b1.fq $W/$NM.b2.fq >> $W/$NM.fq; fi
$E/minimap2 -t 2 -a -x sr --secondary=no $D/ref/aph_noIRa.fa $W/$NM.fq 2>/dev/null | $E/samtools view -b -F4 -q 20 - | $E/samtools sort -o $W/$NM.bam - 2>/dev/null
$E/samtools index $W/$NM.bam; rm -f $W/$NM*.fq
$D/scripts/counts.sh $W/$NM.bam $D/controls/sim/$NM.counts.tsv
