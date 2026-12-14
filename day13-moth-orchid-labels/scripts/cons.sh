#!/bin/bash
# cons.sh BAM OUT : majority base per position (depth>=3, majority>=0.8) across whole ref
E=/home/mjarnold/miniconda3/envs/orchidvirus3/bin; D=/home/mjarnold/advent-work/phal-identity
$E/samtools mpileup -B -Q 20 -q 20 -d 0 -f $D/ref/aph_noIRa.fa "$1" 2>/dev/null | awk 'BEGIN{OFS="\t"}{r=toupper($3); s=$5; gsub(/\^./,"",s); gsub(/\$/,"",s);
  while (match(s,/[+-][0-9]+/)) { n=substr(s,RSTART+1,RLENGTH-1)+0; s=substr(s,1,RSTART-1) substr(s,RSTART+RLENGTH+n) }
  split("A C G T",B," "); delete c; t=0; for(i=1;i<=length(s);i++){ch=toupper(substr(s,i,1)); if(ch=="."||ch==",") ch=r; if(ch~/[ACGT]/){c[ch]++;t++}}
  if(t>=3){m="";mv=0; for(k in c) if(c[k]>mv){mv=c[k];m=k}; if(mv/t>=0.8) print $2-1,m}}' > "$2"
