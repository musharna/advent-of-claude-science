"""Audit of day07: positive control (reproduce results_b), then same-source control (N photos), observer dedupe, season."""
import json, signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(540)
D = "/home/mjarnold/advent-of-claude-science/day07-white-coats"
sys.path.insert(0, D + "/scripts")
import numpy as np
from lib import auc, direction, observer_split
J = lambda f: json.load(open(f"{D}/{f}"))
man = J("data/manifest.json"); Z = np.load(f"{D}/data/emb.npz"); M = J("data/mask_white.json")
ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
man = [x for x in man if x["photo_id"] in ix]
E = Z["emb"][[ix[x["photo_id"]] for x in man]]
sp = np.array([x["species"] for x in man]); y = np.array([x["label"] for x in man]); grp = np.array([x["group"] for x in man])
users = np.array([x["user_id"] for x in man]); mon = np.array([int((x.get("observed_on") or "0000-00")[5:7] or 0) for x in man])
mw = np.array([M[str(x["photo_id"])].get("mask_white", np.nan) for x in man])
bi = np.flatnonzero(grp == "build"); A = observer_split(users[bi]); w = direction(E[bi[A]], y[bi[A]])
assert np.allclose(w, np.load(f"{D}/data/w.npy"), atol=1e-6), "w differs from published w.npy"
s = E @ w
hb = np.zeros(len(man), bool); hb[bi[~A]] = True
norm = (y == 0) & ((grp == "transfer") | ((grp == "build") & hb))
mb = J("data/manifest_b.json"); Zb = np.load(f"{D}/data/emb_b.npz"); L = J("data/labels_b.json"); Mb = J("data/mask_white_b.json")
ixb = {int(p): i for i, p in enumerate(Zb["photo_id"])}
mb = [x for x in mb if x["photo_id"] in ixb]
sb = Zb["emb"][[ixb[x["photo_id"]] for x in mb]] @ w
spb = np.array([x["species"] for x in mb]); kind = np.array([x["kind"] for x in mb]); lab = np.array([L.get(str(x["photo_id"]), "?") for x in mb])
ub = np.array([x["user_id"] for x in mb]); monb = np.array([int((x.get("observed_on") or "0000-00")[5:7] or 0) for x in mb])
mwb = np.array([Mb[str(x["photo_id"])].get("mask_white", np.nan) for x in mb])
SPP = list(dict.fromkeys(spb[kind == "white"]))
pub = {r["species"]: r["auc_w"] for r in J("results_b.json")["per_species"]}
def pooled(get):  # pooled within-species centered AUC; get(t) -> (pos scores, neg scores)
    cs, cy = [], []
    for t in SPP:
        p, n = get(t); med = np.median(s[norm & (sp == t)])
        cs += list(p - med) + list(n - med); cy += [1] * len(p) + [0] * len(n)
    return auc(np.array(cs), np.array(cy))
print("== positive control")
for t in SPP:
    k = (spb == t) & (kind == "white") & (lab == "Y"); kn = norm & (sp == t)
    a = auc(np.r_[sb[k], s[kn]], np.r_[np.ones(k.sum()), np.zeros(kn.sum())])
    print(f"{t:24s} Y vs normal {a:.3f} (published {pub[t]:.3f})"); assert abs(a - pub[t]) < 1e-6
