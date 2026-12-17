# Day 8 word sensitivity (PREREG addendum 2026-12-16 22:16): A (best of level names vs one synonym), A2 (own taxon's name vs
# one synonym; targets mean of 1-vs-1 calls), A3m (best of k synonyms vs best of k names). Day 8 verdict rule; draws shared
# across combinations per model x mimic, rng 0, 2000. Output: A8_combos.csv, A8_summary.csv, A8_rates_by_level.csv.
import sys

sys.path.insert(0, "/home/mjarnold/advent-work/mimics/panel7")
import numpy as np
import pandas as pd
from words7 import tokens
from words8 import PANEL, SYN, truth_levels

R8, W = (
    "/home/mjarnold/advent-of-claude-science/day08-mimics",
    "/home/mjarnold/advent-work",
)
ROLES = ("mimic", "relative", "target")
P = pd.read_csv(f"{R8}/panel/photos.csv")
A = P.file
P = P[P.groupby(["mimic", "taxon"]).file.transform("size") >= 15]
P = P[
    P.groupby("mimic").role.transform(lambda r: (r == "mimic").sum()) >= 30
].reset_index(drop=True)
pub = pd.read_csv(f"{R8}/panel/results/rates.csv").set_index(["model", "mimic"])
flag = lambda objw, names: any(tokens(w) & tokens(n) for w in objw for n in names)


def rr(num, den):
    return np.where(
        num == 0, 0.0, np.where(den > 0, num / np.where(den > 0, den, 1), np.inf)
    )


rows = []
for tag in ("clip_l14", "bioclip2"):
    z = np.load(f"txt_{tag}.npz")
    wi = {w: i for i, w in enumerate(z["words"])}
    S = (
        pd.DataFrame(np.load(f"{W}/mimics/emb_{tag}.npz")["img"], index=A)
        .reindex(P.file)
        .values
        @ z["txt"].T
    )
    for s, spec in PANEL.items():
        m = (P.mimic == s).values
        D = P[m]
        Sd = S[m]
        role = D.role.values
        tax = D.taxon.values
        tgt = role == "target"
        syn = SYN[spec["word"]]
        levels, seen = {}, set()
        for name, d in truth_levels(s).items():
            key = tuple(sorted(d.items()))
            if key not in seen:
                seen.add(key)
                levels[name] = d
        combos, C = [], []
        for lname, d in levels.items():
            names = sorted(set(d.values()))
            own = np.array([d.get(t, "") for t in tax])
            col = lambda n: Sd[:, wi[n]]
            tmax = Sd[:, [wi[n] for n in names]].max(1)
            for w in syn:
                C.append((col(w) > tmax).astype(float))
                combos.append(
                    dict(
                        mode="A",
                        word=w,
                        level=lname,
                        k=len(names),
                        flagged=flag([w], names),
                    )
                )
                c = np.zeros(len(D))
                o = col(w)
                c[~tgt] = o[~tgt] > Sd[np.where(~tgt)[0], [wi[n] for n in own[~tgt]]]
                c[tgt] = np.mean([o[tgt] > col(n)[tgt] for n in names], axis=0)
                C.append(c)
                combos.append(
                    dict(mode="A2", word=w, level=lname, k=1, flagged=flag([w], names))
                )
            k = min(len(syn), len(names))
            o = Sd[:, [wi[w] for w in syn[:k]]].max(1)
            t = np.zeros(len(D))
            used = set()
            for i in range(len(D)):
                nn = (
                    names[:k]
                    if tgt[i]
                    else ([own[i]] + [n for n in names if n != own[i]])[:k]
                )
                used |= set(nn)
                t[i] = Sd[i, [wi[n] for n in nn]].max()
            C.append((o > t).astype(float))
            combos.append(
                dict(
                    mode="A3m",
                    word="|".join(syn[:k]),
                    level=lname,
                    k=k,
                    flagged=flag(syn[:k], used),
                )
            )
        C = np.array(C).T
        grp = {
            r: [
                np.where((role == r) & (tax == t))[0]
                for t in sorted(set(tax[role == r]))
            ]
            for r in ROLES
        }
        rng = np.random.default_rng(0)
        B = np.zeros((2000, 3, C.shape[1]))
        for b in range(2000):
            for j, r in enumerate(ROLES):
                v = grp[r]
                pick = [v[i] for i in rng.integers(0, len(v), len(v))]
                B[b, j] = C[
                    np.concatenate([x[rng.integers(0, len(x), len(x))] for x in pick])
                ].mean(0)
        lo_t = np.percentile(rr(B[:, 2], B[:, 1]), 2.5, axis=0, method="lower")
        lo_m = np.percentile(rr(B[:, 0], B[:, 1]), 2.5, axis=0, method="lower")
        rate = {r: C[np.concatenate(grp[r])].mean(0) for r in ROLES}
        v = np.where(
            (lo_t > 2) & (lo_m > 2),
            "PASS",
            np.where(lo_t > 2, "no claim", "can't tell (gate)"),
        )
        pv = pub.loc[(tag, s)].verdict
        for j, c in enumerate(combos):
            rows.append(
                dict(
                    model=tag,
                    system=s,
                    **c,
                    mimic=rate["mimic"][j],
                    mimic_lo=np.percentile(B[:, 0, j], 2.5),
                    mimic_hi=np.percentile(B[:, 0, j], 97.5),
                    relative=rate["relative"][j],
                    target=rate["target"][j],
                    lo_target_ratio=lo_t[j],
                    lo_mimic_ratio=lo_m[j],
                    verdict=v[j],
                    published=pv,
                    holds=v[j] == pv,
                )
            )
R = pd.DataFrame(rows)
R.round(4).to_csv("A8_combos.csv", index=False)
o = R[
    (R["mode"] == "A")
    & (R.level == "original")
    & (R.word == R.system.map(lambda s: PANEL[s]["word"]))
]
print(
    "original combination verdict == published:",
    o.holds.sum(),
    "of",
    len(o),
    flush=True,
)
summ = []
for (tag, s), g in R.groupby(["model", "system"], sort=False):
    d = dict(model=tag, system=s, published=g.published.iloc[0])
    for mode, h in g.groupby("mode", sort=False):
        u = h[~h.flagged]
        d.update(
            {
                f"{mode}_n": len(h),
                f"{mode}_holds": h.holds.mean(),
                f"{mode}_robust": h.holds.mean() >= 0.75,
                f"{mode}_n_unflagged": len(u),
                f"{mode}_holds_unflagged": u.holds.mean() if len(u) else np.nan,
                f"{mode}_counts": "; ".join(
                    f"{k} {n}" for k, n in h.verdict.value_counts().items()
                ),
            }
        )
    summ.append(d)
S = pd.DataFrame(summ)
S.round(3).to_csv("A8_summary.csv", index=False)
L = R[(R["mode"] == "A2") & (R.word == R.system.map(lambda s: PANEL[s]["word"]))][
    [
        "model",
        "system",
        "level",
        "mimic",
        "mimic_lo",
        "mimic_hi",
        "relative",
        "target",
        "verdict",
        "flagged",
    ]
]
L.round(3).to_csv("A8_rates_by_level.csv", index=False)
pd.set_option("display.width", 250)
print(
    S[
        [
            "model",
            "system",
            "published",
            "A_n",
            "A_holds",
            "A_holds_unflagged",
            "A2_n",
            "A2_holds",
            "A2_holds_unflagged",
            "A3m_n",
            "A3m_holds",
            "A3m_holds_unflagged",
        ]
    ]
    .round(2)
    .to_string(index=False)
)
print(L.round(3).to_string(index=False))
