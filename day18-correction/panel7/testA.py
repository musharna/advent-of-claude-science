# Test A (PREREG.md): every disguise synonym x truth level per system and model; gate, fooled, verdict per combination;
# share of combinations whose verdict equals the published one (screen.csv). Dropping systems also rescored with the 15
# verified bird-dropping photos as targets (secondary). Output: A_combos.csv, A_summary.csv.
import numpy as np
import pandas as pd
from words7 import PANELS, SYN, tokens, truth_levels

M = "/home/mjarnold/advent-work/mimics"
ROLES = ("mimic", "relative", "target")
TXT = {tag: np.load(f"txt_{tag}.npz") for tag in ("clip_l14", "bioclip2")}
WI = {tag: {w: i for i, w in enumerate(z["words"])} for tag, z in TXT.items()}
# verified droppings (panel6), one row per photo; taxon = Openverse query
A6 = pd.read_csv(f"{M}/panel6/all.csv", dtype={"obs": str})
L6 = pd.read_csv(f"{M}/panel6/droppings/labels.csv", dtype={"obs": str})
ver = A6[(A6.role == "target") & A6.obs.isin(L6.obs[L6.verified])].drop_duplicates(
    "obs"
)
assert len(ver) == L6.verified.sum() == 15, len(ver)


def verdict(gate, fooled):
    return np.where(~gate, "gate fails", np.where(fooled, "fooled", "not fooled"))


rows = []
for pan in ("panel3", "panel2", "panel4"):
    P = pd.read_csv(f"{M}/{pan}/photos.csv")
    pub = pd.read_csv(f"{M}/{pan}/screen.csv").set_index(["model", "system"])
    for tag in TXT:
        S = np.load(f"{M}/{pan}/emb_{tag}.npz")["img"] @ TXT[tag]["txt"].T
        wi = WI[tag]
        S6 = np.load(f"{M}/panel6/emb_{tag}.npz")["img"][ver.index] @ TXT[tag]["txt"].T
        for s, spec in PANELS[pan].items():
            lev = truth_levels(s, pan)
            sets, seen = {}, set()
            for (
                name,
                d,
            ) in lev.items():  # drop levels whose name set repeats an earlier level
                k = frozenset(d.values())
                if k not in seen:
                    seen.add(k)
                    sets[name] = sorted(k)
            designs = [("panel", P[P.system == s], S[(P.system == s).values])]
            if s.startswith("dropping"):
                g = P[(P.system == s) & (P.role != "target")]
                designs.append(
                    (
                        "verified targets",
                        pd.concat([g, ver.assign(system=s)]),
                        np.vstack(
                            [
                                S[(P.system == s).values & (P.role != "target").values],
                                S6,
                            ]
                        ),
                    )
                )
            for design, D, Sd in designs:
                combos, C = [], []
                for lname, names in sets.items():
                    tr = Sd[:, [wi[n] for n in names]].max(1)
                    for w in SYN[spec["word"]]:
                        C.append(Sd[:, wi[w]] > tr)
                        combos.append(
                            dict(
                                word=w,
                                level=lname,
                                names="|".join(names),
                                flagged=any(tokens(w) & tokens(n) for n in names),
                            )
                        )
                C = np.array(C).T.astype(float)  # photos x combos
                role = D.role.values
                tax = D.taxon.values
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
                o = pub.loc[(tag, s)]
                pv = verdict(np.array(o.gate), np.array(o.fooled)).item()
                for k, c in enumerate(combos):
                    rows.append(
                        dict(
                            panel=pan,
                            model=tag,
                            system=s,
                            design=design,
                            **c,
                            mimic=rate["mimic"][k],
                            relative=rate["relative"][k],
                            target=rate["target"][k],
                            lo_target_ratio=lo_t[k],
                            lo_mimic_ratio=lo_m[k],
                            verdict=v[k],
                            published=pv,
                            holds=v[k] == pv,
                        )
                    )
        print(pan, tag, flush=True)
R = pd.DataFrame(rows)
R.round(4).to_csv("A_combos.csv", index=False)
summ = []
for (pan, tag, s, design), g in R.groupby(
    ["panel", "model", "system", "design"], sort=False
):
    gp = g[g.verdict != "gate fails"]
    u = g[~g.flagged]
    orig = g[(g.level == "original") & (g.word == PANELS[pan][s]["word"])].iloc[0]
    summ.append(
        dict(
            panel=pan,
            model=tag,
            system=s,
            design=design,
            published=g.published.iloc[0],
            original_combo=orig.verdict,
            n=len(g),
            gate_share=(g.verdict != "gate fails").mean(),
            fooled_share_of_gate=(gp.verdict == "fooled").mean() if len(gp) else np.nan,
            holds_share=g.holds.mean(),
            robust=g.holds.mean() >= 0.75,
            n_unflagged=len(u),
            holds_share_unflagged=u.holds.mean(),
            verdict_counts="; ".join(
                f"{k} {n}" for k, n in g.verdict.value_counts().items()
            ),
        )
    )
S = pd.DataFrame(summ)
S.round(3).to_csv("A_summary.csv", index=False)
pd.set_option("display.width", 250)
print(S.round(2).to_string(index=False))
