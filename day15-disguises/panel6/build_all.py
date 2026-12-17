# Assemble all.csv for embedding: panel3 seaweed_fish and dropping_* photos (relative role "relative" = R1), new seaweed
# relatives (seaweed/photos_new.csv), new dropping candidates (droppings/cand_new.csv round 1, cand_new2.csv round 2).
# Unreadable images are listed and dropped.
import os, sys
import pandas as pd
from PIL import Image
P3 = "/home/mjarnold/advent-work/mimics/panel3"
p = pd.read_csv(f"{P3}/photos.csv"); p = p[(p.system == "seaweed_fish") | p.system.str.startswith("dropping")].copy()
p["file"] = P3 + "/" + p.file; p["source"] = "panel3"; p["round"] = 1
n = [pd.read_csv(f).assign(source="panel6", round=r) for f, r in (("seaweed/photos_new.csv", 1), ("droppings/cand_new.csv", 1), ("droppings/cand_new2.csv", 2))]
A = pd.concat([p] + n, ignore_index=True)
ok = []
for f in A.file:
    try:
        Image.open(f).convert("RGB"); ok.append(True)
    except Exception as e:
        sys.stderr.write(f"unreadable {f} {e}\n"); ok.append(False)
A[~pd.Series(ok)].to_csv("unreadable.csv", index=False); A = A[ok]
A.to_csv("all.csv", index=False); print(A.groupby(["system", "role"]).size().to_string(), "\n", len(A), "rows,", (~pd.Series(ok)).sum(), "unreadable")
