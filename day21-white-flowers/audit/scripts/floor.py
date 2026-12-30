"""Fold (white/colored, as 'x less in white') of DFR and ANS at stricter identity floors. python3 -I scripts/floor.py <hits> <runs>"""
import sys,os,importlib.util,collections
sp=importlib.util.spec_from_file_location('s','./scripts/score.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
H,T=sys.argv[1:3]
g=collections.OrderedDict()
for l in open(T):
    f=l.rstrip('\n').split('\t')
    if os.path.exists(f'{H}/{f[3]}.tsv'): g.setdefault(f[0],{'white':[],'colored':[]})[f[1]].append(f[3])
print('species, gene, floor: x less (* = passes the rule) [colored reads]')
for s,d in g.items():
    if min(map(len,d.values()))<2: continue
    raw={}
    for r in d['white']+d['colored']:
        c=collections.Counter(); n=0
        for l in open(f'{H}/{r}.tsv'):
            f=l.split('\t'); n+=1
            k=f[1].split('|')[0]
            if k in('DFR','ANS'): c[k,int(float(f[2]))]+=1
        raw[r]=(c,n)
    for k in('DFR','ANS'):
        out=[]
        for fl in (0,65,75,80,85,90):
            mk=lambda r:{'g':collections.Counter({k:sum(v for (q,p),v in raw[r][0].items() if q==k and p>=fl)}),'b':{},'n':raw[r][1]}
            lo,ok,rd=S.compare([mk(r) for r in d['white']],[mk(r) for r in d['colored']],'g',k)
            out.append(f"{fl}:{2**-lo:6.2f}{'*' if ok else ' '}[{rd:.0f}]")
        print(f'{s:26}{k} ','  '.join(out))
