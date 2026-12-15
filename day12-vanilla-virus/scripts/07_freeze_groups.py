"""Write data/groups_frozen.tsv from manual review (decisions logged in DESIGN dict) before any scoring."""
import json, collections, re
g=json.load(open('data/autogroups.json'))
attrs=collections.defaultdict(dict)
for l in open('data/biosample_attrs.tsv').read().splitlines()[1:]:
    b,a,v=(l.split('\t')+['',''])[:3]; attrs[b][a]=v.strip()
# project: (stratum, design type, grouping rule: 'auto' | 'name' | attr name)
ACCEPT={
 'PRJNA732289':('P','treatment (MeJA x Sclerotium)','auto'),
 'PRJNA899374':('P','tissue x genotype','name'),
 'PRJNA343607':('P','symbiosis (mycorrhizal vs asymbiotic)','auto'),
 'PRJNA675957':('P','cultivar','auto'),
 'PRJNA762946':('P','time (symbiotic germination)','auto'),
 'PRJNA703321':('P','cultivar','cultivar'),
 'PRJNA975329':('P','genotype x stage','auto'),
 'PRJNA783745':('P','stage','auto'),
 'PRJNA1039539':('P','morph x tissue','auto'),
 'PRJNA764569':('P','tissue','name'),
 'PRJNA684752':('P','stage','auto'),
 'PRJNA668448':('P','stage','auto'),
 'PRJNA790719':('P','cultivar (leaf color mutant)','auto'),
 'PRJNA474994':('P','stage','auto'),
 'PRJNA486025':('N','tissue','auto'),
 'PRJNA1280520':('N','line (growth difference)','auto'),
 'PRJNA1231755':('N','time x fungal strain','auto'),
 'PRJNA864082':('N','stage','auto'),
 'PRJNA1192056':('N','tissue','auto'),
 'PRJNA1017809':('N','stage','auto'),
 'PRJNA551555':('N','root zone/stage','auto'),
 'PRJNA851113':('N','treatment (salicylic acid)','auto'),
}
REJECT={'PRJNA514425':'groups s1/s2 unnamed','PRJNA338366':'one BioSample per treatment cell','PRJNA853073':'groups P/PK/PL unnamed'}
def strip_rep(s): return re.sub(r'[\s_\-\.]*(rep)?\d{1,2}$','',s.strip(),flags=re.I)
with open('data/groups_frozen.tsv','w') as f:
    f.write('bioproject\tstratum\tdesign\tbiosample\trun\tgroup\n')
    for p,(s,d,rule) in ACCEPT.items():
        v=g[p]
        for b,r in v['biosample_run'].items():
            lab = v['label'][b] if rule=='auto' else strip_rep(attrs[b].get('_sample_name','')) if rule=='name' else attrs[b].get(rule,'')
            f.write(f"{p}\t{s}\t{d}\t{b}\t{r}\t{lab}\n")
open('data/rejected.tsv','w').write(''.join(f"{k}\t{v}\n" for k,v in REJECT.items()))
