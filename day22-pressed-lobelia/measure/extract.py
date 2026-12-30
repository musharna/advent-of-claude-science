#!/usr/bin/env python
"""Measures a plant from its outline: scale bar, stem, and each organ's place, side, midrib, width and area.
Units: mm on the sheet, X right, Z up, origin on the stem at the top of the roots.
Run: python extract.py OUTLINE.png OUT.json [--debug OUT.png] [--bar-cm 10]
Stops with an error when there is no single scale bar or no stem to trace."""

import json
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.interpolate import UnivariateSpline
from skimage.graph import MCP_Geometric
from skimage.measure import perimeter
from skimage.morphology import convex_hull_image

EIGHT = np.ones((3, 3), bool)


def load_mask(path):
    im = np.array(Image.open(path))
    if im.ndim == 3 and im.shape[2] == 4:
        return im[..., 3] > 128
    g = im if im.ndim == 2 else im[..., :3].mean(-1)
    return g < 128


def find_bar(mask):
    """The scale bar: one long, thin, solid horizontal rectangle."""
    lab, n = ndi.label(mask, EIGHT)
    bars = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        area = int((lab[sl] == i).sum())
        if w >= 50 and w / h >= 15 and area / (w * h) >= 0.9:
            bars.append((i, sl, w))
    if len(bars) != 1:
        raise SystemExit(f"extract: expected exactly one scale bar, found {len(bars)}")
    return lab, n, bars[0]


def rows_runs(row):
    d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))  # [start, stop)


def trace_stem(plant, px_mm):
    """Stem center x and half-width per row.

    Rows where the stem runs bare give its center directly. Where an organ covers one side, the
    free edge plus the local half-width gives it. Rows covered on both sides are bridged by a
    smooth curve. The stem's reference width is fixed from the bare stretch and may only shrink.
    """
    H = plant.shape[0]
    ys = np.where(plant.any(1))[0]
    y_top, y_bot = ys[0], ys[-1]
    runs = {y: rows_runs(plant[y]) for y in range(y_top, y_bot + 1)}
    single = [(y, r[0]) for y, r in runs.items() if len(r) == 1 and (r[0][1] - r[0][0]) < 8 * px_mm]
    if len(single) < 30:
        raise SystemExit("extract: no bare stem found")
    w0 = float(np.median([b - a for _, (a, b) in single]))
    ok = np.zeros(H, bool)
    for y, (a, b) in single:
        ok[y] = (b - a) <= 1.6 * w0 + 2
    lab, n = ndi.label(ok)
    sizes = ndi.sum(ok, lab, range(1, n + 1))
    seed = np.where(lab == 1 + int(np.argmax(sizes)))[0]
    if len(seed) < 30:
        raise SystemExit("extract: bare stem stretch too short to trace from")
    acc = {
        y: (0.5 * (runs[y][0][0] + runs[y][0][1] - 1), float(runs[y][0][1] - runs[y][0][0]), 1.0)
        for y in seed
    }
    w_seed = float(np.median([v[1] for v in acc.values()]))

    def walk(y0, step):
        y, miss, last_hit, wide = y0, 0, y0, 0
        near = sorted(acc)[-60:] if step > 0 else sorted(acc)[:60]
        px = [(yy, acc[yy][0]) for yy in near]
        wl = [acc[yy][1] for yy in near]
        while y_top <= y + step <= y_bot:
            y += step
            a = np.array(px[-60:])
            pred = np.polyval(np.polyfit(a[:, 0], a[:, 1], 1), y)
            wloc = min(float(np.median(wl[-40:])), 1.15 * w_seed) if step < 0 else float(np.median(wl[-40:]))
            best, dist = None, 1e9
            for s, e in runs[y]:
                d = 0.0 if s - 1 <= pred <= e else min(abs(pred - s), abs(pred - (e - 1)))
                if d < dist:
                    best, dist = (s, e), d
            if best is None or dist > wloc + 2:
                miss += 1
                if miss > 6 * px_mm:  # 6 mm with nothing near the line: past the end
                    break
                continue
            miss, last_hit = 0, y
            s, e = best
            w = e - s
            if w <= 1.5 * wloc + 2:
                c = 0.5 * (s + e - 1)
                acc[y] = (c, float(w), 1.0)
                px.append((y, c))
                wl.append(float(w))
                wide = 0
                continue
            wide += 1
            if step > 0 and w > 2.2 * w_seed and wide > 2 * px_mm:
                return y - wide  # going down: a run that stays wide is the root crown
            lo_free = abs(s - (pred - wloc / 2)) <= 2.0
            hi_free = abs((e - 1) - (pred + wloc / 2)) <= 2.0
            if lo_free != hi_free:
                c = s + (wloc - 1) / 2 if lo_free else (e - 1) - (wloc - 1) / 2
                acc[y] = (c, np.nan, 0.5)
                px.append((y, c))
        return last_hit

    y_apex = walk(seed[0], -1)
    y_base = walk(seed[-1], +1)
    yy = np.array(sorted(y for y in acc if y_apex <= y <= y_base))
    xc = np.array([acc[y][0] for y in yy])
    wt = np.array([acc[y][2] for y in yy])
    ww = np.array([acc[y][1] for y in yy])
    spl = UnivariateSpline(yy, xc, w=wt, k=3, s=len(yy) * 1.2)
    for _ in range(2):  # drop outliers and refit
        res = np.abs(spl(yy) - xc)
        keep = res < max(3.0, 3 * np.median(res))
        spl = UnivariateSpline(yy[keep], xc[keep], w=wt[keep], k=3, s=keep.sum() * 1.2)
    rows = np.arange(y_apex, y_base + 1)
    x_ax = spl(rows)
    g = ~np.isnan(ww)
    wmed = ndi.median_filter(ww[g], 15, mode="nearest")
    half = np.interp(rows, yy[g], wmed) / 2.0
    half = ndi.uniform_filter1d(half, 41, mode="nearest")
    return rows, x_ax, half, int(g.sum())


