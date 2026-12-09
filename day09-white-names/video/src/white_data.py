"""Data for white.py (white-only follow-up to Day 7): Day 7 cover's five white photos with BioCLIP 2's zero-shot name
(live license check), per-species white photos named right before / after the white reference (PREREG Q) / after the
adapter (PREREG I), normal-photo rates (PREREG D), wrong-answer lists (PREREG P), both fixes' effect on normal photos.
-> data/white.json"""
import json, signal, sys, time, urllib.request
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(180)
A = "/home/mjarnold/advent-work/albino-pilot/"
M = "/home/mjarnold/advent-work/misid-axes/"
SP = [("Sciurus carolinensis", "Gray squirrel", 28599647), ("Turdus migratorius", "American robin", 465521426),
      ("Buteo jamaicensis", "Red-tailed hawk", 112417889), ("Passer domesticus", "House sparrow", 171373967),
      ("Corvus brachyrhynchos", "American crow", 258479220)]
LS = json.load(open(A + "data/labelset_d.json"))
names = json.load(open(A + "data/text_d_names.json"))
T = np.load(A + "data/text_d.npy")
emb = {}
for f in ("emb.npz", "emb_b.npz"):
    Z = np.load(A + "data/" + f)
    emb.update({int(p): e for p, e in zip(Z["photo_id"], Z["emb"])})
CH = {v["photo_id"]: v for v in json.load(open("/home/mjarnold/advent-work/coat-direction/data/chosen.json")).values()}
D = json.load(open(A + "results_d.json"))["by_species"]
I = json.load(open(M + "results_i.json"))
Pp = json.load(open(M + "results_p.json"))
P = [p for p in json.load(open(M + "data/preds_i.json")) if p["axis"] == "white"]
Q = json.load(open(M + "results_q.json"))
out = {"rows": [], "day7": [], "harm": {k: I["harm"][k] for k in ("before", "after", "gained", "lost")},
       "n_normal_all": I["n"]["normal"], "n_species_all": I["n"]["species"],
       "q_harm": {k: Q["cost"][k] for k in ("before", "after", "gained", "lost")}}
assert Q["cost"]["before"] == I["harm"]["before"] and len(Q["photos"]) == len(P)
for sp, common, pid in SP:
    x = [p for p in P if p["species"] == sp]
    out["rows"].append(dict(species=sp, common=common, n_normal=D["normal|" + sp]["n"], normal=D["normal|" + sp]["top1"],
                            photos=[[p["before"] == sp, Q["photos"][str(p["photo_id"])][1] == sp, p["after"] == sp] for p in x],
                            wrong=[[n, k] for n, k, _ in Pp["lists"]["white|" + sp]]))
    top = names[int(np.argmax(emb[pid] @ T.T))]
    r = urllib.request.Request(f"https://api.inaturalist.org/v1/observations/{CH[pid]['obs_id']}",
                               headers={"User-Agent": "misid-media-credits/1.0"})
    o = json.load(urllib.request.urlopen(r, timeout=30))["results"][0]
    ph = next(q for q in o["photos"] if q["id"] == pid)
    assert ph["license_code"] in ("cc-by", "cc0"), (pid, ph["license_code"])
    out["day7"].append(dict(species=sp, common=common, photo_id=pid, path=A + CH[pid]["img"], named=LS[top]["common"],
                            right=top == sp, credit=o["user"].get("name") or o["user"]["login"], license=ph["license_code"]))
    time.sleep(1)
for r in out["rows"]:
    b, q, a = (sum(p[j] for p in r["photos"]) for j in range(3))
    print(f"{r['common']:15s} normal {r['normal']:.2f}  white {b}/{len(r['photos'])} -> ref {q}, adapter {a}")
for d in out["day7"]:
    print("day7", d["common"], d["named"], d["right"], d["license"], d["credit"])
print("normals", out["n_normal_all"], "adapter", out["harm"], "ref", out["q_harm"])
json.dump(out, open("data/white.json", "w"), indent=1)
