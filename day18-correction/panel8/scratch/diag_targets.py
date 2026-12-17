# unplanned diagnostic: top-1 words of object target photos (T1, L1) for a few systems
import sys; sys.argv=['x']
import numpy as np, pandas as pd, os
os.environ.pop("P8_DEBUG", None)
src = open("test1.py").read().split("def draws")[0]
exec(src)
for s in ("twig_stick", "stone_plant", "dropping_spider", "leaf_mantis", "thorn_treehopper", "glass_butterfly"):
    for tag in MODELS:
        D, E = photos(s, tag); wi, TT = TX[tag]; words = np.array(LV["L1"][s]["words"])
        top = words[(E @ TT["T1"][[wi[w] for w in words]].T).argmax(1)]
        vc = pd.Series(top[D.role.values == "target"]).value_counts().head(8)
        print(s, tag, "; ".join(f"{k} {n}" for k, n in vc.items()))
