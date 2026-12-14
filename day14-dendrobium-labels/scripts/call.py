# Dendrobium caller (PREREG.md): discordance against every OK panel record, the pairwise f_label test, call classes.
# In: data/table.json, results/panel_clean.tsv, data/names.tsv, data/linked.tsv, counts/<run>.counts.tsv.
# Imported by controls.py and call_all.py.
import json

import numpy as np

D = "/home/mjarnold/advent-work/dend-identity"
MIN = 3  # reads per site
MAX_DIS = 0.02
MIN_DIAG = 100
MAX_F = 0.10  # Amendment 1

_t = json.load(open(f"{D}/data/table.json"))
POS = np.array(sorted(int(k) for k in _t["sites"]))
IDX = {p: i for i, p in enumerate(POS)}
ACC = list(_t["acc"])
_ai = {a: i for i, a in enumerate(ACC)}
B = np.full((len(ACC), len(POS)), 4, np.uint8)  # 4 = no base
for p, v in _t["sites"].items():
    for a, b in v.items():
        if b in "ACGT":
            B[_ai[a], IDX[int(p)]] = "ACGT".index(b)

ACCEPTED = {}
for l in open(f"{D}/data/names.tsv"):
    if not l.startswith(("#", "epithet")):
        e, a = l.split("\t")[:2]
        ACCEPTED[e] = a
LINKED = set()
for l in open(f"{D}/data/linked.tsv").read().splitlines()[1:]:
    a, b = l.split("\t")[:2]
    LINKED |= {(a, b), (b, a)}

_st = [
    l.split("\t") for l in open(f"{D}/results/panel_clean.tsv").read().splitlines()[1:]
]
# Amendment 1: a GBIF synonym is merged only if its OK records are nearer its accepted species than any other
_z = np.load(f"{D}/data/pairdist.npz")
_pd = _z["diff"] / np.maximum(_z["both"], 1)
_zi = {a: i for i, a in enumerate(_z["acc"])}
_okst = [r for r in _st if r[2] == "OK"]
KEPT = {}
for e, a in list(ACCEPTED.items()):
    if a in ("AMBIGUOUS", f"Dendrobium {e}"):
        continue
    mine = [_zi[r[0]] for r in _okst if r[1] == e]
    if not mine:
        continue
    near = {}
    for r in _okst:
        if r[1] != e:
            g = ACCEPTED.get(r[1], r[1])
            near[g] = min(near.get(g, 9.0), float(_pd[mine, _zi[r[0]]].min()))
    if a in near and min(near, key=near.get) != a:
        KEPT[e] = a
        ACCEPTED[e] = f"Dendrobium {e}"
SP = {r[0]: ACCEPTED[r[1]] for r in _st if r[1] in ACCEPTED}
OK = [
    _ai[r[0]] for r in _st if r[2] == "OK" and SP.get(r[0], "AMBIGUOUS") != "AMBIGUOUS"
]


def label_name(sci):
    # SRA ScientificName -> accepted name, or UNLABELED (genus only, hybrids) / AMBIGUOUS
    w = sci.split()
    if len(w) != 2 or w[0] != "Dendrobium" or w[1] in ("sp.", "hybrid", "x"):
        return "UNLABELED"
    return ACCEPTED.get(w[1], f"Dendrobium {w[1]}")


def read_counts(path):
    C = np.zeros((len(POS), 4), np.int64)
    for l in open(path):
        p, *x = l.split()
        i = IDX.get(int(p))
        if i is not None:
            C[i] = list(map(int, x))
    C[C.sum(1) < MIN] = 0
    return C


def discordance(C, recs):
    has = C.sum(1) > 0
    F = np.zeros((has.sum(), 5))
    F[:, :4] = C[has] / C[has].sum(1, keepdims=True)
    Bk = B[recs][:, has]
    cov = Bk < 4
    G = F[np.arange(Bk.shape[1])[None, :], Bk]
    n = cov.sum(1)
    dis = np.where(n > 0, ((1 - G) * cov).sum(1) / np.maximum(n, 1), 1.0)
    return dis, n


def pair(C, a, b):
    # reads with b's allele / reads with a's or b's allele, at sites where records a and b differ
    m = (B[a] < 4) & (B[b] < 4) & (B[a] != B[b])
    s = np.nonzero(m)[0]
    y, z = C[s, B[a, s]], C[s, B[b, s]]
    k = y + z >= MIN
    den = (y + z)[k].sum()
    return (z[k].sum() / den if den else None), int(k.sum())


def pair_fixed(C, recs, spb, spl):
    # Amendment 1: label-allele fraction at sites fixed within both species' records and different between them
    Xb = B[[r for r in recs if SP[ACC[r]] == spb]]
    Xl = B[[r for r in recs if SP[ACC[r]] == spl]]
    m = (Xb < 4).all(0) & (Xb == Xb[0]).all(0) & (Xl < 4).all(0) & (Xl == Xl[0]).all(0)
    s = np.nonzero(m & (Xb[0] != Xl[0]))[0]
    y, z = C[s, Xb[0, s]], C[s, Xl[0, s]]
    k = y + z >= MIN
    den = (y + z)[k].sum()
    return (z[k].sum() / den if den else None), int(k.sum())


def classify(C, label, n_min, exclude=()):
    recs = [r for r in OK if ACC[r] not in exclude]
    sp = [SP[ACC[r]] for r in recs]
    dis, n = discordance(C, recs)
    o = np.argsort(dis, kind="stable")
    b = o[0]
    out = dict(
        best=sp[b],
        best_acc=ACC[recs[b]],
        best_dis=round(float(dis[b]), 4),
        n_cov=int(n[b]),
    )
    nxt = next((i for i in o if sp[i] != sp[b]), None)
    if nxt is not None:
        f, k = pair(C, recs[b], recs[nxt])
        out.update(
            next_sp=sp[nxt], next_dis=round(float(dis[nxt]), 4), f_next=f, n_next=k
        )
    if n[b] == 0 or n[b] < n_min:
        return dict(out, call="NOT_CALLABLE")
    if dis[b] > MAX_DIS:
        return dict(out, call="NO_CLOSE_REF")
    if label in ("UNLABELED", "AMBIGUOUS"):
        return dict(out, call=label)
    lab = [i for i in o if sp[i] == label]
    if not lab:
        return dict(out, call="UNTESTABLE")
    out.update(label_dis=round(float(dis[lab[0]]), 4))
    if sp[b] == label:
        return dict(out, call="MATCH")
    f, k = pair_fixed(C, recs, sp[b], label)
    out.update(f_label=f, n_label=k)
    if k >= MIN_DIAG and f is not None and f <= MAX_F and sp.count(sp[b]) >= 2:
        return dict(out, call="LINKED" if (label, sp[b]) in LINKED else "MISMATCH")
    return dict(out, call="UNCERTAIN")
