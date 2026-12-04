"""2D UMAP of the model's whole photo gallery (fused v8 + v9cw05 embeddings, up to 24 photos per species, all 1,6xx species)
for the day 2 explainer; the field photos (emb_all.npz rows) are placed with umap.transform. Writes data/global.json."""

import collections
import json
import signal
import sys
import time

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(1500)
from pathlib import Path

import numpy as np

ARCH = Path("/home/mjarnold/collect/covfix/arch_v9c_full")
norm = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True)
fuse = lambda a, b: norm(
    np.concatenate([norm(a.astype(np.float32)), norm(b.astype(np.float32))], 1)
)
t0 = time.time()
A = dict(np.load(ARCH / "index.npz"))
gal = np.where((A["kind"] == "gal") & (A["rank"] < 256))[0]
B = A["binomial"][gal]
by = collections.defaultdict(list)
for j, b in zip(gal.tolist(), B.tolist()):
    by[b].append(j)
assert "Cypripedium acaule" in by, "no C. acaule gallery rows"
rng = np.random.default_rng(0)
pick = sorted(
    j
    for b, L in by.items()
    for j in (rng.choice(L, min(24, len(L)), replace=False).tolist())
)
pos = {j: k for k, j in enumerate(pick)}
F = {
    t: np.zeros((len(pick), d), np.float16) for t, d in (("v8", 768), ("v9cw05", 1024))
}
seen = np.zeros(len(pick), bool)
for p in sorted(ARCH.glob("shard_*.npz")):
    z = np.load(p)
    idx = z["idx"]
    m = np.array([i in pos for i in idx.tolist()])
    if not m.any():
        continue
    rows = [pos[i] for i in idx[m].tolist()]
    for t in F:
        F[t][rows] = z[f"feat_{t}"][m]
    seen[rows] = True
assert seen.all(), f"{(~seen).sum()} rows without features"
X = fuse(F["v8"], F["v9cw05"])
sp = A["binomial"][pick]
print(
    f"{len(pick)} photos, {len(set(sp.tolist()))} species, load {time.time() - t0:.0f}s",
    flush=True,
)
import umap

U = umap.UMAP(n_neighbors=30, min_dist=0.25, metric="cosine", random_state=0, n_jobs=1)
Y = U.fit_transform(X)
print(f"umap {time.time() - t0:.0f}s", flush=True)
# field photos: their rows in emb_all.npz, placed into the same map
E = np.load("/home/mjarnold/collect/alba_2026-11/emb_all.npz")
EP = {p: i for i, p in enumerate(E["path"].tolist())}
M = json.load(open("map.json"))
need = [r["path"] for r in M["rows"]] + list(M["test"]) + [r["path"] for r in json.load(open("../axis_acaule.json"))]
need = [p for p in dict.fromkeys(need) if p in EP]
assert all(r["path"] in EP for r in M["rows"]), "map rows missing from emb_all"
FX = fuse(E["feat_v8"][[EP[p] for p in need]], E["feat_v9cw05"][[EP[p] for p in need]])
FY = U.transform(FX)
json.dump(
    {
        "x": Y[:, 0].round(4).tolist(),
        "y": Y[:, 1].round(4).tolist(),
        "species": sp.tolist(),
        "field": {
            p: [round(float(a), 4), round(float(b), 4)] for p, (a, b) in zip(need, FY)
        },
    },
    open("data/global.json", "w"),
)
ac = sp == "Cypripedium acaule"
print(
    "acaule gallery centroid",
    Y[ac].mean(0).round(2),
    "field photos centroid",
    FY.mean(0).round(2),
    "map spread",
    Y.std(0).round(2),
    f"total {time.time() - t0:.0f}s",
)
