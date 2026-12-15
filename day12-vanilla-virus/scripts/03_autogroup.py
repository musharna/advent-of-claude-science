"""Heuristic group labels per candidate BioProject from BioSample attributes (unit = BioSample)."""
import csv, collections, re, json, sys
rows=[r for r in csv.DictReader(open('data/runinfo_all.csv')) if r.get('Run','')[:3] in ('SRR','ERR','DRR')]
attrs=collections.defaultdict(dict)
for l in open('data/biosample_attrs.tsv').read().splitlines()[1:]:
    b,a,v=(l.split('\t')+['',''])[:3]; attrs[b][a]=v.strip()
per=set(l.split('\t')[12] for l in open('refs/perez/Table_virus.tsv').read().splitlines()[1:])
bp=collections.defaultdict(list)
for r in rows: bp[r['BioProject']].append(r)
IDLIKE=re.compile(r'sample_name|_title|replicate|^rep|biomaterial_provider|collection_date|sample_id|isolate|identifier|description|^id$|submitter|accession|name$|lat_lon|note|bioproject|library|run',re.I)
def strip_rep(s):
    s=s.strip()
    s=re.sub(r'[\s_\-\.]*(rep|r|replicate|bio)?[\s_\-\.]*\d{1,2}$','',s,flags=re.I)
    s=re.sub(r'[\s_\-\.]*[a-c]$','',s) if re.search(r'[\-_\.][a-cA-C]$',s) else s
    return s
out={}
for p,rs in bp.items():
    if not(6<=len(rs)<=36 and len({r['ScientificName'] for r in rs})==1): continue
    first={}
    for r in rs: first.setdefault(r['BioSample'],r)
    bss=sorted(first)
    keys=set().union(*[attrs[b].keys() for b in bss])
    vary=[k for k in sorted(keys) if not IDLIKE.search(k) and len({attrs[b].get(k,'') for b in bss})>1]
    method='attrs'
    lab={b:' | '.join(f"{k}={attrs[b].get(k,'')}" for k in vary) for b in bss}
    def ok(lab):
        c=collections.Counter(lab.values()); return len(c)>=2 and sum(1 for v in c.values() if v>=2)>=2 and len(c)<len(lab)
    if not vary or not ok(lab):
        method='name'
        src={b:(attrs[b].get('_sample_name') or first[b]['SampleName'] or first[b]['LibraryName']) for b in bss}
        lab={b:strip_rep(src[b]) for b in bss}
    c=collections.Counter(lab.values())
    out[p]=dict(n_bs=len(bss),n_runs=len(rs),species=rs[0]['ScientificName'],method=method,vary=vary,
        groups=dict(c),ok=ok(lab),perez_pos=any(r['Run'] in per for r in rs),
        layout=rs[0]['LibraryLayout'],biosample_run={b:first[b]['Run'] for b in bss},label=lab,
        title=attrs[bss[0]].get('_title',''))
json.dump(out,open('data/autogroups.json','w'),indent=1)
print(len(out),'cands; ok',sum(v['ok'] for v in out.values()),'; ok&perez_pos',sum(v['ok'] and v['perez_pos'] for v in out.values()))
