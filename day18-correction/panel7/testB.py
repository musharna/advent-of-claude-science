# Test B (PREREG.md): reverse. Object photos (panel3/4 targets, 15 verified droppings) called the animal that mimics them:
# best cosine over the system's mimic group names (primary) or the panel truth word (secondary) beats the photo's own
# object word. Focal class vs other-family classes; ratio CI low > 2 = reverse works. Output: B_reverse.csv, B_rates.csv.
import numpy as np
import pandas as pd
from words7 import GROUP, OBJECTS, PANELS, REVERSE

M = "/home/mjarnold/advent-work/mimics"
TXT = {tag: np.load(f"txt_{tag}.npz") for tag in ("clip_l14", "bioclip2")}
A6 = pd.read_csv(f"{M}/panel6/all.csv", dtype={"obs": str})
L6 = pd.read_csv(f"{M}/panel6/droppings/labels.csv", dtype={"obs": str})
parts = []
for cls, (word, fam, srcs) in OBJECTS.items():
    for pan, s in srcs:
        if pan == "panel6":
            d = A6[
                (A6.role == "target") & A6.obs.isin(L6.obs[L6.verified])
            ].drop_duplicates("obs")
            rows = d.index.values
        else:
            P = pd.read_csv(f"{M}/{pan}/photos.csv")
            d = P[(P.system == s) & (P.role == "target")]
            rows = d.index.values
            d = d.assign(file=f"{M}/{pan}/" + d.file)
        parts.append(
            pd.DataFrame(
                dict(
                    cls=cls,
                    word=word,
                    family=fam,
                    unit=cls + ":" + d.taxon.values,
                    file=d.file.values,
                    panel=pan,
                    row=rows,
                )
            )
        )
O = pd.concat(parts, ignore_index=True)
n0 = len(O)
O = O.drop_duplicates("file").reset_index(drop=True)
print(
    n0,
    "object photos,",
    len(O),
    "after de-duplication by file;",
    O.groupby("cls").size().to_dict(),
    flush=True,
)
EMB = {
    tag: {
        pan: np.load(f"{M}/{pan}/emb_{tag}.npz")["img"]
        for pan in ("panel3", "panel4", "panel6")
    }
    for tag in TXT
}
out, rates = [], []
for tag, z in TXT.items():
    wi = {w: i for i, w in enumerate(z["words"])}
    e = np.vstack([EMB[tag][r.panel][r.row] for r in O.itertuples()])
    S = e @ z["txt"].T
    own = S[np.arange(len(O)), [wi[w] for w in O.word]]
    for s, cls in REVERSE.items():
        pan = "panel3" if s in PANELS["panel3"] else "panel4"
        spec = PANELS[pan][s]
        fam = OBJECTS[cls][1]
        focal = (O.cls == cls).values
        base = (O.family != fam).values
        for kind, names in (
            ("group", sorted({GROUP[s][t] for t in spec["mimic"]})),
            ("original", [spec["truth"]]),
        ):
            called = (S[:, [wi[n] for n in names]].max(1) > own).astype(float)
            gf = [
                np.where(focal & (O.unit == u).values)[0]
                for u in sorted(set(O.unit[focal]))
            ]
            gb = [
                np.where(base & (O.unit == u).values)[0]
                for u in sorted(set(O.unit[base]))
            ]
            rng = np.random.default_rng(0)

            def draw(v):
                pick = [v[i] for i in rng.integers(0, len(v), len(v))]
                return called[
                    np.concatenate([x[rng.integers(0, len(x), len(x))] for x in pick])
                ].mean()

            B = np.array([[draw(gf), draw(gb)] for _ in range(2000)])
            r = B[:, 0] / np.maximum(B[:, 1], 1e-9)
            lo = np.percentile(r, 2.5)
            fr, br = called[focal].mean(), called[base].mean()
            out.append(
                dict(
                    model=tag,
                    system=s,
                    object=cls,
                    animal_names="|".join(names),
                    kind=kind,
                    n_focal=focal.sum(),
                    n_base=base.sum(),
                    focal_rate=fr,
                    focal_lo=np.percentile(B[:, 0], 2.5),
                    focal_hi=np.percentile(B[:, 0], 97.5),
                    base_rate=br,
                    base_lo=np.percentile(B[:, 1], 2.5),
                    base_hi=np.percentile(B[:, 1], 97.5),
                    ratio=fr / max(br, 1e-9),
                    lo_ratio=lo,
                    works=lo > 2,
                )
            )
            for c, g in O.assign(c=called).groupby("cls"):
                rates.append(
                    dict(
                        model=tag,
                        system=s,
                        kind=kind,
                        object=c,
                        rate=g.c.mean(),
                        n=len(g),
                    )
                )
R = pd.DataFrame(out)
R.round(4).to_csv("B_reverse.csv", index=False)
pd.DataFrame(rates).round(4).to_csv("B_rates.csv", index=False)
pd.set_option("display.width", 250)
print(
    R.drop(columns=["focal_lo", "focal_hi", "base_lo", "base_hi"])
    .round(3)
    .to_string(index=False)
)
