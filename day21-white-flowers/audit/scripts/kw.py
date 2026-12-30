"""Sentences mentioning DFR / ANS / LDOX in a text file. python3 -I kw.py file [max chars per sentence]"""
import re,sys
t=re.sub(r'\s+',' ',open(sys.argv[1],errors='replace').read()); m=int(sys.argv[2]) if len(sys.argv)>2 else 500
seen=set()
for s in re.split(r'(?<=[.!?])\s+(?=[A-Z(\[])',t):
    if re.search(r'DFR|ANS\b|ANS\d|LDOX|[Dd]ihydroflavonol|[Aa]nthocyanidin synthase|leucoanthocyanidin di',s) and s[:80] not in seen:
        seen.add(s[:80]); print('-',s[:m])
