"""Question-audit checks for "one coerulea or many?" (2026-12-19). Exploratory, not preregistered.
Run: cwd = purpurata-forms/transfer; python question_audit_one_coerulea_checks.py > question_audit_checks.log"""

import collections
import csv
import itertools
import signal
import sys

import numpy as np
from scipy.stats import rankdata, spearmanr

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(280)

z = np.load("data/emb_transfer.npz")
F = np.load("/home/mjarnold/advent-work/audit-day20/science/fg_feats.npz")
M = list(csv.DictReader(open("data/manifest.csv")))
assert [r["id"] for r in M] == list(z["id"]) == list(F["te_id"])
E = z["orchidclip"]
SC = F["te"][
    :, 578:
]  # S cos h, S sin h, mean S, mean V, white, blue-violet, dark red-magenta, red-magenta
SCN = ["Scos", "Ssin", "S", "V", "white", "blueviolet", "dark_rm", "redmag"]
sp = np.array([r["species"] for r in M])
fm = np.array(["plain" if r["form"] == "tipo" else r["form"] for r in M])
ow = np.array([r["owner"] for r in M])


def auc(pos, neg):
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    r = rankdata(np.r_[pos, neg])
    return (r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def gmean(idx):  # photographer-balanced mean
    return np.mean([E[idx[ow[idx] == o]].mean(0) for o in np.unique(ow[idx])], 0)


def ix(s, f):
    return np.where((sp == s) & (fm == f))[0]


C = [s for s in sorted(set(sp)) if len(ix(s, "coerulea")) >= 30]
print("coerulea species (>=30 embedded):", len(C), C)
d = {}
for s in C:
    for f in ("coerulea", "alba", "semialba"):
        if len(ix(s, f)) >= 10 and len(np.unique(ow[ix(s, f)])) >= 3:
            v = gmean(ix(s, f)) - gmean(ix(s, "plain"))
            d[(s, f)] = v / np.linalg.norm(v)


def A(w, t, pos="coerulea", neg=("plain",), excl=None):
    p, n = ix(t, pos), np.where((sp == t) & np.isin(fm, neg))[0]
    if excl is not None:
        p, n = p[~np.isin(ow[p], excl)], n[~np.isin(ow[n], excl)]
    if len(p) < 5 or len(n) < 5:
        return np.nan
    return auc(E[p] @ w, E[n] @ w)


# 1. colour: what does coerulea change vs plain, per species (flower-pixel scalars, medians)
print("\n1. flower-pixel scalars, median per class; hue = atan2(Ssin,Scos) deg")
print(
    f"{'species':26s} cls   n  hue   S    V   white bluev redmag | AUC(coer vs plain) by -redmag, +bluev, -S"
)
hue = np.degrees(np.arctan2(SC[:, 1], SC[:, 0])) % 360
rows = []
for s in C:
    for f in ("plain", "coerulea", "semialba", "alba"):
        i = ix(s, f)
        if len(i) < 10:
            continue
        m = np.median(SC[i], 0)
        ex = ""
        if f == "coerulea":
            pl = ix(s, "plain")
            a_rm = auc(-SC[i, 7], -SC[pl, 7])
            a_bv = auc(SC[i, 5], SC[pl, 5])
            a_s = auc(-SC[i, 2], -SC[pl, 2])
            ex = f"| {a_rm:.2f} {a_bv:.2f} {a_s:.2f}"
            rows.append(
                (
                    s,
                    a_rm,
                    a_bv,
                    a_s,
                    np.median(SC[pl, 5]),
                    np.median(hue[pl]),
                    np.median(hue[i]),
                )
            )
        print(
            f"{s:26s} {f[:5]:5s} {len(i):3d} {np.median(hue[i]):4.0f} {m[2]:.2f} {m[3]:.2f} {m[4]:.2f} {m[5]:.2f}  {m[7]:.2f} {ex}"
        )
r = np.array([x[1:4] for x in rows])
print(
    "mean over",
    len(rows),
    "species: AUC -redmag %.3f, +blueviolet %.3f, -S %.3f" % tuple(r.mean(0)),
)
print(
    "species where blue-violet fraction AUC > .60:", sum(r[:, 1] > 0.6), "/", len(rows)
)

# 2. directions: is a coerulea direction closer to other species' coerulea than to their alba/semialba?
print("\n2. cosine between directions (mean over ordered pairs s!=t)")
cc = [d[(s, "coerulea")] @ d[(t, "coerulea")] for s, t in itertools.permutations(C, 2)]
ca = [
    d[(s, "coerulea")] @ d[(t, "alba")]
    for s, t in itertools.permutations(C, 2)
    if (t, "alba") in d
]
cs = [
    d[(s, "coerulea")] @ d[(t, "semialba")]
    for s, t in itertools.permutations(C, 2)
    if (t, "semialba") in d
]
aa = [
    d[(s, "alba")] @ d[(t, "alba")]
    for s, t in itertools.permutations(C, 2)
    if (s, "alba") in d and (t, "alba") in d
]
same = [d[(s, "coerulea")] @ d[(s, "alba")] for s in C if (s, "alba") in d]
print(
    f"coer-coer {np.mean(cc):.3f} (n={len(cc)}); coer-alba(other sp) {np.mean(ca):.3f} (n={len(ca)}); "
    f"coer-semialba(other sp) {np.mean(cs):.3f} (n={len(cs)}); alba-alba {np.mean(aa):.3f} (n={len(aa)}); "
    f"coer-alba same sp {np.mean(same):.3f} (n={len(same)})"
)

# 3. cross-transfer: A(s->t) coerulea vs plain, using coerulea dir vs alba dir vs semialba dir of source
print(
    "\n3. cross-species transfer, target = coerulea vs plain of t; mean A over ordered pairs"
)
out = collections.defaultdict(list)
for s, t in itertools.permutations(C, 2):
    for f in ("coerulea", "alba", "semialba"):
        if (s, f) in d:
            out[f].append(A(d[(s, f)], t))
    excl = np.unique(ow[sp == s])
    out["coerulea_exclsrcowners"].append(A(d[(s, "coerulea")], t, excl=excl))
    # fairer framings: coerulea vs light forms of the target
    out["fair_coer_vs_semialba+alba"].append(
        A(d[(s, "coerulea")], t, neg=("semialba", "alba"))
    )
    if (s, "alba") in d:
        out["alba_dir_on_coer_vs_semialba+alba"].append(
            A(d[(s, "alba")], t, neg=("semialba", "alba"))
        )
        out["alba_dir_on_coer_vs_plain__pairs_with_alba"].append(A(d[(s, "alba")], t))
        out["coer_dir_on_coer_vs_plain__pairs_with_alba"].append(
            A(d[(s, "coerulea")], t)
        )
        w = d[(s, "coerulea")] - (d[(s, "coerulea")] @ d[(s, "alba")]) * d[(s, "alba")]
        out["coer_perp_alba_on_coer_vs_plain"].append(A(w / np.linalg.norm(w), t))
        out["coer_perp_alba_on_coer_vs_light"].append(
            A(w / np.linalg.norm(w), t, neg=("semialba", "alba"))
        )
for k, v in out.items():
    v = np.array(v)
    print(
        f"{k:45s} mean {np.nanmean(v):.3f}  n_pairs {np.sum(~np.isnan(v))}  frac>.5 {np.nanmean(v > 0.5):.2f}"
    )
# scalar baselines on the fair contrast
fair_rm = [
    auc(
        -SC[ix(t, "coerulea"), 7],
        -SC[np.where((sp == t) & np.isin(fm, ("semialba", "alba")))[0], 7],
    )
    for t in C
]
fair_bv = [
    auc(
        SC[ix(t, "coerulea"), 5],
        SC[np.where((sp == t) & np.isin(fm, ("semialba", "alba")))[0], 5],
    )
    for t in C
]
print(
    f"scalar on coer vs semialba+alba: -redmag {np.nanmean(fair_rm):.3f}, +blueviolet {np.nanmean(fair_bv):.3f} "
    f"(species with light forms: {np.sum(~np.isnan(fair_rm))})"
)

# 4. photographer overlap among coerulea photos
print("\n4. photographer overlap")
co = np.isin(sp, C) & (fm == "coerulea")
nsp = collections.Counter()
for o in np.unique(ow[co]):
    nsp[o] = len(set(sp[co & (ow == o)]))
multi = np.array([nsp[o] >= 2 for o in ow[co]])
print(
    f"coerulea photos (18 sp): {co.sum()}, owners {len(nsp)}; photos by owners with coerulea in >=2 species: "
    f"{multi.sum()} ({multi.mean():.0%}); owners with >=2 sp: {sum(v >= 2 for v in nsp.values())}; max sp per owner {max(nsp.values())}"
)
top = sorted(nsp.items(), key=lambda x: -x[1])[:5]
for o, k in top:
    print(f"  owner {o}: coerulea in {k} species, {np.sum(co & (ow == o))} photos")
pl = np.isin(sp, C) & (fm == "plain")
nspp = collections.Counter({o: len(set(sp[pl & (ow == o)])) for o in np.unique(ow[pl])})
print(
    f"plain photos (18 sp): {pl.sum()}; by owners with plain in >=2 of the 18 sp: {np.mean([nspp[o] >= 2 for o in ow[pl]]):.0%}"
)
sh = []
for s, t in itertools.permutations(C, 2):
    i = ix(t, "coerulea")
    sh.append(np.mean(np.isin(ow[i], ow[ix(s, "coerulea")])))
print(
    f"mean share of target coerulea photos whose owner also posted coerulea in source: {np.mean(sh):.3f}; "
    f"pairs with share >.25: {np.sum(np.array(sh) > 0.25)}/{len(sh)}"
)

# 5. taxonomic tiers (genus + horticultural labiata group; NOT van den Berg 2014 ranks) vs confounds
print("\n5. tiers / confounds")
LAB = {
    "labiata",
    "trianae",
    "mossiae",
    "gaskelliana",
    "percivaliana",
    "warneri",
    "lueddemanniana",
    "warscewiczii",
}
gen = {
    s: (
        "Phal" if s.startswith("Phal") else "Laelia" if s.endswith("anceps") else "Catt"
    )
    for s in C
}
lab = {s: s.split()[1] in LAB for s in C}
tier = collections.defaultdict(list)
Acc = {}
for s, t in itertools.permutations(C, 2):
    a = A(d[(s, "coerulea")], t)
    Acc[(s, t)] = a
    k = (
        "labiata-labiata"
        if lab[s] and lab[t]
        else "Catt-Catt other"
        if gen[s] == gen[t] == "Catt"
        else "Phal-Phal"
        if gen[s] == gen[t] == "Phal"
        else "cross-genus"
    )
    tier[k].append(a)
for k, v in tier.items():
    print(f"  {k:18s} n_pairs {len(v):3d} mean A {np.mean(v):.3f}")
print(
    "  species per group:",
    collections.Counter(
        "Phal" if gen[s] == "Phal" else "labiata" if lab[s] else gen[s] for s in C
    ),
)
inc = {t: np.mean([Acc[(s, t)] for s in C if s != t]) for t in C}
outg = {s: np.mean([Acc[(s, t)] for t in C if t != s]) for s in C}
pbv = {x[0]: x[4] for x in rows}
ncoe = {s: len(ix(s, "coerulea")) for s in C}
nown = {s: len(np.unique(ow[ix(s, "coerulea")])) for s in C}
for nm, cov in (
    ("plain blue-violet frac", pbv),
    ("n coerulea photos", ncoe),
    ("n coerulea owners", nown),
):
    print(
        f"  spearman incoming-A vs {nm}: {spearmanr([inc[t] for t in C], [cov[t] for t in C])[0]:+.2f}; "
        f"outgoing-A vs it: {spearmanr([outg[t] for t in C], [cov[t] for t in C])[0]:+.2f}"
    )
for t in sorted(C, key=lambda t: inc[t]):
    print(
        f"  {t:26s} in {inc[t]:.3f} out {outg[t]:.3f} plain-bluev {pbv[t]:.2f} n {ncoe[t]} owners {nown[t]}"
    )

# 6. clonal duplication: near-duplicate (cos>.95) pairs within species, coerulea vs plain, per 100 photos
print("\n6. near-duplicates within species (cos > .95), pairs per photo")
for f in ("coerulea", "plain"):
    tot = n = 0
    for s in C:
        i = ix(s, f)
        G = E[i] @ E[i].T
        tot += (np.sum(G > 0.95) - len(i)) / 2
        n += len(i)
    print(f"  {f}: {tot:.0f} pairs over {n} photos")

# 7. is the tier gradient phenotype-type, not relatedness? pale-type coerulea = median flower-pixel white >= .40
print("\n7. phenotype type vs tier")
pale = {s: np.median(SC[ix(s, "coerulea"), 4]) >= 0.40 for s in C}
print("  pale-type:", sum(pale.values()), "hue-type:", [s for s in C if not pale[s]])
grp = collections.defaultdict(list)
for (s, t), a in Acc.items():
    k = ("pale->pale" if pale[s] and pale[t] else "hue->hue" if not pale[s] and not pale[t] else "mixed")
    grp[k].append(a)
    if pale[s] and pale[t]:
        grp["pale->pale, both labiata" if lab[s] and lab[t] else "pale->pale, not both labiata"].append(a)
for k, v in grp.items():
    print(f"  {k:30s} n_pairs {len(v):3d} mean A {np.mean(v):.3f}")


def contrast(members, pool):
    a = [Acc[(s, t)] for s, t in itertools.permutations(pool, 2) if members[s] and members[t]]
    b = [Acc[(s, t)] for s, t in itertools.permutations(pool, 2) if not (members[s] and members[t])]
    return np.mean(a) - np.mean(b)


rng = np.random.default_rng(0)
for nm, pool in (("all 18", C), ("pale-type only", [s for s in C if pale[s]])):
    obs = contrast(lab, pool)
    k = sum(lab[s] for s in pool)
    null = []
    for _ in range(5000):
        pick = set(rng.choice(pool, k, replace=False))
        null.append(contrast({s: s in pick for s in pool}, pool))
    print(f"  labiata-labiata minus other pairs, {nm} ({k} labiata of {len(pool)}): {obs:+.3f}, "
          f"species-permutation p = {np.mean(np.array(null) >= obs):.3f}")
