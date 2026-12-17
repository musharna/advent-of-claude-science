# Audit T2: framing checks on shipped calls.tsv (reproduce headline first).
import collections, math, random, signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("walltime\n"), sys.exit(2))); signal.alarm(120)
R = "/home/mjarnold/advent-of-claude-science/day14-dendrobium-labels/results"
hdr = open(f"{R}/calls.tsv").readline().rstrip("\n").split("\t")
rows = [dict(zip(hdr, l.split("\t"))) for l in open(f"{R}/calls.tsv").read().splitlines()[1:]]
ok = [r for r in rows if r["call"] in ("MATCH", "MISMATCH", "UNCERTAIN")]
k = sum(r["call"] == "MISMATCH" for r in ok)
print(f"reproduce: {k}/{len(ok)} = {100*k/len(ok):.2f}%")
OFF = "Dendrobium officinale"
non = [r for r in ok if r["label"] != OFF]; kn = sum(r["call"] == "MISMATCH" for r in non)
print(f"non-officinale-labeled: {kn}/{len(non)} = {100*kn/len(non):.2f}%; officinale share of denominator {1-len(non)/len(ok):.2f}")
# cluster bootstrap by BioProject
P = collections.defaultdict(list)
for r in ok: P[r["bioproject"]].append(r["call"] == "MISMATCH")
keys = list(P); random.seed(1); bs = []
for _ in range(5000):
    s = [P[random.choice(keys)] for _ in keys]; n = sum(map(len, s)); bs.append(100 * sum(map(sum, s)) / n)
bs.sort(); print(f"BioProject cluster-bootstrap 95% CI: {bs[125]:.2f}-{bs[4875]:.2f}%")
# one mismatch per project-label-call event
ev = {(r["bioproject"], r["label"], r["best"]) for r in ok if r["call"] == "MISMATCH"}
print(f"distinct (project,label,call) events: {len(ev)}")
print("mismatch call targets:", collections.Counter(r["best"].split()[1] for r in ok if r["call"] == "MISMATCH"))
print("callable label share officinale+nobile:", sum(r["label"] in (OFF, "Dendrobium nobile") for r in ok), "/", len(ok))
# untested pool where the label species is in the panel
for c in ("NO_CLOSE_REF", "NOT_CALLABLE"):
    x = [r for r in rows if r["call"] == c and r["label"] not in ("UNLABELED", "AMBIGUOUS")]
    bl = sum(r["best"] != r["label"] for r in x)
    print(f"{c}: {len(x)} species-labeled; best record not the label species: {bl}")
x = [r for r in rows if r["call"] == "NO_CLOSE_REF" and r["label"] not in ("UNLABELED", "AMBIGUOUS")]
print("  NO_CLOSE_REF best_dis quartiles:", sorted(float(r["best_dis"]) for r in x)[len(x)//4::len(x)//4][:3])
print("  NO_CLOSE_REF by strategy:", collections.Counter(r["strategy"] for r in x))
print("  MATCH best_dis median by strategy:", {s: sorted(float(r["best_dis"]) for r in ok if r["call"]=="MATCH" and r["strategy"]==s)[len([1 for r in ok if r["call"]=="MATCH" and r["strategy"]==s])//2] for s in ("WGS","RNA-Seq","RAD-Seq")})
# worst case: every species-labeled NO_CLOSE_REF whose best species != label counted as mismatch
y = [r for r in x if r["best"] != r["label"]]
print(f"upper bound if those {len(y)} were mislabels: {(k+len(y))}/{len(ok)+len(y)} = {100*(k+len(y))/(len(ok)+len(y)):.1f}%")
# reference bias (reads mapped to officinale NC_024019): nobile-labeled MATCH, dis to nobile vs officinale?
SD = [l.rstrip("\n").split("\t") for l in open(f"{R}/species_dist.tsv")]
print("species_dist header:", SD[0][:8], "rows", len(SD))
