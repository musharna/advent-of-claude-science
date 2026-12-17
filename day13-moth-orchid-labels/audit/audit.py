# Day 13 fairness audit: positive control (recompute calls), cluster bootstrap of the rate,
# label-class allele share in MISMATCH samples, pulcherrima-vs-deliciosa share in real pulcherrima samples.
import csv, math, os, random, signal, sys
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(540)
sys.path.insert(0, "/home/mjarnold/advent-of-claude-science/day13-moth-orchid-labels/scripts")
import call  # reads ~/advent-work/phal-identity read-only
REPO = "/home/mjarnold/advent-of-claude-science/day13-moth-orchid-labels"
rows = list(csv.DictReader(open(f"{REPO}/results/calls.tsv"), delimiter="\t"))
runinfo = {r["Run"]: r for r in csv.DictReader(open(f"{REPO}/data/runinfo.csv"))}

# 1. positive control: recompute every call from counts
cache = {}
bad = 0
for r in rows:
    p = f"{call.D}/counts/{r['Run']}.counts.tsv"
    if not os.path.exists(p):
        continue
    cnt = call.read_counts(p); res = call.discordance(cnt); cache[r["Run"]] = (cnt, res)
    o = call.classify(res, call.label_class(r["label"]), 150)
    if o["call"] != r["call"] or abs(o["best_dis"] - float(r["best_dis"])) > 1e-4:
        bad += 1; print("DIFF", r["Run"], r["call"], o)
print(f"PC recompute: {len(cache)} samples recomputed, {bad} differ from published calls.tsv")
callable_ = [r for r in rows if r["call"] in ("MATCH", "MISMATCH", "UNCERTAIN")]
k = sum(r["call"] == "MISMATCH" for r in callable_); n = len(callable_)
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z*z/n; c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return c - h, c + h
lo, hi = wilson(k, n); print(f"PC rate: {k}/{n} = {k/n:.3f}, Wilson {lo:.3f}-{hi:.3f}")

# 2. clustering
def clusters(key):
    g = {}
    for r in callable_:
        g.setdefault(key(r), [0, 0]); g[key(r)][0] += r["call"] == "MISMATCH"; g[key(r)][1] += 1
    return list(g.values())
random.seed(1)
for name, key in [("BioProject", lambda r: r["BioProject"] or r["BioSample"]),
                  ("CenterName", lambda r: runinfo.get(r["Run"], {}).get("CenterName", "?") or "?")]:
    cl = clusters(key); bs = []
    for _ in range(10000):
        s = [random.choice(cl) for _ in cl]; bs.append(sum(a for a, b in s) / sum(b for a, b in s))
    bs.sort(); big = max(cl, key=lambda x: x[1])
    print(f"cluster bootstrap by {name}: {len(cl)} clusters, rate {k/n:.3f}, 95% {bs[250]:.3f}-{bs[9749]:.3f}; "
          f"largest cluster {big[1]} samples ({big[0]} mismatch); project-mean rate {sum(a/b for a,b in cl)/len(cl):.3f}")
rest = [r for r in callable_ if r["BioProject"] != "PRJNA1320963"]
kr = sum(r["call"] == "MISMATCH" for r in rest); lo, hi = wilson(kr, len(rest))
print(f"without PRJNA1320963 (Yale RAD-seq, all Class A labels): {kr}/{len(rest)} = {kr/len(rest):.3f} Wilson {lo:.3f}-{hi:.3f}")
ca = sum(call.label_class(r["label"]) == "A" for r in callable_)
print(f"callable samples whose label is Class A (aphrodite/amabilis/sanderiana swaps invisible): {ca}/{n}")

# 3. label-class allele share at sites separating best ref from label class's best ref
def share(cnt, res, a_major, a_minor):
    x = y = m = 0
    for p, v in call.SITES.items():
        if a_major in v and a_minor in v and v[a_major] != v[a_minor] and p in cnt and sum(cnt[p].values()) >= 3:
            m += 1; x += cnt[p][v[a_major]]; y += cnt[p][v[a_minor]]
    return m, (y / (x + y) if x + y else float("nan"))
def best_of(res, cls):
    return min((s for s in call.FULL if call.ACC_CLASS[s] == cls), key=lambda s: res[s][0])
print("\nlabel-class allele share in MISMATCH samples (best ref vs best ref of label class):")
for r in rows:
    if r["call"] != "MISMATCH": continue
    cnt, res = cache[r["Run"]]; lc = call.label_class(r["label"])
    m, f = share(cnt, res, r["best"], best_of(res, lc))
    print(f"  {r['Run']} {r['BioProject']} label={lc} called={r['best_class']}: {m} sites, label-allele share {f:.3f}")
print("baseline, MATCH samples: share of the runner-up class allele (from results/mixtures.tsv): see report")
# 4. pulcherrima vs deliciosa share in real pulcherrima-labeled samples vs the 'aphrodite' calls
P = best_of(next(iter(cache.values()))[1], "pulcherrima")
print(f"\npulcherrima ref {P}; deliciosa-allele share at pulcherrima-vs-deliciosa sites:")
for r in rows:
    if r["Run"] not in cache: continue
    if "pulcherrima" in r["label"] or r["best_class"] == "pulcherrima" and r["call"] in ("MISMATCH", "UNLABELED", "MATCH", "NOT_CALLABLE"):
        cnt, res = cache[r["Run"]]
        m, f = share(cnt, res, P, best_of(res, "deliciosa"))
        print(f"  {r['Run']:12s} {r['label'][13:]:20s} {r['call']:13s} {r['BioProject']:13s} best_n={r['best_n']:5s} sites={m:4d} deliciosa share {f:.3f}")
