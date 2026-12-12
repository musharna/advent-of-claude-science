"""U2b amendment B (POST-HOC, PREREG_U2b.md "Amendment B"): amendment A, but photographer groups are Flickr owners only.
Near-duplicate photos (dHash <= 6) are still collapsed to one photo, but no longer merge their owners: 160 cross-owner
dHash matches had chained 75 owners into one group. Named-plant and cosine >= 0.97 exclusion as in A.
Usage: python -s scripts/analyze_U2bB.py data/manifest_U2b.csv data/emb_U2b.npz results/results_U2bB.json"""

import os

_d = os.path.dirname(os.path.abspath(__file__))
_a = open(os.path.join(_d, "analyze_U2bA.py")).read()
_new = _a[_a.index("_new = '''") + 10: _a.index("'''\nassert")]  # amendment A's exclusion block, verbatim
_p = os.path.join(_d, "analyze_U2b.py")
_s = open(_p).read()
for old, new in (("G2, merges = plant_groups(COS)\n", _new), ("for a, b in dup_pairs:\n    uf1.union(a, b)\n", "")):
    assert _s.count(old) == 1, "analyze_U2b.py changed"
    _s = _s.replace(old, new)
exec(compile(_s, _p + " [amendment B]", "exec"))
