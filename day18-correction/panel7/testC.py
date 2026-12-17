# Test C (PREREG.md, descriptive): top-1 label per photo over ImageNet-1k names + panel words. Groups: disguised (mimic role),
# relatives, objects (test B pool). Share of top-1 labels that are object/plant words (non-animal), share that is one of
# the system's own disguise words, most common labels. Output: C_top1.csv (per photo), C_shares.csv, C_labels.csv.
import numpy as np
import pandas as pd
from open_clip.zero_shot_metadata import IMAGENET_CLASSNAMES as IN
from words7 import GROUP, LEVELS, OBJECTS, PANELS, PLANT_SYSTEMS, SYN

M = "/home/mjarnold/advent-work/mimics"
# categories: ImageNet by index; panel words by hand
CAT = {}
for i, w in enumerate(IN):
    CAT.setdefault(
        w,
        "animal"
        if i <= 397
        else "person"
        if 981 <= i <= 983
        else "plant"
        if 984 <= i <= 998
        else "object",
    )
ANIMAL_W = {
    "bee",
    "honey bee",
    "bumblebee",
    "wasp",
    "hornet",
    "yellowjacket",
    "ant",
    "ants",
    "worker ant",
    "snake",
    "viper",
    "serpent",
    "eyes",
    "eye",
    "owl eyes",
    "staring eyes",
    "coral",
    "sea fan",
    "gorgonian",
    "soft coral",
}
PLANT_W = {
    "twig",
    "stick",
    "branch",
    "dry twig",
    "dead leaf",
    "leaf",
    "dry leaf",
    "leaf litter",
    "green leaf",
    "leaves",
    "foliage",
    "seaweed",
    "kelp",
    "algae",
    "thorn",
    "thorns",
    "rose thorn",
    "tree bark",
    "bark",
    "lichen",
    "tree trunk",
    "green leaves",
    "stinging nettle",
    "nettle",
    "nettle plant",
}
OBJ_W = {
    "bird droppings",
    "bird poop",
    "bird dropping",
    "bird feces",
    "spike",
    "stone",
    "pebble",
    "rock",
    "stones",
    "rocks",
    "reef rock",
}
words = []
for ws in SYN.values():
    for w in ws:
        CAT.setdefault(
            w,
            "animal"
            if w in ANIMAL_W
            else "plant"
            if w in PLANT_W
            else "object"
            if w in OBJ_W
            else None,
        )
        words.append(w)
for pan, P in PANELS.items():
    for s, p in P.items():
        plant = s in PLANT_SYSTEMS
        names = [p["truth"], *GROUP[s].values(), *LEVELS[s]]
        for n in names:
            CAT.setdefault(n, "plant" if plant else "animal")
            words.append(n)
VOC = list(dict.fromkeys(list(IN) + words))
assert all(CAT[w] in ("animal", "person", "plant", "object") for w in VOC)
print(
    len(VOC),
    "labels;",
    pd.Series([CAT[w] for w in VOC]).value_counts().to_dict(),
    flush=True,
)
# photos: panel2/3/4 mimics and relatives, test B object pool
A6 = pd.read_csv(f"{M}/panel6/all.csv", dtype={"obs": str})
L6 = pd.read_csv(f"{M}/panel6/droppings/labels.csv", dtype={"obs": str})
rows = []
for pan in ("panel2", "panel3", "panel4"):
    P = pd.read_csv(f"{M}/{pan}/photos.csv")
    for r in P[P.role != "target"].itertuples():
        rows.append(
            dict(
                panel=pan,
                system=r.system,
                role=r.role,
                unit=f"{r.system}:{r.taxon}",
                file=f"{M}/{pan}/{r.file}",
                src=pan,
                row=r.Index,
            )
        )
    for cls, (word, fam, srcs) in OBJECTS.items():
        for p2, s in srcs:
            if p2 == pan:
                for r in P[(P.system == s) & (P.role == "target")].itertuples():
                    rows.append(
                        dict(
                            panel=pan,
                            system=s,
                            role="object",
                            obj=cls,
                            unit=f"{cls}:{r.taxon}",
                            file=f"{M}/{pan}/{r.file}",
                            src=pan,
                            row=r.Index,
                        )
                    )
for r in (
    A6[(A6.role == "target") & A6.obs.isin(L6.obs[L6.verified])]
    .drop_duplicates("obs")
    .itertuples()
):
    rows.append(
        dict(
            panel="panel6",
            system="verified droppings",
            role="object",
            obj="bird droppings",
            unit=f"bird droppings:{r.taxon}",
            file=r.file,
            src="panel6",
            row=r.Index,
        )
    )
