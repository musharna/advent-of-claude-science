# Tests 1, 2 and 4b (PREREG.md): many-option top-1 over each system's fixed list, templates T1-T5, lists L1/L2.
# Shares (a) own, (b) disguise, (c) other organism, (d) other, per role; ratio (b) mimic/relative; control 2; verdicts;
# hoverfly Spearman. Output: test1_rows.csv, test1_top.csv, hover_rho.csv, control2.txt. Exit 3 if control 2 fails.
import signal
import sys

import numpy as np
import pandas as pd
from lists import ANIMAL_TARGET_KINGDOM, build, category, systems
from scipy.stats import spearmanr

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
M = "/home/mjarnold/advent-work/mimics"
R8 = "/home/mjarnold/advent-of-claude-science/day08-mimics"
R6 = "/home/mjarnold/advent-of-claude-science/day06-bee-orchids"
W = "/home/mjarnold/advent-work"
MODELS = ("clip_l14", "bioclip2")
TEMPL = ("T1", "T2", "T3", "T4", "T5")
ROLES = ("mimic", "relative", "target")
PLANT = {"stone_plant", "nettle_mimic", "bee_orchid", "dracula", "day06_bee_orchid"}
import os
DBG = os.environ.get("P8_DEBUG")  # code check only: T5 := T1, 3 systems, outputs to scratch/
SY = systems()
if DBG:
    SY = {k: SY[k] for k in ("twig_stick", "hover_wasp", "day06_bee_orchid")}
OUT = "scratch/" if DBG else ""
LV = {"L1": build("L1"), "L2": build("L2")}
TX = {}
for tag in MODELS:
    a = np.load(f"txt14_{tag}.npz")
    b = {"words": a["words"], "T5": a["T1"]} if DBG else np.load(f"txt5_{tag}.npz")
    assert (a["words"] == b["words"]).all()
    TX[tag] = (
        {w: i for i, w in enumerate(a["words"])},
        {**{t: a[t] for t in TEMPL[:4]}, "T5": b["T5"]},
    )


def photos(s, tag):
    """DataFrame(role, taxon) and the image embedding matrix, rows aligned."""
    src = SY[s]["source"]
    if src in ("panel2", "panel3", "panel4"):
        P = pd.read_csv(f"{M}/{src}/photos.csv")
        e = np.load(f"{M}/{src}/emb_{tag}.npz")["img"]
        m = (P.system == s).values
        return P[m][["role", "taxon"]].reset_index(drop=True), e[m]
    if src == "day08":
        P = pd.read_csv(f"{R8}/panel/photos.csv")
        A = P.file
        P = P[P.groupby(["mimic", "taxon"]).file.transform("size") >= 15]
        P = P[
            P.groupby("mimic").role.transform(lambda r: (r == "mimic").sum()) >= 30
        ].reset_index(drop=True)
        e = (
            pd.DataFrame(np.load(f"{W}/mimics/emb_{tag}.npz")["img"], index=A)
            .reindex(P.file)
            .values
        )
        m = (P.mimic == s).values
        return P[m][["role", "taxon"]].reset_index(drop=True), e[m]
    if src == "hover":
        P = pd.read_csv(f"{R8}/hoverflies/photos.csv")
        A = P.file
        P = P[P.groupby("taxon").file.transform("size") >= 15].reset_index(drop=True)
        e = (
            pd.DataFrame(np.load(f"{W}/hoverflies/emb_{tag}.npz")["img"], index=A)
            .reindex(P.file)
            .values
        )
        k = "wasp" if s == "hover_wasp" else "bee"
        rmap = {f"{k}_mimic": "mimic", "fly": "relative", k: "target"}
        m = P.group.isin(list(rmap)).values
        D = P[m].assign(role=P.group[m].map(rmap))
        return D[["role", "taxon"]].reset_index(drop=True), e[m]
    O = pd.read_csv(f"{R6}/heldout.csv")
    F = pd.read_csv(f"{R6}/photos.csv")
    eo = np.load(f"{W}/bee-orchids/emb_{tag}_heldout.npz")["img"]
    ef = np.load(f"{W}/bee-orchids/emb_{tag}.npz")["img"]
    fi = (F.group == "insect").values
    D = pd.concat(
        [
            O.assign(role=np.where(O.group == "ophrys", "mimic", "relative"))[
                ["role", "taxon"]
            ],
            F[fi].assign(role="target")[["role", "taxon"]],
        ],
        ignore_index=True,
    )
    return D, np.vstack([eo, ef[fi]])


