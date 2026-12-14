# Full run list per PREREG: short-read Dendrobium runs, one per BioSample (most spots).
# In: data/runinfo_h.csv. Out: data/full_runs.tsv, data/full_runlist.txt. Run: python -I scripts/make_runlist.py
import csv

D = "/home/mjarnold/advent-work/dend-identity"
SHORT = {"ILLUMINA", "BGISEQ", "DNBSEQ"}
best = {}
for x in csv.DictReader(open(f"{D}/data/runinfo_h.csv")):
    if x["Platform"] not in SHORT:
        continue
    b, s = x["BioSample"], int(x["spots"] or 0)
    if b not in best or s > int(best[b]["spots"] or 0):
        best[b] = x
cols = ["Run", "ScientificName", "LibraryStrategy", "BioProject", "BioSample", "spots"]
with open(f"{D}/data/full_runs.tsv", "w") as o, open(f"{D}/data/full_runlist.txt", "w") as l:
    o.write("\t".join(cols) + "\n")
    for b in sorted(best):
        x = best[b]
        o.write("\t".join(x[c] for c in cols) + "\n")
        l.write(x["Run"] + "\n")
print(len(best), "BioSamples")
