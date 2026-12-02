"""The unfolding pipeline: stem line routed base -> tip over SAM 3 stem pixels, folds on it, each leaf
moved whole with the stem one of its ends touches, tape dropped, parts rotated (`build`).
Inputs: ../cutout/masks/A/<sheet>.png, out/sam3/<tag>_{stem,leaf,flower,tape}.npz, the hand silhouettes.
Outputs: out/layers_<NAME>_{drop,attach}[_overlay].png + .txt; out/controls_round10.txt; out/layers_batch.csv.
Usage: python unfold.py NAME KEY BASEX,BASEY TIPX,TIPY [TAG] | controls | batch"""

import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.graph import route_through_array

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import marks
import overlay_fig
import render

folds, skeleton, d = render.folds, render.skeleton, render.d
RES, W2, SKIP = render.RES, render.W2, render.SKIP
SAM = os.path.join(HERE, "out", "sam3")
TOUCH = 0.3 * RES  # a leaf end within 3 mm of a stem is attached to it
EIGHT = np.ones((3, 3), bool)


def load_layers(key, tag, A=None):
    A = d.load_cut("A", key) if A is None else A
    h, w = A.shape

    def get(name):
        z = np.load(os.path.join(SAM, f"{tag}_{name}.npz"))["masks"]
        return [
            cv2.resize(x.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) > 0.5
            for x in z
        ]

    return dict(
        A=A, stem=get("stem"), leaf=get("leaf"), flower=get("flower"), tape=get("tape")
    )


def union(L, name):
    return np.any(L[name], axis=0) if len(L[name]) else np.zeros(L["A"].shape, bool)


def bridge(stem, reach=3.0 * RES, max_deg=25.0):
    """Join stem pieces that carry on in a straight line across a gap (a leaf or tape lying over the stem).
    Returns the mask of the joining lines."""
    lab, n = ndi.label(stem, EIGHT)
    comps = []
    for c in range(1, n + 1):
        ys, xs = np.nonzero(lab == c)
        if len(ys) < 12:
            continue
        pts = np.column_stack([xs, ys]).astype(float)
        _, _, vt = np.linalg.svd(pts - pts.mean(0), full_matrices=False)
        t = (pts - pts.mean(0)) @ vt[0]
        ends_ = []
        for sel in (t <= np.quantile(t, 0.03), t >= np.quantile(t, 0.97)):
            e = pts[sel].mean(0)
            local = pts[np.hypot(*(pts - e).T) <= 2.0 * RES]
            out = e - local.mean(0)  # points out of the piece, along its last 2 cm
            ends_.append((e, out / max(1e-6, np.hypot(*out))))
        comps.append((len(ys), ends_))
    lines = np.zeros(stem.shape, np.uint8)
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            for ea, oa in comps[i][1]:
                for eb, ob in comps[j][1]:
                    v = eb - ea
                    dist = float(np.hypot(*v))
                    if dist < 1 or dist > reach:
                        continue
                    ok = True
                    for size, o, vv in ((comps[i][0], oa, v), (comps[j][0], ob, -v)):
                        if (
                            size >= 150
                        ):  # a short scrap has no reliable direction of its own
                            ang = np.degrees(np.arccos(np.clip(o @ vv / dist, -1, 1)))
                            ok &= ang <= max_deg
                    if ok and max(comps[i][0], comps[j][0]) >= 150:
                        cv2.line(
                            lines,
                            tuple(int(round(q)) for q in ea),
                            tuple(int(round(q)) for q in eb),
                            1,
                            3,
                        )
    return lines > 0


def stem_line(L, base, tip):
    stem = union(L, "stem")
    stem = stem | bridge(stem)
    organs = stem | union(L, "leaf") | union(L, "flower") | L["A"]
    cost = np.full(stem.shape, 60.0)
    cost[organs] = 15.0
    cost[stem] = 1.0
    path, _ = route_through_array(
        cost,
        (int(base[1]), int(base[0])),
        (int(tip[1]), int(tip[0])),
        fully_connected=True,
        geometric=True,
    )
    P = np.array(path, float)[:, ::-1]
    k = np.ones(15) / 15  # smooth the pixel staircase the same amount everywhere
    Ps = np.column_stack(
        [np.convolve(np.pad(P[:, i], 7, mode="edge"), k, mode="valid") for i in (0, 1)]
    )
    return Ps, stem


