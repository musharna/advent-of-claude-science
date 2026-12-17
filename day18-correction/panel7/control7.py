# Positive control (PREREG.md): original words with panel7's CPU text embeddings must reproduce panel2/3/4 screen.csv
# (rates; and gate, fooled, lo_mimic_ratio via screen.py's own bootstrap order) and panel6 seaweed rates (old and new rule).
# Comparator check: word and truth swapped must mismatch. Output: control.txt; exit 1 on any mismatch.
import sys

import numpy as np
import pandas as pd
from words7 import PANELS

M = "/home/mjarnold/advent-work/mimics"
out = []
say = lambda *a: (print(*a, flush=True), out.append(" ".join(map(str, a))))


def screen(pan, T, swap=False):
    # panel screen.py logic, text vectors from T (word -> vector), one rng over models then systems
    P = pd.read_csv(f"{M}/{pan}/photos.csv")
    PAN = PANELS[pan]
    rng = np.random.default_rng(0)
    rows = []
    for tag in ("clip_l14", "bioclip2"):
        e = np.load(f"{M}/{pan}/emb_{tag}.npz")["img"]
        k1, k2 = ("truth", "word") if swap else ("word", "truth")
        w = np.array([T[tag][PAN[s][k1]] for s in P.system])
        tr = np.array([T[tag][PAN[s][k2]] for s in P.system])
        D = P.assign(c=(e * w).sum(1) > (e * tr).sum(1))
        for s, g in D.groupby("system"):
            grp = {
                r: [h.c.values for _, h in gr.groupby("taxon")]
                for r, gr in g.groupby("role")
            }
            rate = {r: np.concatenate(v).mean() for r, v in grp.items()}

            def boot(r):
                v = grp[r]
                return np.concatenate(
                    [
                        rng.choice(x, len(x))
                        for x in (v[i] for i in rng.integers(0, len(v), len(v)))
                    ]
                ).mean()

            B = np.array(
                [
                    [boot(r) for r in ("mimic", "relative", "target")]
                    for _ in range(2000)
                ]
            )
            rel = np.maximum(B[:, 1], 1e-9)
            lo_m, lo_t = (
                np.percentile(B[:, 0] / rel, 2.5),
                np.percentile(B[:, 2] / rel, 2.5),
            )
            rows.append(
                dict(
                    model=tag,
                    system=s,
                    mimic=rate["mimic"],
                    relative=rate["relative"],
                    target=rate["target"],
                    gate=lo_t > 2,
                    fooled=lo_m > 2,
                    lo_mimic_ratio=lo_m,
                )
            )
    return pd.DataFrame(rows).round(3)


Z = {tag: np.load(f"txt_{tag}.npz") for tag in ("clip_l14", "bioclip2")}
T = {tag: dict(zip(z["words"], z["txt"])) for tag, z in Z.items()}
P7 = {tag: dict(zip(z["prompts"], z["txt"])) for tag, z in Z.items()}
bad = 0
for pan in ("panel2", "panel3", "panel4"):
    for tag in T:
        E = np.load(f"{M}/{pan}/emb_{tag}.npz")
        d = max(
            np.abs(P7[tag][str(p)] - v).max() for p, v in zip(E["prompts"], E["txt"])
        )
        say(
            f"{pan} {tag}: max |text emb CPU - stored| = {d:.2e} over {len(E['prompts'])} prompts"
        )
    S = pd.read_csv(f"{M}/{pan}/screen.csv").drop(columns=["word", "n_mimic"])
    R = screen(pan, T)
    m = S.merge(R, on=["model", "system"], suffixes=("_pub", "_new"), validate="1:1")
    for c in ("mimic", "relative", "target", "gate", "fooled", "lo_mimic_ratio"):
        x, y = m[c + "_pub"], m[c + "_new"]
        n = (
            (~np.isclose(x.astype(float), y.astype(float), rtol=1e-6, atol=1e-9)).sum()
            if c == "lo_mimic_ratio"
            else (x != y).sum()
        )
        say(f"{pan} {c}: {n} of {len(m)} rows differ")
        bad += n
    Rs = screen(pan, T, swap=True)
    ms = S.merge(Rs, on=["model", "system"], suffixes=("_pub", "_new"))
    say(
        f"{pan} comparator check (word/truth swapped): {(ms.mimic_pub != ms.mimic_new).sum()} of {len(ms)} mimic rates differ (must be > 0)"
    )
    if (ms.mimic_pub != ms.mimic_new).sum() == 0:
        bad += 1
# panel6 seaweed: old rule seaweed vs fish; new rule seaweed beats fish, seahorse, pipefish, frogfish, sea dragon
NAMES = ["fish", "seahorse", "pipefish", "frogfish", "sea dragon"]
A = pd.read_csv(f"{M}/panel6/all.csv")
idx = np.where(A.system == "seaweed_fish")[0]
D = A.iloc[idx].copy()
D["role"] = D.role.map(
    {"mimic": "mimic", "relative": "R1", "target": "target", "R2": "R2", "R0": "R0"}
)
pub = pd.read_csv(f"{M}/panel6/seaweed/rates_sw.csv")
for tag in T:
    e = np.load(f"{M}/panel6/emb_{tag}.npz")["img"][idx]
    sw = e @ T[tag]["seaweed"]
    sn = e @ np.array([T[tag][w] for w in NAMES]).T
    D["old"], D["new"] = sw > sn[:, 0], sw > sn.max(1)
    for rule in ("old", "new"):
        r = D.groupby("role")[rule].mean().round(3)
        p = pub[(pub.model == tag) & (pub.rule == rule)].set_index("role").rate
        n = (r[p.index] != p).sum()
        bad += n
        say(
            f"panel6 seaweed {tag} {rule}: {n} of {len(p)} role rates differ ({r.to_dict()})"
        )
say("POSITIVE CONTROL", "PASS" if bad == 0 else f"FAIL ({bad} mismatches)")
open("control.txt", "w").write("\n".join(out) + "\n")
sys.exit(0 if bad == 0 else 1)
