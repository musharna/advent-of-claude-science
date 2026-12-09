"""PREREG I: shared linear adapter on BioCLIP 2 image embeddings, trained on atypical + normal photos; scored on
held-out species (5 folds), controls first. Inputs as 08_prompt_fix.py, minus text_h.
Run from day09-white-names: python -I scripts/06_adapter.py -> results_i.json"""

import json
import signal
import sys
from collections import Counter

import numpy as np
import torch

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)
torch.set_num_threads(4)
torch.manual_seed(20261210)
PILOT = "../day07-white-coats/"
LS = json.load(open("data/labelset_d.json"))
names = json.load(open("data/text_d_names.json"))
T = np.load("data/text_d.npy").astype(np.float32)
NI = {n: i for i, n in enumerate(names)}
AXES = ["white", "dead", "female", "tracks", "eggs", "bones"]
RNG = np.random.default_rng(20261210)
SP5 = [
    "Sciurus carolinensis",
    "Turdus migratorius",
    "Buteo jamaicensis",
    "Passer domesticus",
    "Corvus brachyrhynchos",
]


def emb_index(path):
    Z = np.load(path)
    return {int(p): e for p, e in zip(Z["photo_id"], Z["emb"])}


EMB = emb_index("data/emb_ef.npz")
EMB_P = emb_index(PILOT + "data/emb.npz")
EMB_B = emb_index(PILOT + "data/emb_b.npz")

# photo rows: (photo_id, user_id, species, embedding)
ATYP, NORM = {}, {}
for path, axes in (
    ("data/manifest_e.json", ("dead", "female")),
    ("data/manifest_f.json", ("tracks", "eggs", "bones")),
):
    for x in json.load(open(path)):
        if x["photo_id"] not in EMB:
            continue
        row = (x["photo_id"], x["user_id"], x["species"], EMB[x["photo_id"]])
        if x["kind"] == "normal":
            NORM.setdefault((x["axis"], x["species"]), []).append(row)
        elif x["kind"] == "atypical" and x["axis"] in axes:
            ATYP.setdefault((x["axis"], x["species"]), []).append(row)
for x in json.load(open(PILOT + "data/manifest.json")):
    if x["label"] == 0 and x["photo_id"] in EMB_P and x["species"] in NI:
        NORM.setdefault(("white", x["species"]), []).append(
            (x["photo_id"], x["user_id"], x["species"], EMB_P[x["photo_id"]])
        )
LB = json.load(open(PILOT + "data/labels_b.json"))
LOOK = []
for x in json.load(open(PILOT + "data/manifest_b.json")):
    if x["kind"] != "white" or x["species"] not in SP5 or x["photo_id"] not in EMB_B:
        continue
    row = (x["photo_id"], x["user_id"], x["species"], EMB_B[x["photo_id"]])
    lab = LB[str(x["photo_id"])]
    if lab == "Y":
        ATYP.setdefault(("white", x["species"]), []).append(row)
    elif lab == "N":
        LOOK.append(row)
KEYS = [k for k in sorted(ATYP) if len(ATYP[k]) >= 15 and k in NORM]
atyp_ids = {r[0] for v in ATYP.values() for r in v}
uniq = {}
for k in sorted(NORM):
    for r in NORM[k]:
        if r[0] not in atyp_ids:
            uniq.setdefault(r[0], r)
HARM = [uniq[p] for p in sorted(uniq)]
KEYS = [k for k in KEYS if k[0] in AXES]
TT = torch.tensor(T)


def emb(rows):
    return np.array([r[3] for r in rows], dtype=np.float32)


def truth(rows):
    return np.array([NI[r[2]] for r in rows])


def train(arows, alabels, nrows):
    """Shared residual adapter A; loss = mean CE over atypical + mean CE over normals."""
    Xa, ya = torch.tensor(emb(arows)), torch.tensor(alabels)
    Xn, yn = torch.tensor(emb(nrows)), torch.tensor(truth(nrows))
    A = torch.zeros(768, 768, requires_grad=True)
    opt = torch.optim.AdamW([A], lr=1e-3, weight_decay=0.1)
    ce = torch.nn.functional.cross_entropy
    for _ in range(300):
        opt.zero_grad()
        loss = sum(
            ce(100 * torch.nn.functional.normalize(X + X @ A, dim=-1) @ TT.T, y)
            for X, y in ((Xa, ya), (Xn, yn))
        )
        loss.backward()
        opt.step()
    return A.detach().numpy()


