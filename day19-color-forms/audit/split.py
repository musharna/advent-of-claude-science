"""Post hoc: where the gain comes from, against bars A and B. Light = alba, yellow, semialba (reviewer's split)."""
import json, sys, io, contextlib, numpy as np
sys.argv = ["summarize.py", "real"]
with contextlib.redirect_stdout(io.StringIO()): exec(open("summarize.py").read())
L = {"alba", "yellow", "semialba"}
def show(name, us):
    B = boots(us); print(f"\n{name}: {len(us)} species | " + " ".join(f"{m} {np.mean([ba(u, m) for u in us]):.3f}" for m in ("orchidclip", "hist_global", "A", "B")))
    for bar in ("hist_global", "A", "B"):
        d = [np.nanmean([ba(u, "orchidclip", i) - ba(u, bar, i) for u, i in zip(us, b)]) for b in B]
        w = sum(ba(u, "orchidclip") > ba(u, bar) + 1e-9 for u in us)
        print(f"   vs {bar:11s} {np.mean([ba(u,'orchidclip')-ba(u,bar) for u in us]):+.3f} [{np.percentile(d,2.5):+.3f}, {np.percentile(d,97.5):+.3f}] wins {w}")
T = SETS["form vs typical (30)"]
light = [u for u in T if set(u["classes"]) & L]; other = [u for u in T if not set(u["classes"]) & L]
print("other:", [u["sp"] for u in other]); show("typical arm, light forms", light); show("typical arm, other forms", other)
R = SETS["round 1 named (9)"]; show("round 1 named", R); show("named, both rounds", R + SETS["round 2 named (4)"])
print("\nrecall by form, averaged over species (named sets, both rounds)")
for c in sorted({c for u in R + SETS["round 2 named (4)"] for c in u["classes"]}):
    us = [u for u in R + SETS["round 2 named (4)"] if c in u["classes"]]
    print(f"   {c:9s} n_sp {len(us)} plants {sum(len(set(u['plant'][u['y']==c])) for u in us)} " + " ".join(f"{m} {np.mean([np.mean(u['p'][m][u['y']==c]==c) for u in us]):.2f}" for m in ("orchidclip","hist_global","A","B")))