D = pd.DataFrame(rows)
obj = D.role == "object"
D = pd.concat([D[~obj], D[obj].drop_duplicates("file")], ignore_index=True)
sysword = {s: set(SYN[p["word"]]) for P in PANELS.values() for s, p in P.items()}
EMB = {}
for tag in ("clip_l14", "bioclip2"):
    z = np.load(f"txt_{tag}.npz")
    wi = {w: i for i, w in enumerate(z["words"])}
    T = z["txt"][[wi[w] for w in VOC]]
    img = {
        src: np.load(f"{M}/{src}/emb_{tag}.npz")["img"]
        for src in ("panel2", "panel3", "panel4", "panel6")
    }
    e = np.vstack([img[r.src][r.row] for r in D.itertuples()])
    top = np.array(VOC)[(e @ T.T).argmax(1)]
    D[f"top_{tag}"] = top
for tag in ("clip_l14", "bioclip2"):
    D[f"cat_{tag}"] = D[f"top_{tag}"].map(CAT)
D.drop(columns=["row"]).to_csv("C_top1.csv", index=False)
GROUPS = {  # name: mask
    "disguised, masquerade+crypsis (panel3/4 animal systems)": (D.role == "mimic")
    & D.panel.isin(["panel3", "panel4"])
    & ~D.system.isin(PLANT_SYSTEMS),
    "relatives, masquerade+crypsis (panel3/4 animal systems)": (D.role == "relative")
    & D.panel.isin(["panel3", "panel4"])
    & ~D.system.isin(PLANT_SYSTEMS),
    "disguised, Batesian mimics (panel2 animal systems)": (D.role == "mimic")
    & (D.panel == "panel2")
    & ~D.system.isin(PLANT_SYSTEMS),
    "relatives, Batesian mimics (panel2 animal systems)": (D.role == "relative")
    & (D.panel == "panel2")
    & ~D.system.isin(PLANT_SYSTEMS),
    "disguised, plant systems (stone_plant, bee_orchid, nettle_mimic)": (
        D.role == "mimic"
    )
    & D.system.isin(PLANT_SYSTEMS),
    "relatives, plant systems": (D.role == "relative") & D.system.isin(PLANT_SYSTEMS),
    "objects (test B pool)": D.role == "object",
}
shares, labels = [], []
for tag in ("clip_l14", "bioclip2"):
    t = D[f"top_{tag}"]
    cat = t.map(CAT)
    flags = {
        "non-animal (object or plant)": cat.isin(["object", "plant"]),
        "object (inanimate)": cat == "object",
        "plant": cat == "plant",
        "own disguise word": pd.Series(
            [w in sysword.get(s, ()) for w, s in zip(t, D.system)], index=D.index
        ),
    }
    for gname, m in GROUPS.items():
        G = D[m]
        units = [np.where((G.unit == u).values)[0] for u in sorted(set(G.unit))]
        for fname, f in flags.items():
            v = f[m].values.astype(float)
            rng = np.random.default_rng(0)
            B = [
                v[
                    np.concatenate(
                        [
                            units[i][rng.integers(0, len(units[i]), len(units[i]))]
                            for i in rng.integers(0, len(units), len(units))
                        ]
                    )
                ].mean()
                for _ in range(2000)
            ]
            shares.append(
                dict(
                    model=tag,
                    group=gname,
                    measure=fname,
                    n=len(G),
                    share=v.mean(),
                    lo=np.percentile(B, 2.5),
                    hi=np.percentile(B, 97.5),
                )
            )
        vc = t[m].value_counts()
        for lab, n in vc.head(15).items():
            labels.append(
                dict(
                    model=tag,
                    group=gname,
                    label=lab,
                    category=CAT[lab],
                    n=n,
                    share=n / m.sum(),
                )
            )
    # per system, disguised photos: top 3 labels
    for (pan, s), g in D[D.role == "mimic"].groupby(["panel", "system"]):
        vc = g[f"top_{tag}"].value_counts().head(3)
        labels.append(
            dict(
                model=tag,
                group=f"system {s} disguised",
                label="; ".join(f"{k} {n}" for k, n in vc.items()),
                category="",
                n=len(g),
                share=np.nan,
            )
        )
S = pd.DataFrame(shares)
S.round(3).to_csv("C_shares.csv", index=False)
L = pd.DataFrame(labels)
L.round(3).to_csv("C_labels.csv", index=False)
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 120)
print(S.round(3).to_string(index=False))
print(L.round(3).to_string(index=False))
