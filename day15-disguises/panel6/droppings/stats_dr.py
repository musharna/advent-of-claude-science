# Dropping systems with verified targets (PREREG.md section 2). Verified = both label passes "yes". Per model and system:
# panel3 design recomputed (positive control vs panel3 screen.csv) and verified-target design; gate/fooled as panel3.
# Rounds: pass1/pass2 (planned), pass1b/pass2b (unplanned round 2). Output: labels.csv, screen_dr.csv.
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel6")
from boot6 import draw, lo_ratio
R6, P3 = "/home/mjarnold/advent-work/mimics/panel6", "/home/mjarnold/advent-work/mimics/panel3"
TRUTH = {"dropping_caterpillar": "caterpillar", "dropping_moth": "moth", "dropping_spider": "spider"}
A = pd.read_csv(f"{R6}/all.csv", dtype={"obs": str})
LL = []
for rnd, (a, b) in ((1, ("pass1", "pass2")), (2, ("pass1b", "pass2b"))):
    L = []
    for k, d in ((1, a), (2, b)):
        ix = pd.read_csv(f"{R6}/droppings/{d}/index.csv", dtype={"obs": str}); lab = pd.read_csv(f"{R6}/droppings/{d}/labels.csv")
        L.append(ix.merge(lab, on="num", validate="1:1")[["obs", "label"]].rename(columns={"label": f"pass{k}"}))
    LL.append(L[0].merge(L[1], on="obs", validate="1:1").assign(round=rnd))
L = pd.concat(LL, ignore_index=True); L["verified"] = (L.pass1 == "yes") & (L.pass2 == "yes")
L.to_csv(f"{R6}/droppings/labels.csv", index=False)
src = A[A.role == "target"].drop_duplicates("obs").set_index("obs").source
for rnd, g in L.groupby("round"):
    print(f"round {rnd}: candidates", len(g), "| agreement", round((g.pass1 == g.pass2).mean(), 3), "| verified", g.verified.sum(),
          "| panel3 targets verified", g[g.obs.map(src) == "panel3"].verified.sum(), "of", (g.obs.map(src) == "panel3").sum())
    print(pd.crosstab(g.pass1, g.pass2))
VER = {"verified_round1": set(L.obs[L.verified & (L["round"] == 1)]), "verified_round1+2 (unplanned)": set(L.obs[L.verified])}
s3 = pd.read_csv(f"{P3}/screen.csv").set_index(["model", "system"])
rows = []
for tag in ("clip_l14", "bioclip2"):
    E = np.load(f"{R6}/emb_{tag}.npz"); W = list(E["words"]); s = E["img"] @ E["txt"].T; A["sw"] = s[:, W.index("bird droppings")]
    T = A.drop_duplicates("obs").query("role == 'target'").copy()  # each candidate once (panel3 targets differ by system already)
    for sysname, truth in TRUTH.items():
        tr = s[:, W.index(truth)]
        S = A.assign(c=A.sw > tr)
        mr = S[S.system == sysname]
        V = T.assign(c=T.sw > s[T.index, W.index(truth)])
        v_rej = V[V.obs.isin(set(L.obs[~L.verified]))]
        designs = [("panel3_recomputed", mr)] + [(k, pd.concat([mr[mr.role != "target"], V[V.obs.isin(v)].assign(role="target", system=sysname)])) for k, v in VER.items()]
        for design, D in designs:
            grp = {r: [h.c.values.astype(float)[:, None] for _, h in g.groupby("taxon")] for r, g in D.groupby("role")}
            B = np.array([[draw(grp[r])[0] for r in ("mimic", "relative", "target")] for _ in range(2000)])
            rate = D.groupby("role").c.mean()
            lo_t, lo_m = lo_ratio(B[:, 2], B[:, 1]), lo_ratio(B[:, 0], B[:, 1])
            rows.append(dict(model=tag, system=sysname, design=design, mimic=rate["mimic"], relative=rate["relative"], target=rate["target"],
                             n_target=(D.role == "target").sum(), gate=lo_t > 2, lo_target_ratio=lo_t, fooled=lo_m > 2, lo_mimic_ratio=lo_m,
                             scored=lo_t > 2, rejected_rate=v_rej.c.mean()))
        o = s3.loc[(tag, sysname)]
        rows.append(dict(model=tag, system=sysname, design="panel3_screen.csv", mimic=o.mimic, relative=o.relative, target=o.target,
                         gate=o.gate, fooled=o.fooled, lo_mimic_ratio=o.lo_mimic_ratio, scored=o.gate))
R = pd.DataFrame(rows); R.round(3).to_csv(f"{R6}/droppings/screen_dr.csv", index=False); print(R.round(3).to_string(index=False))
