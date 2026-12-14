# Independent check of a MISMATCH: plastid consensus over matK, rbcL, ycf1 -> BLAST vs GenBank records
# of Phalaenopsis, Doritis, Ornithochilus (blastdb/phal_nt, query in blastdb/query.txt).
# Input: bam/<run>.bam. Output: results/confirm/<run>.tsv (gene, coverage, top species, class).
# Run: python -I scripts/confirm.py RUN LABEL_CLASS CALLED_CLASS
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
E = os.path.expanduser("~/miniconda3/envs/orchidvirus3/bin")
CONF = f"{D}/results/" + os.environ.get("CONFDIR", "confirm")
BLAST = os.path.expanduser("~/miniconda3/envs/advent-mito/bin/blastn")
GENES = {
    "matK": (1720, 3255),
    "rbcL": (55930, 57393),
    "ycf1": (117761, 123211),
}  # NC_007499.1, 1-based


def consensus(run):
    out = f"{CONF}/{run}.cons"
    bam = f"{os.environ.get('BAMDIR', D + '/bam')}/{run}.bam"
    if not os.path.exists(bam):
        sys.exit(f"missing BAM {bam}")
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        subprocess.run([f"{D}/scripts/cons.sh", bam, out], check=True)
    if os.path.getsize(out) == 0:
        sys.exit(f"empty consensus from {bam}")
    return {int(p): b for p, b in (l.split() for l in open(out))}


def hit_class(title):
    w = (
        title.replace("Doritis", "Phalaenopsis")
        .replace("Ornithochilus yingjiangensis", "Phalaenopsis yingjiangensis")
        .split()
    )
    if "Phalaenopsis" not in w:
        return None
    i = w.index("Phalaenopsis")
    if i + 1 >= len(w) or w[i + 1] in ("hybrid", "x", "sp.", "cv."):
        return None
    return call.label_class("Phalaenopsis " + w[i + 1])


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
            [
                BLAST,
                "-db",
                f"{D}/blastdb/phal_nt",
                "-task",
                "megablast",
                "-query",
                q,
                "-max_target_seqs",
                "200",
                "-outfmt",
                "6 bitscore pident stitle",
            ],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        hits = [l.split("\t") for l in r.stdout.strip().split("\n") if l]
        typed = [(float(h[0]), h[2], hit_class(h[2])) for h in hits if hit_class(h[2])]
        if not typed:
            rows.append(
                (
                    g,
                    round(cov, 2),
                    "",
                    "",
                    "NO_HIT " + r.stderr[:200].replace("\n", " "),
                )
            )
            continue
        top = max(s for s, _, _ in typed)
        top_classes = sorted({c for s, _, c in typed if s == top})
        verdict = (
            "CONFIRMED"
            if called in top_classes and lab not in top_classes
            else "NOT_CONFIRMED"
        )
        rows.append(
            (g, round(cov, 2), ",".join(top_classes), typed[0][1][:80], verdict)
        )
    with open(f"{CONF}/{run}.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(map(str, row)) + "\n")
            print(run, *row, sep="\t")


if __name__ == "__main__":
    main(*sys.argv[1:4])
