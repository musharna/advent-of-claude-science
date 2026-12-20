"""Flower-pixel color features (Day 20 audit fg_extract.feats, unchanged) for the Day 19 round-1 AOS test photos.
Usage: cwd = this folder; python fg_aos.py  -> fg_aos.npz (id, f: 586 = 578 hist + 8 scalars)."""

import csv
import signal
import sys
from multiprocessing import Pool

import numpy as np

signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)))
signal.alarm(20 * 60)
sys.path.insert(0, "/home/mjarnold/advent-work/audit-day20/science")
import fg_extract as fg  # noqa: E402

if __name__ == "__main__":
    R = list(csv.DictReader(open("/home/mjarnold/advent-of-claude-science/day19-color-forms/round1/results/preds_real.csv")))
    ids = [r["id"] for r in R]
    paths = ["/mnt/c/advent-bulk/color-forms/aos/" + i.split("/")[-1] + ".jpg" for i in ids]
    with Pool(4) as pool:
        out = pool.map(fg.feats, paths, chunksize=8)
    bad = [p for p, o in zip(paths, out) if o is None]
    assert not bad, bad
    np.savez("fg_aos.npz", id=np.array(ids), f=np.stack(out))
    print("done", len(ids))
