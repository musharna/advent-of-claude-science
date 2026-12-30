"""Per-sample CPM and raw reads of DFR, ANS, F3pH for main-set species. python3 -I persample.py [hitsdir] [runs]"""
import sys, importlib.util
sp=importlib.util.spec_from_file_location('s','./scripts/score.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
import os,collections
H=sys.argv[1]; T=sys.argv[2]
g=collections.OrderedDict()
for l in open(T):
    f=l.rstrip('\n').split('\t')
    if os.path.exists(f'{H}/{f[3]}.tsv'): g.setdefault(f[0],{'white':[],'colored':[]})[f[1]].append(S.load(f'{H}/{f[3]}.tsv',65))
for s,d in g.items():
    print(s)
    for k in ('DFR','ANS'):
        print('  ',k,'white',[f"{x['g'][k]/x['n']*1e6:.0f}({x['g'][k]})" for x in d['white']],'colored',[f"{x['g'][k]/x['n']*1e6:.0f}({x['g'][k]})" for x in d['colored']])
    if len(d['white'])>1 and len(d['colored'])>1:
        r=S.score(d['white'],d['colored']); print('   call',r['call'],{k:(round(v[0],2),v[1]) for k,v in r['genes'].items()},'bg',r['background'])
