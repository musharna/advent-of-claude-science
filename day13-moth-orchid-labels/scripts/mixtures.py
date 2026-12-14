# Plastid mixtures (reported only): per sample with data, reads carrying the best reference's allele vs the
# runner-up class's allele at sites where the two differ (>=3 reads). Flag minor >= 0.2 over >= 50 sites.
# Input: results/calls.tsv, counts/. Output: results/mixtures.tsv. Run: python -I scripts/mixtures.py
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import call
D = call.D
rows = list(csv.DictReader(open(f"{D}/results/calls.tsv"), delimiter="\t"))
with open(f"{D}/results/mixtures.tsv", "w") as out:
    out.write("BioSample\tRun\tlabel\tcall\tmajor\tminor\tsites\tminor_frac\tflag\n")
    for r in rows:
        path = f"{D}/counts/{r['Run']}.counts.tsv"
        if r["call"] in ("NO_DATA", "NOT_CALLABLE") or not os.path.exists(path):
            continue
        cnt = call.read_counts(path)
        res = call.discordance(cnt)
        b1 = min(call.FULL, key=lambda s: res[s][0])
        b2 = min((s for s in call.FULL if call.ACC_CLASS[s] != call.ACC_CLASS[b1]), key=lambda s: res[s][0])
        x = y = n = 0
        for p, v in call.SITES.items():
            if b1 in v and b2 in v and v[b1] != v[b2] and p in cnt and sum(cnt[p].values()) >= 3:
                n += 1
                x += cnt[p][v[b1]]
                y += cnt[p][v[b2]]
        f = y / (x + y) if x + y else 0
        flag = "MIXTURE" if n >= 50 and f >= 0.2 else ""
        out.write(f"{r['BioSample']}\t{r['Run']}\t{r['label']}\t{r['call']}\t{call.ACC_CLASS[b1]}\t"
                  f"{call.ACC_CLASS[b2]}\t{n}\t{f:.3f}\t{flag}\n")
