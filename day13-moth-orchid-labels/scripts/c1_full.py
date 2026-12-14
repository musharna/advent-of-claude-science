# Control 1 on the full-run counts: each reference genome sample's call at full depth, with margin vs runner-up class.
# Input: counts/<run>.counts.tsv. Output: results/controls_c1_full.txt. Run: python -I scripts/c1_full.py
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import call

D = call.D
RUNS = {"SRR827612": "equestris", "SRR1762753": "pulcherrima", "SRR20710656": "B",
        "ERR7622442": "zhejiangensis", "SRR5483069": "A", "SRR3613481": "equestris"}
with open(f"{D}/results/controls_c1_full.txt", "w") as out:
    for r, lab in RUNS.items():
        res = call.discordance(call.read_counts(f"{D}/counts/{r}.counts.tsv"))
        o = call.classify(res, lab, 150)
        other = min(v[0] for a, v in res.items() if call.ACC_CLASS[a] != lab)
        line = f"{r} {lab} {o['call']} best={o['best']} dis={o['best_dis']} n={o['best_n']} margin={other - o['best_dis']:.4f}"
        print(line)
        print(line, file=out)
