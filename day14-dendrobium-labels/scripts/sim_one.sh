#!/bin/bash
# sim_one.sh ACC: 10,000 simulated 150 bp read pairs from one panel plastome -> counts at the variable sites
set -euo pipefail
A=$1; D=/home/mjarnold/advent-work/dend-identity; E=/home/mjarnold/miniconda3/envs/orchidvirus3/bin; W=$D/controls/sim
[ -s $W/$A.counts.tsv ] && exit 0
$E/samtools faidx $D/ref/plastomes_raw.fa $A > $W/$A.fa
$E/wgsim -S 11 -e 0.005 -r 0 -R 0 -N 10000 -1 150 -2 150 $W/$A.fa $W/$A.1.fq $W/$A.2.fq >/dev/null 2>&1
cat $W/$A.1.fq $W/$A.2.fq | $E/minimap2 -t 1 -a -x sr --secondary=no $D/ref/ref_noIRa.fa - 2>/dev/null \
 | $E/samtools view -b -F 4 -q 20 - | $E/samtools sort -o $W/$A.bam - 2>/dev/null
$E/samtools index $W/$A.bam
rm -f "${W:?}/${A:?}.fa" "${W:?}/${A:?}.1.fq" "${W:?}/${A:?}.2.fq"
$D/scripts/counts.sh $W/$A.bam $W/$A.counts.tsv.tmp && mv $W/$A.counts.tsv.tmp $W/$A.counts.tsv
echo "$A done"
