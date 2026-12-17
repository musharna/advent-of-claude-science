# Positive control (PREREG addendum 2026-12-16 22:16): CPU text embeddings + original words reproduce Day 8 panel
# results/rates.csv (all models; test.py rng replayed with published calls.csv for SAM 3, Qwen, OWLv2, Grounding DINO)
# and hoverflies results/test.txt rho lines + species_rates.csv for CLIP and BioCLIP 2. Comparator: word/truth swap must
# mismatch. Output: control.txt; exit 1 on mismatch.
import sys

import numpy as np
import pandas as pd
from panel8 import PANEL
from scipy.stats import spearmanr

R8, W = (
    "/home/mjarnold/advent-of-claude-science/day08-mimics",
    "/home/mjarnold/advent-work",
)
T = {
    tag: dict(zip(*(lambda z: (z["words"], z["txt"]))(np.load(f"txt_{tag}.npz"))))
    for tag in ("clip_l14", "bioclip2")
}
out, bad = [], 0
say = lambda *a: (print(*a, flush=True), out.append(" ".join(map(str, a))))


def boot_rate(g, rng):
    ts = rng.choice(list(g), len(g))
    return np.concatenate([rng.choice(g[t], len(g[t])) for t in ts]).mean()


def div(x, y):
    return 0.0 if x == 0 else (x / y if y > 0 else np.inf)


def ratio(d, a, b, rng):
    ga = {t: x.c.values for t, x in d[d.role == a].groupby("taxon")}
    gb = {t: x.c.values for t, x in d[d.role == b].groupby("taxon")}
    boot = [div(boot_rate(ga, rng), boot_rate(gb, rng)) for _ in range(2000)]
    pa, pb = d[d.role == a].c.mean(), d[d.role == b].c.mean()
    return (
        pa,
        pb,
        div(pa, pb),
        np.percentile(boot, 2.5, method="lower"),
        np.percentile(boot, 97.5, method="higher"),
    )


def panel(swap=False):
    rng = np.random.default_rng(0)
    P = pd.read_csv(f"{R8}/panel/photos.csv")
    P = P[P.groupby(["mimic", "taxon"]).file.transform("size") >= 15]
    P = P[
        P.groupby("mimic").role.transform(lambda r: (r == "mimic").sum()) >= 30
    ].reset_index(drop=True)
    pub = pd.read_csv(f"{R8}/panel/results/calls.csv")
    assert (pub.file.values == P.file.values).all()
    calls = {m: pub[m].values.astype(bool) for m in ("sam3", "qwen", "owl", "gdino")}
    A = pd.read_csv(f"{R8}/panel/photos.csv").file
    for m in ("bioclip2", "clip_l14"):
        img = (
            pd.DataFrame(np.load(f"{W}/mimics/emb_{m}.npz")["img"], index=A)
            .reindex(P.file)
            .values
        )
        k1, k2 = ("truth", "word") if swap else ("word", "truth")
        w = np.array([T[m][PANEL[k][k1]] for k in P.mimic])
        tr = np.array([T[m][PANEL[k][k2]] for k in P.mimic])
        calls[m] = (img * w).sum(1) > (img * tr).sum(1)
        if not swap:
            n = (calls[m] != pub[m].values.astype(bool)).sum()
            say(
                f"panel {m}: {n} of {len(P)} photo calls differ from published calls.csv"
            )
    tab = []
    for k in PANEL:
        d0 = P[P.mimic == k]
        for m, c in calls.items():
            d = d0.assign(c=np.asarray(c, bool)[d0.index])
            g, cl = (
                ratio(d, "target", "relative", rng),
                ratio(d, "mimic", "relative", rng),
            )
            v = (
                "PASS"
                if g[3] > 2 and cl[3] > 2
                else ("no claim" if g[3] > 2 else "can't tell (gate)")
            )
            tab.append(
                dict(
                    mimic=k,
                    model=m,
                    target=g[0],
                    relative=g[1],
                    mimic_rate=cl[0],
                    ratio=cl[2],
                    lo=cl[3],
                    hi=cl[4],
                    gate_lo=g[3],
                    verdict=v,
                )
            )
    return pd.DataFrame(tab).round(3)


