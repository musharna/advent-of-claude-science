"""Harness check for analyze_U2b.py on synthetic data (run before any real scoring). Features = strong per-plant offset
+ noise; purpurata 'lipcolor' has NO class signal (labels fixed per plant), 'petal' has a planted class signal,
'lippattern' is pure noise; intermedia axes as purpurata. Expect: lipcolor/lippattern not PASS, group-shuffle grouped
arm at chance, photo arm above chance (it memorizes plants); petal PASS; species planted split found.
Usage: python -s scripts/synth_U2b.py /tmp/u2b_synth"""

import csv
import os
import subprocess
import sys

import numpy as np

d = sys.argv[1]
os.makedirs(d, exist_ok=True)
rng = np.random.default_rng(3)
rows, X = [], []
plants, D = 160, 64
pc = rng.normal(0, 1, (plants, D)) * 2.0  # plant identity, strong
petal_dir = {k: rng.normal(0, 1, D) for k in ("flammea", "striata", "venosa")}
for p in range(plants):
    s = "purpurata" if p < 100 else "intermedia"
    owner = f"o{p // 2}"  # 2 plants per photographer
    col = ["carnea", "alba", "slate"][p % 3]
    pet = ["flammea", "striata", "venosa"][(p // 3) % 3]
    for k in range(rng.integers(4, 9)):
        f = pc[p] + rng.normal(0, 1, D) + 1.2 * petal_dir[pet] + (3 if s == "intermedia" else 0) * np.eye(D)[0]
        X.append(f)
        rows.append(dict(id=str(len(rows)), species=s, owner=owner, ownername="", license="0", title="t", url="u",
                         datetaken="", spsrc="title", cultivar="", stem="", query="",
                         lipcolor=col if s == "purpurata" else ["alba", "tipo", "coerulea"][p % 3],
                         petal=pet if s == "purpurata" else "",
                         lippattern=["anellata", "oculata", "mandaiana"][rng.integers(3)] if s == "purpurata" else "",
                         icolor=["alba", "tipo", "coerulea"][p % 3] if s == "intermedia" else "",
                         ipattern=["aquinii", "orlata", "marginata"][rng.integers(3)] if s == "intermedia" else "",
                         src_lipcolor="title", src_petal="title", src_lippattern="title", src_icolor="title",
                         src_ipattern="title", in_u2="1"))
X = np.array(X, np.float32)
n = len(rows)
with open(f"{d}/man.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    [w.writerow(r) for r in rows]
np.savez(f"{d}/emb.npz", id=np.array([r["id"] for r in rows]), ok=np.ones(n, bool), orchidclip=X,
         bioclip2=X + rng.normal(0, 2, X.shape).astype(np.float32), hist_global=rng.random((n, 192)).astype(np.float32),
         hist_grid=rng.random((n, 432)).astype(np.float32), dhash=rng.integers(0, 256, (n, 8)).astype(np.uint8))
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, "-s", f"{here}/analyze_U2b.py", f"{d}/man.csv", f"{d}/emb.npz", f"{d}/res.json"]))
