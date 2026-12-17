# Composition confound: butterfly-box size and SAM butterfly confidence by role; wrong rate within size terciles.
import signal, sys; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(120)
import pandas as pd
P = "/home/mjarnold/advent-of-claude-science/day15-disguises/panel5/"
I = pd.read_csv(P+"label/index.csv"); L1, L2 = pd.read_csv(P+"label/pass1.csv"), pd.read_csv(P+"label/pass2.csv")
L = I.merge(L1.rename(columns={"label":"l1"}), on="idx").merge(L2.rename(columns={"label":"l2"}), on="idx")
agree = L[L.l1.isin(["left","right"]) & (L.l1 == L.l2)]
d = pd.read_csv(P+"fh_a.csv").merge(agree[["file","l1"]], on="file"); d = d[d.sam_call.isin(["left","right"])]
d["wrong"] = d.sam_call != d.l1; d["bw"] = (d.bx1 - d.bx0) / d.width
print(d.groupby("role")[["bw","b_score","h_score"]].median().round(2))
d["bw_t"] = pd.qcut(d.bw, 3, labels=["small","mid","large"])
print(d.groupby(["bw_t","role"], observed=True).wrong.agg(["mean","size"]).round(2).unstack())
print(d.groupby(["role","wrong"]).bw.median().round(2))
