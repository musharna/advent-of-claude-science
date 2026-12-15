"""Test 3: per-run share of reads from called viruses (all families; RPM>=100 & breadth>=0.20), first-1M-spot counts."""
import csv, os, collections
G=list(csv.DictReader(open('data/groups_all.tsv'),delimiter='\t'))
sp={}
for r in csv.DictReader(open('data/runinfo_all.csv')): sp[r['Run']]=r['ScientificName']
rows=[]
for g in G:
    f=f"data/counts/{g['run']}.tsv"
    if not os.path.exists(f): continue
    called=[r for r in csv.DictReader(open(f),delimiter='\t') if float(r['rpm'])>=100 and float(r['breadth'])>=0.20]
    share=sum(float(r['rpm']) for r in called)/1e6
    top=max(called,key=lambda r:float(r['rpm']))['virus'] if called else ''
    rows.append((g['bioproject'],sp.get(g['run'],''),g['group'],g['run'],share,top,','.join(sorted({r['virus'] for r in called}))))
rows.sort(key=lambda r:-r[4])
with open('results/test3_share.tsv','w') as o:
    o.write('bioproject\tspecies\tgroup\trun\tvirus_share\ttop_virus\tcalled\n')
    for r in rows: o.write('\t'.join(map(str,r[:4]))+f'\t{r[4]:.4f}\t'+'\t'.join(r[5:])+'\n')
by=collections.defaultdict(list)
for r in rows: by[r[0]].append(r)
big={p:v for p,v in by.items() if max(x[4] for x in v)>=0.10}
print(f'runs {len(rows)}; runs >=10%: {sum(r[4]>=0.10 for r in rows)}; >=50%: {sum(r[4]>=0.50 for r in rows)}; >=1%: {sum(r[4]>=0.01 for r in rows)}; projects with >=1 run >=10%: {len(big)}')
for p,v in sorted(big.items(),key=lambda kv:-max(x[4] for x in kv[1])):
    sh=[x[4] for x in v]; print(f'{p}\t{v[0][1]}\tn={len(v)}\t>=10%: {sum(s>=0.1 for s in sh)}\trange {100*min(sh):.1f}-{100*max(sh):.1f}%\ttop {collections.Counter(x[5] for x in v if x[5]).most_common(2)}')
open('results/test3_big_projects.txt','w').write('\n'.join(big)+'\n')
