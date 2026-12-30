"""Effect of the 65% identity floor on true DFR/ANS/F3'H pieces and on their relatives (uses the audit's saved search).
Run from day21-white/fairness: python3 -I ../scripts/04_floor.py"""
import collections, csv
EC = {'1.14.14.82': 'F3pH', '1.1.1.219': 'DFR', '1.14.20.4': 'ANS', '1.14.11.19': 'ANS'}
kind = {}
for r in csv.DictReader(open('look/q.tsv'), delimiter='\t'):
    c = {EC[e.strip()] for e in r['EC number'].split(';') if e.strip() in EC}
    kind[r['Entry']] = c
near = collections.defaultdict(set)
for l in open('look/full.tsv'):
    q, s, p, n, b, ql = l.split('\t')
    if float(p) >= 90 and int(n) >= .5 * int(ql):
        near[q].add(s)
top = {}
for l in open('look/frag.tsv'):
    q, s, p, n, b, ql = l.split('\t')
    if s in near[q.split(':')[0]]:
        continue
    if q not in top or float(b) > top[q][1]:
        top[q] = (s.split('|')[0], float(b), float(p))
pieces = collections.Counter(l[1:].split(':')[0].strip() for l in open('look/frag.fa') if l[0] == '>')
for g in ('DFR', 'ANS', 'F3pH'):
    own = sum(n for a, n in pieces.items() if g in kind.get(a, ()))
    oth = sum(n for a, n in pieces.items() if g not in kind.get(a, ()))
    for floor in (0, 65):
        t = sum(v[0] == g and v[2] >= floor and g in kind.get(q.split(':')[0], ()) for q, v in top.items())
        w = sum(v[0] == g and v[2] >= floor and g not in kind.get(q.split(':')[0], ()) for q, v in top.items())
        print(f'{g:5} floor {floor:2}: true pieces kept {t}/{own} = {100*t/own:.0f}%; pieces of other proteins counted {w}/{oth}')