def predict(X, A=None):
    if A is not None:
        X = X + X @ A
        X = X / np.linalg.norm(X, axis=1, keepdims=True)
    return (X @ T.T).argmax(1)


def boot_gain(c0, c1, keys, n=2000):
    """Pooled mean over species of paired per-photo gains; bootstrap within species."""
    g = float(np.mean([c1[k].mean() - c0[k].mean() for k in keys]))
    draws = np.zeros(n)
    for k in keys:
        d = c1[k] - c0[k]
        draws += d[RNG.integers(0, len(d), (n, len(d)))].mean(1)
    draws /= len(keys)
    return g, [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def harm_stat(h0, h1, n=2000):
    d = h0 - h1
    bs = d[RNG.integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), [
        float(np.percentile(bs, 2.5)),
        float(np.percentile(bs, 97.5)),
    ]


Xt = {k: emb(ATYP[k]) for k in KEYS}
C0 = {k: (predict(Xt[k]) == NI[k[1]]).astype(float) for k in KEYS}
Xh, yh = emb(HARM), truth(HARM)
h0 = (predict(Xh) == yh).astype(float)
ALL_A = [(k, r) for k in KEYS for r in ATYP[k]]

# species folds
species = sorted({k[1] for k in KEYS} | {r[2] for r in HARM})
fold = dict(zip(species, RNG.permutation(len(species)) % 5))


def shuffled_map():
    m = {}
    for a in AXES:
        sp = [k[1] for k in KEYS if k[0] == a]
        while True:
            p = RNG.permutation(len(sp))
            if all(p[i] != i for i in range(len(sp))):
                break
        m.update({(a, s): sp[p[i]] for i, s in enumerate(sp)})
    return m


def heldout(label_of):
    """5-fold held-out-species run; label_of(key) -> training label species for atypical photos of that key."""
    C1, h1 = {}, np.zeros(len(HARM))
    for f in range(5):
        test_sp = {s for s in species if fold[s] == f}
        test_users = {r[1] for k, r in ALL_A if k[1] in test_sp} | {
            r[1] for r in HARM if r[2] in test_sp
        }
        tr = [
            (k, r) for k, r in ALL_A if k[1] not in test_sp and r[1] not in test_users
        ]
        trn = [r for r in HARM if r[2] not in test_sp and r[1] not in test_users]
        A = train([r for _, r in tr], [NI[label_of(k)] for k, _ in tr], trn)
        for k in KEYS:
            if k[1] in test_sp:
                C1[k] = (predict(Xt[k], A) == NI[k[1]]).astype(float)
        idx = np.array([i for i, r in enumerate(HARM) if r[2] in test_sp])
        h1[idx] = (predict(Xh[idx], A) == yh[idx]).astype(float)
        print(
            f"fold {f}: {len(test_sp)} species, train {len(tr)} atypical {len(trn)} normal",
            flush=True,
        )
    return C1, h1, A


# controls
A_in = train([r for _, r in ALL_A], [NI[k[1]] for k, _ in ALL_A], HARM)
C_in = {k: (predict(Xt[k], A_in) == NI[k[1]]).astype(float) for k in KEYS}
c_cap = {a: boot_gain(C0, C_in, [k for k in KEYS if k[0] == a], n=500) for a in AXES}
sm = shuffled_map()
C_sh, _, _ = heldout(lambda k: sm[k])
c_shuf = boot_gain(C0, C_sh, KEYS, n=500)
c_norm = float(h0.mean())
c_cap_after = {
    a: float(np.mean([C_in[k].mean() for k in KEYS if k[0] == a])) for a in AXES
}
ok = all(v >= 0.90 for v in c_cap_after.values()) and c_shuf[0] <= 0.05 and c_norm >= 0.60
out = dict(
    controls=dict(capacity=c_cap, capacity_after=c_cap_after, shuffled=c_shuf, normal_top1=c_norm, pass_=ok),
    n=dict(species=len(species), atypical=len(ALL_A), normal=len(HARM)),
)
print(json.dumps(out["controls"]), flush=True)

if ok:
    C1, h1, _ = heldout(lambda k: k[1])
    # held-out observers, same species (reported only)
    users = sorted({r[1] for _, r in ALL_A} | {r[1] for r in HARM})
    half = set(np.array(users)[RNG.permutation(len(users)) < len(users) // 2])
    tr = [(k, r) for k, r in ALL_A if r[1] in half]
    A_o = train(
        [r for _, r in tr], [NI[k[1]] for k, _ in tr], [r for r in HARM if r[1] in half]
    )
    C_o = {}
    for k in KEYS:
        m = np.array([r[1] not in half for r in ATYP[k]])
        if m.sum():
            C_o[k] = (C0[k][m], (predict(Xt[k][m], A_o) == NI[k[1]]).astype(float))
    mo = np.array([r[1] not in half for r in HARM])
    norm_acc = {
        k: float(h0[[i for i, r in enumerate(HARM) if r[2] == k[1]]].mean())
        for k in KEYS
    }
    out["axes"] = {}
    for a in AXES:
        ks = [k for k in KEYS if k[0] == a]
        g, ci = boot_gain(C0, C1, ks)
        gap = float(np.mean([norm_acc[k] - C0[k].mean() for k in ks]))
        v = (
            "FIXES"
            if g >= 0.10 and ci[0] > 0
            else "NO HELP"
            if ci[1] < 0.05
            else "UNCLEAR"
        )
        fixed_from = Counter()
        for k in ks:
            p0 = predict(Xt[k])
            for i in np.where((C0[k] == 0) & (C1[k] == 1))[0]:
                fixed_from[LS[names[p0[i]]]["common"]] += 1
        ko = [k for k in ks if k in C_o]
        out["axes"][a] = dict(
            verdict=v,
            gain=g,
            ci=ci,
            gap=gap,
            recovered=g / gap if gap > 0 else None,
            gain_heldout_observers=float(
                np.mean([C_o[k][1].mean() - C_o[k][0].mean() for k in ko])
            ),
            by_species={
                k[1]: dict(
                    n=len(ATYP[k]),
                    normal=norm_acc[k],
                    before=float(C0[k].mean()),
                    after=float(C1[k].mean()),
                )
                for k in ks
            },
            fixed_were_called=fixed_from.most_common(6),
        )
    hd, hci = harm_stat(h0, h1)
    hv = (
        "SAFE" if hci[1] < 0.02 else "HARMS" if hd >= 0.02 and hci[0] > 0 else "UNCLEAR"
    )
    lost = np.where((h0 == 1) & (h1 == 0))[0]
    ho = (predict(Xh[mo], A_o) == yh[mo]).astype(float)
    out["harm"] = dict(
        verdict=hv,
        drop=hd,
        ci=hci,
        before=c_norm,
        after=float(h1.mean()),
        gained=int(((h0 == 0) & (h1 == 1)).sum()),
        lost=len(lost),
        lost_species=Counter(HARM[i][2] for i in lost).most_common(10),
        heldout_observers_drop=float(h0[mo].mean() - ho.mean()),
    )
json.dump(out, open("results_i.json", "w"), indent=1)
for a, A in out.get("axes", {}).items():
    print(
        f"\n{a}: {A['verdict']} gain {A['gain']:.2f} {[round(c, 2) for c in A['ci']]} gap {A['gap']:.2f} "
        f"observers {A['gain_heldout_observers']:.2f}"
    )
    for s, d in A["by_species"].items():
        print(
            f"  {s:32s} n {d['n']:3d} normal {d['normal']:.2f} before {d['before']:.2f} after {d['after']:.2f}"
        )
    print("  fixed were called:", A["fixed_were_called"])
if "harm" in out:
    print("\nharm:", json.dumps(out["harm"]))
