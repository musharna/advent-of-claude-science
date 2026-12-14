# Per-reference-position base for each panel plastome (minimap2 asm20 PAF, --cs=long), variable sites,
# and pairwise differences. In: ref/panel_vs_ref.paf, ref/plastomes_raw.fa, ref/ref_noIRa.fa.
# Out: data/table.json (acc, names, species, sites {pos: {acc: base}}), data/pairdist.npz.
import json
import re
import signal
import sys

import numpy as np

signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2)))
signal.alarm(1800)
D = "/home/mjarnold/advent-work/dend-identity"
ref = "".join(
    l.strip() for l in open(f"{D}/ref/ref_noIRa.fa") if not l.startswith(">")
).upper()
L = len(ref)
names, species = {}, {}
for l in open(f"{D}/ref/plastomes_raw.fa"):
    if l.startswith(">"):
        a = l[1:].split()[0]
        names[a] = l[1:].strip()
        species[a] = l.split()[2]
code = {c: i + 1 for i, c in enumerate("ACGT")}  # 0 = not aligned / not a base
tab, sc = {}, {}
for l in open(f"{D}/ref/panel_vs_ref.paf"):
    f = l.rstrip("\n").split("\t")
    q, p, nm = f[0], int(f[7]), int(f[9])
    cs = [x for x in f[12:] if x.startswith("cs:Z:")][0][5:]
    arr = tab.setdefault(q, np.zeros(L, np.uint8))
    best = sc.setdefault(q, np.zeros(L, np.int32))
    for op, s in re.findall(r"([=:*+\-~])([A-Za-z0-9]+)", cs):
        if op == "=":
            for c in s.upper():
                if nm >= best[p]:
                    arr[p] = code.get(c, 0)
                    best[p] = nm
                p += 1
        elif op == "*":
            if nm >= best[p]:
                arr[p] = code.get(s[1].upper(), 0)
                best[p] = nm
            p += 1
        elif op == "-":
            for _ in s:
                if nm >= best[p]:
                    arr[p] = 0
                    best[p] = nm
                p += 1
acc = sorted(tab)
M = np.stack([tab[a] for a in acc])  # acc x L
cov = M > 0
mx = np.where(cov, M, 0).max(0)
mn = np.where(cov, M, 9).min(0)
var = np.where((mx > 0) & (mn < 9) & (mx != mn))[0]
print("panel", len(acc), "length", L, "variable sites", len(var))
V = M[:, var]
n = len(acc)
diff = np.zeros((n, n), np.int32)
both = np.zeros((n, n), np.int32)
for i in range(n):
    ci = V[i] > 0
    cj = V > 0
    b = ci & cj
    both[i] = b.sum(1)
    diff[i] = (b & (V != V[i])).sum(1)
np.savez(f"{D}/data/pairdist.npz", acc=np.array(acc), diff=diff, both=both)
B = "NACGT"
sites = {
    int(p): {a: B[V[i, k]] for i, a in enumerate(acc) if V[i, k]}
    for k, p in enumerate(var)
}
json.dump(
    {
        "acc": acc,
        "names": names,
        "species": {a: species[a] for a in acc},
        "sites": sites,
        "ref": ref,
    },
    open(f"{D}/data/table.json", "w"),
)
print(
    "covered positions per plastome: min",
    int(cov.sum(1).min()),
    "median",
    int(np.median(cov.sum(1))),
)
