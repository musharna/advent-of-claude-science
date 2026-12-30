"""Candidate shape measures for the 39 outlines. No DNA is read here."""

import numpy as np
from PIL import Image
from skimage.graph import MCP_Geometric
from load import load

N = 25


def small(m, H=700):
    s = H / m.shape[0]
    w = max(int(round(m.shape[1] * s)), 8)
    a = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize((w, H), Image.BOX)) / 255.0
    return np.pad(a, 6)


def geo(a):
    """distance along the plant from its base; gaps in thin stems cost more but do not stop the path"""
    on = a > 0.15
    ys, xs = np.where(on)
    low = ys > ys.max() - 0.02 * (ys.max() - ys.min())
    c = MCP_Geometric(np.where(on, 1.0, 12.0))
    d, _ = c.find_costs([(ys.max(), int(np.median(xs[low])))])
    return on, d


def profile(m):
    a = small(m)
    on, d = geo(a)
    L = np.percentile(d[on], 99.8)
    b = np.minimum((d[on] / L * N).astype(int), N - 1)
    return np.bincount(b, a[on], N) / (
        L * L / N
    )  # mean outline width in each step, as a share of plant length


def upright(m):
    a = small(m)
    r = a.sum(1)[6:-6]
    return np.array([x.mean() for x in np.array_split(r[::-1], N)]) / 700


def traits(m):
    p = profile(m)
    a = small(m)
    on, d = geo(a)
    L = np.percentile(d[on], 99.8)
    c = np.arange(N) / N
    from scipy import ndimage as ndi

    dt = ndi.distance_transform_edt(on)
    er = float((dt > 0.006 * L).sum() / on.sum())
    per = (on & ~ndi.binary_erosion(on)).sum()
    return np.array(
        [
            np.log(p.mean()),
            (p * c).sum() / p.sum(),
            np.log(p.max() / p.mean()),
            np.log(per / L),
            er,
            np.log(2 * dt.max() / L),
        ]
    )


if __name__ == "__main__":
    L = load()
    names = [l[0] for l in L]
    sp = [l[1] for l in L]
    ms = [l[2] for l in L]
    np.savez(
        "measures.npz",
        names=names,
        sp=sp,
        geo=np.array([profile(m) for m in ms]),
        up=np.array([upright(m) for m in ms]),
        traits=np.array([traits(m) for m in ms]),
        size=np.array([[np.log(m.shape[0] / 30)] for m in ms]),
    )
