"""Percent identity of DFR and ANS reads in the pilot's colored flowers (data already seen before the prereg).
Run: python3 -I 03_identity.py"""
import collections, os, statistics as st
W = os.path.expanduser('~/advent-work/probe-2026-12-21/white/')
hits = {}
for l in open(W + 'runs_pilot.tsv'):
    sp, grp, lab, run = l.rstrip('\n').split('\t')[:4]
    f = W + f'hits/{run}.tsv'
    if grp == 'white' or not os.path.exists(f):
        continue
    for h in open(f):
        q, s, pid, ln, *_ = h.split('\t')
        k = s.split('|')[0]
        if k in ('DFR', 'ANS', 'D_CCR', 'D_FLS', 'D_ANR'):
            hits.setdefault(sp, collections.defaultdict(list))[k].append(float(pid))
for sp, d in hits.items():
    print(f'{sp:14}', {k: f'n={len(v)} median {st.median(v):.0f} q10 {sorted(v)[len(v)//10]:.0f}' for k, v in sorted(d.items())})
