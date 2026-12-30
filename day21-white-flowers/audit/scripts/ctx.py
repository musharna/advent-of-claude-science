"""Context around a regex. python3 -I ctx.py file regex before after [max hits]"""
import re,sys
t=re.sub(r'\s+',' ',open(sys.argv[1],errors='replace').read()); b,a=int(sys.argv[3]),int(sys.argv[4]); n=int(sys.argv[5]) if len(sys.argv)>5 else 6
last=-1
for m in re.finditer(sys.argv[2],t):
    if m.start()<last: continue
    print('>>',t[max(0,m.start()-b):m.end()+a]); last=m.end()+a; n-=1
    if n<=0: break
