# Class A allele share at pulcherrima-vs-ClassA sites: 'aphrodite'->pulcherrima calls vs genuine pulcherrima samples.
import csv, signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(300)
sys.path.insert(0, "/home/mjarnold/advent-of-claude-science/day13-moth-orchid-labels/scripts")
import call
rows = list(csv.DictReader(open("/home/mjarnold/advent-of-claude-science/day13-moth-orchid-labels/results/calls.tsv"), delimiter="\t"))
for r in rows:
    if r["best_class"] != "pulcherrima" or r["call"] == "NO_DATA": continue
    cnt = call.read_counts(f"{call.D}/counts/{r['Run']}.counts.tsv"); res = call.discordance(cnt)
    a = min((s for s in call.FULL if call.ACC_CLASS[s] == "A"), key=lambda s: res[s][0])
    x = y = m = 0
    for p, v in call.SITES.items():
        if r["best"] in v and a in v and v[r["best"]] != v[a] and p in cnt and sum(cnt[p].values()) >= 3:
            m += 1; x += cnt[p][v[r["best"]]]; y += cnt[p][v[a]]
    print(f"{r['Run']:12s} {r['label'][13:]:12s} {r['strategy']:8s} {r['call']:13s} {r['BioProject']:13s} sites={m:4d} ClassA share {y/(x+y):.3f}")
