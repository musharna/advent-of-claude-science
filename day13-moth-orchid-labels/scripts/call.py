# Plastid maternal-line call per sample under PREREG.md rules.
# Input: data/table2.json (panel sites), counts/<run>.counts.tsv (pos A C G T), data/samples.tsv.
# Output: results/calls.tsv. Run: python -I scripts/call.py N_MIN
import csv
import json
import os
import sys

D = os.path.expanduser("~/advent-work/phal-identity")
MIN_READS = 3
MARGIN = 0.05
CLOSE = 0.05

T = json.load(open(f"{D}/data/table2.json"))
SITES = {int(k): v for k, v in T["sites"].items()}
FULL = [a for a in T["acc"] if not a.startswith("mk_")]
CLASS_A = {"NC_007499.1", "NC_025593.1", "OR753268.1"}


CLASS_B = {"wilsonii", "braceana", "stobartiana"}  # Amendment 1


def acc_class(a):
    if a in CLASS_A:
        return "A"
    name = T["names"][a]
    if "Ornithochilus yingjiangensis" in name:
        return "yingjiangensis"
    sp = name.split("Phalaenopsis ")[1].split()[0]
    return "B" if sp in CLASS_B else sp


ACC_CLASS = {a: acc_class(a) for a in FULL}
FULL_CLASSES = set(ACC_CLASS.values())


def label_class(label):
    w = label.split()
    if len(w) < 2 or w[1] in ("hybrid", "x", "sp."):
        return None
    if w[1] in ("aphrodite", "amabilis", "sanderiana"):
        return "A"
    return "B" if w[1] in CLASS_B else w[1]


def read_counts(path):
    cnt = {}
    for line in open(path):
        p, a, c, g, t = line.split()
        cnt[int(p)] = dict(zip("ACGT", map(int, (a, c, g, t))))
    return cnt


def discordance(cnt):
    res = {}
    for s in FULL:
        n = 0
        dis = 0.0
        for p, v in SITES.items():
            if s in v and p in cnt:
                d = sum(cnt[p].values())
                if d >= MIN_READS:
                    n += 1
                    dis += 1 - cnt[p][v[s]] / d
        res[s] = (dis / n if n else 1.0, n)
    return res


def classify(res, lab_class, n_min):
    best = min(FULL, key=lambda s: res[s][0])
    bdis, bn = res[best]
    bclass = ACC_CLASS[best]
    out = dict(best=best, best_class=bclass, best_dis=round(bdis, 4), best_n=bn)
    if lab_class is not None and lab_class in FULL_CLASSES:
        ldis = min(res[s][0] for s in FULL if ACC_CLASS[s] == lab_class)
        out["label_dis"] = round(ldis, 4)
        out["margin"] = round(ldis - bdis, 4)
    if bn < n_min:
        out["call"] = "NOT_CALLABLE"
    elif bdis > CLOSE:
        out["call"] = "NO_CLOSE_REF"
    elif lab_class is None:
        out["call"] = "UNLABELED"
    elif lab_class not in FULL_CLASSES:
        out["call"] = "UNTESTABLE_LABEL"
    elif bclass == lab_class:
        out["call"] = "MATCH"
    elif out["margin"] >= MARGIN:
        out["call"] = "MISMATCH"
    else:
        out["call"] = "UNCERTAIN"
    return out


if __name__ == "__main__":
    n_min = int(sys.argv[1])
    os.makedirs(f"{D}/results", exist_ok=True)
    rows = list(csv.DictReader(open(f"{D}/data/samples.tsv"), delimiter="\t"))
    cols = [
        "BioSample",
        "Run",
        "label",
        "strategy",
        "BioProject",
        "call",
        "best",
        "best_class",
        "best_dis",
        "best_n",
        "label_dis",
        "margin",
    ]
    with open(f"{D}/results/calls.tsv", "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            path = f"{D}/counts/{r['Run']}.counts.tsv"
            if not os.path.exists(path):
                o = dict(call="NO_DATA")
            else:
                o = classify(
                    discordance(read_counts(path)), label_class(r["label"]), n_min
                )
            r.update(o)
            f.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")
