"""Tile rule: each slot takes its first unused alternate (closest to the slot's score quantile) where SAM 3 found the
animal with a box >= 180 px on its long side, and that passes the eye checks in EXCLUDE (one whole animal, looks like
its group, no overlay), and whose score is nearer its own slot's target (the closest alternate's score) than any other
target in the same group, so a slot never shows another slot's score. Run from coat-direction -> data/chosen.json"""
import json
C = json.load(open("data/candidates.json")); B = json.load(open("data/bbox_all.json"))
X = json.load(open("data/exclude.json"))  # photo_id -> reason
TG = {k: a[0][a[0]["key"]] for k, a in C.items()}
def owns(k, v):
    g = k.split("@")[0]
    return all(abs(v - TG[k]) <= abs(v - TG[o]) for o in TG if o != k and o.split("@")[0] == g)
out, used, log = {}, set(), []
for k, alts in C.items():
    for n, a in enumerate(alts, 1):
        pid = str(a["photo_id"]); b = B.get(pid)
        why = ("used" if a["photo_id"] in used else "no animal" if b is None
               else "small" if max(b[2] - b[0], b[3] - b[1]) < 180 else X.get(pid) or (None if owns(k, a[a["key"]]) else "nearer another slot"))
        if why is None:
            a["img"] = ("images_b/" if a["set"] != "normal" and a.get("source") != "project" else "images/") + f"{pid}.jpg"
            out[k] = a; used.add(a["photo_id"]); log.append(f"{k}: alt {n}"); break
        log.append(f"{k}: alt {n} skipped ({why})")
    else:
        log.append(f"{k}: EMPTY")
json.dump(out, open("data/chosen.json", "w"), indent=0)
json.dump({k: B[str(v["photo_id"])] for k, v in out.items()}, open("data/bbox.json", "w"))
open("data/choose_log.txt", "w").write("\n".join(log) + "\n")
print("\n".join(l for l in log if "skipped (small)" not in l and "no animal" not in l))
