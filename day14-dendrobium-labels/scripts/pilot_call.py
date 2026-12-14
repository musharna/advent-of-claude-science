# Pilot caller: discordance per OK panel record, then a pairwise test at diagnostic sites between the best record
# and the label species' best record (fraction of reads carrying the label allele, f_label).
# In: data/table.json, results/panel_clean.tsv, data/pilot_runs.tsv, counts/<run>.counts.tsv
# Out: results/pilot_calls.tsv. Run: python -I scripts/pilot_call.py
import json
import signal
import sys

signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2)))
signal.alarm(1800)
D = "/home/mjarnold/advent-work/dend-identity"
MIN = 3
t = json.load(open(f"{D}/data/table.json"))
sites = {int(k): v for k, v in t["sites"].items()}
st = [
    l.split("\t") for l in open(f"{D}/results/panel_clean.tsv").read().splitlines()[1:]
]
ok = [r[0] for r in st if r[2] == "OK"]
sp = {r[0]: r[1] for r in st}


def load(path):
    cnt = {}
    for l in open(path):
        p, a, c, g, tt = l.split()
        x = dict(zip("ACGT", map(int, (a, c, g, tt))))
        if sum(x.values()) >= MIN:
            cnt[int(p)] = x
    return cnt


def pair(cnt, a, b):
    # reads carrying b's allele / reads carrying a's or b's allele, at sites where a and b differ
    num = den = n = 0
    for p, x in cnt.items():
        v = sites.get(p)
        if v and a in v and b in v and v[a] != v[b]:
            y, z = x[v[a]], x[v[b]]
            if y + z >= MIN:
                num += z
                den += y + z
                n += 1
    return (num / den if den else None), n


def call(cnt, label):
    res = {}
    for s in ok:
        n = dis = 0
        for p, x in cnt.items():
            v = sites.get(p)
            if v and s in v:
                n += 1
                dis += 1 - x[v[s]] / sum(x.values())
        res[s] = (dis / n if n else 1.0, n)
    rk = sorted(ok, key=lambda s: res[s][0])
    b = rk[0]
    nxt = next(s for s in rk if sp[s] != sp[b])
    lab = [s for s in rk if sp[s] == label]
    out = dict(
        best=sp[b],
        best_acc=b,
        best_dis=round(res[b][0], 4),
        n_cov=res[b][1],
        next_sp=sp[nxt],
        next_dis=round(res[nxt][0], 4),
    )
    f, n = pair(cnt, b, nxt)
    out.update(f_next=None if f is None else round(f, 3), n_next=n)
    if lab:
        l = lab[0]
        out.update(label_dis=round(res[l][0], 4))
        if sp[b] != label:
            f, n = pair(cnt, b, l)
            out.update(f_label=None if f is None else round(f, 3), n_label=n)
    return out


if __name__ == "__main__":
    runs = [
        l.split("\t") for l in open(f"{D}/data/pilot_runs.tsv").read().splitlines()[1:]
    ]
    cols = [
        "run",
        "label",
        "strategy",
        "best",
        "best_dis",
        "n_cov",
        "label_dis",
        "f_label",
        "n_label",
        "next_sp",
        "next_dis",
        "f_next",
        "n_next",
        "best_acc",
    ]
    with open(f"{D}/results/pilot_calls.tsv", "w") as o:
        o.write("\t".join(cols) + "\n")
        for r in runs:
            try:
                cnt = load(f"{D}/counts/{r[0]}.counts.tsv")
            except FileNotFoundError:
                continue
            c = call(cnt, r[1]) if cnt else {}
            c.update(run=r[0], label=r[1], strategy=r[2])
            o.write("\t".join(str(c.get(k, "")) for k in cols) + "\n")
