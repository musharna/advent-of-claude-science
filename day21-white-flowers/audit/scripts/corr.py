"""Pairwise correlation of log background counts. python3 -I corr.py <hits> run..."""
import sys,math,collections,importlib.util
sp=importlib.util.spec_from_file_location('s','./scripts/score.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
D={r:S.load(f'{sys.argv[1]}/{r}.tsv',65) for r in sys.argv[2:]}
k=[g for g in set().union(*[d['b'] for d in D.values()]) if sum(d['b'][g] for d in D.values())>=60]
V={r:[math.log2((d['b'][g]+1)/d['n']*1e6) for g in k] for r,d in D.items()}
def c(a,b):
    ma,mb=sum(a)/len(a),sum(b)/len(b); return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
for r in D: print(r,[f'{c(V[r],V[q]):.3f}' for q in D])
