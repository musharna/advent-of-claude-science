"""PREREG Q: a white reference per species. One extra reference per species (mean of its white photos, the test
photo's observer left out), shifted onto the text-score scale; scored on the 231 white photos and the 6,344
normal photos of PREREG I. Inputs as 06_adapter.py. Run from day09-white-names:
python -I scripts/08_white_reference.py -> results_q.json"""

import json
from collections import Counter

import numpy as np

src = open("scripts/06_adapter.py").read().split("TT = torch.tensor(T)")[0]
G = {"__name__": "prereg_q"}
exec(src, G)
SP5, ATYP, NORM, HARM, NI, T, LS, names, EMB_P = (
    G[k] for k in ("SP5", "ATYP", "NORM", "HARM", "NI", "T", "LS", "names", "EMB_P")
)
RNG = np.random.default_rng(20261211)
WH = {s: ATYP[("white", s)] for s in SP5}
NO = {s: NORM[("white", s)] for s in SP5}
TI = np.array([NI[s] for s in SP5])


def unit(v):
    return v / np.linalg.norm(v)


def refs(u, source):
    """R (5x768) and offsets (5) with observer u left out; source = WH or NO."""
    R, off = [], []
    for s in SP5:
        rows = [r for r in source[s] if r[1] != u]
        X = np.array([r[3] for r in rows])
        users = np.array([r[1] for r in rows])
        tot = X.sum(0)
        by_u = {v: X[users == v].sum(0) for v in set(users)}
        n_u = Counter(users)
        own = [unit((tot - by_u[v]) / (len(X) - n_u[v])) @ x for x, v in zip(X, users)]
        txt = [r[3] @ T[NI[s]] for r in NO[s] if r[1] != u]
        R.append(unit(tot / len(X)))
        off.append(np.mean(own) - np.mean(txt))
    return np.array(R), np.array(off)


CACHE = {}


def predict(x, u, source=WH, rotate=False, self_ref=None):
    key = (u, id(source))
    if key not in CACHE:
        CACHE[key] = refs(u, source)
    R, off = CACHE[key]
    z = x @ T.T
    r = R @ x - off
    if self_ref is not None:
        r[self_ref] = 1.0 - off[self_ref]
    tgt = np.roll(TI, 1) if rotate else TI
    j = int(np.argmax(r))
    return int(tgt[j]) if r[j] > z.max() else int(z.argmax())


def boot_gain(c0, c1, n=2000):
    g = float(np.mean([c1[s].mean() - c0[s].mean() for s in SP5]))
    d = np.zeros(n)
    for s in SP5:
        x = c1[s] - c0[s]
        d += x[RNG.integers(0, len(x), (n, len(x)))].mean(1)
    d /= len(SP5)
    return g, [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


def drop_ci(h0, h1, n=2000):
    d = h0 - h1
    b = d[RNG.integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), [
        float(np.percentile(b, 2.5)),
        float(np.percentile(b, 97.5)),
    ]


C0, C1, CS, CR, CN, fixed_from, broke_to = {}, {}, {}, {}, {}, Counter(), Counter()
PHOTOS = {}  # photo_id -> [species named before, after]
for i, s in enumerate(SP5):
    rows = WH[s]
    p0 = [int((r[3] @ T.T).argmax()) for r in rows]
    p1 = [predict(r[3], r[1]) for r in rows]
    C0[s] = np.array([p == NI[s] for p in p0], float)
    C1[s] = np.array([p == NI[s] for p in p1], float)
    CS[s] = np.array([predict(r[3], r[1], self_ref=i) == NI[s] for r in rows], float)
    CR[s] = np.array([predict(r[3], r[1], rotate=True) == NI[s] for r in rows], float)
    CN[s] = np.array([predict(r[3], r[1], source=NO) == NI[s] for r in rows], float)
    PHOTOS.update({r[0]: [names[a], names[b]] for r, a, b in zip(rows, p0, p1)})
    for a, b in zip(p0, p1):
        if a != NI[s] and b == NI[s]:
            fixed_from[LS[names[a]]["common"]] += 1
Xh = np.array([r[3] for r in HARM])
yh = np.array([NI[r[2]] for r in HARM])
h0 = ((Xh @ T.T).argmax(1) == yh).astype(float)
ph1 = [predict(r[3], r[1]) for r in HARM]
h1 = (np.array(ph1) == yh).astype(float)
for p, y, a in zip(ph1, yh, h0):
    if a == 1 and p != y:
        broke_to[LS[names[p]]["common"]] += 1

ctl = dict(
    self_ref=float(np.mean(np.concatenate([CS[s] for s in SP5]))),
    rotated=boot_gain(C0, CR, 500),
    normal_base=float(h0.mean()),
)
ok = (
    ctl["self_ref"] >= 0.95
    and ctl["rotated"][0] <= 0
    and abs(ctl["normal_base"] - 0.8088) <= 0.001
)
out = dict(
    controls=dict(**ctl, pass_=ok),
    n=dict(white=sum(len(WH[s]) for s in SP5), normal=len(HARM)),
)
print(json.dumps(out), flush=True)
if ok:
    g, ci = boot_gain(C0, C1)
    dr, dci = drop_ci(h0, h1)
    out["main"] = dict(
        gain=g,
        ci=ci,
        verdict="FIXES"
        if g >= 0.10 and ci[0] > 0
        else "NO HELP"
        if ci[1] < 0.05
        else "UNCLEAR",
    )
    out["cost"] = dict(
        before=float(h0.mean()),
        after=float(h1.mean()),
        drop=dr,
        ci=dci,
        lost=int(((h0 == 1) & (h1 == 0)).sum()),
        gained=int(((h0 == 0) & (h1 == 1)).sum()),
        verdict="NO COST" if dci[1] < 0.01 else "COSTS" if dci[0] > 0 else "UNCLEAR",
        broke_to=broke_to.most_common(8),
    )
    out["by_species"] = {
        s: dict(
            n=len(WH[s]),
            before=C0[s].mean(),
            after=C1[s].mean(),
            normal_ref=CN[s].mean(),
        )
        for s in SP5
    }
    out["normal_photo_ref_gain"] = boot_gain(C0, CN, 500)
    out["fixed_from"] = fixed_from.most_common(10)
    out["photos"] = PHOTOS
    users = {
        x["photo_id"]: x["user_id"]
        for x in json.load(open(G["PILOT"] + "data/manifest.json"))
    }
    hp = 30989563
    out["day7_hawk"] = LS[names[predict(EMB_P[hp], users[hp])]]["common"]
    print(
        json.dumps(
            {
                k: out[k]
                for k in (
                    "main",
                    "cost",
                    "by_species",
                    "normal_photo_ref_gain",
                    "day7_hawk",
                )
            },
            indent=1,
            default=float,
        )
    )
json.dump(out, open("results_q.json", "w"), indent=1, default=float)
