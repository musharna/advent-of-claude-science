#!/bin/bash
# usage: counts.sh BAM OUT  -> per variable site A C G T counts (0-based pos), base Q>=20, mapQ>=20
set -euo pipefail
D=/home/mjarnold/advent-work/dend-identity; E=/home/mjarnold/miniconda3/envs/orchidvirus3/bin
$E/samtools mpileup -B -Q 20 -q 20 -d 0 -l $D/data/sites.bed -f $D/ref/ref_noIRa.fa "$1" 2>/dev/null | /home/mjarnold/miniconda3/envs/plantcad2/bin/python -I -c '
import sys,re
for l in sys.stdin:
    f=l.split("\t"); r=f[2].upper(); s=re.sub(r"\^.","",f[4]); s=s.replace("$","")
    # drop indel strings
    out=[];i=0
    while i<len(s):
        ch=s[i]
        if ch in "+-":
            j=i+1;m=re.match(r"\d+",s[j:]);n=int(m.group());i=j+len(m.group())+n;continue
        out.append(ch);i+=1
    c={"A":0,"C":0,"G":0,"T":0}
    for ch in out:
        u=ch.upper()
        if u in ".,": c[r]=c.get(r,0)+1
        elif u in c: c[u]+=1
    print(int(f[1])-1,c["A"],c["C"],c["G"],c["T"])
' > "$2"
