"""Europe PMC query -> title, doi, abstract. python3 -I ab.py 'query' [n]"""
import sys,json,urllib.request,urllib.parse,re
q=urllib.parse.quote(sys.argv[1]); n=sys.argv[2] if len(sys.argv)>2 else '4'
j=json.loads(urllib.request.urlopen(urllib.request.Request(f'https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&pageSize={n}&query={q}',headers={'User-Agent':'research-script'}),timeout=40).read())
for r in j['resultList']['result']: print('*',r.get('title'),'|',r.get('authorString','')[:40],r.get('pubYear'),r.get('doi'),r.get('pmcid')); print('   ',re.sub('<[^>]+>','',r.get('abstractText','') or '')[:1500])
