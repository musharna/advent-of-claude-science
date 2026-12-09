"""PREREG P: are BioCLIP 2's wrong answers on white animals whiter species than on normal photos?
Whiteness = Day 7's white direction w on species text embeddings, as a percentile. Controls first.
Run from day09-white-names: python -I scripts/07_white_guesses.py -> results_p.json"""

import json
import signal
import sys
from collections import Counter

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(600)
import numpy as np

A = "../day07-white-coats/data/"
SP5 = [
    "Sciurus carolinensis",
    "Turdus migratorius",
    "Buteo jamaicensis",
    "Passer domesticus",
    "Corvus brachyrhynchos",
]
CTRL = [
    "Bubo scandiacus",
    "Ardea alba",
    "Egretta thula",
    "Cygnus olor",
    "Cygnus buccinator",
    "Cygnus columbianus",
    "Anser caerulescens",
    "Anser rossii",
    "Eudocimus albus",
    "Plectrophenax nivalis",
    "Pelecanus erythrorhynchos",
    "Ursus maritimus",
    "Oreamnos americanus",
    "Vulpes lagopus",
    "Grus americana",
    "Mycteria americana",
    "Pagophila eburnea",
    "Elanus leucurus",
    "Phaethon lepturus",
    "Phaethon rubricauda",
]
RNG = np.random.default_rng(20261209)
LS = json.load(open("data/labelset_d.json"))
names = json.load(open("data/text_d_names.json"))
T = np.load("data/text_d.npy")
NI = {n: i for i, n in enumerate(names)}
w = np.load(A + "w.npy").ravel()
score = T @ (w / np.linalg.norm(w))
pct = 100 * (np.argsort(np.argsort(score)) + 0.5) / len(score)  # 100 = whitest


def load(man_path, npz_path):
    Z = np.load(npz_path)
    ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
    man = [x for x in json.load(open(man_path)) if x["photo_id"] in ix]
    return man, Z["emb"][[ix[x["photo_id"]] for x in man]]


man, E = load(A + "manifest.json", A + "emb.npz")
mb, Eb = load(A + "manifest_b.json", A + "emb_b.npz")
L = json.load(open(A + "labels_b.json"))
groups = {}
for s in SP5:
    groups[("normal", s)] = E[
        [i for i, x in enumerate(man) if x["label"] == 0 and x["species"] == s]
    ]
    groups[("white", s)] = Eb[
        [
            i
            for i, x in enumerate(mb)
            if x["species"] == s
            and x["kind"] == "white"
            and L[str(x["photo_id"])] == "Y"
        ]
    ]
wrong = {}  # (group, species) -> array of label indices answered wrongly
acc = {}
for k, X in groups.items():
    top = (X @ T.T).argmax(1)
    acc[k] = float((top == NI[k[1]]).mean())
    wrong[k] = top[top != NI[k[1]]]


def diff(wa, wb, boot=2000):
    """Pooled mean percentile of wrong answers, white minus normal; bootstrap within species and group."""

    def stat(d):
        a = np.concatenate([pct[d[("white", s)]] for s in SP5])
        b = np.concatenate([pct[d[("normal", s)]] for s in SP5])
        return a.mean() - b.mean()

    d0 = {**{("white", s): wa[s] for s in SP5}, **{("normal", s): wb[s] for s in SP5}}
    bs = []
    for _ in range(boot):
        bs.append(
            stat(
                {
                    k: v[RNG.integers(0, len(v), len(v))] if len(v) else v
                    for k, v in d0.items()
                }
            )
        )
    return float(stat(d0)), [
        float(np.percentile(bs, 2.5)),
        float(np.percentile(bs, 97.5)),
    ]


out = {
    "acc": {f"{k[0]}|{k[1]}": v for k, v in acc.items()},
    "n_wrong": {f"{k[0]}|{k[1]}": len(v) for k, v in wrong.items()},
}
# control 1: score validity
c = np.array([NI[n] for n in CTRL])
rest = np.setdiff1d(np.arange(len(names)), c)
auc = float((score[c][:, None] > score[rest][None, :]).mean())
out["c1_auc"] = auc
print(
    f"control 1 AUC {auc:.3f} (need >= 0.80); control species percentiles: "
    + ", ".join(f"{LS[n]['common']} {pct[NI[n]]:.0f}" for n in CTRL)
)
# control 2: planted
WN = {s: wrong[("normal", s)] for s in SP5}
planted = {}
for s in SP5:
    v = WN[s].copy()
    h = RNG.choice(len(v), len(v) // 2, replace=False)
    v[h] = RNG.choice(c, len(h))
    planted[s] = v
out["c2"] = diff(planted, WN)
# control 3: null halves of normal wrong answers
ha, hb = {}, {}
for s in SP5:
    p = RNG.permutation(WN[s])
    ha[s], hb[s] = p[: len(p) // 2], p[len(p) // 2 :]
out["c3"] = diff(ha, hb)
ok = (
    auc >= 0.80
    and out["c2"][0] >= 10
    and out["c2"][1][0] > 0
    and out["c3"][1][0] <= 0 <= out["c3"][1][1]
)
print(
    "control 2 planted", out["c2"], " control 3 null", out["c3"], " controls pass:", ok
)
out["controls_pass"] = ok
if ok:
    d, ci = diff({s: wrong[("white", s)] for s in SP5}, WN)
    out["main"] = {
        "diff": d,
        "ci": ci,
        "verdict": "LEANS WHITE"
        if d >= 10 and ci[0] > 0
        else ("NO LEAN" if ci[1] < 5 else "UNCLEAR"),
    }
    top10 = lambda g: float(
        np.mean(np.concatenate([pct[wrong[(g, s)]] >= 90 for s in SP5]))
    )
    out["share_top10"] = {"white": top10("white"), "normal": top10("normal")}
    out["mean_pct"] = {
        g: float(np.concatenate([pct[wrong[(g, s)]] for s in SP5]).mean())
        for g in ("white", "normal")
    }
    out["lists"] = {}
    for s in SP5:
        for g in ("white", "normal"):
            cnt = Counter(names[i] for i in wrong[(g, s)])
            out["lists"][f"{g}|{s}"] = [
                (LS[n]["common"], k, round(float(pct[NI[n]])))
                for n, k in cnt.most_common(6)
            ]
    print(
        "MAIN",
        out["main"],
        "share in whitest 10%",
        out["share_top10"],
        "mean pct",
        out["mean_pct"],
    )
    for s in SP5:
        print(s, "acc normal %.2f white %.2f" % (acc[("normal", s)], acc[("white", s)]))
        for g in ("white", "normal"):
            print("  ", g, len(wrong[(g, s)]), out["lists"][f"{g}|{s}"])
json.dump(out, open("results_p.json", "w"), indent=1)
