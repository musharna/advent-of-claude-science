# Test 3 (PREREG.md, descriptive): panel7 C_top1.csv (top-1 over 1,000 ImageNet names + panel7 words) per system x
# model x role: shares (a) own, (b) own disguise, (e) different disguised animal, (c) other animal, (d) other, CIs by
# taxa then photos (2000, rng 0 per system). Output: test3_shares.csv.
import numpy as np
import pandas as pd
from lists import P7
from open_clip.zero_shot_metadata import IMAGENET_CLASSNAMES as IN
from words7 import GROUP, LEVELS, PANELS, PLANT_SYSTEMS, SYN

C = pd.read_csv(f"{P7}/C_top1.csv")
C = C[C.role.isin(["mimic", "relative"])].reset_index(drop=True)
SPEC = {s: p for P in PANELS.values() for s, p in P.items()}
ORB = {"European garden spider", "barn spider", "yellow garden spider"}
NYM = {"red admiral butterfly", "ringlet butterfly", "monarch butterfly"}
IMNET_OK = {  # (system, group name) -> ImageNet classes inside that group
    ("dropping_spider", "orb weaver"): ORB,
    ("leaf_butterfly", "brush-footed butterfly"): NYM,
    ("eyespot_butterfly", "brush-footed butterfly"): NYM,
    ("bee_orchid", "orchid"): {"yellow lady's slipper"},
}
assert all(w in IN for v in IMNET_OK.values() for w in v)
IMNET_B = {
    s: {"bee"} for s in ("bee_hoverfly", "bee_robberfly", "bee_moth", "bee_orchid")
}
IMNET_B["ant_spider2"] = {"ant"}
IMNET_B["snake_caterpillar"] = set(IN[52:69])
IMNET_B["coral_seahorse"] = {"brain coral", "coral reef"}
IMNET_B["eyespot_moth"] = IMNET_B["eyespot_butterfly"] = {"great grey owl"}
assert all(w in IN for v in IMNET_B.values() for w in v)
DISG = {"stick insect"}
for s, p in SPEC.items():
    if s in PLANT_SYSTEMS:
        continue
    gm = {GROUP[s][t] for t in p["mimic"]}
    gr = {GROUP[s][t] for t in p["relative"]}
    DISG |= gm - gr
print("different-disguised-animal names:", sorted(DISG))


def cat(label, s, taxon, animal):
    p = SPEC[s]
    g = GROUP[s][taxon]
    own = {p["truth"], g, *LEVELS[s]} | IMNET_OK.get((s, g), set())
    if label in own:
        return "a"
    if label in set(SYN[p["word"]]) | IMNET_B.get(s, set()):
        return "b"
    if label in DISG:
        return "e"
    return "c" if animal else "d"


rows = []
for s in SPEC:
    G = C[C.system == s]
    taxon = G.unit.str.split(":", n=1).str[1].values
    role = G.role.values
    grp = {
        r: [
            np.where((role == r) & (taxon == t))[0]
            for t in sorted(set(taxon[role == r]))
        ]
        for r in ("mimic", "relative")
    }
    rng = np.random.default_rng(0)
    DR = {r: [] for r in grp}
    for _ in range(2000):
        for r, v in grp.items():
            pick = [v[i] for i in rng.integers(0, len(v), len(v))]
            DR[r].append(
                np.concatenate([x[rng.integers(0, len(x), len(x))] for x in pick])
            )
    for tag in ("clip_l14", "bioclip2"):
        k = np.array(
            [
                cat(l, s, t, c == "animal")
                for l, t, c in zip(G[f"top_{tag}"], taxon, G[f"cat_{tag}"])
            ]
        )
        X = np.column_stack([k == c for c in "abecd"]).astype(float)
        d = dict(system=s, panel=G.panel.iloc[0], model=tag)
        for r in grp:
            idx = np.where(role == r)[0]
            d[f"n_{r}"] = len(idx)
            pt = X[idx].mean(0)
            B = np.array([X[i].mean(0) for i in DR[r]])
            for j, c in enumerate("abecd"):
                d[f"{r}_{c}"] = pt[j]
                d[f"{r}_{c}_lo"], d[f"{r}_{c}_hi"] = np.percentile(B[:, j], [2.5, 97.5])
        rows.append(d)
S = pd.DataFrame(rows)
S.round(4).to_csv("test3_shares.csv", index=False)
pd.set_option("display.width", 250)
print(
    S[
        ["system", "model"]
        + [f"{r}_{c}" for r in ("mimic", "relative") for c in "abecd"]
    ]
    .round(2)
    .to_string(index=False)
)
