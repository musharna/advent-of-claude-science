# Audit T4: officinale-labeled NO_CLOSE_REF in PRJNA1366085. Re-call with shipped call.py (positive control = same call/best/best_dis),
# then report discordance to the nearest officinale record.
import signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2))); signal.alarm(500)
sys.path.insert(0, "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/scripts")
import call, numpy as np
R = "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/results"
h = open(f"{R}/calls.tsv").readline().rstrip("\n").split("\t")
rows = [dict(zip(h, l.split("\t"))) for l in open(f"{R}/calls.tsv").read().splitlines()[1:]]
sel = [r for r in rows if r["label"] == "Dendrobium officinale" and r["call"] == "NO_CLOSE_REF"]
off = [i for i in call.OK if call.SP[call.ACC[i]] == "Dendrobium officinale"]
rep = 0; out = []
for r in sel:
    C = call.read_counts(f"{call.D}/counts/{r['run']}.counts.tsv")
    o = call.classify(C, "Dendrobium officinale", 500)
    rep += (o["call"], o["best"], f"{o['best_dis']}") == (r["call"], r["best"], r["best_dis"])
    d, n = call.discordance(C, off)
    out.append((r["run"], r["bioproject"], r["best"].split()[1], o["best_dis"], round(float(d.min()), 4)))
print(f"positive control: {rep}/{len(sel)} rows reproduce call/best/best_dis; officinale records in panel: {len(off)}")
for x in sorted(out, key=lambda x: x[1]): print(*x)
