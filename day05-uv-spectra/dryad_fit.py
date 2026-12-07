"""Held-out test on the Dryad sets (rules in dryad_plan.md): models and band chosen on the four old sets only.
Inputs: old sets (band_fit.load), raw/dryad/spectra_long.csv.gz. Output: stdout, out/dryad/{predictions,scores}.csv.
Usage: python dryad_fit.py"""
import contextlib, io, os, re
import numpy as np, pandas as pd
import band_fit, fred_fit, more_fit, spectra_fit
from band_fit import CANDS, feats, inner_r, model
from spectra_fit import r

rng = np.random.default_rng(20261206)
os.makedirs("out/dryad", exist_ok=True)
norm = lambda s: " ".join(re.sub(r"[_.]", " ", str(s)).lower().split()[:2])


def old_names():
    with contextlib.redirect_stdout(io.StringIO()):
        t, _, _ = spectra_fit.table()
        rec, _ = fred_fit.load()
    ishii = pd.read_excel("raw/extra/ishii2025/DataSheet.xlsx", sheet_name="Sheet S1").species
    ds = [sp for _, sp, _ in more_fit.dorin() + more_fit.shrestha()]
    return set(map(norm, list(t.species) + list(rec.genus + " " + rec.species) + list(ishii) + ds))


def new_data(old):
    d = pd.read_csv("raw/dryad/spectra_long.csv.gz", keep_default_na=False, low_memory=False)
    n0 = d.groupby("set").size()
    d = d[~(d.part + " " + d.extra).str.contains(r"leaf|foliage|stem|bract|background", case=False)]
    d = d[d.genus != ""]
    d["sp"] = (d.genus + " " + d.species).map(norm)
    d = d[~d.sp.isin(old)]
    d["family"] = more_fit.gbif_family(list(d.genus))
    d = d[d.family != ""].reset_index(drop=True)
    print(pd.DataFrame({"parsed": n0, "kept": d.groupby("set").size(),
                        "species": d.groupby("set").sp.nunique(), "families": d.groupby("set").family.nunique()}))
    w = d[[str(n) for n in range(300, 701)]].astype(float).values
    return d, w[:, 120:], w[:, :81].mean(1)


def main():
    old = band_fit.load()
    V, Y, F = (np.concatenate([s[i] for s in old.values()]) for i in range(3))
    print(f"old data: {len(Y)} spectra, {len(set(F))} families")
    inner = {c: inner_r(V, Y, F, c) for c in CANDS}
    best = max(inner, key=inner.get)
    print(f"band picked on old data: {best[0]} nm / FWHM {best[1]} (inner r {inner[best]:.3f})")
    d, v, y = new_data(old_names())
    fam = d.family.values
    cands = {"xyz": None, "band": best, "spectrum": "spectrum"}
    P = {k: model().fit(feats(V, c), Y).predict(feats(v, c)) for k, c in cands.items()}
    R = {k: r(p, y) for k, p in P.items()}
    fams = np.unique(fam); idx = {f: np.where(fam == f)[0] for f in fams}
    bs = {k: [] for k in ("spec_xyz", "band_xyz")}
    for _ in range(2000):
        i = np.concatenate([idx[f] for f in rng.choice(fams, len(fams))])
        rr = {k: r(P[k][i], y[i]) for k in P}
        bs["spec_xyz"].append(rr["spectrum"] - rr["xyz"]); bs["band_xyz"].append(rr["band"] - rr["xyz"])
    ci = {k: np.percentile(b, [2.5, 97.5]) for k, b in bs.items()}
    gap = (R["band"] - R["xyz"]) / (R["spectrum"] - R["xyz"])
    print(f"\nPOOLED new data: {len(y)} spectra, {len(fams)} families; r XYZ {R['xyz']:.3f}, +band {R['band']:.3f}, "
          f"spectrum {R['spectrum']:.3f}")
    print(f"1. spectrum - XYZ {R['spectrum'] - R['xyz']:+.3f} (95% {ci['spec_xyz'][0]:+.3f} to {ci['spec_xyz'][1]:+.3f}) "
          f"{'PASS' if ci['spec_xyz'][0] > 0 else 'FAIL'}")
    print(f"2. band - XYZ {R['band'] - R['xyz']:+.3f} (95% {ci['band_xyz'][0]:+.3f} to {ci['band_xyz'][1]:+.3f}) "
          f"{'PASS' if R['band'] > R['xyz'] else 'FAIL'}")
    print(f"3. gap closed {gap:.2f} {'PASS' if gap >= 0.5 else 'FAIL'}")
    rows = []
    print("\nper set (reported, not gated): old-trained r XYZ / +band / spectrum; within-set leave-family-out XYZ / spectrum")
    for s in d.set.unique():
        m = (d.set == s).values
        if m.sum() < 30:
            print(f"  {s}: {m.sum()} spectra, pooled only"); continue
        within = {k: band_fit.inner_r(v[m], y[m], fam[m], c) if len(set(fam[m])) >= 10 else np.nan
                  for k, c in (("xyz", None), ("spectrum", "spectrum"))}
        rr = {k: r(P[k][m], y[m]) for k in P}
        rows.append(dict(set=s, n=m.sum(), families=len(set(fam[m])), **rr, within_xyz=within["xyz"],
                         within_spectrum=within["spectrum"]))
        print(f"  {s:13s} n {m.sum():5d} fam {len(set(fam[m])):3d}: {rr['xyz']:.2f} / {rr['band']:.2f} / {rr['spectrum']:.2f}"
              f";  within {within['xyz']:.2f} / {within['spectrum']:.2f}")
    pd.DataFrame(rows).to_csv("out/dryad/scores.csv", index=False)
    out = d[["set", "record_id", "genus", "species", "family", "part"]].copy(); out["uv"] = y
    for k, p in P.items(): out[k] = p
    out.to_csv("out/dryad/predictions.csv", index=False)


if __name__ == "__main__":
    main()
