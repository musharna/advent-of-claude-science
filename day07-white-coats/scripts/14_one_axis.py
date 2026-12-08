"""PREREG C: are white and black squirrel coats one embedding axis or two? Builds b (black) like w (white) on
observer half A, tests both on off-project squirrels labeled by eye. plantcad2 env, run from the pilot dir:
python -s scripts/14_one_axis.py -> results_c.json"""

import json
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(600)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from lib import auc, direction, observer_split


def load(man_path, npz_path):
    Z = np.load(npz_path)
    ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
    man = [x for x in json.load(open(man_path)) if x["photo_id"] in ix]
    return man, Z["emb"][[ix[x["photo_id"]] for x in man]]


man, E = load("data/manifest.json", "data/emb.npz")
pid = {x["photo_id"]: i for i, x in enumerate(man)}
mc, Ec = load("data/manifest_c.json", "data/emb_c.npz")
ctrl = [(i, pid[x["photo_id"]]) for i, x in enumerate(mc) if x["photo_id"] in pid]
cos_ctrl = min(float(Ec[i] @ E[j]) for i, j in ctrl)
assert len(ctrl) == 16 and cos_ctrl > 0.99, (
    f"re-embedding does not match the pilot: {cos_ctrl}"
)

# build sets: pilot squirrels (white + normal), project black squirrels; observer half A
bi = [i for i, x in enumerate(man) if x["group"] == "build"]
y = np.array([man[i]["label"] for i in bi])
Eb = E[bi]
A = observer_split(np.array([man[i]["user_id"] for i in bi]))
w = direction(Eb[A], y[A])
assert np.allclose(w, np.load("data/w.npy")), "w differs from the pilot's"
blk = [i for i, x in enumerate(mc) if x["photo_id"] not in pid]
Ek = Ec[blk]
Ak = observer_split(np.array([mc[i]["user_id"] for i in blk]))
nA = Eb[A & (y == 0)].mean(0)
unit = lambda v: v / np.linalg.norm(v)
b = unit(Ek[Ak].mean(0) - nA)
b_other = unit(Ek[~Ak].mean(0) - nA)
np.save("data/b.npy", b)

# test sets: off-project Y whites/blacks, pilot half-B normals
L = json.load(open("data/labels_b.json"))
mb, Eo = load("data/manifest_b.json", "data/emb_b.npz")
keep = [
    i
    for i, x in enumerate(mb)
    if L[str(x["photo_id"])] == "Y" and x["species"] == "Sciurus carolinensis"
]
kind = np.array([mb[i]["kind"] for i in keep])
W, K, N = Eo[keep][kind == "white"], Eo[keep][kind == "melanistic"], Eb[~A & (y == 0)]


def a(d, pos, neg):
    return auc(np.r_[pos @ d, neg @ d], np.r_[np.ones(len(pos)), np.zeros(len(neg))])


R = dict(
    n=dict(
        build_white=int((A & (y == 1)).sum()),
        build_black=int(Ak.sum()),
        build_normal=int((A & (y == 0)).sum()),
        test_white=len(W),
        test_black=len(K),
        test_normal=len(N),
    ),
    control_min_cos=cos_ctrl,
    cos_w_b=float(w @ b),
    cos_b_bother=float(b @ b_other),
    t1_w_white_vs_black=a(w, W, K),
    t2_b_black_vs_white=a(b, K, W),
    t3_b_white_vs_normal=a(b, W, N),
    t3_w_black_vs_normal=a(w, K, N),
    w_white_vs_normal=a(w, W, N),
    b_black_vs_normal=a(b, K, N),
)
t1, t2 = R["t1_w_white_vs_black"], R["t2_b_black_vs_white"]
if t1 <= 0.65 and t2 <= 0.65:
    v = "ONE AXIS"
elif t1 >= 0.80 and t2 >= 0.80:
    shared = R["t3_b_white_vs_normal"] >= 0.70 and R["t3_w_black_vs_normal"] >= 0.70
    v = "SEPARATE TRAITS" + (" with a shared part" if shared else "")
else:
    v = "MIXED"
R["verdict"] = v
json.dump(R, open("results_c.json", "w"), indent=1)
for k, val in R.items():
    print(k, round(val, 3) if isinstance(val, float) else val)
