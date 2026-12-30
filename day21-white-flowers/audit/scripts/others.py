"""Exploratory: other pathway classes >=4x lower in white (same rule, 65% floor) for species called neither. python3 -I scripts/others.py"""
import importlib.util,collections,math,statistics as st
sp=importlib.util.spec_from_file_location('s','./scripts/score.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
M='./main'
K=['CHS','CHI','F3H','F3pH','F3p5pH','DFR','ANS','UFGT','GST','MYBSG6']
def load(p):
    c=collections.Counter();n=0
    for l in open(p):
        f=l.split('\t');n+=1;k=f[1].split('|')[0]
        if k in K and float(f[2])>=65:c[k]+=1
    return {'g':c,'b':{},'n':n}
g=collections.OrderedDict()
want='Cornus_florida Gossypium_hirsutum Iris_bulleyana Macadamia_integrifolia Nelumbo_nucifera Prunus_mume Rhododendron_dauricum Rhododendron_x_pulchrum Rosa_rugosa Scutellaria_baicalensis'.split()
for l in open(f'{M}/runs.tsv'):
    f=l.rstrip('\n').split('\t')
    if f[0] in want: g.setdefault(f[0],{'white':[],'colored':[]})[f[1]].append(load(f'{M}/hits/{f[3]}.tsv'))
for s,d in g.items(): print(f'{s:26}',' '.join(f"{k}:{2**-r[0]:.1f}{'*' if r[1] else ''}({r[2]:.0f})" for k in K for r in [S.compare(d['white'],d['colored'],'g',k)]))
