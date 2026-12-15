"""Read SAM (mapped primary only) on stdin; write per-virus reads + breadth of top contig. Args: run total_reads out.tsv"""
import sys, re, collections
run, total, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
L={}; reads=collections.Counter(); per_contig=collections.Counter(); cov={}
for l in sys.stdin:
    if l.startswith('@'):
        if l.startswith('@SQ'):
            f=dict(x.split(':',1) for x in l.rstrip('\n').split('\t')[1:]); L[f['SN']]=int(f['LN'])
        continue
    c=l.split('\t'); flag=int(c[1])
    if flag & 0x904: continue
    alen=sum(int(n) for n,op in re.findall(r'(\d+)([MDN=X])',c[5]))
    if alen<50: continue
    ref=c[2]; pos=int(c[3]); reads[ref.split('|')[0]]+=1; per_contig[ref]+=1; cv=cov.get(ref)
    if cv is None: cv=cov[ref]=bytearray(L[ref]+1)
    cv[pos-1:pos-1+alen]=b'\x01'*len(cv[pos-1:pos-1+alen])
with open(out,'w') as o:
    o.write('run\ttotal_reads\tvirus\tfamily\treads\trpm\ttop_contig_len\tbreadth\n')
    for v,n in reads.items():
        top=max((r for r in per_contig if r.split('|')[0]==v), key=lambda r:per_contig[r])
        c=cov[top].count(1)
        o.write(f"{run}\t{total}\t{v}\t{top.split('|')[1]}\t{n}\t{n/total*1e6:.2f}\t{L[top]}\t{c/L[top]:.3f}\n")
