"""PMCID -> papers/<id>.txt from Europe PMC (retries). python3 -I pm.py PMC..."""
import sys,re,html,time,urllib.request
for pm in sys.argv[1:]:
    for a in range(3):
        try:
            x=urllib.request.urlopen(urllib.request.Request(f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pm}/fullTextXML',headers={'User-Agent':'research-script'}),timeout=30).read().decode()
            x=re.sub(r'</(p|title|td|th|tr|caption|article-title)>','\n',x); x=html.unescape(re.sub(r'<[^>]+>','',x)); open(f'./audit/papers/{pm}.txt','w').write(x); print(pm,len(x)); break
        except Exception as e: print(pm,repr(e)); time.sleep(3)
