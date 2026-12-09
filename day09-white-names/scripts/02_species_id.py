"""PREREG D: BioCLIP 2 zero-shot species ID on white vs normal photos, with controls run first.
plantcad2 env, CPU. Run from day09-white-names: python -s scripts/02_species_id.py -> results_d.json"""

import json
import os
import signal
import sys
from collections import Counter

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(1800)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np
import open_clip
import torch

SP5 = [
    "Sciurus carolinensis",
    "Turdus migratorius",
    "Buteo jamaicensis",
    "Passer domesticus",
    "Corvus brachyrhynchos",
]
SP8 = SP5 + ["Odocoileus virginianus", "Procyon lotor", "Tamias striatus"]
RNG = np.random.default_rng(20261207)

# label set and text embeddings
LS = json.load(open("data/labelset_d.json"))
names = sorted(LS)
if (
    os.path.exists("data/text_d.npy")
    and json.load(open("data/text_d_names.json")) == names
):
    T = np.load("data/text_d.npy")
else:
    model, _, _ = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip-2")
    tok = open_clip.get_tokenizer("hf-hub:imageomics/bioclip-2")
    model.eval()
    embs = []
    with torch.no_grad():
        for i in range(0, len(names), 128):
            chunk = names[i : i + 128]
            per = []
            for texts in (
                [f"a photo of {n}." for n in chunk],
                [f"a photo of {LS[n]['common']}." for n in chunk],
            ):
                e = model.encode_text(tok(texts)).float()
                per.append(torch.nn.functional.normalize(e, dim=-1))
            m = torch.nn.functional.normalize(per[0] + per[1], dim=-1)
            embs.append(m.numpy())
    T = np.concatenate(embs)
    np.save("data/text_d.npy", T)
    json.dump(names, open("data/text_d_names.json", "w"))
NI = {n: i for i, n in enumerate(names)}


def load(man_path, npz_path):
    Z = np.load(npz_path)
    ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
    man = [x for x in json.load(open(man_path)) if x["photo_id"] in ix]
    return man, Z["emb"][[ix[x["photo_id"]] for x in man]]


man, E = load("../day07-white-coats/data/manifest.json", "../day07-white-coats/data/emb.npz")
mb, Eb = load("../day07-white-coats/data/manifest_b.json", "../day07-white-coats/data/emb_b.npz")
L = json.load(open("../day07-white-coats/data/labels_b.json"))


def sets():
    S = {}
    for s in SP8:
        S[("normal", s)] = E[
            [i for i, x in enumerate(man) if x["label"] == 0 and x["species"] == s]
        ]
        S[("white_project", s)] = E[
            [i for i, x in enumerate(man) if x["label"] == 1 and x["species"] == s]
        ]
    for s in SP5:
        for lab, key in (("Y", "white"), ("N", "lookalike_normal")):
            S[(key, s)] = Eb[
                [
                    i
                    for i, x in enumerate(mb)
                    if x["species"] == s
                    and x["kind"] == "white"
                    and L[str(x["photo_id"])] == lab
                ]
            ]
    S[("melanistic", SP5[0])] = Eb[
        [
            i
            for i, x in enumerate(mb)
            if x["kind"] == "melanistic" and L[str(x["photo_id"])] == "Y"
        ]
    ]
    return S


S = sets()


def rank_of(Em, s):
    """Rank (0 = top) of the true species among all labels, per photo."""
    sim = Em @ T.T
    return (sim > sim[:, [NI[s]]]).sum(1)


R = {k: rank_of(v, k[1]) for k, v in S.items() if len(v)}


def acc(r, k=1):
    return float((r < k).mean())


def pooled_gap(Rn, Rw, boot=2000):
    g = np.mean([acc(Rn[s]) - acc(Rw[s]) for s in SP5])
    bs = []
    for _ in range(boot):
        bs.append(
            np.mean(
                [
                    acc(RNG.choice(Rn[s], len(Rn[s])))
                    - acc(RNG.choice(Rw[s], len(Rw[s])))
                    for s in SP5
                ]
            )
        )
    return float(g), [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]


Rn = {s: R[("normal", s)] for s in SP5}
Rw = {s: R[("white", s)] for s in SP5}

# controls
c1 = float(np.mean([acc(Rn[s]) for s in SP5]))
planted = {}
for s in SP5:
    others = np.concatenate([S[("normal", o)] for o in SP5 if o != s])
    planted[s] = rank_of(others[RNG.choice(len(others), len(Rw[s]), replace=False)], s)
c2 = pooled_gap(Rn, planted, boot=500)
allN = np.concatenate([S[("normal", s)] for s in SP8])
labs = np.concatenate([[s] * len(S[("normal", s)]) for s in SP8])
perm = RNG.permutation(labs)
c3 = float(
    np.mean([rank_of(allN[i : i + 1], perm[i])[0] == 0 for i in range(len(allN))])
)
ok = c1 >= 0.70 and c2[0] >= 0.50 and c2[1][0] > 0 and c3 <= 0.25

out = dict(
    n_labels=len(names),
    controls=dict(normal_top1=c1, planted_gap=c2, shuffled_top1=c3, pass_=ok),
)
if ok:
    g, ci = pooled_gap(Rn, Rw)
    v = (
        "WHITE HURTS"
        if g >= 0.10 and ci[0] > 0
        else "NO GAP"
        if ci[1] < 0.05
        else "UNCLEAR"
    )
    out.update(pooled_gap=g, ci=ci, verdict=v)
    out["by_species"] = {
        k[0] + "|" + k[1]: dict(n=len(r), top1=acc(r), top5=acc(r, 5))
        for k, r in R.items()
    }
    wrong = {}
    for s in SP5:
        sim = S[("white", s)] @ T.T
        top = [names[j] for j in sim.argmax(1)]
        wrong[s] = Counter(LS[t]["common"] for t in top if t != s).most_common(5)
    sim = S[("melanistic", SP5[0])] @ T.T
    wrong["melanistic squirrel"] = Counter(
        LS[names[j]]["common"] for j in sim.argmax(1) if names[j] != SP5[0]
    ).most_common(5)
    out["white_called"] = wrong
json.dump(out, open("results_d.json", "w"), indent=1)
print(
    json.dumps(
        {k: out[k] for k in out if k not in ("by_species", "white_called")}, indent=1
    )
)
if ok:
    for k, d in out["by_species"].items():
        print(f"{k:45s} n {d['n']:4d} top1 {d['top1']:.2f} top5 {d['top5']:.2f}")
    for s, w in out["white_called"].items():
        print(s, "->", w)