Y = lambda t: sb[(spb == t) & (kind == "white") & (lab == "Y")]
Nn = lambda t: sb[(spb == t) & (kind == "white") & (lab == "N")]
U = lambda t: sb[(spb == t) & (kind == "white") & (lab == "U")]
NR = lambda t: s[norm & (sp == t)]
print(f"pooled Y vs normal {pooled(lambda t: (Y(t), NR(t))):.3f} (published 0.905)")
print("\n== test 1: same-source control (text-flagged leucistic/albino, looks normal by eye = N)")
for t in SPP:
    print(f"{t:24s} nY {len(Y(t)):3d} nN {len(Nn(t)):3d} | N vs random normal {auc(np.r_[Nn(t), NR(t)], np.r_[np.ones(len(Nn(t))), np.zeros(len(NR(t)))]):.3f}"
          f" | Y vs N {auc(np.r_[Y(t), Nn(t)], np.r_[np.ones(len(Y(t))), np.zeros(len(Nn(t)))]):.3f}"
          f" | U vs random normal {auc(np.r_[U(t), NR(t)], np.r_[np.ones(len(U(t))), np.zeros(len(NR(t)))]):.3f}")
birds = [t for t in SPP if t != "Sciurus carolinensis"]
def pool_pairs(pos, neg, sps):
    cs, cy = [], []
    for t in sps:
        med = np.median(NR(t)); p, n = pos(t), neg(t); cs += list(p - med) + list(n - med); cy += [1] * len(p) + [0] * len(n)
    return auc(np.array(cs), np.array(cy)), len(cy)
for nm, pos, neg in [("N vs random normal", Nn, NR), ("Y vs N (same source)", Y, Nn), ("Y vs random normal", Y, NR)]:
    print(f"pooled 5 spp {nm:22s} {pool_pairs(pos, neg, SPP)[0]:.3f}   4 birds {pool_pairs(pos, neg, birds)[0]:.3f}")
# bootstrap CI for pooled Y vs N (birds + squirrel), stratified by species x label
rng = np.random.default_rng(1)
def boot(pos, neg, sps, n=1000):
    out = []
    for _ in range(n):
        cs, cy = [], []
        for t in sps:
            med = np.median(NR(t)); p, q = pos(t), neg(t)
            p = rng.choice(p, len(p)); q = rng.choice(q, len(q)); cs += list(p - med) + list(q - med); cy += [1] * len(p) + [0] * len(q)
        out.append(auc(np.array(cs), np.array(cy)))
    return np.percentile(out, [2.5, 97.5])
print("CI pooled Y vs N (5 spp)", boot(Y, Nn, SPP).round(3), " N vs random (5 spp)", boot(Nn, NR, SPP).round(3))
# mask-whiteness on N: are N photos actually pale by mask?
for t in SPP:
    kN = (spb == t) & (kind == "white") & (lab == "N"); kY = (spb == t) & (kind == "white") & (lab == "Y")
    print(f"  mask-white median {t:24s} N {np.nanmedian(mwb[kN]):.3f}  Y {np.nanmedian(mwb[kY]):.3f}  random normal {np.nanmedian(mw[norm & (sp == t)]):.3f}")
print("\n== test 2: one photo per observer (whites), observer-cluster bootstrap")
def dedup(t):
    k = np.flatnonzero((spb == t) & (kind == "white") & (lab == "Y")); seen, keep = set(), []
    for i in k:
        if ub[i] not in seen: seen.add(ub[i]); keep.append(i)
    return sb[keep]
for t in SPP: print(f"  {t:24s} Y {len(Y(t))} -> {len(dedup(t))} observers; AUC {auc(np.r_[dedup(t), NR(t)], np.r_[np.ones(len(dedup(t))), np.zeros(len(NR(t)))]):.3f}")
print(f"pooled dedup {pool_pairs(dedup, NR, SPP)[0]:.3f}")
print("\n== test 3: season (Dec-Mar snow months) within Y vs normal")
for name, mset in [("Apr-Nov", set(range(4, 12))), ("Dec-Mar", {12, 1, 2, 3})]:
    pos = lambda t: sb[(spb == t) & (kind == "white") & (lab == "Y") & np.isin(monb, list(mset))]
    neg = lambda t: s[norm & (sp == t) & np.isin(mon, list(mset))]
    print(f"  {name}: pooled {pool_pairs(pos, neg, SPP)[0]:.3f}  n={pool_pairs(pos, neg, SPP)[1]}")
