"""Build virus panel: Pérez curated contigs (dedup) + RefSeq CymMV/ORSV; headers -> ACR|FAMILY|n."""
import re, sys
fam={}
for l in open('refs/perez/Table_virus.tsv').read().splitlines()[1:]:
    c=l.split('\t'); 
    for a in (c[4].strip(),c[5].strip()): 
        if a and c[0]: fam.setdefault(a,c[0].replace('Amalagaviridae','Amalgaviridae'))
seqs={}; order=[]
name=None
for l in open('refs/panel/perez_contigs.fasta'):
    l=l.strip()
    if l.startswith('>'): name=l[1:]; seqs.setdefault(name,[]); order.append(name)
    elif name: seqs[name].append(l.upper())
seen=set(); out=open('refs/panel/panel.fa','w'); n=0; missing=set()
def write(acr,f,s):
    global n; n+=1; out.write(f">{acr}|{f}|{n}\n{s}\n")
for h in order:
    s=''.join(seqs[h])
    if not s or s in seen: continue
    seen.add(s)
    acr=h.split('_')[1] if h.startswith('curated_') else h.split('_')[0]
    m=re.search(r'Family:([A-Za-z]+)',h) or re.search(r'\)_([A-Za-z]+)$',h)
    f=m.group(1) if m else 'unclassified'
    if f in ('unclassified','Tymo'): f=fam.get(acr, 'Tymoviridae' if f=='Tymo' else 'unclassified')
    if f=='unclassified': missing.add(acr)
    write(acr,f,s)
for fn,acr,f in (('NC_001812.fa','CymMV','Alphaflexiviridae'),('NC_001728.fa','ORSV','Virgaviridae')):
    s=''.join(x.strip() for x in open('refs/panel/'+fn) if not x.startswith('>'))
    write(acr,f,s)
print(n,'sequences; unresolved family acronyms:',sorted(missing),file=sys.stderr)
