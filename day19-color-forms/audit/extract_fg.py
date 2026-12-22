"""Flower-pixel color features (Day 20 audit fg_extract.feats, unchanged: Day 11 mask and bins) for every Day 19 photo
not already extracted: round-2 Flickr + AOS, round-1 concolor + AOS. Output fg_day19.npz (id, f: 578 hist + 8 scalars)."""
import csv, signal, sys, time
from multiprocessing import Pool
import numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
sys.path.insert(0, "/home/mjarnold/advent-work/audit-day20/science")
import fg_extract as fg
signal.alarm(45 * 60)
B, W = "/mnt/c/advent-bulk/purpurata/", "/home/mjarnold/advent-work/"
if __name__ == "__main__":
    ids = []
    for p in ("color-forms-r2/data/manifest_r2.csv", "color-forms-r2/data/manifest_aos.csv",
              "color-forms-family/data/manifest_concolor.csv", "color-forms-family/data/manifest_aos.csv"):
        ids += [r["id"] for r in csv.DictReader(open(W + p))]
    ids = list(dict.fromkeys(ids)); t0 = time.time(); out = []
    with Pool(6) as pool:
        for k, o in enumerate(pool.imap(fg.feats, [B + i + ".jpg" for i in ids], chunksize=32)):
            out.append(o)
            if k % 2000 == 0: print(k, len(ids), round(time.time() - t0), flush=True)
    bad = [i for i, o in zip(ids, out) if o is None]
    print("failed", len(bad), bad[:5], flush=True); assert len(bad) <= 5
    np.savez("fg_day19.npz", id=np.array(ids), f=np.stack([o if o is not None else np.full(586, np.nan, np.float32) for o in out]))
    print("EXTRACT DONE", len(ids), round(time.time() - t0), flush=True)
