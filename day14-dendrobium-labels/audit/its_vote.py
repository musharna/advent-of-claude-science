# Audit T3: nuclear ITS (high-copy rDNA) read vote for WGS MISMATCH runs vs WGS MATCH controls.
# Per read (aln >= 100 bp): best identity to label-species ITS records vs called-species records; tally which is higher.
# Usage: its_vote.py RUN LABEL CALLED   (species epithets, GBIF accepted)
import os, signal, subprocess, sys, collections
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2))); signal.alarm(540)
A = "/home/mjarnold/advent-work/audit-2026-12-16/day14-dendrobium-labels"
BIN = os.path.expanduser("~/miniconda3/envs/advent-mito/bin")
ACC = {}
for l in open("/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/data/names.tsv"):
    if not l.startswith(("#", "epithet")):
        e, a = l.split("\t")[:2]; ACC[e] = a.split()[-1] if a.startswith("Dendrobium") else a
db = f"{A}/dl_its/its_all.fa"
if not os.path.exists(db + ".ndb"):
    subprocess.run([f"{BIN}/makeblastdb", "-in", db, "-dbtype", "nucl", "-out", db], check=True, capture_output=True)
run, lab, called = sys.argv[1:4]
d = f"{A}/dl_reads/{run}"; os.makedirs(d, exist_ok=True)
fq = f"{d}/r.fq"
if not os.path.exists(fq + ".done"):
    with open(fq, "w") as o:
        subprocess.run([f"{BIN}/fastq-dump", "-X", os.environ.get("NSPOT", "40000"), "--split-spot", "--skip-technical", "-Z", run],
                       stdout=o, stderr=subprocess.DEVNULL, check=True, timeout=400)
if os.path.exists(fq):
    L = open(fq).read().split("\n")
    with open(f"{d}/r.fa", "w") as o:
        for i in range(0, len(L) - 3, 4): o.write(f">r{i//4}\n{L[i+1]}\n")
    del L; os.remove(fq); open(fq + ".done", "w").write("converted\n")
r = subprocess.run([f"{BIN}/blastn", "-db", db, "-task", "megablast", "-query", f"{d}/r.fa", "-max_target_seqs", "1000",
    "-num_threads", "2", "-outfmt", "6 qseqid pident length stitle"], capture_output=True, text=True, timeout=400, check=True)
best = collections.defaultdict(dict)
for h in (l.split("\t") for l in r.stdout.strip().split("\n") if l):
    if int(h[2]) < 100: continue
    w = h[3].split(); i = w.index("Dendrobium") if "Dendrobium" in w else -1
    if i < 0 or i + 1 >= len(w): continue
    s = ACC.get(w[i + 1], w[i + 1]); p = float(h[1])
    if p > best[h[0]].get(s, 0): best[h[0]][s] = p
t = collections.Counter(); top = collections.Counter()
for q, m in best.items():
    a, b = m.get(lab), m.get(called)
    if a is None or b is None: continue
    t["label" if a > b else "called" if b > a else "tie"] += 1
    mx = max(m.values()); tops = [s for s, v in m.items() if v == mx]
    if len(tops) == 1: top[tops[0]] += 1
print(f"{run}\tlabel={lab}\tcalled={called}\treads_with_both={sum(t.values())}\tfavor_label={t['label']}\tfavor_called={t['called']}\ttie={t['tie']}\tunique_top={dict(top.most_common(4))}")
