"""Reads per bait protein and identity band for one gene class, white vs colored. python3 -I bysubj.py <hitsdir> <runs.tsv> <species> <class>"""
import sys,collections
H,T,S,K=sys.argv[1:5]
runs=[l.rstrip('\n').split('\t') for l in open(T) if l.startswith(S+'\t')]
tab=collections.defaultdict(dict); tot={}
for r in runs:
    c=collections.Counter(); n=0
    for l in open(f'{H}/{r[3]}.tsv'):
        f=l.split('\t'); n+=1
        if f[1].startswith(K+'|'):
            p=float(f[2]); c[(f[1].split('|')[1],'<65' if p<65 else '65-80' if p<80 else '80+')]+=1
    tot[r[3]]=n
    for k,v in c.items(): tab[k][r[3]]=v
print('run order:',[(r[1],r[3]) for r in runs])
for k,v in sorted(tab.items(),key=lambda z:-sum(z[1].values()))[:14]: print(f'{k[0][:45]:46}{k[1]:6}',[v.get(r[3],0) for r in runs])
