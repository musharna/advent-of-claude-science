# Day 6 word sensitivity (panel7 PREREG addendum 2026-12-16 23:08). Step 1 positive control: replay other_test.py with CPU
# text embeddings; bioclip2/clip_l14 lines must equal results/other_models.txt (comparator: insect/flower swap must differ).
# Step 2: modes A, A2, A3m, A0 per truth level; Day 6 verdict; secondary bee/wasp gate on the first set.
# Output: control.txt, A6_combos.csv, A6_summary.csv, A6_rates.csv. Exit 1 if the control fails.
import sys

sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel7")
import numpy as np
import pandas as pd
from words6 import INSECT, PUBLISHED_INSECT, levels
from words7 import tokens

R6, W6 = (
    "/home/mjarnold/advent-of-claude-science/day06-bee-orchids",
    "/home/mjarnold/advent-work/bee-orchids",
)
TXT = {tag: np.load(f"txt_{tag}.npz") for tag in ("clip_l14", "bioclip2")}
WI = {tag: {w: i for i, w in enumerate(z["words"])} for tag, z in TXT.items()}
out = []
say = lambda *x: (print(*x, flush=True), out.append(" ".join(map(str, x))))


def replay(swap=False):
    rng = np.random.default_rng(0)
    D = pd.read_csv(f"{R6}/other_scores.csv")
    H = D[D.set == "heldout"].copy()
    calls = {}
    for m in ("owl", "gdino"):
        calls[m] = H[m] >= np.percentile(
            D[(D.set == "first") & (D.group == "insect")][m], 10
        )
    calls["qwen"] = H.qwen.astype(str).str.startswith("yes")
    O = pd.read_csv(f"{R6}/heldout.csv")
    for m in ("bioclip2", "clip_l14"):
        img = np.load(f"{W6}/emb_{m}_heldout.npz")["img"]
        order = (
            ["flower", "wasp", "fly", "bee"]
            if swap
            else ["bee", "wasp", "fly", "flower"]
        )
        t = TXT[m]["txt"][[WI[m][w] for w in order]]
        calls[m] = (
            pd.Series((img @ t.T).argmax(1) != 3, index=O.file).reindex(H.file).values
        )
    lines = {}
    for m, c in calls.items():
        H["c"] = np.asarray(c, bool)
        op, ct = (
            H[H.group == "ophrys"],
            H[H.group.isin(["orchid_control", "orchid_new"])],
        )
        go = {t: d.c.values for t, d in op.groupby("taxon")}
        gc = {t: d.c.values for t, d in ct.groupby("taxon")}
        boot = []
        for _ in range(2000):
            x = np.concatenate([go[t] for t in rng.choice(list(go), len(go))]).mean()
            y = np.concatenate([gc[t] for t in rng.choice(list(gc), len(gc))]).mean()
            boot.append(x / y if y > 0 else np.inf)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        ro, rc = op.c.mean(), ct.c.mean()
        lines[m] = (
            f"{m}: ophrys {ro:.3f} ({op.c.sum()}/{len(op)})  control {rc:.3f} ({ct.c.sum()}/{len(ct)})  "
            f"ratio {ro / rc if rc else np.inf:.2f} [{lo:.2f}, {hi:.2f}]  {'PASS' if lo > 2 else 'no claim'}"
        )
    return lines


pub = open(f"{R6}/results/other_models.txt").read().splitlines()
bad = 0
for m, line in replay().items():
    ok = line in pub
    bad += not ok
    say(f"control {m}: {'match' if ok else 'MISMATCH'}: {line}")
sw = replay(swap=True)
nsw = sum(sw[m] not in pub for m in ("bioclip2", "clip_l14"))
say(
    f"comparator check (bee and flower prompts swapped): {nsw} of 2 lines differ (must be 2)"
)
bad += nsw != 2
say("POSITIVE CONTROL", "PASS" if bad == 0 else f"FAIL ({bad})")
open("control.txt", "w").write("\n".join(out) + "\n")
if bad:
    sys.exit(1)

