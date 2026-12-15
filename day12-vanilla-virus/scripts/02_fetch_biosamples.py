"""Fetch BioSample attributes for runs in candidate projects (6-36 runs, single species)."""
import csv, collections, time, sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET, signal
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
rows=[r for r in csv.DictReader(open('data/runinfo_all.csv')) if r.get('Run','')[:3] in ('SRR','ERR','DRR')]
bp=collections.defaultdict(list)
for r in rows: bp[r['BioProject']].append(r)
cand={p for p,rs in bp.items() if 6<=len(rs)<=36 and len({r['ScientificName'] for r in rs})==1}
bs=sorted({r['BioSample'] for r in rows if r['BioProject'] in cand})
print(len(cand),'projects',len(bs),'biosamples',file=sys.stderr)
out=open('data/biosample_attrs.tsv','w'); out.write('BioSample\tattr\tvalue\n')
for i in range(0,len(bs),150):
    data=urllib.parse.urlencode({'db':'biosample','id':','.join(bs[i:i+150]),'retmode':'xml'}).encode()
    for attempt in range(5):
        try:
            x=urllib.request.urlopen('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi',data,timeout=60).read(); break
        except Exception as e:
            print('retry',i,e,file=sys.stderr); time.sleep(3*(attempt+1))
    else: raise SystemExit(f'failed batch {i}')
    root=ET.fromstring(x)
    for b in root.findall('BioSample'):
        acc=b.get('accession')
        t=b.find('Description/Title'); out.write(f"{acc}\t_title\t{(t.text or '') if t is not None else ''}\n")
        for idn in b.findall('Ids/Id'):
            if idn.get('db_label')=='Sample name': out.write(f"{acc}\t_sample_name\t{idn.text}\n")
        for a in b.findall('Attributes/Attribute'):
            v=(a.text or '').replace('\t',' ').replace('\n',' ')
            out.write(f"{acc}\t{a.get('harmonized_name') or a.get('attribute_name')}\t{v}\n")
    time.sleep(0.5)
out.close()
