"""U2b amendment A (PREREG_U2b.md, "Amendment A"): same as analyze_U2b.py except the plant-level control. Instead of
merging photographer groups that share a named plant (which chained 64% of photos into one group), each named plant
(quoted cultivar / "cultivo" series stem, within species) is kept only in the photographer group holding most of its
photos; its photos in other groups are dropped. Same for OrchidCLIP cosine >= 0.97 cross-group pairs (later photo dropped).
Groups = photographer groups (U2). Everything else is analyze_U2b.py verbatim.
Usage: python -s scripts/analyze_U2bA.py data/manifest_U2b.csv data/emb_U2b.npz results/results_U2bA.json"""

import os

_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze_U2b.py")
_s = open(_p).read()
_old = "G2, merges = plant_groups(COS)\n"
_new = '''_drop = np.zeros(n, bool)
_rows = collections.defaultdict(list)
for i, m in enumerate(man):
    if base[i]:
        for key in ("cultivar", "stem"):
            for v in [x for x in m[key].split("|") if x]:
                _rows[(m["species"], key, v)].append(i)
merges = collections.Counter()
for k, rows_k in _rows.items():
    c = collections.Counter(G1[i] for i in rows_k)
    if len(c) > 1:
        keepg = max(c.items(), key=lambda t: (t[1], -t[0]))[0]
        for i in rows_k:
            if G1[i] != keepg and not _drop[i]:
                _drop[i] = True
                merges["dropped_" + k[1]] += 1
for s in ("purpurata", "intermedia"):
    ids = np.where(base & ~_drop & (sp == s))[0]
    S = Z[ids] @ Z[ids].T
    a, b = np.where(np.triu(S >= COS, 1))
    for x, y in zip(ids[a], ids[b]):
        if G1[x] != G1[y] and not _drop[x] and not _drop[y]:
            _drop[y] = True
            merges["dropped_cosine"] += 1
base = base & ~_drop
assert all(len({G1[i] for i in r if base[i]}) <= 1 for r in _rows.values()), "a named plant still spans 2 groups"
G2 = G1.copy()
merges = dict(merges)
'''
assert _s.count(_old) == 1, "analyze_U2b.py changed"
exec(compile(_s.replace(_old, _new), _p + " [amendment A]", "exec"))
