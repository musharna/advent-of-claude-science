#!/bin/bash
# (renamed from run_one2.sh: a parallel session pkill -f run_one2 hit it) Test 2: run_one.sh (unchanged measurement) + D1 counter inline, then delete the SAM (disk). Usage: run_one2.sh RUN [SPOTS] [TAG]
set -uo pipefail
RUN=$1; SPOTS=${2:-1000000}; TAG=${3:-}; W=$HOME/advent-work/orchid-virus
C=$W/data/counts$TAG; C2=$W/data/counts2$TAG; mkdir -p $C $C2
[ -s $C2/$RUN.tsv ] && exit 0
if [ -n "$TAG" ]; then
  # deeper rescore: same steps as run_one.sh with separate output dirs; mkdir lock so two batches never run the same RUN
  mkdir -p $W/data/lock$TAG; mkdir $W/data/lock$TAG/$RUN 2>/dev/null || exit 0
  TMP=$W/data/tmp/$RUN$TAG; mkdir -p $TMP $W/data/sam$TAG
  source ~/miniconda3/etc/profile.d/conda.sh; conda activate phyllo; MM=$(which minimap2); SAMT=$(which samtools); conda activate bio
  timeout 3600 fastq-dump -X $SPOTS --skip-technical --split-spot -Z $RUN 2>$TMP/dump.log \
   | tee >(awk 'END{print NR/4}' > $TMP/n.txt) \
   | $MM -ax sr -t 2 --secondary=no $W/refs/panel/panel.mmi - 2>/dev/null | $SAMT view -h -F 0x904 - | gzip -1 > $W/data/sam$TAG/$RUN.sam.gz
  sleep 1; N=$(cat $TMP/n.txt); N=${N%.*}
  [ "${N:-0}" -gt 0 ] || { echo "FAIL $RUN no reads" >&2; exit 1; }
  zcat $W/data/sam$TAG/$RUN.sam.gz | python3 $W/scripts/count_sam.py $RUN $N $C/$RUN.tsv; rm -rf $TMP
else
  # retry: NCBI SDL intermittently returns "Failed to call external services" (HTTP 500), observed 17:22
  ok=0; for a in 1 2 3; do $W/scripts/run_one.sh $RUN $SPOTS && { ok=1; break; }; echo "retry $a $RUN" >&2; sleep $((20*a)); done
  [ $ok = 1 ] || exit 1
  N=$(awk -F'\t' 'NR==2{print $2}' $C/$RUN.tsv)
  [ -z "$N" ] && N=$(cat $W/data/tmp/$RUN/n.txt 2>/dev/null || echo 0)
fi
SAM=$W/data/sam$TAG/$RUN.sam.gz
if [ -z "$N" ] || [ "$N" = 0 ]; then N=$(python3 -c "print(0)"); fi
(cd $W && python3 scripts/count_sam2.py $SAM $RUN $N $C2/$RUN.tsv) && rm -f $SAM
