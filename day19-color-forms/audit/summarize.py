"""Day 19 audit summary: gains over each color bar with plant-bootstrap CIs. Usage: summarize.py planted|null|real"""

import json
import sys

import numpy as np

MODE = sys.argv[1]
D = "/home/mjarnold/advent-work/audit-day19/out"
R1, R2 = (json.load(open(f"{D}/r{k}_{MODE}.json")) for k in (1, 2))


def rec(y, p, classes):
    r = [np.mean(p[y == k] == k) for k in classes if np.any(y == k)]
    return np.mean(r) if r else np.nan


def arr(r, classes):
    d = {k: np.array(v) for k, v in r["preds"].items()}
    d["A"], d["B"] = d["flower|svm10"], d[r["pick"]]
    return dict(
        sp=r["species"],
        classes=classes,
        y=np.array(r["y"]),
        plant=np.array(r["plant"]),
        p=d,
        guess=1 / len(r["train_classes"]),
        pick=r["pick"],
    )


def named(r):
    return [c for c in r["test_classes"] if c != "typical"]


SETS = {
    "round 1 named (9)": [arr(r, r["test_classes"]) for r in R1],
    "round 2 named (4)": [arr(r, named(r)) for r in R2 if len(named(r)) >= 2],
    "form vs typical (30)": [
        arr(r, r["test_classes"]) for r in R2 if "typical" in r["test_classes"]
    ],
}


def ba(u, m, i=None):
    i = np.arange(len(u["y"])) if i is None else i
    return rec(u["y"][i], u["p"][m][i], u["classes"])


def boots(us, seed=1, n=2000):
    rng, out = np.random.default_rng(seed), []
    mem = [{p: np.where(u["plant"] == p)[0] for p in np.unique(u["plant"])} for u in us]
    for _ in range(n):
        row = []
        for m in mem:
            ps = list(m)
            row.append(np.concatenate([m[ps[j]] for j in rng.choice(len(ps), len(ps))]))
        out.append(row)
    return out


out = {}
for name, us in SETS.items():
    B = boots(us)
    configs = [k for k in us[0]["p"] if "|" in k]
    best = max(configs, key=lambda k: np.mean([ba(u, k) for u in us]))
    for u in us:
        u["p"]["C"] = u["p"][best]
    print(f"\n== {name}: guess {np.mean([u['guess'] for u in us]):.2f}; bar C = {best}")
    for m in ("orchidclip", "bioclip2", "hist_global", "A", "B", "C"):
        print(f"   {m:12s} {np.mean([ba(u, m) for u in us]):.3f}")
    o = out[name] = dict(
        best=best,
        means={
            m: float(np.mean([ba(u, m) for u in us]))
            for m in ("orchidclip", "bioclip2", "hist_global", "A", "B", "C")
        },
    )
    for img in ("orchidclip", "bioclip2"):
        for bar in ("hist_global", "A", "B", "C"):
            d = np.array(
                [[ba(u, img, i) - ba(u, bar, i) for u, i in zip(us, b)] for b in B]
            )
            pt = np.array([ba(u, img) - ba(u, bar) for u in us])
            lo, hi = np.percentile(np.nanmean(d, 1), [2.5, 97.5])
            slo, shi = (
                np.nanpercentile(d, 2.5, axis=0),
                np.nanpercentile(d, 97.5, axis=0),
            )
            o[f"{img}-{bar}"] = dict(
                gain=float(pt.mean()),
                ci=[float(lo), float(hi)],
                win=int((pt > 1e-9).sum()),
                tie=int((abs(pt) <= 1e-9).sum()),
                ge10=int((pt >= 0.1 - 1e-9).sum()),
                own_ci_above0=int((slo > 0).sum()),
                own_ci_below0=int((shi < 0).sum()),
                n=len(us),
                species={u["sp"]: [float(ba(u, img)), float(ba(u, bar))] for u in us},
            )
            print(
                f"   {img:10s} - {bar:11s} {pt.mean():+.3f} [{lo:+.3f}, {hi:+.3f}]  wins {(pt > 1e-9).sum()} ties {(abs(pt) <= 1e-9).sum()} of {len(us)}; >=10 pts {(pt >= 0.1 - 1e-9).sum()}; own CI > 0: {(slo > 0).sum()}"
            )
if MODE == "real":
    a, b = out["round 1 named (9)"], out["form vs typical (30)"]
    print("\n== 39 species (round 1 + form vs typical), OrchidCLIP vs each bar")
    for bar in ("hist_global", "A", "B", "C"):
        k = f"orchidclip-{bar}"
        print(
            f"   {bar:11s} wins {a[k]['win'] + b[k]['win']} ties {a[k]['tie'] + b[k]['tie']}; >=10 pts {a[k]['ge10'] + b[k]['ge10']}; own CI > 0 {a[k]['own_ci_above0'] + b[k]['own_ci_above0']}; own CI < 0 {a[k]['own_ci_below0'] + b[k]['own_ci_below0']}"
        )
    print("\n== verdicts (PLAN.md)")
    for name, o in out.items():
        s, x, y = (o[f"orchidclip-{q}"] for q in ("hist_global", "A", "B"))
        pos = [z["ci"][0] > 0 for z in (x, y)]
        half = all(z["gain"] >= s["gain"] / 2 for z in (x, y))
        print(
            f"   {name}: {'HOLDS' if all(pos) and half else 'WEAKER' if any(pos) else 'FAILS'} (shipped {s['gain']:+.3f}, A {x['gain']:+.3f}, B {y['gain']:+.3f})"
        )
    print("\nspecies                         clip  hist  A     B     C")
    for name, us in SETS.items():
        print(name)
        for u in us:
            print(
                f"   {u['sp']:28s} "
                + " ".join(
                    f"{ba(u, m):.2f} "
                    for m in ("orchidclip", "hist_global", "A", "B", "C")
                )
                + f" n={len(u['y'])} pick {u['pick']}"
            )
json.dump(out, open(f"{D}/summary_{MODE}.json", "w"), indent=1)
