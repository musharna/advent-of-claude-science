"""POST-HOC (not pre-registered) plant-identity check. Re-scores the three axes with coarser groups: photographer groups
from analyze.py, further merged when (a) titles share a quoted cultivar name ('Pedreira'), or (b) two photos from
different groups have OrchidCLIP cosine >= T (likely the same plant or a re-crop). No shuffles; 3 repeats.
Usage: python -s scripts/posthoc_plant.py data/manifest.csv data/emb.npz results/posthoc_plant.json"""

import json
import re
import sys

import numpy as np

src = open("scripts/analyze.py").read()
exec(
    src[: re.search(r"^R = ", src, re.MULTILINE).start()]
)  # same loading, dedup, groups, classifier, scorer
base = grp.copy()
out = {}
cult = {}
assert sum(bool(m["title"]) for m in man) > 1000, "needs photo titles, which the public manifest leaves out"
for i, m in enumerate(man):
    for c in re.findall(r"['‘’\"“”]([^'‘’\"“”]{3,40})['‘’\"“”]", m["title"]):
        c = c.strip().lower()
        if c in cult:
            union(i, cult[c])
        else:
            cult[c] = i
E2 = FEATS["orchidclip"] / np.linalg.norm(FEATS["orchidclip"], axis=1, keepdims=True)
pur = np.array([m["species"] == "purpurata" for m in man]) & use
for T in (0.95, 0.90):
    S = E2[pur] @ E2[pur].T
    ids = np.where(pur)[0]
    a, b = np.where(np.triu(S >= T, 1))
    n = 0
    for x, y in zip(ids[a], ids[b]):
        if base[x] != base[y]:
            union(x, y)
            n += 1
    grp[:] = [find(i) for i in range(len(man))]
    res = {
        "threshold": T,
        "cross_group_pairs": n,
        "groups_purpurata": len(set(grp[pur])),
    }
    for ax in ("lipcolor", "petal", "lippattern"):
        idx, y, classes, _ = task(pur, [m[ax] for m in man])
        res[ax] = (
            score_axis(f"{ax}@{T}", idx, y, classes, perms=False)
            if len(classes) >= 2
            else {"untestable": True}
        )
    out[str(T)] = res
    print(
        T,
        "pairs",
        n,
        "groups",
        res["groups_purpurata"],
        {
            ax: (
                round(res[ax]["orchidclip"]["ba"], 3),
                [round(v, 3) for v in res[ax]["orchidclip"]["delta_ci"]],
            )
            for ax in ("lipcolor", "petal", "lippattern")
            if "orchidclip" in res[ax]
        },
        flush=True,
    )
json.dump(out, open(sys.argv[3], "w"), indent=1, default=str)
