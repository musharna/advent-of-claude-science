"""Per-photo held-out predictions behind results_confirm.json (lip color; OrchidCLIP and global histogram), for the
Day 11 animation. Refits exactly as score_confirm.py and asserts the confusion counts match the scored run.
Usage: python -s scripts/preds_confirm.py data/emb_confirm.npz results/preds_confirm_lipcolor.csv"""

import collections
import csv
import json
import sys

src = open("scripts/score_confirm.py").read()
exec(src.split("src = np.array")[0])  # imports, data, fit(), ba()
RC = json.load(open("results/results_confirm.json"))["axes"]["lipcolor"]
ax, sp = "lipcolor", "purpurata"
tr = np.array(RB["primary"][ax]["_idx"])
ytr = np.array([man[i][ax] for i in tr])
ev = RC["eval_classes"]
te = np.array(
    [
        i
        for i, r in enumerate(C)
        if r["in_confirm"] == "1" and r["taxon"] == sp and r[ax] in ev
    ],
    int,
)
yte = np.array([C[i][ax] for i in te])
assert len(te) == RC["n"], (len(te), RC["n"])
P = {}
for f in ("orchidclip", "hist_global"):
    P[f] = fit(E[f][tr], ytr, G[tr])[0](EC[f][te])
    got = {k: dict(collections.Counter(P[f][yte == k])) for k in ev}
    assert got == RC[f]["confusion"], (f, got, RC[f]["confusion"])
    print(f, round(ba(yte, P[f], ev), 3), "matches results_confirm.json", flush=True)
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["photo_id", "source", "plant_id", "judged", "pred_histogram", "pred_orchidclip"])
    for j, i in enumerate(te):
        w.writerow([C[i]["photo_id"], C[i]["source"], C[i]["plant_id"], yte[j], P["hist_global"][j], P["orchidclip"][j]])