def ends(mask):
    ys, xs = np.nonzero(mask)
    pts = np.column_stack([xs, ys]).astype(float)
    c = pts.mean(0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    t = (pts - c) @ vt[0]
    lo, hi = np.quantile(t, [0.03, 0.97])
    return pts[t <= lo].mean(0), pts[t >= hi].mean(0)


def build(L, base, tip, variant, force=None):
    """Pixels come from the fine cutout; the organ masks only label them. SAM 3 also calls the root
    ball a flower. A leaf moves with the stem one of its ends touches: a leaf is attached at an end,
    while one lying across a stem touches it mid-blade. A leaf touching no stem is disjunct: variant
    `drop` leaves it out, `attach` slides its nearer end onto the stem.
    force=(point, cm): controls only; put the one fold `cm` along the stem line from `point`."""
    from skimage.segmentation import watershed

    P, stem = stem_line(L, base, tip)
    turns = folds.turns_on(P)
    if force is not None:
        i = int(np.argmin(np.hypot(*(P - np.asarray(force[0])).T)))
        arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        want = (
            arc[i] + force[1] * RES
            if arc[-1] - arc[i] > (force[1] + 1) * RES
            else arc[i] - force[1] * RES
        )
        turns = [int(np.argmin(np.abs(arc - want)))]
    n = len(P)
    pseg = (
        np.searchsorted(np.array(turns), np.arange(n), side="right")
        if turns
        else np.zeros(n, int)
    )
    nseg = len(turns) + 1
    phis = []
    for t in turns:
        d1 = skeleton._unit(P[max(0, t - SKIP)] - P[max(0, t - SKIP - W2)])
        d2 = skeleton._unit(P[min(n - 1, t + SKIP + W2)] - P[min(n - 1, t + SKIP)])
        phis.append(float(np.arctan2(d1[1], d1[0]) - np.arctan2(d2[1], d2[0])))
    grow = lambda mk, r: cv2.dilate(mk.astype(np.uint8), d._disk(r)) > 0
    leaves = [grow(x, 2) for x in L["leaf"] if x.sum() >= 20]
    organ = grow(stem, 2) | grow(union(L, "flower"), 2)
    for x in leaves:
        organ |= x
    tape = grow(union(L, "tape"), 1) & ~organ
    clean = L["A"] & ~tape
    Pi = P.round().astype(int)
    line = np.zeros(clean.shape, bool)
    line[Pi[:, 1], Pi[:, 0]] = True
    plant = render.membership.plant_of(clean | line, P) & clean
    # seeds: this plant's stem by part; stems the line never touches are other plants
    axis_tree = cKDTree(P)
    FOREIGN = nseg + 1
    mk = np.zeros(clean.shape, np.int32)
    slab, ns = ndi.label(grow(stem, 1), EIGHT)
    own = np.unique(slab[grow(line, 3)])
    for c in range(1, ns + 1):
        comp = (slab == c) & plant
        if c in own:
            yy, xx = np.nonzero(comp)
            dist, near = axis_tree.query(np.column_stack([xx, yy]))
            keep = (
                dist <= 0.4 * RES
            )  # the stem itself; branches get their part by flooding from it
            mk[yy[keep], xx[keep]] = pseg[near[keep]] + 1
        elif comp.any():
            cy, cx = np.nonzero(comp)
            if (
                max(np.ptp(cy), np.ptp(cx)) >= 3.0 * RES
            ):  # a stem 3 cm long that the line never touches
                mk[comp] = FOREIGN
    mk[line & plant] = (
        pseg[axis_tree.query(np.column_stack(np.nonzero(line & plant)[::-1]))[1]] + 1
    )
    # where the stem runs hidden under or along a leaf the model calls it leaf; the stem keeps its width there
    stem0 = union(L, "stem")
    anyleaf = np.zeros(clean.shape, bool)
    for x in leaves:
        anyleaf |= x
    bare = (
        line & stem0 & clean & ~grow(anyleaf, 3)
    )  # stem line in the open: the fine cutout shows its true width
    if bare.any():
        dtc = cv2.distanceTransform(clean.astype(np.uint8), cv2.DIST_L2, 5)
        half = float(np.median(dtc[bare]))
        isbare = bare[Pi[:, 1], Pi[:, 0]]
        ishid = (line & ~grow(stem0, 1))[Pi[:, 1], Pi[:, 0]]
        wline = dtc[Pi[:, 1], Pi[:, 0]]
        tube = np.zeros(clean.shape, np.uint8)
        for i in np.nonzero(ishid)[
            0
        ]:  # width of the nearest 3 cm of open stem on either side
            lo_, hi_ = int(max(0, i - 3 * RES)), int(min(n, i + 3 * RES))
            loc = wline[lo_:hi_][isbare[lo_:hi_]]
            cv2.circle(
                tube,
                (int(Pi[i, 0]), int(Pi[i, 1])),
                int(np.ceil(np.median(loc) if len(loc) else half)) + 1,
                1,
                -1,
            )
        hidden = (tube > 0) & plant & (mk == 0)
        yy, xx = np.nonzero(hidden)
        if len(yy):
            mk[yy, xx] = pseg[axis_tree.query(np.column_stack([xx, yy]))[1]] + 1
    trees = []
    for k in range(nseg):
        yy, xx = np.nonzero(mk == k + 1)
        trees.append(
            (cKDTree(np.column_stack([xx, yy])), np.column_stack([xx, yy]))
            if len(yy)
            else None
        )
    notes, moved, later = [], [], []
    for j, leaf in enumerate(leaves):
        body = leaf & clean
        if body.sum() < 20:
            continue
        e1, e2 = ends(body)
        cands = []
        for k in range(nseg):
            if trees[k] is None:
                continue
            for e, f in ((e1, e2), (e2, e1)):
                dd, ii = trees[k][0].query(e)
                idx = np.nonzero(pseg == k)[0]
                i = idx[np.argmin(np.hypot(*(P[idx] - e).T))]
                a_, b_ = max(idx[0], i - W2), min(idx[-1], i + W2)
                up = float(
                    skeleton._unit(P[b_] - P[a_]) @ skeleton._unit(f - e)
                )  # +1: the leaf points toward the stem's tip
                cands.append((float(dd), k, e, trees[k][1][ii], up))
        if not cands:
            continue
        nearest = min(c[0] for c in cands)
        inplant = (body & plant).sum() >= 0.5 * body.sum()
        if (
            inplant and nearest <= TOUCH + np.sqrt(body.sum()) * 0.12
        ):  # the blunt end of a broad leaf
            # where two stems are equally close (at a bend), a leaf belongs to the one it points up along
            gap, k, e, onstem, up = max(
                (c for c in cands if c[0] <= nearest + 0.5 * RES), key=lambda c: c[4]
            )
            mk[body & (mk == 0)] = k + 1
            if len({c[1] for c in cands if c[0] <= nearest + 0.5 * RES}) > 1:
                notes.append(
                    f"leaf {j}: at the bend, {body.sum() / RES**2:.1f} cm2, given to part {k} (points along it {up:+.2f})"
                )
        elif inplant:
            later.append(body)  # on a branch: takes the part its branch gets
        elif body.sum() >= 0.3 * RES**2 and nearest <= 1.5 * RES:
            gap, k, e, onstem, up = min(cands, key=lambda c: c[0])
            notes.append(
                f"leaf {j}: disjunct, {body.sum() / RES**2:.1f} cm2, {gap / RES:.1f} cm from the stem, {'attached' if variant == 'attach' else 'left out'}"
            )
            if variant == "attach":
                moved.append((body, np.round(onstem - e).astype(int), k))
    flood = watershed(
        np.zeros(clean.shape, np.uint8), markers=mk, mask=plant | (mk > 0)
    )
    for body in later:
        v = flood[body & plant]
        v = v[v > 0]
        if len(v):
            flood[body & plant] = np.bincount(v).argmax()
    seg = np.where((flood >= 1) & (flood <= nseg), flood - 1, -1)
    foreign = int((flood == FOREIGN).sum())
    for body, shift, k in moved:
        yy, xx = np.nonzero(body)
        ny, nx = yy + shift[1], xx + shift[0]
        ok = (ny >= 0) & (ny < seg.shape[0]) & (nx >= 0) & (nx < seg.shape[1])
        free = seg[ny[ok], nx[ok]] < 0
        seg[ny[ok][free], nx[ok][free]] = k
    ys, xs = np.nonzero(seg >= 0)
    notes.insert(
        0,
        f"stem half-width {half if bare.any() else float('nan'):.1f} px, stem line {n / RES:.1f} cm, folds found {len(turns)} at {[tuple(int(v) for v in P[t]) for t in turns]}, plant {len(ys) / RES**2:.1f} cm2, given to other plants {foreign / RES**2:.1f} cm2, tape removed {(tape & L['A']).sum() / RES**2:.1f} cm2",
    )
    loose = [
        (np.nonzero(body), shift, k) for body, shift, k in moved
    ]  # where each attached loose piece came from
    return dict(
        P=P,
        turns=turns,
        phis=phis,
        ys=ys,
        xs=xs,
        seg=seg[ys, xs],
        overlap=False,
        shape=seg.shape,
        loose=loose,
    ), notes


def main():
    name, key = sys.argv[1], sys.argv[2]
    tag = sys.argv[5] if len(sys.argv) > 5 else key
    L = load_layers(key, tag)
    base, tip = [
        marks.snap(L["A"], np.array([float(v) for v in a.split(",")]))
        for a in sys.argv[3:5]
    ]
    sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
    S, hcm, _ = d.load_sil(sp[name])
    with Pool(8) as pool:
        for variant in ("drop", "attach"):
            pp, notes = build(L, base, tip, variant)
            strict, free, dd = render.score_both(S, pp, pool)
            lines = [
                f"{name} [{variant}] hand {hcm:.1f} cm  strict {strict['f1']:.3f}  angle-free {free['f1']:.3f}  angle moved {dd}"
            ] + notes
            print("\n".join(lines), flush=True)
            with open(
                os.path.join(HERE, "out", f"layers_{name}_{variant}.txt"), "w"
            ) as fh:
                fh.write("\n".join(lines) + "\n")
            M = np.zeros(pp["shape"], bool)
            M[pp["ys"], pp["xs"]] = True
            overlay_fig.figure(
                M,
                S,
                pp,
                dd,
                [pp["P"][t] for t in pp["turns"]],
                os.path.join(HERE, "out", f"layers_{name}_{variant}.png"),
            )
            U = render.render(
                pp, None
            )  # overlay at the code's own angle: gray both, orange code only, blue hand only
            r = d.register(S, U)
            T = d.warp(S.astype(np.float32), r["theta"], r["scale"]) > 0.5
            Hm = np.zeros(U.shape, bool)
            t, l = int(r["top"]), int(r["left"])
            y0, x0, y1, x1 = (
                max(0, t),
                max(0, l),
                min(U.shape[0], t + T.shape[0]),
                min(U.shape[1], l + T.shape[1]),
            )
            Hm[y0:y1, x0:x1] = T[y0 - t : y1 - t, x0 - l : x1 - l]
            img = np.full(U.shape + (3,), 251, np.uint8)
            img[U & Hm], img[U & ~Hm], img[Hm & ~U] = (
                (150, 150, 150),
                (220, 110, 40),
                (50, 100, 200),
            )
            oy, ox = np.nonzero(U | Hm)
            cv2.imwrite(
                os.path.join(HERE, "out", f"layers_{name}_{variant}_overlay.png"),
                img[oy.min() - 10 : oy.max() + 10, ox.min() - 10 : ox.max() + 10, ::-1],
            )


def cmd_controls():
    """Planted-fold controls on the sheet photos written by planted_fold.py, in out/ctl/."""
    import json

    C = os.path.join(HERE, "out", "ctl")
    ctl_marks = json.load(open(os.path.join(C, "marks.json")))
    sils = {t[0]: t[1] for t in skeleton.control_picks()}
    cases = []
    for name, mk in ctl_marks.items():
        S = sils[name]
        Ap = np.array(d.Image.open(os.path.join(C, f"{name}_A_planted.png"))) > 127
        Lp = load_layers(mk["key"], f"ctl_{name}_planted", A=Ap)
        Ls = load_layers(mk["key"], f"ctl_{name}_straight")
        sp_, ss_ = Lp["A"], Ls["A"]
        tip_p, base_p = (
            marks.snap(sp_, np.array(mk["tip"])),
            marks.snap(sp_, np.array(mk["base_planted"])),
        )
        tip_s, base_s = (
            marks.snap(ss_, np.array(mk["tip"])),
            marks.snap(ss_, np.array(mk["base_straight"])),
        )
        snapped = (
            max(
                np.hypot(*(tip_p - mk["tip"])), np.hypot(*(base_p - mk["base_planted"]))
            )
            / RES
        )
        pp, notes = build(Lp, base_p, tip_p, "attach")
        where = [
            float(np.hypot(*(pp["P"][t] - mk["point"])) / RES) for t in pp["turns"]
        ]
        cases.append(
            (
                name,
                "planted",
                S,
                pp,
                f"folds {len(pp['turns'])}, cm from planted point {[round(v, 1) for v in where]}, marks snapped {snapped:.1f} cm",
            )
        )
        off = dict(pp, turns=[], phis=[], seg=np.zeros_like(pp["seg"]))
        cases.append((name, "off", S, off, ""))
        pm, _ = build(Lp, base_p, tip_p, "attach", force=(mk["point"], 3.0))
        cases.append(
            (
                name,
                "misplaced",
                S,
                pm,
                f"fold forced {float(np.hypot(*(pm['P'][pm['turns'][0]] - mk['point'])) / RES):.1f} cm from planted point",
            )
        )
        ps, _ = build(Ls, base_s, tip_s, "attach")
        cases.append((name, "straight", S, ps, f"folds {len(ps['turns'])}"))
    with Pool(6) as pool:
        res = pool.map(
            render._reg, [(S, pp, None) for _, _, S, pp, _ in cases if pp is not None]
        )
    it = iter(res)
    lines, fail = [], []
    for name, kind, S, pp, info in cases:
        f1 = next(it)[0] if pp is not None else float("nan")
        lines.append(f"{kind:10s} {name:12s} strict {f1:.3f}  [{info}]")
        nf = len(pp["turns"]) if pp is not None else -1
        if kind == "planted":
            near = (
                pp is not None
                and nf == 1
                and float(
                    np.hypot(*(pp["P"][pp["turns"][0]] - ctl_marks[name]["point"]))
                )
                <= 1.5 * RES
            )
            if not (near and f1 >= 0.90):
                fail.append(f"control 1 failed for {name}: folds {nf}, strict {f1:.3f}")
        elif kind == "straight" and not (nf == 0 and f1 >= 0.90):
            fail.append(f"control 2 failed for {name}: folds {nf}, strict {f1:.3f}")
        elif kind == "off" and not f1 < 0.85:
            fail.append(
                f"control 3 failed for {name}: still-folded plant scores {f1:.3f}"
            )
        elif kind == "misplaced" and not f1 < 0.90:
            fail.append(
                f"control 4 failed for {name}: fold 3 cm off still scores {f1:.3f}"
            )
        if pp is not None and kind in ("planted", "straight"):
            cv2.imwrite(
                os.path.join(C, f"result_{name}_{kind}.png"),
                (~render.render(pp)).astype(np.uint8) * 255,
            )
    if len(cases) != 12:
        fail.append(f"controls ran {len(cases)} cases, expected 12")
    out = "\n".join(lines + fail + ["PASS" if not fail else "FAIL"])
    open(os.path.join(HERE, "out", "controls_round10.txt"), "w").write(out + "\n")
    print(out)


# root end and tip of the bent plants, marked by eye on the organ-labeled cutout
BATCH = {
    "Paludosa1": ("paludosa", (135, 888), (527, 112)),
    "Brevifolia1": ("brevifolia", (205, 1040), (655, 405)),
    "Boykinii1": ("boykinii", (500, 930), (672, 490)),
    "Boykinii2": ("boykinii", (165, 1085), (370, 455)),
    "Puberula1": ("puberula", (262, 1035), (650, 570)),
    "Glandulosa1": ("glandulosa", (452, 1290), (1040, 1035)),
}


def overlay(S, pp, path, dphi=None):
    """Code's unfold (own angle, or moved by dphi degrees per fold) on the hand silhouette: gray both, orange code only, blue hand only."""
    U = render.render(pp, dphi)
    r = d.register(S, U)
    T = d.warp(S.astype(np.float32), r["theta"], r["scale"]) > 0.5
    Hm = np.zeros(U.shape, bool)
    t, l = int(r["top"]), int(r["left"])
    y0, x0, y1, x1 = (
        max(0, t),
        max(0, l),
        min(U.shape[0], t + T.shape[0]),
        min(U.shape[1], l + T.shape[1]),
    )
    Hm[y0:y1, x0:x1] = T[y0 - t : y1 - t, x0 - l : x1 - l]
    img = np.full(U.shape + (3,), 251, np.uint8)
    img[U & Hm], img[U & ~Hm], img[Hm & ~U] = (
        (150, 150, 150),
        (220, 110, 40),
        (50, 100, 200),
    )
    oy, ox = np.nonzero(U | Hm)
    cv2.imwrite(
        path,
        img[
            max(0, oy.min() - 10) : oy.max() + 10,
            max(0, ox.min() - 10) : ox.max() + 10,
            ::-1,
        ],
    )
    return U, Hm, r


def cmd_batch():
    import csv

    day1 = {
        r["name"]: float(r["f1"])
        for r in csv.DictReader(
            open(os.path.join(HERE, "..", "cutout", "out", "scores.csv"))
        )
        if r["method"] == "A" and r["kind"] == "real"
    }
    sp = {os.path.basename(p)[8:-4]: p for p, _ in d.pairs()}
    out_csv = os.path.join(HERE, "out", "layers_batch.csv")
    rows = (
        list(csv.DictReader(open(out_csv))) if os.path.exists(out_csv) else []
    )  # resume: keep finished plants
    with Pool(8) as pool:
        for name, (key, b, t) in BATCH.items():
            if any(r["name"] == name for r in rows):
                continue
            L = load_layers(key, key)
            S, hcm, _ = d.load_sil(sp[name])
            base, tip = (
                marks.snap(L["A"], np.array(b, float)),
                marks.snap(L["A"], np.array(t, float)),
            )
            pp, notes = build(L, base, tip, "attach")
            strict, free, dd = render.score_both(S, pp, pool)
            rows.append(
                dict(
                    name=name,
                    hand_cm=round(hcm, 1),
                    cutout_only=round(day1[name], 3),
                    strict=round(strict["f1"], 3),
                    angle_free=round(free["f1"], 3),
                    angle_moved=" ".join(str(v) for v in dd),
                    folds=len(pp["turns"]),
                    notes=" | ".join(notes),
                )
            )
            print(rows[-1], flush=True)
            M = np.zeros(pp["shape"], bool)
            M[pp["ys"], pp["xs"]] = True
            overlay_fig.figure(
                M,
                S,
                pp,
                dd,
                [pp["P"][i] for i in pp["turns"]],
                os.path.join(HERE, "out", f"layers_{name}_attach.png"),
            )
            overlay(
                S, pp, os.path.join(HERE, "out", f"layers_{name}_attach_overlay.png")
            )
            with open(out_csv, "w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)


if __name__ == "__main__":
    {"controls": cmd_controls, "batch": cmd_batch}.get(
        sys.argv[1] if len(sys.argv) > 1 else "", main
    )()
