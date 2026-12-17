# Positive control 1 (PREREG.md): panel8 T1 text vectors + published word pairs reproduce the published two-word results.
# Writes T1 vectors as txt_<model>.npz (words, prompts, txt) into ctrl/p7 and ctrl/d8, runs panel7 control7.py and
# day08/control8.py there unchanged, and replays Day 6 other_test.py for CLIP and BioCLIP 2 (as panel7 day06/test6.py).
# Output: ctrl/p7/control.txt, ctrl/d8/control.txt, control1.txt. Exit 1 on any mismatch.
import os, subprocess, sys
import numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
P7 = "/home/mjarnold/advent-work/mimics/panel7"
for d in ("ctrl/p7", "ctrl/d8"):
    os.makedirs(f"{H}/{d}", exist_ok=True)
    for tag in ("clip_l14", "bioclip2"):
        z = np.load(f"{H}/txt14_{tag}.npz")
        np.savez(f"{H}/{d}/txt_{tag}.npz", words=z["words"], prompts=z["prompts_T1"], txt=z["T1"])
out, bad = [], 0
for d, script in (("ctrl/p7", f"{P7}/control7.py"), ("ctrl/d8", f"{P7}/day08/control8.py")):
    r = subprocess.run([PY, script], cwd=f"{H}/{d}", capture_output=True, text=True)
    last = open(f"{H}/{d}/control.txt").read().strip().splitlines()[-1]
    out.append(f"{script}: exit {r.returncode}; {last}"); bad += r.returncode != 0
# Day 6 replay (other_test.py logic, as panel7 day06/test6.py step 1)
R6, W6 = "/home/mjarnold/advent-of-claude-science/day06-bee-orchids", "/home/mjarnold/advent-work/bee-orchids"
TXT = {t: np.load(f"{H}/txt14_{t}.npz") for t in ("clip_l14", "bioclip2")}
WI = {t: {w: i for i, w in enumerate(z["words"])} for t, z in TXT.items()}
def replay(swap=False):
    rng = np.random.default_rng(0)
    D = pd.read_csv(f"{R6}/other_scores.csv"); Hh = D[D.set == "heldout"].copy(); calls = {}
    for m in ("owl", "gdino"):
        calls[m] = Hh[m] >= np.percentile(D[(D.set == "first") & (D.group == "insect")][m], 10)
    calls["qwen"] = Hh.qwen.astype(str).str.startswith("yes")
    O = pd.read_csv(f"{R6}/heldout.csv")
    for m in ("bioclip2", "clip_l14"):
        img = np.load(f"{W6}/emb_{m}_heldout.npz")["img"]
        order = ["flower", "wasp", "fly", "bee"] if swap else ["bee", "wasp", "fly", "flower"]
        t = TXT[m]["T1"][[WI[m][w] for w in order]]
        calls[m] = pd.Series((img @ t.T).argmax(1) != 3, index=O.file).reindex(Hh.file).values
    lines = {}
    for m, c in calls.items():
        Hh["c"] = np.asarray(c, bool)
        op, ct = Hh[Hh.group == "ophrys"], Hh[Hh.group.isin(["orchid_control", "orchid_new"])]
        go = {t: x.c.values for t, x in op.groupby("taxon")}; gc = {t: x.c.values for t, x in ct.groupby("taxon")}
        boot = []
        for _ in range(2000):
            x = np.concatenate([go[t] for t in rng.choice(list(go), len(go))]).mean()
            y = np.concatenate([gc[t] for t in rng.choice(list(gc), len(gc))]).mean()
            boot.append(x / y if y > 0 else np.inf)
        lo, hi = np.percentile(boot, [2.5, 97.5]); ro, rc = op.c.mean(), ct.c.mean()
        lines[m] = (f"{m}: ophrys {ro:.3f} ({op.c.sum()}/{len(op)})  control {rc:.3f} ({ct.c.sum()}/{len(ct)})  "
                    f"ratio {ro / rc if rc else np.inf:.2f} [{lo:.2f}, {hi:.2f}]  {'PASS' if lo > 2 else 'no claim'}")
    return lines
pub = open(f"{R6}/results/other_models.txt").read().splitlines()
for m, line in replay().items():
    ok = line in pub; bad += not ok; out.append(f"day06 {m}: {'match' if ok else 'MISMATCH'}: {line}")
sw = replay(swap=True); nsw = sum(sw[m] not in pub for m in ("bioclip2", "clip_l14"))
out.append(f"day06 comparator (bee/flower swapped): {nsw} of 2 CLIP/BioCLIP lines differ (must be 2)"); bad += nsw != 2
out.append("CONTROL 1 " + ("PASS" if bad == 0 else f"FAIL ({bad})"))
print("\n".join(out)); open(f"{H}/control1.txt", "w").write("\n".join(out) + "\n")
sys.exit(0 if bad == 0 else 1)
