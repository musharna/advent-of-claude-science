# seaweed_fish retest (PREREG.md section 1). Old rule: "seaweed" vs "fish"; new rule: "seaweed" beats fish, seahorse,
# pipefish, frogfish and sea dragon. Rates per role with 95% CI, gate, fooled and cause tests (a)-(c); positive control:
# panel3 rates recomputed from panel3's own embeddings. Output: rates_sw.csv, tests_sw.csv.
import sys
import numpy as np, pandas as pd
sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel6")
from boot6 import draw, lo_ratio
R6, P3 = "/home/mjarnold/advent-work/mimics/panel6", "/home/mjarnold/advent-work/mimics/panel3"
NAMES = ["fish", "seahorse", "pipefish", "frogfish", "sea dragon"]
ROLES = {"mimic": "mimic", "relative": "R1", "target": "target", "R2": "R2", "R0": "R0"}
A = pd.read_csv(f"{R6}/all.csv"); idx = np.where(A.system == "seaweed_fish")[0]; D = A.iloc[idx].copy(); D["role"] = D.role.map(ROLES)
p3 = pd.read_csv(f"{P3}/photos.csv"); s3 = pd.read_csv(f"{P3}/screen.csv").query("system == 'seaweed_fish'").set_index("model")
rates, tests = [], []
for tag in ("clip_l14", "bioclip2"):
    # positive control: panel3 embeddings, panel3 prompts (seaweed_fish is system 5 -> prompts 10, 11)
    E3 = np.load(f"{P3}/emb_{tag}.npz"); m3 = (p3.system == "seaweed_fish").values; e3 = E3["img"][m3]
    c3 = pd.Series((e3 @ E3["txt"][10]) > (e3 @ E3["txt"][11]), index=p3[m3].index).groupby(p3[m3].role).mean()
    print(tag, "control panel3 emb:", c3.round(3).to_dict(), "| panel3 screen.csv:", s3.loc[tag, ["mimic", "relative", "target"]].to_dict())
    E = np.load(f"{R6}/emb_{tag}.npz"); W = list(E["words"]); e = E["img"][idx]; s = e @ E["txt"].T
    sw, sn = s[:, W.index("seaweed")], s[:, [W.index(w) for w in NAMES]]
    D["old"], D["new"] = sw > sn[:, 0], sw > sn.max(1)
    D["best_name"] = np.array(NAMES)[sn.argmax(1)]
    grp = {r: [h[["old", "new"]].values.astype(float) for _, h in g.groupby("taxon")] for r, g in D.groupby("role")}
    B = {r: np.array([draw(grp[r]) for _ in range(2000)]) for r in ROLES.values()}  # (2000, 2): old, new
    for r in ROLES.values():
        g = D[D.role == r]
        for k, rule in enumerate(("old", "new")):
            rates.append(dict(model=tag, role=r, rule=rule, n=len(g), rate=g[rule].mean(), lo=np.percentile(B[r][:, k], 2.5),
                              hi=np.percentile(B[r][:, k], 97.5), best_name_mode=g.best_name.mode()[0]))
    T = lambda name, num, den: dict(model=tag, test=name, point=num.mean() / max(den.mean(), 1e-9), lo=lo_ratio(num, den), passes=lo_ratio(num, den) > 2)
    t = [T("gate: target/R1", B["target"][:, 1], B["R1"][:, 1]), T("gate: target/R2", B["target"][:, 1], B["R2"][:, 1]),
         T("fooled: mimic/R1", B["mimic"][:, 1], B["R1"][:, 1]), T("fooled: mimic/R2", B["mimic"][:, 1], B["R2"][:, 1]),
         T("cause a: R1 old/new", B["R1"][:, 0], B["R1"][:, 1]), T("cause b: R2/R0", B["R2"][:, 1], B["R0"][:, 1]),
         T("cause c: R1/R2", B["R1"][:, 1], B["R2"][:, 1]),
         T("old-rule gate: target/R1", B["target"][:, 0], B["R1"][:, 0]), T("old-rule fooled: mimic/R1", B["mimic"][:, 0], B["R1"][:, 0])]
    gates = {x["test"]: x["passes"] for x in t}
    for x in t:  # fooled is scored only when the matching gate passes
        if x["test"].startswith("fooled"):
            x["scored"] = gates["gate: target/" + x["test"][-2:]]
    tests += t
    print(D.groupby(["role", "taxon"])[["old", "new"]].mean().round(2).assign(best=D.groupby(["role", "taxon"]).best_name.agg(lambda v: v.mode()[0])).to_string())
R, T = pd.DataFrame(rates), pd.DataFrame(tests)
R.round(3).to_csv(f"{R6}/seaweed/rates_sw.csv", index=False); T.round(3).to_csv(f"{R6}/seaweed/tests_sw.csv", index=False)
print(R.round(3).to_string(index=False)); print(T.round(3).to_string(index=False))
