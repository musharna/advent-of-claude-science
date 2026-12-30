"""Rows of an xlsx that match a regex (stdlib only). python3 -I xl.py file regex [max]"""
import sys,re,zipfile,html
z=zipfile.ZipFile(sys.argv[1]); ns=z.namelist(); n=int(sys.argv[3]) if len(sys.argv)>3 else 40
ss=[]
if 'xl/sharedStrings.xml' in ns:
    for si in z.read('xl/sharedStrings.xml').decode('utf8').split('<si')[1:]: ss.append(html.unescape(''.join(re.findall(r'<t[^>]*>([^<]*)</t>',si))))
for sh in sorted(x for x in ns if x.startswith('xl/worksheets/sheet')):
    k=0
    for i,r in enumerate(z.read(sh).decode('utf8').split('<row ')[1:]):
        cells=[]
        for c in r.split('<c ')[1:]:
            m=re.search(r'<v>([^<]*)</v>',c); t=re.search(r'<t[^>]*>([^<]*)</t>',c)
            v=m.group(1) if m else (t.group(1) if t else '')
            cells.append(ss[int(v)] if m and re.search(r'^[^>]*t="s"',c) else v)
        line=' | '.join(cells)
        if i<4 or re.search(sys.argv[2],line):
            k+=1
            if k>n: break
            print(sh.split('/')[-1],i,line[:420])