def centerline(org, src, px_mm):
    """Midrib of one organ: centroids of rings of equal in-organ distance from its base."""
    cost = np.where(org, 1.0, -1.0)
    mcp = MCP_Geometric(cost, fully_connected=True)
    D, _ = mcp.find_costs([tuple(p) for p in src])
    D = np.where(org, D, np.nan)
    dmax = float(np.nanmax(D))
    step = max(2.0, 1.0 * px_mm)
    nb = max(int(np.ceil(dmax / step)), 2)
    pts = [src.mean(0)]
    yy, xx = np.nonzero(org)
    dd = D[yy, xx]
    for b in range(nb):
        m = (dd >= b * step) & (dd < (b + 1) * step)
        if m.sum() >= 2:
            pts.append([yy[m].mean(), xx[m].mean()])
    tip = np.unravel_index(int(np.nanargmax(D)), D.shape)
    pts.append([float(tip[0]), float(tip[1])])
    P = np.array(pts, float)
    for _ in range(2):  # light smoothing, ends fixed
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    keep = np.concatenate([[True], seg > 1e-6])
    return P[keep]


def node_on_axis(P, rows, x_ax, half, px_mm):
    """Carry the midrib's first direction back from the contact point to the stem axis.

    Returns the node (row, col) on the axis and the distance from the contact point back to the
    stem's edge along that direction (px). Falls back to the contact row, with no extension,
    when the line does not reach the axis within 12 mm (midrib nearly parallel to the stem).
    """
    k = min(len(P) - 1, max(2, len(P) // 6))
    d = P[k] - P[0]
    d = d / np.linalg.norm(d)
    s0 = P[0][1] - np.interp(P[0][0], rows, x_ax)
    t = np.arange(0.0, 12.0 * px_mm, 0.25)
    Q = P[0][None, :] - t[:, None] * d[None, :]
    off = Q[:, 1] - np.interp(Q[:, 0], rows, x_ax)
    hit = np.where(np.sign(off) != np.sign(s0))[0]
    if len(hit) == 0 or s0 == 0:
        return float(P[0][0]), float(np.interp(P[0][0], rows, x_ax)), 0.0
    i = hit[0]
    ta = t[i - 1] + 0.25 * off[i - 1] / (off[i - 1] - off[i])
    y = P[0][0] - ta * d[0]
    hw = float(np.interp(y, rows, half))
    return float(y), float(np.interp(y, rows, x_ax)), float(ta * max(1.0 - hw / abs(s0), 0.0))


def profile(org, P, n_st=28, cut=None):
    """Half-widths either side of the midrib at n_st stations (px), by nearest-station projection.

    cut: pixels of this organ that border an overlapping neighbor. A station whose outer edge on
    one side lies on such pixels is flagged: that edge is hidden, not measured.
    """
    seg = np.diff(P, axis=0)
    L = np.linalg.norm(seg, axis=1)
    cum = np.concatenate([[0], np.cumsum(L)])
    T = seg / L[:, None]
    yy, xx = np.nonzero(org)
    Q = np.stack([yy, xx], -1).astype(float)
    best_d = np.full(len(Q), 1e18)
    best_u = np.zeros(len(Q))
    best_v = np.zeros(len(Q))
    for i in range(len(seg)):
        r = Q - P[i]
        t = np.clip(r @ T[i], 0, L[i])
        off = r - t[:, None] * T[i]
        d = (off**2).sum(1)
        v = T[i][0] * r[:, 1] - T[i][1] * r[:, 0]  # signed lateral offset
        m = d < best_d
        best_d[m], best_u[m], best_v[m] = d[m], cum[i] + t[m], v[m]
    total = cum[-1]
    edges = np.linspace(0, total, n_st + 1)
    k = np.clip(np.searchsorted(edges, best_u, side="right") - 1, 0, n_st - 1)
    hi = np.zeros(n_st)
    lo = np.zeros(n_st)
    cut_hi = np.zeros(n_st, bool)
    cut_lo = np.zeros(n_st, bool)
    cpx = cut[yy, xx] if cut is not None else np.zeros(len(yy), bool)
    for j in range(n_st):
        m = k == j
        if m.any():
            hi[j] = max(best_v[m].max(), 0)
            lo[j] = max((-best_v[m]).max(), 0)
            cut_hi[j] = cpx[m & (best_v > 0.75 * hi[j])].any()
            cut_lo[j] = cpx[m & (-best_v > 0.75 * lo[j])].any()
    st = 0.5 * (edges[:-1] + edges[1:])
    C = np.stack([np.interp(st, cum, P[:, 0]), np.interp(st, cum, P[:, 1])], -1)
    return total, st, C, lo, hi, cut_lo, cut_hi


def extract(path, bar_cm=10.0, debug=None):
    mask = load_mask(path)
    lab, n, (bar_i, bar_sl, bar_w) = find_bar(mask)
    px_cm = bar_w / bar_cm
    px_mm = px_cm / 10.0
    areas = ndi.sum(mask, lab, range(1, n + 1))
    plant_i = 1 + int(np.argmax(np.where(np.arange(1, n + 1) == bar_i, 0, areas)))
    plant = lab == plant_i
    excluded = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if i in (bar_i, plant_i):
            continue
        cy, cx = (sl[0].start + sl[0].stop) / 2, (sl[1].start + sl[1].stop) / 2
        near_bar = bar_sl[1].start - 5 <= cx <= bar_sl[1].stop + 5 and 0 < bar_sl[0].start - cy < 1.5 * px_cm
        excluded.append(
            {
                "kind": "label text" if near_bar else "fragment",
                "area_cm2": round(areas[i - 1] / px_cm**2, 4),
                "y": cy,
                "x": cx,
            }
        )
    rows, x_ax, half, n_bare = trace_stem(plant, px_mm)
    y_apex, y_base = int(rows[0]), int(rows[-1])
    ys = np.where(plant.any(1))[0]
    height_cm = (ys[-1] - ys[0] + 1) / px_cm

    # sheet coordinates: X right, Z up, origin on the stem axis at the crown top
    def to_mm(yx):
        yx = np.asarray(yx, float)
        return np.stack([(yx[..., 1] - x_ax[-1]) / px_mm, (y_base - yx[..., 0]) / px_mm], -1)

    band = np.zeros_like(plant)
    for y, xa, hw in zip(rows, x_ax, half):
        a, b = int(np.floor(xa - hw - 1)), int(np.ceil(xa + hw + 1)) + 1
        band[y, max(a, 0) : b] = True
    band &= plant
    rest = plant & ~band
    rest[y_base + 1 :] = False
    root = plant.copy()
    root[: y_base + 1] = False
    near_root = ndi.binary_dilation(root, EIGHT, iterations=2)
    olab, on = ndi.label(rest, EIGHT)
    near = ndi.binary_dilation(band, EIGHT, iterations=2)
    organs, slivers = [], 0.0
    owner = np.zeros(plant.shape, np.int32)
    min_area = 0.05 * px_cm**2
    for i, sl in enumerate(ndi.find_objects(olab), 1):
        comp = olab == i
        area = int(comp.sum())
        if area < min_area:
            slivers += area / px_cm**2
            continue
        cy, cx = np.nonzero(comp & near)
        if len(cy) == 0:
            if (comp & near_root).any():  # a spur of the root crown above the base row
                root |= comp
                continue
            raise SystemExit(f"extract: organ piece {i} does not touch the stem")
        # contact clusters along the stem: more than one means organs overlap
        order = np.argsort(cy)
        cy, cx = cy[order], cx[order]
        brk = np.where(np.diff(cy) > 2.5 * px_mm)[0] + 1
        groups = np.split(np.arange(len(cy)), brk)
        groups = [g for g in groups if len(g) >= 3] or [np.arange(len(cy))]
        merged = len(groups) > 1
        if merged:  # split by nearest contact (in-organ distance)
            cost = np.where(comp, 1.0, -1.0)
            Ds = []
            for g in groups:
                D, _ = MCP_Geometric(cost, fully_connected=True).find_costs(list(zip(cy[g], cx[g])))
                Ds.append(np.where(comp, D, np.inf))
            part = np.argmin(np.stack(Ds), 0)
            # a sliver split off a much larger neighbor goes back to it
            pa = [int((comp & (part == gi)).sum()) for gi in range(len(groups))]
            for gi in sorted(range(len(groups)), key=lambda q: pa[q]):
                if 0 < pa[gi] < 0.10 * max(pa) and pa[gi] < 1.0 * px_cm**2:
                    mine = comp & (part == gi)
                    ring = ndi.binary_dilation(mine, EIGHT) & comp & ~mine
                    if ring.any():
                        tgt = int(np.bincount(part[ring]).argmax())
                        part[mine] = tgt
                        pa[tgt] += pa[gi]
                        pa[gi] = 0
            merged = sum(a > 0 for a in pa) > 1
        for gi, g in enumerate(groups):
            org = comp & (part == gi) if len(groups) > 1 else comp
            if len(groups) > 1 and not org.any():
                continue
            if org.sum() < min_area:
                slivers += org.sum() / px_cm**2
                continue
            src = np.stack([cy[g], cx[g]], -1)
            src = src[org[src[:, 0], src[:, 1]]] if len(groups) > 1 else src
            if len(src) == 0:
                raise SystemExit(f"extract: organ piece {i}.{gi} lost its contact with the stem")
            P = centerline(org, src, px_mm)
            cutmask = ndi.binary_dilation(comp & ~org, EIGHT) & org if merged else None
            total, st, C, lo, hi, cut_lo, cut_hi = profile(org, P, cut=cutmask)
            ya, xa, t_edge = node_on_axis(P, rows, x_ax, half, px_mm)
            side = 1 if (np.nonzero(org)[1].mean() - xa) > 0 else -1
            d0 = P[min(len(P) - 1, max(2, len(P) // 5))] - P[0]
            ang = float(np.degrees(np.arctan2(abs(d0[1]), -d0[0])))  # 0 = straight up the stem
            hull = convex_hull_image(org)
            owner[org] = len(organs) + 1
            organs.append(
                {
                    "id": len(organs),
                    "attach_mm": [round(float(v), 2) for v in to_mm([ya, xa])],
                    "side": side,
                    "length_mm": round((total + t_edge) / px_mm, 2),
                    "stem_gap_mm": round(t_edge / px_mm, 2),
                    "max_width_mm": round(float((lo + hi).max()) / px_mm, 2),
                    "angle_deg": round(ang, 1),
                    "area_cm2": round(float(org.sum()) / px_cm**2, 3),
                    "solidity": round(float(org.sum()) / float(hull.sum()), 3),
                    "ragged": round(float(perimeter(org)) / (2.0 * total), 3),
                    "cut_lo": cut_lo.astype(int).tolist(),
                    "cut_hi": cut_hi.astype(int).tolist(),
                    "merged": bool(merged),
                    "midrib_mm": np.round(to_mm(C), 2).tolist(),
                    "base_mm": [round(float(v), 2) for v in to_mm(P[0])],
                    "tip_mm": [round(float(v), 2) for v in to_mm(P[-1])],
                    "lo_mm": np.round(lo / px_mm, 2).tolist(),
                    "hi_mm": np.round(hi / px_mm, 2).tolist(),
                }
            )
    root_area = float(root.sum()) / px_cm**2
    order = np.argsort([o["attach_mm"][1] for o in organs])
    remap = {int(old) + 1: new + 1 for new, old in enumerate(order)}
    organs = [dict(organs[int(i)], id=k) for k, i in enumerate(order)]
    owner = np.vectorize(lambda v: remap.get(v, 0))(owner).astype(np.int32)
    sub = np.unique(  # every k-th row from the base up, and always the apex
        np.concatenate([np.arange(0, len(rows), max(1, len(rows) // 160)), [len(rows) - 1]])
    )
    stem = {
        "axis_mm": np.round(to_mm(np.stack([rows, x_ax], -1))[::-1][sub], 2).tolist(),
        "radius_mm": np.round(half[::-1][sub] / px_mm, 3).tolist(),
        "length_mm": round(float(np.hypot(np.diff(x_ax), 1).sum()) / px_mm, 1),
        "bare_rows": int(n_bare),
        "rows": int(len(rows)),
    }
    out = {
        "source": str(path),
        "px_per_cm": round(px_cm, 3),
        "bar_cm": bar_cm,
        "bbox_height_cm": round(float(height_cm), 2),
        "y_base_px": y_base,
        "y_apex_px": y_apex,
        "x_base_px": round(float(x_ax[-1]), 2),
        "stem": stem,
        "organs": organs,
        "root_area_cm2": round(root_area, 2),
        "sliver_area_cm2": round(float(slivers), 3),
        "excluded": excluded,
    }
    if debug:
        rng = np.random.default_rng(1)
        pal = rng.integers(60, 230, (len(organs) + 1, 3))
        img = np.full(plant.shape + (3,), 255, np.uint8)
        img[plant] = (170, 170, 170)
        img[band] = (40, 40, 40)
        for k in range(1, len(organs) + 1):
            img[owner == k] = pal[k]
        big = np.array(Image.fromarray(img).resize((plant.shape[1] * 2, plant.shape[0] * 2), Image.NEAREST))
        from PIL import ImageDraw

        pim = Image.fromarray(big)
        dr = ImageDraw.Draw(pim)
        for o in organs:
            pts = [o["base_mm"]] + o["midrib_mm"] + [o["tip_mm"]]
            pix = [((p[0] * px_mm + x_ax[-1]) * 2, (y_base - p[1] * px_mm) * 2) for p in pts]
            dr.line(pix, fill=(255, 0, 0), width=2)
            dr.text(
                (pix[-1][0] + 4, pix[-1][1] - 6),
                f"{o['id']}{'m' if o['merged'] else ''}",
                fill=(0, 0, 200),
            )
        dr.line(
            [(x * 2, y * 2) for y, x in zip(rows[::8], x_ax[::8])],
            fill=(0, 200, 255),
            width=1,
        )
        pim.save(debug)
    return out, {
        "plant": plant,
        "band": band,
        "owner": owner,
        "root": root,
        "rows": rows,
        "x_ax": x_ax,
        "half": half,
    }


if __name__ == "__main__":
    a = sys.argv[1:]
    bar = float(a[a.index("--bar-cm") + 1]) if "--bar-cm" in a else 10.0
    dbg = a[a.index("--debug") + 1] if "--debug" in a else None
    res, _ = extract(a[0], bar, dbg)
    json.dump(res, open(a[1], "w"), indent=1)
    print(
        f"px/cm {res['px_per_cm']}  bbox height {res['bbox_height_cm']} cm  stem {res['stem']['length_mm']} mm  organs {len(res['organs'])}"
    )
    for o in res["organs"]:
        print(
            f"{o['id']:2d} z={o['attach_mm'][1]:6.1f} side={o['side']:+d} L={o['length_mm']:6.1f} W={o['max_width_mm']:5.1f}"
            f" ang={o['angle_deg']:5.1f} area={o['area_cm2']:6.2f} sol={o['solidity']:.2f} rag={o['ragged']:.2f}"
            f" cut={sum(o['cut_lo']) + sum(o['cut_hi']):2d} {'MERGED' if o['merged'] else ''}"
        )
    print(
        "roots",
        res["root_area_cm2"],
        "cm2; slivers",
        res["sliver_area_cm2"],
        "cm2; excluded",
        [(e["kind"], e["area_cm2"]) for e in res["excluded"] if e["area_cm2"] > 0.05],
    )
