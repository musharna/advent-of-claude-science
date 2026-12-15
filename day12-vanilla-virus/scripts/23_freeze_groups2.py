"""Test 2: curate remaining eligible projects (BioSample attributes only; no virus data viewed) -> data/groups_frozen2.tsv (new projects only)."""
import json, collections, re
g=json.load(open('data/autogroups.json'))
attrs=collections.defaultdict(dict)
for l in open('data/biosample_attrs.tsv').read().splitlines()[1:]:
    b,a,v=(l.split('\t')+['',''])[:3]; attrs[b][a]=v.strip()
A='auto'; N='name'
ACCEPT={ # project: (design, rule)
 'PRJNA783677':('stage (flower bud)',A),'PRJNA680456':('tissue',A),'PRJNA431671':('stage',A),
 'PRJNA771426':('sepal color morph (codes R/P/W/YG)',N),'PRJNA955177':('photoperiod x time',A),'PRJNA685926':('cultivar',A),
 'PRJNA464197':('flower color',A),'PRJNA776418':('age',A),'PRJNA550294':('stage (days after pollination)',A),
 'PRJNA715099':('tissue x time after treatment',A),'PRJNA670210':('mycorrhizal vs not',A),'PRJNA737079':('tissue',A),
 'PRJNA952313':('line x time',A),
 'PRJNA1269745':('cultivar',A),'PRJNA805043':('stage',A),'PRJNA532798':('tissue/stage',A),'PRJNA1502789':('UV-B treatment',A),
 'PRJNA1537275':('nitrogen form',A),'PRJNA1164652':('pollinated vs not',A),'PRJNA880415':('tissue',A),'PRJNA943365':('line x age',A),
 'PRJNA1228257':('fungal inoculation (AMF, Fusarium)',A),'PRJNA776680':('age',A),'PRJNA554104':('Fusarium x time',A),
 'PRJNA668552':('cultivar',A),'PRJNA841044':('tissue',A),'PRJNA1091187':('color',A),'PRJNA1559860':('tissue',A),
 'PRJNA1307821':('tissue x cold',A),'PRJNA1218826':('time (seed days)',A),'PRJNA1004067':('tissue x line',A),
 'PRJNA1454189':('treatment',A),'PRJNA1266615':('stage',A),'PRJNA1126431':('cultivar (codes)',N),'PRJNA825667':('age x form',A),
 'PRJNA1014709':('leaf color',A),'PRJNA1172094':('treatment',A),'PRJNA1417457':('treatment x stage',A),'PRJNA1242420':('treatment',A),
 'PRJNA1553371':('mutant vs WT',A),'PRJNA746740':('heat',A),'PRJNA594793':('mutant vs parent',A),'PRJNA1502433':('irradiated vs WT',A),
 'PRJNA1311640':('light intensity',A),'PRJNA757191':('petal color',A),'PRJNA1215031':('pseudobulb size class',N),
 'PRJNA1207207':('treatment x time',A),'PRJNA1210824':('treatment time',A),'PRJNA1416868':('leaf sector x cultivar',N),
 'PRJNA1205347':('heat',  'treatment'),'PRJNA1065130':('symbiosis stage',A),'PRJNA806377':('species x age x tissue',A),
 'PRJNA1027883':('tissue',A),'PRJNA1191381':('stage',A),'PRJNA1129577':('tissue x stage',A),'PRJNA1216970':('age x tissue',A),
 'PRJNA680948':('freezing',A),'PRJNA1103245':('ploidy x time',A),'PRJNA1535829':('population x cold',A),'PRJNA1124018':('stage',A),
 'PRJNA955407':('cadmium',A),'PRJNA1199150':('temperature',A),'PRJNA1331930':('hypoxia',A),'PRJNA1276718':('stage',A),
 'PRJNA1016469':('treatment x time (Sclerotium)',A),'PRJNA974693':('cultivar x tissue x time',A),'PRJNA1364299':('tissue',A),
 'PRJNA1236945':('cultivar',A),'PRJNA1399969':('symbiosis/environment',A),'PRJNA1266617':('time',A),'PRJNA449178':('tissue',A),
 'PRJNA513345':('MeJA',A),'PRJNA1330263':('cadmium x treatment',A),'PRJNA1275612':('tissue',A),'PRJNA1474331':('overexpression',A),
 'PRJNA918555':('stage x tissue',A),'PRJNA390683':('stage x tissue',A),'PRJNA1506404':('overexpression',A),'PRJNA1042877':('tissue',A),
 'PRJNA476016':('tissue',A),'PRJNA816308':('time',A),'PRJNA1432760':('nitrogen form',A),'PRJNA732250':('elicitor',A),
 'PRJNA655709':('mycorrhizal vs not',A),'PRJNA279934':('germination type',A),'PRJNA1280953':('tissue/stage',A),
 'PRJNA1121962':('harvest time (codes; collection dates differ)',N),'PRJNA1241887':('line x time',A),'PRJNA1262384':('tissue x treatment',A),
 'PRJNA1366085':('fungal disease stage x genotype',A),'PRJNA1143090':('tissue',A),'PRJNA763165':('treatment x stage',A),
 'PRJNA1218429':('age',A),'PRJNA1483311':('drought x pretreatment',A),'PRJNA314400':('cold',A),'PRJNA943073':('tissue x unnamed factor',N),
}
REJECT={'PRJNA976822':'groups D/H unnamed','PRJNA1098468':'groups AG/SG unnamed','PRJNA1363688':'groups C/CK/CN/N unnamed beyond CK',
 'PRJNA1044247':'groups A-F unnamed','PRJNA1491142':'groups DH/DM/DO x L/S unnamed','PRJNA641542':'groups BS/MBS unnamed',
 'PRJNA1126852':'groups T1-T4 unnamed','PRJDB45128':'groups are accession ids','PRJNA1211490':'groups blank/not collected',
 'PRJDB10992':'groups are accession ids','PRJNA835684':'one group blank','PRJNA1186809':'groups are library-prep methods',
 'PRJNA1249630':'groups are individual tubers, not a contrast'}
def strip_rep(s): return re.sub(r'[\s_\-\.]*(rep)?\d{1,2}$','',s.strip(),flags=re.I)
old=set(l.split('\t')[0] for l in open('data/groups_frozen.tsv').read().splitlines()[1:])|set(l.split('\t')[0] for l in open('data/rejected.tsv').read().splitlines())
todo=[p for s in 'PN' for p in open(f'data/order_{s}.txt').read().split() if p not in old]
assert set(todo)==set(ACCEPT)|set(REJECT) and not set(ACCEPT)&set(REJECT), (set(todo)^(set(ACCEPT)|set(REJECT)))
strat={p:s for s in 'PN' for p in open(f'data/order_{s}.txt').read().split()}
n=collections.Counter()
with open('data/groups_frozen2.tsv','w') as f:
    f.write('bioproject\tstratum\tdesign\tbiosample\trun\tgroup\n')
    for p in todo:
        if p not in ACCEPT: continue
        d,rule=ACCEPT[p]; v=g[p]; n[strat[p]]+=1
        for b,r in v['biosample_run'].items():
            lab = v['label'][b] if rule==A else strip_rep(attrs[b].get('_sample_name','')) if rule==N else attrs[b].get(rule,'')
            f.write(f"{p}\t{strat[p]}\t{d}\t{b}\t{r}\t{lab}\n")
open('data/rejected2.tsv','w').write(''.join(f"{k}\t{v}\n" for k,v in REJECT.items()))
print('accepted',dict(n),'rejected',len(REJECT))
