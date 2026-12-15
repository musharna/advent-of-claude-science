# Unplanned Qwen rerun stats: wrong rate on the agreed-label photos (same bars as fh_stats.py), call rate,
# and mirror consistency (call flips when the photo is mirrored). Output fh_qwen.txt.
import numpy as np
import pandas as pd

I = pd.read_csv("label/index.csv")
L1, L2 = pd.read_csv("label/pass1.csv"), pd.read_csv("label/pass2.csv")
L = I.merge(L1.rename(columns={"label": "l1"}), on="idx").merge(L2.rename(columns={"label": "l2"}), on="idx")
agree = L[L.l1.isin(["left", "right"]) & (L.l1 == L.l2)]
G = pd.read_csv("fh_qwen_gen.csv", keep_default_na=False).merge(agree[["file", "l1"]], on="file")
flip = {"left": "right", "right": "left"}
out = [f"answers: {G.ans.value_counts().head(5).to_dict()}"]
out.append(f"call rate {(G.qwen_call != '').mean():.2f}; mirror consistent "
           f"{(G.qwen_call_m == G.qwen_call.map(flip)).mean():.2f} (of {len(G)})")
rng = np.random.default_rng(0)
for arm, col in (("photo", "qwen_call"), ("photo, mirror-consistent only", "qwen_call")):
    d = G[G[col] != ""]
    if "consistent" in arm:
        d = d[d.qwen_call_m == d.qwen_call.map(flip)]
    d = d.assign(wrong=d[col] != d.l1)
    grp = {ro: [h.wrong.values for _, h in g.groupby("taxon")] for ro, g in d.groupby("role")}
    def boot(ro):
        v = grp[ro]; return np.concatenate([rng.choice(x, len(x)) for x in (v[i] for i in rng.integers(0, len(v), len(v)))]).mean()
    diff = np.array([boot("mimic") - boot("relative") for _ in range(2000)])
    wm, wr = d[d.role == "mimic"].wrong.mean(), d[d.role == "relative"].wrong.mean()
    lo, hi = np.percentile(diff, [2.5, 97.5])
    v = ("FOOLED" if lo > 0.10 else "not fooled") if wr <= 0.25 else "gate FAIL (relatives wrong > 25%)"
    per = d[d.role == "mimic"].groupby("taxon").wrong.mean().round(2).to_dict()
    out.append(f"{arm}: false-head {wm:.2f} (n {(d.role == 'mimic').sum()}) vs relatives {wr:.2f} "
               f"(n {(d.role == 'relative').sum()}); diff [{lo:+.2f}, {hi:+.2f}] -> {v} | {per}")
print("\n".join(out)); open("fh_qwen.txt", "w").write("\n".join(out) + "\n")
