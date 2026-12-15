"""Print BioSample-level design info for manual group curation (no virus data)."""
import json, sys, collections
g=json.load(open('data/autogroups.json'))
attrs=collections.defaultdict(dict)
for l in open('data/biosample_attrs.tsv').read().splitlines()[1:]:
    b,a,v=(l.split('\t')+['',''])[:3]; attrs[b][a]=v.strip()
for p in sys.argv[1:]:
    v=g[p]; print(f"=== {p} {v['species']} n_bs={v['n_bs']} {v['layout']} method={v['method']} vary={v['vary']}")
    print('   title:',v['title'][:120])
    for b,lab in sorted(v['label'].items(), key=lambda x:x[1]):
        print(f"   {b} {v['biosample_run'][b]} | {attrs[b].get('_sample_name','')[:30]} | {lab[:110]}")
