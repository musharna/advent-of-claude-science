"""DOI -> PMCID (Europe PMC), full text XML -> txt. python3 -I pmc.py doi..."""
import sys,json,re,html,time,urllib.request,urllib.parse,os
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research-script'}),timeout=40).read().decode('utf8','replace')
for d in sys.argv[1:]:
    try:
        j=json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&query='+urllib.parse.quote(f'DOI:"{d}"')))
        r=j['resultList']['result']
        if not r: print(d,'NOT IN EPMC'); continue
        r=r[0]; pm=r.get('pmcid'); print(d,pm,r.get('isOpenAccess'),r['title'][:150])
        open(d.replace('/','_')+'.abs.txt','w').write(r['title']+'\n'+r.get('abstractText',''))
        if pm and not os.path.exists(pm+'.txt'):
            x=get(f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pm}/fullTextXML')
            open(pm+'.xml','w').write(x)
            x=re.sub(r'</(p|title|td|th|tr|caption|article-title)>','\n',x); x=html.unescape(re.sub(r'<[^>]+>','',x)); x=re.sub(r'\n\s*\n+','\n',x)
            open(pm+'.txt','w').write(x); print('   ',pm,len(x))
    except Exception as e: print(d,'ERR',repr(e))
    time.sleep(.5)
