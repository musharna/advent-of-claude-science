"""The 39 outlines as plant-only masks (scale bar and label removed), each at its own scale.
In: the outline PNGs of 10.5281/zenodo.21764522, in the folder named by the variable OUTLINES (default: outlines/)."""

import glob, os, re, sys
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "day22-pressed-lobelia", "measure"))
import extract as E

D = os.environ.get("OUTLINES", os.path.join(HERE, "outlines"))
FIX = {"flaccidfolia": "flaccidifolia", "nuttalli": "nuttallii"}


def load():
    out = []
    for p in sorted(glob.glob(D + "/Lobelia_*.png")):
        n = os.path.basename(p)[8:-4]
        sp = re.sub(r"\d+$", "", n).lower()
        sp = FIX.get(sp, sp)
        m = E.load_mask(p)
        lab, k, bar = E.find_bar(m)
        m = m & (lab != bar[0])
        sl = bar[1]
        bx = np.zeros_like(m)
        bx[max(sl[0].start - 60, 0) : sl[0].stop + 60, max(sl[1].start - 30, 0) : sl[1].stop + 60] = True
        lab, k = ndi.label(m, np.ones((3, 3)))
        sz = ndi.sum(m, lab, range(1, k + 1))
        inb = ndi.sum(m & bx, lab, range(1, k + 1))
        big = 1 + int(np.argmax(sz))
        keep = np.isin(lab, [i + 1 for i in range(k) if i + 1 == big or (inb[i] < 0.5 * sz[i])])
        ys, xs = np.where(keep)
        out.append((n, sp, keep[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1], bar[2]))
    return out


if __name__ == "__main__":
    L = load()
    print(len(L), len({l[1] for l in L}))
    for n, sp, m, b in L:
        cm = 10 / b  # the bar is 10 cm
        print(f"{n:20s} {sp:18s} {m.shape[0] * cm:6.1f} x {m.shape[1] * cm:5.1f} cm  bar {b} px")
