# Audit T4b: gene consensus of PRJNA1366085 runs (labeled officinale, nearest panel record kingianum) vs independent gene DB; control SRR13389955.
import os, signal, subprocess, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2))); signal.alarm(500)
A = "/home/mjarnold/advent-work/audit-2026-12-16/day14-dendrobium-labels"; D = "/home/mjarnold/advent-work/dend-identity"
BIN = os.path.expanduser("~/miniconda3/envs/advent-mito/bin")
GENES = {"matK": (1718, 3253), "rbcL": (54634, 56106), "ycf1": (120713, 125922)}
for run in sys.argv[1:]:
    out = f"{A}/cons/{run}.cons"
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        subprocess.run([f"{D}/scripts/cons.sh", f"{D}/bam/{run}.bam", out], check=True, timeout=300)
    cons = {int(p): b for p, b in (l.split() for l in open(out))}
    for g, (a, b) in GENES.items():
        seq = "".join(cons.get(p - 1, "N") for p in range(a, b + 1)); cov = 1 - seq.count("N") / len(seq)
        q = f"{A}/cons/{run}.{g}.fa"; open(q, "w").write(f">{run}_{g}\n{seq}\n")
        r = subprocess.run([f"{BIN}/blastn", "-db", f"{A}/db/indep.fa", "-task", "megablast", "-query", q, "-max_target_seqs", "500",
            "-outfmt", "6 pident length stitle"], capture_output=True, text=True, timeout=200, check=True)
        H = [l.split("\t") for l in r.stdout.strip().split("\n") if l]; H = [h for h in H if int(h[1]) >= 300]
        if not H: print(run, g, f"cov {cov:.2f}", "no hit >= 300 bp"); continue
        m = max(float(h[0]) for h in H); tops = sorted({" ".join(h[2].split()[:2]) for h in H if float(h[0]) == m})
        offb = max([float(h[0]) for h in H if "officinale" in h[2] or "catenatum" in h[2]] or [0])
        print(run, g, f"cov {cov:.2f}", f"top {m}% {tops[:4]}", f"best officinale {offb}%")
