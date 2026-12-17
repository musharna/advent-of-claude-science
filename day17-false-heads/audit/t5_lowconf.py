# Share of SAM-wrong calls that come from very low head confidence (< 0.1).
import pandas as pd
P = "/home/mjarnold/advent-of-claude-science/day15-disguises/panel5/"
w = pd.read_csv("wrong.csv").merge(pd.read_csv(P+"fh_a.csv")[["file","h_score"]], on="file")
print(w.groupby("role").h_score.apply(lambda s: f"{(s<0.1).sum()}/{len(s)} below 0.1"))
