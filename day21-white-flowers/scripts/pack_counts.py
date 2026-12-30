"""counts.tsv.gz <-> the hit files that score.py reads. One row per run, gene and count.
DFR, ANS and F3pH rows hold reads at 65% identity or more; "low" holds their reads under 65%.
Run: python3 pack_counts.py pack <day21 work folder> | unpack   (unpack writes main/, extra/ here, about 1.5 GB)"""
import collections
import glob
import gzip
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "counts.tsv.gz")
STRICT = ("DFR", "ANS", "F3pH")


def pack(work):
    with gzip.open(OUT, "wt", compresslevel=9) as out:
        out.write("folder\trun\tgene\treads\n")
        for folder in ("main/hits", "extra/hits", "extra/deep/hits_4M"):
            for path in sorted(glob.glob(os.path.join(work, folder, "*.tsv"))):
                c = collections.Counter()
                for line in open(path):
                    _, subject, pid = line.split("\t")[:3]
                    kind, name = subject.split("|", 1)
                    if kind == "BG":
                        c["BG|" + name] += 1
                    elif kind in STRICT and float(pid) < 65:
                        c["low|x"] += 1
                    else:
                        c[kind + "|x"] += 1
                run = os.path.basename(path)[:-4]
                for gene, n in sorted(c.items()):
                    out.write(f"{folder}\t{run}\t{gene}\t{n}\n")


def unpack():
    handle, last = None, None
    with gzip.open(OUT, "rt") as rows:
        next(rows)
        for row in rows:
            folder, run, gene, n = row.rstrip("\n").split("\t")
            if (folder, run) != last:
                if handle:
                    handle.close()
                os.makedirs(os.path.join(HERE, folder), exist_ok=True)
                handle, last = open(os.path.join(HERE, folder, run + ".tsv"), "w"), (folder, run)
            handle.write(f"r\t{gene}\t100\n" * int(n))
    handle.close()


if __name__ == "__main__":
    pack(sys.argv[2]) if sys.argv[1] == "pack" else unpack()