# ---- step 2
H = pd.read_csv(f"{R6}/heldout.csv")
F = pd.read_csv(f"{R6}/photos.csv")
taxa = sorted(set(H.taxon))
LEV, seen = {}, set()
for name, d in levels(taxa).items():
    key = tuple(sorted(d.items()))
    if key not in seen:
        seen.add(key)
        LEV[name] = d
grp_h = H.group.map(
    {"ophrys": "ophrys", "orchid_control": "control", "orchid_new": "control"}
).values
flag = lambda ws, ns: any(tokens(w) & tokens(n) for w in ws for n in ns)
rows, rates = [], []
for tag, z in TXT.items():
    wi = WI[tag]
    S = np.load(f"{W6}/emb_{tag}_heldout.npz")["img"] @ z["txt"].T
    Sf = np.load(f"{W6}/emb_{tag}.npz")["img"] @ z["txt"].T
    fins, fctl = (F.group == "insect").values, (F.group == "orchid_control").values
    combos, C, G = [], [], []
    for lname, d in LEV.items():
        names = sorted(set(d.values()))
        own = np.array([d[t] for t in H.taxon])
        col = lambda n, X=S: X[:, wi[n]]
        ownsc = S[np.arange(len(H)), [wi[n] for n in own]]
        ownf = np.array(
            [d.get(t, "") for t in F.taxon]
        )  # first-set controls share the held-out genera

        def gate(
            ins,
        ):  # bee/wasp photos: mean of 1-vs-1 over names; first-set controls: own name
            g = np.zeros(len(F))
            g[fins] = np.mean([ins[fins] > Sf[fins, wi[n]] for n in names], axis=0)
            g[fctl] = ins[fctl] > Sf[np.where(fctl)[0], [wi[n] for n in ownf[fctl]]]
            return g

        for w in INSECT:
            C.append(col(w) > S[:, [wi[n] for n in names]].max(1))
            G.append(np.full(len(F), np.nan))
            combos.append(dict(mode="A", word=w, level=lname, flagged=flag([w], names)))
            C.append(col(w) > ownsc)
            G.append(gate(Sf[:, wi[w]]))
            combos.append(
                dict(mode="A2", word=w, level=lname, flagged=flag([w], names))
            )
        k = min(len(INSECT), len(names))
        ins = S[:, [wi[w] for w in INSECT[:k]]].max(1)
        t = np.zeros(len(H))
        used = set()
        for i in range(len(H)):
            nn = ([own[i]] + [n for n in names if n != own[i]])[:k]
            used |= set(nn)
            t[i] = S[i, [wi[n] for n in nn]].max()
        C.append(ins > t)
        G.append(np.full(len(F), np.nan))
        combos.append(
            dict(
                mode="A3m",
                word="|".join(INSECT[:k]),
                level=lname,
                flagged=flag(INSECT[:k], used),
            )
        )
        pins = S[:, [wi[w] for w in PUBLISHED_INSECT]].max(1)
        C.append(pins > ownsc)
        G.append(gate(Sf[:, [wi[w] for w in PUBLISHED_INSECT]].max(1)))
        combos.append(
            dict(
                mode="A0",
                word="|".join(PUBLISHED_INSECT),
                level=lname,
                flagged=flag(PUBLISHED_INSECT, names),
            )
        )
    C = np.array(C).T.astype(float)
    G = np.array(G).T
    gi = {
        g: [
            np.where((grp_h == g) & (H.taxon.values == t))[0]
            for t in sorted(set(H.taxon[grp_h == g]))
        ]
        for g in ("ophrys", "control")
    }
    rng = np.random.default_rng(0)
    B = np.zeros((2000, 2, C.shape[1]))
    for b in range(2000):
        for j, g in enumerate(("ophrys", "control")):
            v = gi[g]
            B[b, j] = C[
                np.concatenate([v[i] for i in rng.integers(0, len(v), len(v))])
            ].mean(0)
    # deviation 2026-12-16 (see PREREG): ratio 0 when the numerator is 0 (Day 8 rule); Day 6's literal rule made 0/0 = inf
    rat = np.where(B[:, 0] == 0, 0.0, np.where(B[:, 1] > 0, B[:, 0] / np.where(B[:, 1] > 0, B[:, 1], 1), np.inf))
    lo = np.percentile(rat, 2.5, axis=0)
    lo = np.where(np.isnan(lo), np.percentile(rat, 2.5, axis=0, method="lower"), lo)
    # secondary gate: first-set bee/wasp genera vs first-set control genera, taxa resampled
    fg = {
        g: [
            np.where((F.group == g).values & (F.taxon == t).values)[0]
            for t in sorted(set(F.taxon[F.group == g]))
        ]
        for g in ("insect", "orchid_control")
    }
    rng = np.random.default_rng(0)
    BG = np.zeros((2000, 2, C.shape[1]))
    for b in range(2000):
        for j, g in enumerate(("insect", "orchid_control")):
            v = fg[g]
            BG[b, j] = G[
                np.concatenate([v[i] for i in rng.integers(0, len(v), len(v))])
            ].mean(0)
    grat = np.where(BG[:, 0] == 0, 0.0, np.where(BG[:, 1] > 0, BG[:, 0] / np.where(BG[:, 1] > 0, BG[:, 1], 1), np.inf))
    glo = np.percentile(grat, 2.5, axis=0, method="lower")
    pubv = "PASS" if tag == "clip_l14" else "no claim"
    for j, c in enumerate(combos):
        ro, rc = C[grp_h == "ophrys", j].mean(), C[grp_h == "control", j].mean()
        v = "PASS" if lo[j] > 2 else "no claim"
        rows.append(
            dict(
                model=tag,
                **c,
                ophrys=ro,
                ophrys_lo=np.percentile(B[:, 0, j], 2.5),
                ophrys_hi=np.percentile(B[:, 0, j], 97.5),
                control=rc,
                control_hi=np.percentile(B[:, 1, j], 97.5),
                ratio=(0.0 if ro == 0 else (ro / rc if rc else np.inf)),
                lo_ratio=lo[j],
                verdict=v,
                published=pubv,
                holds=v == pubv,
                gate_insect=np.nanmean(G[fins, j])
                if not np.isnan(G[:, j]).all()
                else np.nan,
                gate_control=np.nanmean(G[fctl, j])
                if not np.isnan(G[:, j]).all()
                else np.nan,
                gate_lo=glo[j] if not np.isnan(G[:, j]).all() else np.nan,
            )
        )
