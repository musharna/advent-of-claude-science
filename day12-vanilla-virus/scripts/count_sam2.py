"""Deviation D1 counter. Mapped primary reads count if aligned >= 50 bp AND >= 80% of read length AND not
overlapping a 100-bp panel window hit by >= 3 reads in the Arabidopsis negative control (refs/panel/mask.tsv),
AND not overlapping the terminal 200 bp of a Pérez contig (assembly chimera/adapter ends; RefSeq genomes exempt).
Args: sam.gz run total_reads out.tsv"""
import sys, re, gzip, collections
sam, run, total, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
mask=set(tuple(l.split('\t')[:2]) for l in open(sys.argv[5] if len(sys.argv)>5 else 'refs/panel/mask.tsv').read().split('\n') if l)
L={}; reads=collections.Counter(); per_contig=collections.Counter(); cov={}
for l in gzip.open(sam,'rt'):
    if l.startswith('@'):
        if l.startswith('@SQ'):
            f=dict(x.split(':',1) for x in l.rstrip('\n').split('\t')[1:]); L[f['SN']]=int(f['LN'])
        continue
    c=l.split('\t'); flag=int(c[1])
    if flag & 0x904: continue
    alen=sum(int(n) for n,op in re.findall(r'(\d+)([MDN=X])',c[5]))
    qlen=sum(int(n) for n,op in re.findall(r'(\d+)([MIS=X])',c[5]))
    if alen<50 or alen<0.8*qlen: continue
    ref=c[2]; pos=int(c[3])
    if not ref.endswith(('|1054','|1055')) and (pos<=200 or pos+alen>=L[ref]-200): continue
    if any((ref,str(w)) in mask for w in range(pos//100,(pos+alen)//100+1)): continue
    reads[ref.split('|')[0]]+=1; per_contig[ref]+=1; cv=cov.get(ref)
    if cv is None: cv=cov[ref]=bytearray(L[ref]+1)
    cv[pos-1:pos-1+alen]=b'\x01'*len(cv[pos-1:pos-1+alen])
with open(out,'w') as o:
    o.write('run\ttotal_reads\tvirus\tfamily\treads\trpm\ttop_contig_len\tbreadth\n')
    for v,n in reads.items():
        top=max((r for r in per_contig if r.split('|')[0]==v), key=lambda r:per_contig[r])
        c=cov[top].count(1)
        o.write(f"{run}\t{total}\t{v}\t{top.split('|')[1]}\t{n}\t{n/total*1e6:.2f}\t{L[top]}\t{c/L[top]:.3f}\n")
