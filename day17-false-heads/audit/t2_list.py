# Writes wrong.csv (SAM-wrong photos) and right_mimic.csv (SAM-right mimic photos) from the published outputs.
import pandas as pd
P = "/home/mjarnold/advent-of-claude-science/day15-disguises/panel5/"
I = pd.read_csv(P+"label/index.csv"); L1, L2 = pd.read_csv(P+"label/pass1.csv"), pd.read_csv(P+"label/pass2.csv")
L = I.merge(L1.rename(columns={"label":"l1"}), on="idx").merge(L2.rename(columns={"label":"l2"}), on="idx")
agree = L[L.l1.isin(["left","right"]) & (L.l1 == L.l2)]
d = pd.read_csv(P+"fh_b.csv").merge(agree[["file","l1"]], on="file"); d = d[d.sam_call.isin(["left","right"])]
cols = ["file","role","taxon","l1","sam_call"]
d[d.sam_call != d.l1][cols].to_csv("wrong.csv", index=False)
d[(d.sam_call == d.l1) & (d.role == "mimic")][cols].to_csv("right_mimic.csv", index=False)
print((d.sam_call != d.l1).sum(), ((d.sam_call == d.l1) & (d.role == "mimic")).sum())