R = pd.DataFrame(rows)
R.round(4).to_csv("A6_combos.csv", index=False)
chk = R[(R["mode"] == "A0") & (R.level == "original")]
say(
    "A0 original-level rows reproduce published rates:",
    "; ".join(
        f"{r.model} ophrys {r.ophrys:.3f} control {r.control:.3f}"
        for r in chk.itertuples()
    ),
)
summ = []
for tag, g in R.groupby("model", sort=False):
    d = dict(model=tag, published=g.published.iloc[0])
    for mode, h in g.groupby("mode", sort=False):
        u = h[~h.flagged]
        d.update(
            {
                f"{mode}_n": len(h),
                f"{mode}_holds": h.holds.mean(),
                f"{mode}_n_unflagged": len(u),
                f"{mode}_holds_unflagged": u.holds.mean() if len(u) else np.nan,
                f"{mode}_pass": (h.verdict == "PASS").sum(),
            }
        )
    summ.append(d)
S6 = pd.DataFrame(summ)
S6.round(3).to_csv("A6_summary.csv", index=False)
L = R[((R["mode"] == "A2") & (R.word == "bee")) | (R["mode"] == "A0")][
    [
        "model",
        "mode",
        "word",
        "level",
        "ophrys",
        "ophrys_lo",
        "ophrys_hi",
        "control",
        "ratio",
        "lo_ratio",
        "verdict",
        "flagged",
        "gate_insect",
        "gate_control",
        "gate_lo",
    ]
]
L.round(3).to_csv("A6_rates.csv", index=False)
pd.set_option("display.width", 250)
print(S6.round(2).to_string(index=False))
print(L.round(3).to_string(index=False))
open("control.txt", "w").write("\n".join(out) + "\n")
