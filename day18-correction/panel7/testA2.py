# Tests A2/A3 (PREREG.md addendum 2026-12-16 22:05): one truth prompt per photo (own taxon's name) vs one object word (A2);
# max rule on both sides with k matched (A3m) or all names and synonyms (A3f). Same bootstrap and bars as test A.
# Output: A2_combos.csv, A2_summary.csv, A2_stick.csv; exit 1 if the in-script positive control fails.
import sys

import numpy as np
import pandas as pd
from words7 import PANELS, SYN, tokens, truth_levels

M = "/home/mjarnold/advent-work/mimics"
ROLES = ("mimic", "relative", "target")
TXT = {tag: np.load(f"txt_{tag}.npz") for tag in ("clip_l14", "bioclip2")}


def verdict(gate, fooled):
    return np.where(~gate, "gate fails", np.where(fooled, "fooled", "not fooled"))


def flag(objw, names):
    return any(tokens(w) & tokens(n) for w in objw for n in names)


rows, bad = [], 0
for pan in ("panel3", "panel2", "panel4"):
    P = pd.read_csv(f"{M}/{pan}/photos.csv")
    pub = pd.read_csv(f"{M}/{pan}/screen.csv").set_index(["model", "system"])
    for tag, z in TXT.items():
        wi = {w: i for i, w in enumerate(z["words"])}
        S = np.load(f"{M}/{pan}/emb_{tag}.npz")["img"] @ z["txt"].T
        for s, spec in PANELS[pan].items():
            m = (P.system == s).values
            D = P[m]
            Sd = S[m]
            role = D.role.values
            tax = D.taxon.values
            tgt = role == "target"
            syn = SYN[spec["word"]]
            levels, seen = {}, set()
            for name, d in truth_levels(
                s, pan
            ).items():  # drop levels whose per-taxon mapping repeats an earlier level
                k = tuple(sorted(d.items()))
                if k not in seen:
                    seen.add(k)
                    levels[name] = d
            combos, C = [], []
            for lname, d in levels.items():
                names = sorted(set(d.values()))
                own = np.array([d.get(t, "") for t in tax])
                col = lambda n: Sd[:, wi[n]]
                # A2: each synonym vs own name (targets: mean of 1-vs-1 calls over the level's names)
                for w in syn:
                    o = col(w)
                    c = np.zeros(len(D))
                    c[~tgt] = (
                        o[~tgt] > Sd[np.where(~tgt)[0], [wi[n] for n in own[~tgt]]]
                    )
                    c[tgt] = np.mean([o[tgt] > col(n)[tgt] for n in names], axis=0)
                    C.append(c)
                    combos.append(
                        dict(
                            mode="A2",
                            word=w,
                            level=lname,
                            k=1,
                            flagged=flag([w], names),
                        )
                    )
                # A3m: best of first k synonyms vs best of k names (own first, then others alphabetically; targets first k)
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
                # A3f: best of all synonyms vs best of all level names
                o = Sd[:, [wi[w] for w in syn]].max(1)
                t = Sd[:, [wi[n] for n in names]].max(1)
                C.append((o > t).astype(float))
                combos.append(
                    dict(
                        mode="A3f",
                        word="|".join(syn),
                        level=lname,
                        k=len(names),
                        flagged=flag(syn, names),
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
                        np.concatenate(
                            [x[rng.integers(0, len(x), len(x))] for x in pick]
                        )
                    ].mean(0)
            den = np.maximum(B[:, 1], 1e-9)
            lo_t, lo_m = (
                np.percentile(B[:, 2] / den, 2.5, axis=0),
                np.percentile(B[:, 0] / den, 2.5, axis=0),
            )
            rate = {r: C[np.concatenate(grp[r])].mean(0) for r in ROLES}
            v = verdict(lo_t > 2, lo_m > 2)
            o_ = pub.loc[(tag, s)]
            pv = verdict(np.array(o_.gate), np.array(o_.fooled)).item()
            for j, c in enumerate(combos):
                rows.append(
                    dict(
                        panel=pan,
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
            # positive control: A2 original level, panel word == screen.csv
            j = [
                i
                for i, c in enumerate(combos)
                if c["mode"] == "A2"
                and c["level"] == "original"
                and c["word"] == spec["word"]
            ][0]
            ok = all(round(rate[r][j], 3) == o_[r] for r in ROLES) and v[j] == pv
            if not ok:
                bad += 1
                print(
                    "CONTROL MISMATCH",
                    pan,
                    tag,
                    s,
                    {r: rate[r][j] for r in ROLES},
                    v[j],
                    pv,
                    flush=True,
                )
    print(pan, "done", flush=True)
R = pd.DataFrame(rows)
R.round(4).to_csv("A2_combos.csv", index=False)
print(
    "A2 positive control:",
    "PASS (58 of 58 rows)" if bad == 0 else f"FAIL ({bad} rows)",
    flush=True,
)
summ = []
for (pan, tag, s), g in R.groupby(["panel", "model", "system"], sort=False):
    d = dict(panel=pan, model=tag, system=s, published=g.published.iloc[0])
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
S.round(3).to_csv("A2_summary.csv", index=False)
st = R[(R.system == "twig_stick") & (R["mode"] == "A2") & (R.word == "twig")][
    [
        "model",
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
st.round(3).to_csv("A2_stick.csv", index=False)
pd.set_option("display.width", 250)
print(
    S[
        [
            "model",
            "system",
            "published",
            "A2_n",
            "A2_holds",
            "A2_holds_unflagged",
            "A3m_n",
            "A3m_holds",
            "A3m_holds_unflagged",
            "A3f_n",
            "A3f_holds",
            "A3f_holds_unflagged",
        ]
    ]
    .round(2)
    .to_string(index=False)
)
print(st.round(3).to_string(index=False))
sys.exit(0 if bad == 0 else 1)
