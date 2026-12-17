# Audit T1: re-run the day-14 gene check (confirm.py logic) on the shipped consensus FASTAs,
# (a) full DB = positive control vs shipped verdicts; (b) DB without any complete plastome (panel source).
import os, signal, subprocess, sys, collections
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2))); signal.alarm(540)
sys.path.insert(0, "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/scripts")
import call  # names only (loads table.json read-only)
D = call.D; R = "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/results"
A = "/home/mjarnold/advent-work/audit-2026-12-16/day14-dendrobium-labels"
BIN = os.path.expanduser("~/miniconda3/envs/advent-mito/bin")
panel = {l.split("\t")[0] for l in open(f"{R}/panel_clean.tsv").read().splitlines()[1:]}
# build no-plastome DB
fa = f"{A}/db/nogenome.fa"
if not os.path.exists(fa + ".nsq") and not os.path.exists(fa + ".ndb"):
    os.makedirs(f"{A}/db", exist_ok=True)
    keep = kept = 0
    with open(fa, "w") as o:
        for rec in open(f"{D}/blastdb/dend_nt.fa").read().split(">")[1:]:
            h = rec.split("\n", 1)[0]
            acc = h.split()[0]
            if "complete genome" in h or acc in panel:
                continue
            o.write(">" + rec); kept += 1
    print("records kept (no complete plastome, not in panel):", kept)
    subprocess.run([f"{BIN}/makeblastdb", "-in", fa, "-dbtype", "nucl", "-out", fa], check=True, capture_output=True)

def hit_species(t):
    w = t.split()
    if "Dendrobium" not in w: return None
    i = w.index("Dendrobium")
    if i + 1 >= len(w): return None
    s = call.label_name("Dendrobium " + w[i + 1])
    return None if s in ("UNLABELED", "AMBIGUOUS") else s

def verdict(q, db, lab, called):
    r = subprocess.run([f"{BIN}/blastn", "-db", db, "-task", "megablast", "-query", q, "-max_target_seqs", "500",
                        "-outfmt", "6 bitscore pident stitle"], capture_output=True, text=True, timeout=600, check=True)
    typed = [(float(h[0]), h[2], hit_species(h[2])) for h in (l.split("\t") for l in r.stdout.strip().split("\n") if l) if hit_species(h[2])]
    if not typed: return "NO_HIT", ""
    top = max(s for s, _, _ in typed); tops = sorted({c for s, _, c in typed if s == top})
    return ("CONFIRMED" if called in tops and lab not in tops else "NOT_CONFIRMED"), ",".join(x.replace("Dendrobium ", "") for x in tops)

mm = [l.split("\t") for l in open(f"{R}/calls.tsv").read().splitlines()[1:]]
hdr = open(f"{R}/calls.tsv").readline().rstrip("\n").split("\t")
mm = [dict(zip(hdr, r)) for r in mm if r[hdr.index("call")] == "MISMATCH"]
agree = 0; tot = 0; samp = collections.Counter(); sampn = collections.Counter()
for r in mm:
    run, lab, called = r["run"], r["label"], r["best"]
    shipped = {l.split("\t")[0]: l.rstrip("\n").split("\t")[4] for l in open(f"{R}/confirm/{run}.tsv")}
    vf, vn = {}, {}
    for g in ("matK", "rbcL", "ycf1"):
        q = f"{R}/confirm/{run}.{g}.fa"
        if not os.path.exists(q): continue
        vf[g], _ = verdict(q, f"{D}/blastdb/dend_nt", lab, called)
        vn[g] = verdict(q, fa, lab, called)
        tot += 1; agree += vf[g] == shipped[g]
    def sv(v):
        vs = [x if isinstance(x, str) else x[0] for x in v.values()]
        vs = [x for x in vs if x != "NO_HIT"]
        return "CONFIRMED" if vs and all(x == "CONFIRMED" for x in vs) else ("NO_HIT" if not vs else "NOT_CONFIRMED")
    samp[sv(vf)] += 1; sampn[sv(vn)] += 1
    print(run, lab.split()[1], "->", called.split()[1], "| full:", sv(vf), "| no-plastome:", sv(vn),
          "|", "; ".join(f"{g}:{v[0]}[{v[1]}]" for g, v in vn.items()))
print(f"positive control: per-gene full-DB verdicts matching shipped = {agree}/{tot}")
print("full DB samples:", dict(samp)); print("no-plastome DB samples:", dict(sampn))
