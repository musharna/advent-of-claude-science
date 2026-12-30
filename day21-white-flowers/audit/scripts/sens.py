"""How the 9 / 10 split moves with the fold cut-off and the 'every white below every colored' rule. python3 -I scripts/sens.py"""
import importlib.util,collections,math,statistics as st
sp=importlib.util.spec_from_file_location('s','./scripts/score.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
M='./main'
skip={'Aquilegia_coerulea','Brassica_napus','Clitoria_ternatea','Cymbidium_ensifolium','Euphorbia_pulcherrima'}
g=collections.OrderedDict()
for l in open(f'{M}/runs.tsv'):
    f=l.rstrip('\n').split('\t')
    if f[0] not in skip: g.setdefault(f[0],{'white':[],'colored':[]})[f[1]].append(S.load(f'{M}/hits/{f[3]}.tsv',65))
rows={}
for s,d in g.items():
    for k in ('DFR','ANS'):
        w=[x['g'][k]/x['n']*1e6 for x in d['white']]; c=[x['g'][k]/x['n']*1e6 for x in d['colored']]
        lo,sepok,reads=S.compare(d['white'],d['colored'],'g',k)
        rows[s,k]=dict(fold=lo,sep=max(w)<min(c),reads=reads,closest=min(c)/max(max(w),.5),median=st.median(c)/max(st.median(w),.5))
for cut in (2,2.5,3,3.5,3.9,4,5,6,8):
    a=[s for s in g if any(rows[s,k]['fold']<=-math.log2(cut) and rows[s,k]['sep'] and rows[s,k]['reads']>=10 for k in('DFR','ANS'))]
    b=[s for s in g if any(rows[s,k]['fold']<=-math.log2(cut) and rows[s,k]['reads']>=10 for k in('DFR','ANS'))]
    print(f'cut {cut}x: with separation rule {len(a)}, mean only {len(b)}', 'extra by mean only:', sorted(set(b)-set(a)))
print(f"{'species':28}{'gene':5}{'x less (mean)':>14}{'median':>8}{'closest pair':>13}{'separated':>10}{'reads':>7}")
for (s,k),r in rows.items(): print(f"{s:28}{k:5}{2**-r['fold']:14.2f}{r['median']:8.2f}{r['closest']:13.2f}{str(r['sep']):>10}{r['reads']:7.0f}")