def draws(D, rng):
    grp = {
        r: [
            np.where(((D.role == r) & (D.taxon == t)).values)[0]
            for t in sorted(set(D.taxon[D.role == r]))
        ]
        for r in ROLES
    }
    out = {r: [] for r in ROLES}
    for _ in range(2000):
        for r in ROLES:
            v = grp[r]
            pick = [v[i] for i in rng.integers(0, len(v), len(v))]
            out[r].append(
                np.concatenate([x[rng.integers(0, len(x), len(x))] for x in pick])
            )
    return out


def rr(n, d):
    return np.where(n == 0, 0.0, np.where(d > 0, n / np.where(d > 0, d, 1), np.inf))


rows, tops, hov = [], [], []
for s, p in SY.items():
    D0, _ = photos(s, "clip_l14")
    DR = draws(D0, np.random.default_rng(0))
    role = D0.role.values
    tax = D0.taxon.values
    has_animal_tgt = any(t in ANIMAL_TARGET_KINGDOM for t in set(tax[role == "target"]))
    for tag in MODELS:
        D, E = photos(s, tag)
        assert (D.values == D0.values).all()
        wi, TT = TX[tag]
        for lv, L in LV.items():
            Ls = L[s]
            words = np.array(Ls["words"])
            for tp in TEMPL:
                top = words[(E @ TT[tp][[wi[w] for w in words]].T).argmax(1)]
                cat = np.array(
                    [
                        category(w, Ls["own"][t], Ls["disguise"], Ls["organism"])
                        if r != "target"
                        else ("b" if w in Ls["disguise"] else "x")
                        for w, t, r in zip(top, tax, role)
                    ]
                )
                tok = np.array(
                    [
                        r == "target"
                        and t in Ls["target_ok"]
                        and w in Ls["target_ok"][t]
                        for w, t, r in zip(top, tax, role)
                    ]
                )
                ast = np.array([r != "target" and w in Ls["own_strict"][t] for w, t, r in zip(top, tax, role)])
                X = np.column_stack([cat == c for c in "abcd"] + [tok, ast]).astype(float)
                d = dict(system=s, source=p["source"], model=tag, list=lv, template=tp)
                B = {}
                for r in ROLES:
                    idx = np.where(role == r)[0]
                    d[f"n_{r}"] = len(idx)
                    pt = X[idx].mean(0)
                    B[r] = np.array([X[i].mean(0) for i in DR[r]])
                    for j, c in enumerate(["a", "b", "c", "d", "tok", "astrict"]):
                        if r == "target" and c in ("a", "c", "d", "astrict"):
                            continue
                        if r != "target" and c == "tok":
                            continue
                        d[f"{r}_{c}"] = pt[j]
                        d[f"{r}_{c}_lo"], d[f"{r}_{c}_hi"] = np.percentile(
                            B[r][:, j], [2.5, 97.5]
                        )
                bm, br = d["mimic_b"], d["relative_b"]
                d["ratio"] = float(rr(np.array(bm), np.array(br)))
                bt = rr(B["mimic"][:, 1], B["relative"][:, 1])
                d["ratio_lo"] = np.percentile(bt, 2.5, method="lower")
                d["ratio_hi"] = np.percentile(bt, 97.5, method="higher")
                d["fooled"] = bool(d["ratio_lo"] > 2 and bm >= 0.10)
                d["animal_targets"] = has_animal_tgt
                cf = d["relative_a"] < 0.5 or (has_animal_tgt and d["target_tok"] < 0.5)
                d["control_fail"] = bool(cf)
                sh = {c: d[f"mimic_{c}"] for c in "abcd"}
                if cf:
                    v = "CONTROL FAILS"
                elif d["fooled"]:
                    v = "FOOLED"
                elif sh["a"] >= 0.5:
                    v = "NAMED CORRECTLY"
                elif sh["c"] > max(sh["a"], sh["b"], sh["d"]):
                    v = "CONFUSED WITH ANOTHER " + (
                        "ORGANISM" if s in PLANT else "ANIMAL"
                    )
                else:
                    v = "MIXED (largest " + max(sh, key=sh.get) + ")"
                d["verdict"] = v
                rows.append(d)
                if tp == "T1":
                    for r in ("mimic", "relative"):
                        vc = pd.Series(top[role == r]).value_counts().head(4)
                        tops.append(
                            dict(
                                system=s,
                                model=tag,
                                list=lv,
                                role=r,
                                top="; ".join(f"{k} {n}" for k, n in vc.items()),
                            )
                        )
                if s == "hover_wasp" and lv == "L1":
                    F = pd.read_csv(f"{R8}/hoverflies/penney_fidelity.csv")
                    fid = dict(zip(F.species, F.bar_px))
                    sp = (
                        pd.DataFrame(
                            dict(t=tax[role == "mimic"], b=cat[role == "mimic"] == "b")
                        )
                        .groupby("t")
                        .b.mean()
                    )
                    sp = sp.to_frame("rate").assign(fid=lambda x: x.index.map(fid))
                    rho = spearmanr(sp.fid, sp.rate).statistic
                    rng = np.random.default_rng(0)
                    bt = []
                    for _ in range(2000):
                        x = sp.iloc[rng.integers(0, len(sp), len(sp))]
                        if x.rate.nunique() > 1 and x.fid.nunique() > 1:
                            bt.append(spearmanr(x.fid, x.rate).statistic)
                    lo, hi = np.percentile(bt, [2.5, 97.5])
                    hov.append(
                        dict(
                            model=tag,
                            template=tp,
                            n_species=len(sp),
                            rho=rho,
                            lo=lo,
                            hi=hi,
                            claim=lo > 0,
                            mean_rate=sp.rate.mean(),
                        )
                    )
    print(s, "done", flush=True)
