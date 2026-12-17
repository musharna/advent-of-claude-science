"""Test 1: does the white-vs-normal gap survive a range-plausible label set and genus-level scoring?
Reuses 02_species_id.py data and bootstrap. Run with cwd = day09 repo (read-only); writes to argv[1]."""
import json, signal, sys
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(300)
A = "/home/mjarnold/advent-work/audit-2026-12-16/day09-white-names/"
SP5 = ["Sciurus carolinensis", "Turdus migratorius", "Buteo jamaicensis", "Passer domesticus", "Corvus brachyrhynchos"]
LS = json.load(open("data/labelset_d.json")); names = sorted(LS)
assert json.load(open("data/text_d_names.json")) == names
T = np.load("data/text_d.npy"); NI = {n: i for i, n in enumerate(names)}
L48 = json.load(open(A + "data/l48_counts.json"))
def load(mp, zp):
    Z = np.load(zp); ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
    man = [x for x in json.load(open(mp)) if x["photo_id"] in ix]
    return man, Z["emb"][[ix[x["photo_id"]] for x in man]]
man, E = load("../day07-white-coats/data/manifest.json", "../day07-white-coats/data/emb.npz")
mb, Eb = load("../day07-white-coats/data/manifest_b.json", "../day07-white-coats/data/emb_b.npz")
L = json.load(open("../day07-white-coats/data/labels_b.json"))
N = {s: E[[i for i, x in enumerate(man) if x["label"] == 0 and x["species"] == s]] for s in SP5}
W = {s: Eb[[i for i, x in enumerate(mb) if x["species"] == s and x["kind"] == "white" and L[str(x["photo_id"])] == "Y"]] for s in SP5}
genus = np.array([n.split()[0] for n in names])

def correct(X, s, mask, level="species"):
    sim = X @ T.T; sim[:, ~mask] = -9
    p = sim.argmax(1)
    return (genus[p] == s.split()[0]) if level == "genus" else (p == NI[s])

def gap(mask, level="species", seed=20261207, boot=2000):
    rng = np.random.default_rng(seed)
    cn = {s: correct(N[s], s, mask, level).astype(float) for s in SP5}
    cw = {s: correct(W[s], s, mask, level).astype(float) for s in SP5}
    g = np.mean([cn[s].mean() - cw[s].mean() for s in SP5])
    bs = [np.mean([rng.choice(cn[s], len(cn[s])).mean() - rng.choice(cw[s], len(cw[s])).mean() for s in SP5]) for _ in range(boot)]
    return dict(gap=round(float(g), 3), ci=[round(float(np.percentile(bs, q)), 3) for q in (2.5, 97.5)],
                normal={s.split()[1]: round(cn[s].mean(), 2) for s in SP5}, white={s.split()[1]: round(cw[s].mean(), 2) for s in SP5},
                n_labels=int(mask.sum()))
out = {}
full = np.ones(len(names), bool)
out["original"] = gap(full)                      # positive control: expect 0.124 [0.060, 0.187]
for k in (10, 200):
    out[f"l48_ge{k}"] = gap(np.array([L48.get(n, 0) >= k for n in names]))
out["genus_original"] = gap(full, "genus")
out["genus_l48_ge10"] = gap(np.array([L48.get(n, 0) >= 10 for n in names]), "genus")
# what do white hawks / sparrows get called under the l48>=10 set
from collections import Counter
m = np.array([L48.get(n, 0) >= 10 for n in names])
for s in ("Buteo jamaicensis", "Passer domesticus"):
    sim = W[s] @ T.T; sim[:, ~m] = -9
    out["called_" + s] = Counter(LS[names[j]]["common"] for j in sim.argmax(1) if names[j] != s).most_common(6)
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
