"""Per-position read depth on each run's top contig (same filters as scripts/count_sam.py) + example reads for the close-up."""
import sys, re, gzip, json, collections, signal
signal.signal(signal.SIGALRM, lambda *_: sys.exit("walltime guard")); signal.alarm(900)
D = "post_kit/pipeline_data"
ref = {}; name = None
for l in open("refs/panel/panel.fa"):
    l = l.strip()
    if l.startswith(">"): name = l[1:]; ref[name] = []
    else: ref[name].append(l)
ref = {k: "".join(v) for k, v in ref.items()}
out = {}
for run in sys.argv[1:]:
    total = int(float(open(f"{D}/{run}.n.txt").read()))
    L = {}; reads = collections.Counter(); per = collections.Counter(); cov = {}; ex = collections.defaultdict(list)
    for l in gzip.open(f"{D}/{run}.sam.gz", "rt"):
        if l.startswith("@"):
            if l.startswith("@SQ"):
                f = dict(x.split(":", 1) for x in l.rstrip("\n").split("\t")[1:]); L[f["SN"]] = int(f["LN"])
            continue
        c = l.split("\t"); flag = int(c[1])
        if flag & 0x904: continue
        alen = sum(int(n) for n, op in re.findall(r"(\d+)([MDN=X])", c[5]))
        if alen < 50: continue
        r = c[2]; pos = int(c[3]); reads[r.split("|")[0]] += 1; per[r] += 1
        d = cov.setdefault(r, [0] * (L[r] + 1))
        for i in range(pos - 1, min(pos - 1 + alen, L[r])): d[i] += 1
        if len(ex[r]) < 40 and re.fullmatch(r"\d+M", c[5]): ex[r].append((pos, c[9]))
    called = {}
    for v, n in reads.items():
        top = max((r for r in per if r.split("|")[0] == v), key=lambda r: per[r])
        br = sum(1 for x in cov[top][:L[top]] if x > 0) / L[top]
        called[v] = dict(reads=n, rpm=n / total * 1e6, top=top, len=L[top], breadth=br, call=n / total * 1e6 >= 100 and br >= 0.20)
    best = max(called, key=lambda v: called[v]["reads"]); t = called[best]["top"]
    share = sum(x["reads"] for x in called.values() if x["call"]) / total
    out[run] = dict(total=total, share=share, best=best, summary=called, depth=cov[t][:L[t]], ref=ref[t],
                    examples=[dict(pos=p, seq=s, refseq=ref[t][p - 1:p - 1 + len(s)]) for p, s in ex[t][:12]])
    print(run, "total", total, "share %.4f" % share, "best", best, {v: (round(x["rpm"]), round(x["breadth"], 3), x["call"]) for v, x in sorted(called.items(), key=lambda kv: -kv[1]["reads"])[:4]})
json.dump(out, open(f"{D}/pipeline.json", "w"))
