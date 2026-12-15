#!/bin/bash
# Fetch SRA RunInfo for all Orchidaceae Illumina RNA-seq runs (E-utilities, history server).
set -euo pipefail
Q='"Orchidaceae"[Organism] AND "rna seq"[Strategy] AND "illumina"[Platform] AND "transcriptomic"[Source]'
R=$(curl -s -G "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi" --data-urlencode "db=sra" --data-urlencode "term=$Q" --data-urlencode "usehistory=y" --data-urlencode "retmax=0")
WE=$(echo "$R" | grep -o '<WebEnv>[^<]*' | cut -d'>' -f2); QK=$(echo "$R" | grep -o '<QueryKey>[^<]*' | cut -d'>' -f2); N=$(echo "$R" | grep -o '<Count>[^<]*' | head -1 | cut -d'>' -f2)
echo "count=$N" >&2
: > runinfo_all.csv
for ((s=0; s<N; s+=5000)); do
  curl -s -G "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi" --data-urlencode "db=sra" --data-urlencode "rettype=runinfo" --data-urlencode "retmode=text" --data-urlencode "WebEnv=$WE" --data-urlencode "query_key=$QK" --data-urlencode "retstart=$s" --data-urlencode "retmax=5000" > chunk_$s.csv
  if [ ! -s runinfo_all.csv ]; then cat chunk_$s.csv; else tail -n +2 chunk_$s.csv; fi >> runinfo_all.csv
  rm chunk_$s.csv; sleep 1
done
wc -l runinfo_all.csv >&2
