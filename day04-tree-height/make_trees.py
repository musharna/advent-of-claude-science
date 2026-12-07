"""data/<site>/trees.csv = trees with photos (results/photos.csv; photo = <objectid>_<attachment id>),
height in m. Blacksburg: the 800 sampled trees in results/vt_sample.csv. Other sites: photo trees with
height > 0, not dead or removed. Needs data/<site>/inventory.csv (fetch_inventory.py). usage: make_trees.py"""

from pathlib import Path

import pandas as pd

photos = pd.read_csv("results/photos.csv")
for site in ["vt", "wl", "nn", "pdx"]:
    d = Path("data") / site
    inv = pd.read_csv(d / "inventory.csv")
    oids = set(photos[photos.site == site].photo.str.split("_").str[0].astype(int))
    if site == "vt":
        t = inv[inv.oid.isin(pd.read_csv("results/vt_sample.csv").oid)].copy()
    else:
        t = inv[inv.oid.isin(oids)].copy()
        t = t[pd.to_numeric(t.height, errors="coerce") > 0]
        if site == "pdx":
            t = t[t.status.fillna("") != "Dead"]
        if site == "wl":
            t = t[(t.status.fillna("").str.lower() != "no") & t.removed.isna()]
    t["height_m"] = t.height.astype(float) * 0.3048
    t = t[["oid", "species", "height_m", "lon", "lat"]]
    t.to_csv(d / "trees.csv", index=False)
    print(site, "trees", len(t), "photo trees not kept", len(oids - set(t.oid)))
