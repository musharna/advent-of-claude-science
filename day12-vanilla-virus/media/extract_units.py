"""Per-read class for spots 1..1000 (2,000 reads) and real read placements in a CymMV window; same filters as depth.py."""
import sys, re, gzip, json, signal
signal.signal(signal.SIGALRM, lambda *_: sys.exit("walltime guard")); signal.alarm(600)
D = "post_kit/pipeline_data"; run = "SRR24677793"
pj = json.load(open(f"{D}/pipeline.json"))[run]
called = {v for v, x in pj["summary"].items() if x["call"]}; top = pj["summary"]["CymMV"]["top"]
cls = {}; pile = []; W0, W1 = 2283, 2883
for l in gzip.open(f"{D}/{run}.sam.gz", "rt"):
    if l[0] == "@": continue
    c = l.split("\t"); flag = int(c[1])
    if flag & 0x904: continue
    alen = sum(int(n) for n, op in re.findall(r"(\d+)([MDN=X])", c[5]))
    if alen < 50: continue
    spot = int(c[0].rsplit(".", 1)[1]); mate = 1 if flag & 0x40 else 2; v = c[2].split("|")[0]; pos = int(c[3])
    if spot <= 1000: cls[(spot, mate)] = v
    if c[2] == top and pos < W1 and pos + alen > W0 and len(pile) < 2000: pile.append((pos, alen))
with open(f"{D}/units_2000.tsv", "w") as f:
    f.write("spot\tmate\tvirus\tcalled\n")
    for s in range(1, 1001):
        for m in (1, 2):
            v = cls.get((s, m), ""); f.write(f"{s}\t{m}\t{v}\t{int(v in called)}\n")
with open(f"{D}/pile_window.tsv", "w") as f:
    f.write("pos\talen\n"); [f.write(f"{p}\t{a}\n") for p, a in pile]
n = len(cls); nc = sum(v in called for v in cls.values())
print("called", sorted(called), "top", top, "mapped of 2000:", n, "to called:", nc, "CymMV:", sum(v == "CymMV" for v in cls.values()), "pile", len(pile))
