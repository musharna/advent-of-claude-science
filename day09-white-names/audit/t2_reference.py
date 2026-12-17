"""Test 2: PREREG Q white reference under fairer conditions.
(a) positive control: published gain and normal cost via 08's own predict(); (b) cost on WHITE photos of other species
(project whites of deer, raccoon, chipmunk, salamander) -- the published cost set has only normal photos;
(c) new-source test: day 7 project whites of the 5 species (not the off-project set R is built from);
(d) gain over a range-plausible label set (contiguous-US >=10 obs). Run with cwd = day09 repo; argv[1] = out dir."""

import json
import signal
import sys

import numpy as np

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
OUT = sys.argv[1]
src = open("scripts/08_white_reference.py").read().split("C0, C1, CS, CR, CN")[0]
G = {"__name__": "audit"}
exec(src, G)  # loads data via 06 (which resets the alarm), defines refs/predict
signal.alarm(540)
T, NI, names, LS, SP5, HARM = (G[k] for k in ("T", "NI", "names", "LS", "SP5", "HARM"))
EMB_P, PILOT, CACHE, WH, NO = (
    G["EMB_P"],
    "../day07-white-coats/",
    G["CACHE"],
    G["WH"],
    G["NO"],
)
U = {r[1] for s in SP5 for r in WH[s] + NO[s]}
canon = lambda u: (
    u if u in U else -1
)  # refs(u) depends on u only through rows by u; -1 matches no row
predict = lambda x, u, **kw: G["predict"](x, canon(u), **kw)
# positive control: published white gain .0846 and normal after .8113
C0 = {
    s: np.array([int((r[3] @ T.T).argmax()) == NI[s] for r in WH[s]], float)
    for s in SP5
}
C1 = {s: np.array([predict(r[3], r[1]) == NI[s] for r in WH[s]], float) for s in SP5}
yh0 = np.array([NI[r[2]] for r in HARM])
out = {
    "positive_control": dict(
        gain=round(float(np.mean([C1[s].mean() - C0[s].mean() for s in SP5])), 4),
        normal_before=round(
            float(np.mean([int((r[3] @ T.T).argmax()) for r in HARM] == yh0)), 4
        ),
        normal_after=round(
            float(np.mean(np.array([predict(r[3], r[1]) for r in HARM]) == yh0)), 4
        ),
    )
}
print(out, flush=True)
L48 = json.load(
    open(
        "/home/mjarnold/advent-work/audit-2026-12-16/day09-white-names/data/l48_counts.json"
    )
)
MASK = np.array([L48.get(n, 0) >= 10 for n in names])
TI = np.array([NI[s] for s in SP5])


def predict_m(x, u):
    """predict() with the text scores restricted to MASK (reference route unchanged)."""
    predict(x, u)  # fills CACHE
    R, off = CACHE[(canon(u), id(WH))]
    z = x @ T.T
    z[~MASK] = -9
    r = R @ x - off
    j = int(np.argmax(r))
    return int(TI[j]) if r[j] > z.max() else int(z.argmax())


def base_m(x):
    z = x @ T.T
    z[~MASK] = -9
    return int(z.argmax())


man = [
    x
    for x in json.load(open(PILOT + "data/manifest.json"))
    if x["photo_id"] in EMB_P and x["label"] == 1
]
# (b) white photos of other species
oth = {}
for x in man:
    if x["species"] in SP5 or x["species"] not in NI:
        continue
    e = EMB_P[x["photo_id"]]
    p0 = int((e @ T.T).argmax())
    p1 = predict(e, x["user_id"])
    d = oth.setdefault(
        x["species"], dict(n=0, right_before=0, right_after=0, pulled_to_ref=0)
    )
    d["n"] += 1
    d["right_before"] += p0 == NI[x["species"]]
    d["right_after"] += p1 == NI[x["species"]]
    d["pulled_to_ref"] += p1 != p0 and p1 in TI
out["other_species_whites"] = {
    k: {a: int(b) for a, b in v.items()} for k, v in oth.items()
}
# naturally white species' normals inside the published cost set
nat = {}
for r in HARM:
    if r[2] in (
        "Ardea alba",
        "Egretta thula",
        "Cygnus olor",
        "Lepus americanus",
        "Vulpes lagopus",
    ):
        p0 = int((r[3] @ T.T).argmax())
        p1 = predict(r[3], r[1])
        d = nat.setdefault(r[2], [0, 0, 0])
        d[0] += 1
        d[1] += p0 == NI[r[2]]
        d[2] += p1 == NI[r[2]]
out["white_species_normals_n_before_after"] = nat
# (c) project whites of the 5 species (new source), observer left out of R via predict(u)
newsrc = {}
for s in SP5:
    rows = [x for x in man if x["species"] == s]
    X = np.array([EMB_P[x["photo_id"]] for x in rows])
    b = (X @ T.T).argmax(1) == NI[s]
    a = np.array([predict(e, x["user_id"]) == NI[s] for e, x in zip(X, rows)])
    newsrc[s] = dict(
        n=len(rows), before=round(float(b.mean()), 3), after=round(float(a.mean()), 3)
    )
newsrc["pooled_gain"] = round(
    float(np.mean([newsrc[s]["after"] - newsrc[s]["before"] for s in SP5])), 3
)
out["project_whites_5sp"] = newsrc
# (d) incremental gain over a range-plausible label set, on the published 231 white + 6,344 normal photos
rm = {}
for s in SP5:
    rows = WH[s]
    b0 = np.mean([int((r[3] @ T.T).argmax()) == NI[s] for r in rows])
    bm = np.mean([base_m(r[3]) == NI[s] for r in rows])
    am = np.mean([predict_m(r[3], r[1]) == NI[s] for r in rows])
    rm[s] = [round(float(b0), 3), round(float(bm), 3), round(float(am), 3)]
rm["pooled_orig_mask_maskref"] = [
    round(float(np.mean([rm[s][i] for s in SP5])), 3) for i in range(3)
]
yh = np.array([NI[r[2]] for r in HARM])
hm0 = np.mean([base_m(r[3]) for r in HARM] == yh)
hm1 = np.mean(np.array([predict_m(r[3], r[1]) for r in HARM]) == yh)
rm["normals_mask_before_after"] = [round(float(hm0), 4), round(float(hm1), 4)]
out["range_mask"] = rm
json.dump(out, open(f"{OUT}/t2_out.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
