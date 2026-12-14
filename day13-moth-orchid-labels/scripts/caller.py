# usage: caller.py table2.json counts.tsv[...]  ; counts.tsv = pos0  A C G T  (from pileup_counts.sh)
import json,sys,signal,itertools
signal.signal(signal.SIGALRM,lambda *_:(sys.stderr.write('walltime\n'),sys.exit(2)));signal.alarm(600)
t=json.load(open(sys.argv[1])); sites={int(k):v for k,v in t['sites'].items()}
full=[a for a in t['acc'] if not a.startswith('mk_')]
short=lambda a: t['names'][a].split('Phalaenopsis ')[-1].split(' chloroplast')[0].split(' voucher')[0].split(' isolate')[0].replace('hybrid cultivar cultivar ','cv ').replace('sp. cultivar ','cv ').replace('subsp. formosana','') .strip() if not a.startswith('mk_') else a
MIN=3
def call(path):
    cnt={}
    for l in open(path):
        p,a,c,g,tt=l.split(); cnt[int(p)]=dict(zip('ACGT',map(int,(a,c,g,tt))))
    res={}
    for s in t['acc']:
        n=0;dis=0.0
        for p,v in sites.items():
            if s in v and p in cnt:
                d=sum(cnt[p].values())
                if d>=MIN: n+=1; dis+=1-cnt[p][v[s]]/d
        res[s]=(dis/n if n else 1.0,n)
    rk=sorted(full,key=lambda s:res[s][0])
    b,s2=rk[0],rk[1]
    # mixture: partner t (any full plastome with >=20 covered differing sites vs best) with highest read support for its allele
    mixes=[]
    for t2 in full:
        if t2==b: continue
        num=den=0;nd=0
        for p,v in sites.items():
            if b in v and t2 in v and v[b]!=v[t2] and p in cnt:
                x=cnt[p][v[b]];y=cnt[p][v[t2]]
                if x+y>=MIN: num+=y;den+=x+y;nd+=1
        if nd>=50: mixes.append((num/den,nd,t2))
    mixes.sort(reverse=True); mf,nd,mp=mixes[0] if mixes else (None,0,b)
    # aphrodite vs amabilis markers
    pa=[0,0,0]
    for p,v in sites.items():
        if 'mk_amabilis' in v and 'NC_007499.1' in v and v['mk_amabilis']!=v['NC_007499.1'] and p in cnt:
            x=cnt[p][v['NC_007499.1']];y=cnt[p][v['mk_amabilis']]
            if x+y>=MIN: pa[0]+=1; pa[1]+=x; pa[2]+=y
    # plastid minor-allele sites (mixture signal): covered variable sites with minor allele >=10% and >=3 reads
    cov=[c for p,c in cnt.items() if p in sites and sum(c.values())>=10]
    het=sum(1 for c in cov if sorted(c.values())[-2]>=max(3,0.1*sum(c.values())))
    return dict(best=short(b),best_dis=round(res[b][0],4),best_n=res[b][1],second=short(s2),second_dis=round(res[s2][0],4),
        mix_partner=short(mp),mix_frac=round(mf,3) if mf is not None else None,mix_sites=nd,aph_vs_amab=pa,het_sites=f'{het}/{len(cov)}',
        markers={k:(round(v[0],3),v[1]) for k,v in res.items() if k.startswith('mk_') and v[1]>=20})
if __name__=='__main__':
    for path in sys.argv[2:]:
        print(path.split('/')[-1].replace('.counts.tsv',''),json.dumps(call(path)))
