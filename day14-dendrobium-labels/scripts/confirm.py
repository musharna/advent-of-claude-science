# Independent check of a MISMATCH: plastid consensus over matK, rbcL, ycf1 -> BLAST vs GenBank Dendrobium records
# naming those genes (blastdb/dend_nt). Per gene CONFIRMED if the top species hit is the call and not the label.
# In: bam/<run>.bam. Out: results/confirm/<run>.tsv. Run: python -I scripts/confirm.py RUN "LABEL" "CALLED"
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
CONF = f"{D}/results/" + os.environ.get("CONFDIR", "confirm")
BLAST = os.path.expanduser("~/miniconda3/envs/advent-mito/bin/blastn")
GENES = {"matK": (1718, 3253), "rbcL": (54634, 56106), "ycf1": (120713, 125922)}  # NC_024019.1, 1-based


def consensus(run):
    out = f"{CONF}/{run}.cons"
    bam = f"{D}/bam/{run}.bam"
    if not os.path.exists(bam):
        sys.exit(f"missing BAM {bam}")
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        subprocess.run([f"{D}/scripts/cons.sh", bam, out], check=True)
    if os.path.getsize(out) == 0:
        sys.exit(f"empty consensus from {bam}")
    return {int(p): b for p, b in (l.split() for l in open(out))}


def hit_species(title):
    w = title.split()
    if "Dendrobium" not in w:
        return None
    i = w.index("Dendrobium")
    if i + 1 >= len(w):
        return None
    s = call.label_name("Dendrobium " + w[i + 1])
    return None if s in ("UNLABELED", "AMBIGUOUS") else s


def main(run, lab, called):
    os.makedirs(CONF, exist_ok=True)
    cons = consensus(run)
    rows = []
    for g, (a, b) in GENES.items():
        seq = "".join(cons.get(p - 1, "N") for p in range(a, b + 1))
        cov = 1 - seq.count("N") / len(seq)
        if cov < 0.5:
            rows.append((g, round(cov, 2), "", "", "LOW_COVERAGE"))
            continue
        q = f"{CONF}/{run}.{g}.fa"
        open(q, "w").write(f">{run}_{g}\n{seq}\n")
        r = subprocess.run(
            [BLAST, "-db", f"{D}/blastdb/dend_nt", "-task", "megablast", "-query", q,
             "-max_target_seqs", "500", "-outfmt", "6 bitscore pident stitle"],
            capture_output=True, text=True, timeout=1800, check=True,
        )
        typed = [(float(h[0]), h[2], hit_species(h[2])) for h in
                 (l.split("\t") for l in r.stdout.strip().split("\n") if l) if hit_species(h[2])]
        if not typed:
            rows.append((g, round(cov, 2), "", "", "NO_HIT"))
            continue
        top = max(s for s, _, _ in typed)
        tops = sorted({c for s, _, c in typed if s == top})
        verdict = "CONFIRMED" if called in tops and lab not in tops else "NOT_CONFIRMED"
        rows.append((g, round(cov, 2), ",".join(tops), typed[0][1][:80], verdict))
    with open(f"{CONF}/{run}.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(map(str, row)) + "\n")
            print(run, *row, sep="\t")


if __name__ == "__main__":
    main(*sys.argv[1:4])
