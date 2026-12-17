# Audit T1b: gene check against a DB with no plastome-scale records (slen > 20 kb dropped, panel accs dropped).
# Rules: "bit" = confirm.py (top bitscore); "pid" = top identity among hits covering >= 80% of the shorter seq, >= 500 bp.
# Positive control: same pipeline on WGS MATCH runs of the called species must return their own label.
import os, signal, subprocess, sys, collections
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2))); signal.alarm(560)
sys.path.insert(0, "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/scripts")
import call
D = call.D; R = "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/results"
A = "/home/mjarnold/advent-work/audit-2026-12-16/day14-dendrobium-labels"
BIN = os.path.expanduser("~/miniconda3/envs/advent-mito/bin")
GENES = {"matK": (1718, 3253), "rbcL": (54634, 56106), "ycf1": (120713, 125922)}
panel = {l.split("\t")[0] for l in open(f"{R}/panel_clean.tsv").read().splitlines()[1:]}
fa = f"{A}/db/indep.fa"
if not os.path.exists(fa + ".ndb"):
    n = 0
    with open(fa, "w") as o:
        for rec in open(f"{D}/blastdb/dend_nt.fa").read().split(">")[1:]:
            h, s = rec.split("\n", 1)
            if h.split()[0] in panel or len(s.replace("\n", "")) > 20000: continue
            o.write(">" + rec); n += 1
    print("independent DB records:", n)
    subprocess.run([f"{BIN}/makeblastdb", "-in", fa, "-dbtype", "nucl", "-out", fa], check=True, capture_output=True)

def sp(t):
    w = t.split()
    if "Dendrobium" not in w or w.index("Dendrobium") + 1 >= len(w): return None
    s = call.label_name("Dendrobium " + w[w.index("Dendrobium") + 1])
    return None if s in ("UNLABELED", "AMBIGUOUS") else s

def tops(q, db):
    r = subprocess.run([f"{BIN}/blastn", "-db", db, "-task", "megablast", "-query", q, "-max_target_seqs", "500",
        "-outfmt", "6 bitscore pident length qlen slen stitle"], capture_output=True, text=True, timeout=300, check=True)
    H = [(float(h[0]), float(h[1]), int(h[2]), int(h[3]), int(h[4]), sp(h[5])) for h in (l.split("\t") for l in r.stdout.strip().split("\n") if l)]
    H = [h for h in H if h[5]]
    out = {}
    if H:
        t = max(h[0] for h in H); out["bit"] = {h[5] for h in H if h[0] == t}
    P = [h for h in H if h[2] >= 500 and h[2] >= 0.8 * min(h[3], h[4])]
    if P:
        t = max(h[1] for h in P); out["pid"] = {h[5] for h in P if h[1] == t}
    return out

def check(run, lab, called, qdir):
    res = {}
    for g in GENES:
        q = f"{qdir}/{run}.{g}.fa"
        if not os.path.exists(q): continue
        for rule, s in tops(q, fa).items():
            res.setdefault(rule, []).append((g, "C" if called in s and lab not in s else "N", ",".join(sorted(x.split()[1] for x in s))))
    agg = {k: ("CONFIRMED" if all(v[1] == "C" for v in vs) else "NOT") for k, vs in res.items()}
    return agg, res

def mkcons(run):
    out = f"{A}/cons/{run}.cons"; os.makedirs(f"{A}/cons", exist_ok=True)
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        subprocess.run([f"{D}/scripts/cons.sh", f"{D}/bam/{run}.bam", out], check=True, timeout=300)
    cons = {int(p): b for p, b in (l.split() for l in open(out))}
    for g, (a, b) in GENES.items():
        seq = "".join(cons.get(p - 1, "N") for p in range(a, b + 1))
        if 1 - seq.count("N") / len(seq) >= 0.5: open(f"{A}/cons/{run}.{g}.fa", "w").write(f">{run}_{g}\n{seq}\n")

hdr = open(f"{R}/calls.tsv").readline().rstrip("\n").split("\t")
rows = [dict(zip(hdr, l.split("\t"))) for l in open(f"{R}/calls.tsv").read().splitlines()[1:]]
mm = [r for r in rows if r["call"] == "MISMATCH"]
# positive controls: best-covered WGS MATCH run of each called species; "lab" set to the mismatch label it was confused with
ctrl = {}
for r in mm:
    c = r["best"]
    if c in ctrl: continue
    m = [x for x in rows if x["call"] == "MATCH" and x["label"] == c and x["strategy"] == "WGS" and os.path.exists(f"{D}/bam/{x['run']}.bam")]
    if m: ctrl[c] = (max(m, key=lambda x: int(x["n_cov"]))["run"], r["label"])
print("== positive controls (true species = MATCH label; decoy = a mismatch label) ==")
pc = collections.Counter()
for c, (run, decoy) in ctrl.items():
    mkcons(run); agg, res = check(run, decoy, c, f"{A}/cons")
    for k, v in agg.items(): pc[(k, v)] += 1
    print(run, c.split()[1], agg, res.get("pid"))
print("controls:", dict(pc))
print("== 24 MISMATCH ==")
cnt = collections.Counter()
for r in mm:
    agg, res = check(r["run"], r["label"], r["best"], f"{R}/confirm")
    for k, v in agg.items(): cnt[(k, v)] += 1
    print(r["run"], r["label"].split()[1], "->", r["best"].split()[1], agg, res.get("pid"))
print("mismatch:", dict(cnt))
