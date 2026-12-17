# Positive control (reproduce fh.txt sam_call line) + side-bias / confidence / per-relative breakdown of SAM calls.
import signal, sys; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(300)
import numpy as np, pandas as pd
P = "/home/mjarnold/advent-of-claude-science/day15-disguises/panel5/"
I = pd.read_csv(P+"label/index.csv"); L1, L2 = pd.read_csv(P+"label/pass1.csv"), pd.read_csv(P+"label/pass2.csv")
L = I.merge(L1.rename(columns={"label":"l1"}), on="idx").merge(L2.rename(columns={"label":"l2"}), on="idx")
agree = L[L.l1.isin(["left","right"]) & (L.l1 == L.l2)]
B = pd.read_csv(P+"fh_b.csv").merge(agree[["file","l1"]], on="file")
def boot_diff(d, seed=0, n=2000):
    rng = np.random.default_rng(seed)
    grp = {ro: [h.wrong.values for _, h in g.groupby("taxon")] for ro, g in d.groupby("role")}
    def b(ro):
        v = grp[ro]; return np.concatenate([rng.choice(x, len(x)) for x in (v[i] for i in rng.integers(0, len(v), len(v)))]).mean()
    diff = np.array([b("mimic") - b("relative") for _ in range(n)])
    return np.percentile(diff, [2.5, 97.5])
# exact replication of fh_stats.py RNG sequence: models looped in order qwen, sam, ...
rng = np.random.default_rng(0)
for m in ("qwen_call", "sam_call"):
    d = B[B[m].isin(["left","right"])].assign(wrong=lambda x: x[m] != x.l1)
    grp = {ro: [h.wrong.values for _, h in g.groupby("taxon")] for ro, g in d.groupby("role")}
    def boot(ro):
        v = grp[ro]; return np.concatenate([rng.choice(x, len(x)) for x in (v[i] for i in rng.integers(0, len(v), len(v)))]).mean()
    diff = np.array([boot("mimic") - boot("relative") for _ in range(2000)])
    if m == "sam_call":
        print(f"POSITIVE CONTROL sam_call: mimic {d[d.role=='mimic'].wrong.mean():.2f} n{(d.role=='mimic').sum()} rel {d[d.role=='relative'].wrong.mean():.2f} n{(d.role=='relative').sum()} CI {np.percentile(diff,[2.5,97.5]).round(2)}")
d = B[B.sam_call.isin(["left","right"])].assign(wrong=lambda x: x.sam_call != x.l1)
print("\n-- true head side by role"); print(pd.crosstab(d.role, d.l1))
print("\n-- SAM call side by role"); print(pd.crosstab(d.role, d.sam_call))
print("\n-- wrong rate by role x true side"); print(d.groupby(["role","l1"]).wrong.agg(["mean","size"]).round(2))
print("\n-- per relative taxon wrong"); print(d[d.role=="relative"].groupby("taxon").wrong.agg(["mean","size"]).round(2))
print("\n-- h_score (SAM head conf) by role x wrong"); print(d.groupby(["role","wrong"]).h_score.describe()[["count","mean","50%"]].round(2))
print("\n-- b_score fallback (no butterfly found)"); print(d.assign(nob=d.b_score==0).groupby("role").nob.sum())
for thr in (0.3, 0.5):
    e = d[d.h_score >= thr]
    print(f"\nh_score>={thr}: mimic {e[e.role=='mimic'].wrong.mean():.2f} n{(e.role=='mimic').sum()} rel {e[e.role=='relative'].wrong.mean():.2f} n{(e.role=='relative').sum()} CI {boot_diff(e).round(2)}")
# side-balanced reweight: average wrong over true sides equally within role
for ro, g in d.groupby("role"):
    print(ro, "side-balanced wrong", round(g.groupby("l1").wrong.mean().mean(), 2))
# leave-one-relative-taxon-out, and Callophrys (tail-less hairstreak) as the only control
for t in d[d.role=="relative"].taxon.unique():
    e = d[(d.role=="mimic") | (d.taxon == t)]
    print(f"control = {t} only: rel wrong {e[e.role=='relative'].wrong.mean():.2f}")
