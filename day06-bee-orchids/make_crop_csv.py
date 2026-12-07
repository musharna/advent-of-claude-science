# photos_crop.csv = photos.csv rows with a crop and no real insect on an orchid photo; file -> crop path.
import pandas as pd
P, C = pd.read_csv("photos.csv"), pd.read_csv("crops.csv")
D = P.merge(C, on="file")
D = D[(D.insect_on_orchid == 0) & D.crop.notna()].assign(file=lambda d: d.crop).drop(columns=["crop", "insect_on_orchid"])
D.to_csv("photos_crop.csv", index=False)
print(len(P), "->", len(D), D.group.value_counts().to_dict())