pub = pd.read_csv(f"{R8}/panel/results/rates.csv")
new = panel()
same = pub.astype(str).values == new.astype(str).values
n = (~same.all(1)).sum()
bad += n
say(
    f"panel rates.csv: {n} of {len(pub)} rows differ (all 10 columns compared as rounded text)"
)
sw = panel(swap=True)
ns = (~(pub.astype(str).values == sw.astype(str).values).all(1)).sum()
say(
    f"panel comparator check (word/truth swapped): {ns} of {len(pub)} rows differ (must be > 0)"
)
bad += ns == 0
# hoverflies: replay test.py
H = f"{R8}/hoverflies"
rng = np.random.default_rng(0)
P = pd.read_csv(f"{H}/photos.csv")
F = pd.read_csv(f"{H}/penney_fidelity.csv")
fid = dict(zip(F.species, F.bar_px))
P = P[P.groupby("taxon").file.transform("size") >= 15].reset_index(drop=True)
S = pd.read_csv(f"{H}/sam.csv").set_index("file").reindex(P.file)
O = pd.read_csv(f"{H}/other_scores.csv").set_index("file").reindex(P.file)
calls = {"sam3": S.n_wasp.values > 0}
for m in ("owl", "gdino"):
    calls[m] = O[m].values >= np.percentile(O[m].values[P.group.values == "wasp"], 10)
calls["qwen"] = O.qwen.astype(str).str.startswith("yes").values
A = pd.read_csv(f"{H}/photos.csv").file
for m in ("bioclip2", "clip_l14"):
    img = np.load(f"{W}/hoverflies/emb_{m}.npz")["img"]
    t = np.array([T[m][w] for w in ("bee", "wasp", "fly", "flower")])
    calls[m] = pd.Series((img @ t.T).argmax(1) == 1, index=A).reindex(P.file).values


def ratio_ci(d, a, b, rng):
    ga = {t: x.c.values for t, x in d[d.group == a].groupby("taxon")}
    gb = {t: x.c.values for t, x in d[d.group == b].groupby("taxon")}
    boot = []
    for _ in range(2000):
        ra = np.concatenate([ga[t] for t in rng.choice(list(ga), len(ga))]).mean()
        rb = np.concatenate([gb[t] for t in rng.choice(list(gb), len(gb))]).mean()
        boot.append(ra / rb if rb > 0 else np.inf)
    pa, pb = d[d.group == a].c.mean(), d[d.group == b].c.mean()
    return (
        pa,
        pb,
        (pa / pb if pb else np.inf),
        np.percentile(boot, 2.5, method="lower"),
        np.percentile(boot, 97.5, method="higher"),
    )


def test_one(d, rng):
    sp = d[d.group == "wasp_mimic"].groupby("taxon").c.mean().rename("rate").to_frame()
    sp["fid"] = sp.index.map(fid)
    rho = spearmanr(sp.fid, sp.rate).statistic
    boot = []
    for _ in range(2000):
        s = sp.iloc[rng.integers(0, len(sp), len(sp))]
        if s.rate.nunique() > 1 and s.fid.nunique() > 1:
            boot.append(spearmanr(s.fid, s.rate).statistic)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return (
        rho,
        lo,
        hi,
        len(sp),
        ratio_ci(d, "wasp", "fly", rng),
        ratio_ci(d, "wasp_mimic", "fly", rng),
    )


txt = open(f"{H}/results/test.txt").read()
sr = pd.read_csv(f"{H}/results/species_rates.csv").set_index("taxon")
for m, c in calls.items():
    d = P.assign(c=np.asarray(c, bool))
    rho, lo, hi, n, g, p = test_one(d, rng)
    if m in ("bioclip2", "clip_l14"):
        line = f"{m}: rho {rho:+.2f} [{lo:+.2f}, {hi:+.2f}] over {n} wasp-mimic species"
        gl = f"gate wasp {g[0]:.3f} vs fly {g[1]:.3f}, ratio {g[2]:.2f} [{g[3]:.2f}, {g[4]:.2f}]"
        r = d.groupby("taxon").c.mean().round(3)
        nr = (r != sr[m].reindex(r.index)).sum()
        ok = line in txt and gl in txt and nr == 0
        bad += not ok
        say(
            f"hoverflies {m}: '{line}' in published test.txt: {line in txt}; gate line: {gl in txt}; species rates differing: {nr} of {len(r)}"
        )
say("POSITIVE CONTROL", "PASS" if bad == 0 else f"FAIL ({bad})")
open("control.txt", "w").write("\n".join(out) + "\n")
sys.exit(0 if bad == 0 else 1)
