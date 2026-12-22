"""Day 20's own C. purpurata coerulea arrow on coerulea vs the same species' alba/semialba (exploratory).
Rule fixed before running: species need >=5 photos from >=2 owners on both sides. "Separates blue from pale" =
A's 95% CI above .5 and A above the 95th percentile of shuffled-label arrows. Run from purpurata-forms:
python blue_vs_light.py FG_FEATS.npz OUT.json"""

import os
import sys

OUTP = sys.argv[2]
setup = open(f"{os.path.dirname(os.path.abspath(__file__))}/audit.py").read()
exec(setup[: setup.index("# ---------- 1. fair color baseline")])


def run(light, tag, fm="coerulea"):
    us = []
    for s in np.unique(sp):
        p = np.where((sp == s) & (form == fm))[0]
        n = np.where((sp == s) & np.isin(form, light))[0]
        if min(len(p), len(n)) >= 5 and min(len(np.unique(owner[p])), len(np.unique(owner[n]))) >= 2:
            us.append((s, p, n))
    feats_ = ("orchidclip", "bioclip2", "fg_raw", "fg_sqrt", "fg_scal", "hist_global")
    scs = {f: XT[f] @ DIR[f][fm] for f in feats_}
    scs["blueviolet_scalar"] = Z["te"][:, 578 + 5].astype(float)
    B = boot_delta(scs, us)
    q = perm_q("orchidclip", us, fm)
    o = {f: [round(A_of(scs[f], us), 3)] + [round(float(v), 3) for v in np.percentile(B[f], [2.5, 97.5])] for f in scs}
    o["shuffled_mean_q95"] = [round(float(q.mean()), 3), round(float(np.percentile(q, 95)), 3)]
    o["delta_vs"] = {
        f: [round(o["orchidclip"][0] - o[f][0], 3)]
        + [round(float(v), 3) for v in np.percentile(B["orchidclip"] - B[f], [2.5, 97.5])]
        for f in scs
        if f not in ("orchidclip", "bioclip2")
    }
    o["n"] = [len(us), int(sum(len(p) for _, p, _ in us)), int(sum(len(n) for _, _, n in us))]
    o["per_species"] = {s: round(auc(scs["orchidclip"][p], scs["orchidclip"][n]), 3) for s, p, n in us}
    OUTR[tag] = o
    print(tag, json.dumps(o), flush=True)


run(["alba", "semialba"], "coerulea_vs_light")
run(["alba"], "coerulea_vs_alba")
run(["semialba"], "coerulea_vs_semialba")
json.dump(OUTR, open(OUTP, "w"), indent=1)
