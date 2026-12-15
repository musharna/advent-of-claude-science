"""Seeded order of eligible projects per stratum (PREREG)."""
import json, random
g=json.load(open('data/autogroups.json'))
for s,flag in (('P',True),('N',False)):
    L=sorted(p for p,v in g.items() if v['ok'] and v['perez_pos']==flag)
    random.Random(20261210).shuffle(L)
    open(f'data/order_{s}.txt','w').write('\n'.join(L)+'\n')
    print(s,len(L))
