"""Per-photo OrchidCLIP scores along each C. purpurata form direction, for the Day 20 figures and video.
Reuses score_transfer.py's direction code; asserts the per-form A reproduces results/transfer_real.json.
Usage (from ~/advent-work/purpurata-forms): python -s transfer/day20/photo_scores.py OUT.csv"""

import csv
import json
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(600)

out = sys.argv[1]
sys.argv = [
    "score_transfer.py",
    "transfer/data/emb_transfer.npz",
    "transfer/data/manifest.csv",
    "/dev/null",
    "real",
]
# run only the definitions + test-side setup: stop before the expensive bootstrap/permutation section
src = open("transfer/score_transfer.py").read()
cut = src.index("units = sorted(")
ns = {}
exec(
    compile(
        src[:cut] + src[cut:].split("\ndef boot")[0], "score_transfer_head", "exec"
    ),
    ns,
)
T, XT, D, MAP, sp, form = ns["T"], ns["XT"], ns["D"], ns["MAP"], ns["sp"], ns["form"]
ref = json.load(open("transfer/results/transfer_real.json"))["forms"]
lab = {r["id"]: r for r in csv.DictReader(open("transfer/data/labels.csv"))}
OPEN = {"4", "5", "9", "10"}  # CC BY, CC BY-SA, CC0, public domain: names kept only for these
forms = [f for f in MAP if D["orchidclip"][0][f] is not None]
S = {f: XT["orchidclip"] @ D["orchidclip"][0][f] for f in forms}
for f, o in ref.items():
    a = ns["form_auc"](S[f], f, o["species"])
    assert abs(a - o["orchidclip"]["A"]) < 1e-9, (f, a, o["orchidclip"]["A"])
print("A reproduced for", sorted(ref))
with open(out, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(
        ["id", "flickr_id", "species", "form", "license", "ownername", "title"]
        + [f"s_{f}" for f in forms]
    )
    for i, t in enumerate(T):
        l = lab.get(t["flickr_id"], {})
        w.writerow(
            [
                t["id"],
                t["flickr_id"],
                sp[i],
                form[i],
                t["license"],
                l.get("ownername", "") if t["license"] in OPEN else "",
                l.get("title", "") if t["license"] in OPEN else "",
            ]
            + [f"{S[f][i]:.6f}" for f in forms]
        )
print("wrote", out, len(T))

# training side: the 1,839 C. purpurata lip-color rows, scored along the same directions
# (minus the purpurata group-balanced mean, so 0 = the average purpurata photo)
man, E, IDX = ns["man"], ns["E"], ns["IDX"]
XP = ns["l2"](E["orchidclip"].astype("float64"))
m = D["orchidclip"][1]
out2 = out.replace(".csv", "_purpurata.csv")
with open(out2, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "lipcolor", "license", "ownername"] + [f"s_{f}" for f in forms])
    for i in IDX["lipcolor"]:
        w.writerow(
            [man[i]["id"], man[i]["lipcolor"], man[i]["license"], man[i]["ownername"] if man[i]["license"] in OPEN else ""]
            + [f"{(XP[i] - m) @ D['orchidclip'][0][f]:.6f}" for f in forms]
        )
print("wrote", out2, len(IDX["lipcolor"]))
