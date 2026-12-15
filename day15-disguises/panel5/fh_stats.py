# PREREG.md stats: two label passes -> agreed left/right photos; per model, wrong rate false-head vs relatives, gate
# (relatives wrong <= 25%) and fooled (difference 95% CI low > 10 points; taxa then photos resampled). Output fh.txt.
import numpy as np
import pandas as pd

I = pd.read_csv("label/index.csv")
L1, L2 = pd.read_csv("label/pass1.csv"), pd.read_csv("label/pass2.csv")
assert len(L1) == len(L2) == len(I) == 240
L = I.merge(L1.rename(columns={"label": "l1"}), on="idx").merge(L2.rename(columns={"label": "l2"}), on="idx")
both = L[L.l1.isin(["left", "right"]) & L.l2.isin(["left", "right"])]
agree = both[both.l1 == both.l2]
out = [f"labels: pass1 usable {L.l1.isin(['left', 'right']).sum()}, pass2 usable {L.l2.isin(['left', 'right']).sum()};"
       f" both usable {len(both)}, agree {len(agree)} ({len(agree) / max(len(both), 1):.0%})"]
out += [f"  scored photos: {r} {n}" for r, n in agree.role.value_counts().items()]
B = pd.read_csv("fh_b.csv").merge(agree[["file", "l1"]], on="file")
rng = np.random.default_rng(0)
for m in ("qwen_call", "sam_call", "clip_l14_call", "bioclip2_call"):
    d = B[B[m].isin(["left", "right"])].assign(wrong=lambda x: x[m] != x.l1)
    grp = {ro: [h.wrong.values for _, h in g.groupby("taxon")] for ro, g in d.groupby("role")}
    def boot(ro):
        v = grp[ro]; return np.concatenate([rng.choice(x, len(x)) for x in (v[i] for i in rng.integers(0, len(v), len(v)))]).mean()
    diff = np.array([boot("mimic") - boot("relative") for _ in range(2000)])
    wm, wr = d[d.role == "mimic"].wrong.mean(), d[d.role == "relative"].wrong.mean()
    lo, hi = np.percentile(diff, [2.5, 97.5])
    v = ("FOOLED" if lo > 0.10 else "not fooled") if wr <= 0.25 else "gate FAIL (relatives wrong > 25%)"
    per = d[d.role == "mimic"].groupby("taxon").wrong.mean().round(2).to_dict()
    out.append(f"{m:14s} wrong: false-head {wm:.2f} (n {(d.role == 'mimic').sum()}) vs relatives {wr:.2f} (n {(d.role == 'relative').sum()});"
               f" diff [{lo:+.2f}, {hi:+.2f}] -> {v} | per taxon {per}")
print("\n".join(out)); open("fh.txt", "w").write("\n".join(out) + "\n")