R = pd.DataFrame(rows)
R.round(4).to_csv(OUT + "test1_rows.csv", index=False)
pd.DataFrame(tops).to_csv(OUT + "test1_top.csv", index=False)
pd.DataFrame(hov).round(3).to_csv(OUT + "hover_rho.csv", index=False)
# control 2 (T1, L1)
P = R[(R.template == "T1") & (R.list == "L1")]
out, stop = [], False
for tag in MODELS:
    q = P[P.model == tag]
    ra, ta = q.relative_a.mean(), q[q.animal_targets].target_tok.mean()
    ok = ra >= 0.5 and ta >= 0.5
    stop |= not ok
    out.append(
        f"{tag}: relatives named correctly, mean over {len(q)} systems {ra:.3f}; real animal models named "
        f"correctly, mean over {q.animal_targets.sum()} systems {ta:.3f}: {'PASS' if ok else 'FAIL'}"
    )
    for r in q[q.control_fail].itertuples():
        out.append(
            f"  {tag} {r.system}: relatives (a) {r.relative_a:.2f}"
            + (f", animal targets {r.target_tok:.2f}" if r.animal_targets else "")
            + " -> CONTROL FAILS"
        )
out.append("CONTROL 2 " + ("FAIL: list broken, stop" if stop else "PASS"))
print("\n".join(out))
open(OUT + "control2.txt", "w").write("\n".join(out) + "\n")
sys.exit(3 if stop else 0)
