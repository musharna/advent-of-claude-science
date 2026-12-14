# Post-hoc, symmetric: per >=150 bp consensus stretch, best pulcherrima hit vs best class A hit, both from non-panel
# GenBank records and both aligned over >=90% of the stretch. Reuses results/posthoc/<run>.segs.fa.
# Run: python -I scripts/pair_posthoc.py RUN [RUN ...]
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import call, confirm
D = call.D
for run in sys.argv[1:]:
    q = f"{D}/results/posthoc/{run}.segs.fa"
    r = subprocess.run([confirm.BLAST, "-db", f"{D}/blastdb/phal_nt", "-task", "megablast", "-query", q,
                        "-negative_seqidlist", f"{D}/blastdb/panel_accs.txt", "-max_target_seqs", "500",
                        "-max_hsps", "1", "-outfmt", "6 qseqid qlen length pident nident stitle sacc"],
                       capture_output=True, text=True, check=True)
    best = {}
    for l in r.stdout.strip().split("\n"):
        if not l:
            continue
        qid, qlen, ln, pid, nid, t, acc = l.split("\t")
        c = confirm.hit_class(t)
        if c not in ("A", "pulcherrima") or int(ln) < 0.9 * int(qlen):
            continue
        key = (qid, c)
        if key not in best or int(nid) > best[key][0]:
            best[key] = (int(nid), acc)
    tally = {"pulcherrima": 0, "A": 0, "tie": 0}
    for qid in {k[0] for k in best}:
        if (qid, "A") in best and (qid, "pulcherrima") in best:
            a, p = best[(qid, "A")][0], best[(qid, "pulcherrima")][0]
            tally["tie" if a == p else ("A" if a > p else "pulcherrima")] += 1
    print(run, tally, sep="\t")
