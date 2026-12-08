"""Scores for the visuals: every test photo (off-project Y white/black, pilot normals) on w and b, centered on
the species' normal median. Run from the albino-pilot dir with the plantcad2 env -> coat-direction/data/scores.json"""
import json, sys
import numpy as np
sys.path.insert(0, "scripts")
from lib import observer_split, auc

def load(mp, zp):
    Z = np.load(zp); ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
    m = [x for x in json.load(open(mp)) if x["photo_id"] in ix]
    return m, Z["emb"][[ix[x["photo_id"]] for x in m]]

w, b = np.load("data/w.npy"), np.load("data/b.npy")
man, E = load("data/manifest.json", "data/emb.npz")
bi = [i for i, x in enumerate(man) if x["group"] == "build"]
A = observer_split(np.array([man[i]["user_id"] for i in bi]))
halfA = {man[i]["photo_id"] for i, a in zip(bi, A) if a}
L = json.load(open("data/labels_b.json"))
mb, Eb = load("data/manifest_b.json", "data/emb_b.npz")
SP = ["Sciurus carolinensis", "Turdus migratorius", "Buteo jamaicensis", "Passer domesticus", "Corvus brachyrhynchos"]
rows = []
for x, e in zip(man, E):
    if x["label"] == 0 and x["species"] in SP and x["photo_id"] not in halfA:
        rows.append(dict(x, set="normal", w=float(e @ w), b=float(e @ b)))
for x, e in zip(mb, Eb):
    if L[str(x["photo_id"])] == "Y":
        rows.append(dict(x, set=x["kind"], w=float(e @ w), b=float(e @ b)))
for s in SP:
    nr = [r for r in rows if r["species"] == s and r["set"] == "normal"]
    mw, mbb = np.median([r["w"] for r in nr]), np.median([r["b"] for r in nr])
    for r in rows:
        if r["species"] == s:
            r["wc"], r["bc"] = r["w"] - mw, r["b"] - mbb
    sub = [r for r in rows if r["species"] == s and r["set"] in ("normal", "white")]
    print(s, len(sub), "AUC", round(auc([r["wc"] for r in sub], [r["set"] == "white" for r in sub]), 3))
json.dump(rows, open("/home/mjarnold/advent-work/coat-direction/data/scores.json", "w"))
print(len(rows), "rows")
