"""One text file per BioProject: project text, every sample's attributes, runs, candidate papers.
In: matched_pairs_final.tsv (strict rows). Out: dossier/<project>.txt, dossier/<project>.runs.tsv
Run: python3 -I 01_dossier.py"""
import csv, json, os, re, sys, time, urllib.parse, urllib.request, collections
import xml.etree.ElementTree as ET
H = os.path.expanduser('~/advent-work/')
OUT = H + 'day21-white/dossier/'
EU = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'

def get(url):
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'research-script'})
            return urllib.request.urlopen(req, timeout=40).read().decode('utf8', 'replace')
        except Exception as e:
            err = e
            time.sleep(3 * (k + 1))
    raise RuntimeError(f'{url} failed: {err}')

def eu(tool, **k):
    time.sleep(0.6)
    return get(EU + tool + '.fcgi?' + urllib.parse.urlencode(k))

rows = [r for r in csv.DictReader(open(H + 'probe-2026-12-21/white/matched_pairs_final.tsv'), delimiter='\t') if r['status'] == 'strict']
projects = sorted({r['bioproject'] for r in rows})
F = 'run_accession,sample_accession,scientific_name,library_name,experiment_title,sample_title,library_layout,library_selection,read_count,base_count,fastq_ftp,fastq_bytes'
for p in projects:
    if os.path.exists(OUT + p + '.txt'):
        continue
    L = [f'# {p}']
    for r in rows:
        if r['bioproject'] == p:
            L.append(f"PILOT ROW: {r['species']} | white {r['white_run_ids']} | colored {r['colored_run_ids']} | note: {r['note']}")
    ids = json.loads(eu('esearch', db='bioproject', term=p + '[Project Accession]', retmode='json'))['esearchresult']['idlist']
    if ids:
        d = json.loads(eu('esummary', db='bioproject', id=ids[0], retmode='json'))['result'][ids[0]]
        L += ['PROJECT TITLE: ' + d.get('project_title', ''), 'PROJECT TEXT: ' + d.get('project_description', ''),
              'SUBMITTER: ' + str(d.get('submitter_organization', '')) + ' | registered ' + d.get('registration_date', '')]
        x = eu('efetch', db='bioproject', id=ids[0], retmode='xml')
        L.append('LINKED PAPERS: ' + ', '.join(re.findall(r'<Publication[^>]*id="([^"]+)"', x)))
    runs = get('https://www.ebi.ac.uk/ena/portal/api/filereport?' + urllib.parse.urlencode(
        dict(accession=p, result='read_run', fields=F, format='tsv')))
    open(OUT + p + '.runs.tsv', 'w').write(runs)
    R = list(csv.DictReader(runs.splitlines(), delimiter='\t'))
    by = collections.defaultdict(list)
    for r in R:
        by[r['sample_accession']].append(r)
    accs = [a for a in by if a]
    att = {}
    for i in range(0, len(accs), 100):
        s = json.loads(eu('esearch', db='biosample', term=' OR '.join(a + '[Accession]' for a in accs[i:i + 100]), retmode='json', retmax=200))['esearchresult']['idlist']
        if not s:
            continue
        root = ET.fromstring(eu('efetch', db='biosample', id=','.join(s), retmode='xml'))
        for b in root.iter('BioSample'):
            t = b.findtext('Description/Title') or ''
            c = ' '.join(''.join(q.itertext()) for q in b.findall('Description/Comment'))[:300]
            a = '; '.join(f"{q.get('attribute_name')}={q.text}" for q in b.iter('Attribute')
                          if q.text and q.text.lower() not in ('missing', 'not applicable', 'not collected'))
            att[b.get('accession')] = f'{t} || {a} || {c}'
    L.append(f'RUNS: {len(R)}  SAMPLES: {len(by)}')
    for a, rr in by.items():
        L.append(f"{a} | runs {','.join(r['run_accession'] for r in rr)} | {rr[0]['scientific_name']} | lib {rr[0]['library_name']} | "
                 f"exp {rr[0]['experiment_title'][:120]} | sample {rr[0]['sample_title']} | {rr[0]['library_layout']} {rr[0]['library_selection']} "
                 f"reads {rr[0]['read_count']} | ATTR {att.get(a, 'none found')}")
    e = json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode(
        dict(query=f'"{p}"', format='json', pageSize=8))))
    L.append(f"EUROPE PMC papers naming the accession: {e.get('hitCount')}")
    for q in e['resultList']['result']:
        L.append(f"  {q.get('pubYear')} | {q.get('title')} | doi {q.get('doi')} | {q.get('pmcid', 'no PMCID')} | open {q.get('isOpenAccess')}")
    time.sleep(0.5)
    open(OUT + p + '.txt', 'w').write('\n'.join(L) + '\n')
    print(p, len(R), 'runs', len(att), 'with attributes', e.get('hitCount'), 'papers', flush=True)
print('ALL DONE', len(projects))
