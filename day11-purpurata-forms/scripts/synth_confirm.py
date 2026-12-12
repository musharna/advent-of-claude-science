"""Harness check for score_confirm.py (no confirm photo used): fake confirm embeddings copied from Flickr rule-B rows.
planted: each confirm row gets a random Flickr photo with the same axis label (signal present);
null: each confirm row gets a random Flickr photo of its species, label ignored (no signal).
Usage: python -s scripts/synth_confirm.py {planted|null} out.npz"""
import csv, json, sys
import numpy as np
mode, outp = sys.argv[1], sys.argv[2]
man = list(csv.DictReader(open("data/manifest_U2b.csv"))); E = np.load("data/emb_U2b.npz")
RB = json.load(open("results/results_U2bB.json")); cap = np.load("results/results_U2bB_groups.npz")["capped"]
C = [r for r in csv.DictReader(open("data/confirm/manifest.tsv"), delimiter="\t") if r["path"]]
rng = np.random.default_rng(3)
pool = {}
for ax in RB["primary"]:
    for i in RB["primary"][ax]["_idx"]:
        pool.setdefault((ax, man[i][ax]), []).append(i)
sp = np.array([m["species"] for m in man])
src = []
for r in C:
    ax = {"purpurata": ("lipcolor", "petal"), "intermedia": ("icolor", "ipattern")}[r["taxon"]]
    cand = [pool.get((a, r[a]), []) for a in ax if r[a] and "|" not in r[a]]
    cand = [c for c in cand if c]
    if mode == "planted" and cand:
        src.append(rng.choice(cand[0]))
    else:
        src.append(rng.choice(np.where(cap & (sp == r["taxon"]))[0]))
src = np.array(src)
# amendment 1: histograms always come from a random same-species photo, so only the CLIP towers carry a planted label
rnd = np.array([rng.choice(np.where(cap & (sp == r["taxon"]))[0]) for r in C])
out = {k: E[k][src] for k in ("orchidclip", "bioclip2")} | {k: E[k][rnd] for k in ("hist_global", "hist_grid")}
out["id"] = np.array([r["path"][len("/mnt/c/advent-bulk/purpurata/"):-4] for r in C]); out["ok"] = np.ones(len(C), bool)
np.savez(outp, **out); print(mode, len(C))
