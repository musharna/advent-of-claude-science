# Post-hoc check (not pre-registered): BLAST every >=150 bp stretch of a run's plastid consensus against
# blastdb/phal_nt minus the 21 panel plastomes; per stretch, is the top hit in the called class, the label class, both or neither.
# Input: bam/<run>.bam. Output: results/posthoc/<run>.tsv. Run: python -I scripts/segments_posthoc.py RUN LABEL_CLASS CALLED_CLASS
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import call, confirm
D = call.D
OUT = f"{D}/results/posthoc"
os.makedirs(OUT, exist_ok=True)
confirm.CONF = OUT
run, lab, called = sys.argv[1:4]
cons = confirm.consensus(run)
segs, cur = [], []
for p in sorted(cons):
    if cur and p != cur[-1] + 1:
        segs.append(cur); cur = []
    cur.append(p)
segs.append(cur)
segs = [s for s in segs if len(s) >= 150]
q = f"{OUT}/{run}.segs.fa"
with open(q, "w") as f:
    for s in segs:
        f.write(f">{s[0]}_{s[-1]}\n{''.join(cons[p] for p in s)}\n")
r = subprocess.run([confirm.BLAST, "-db", f"{D}/blastdb/phal_nt", "-task", "megablast", "-query", q,
                    "-negative_seqidlist", f"{D}/blastdb/panel_accs.txt", "-max_target_seqs", "200",
                    "-outfmt", "6 qseqid bitscore stitle"], capture_output=True, text=True, check=True)
hits = {}
for l in r.stdout.strip().split("\n"):
    if not l:
        continue
    qid, bs, t = l.split("\t")
    c = confirm.hit_class(t)
    if c:
        hits.setdefault(qid, []).append((float(bs), c))
tally = {"called": 0, "label": 0, "both": 0, "neither": 0}
with open(f"{OUT}/{run}.tsv", "w") as f:
    for qid, h in hits.items():
        top = max(b for b, _ in h)
        tc = {c for b, c in h if b == top}
        k = ("both" if called in tc else "label") if lab in tc else ("called" if called in tc else "neither")
        tally[k] += 1
        f.write(f"{qid}\t{top}\t{','.join(sorted(tc))}\t{k}\n")
print(run, lab, called, f"segments={len(segs)}", tally, sep="\t")
