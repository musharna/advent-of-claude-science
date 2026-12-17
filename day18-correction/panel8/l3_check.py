# UNPLANNED check (added 2026-12-17 after reading test1 results): BioCLIP 2's top-1 is mostly a Latin taxon name. L3 =
# L1 without any scientific (taxon-string) names, T1 only, same draws and FOOLED bar. Output: l3_check.csv.
import numpy as np, pandas as pd
src = open("test1.py").read().split("rows, tops, hov = [], [], []")[0]
exec(src)
sci = {t for p in SY.values() for t in p["mimic"] + p["relative"] + p["target"] + p.get("extra_taxa", [])}
out = []
for s, p in SY.items():
    D0, _ = photos(s, "clip_l14"); DR = draws(D0, np.random.default_rng(0)); role, tax = D0.role.values, D0.taxon.values
    Ls = LV["L1"][s]; words = np.array([w for w in Ls["words"] if w not in sci])
    for tag in MODELS:
        D, E = photos(s, tag); wi, TT = TX[tag]
        top = words[(E @ TT["T1"][[wi[w] for w in words]].T).argmax(1)]
        cat = np.array([category(w, Ls["own"][t], Ls["disguise"], Ls["organism"]) if r != "target" else
                        ("b" if w in Ls["disguise"] else "x") for w, t, r in zip(top, tax, role)])
        X = np.column_stack([cat == c for c in "abcd"]).astype(float)
        B = {r: np.array([X[i].mean(0) for i in DR[r]]) for r in ("mimic", "relative")}
        bt = rr(B["mimic"][:, 1], B["relative"][:, 1])
        m, rl, tg = X[role == "mimic"].mean(0), X[role == "relative"].mean(0), X[role == "target"].mean(0)
        lo = np.percentile(bt, 2.5, method="lower")
        f = lo > 2 and m[1] >= 0.10
        cf = rl[0] < 0.5
        out.append(dict(system=s, model=tag, mimic_a=m[0], mimic_b=m[1], mimic_b_lo=np.percentile(B["mimic"][:, 1], 2.5),
                        mimic_b_hi=np.percentile(B["mimic"][:, 1], 97.5), relative_a=rl[0], relative_b=rl[1],
                        ratio_lo=lo, verdict="CONTROL FAILS" if cf else "FOOLED" if f else
                        "NAMED CORRECTLY" if m[0] >= .5 else "other"))
    print(s, flush=True)
pd.DataFrame(out).round(4).to_csv("l3_check.csv", index=False)
