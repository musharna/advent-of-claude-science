#!/usr/bin/env python
"""Completes the measured plant: the leaf hidden under another, one flower per node, lower leaves, roots.
plan() writes the plan (JSON); build() turns it into meshes, "pressed" as on the sheet or "living" upright.
Each item is tagged basis = measured, sheet (inferred from the outline) or assumed (from the species).
Run: python restore.py OUTLINE.png specimen.json specimen_restored.json   (about 1 minute)"""

import copy
import json
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.stats import theilslopes

import specimen_geom as SG

G = SG.G
DEG = SG.DEG
M_ROOT = 6  # material slot of the roots
A_CHOICES = (
    1.3,
    1.1,
    0.95,
    0.8,
    0.7,
    0.6,
)  # cm2 of outline per flower; plan() picks the best match
LEAFY = ("leaf", "bract")
HIDDEN_ID = 100
UP = np.array([0.0, 1.0, 0.0])  # out of the sheet


# ----------------------------------------------------------------------------- pressed parts
def pressed_stem(spec):
    A = np.asarray(spec["stem"]["axis_mm"], float)
    r = np.asarray(spec["stem"]["radius_mm"], float)
    path = np.stack([A[:, 0], np.zeros(len(A)), A[:, 1]], -1)
    mb = G.MB()
    mb.tube(path, r, 16, G.M_GREEN, (0, 1, 0, 1), ribs=5, rib_amp=0.0, n0=(1, 0, 0))
    return mb


def pressed_leaf(o, seed, teeth=True):
    """Same construction as specimen_geom.build(pose="pressed") for one leaf."""
    I = SG.leaf_intrinsic(o, np.random.default_rng([seed, o["id"]]), teeth=teeth)
    t_p = np.array([np.cos(I["theta"][0]), 0.0, np.sin(I["theta"][0])])
    l_p = np.array([-t_p[2], 0.0, t_p[0]])
    o3 = np.array([I["p0"][0], 0.0, I["p0"][1]]) - 1.0 * t_p
    I2 = dict(I, ds=np.concatenate([[I["ds"][0] + 1.0], I["ds"][1:]]))
    return SG.leaf_mesh(I2, o3, t_p, l_p)


def _item(name, kind, organ, mb, basis, M=None, color=None, on_sheet=True):
    return dict(
        name=name,
        kind=kind,
        organ=organ,
        mb=mb,
        M=np.eye(4) if M is None else M,
        basis=basis,
        color=color,
        on_sheet=on_sheet,
    )


# ----------------------------------------------------------------------------- spike
def raceme_nodes(spec, a, seed=1):
    """One node per flower. Each measured cluster holds max(1, round(area / a)) flowers, 5.5 mm
    apart along the stem and fanned about the measured direction; small buds finish the tip."""
    zf = SG.classify(spec)
    if zf is None:
        return []
    A = np.asarray(spec["stem"]["axis_mm"], float)
    H = float(A[-1, 1])
    cl = sorted(
        (o for o in spec["organs"] if o["kind"] in ("flower", "bud")),
        key=lambda o: o["attach_mm"][1],
    )
    top_open = max((o["attach_mm"][1] for o in cl if o["kind"] == "flower"), default=-1.0)
    # The spike opens from the bottom up. A short ragged organ below the highest long one is a
    # spent flower that has shed its corolla, and every organ below it is older, so spent too
    # (a withered corolla that stayed on is still long).
    z_spent = max(
        (o["attach_mm"][1] for o in cl if o["kind"] == "bud" and o["attach_mm"][1] < top_open),
        default=-1.0,
    )
    rng = np.random.default_rng([seed, 7])
    nodes = []
    for o in cl:
        z0 = o["attach_mm"][1]
        n = max(1, int(round(o["area_cm2"] / a)))
        stage = "fruit" if z0 <= z_spent else ("flower" if o["kind"] == "flower" else "bud")
        base, tip = np.asarray(o["base_mm"], float), np.asarray(o["tip_mm"], float)
        v = tip - base
        chord, ang0 = float(np.linalg.norm(v)), float(np.arctan2(v[1], v[0]))
        for j in range(n):
            sh = j - 0.5 * (n - 1)
            z = float(np.clip(z0 + 5.5 * sh, zf, H - 3.0))
            _, ts2, _ = SG.stem_point(spec, z0)
            ch = chord * (1.0 if sh == 0 else rng.uniform(0.85, 1.0))
            nodes.append(
                dict(
                    z=z,
                    side=int(o["side"]),
                    ang=ang0 + 15 * DEG * sh * o["side"],
                    chord=ch,
                    stage=stage,
                    t=float(np.clip((ch - 6.0) / 14.0, 0.2, 1.0)),
                    cluster=int(o["id"]),
                    base=(base + (z - z0) * ts2).tolist(),
                    basis="sheet",
                )
            )
    nodes.sort(key=lambda nd: nd["z"])
    _even_out(spec, nodes, H)
    z = max(nd["z"] for nd in nodes) + 4.0
    k = 0
    while z < H - 1.5:  # the tip of a spike is a crowd of small buds (assumed)
        side = 1 if k % 2 == 0 else -1
        a_xy, ts2, rs = SG.stem_point(spec, z)
        t = float(np.interp(z, [H - 14, H - 1.5], [0.5, 0.12]))
        nodes.append(
            dict(
                z=z,
                side=side,
                ang=float(np.arctan2(ts2[1], ts2[0]) - side * 24 * DEG),
                chord=6.0 + 9.0 * t,
                stage="bud",
                t=t,
                cluster=-2,
                base=(a_xy + rs * np.array([side, 0.0])).tolist(),
                basis="assumed",
            )
        )
        z += 3.0
        k += 1
    nodes.sort(key=lambda nd: nd["z"])
    for nd in nodes:
        # a leafy bract nearly as long as its flower's measured reach. A rule by height on the
        # spike (26 mm down to 5.5 mm) was tried first and fit the sheet worse.
        nd["bract"] = float(np.clip(0.8 * nd["chord"], 5.5, 26.0))
    return nodes


def _even_out(spec, nodes, H):
    """One flower per node. Inside a crowded stretch (neighbors under 18 mm apart, where the
    silhouette is one merged mass and single stalks cannot be told apart) move the nodes most of
    the way to even spacing, and keep any two at least 5 mm apart."""
    z = np.array([nd["z"] for nd in nodes])
    new = z.copy()
    i = 0
    while i < len(z):
        j = i
        while j + 1 < len(z) and z[j + 1] - z[j] < 18.0:
            j += 1
        if j - i >= 2:
            new[i : j + 1] = 0.4 * z[i : j + 1] + 0.6 * np.linspace(z[i], z[j], j - i + 1)
        i = j + 1
    for k in range(1, len(new)):
        new[k] = max(new[k], new[k - 1] + 5.0)
    if new[-1] > H - 3.0:  # more flowers than fit 5 mm apart: close them up evenly
        new = new[0] + (new - new[0]) * (H - 3.0 - new[0]) / (new[-1] - new[0])
    for nd, zn in zip(nodes, new):
        _, ts2, _ = SG.stem_point(spec, nd["z"])
        nd["base"] = (np.asarray(nd["base"], float) + (zn - nd["z"]) * ts2).tolist()
        nd["z"] = float(zn)


def _organ_mesh(nd, rng):
    if nd["stage"] == "flower":
        mb, _ = G.build_open_flower(rng)
    elif nd["stage"] == "fruit":
        mb, _ = G.build_fruit(rng)
    else:
        mb, _ = G.build_bud(rng, nd["t"])
    xmax = float(np.concatenate(mb.v, 0)[:, 0].max())
    # size from the measured reach; holding every flower to 85% of full size or more was tried
    # first and fit the sheet worse
    return mb, float(np.clip(nd["chord"] / xmax, 0.6, 1.15))


def raceme_items(spec, nodes, pose, seed=1, phi=None, up=None, mirror=False, teeth=True):
    """spec: the stem the nodes sit on (measured for "pressed", restored for "living")."""
    items = []
    for i, nd in enumerate(nodes):
        rng = np.random.default_rng([seed, 500 + i])
        mb, sc = _organ_mesh(nd, rng)
        bl = nd["bract"]
        kind = {"flower": "flower", "fruit": "fruit", "bud": "bud"}[nd["stage"]]
        if pose == "pressed":
            a_xy, ts2, rs = SG.stem_point(spec, nd["z"])
            d2 = np.array([np.cos(nd["ang"]), np.sin(nd["ang"])])
            base = np.asarray(nd["base"], float)
            if mirror:  # must-fail twin: every flower on the other side of the stem
                d2 = 2 * (d2 @ ts2) * ts2 - d2
                rel = base - a_xy
                base = a_xy + 2 * (rel @ ts2) * ts2 - rel
            sg = 1 if d2[0] >= 0 else -1
            Xf = np.array([d2[0], 0.0, d2[1]])
            Zf = np.array([-d2[1], 0.0, d2[0]]) * sg
            M = SG._matrix(
                Xf,
                np.cross(Zf, Xf),
                Zf,
                np.array([base[0], 0.0, base[1]]) - Xf,
                sc,
                0.05,
            )
            hb = np.degrees(np.arctan2(d2[1], d2[0])) - 18.0 * sg
            B = SG.synth_organ(a_xy, hb, bl, 0.34 * bl, stem_r=rs, kind="bract")
            Ib = SG.leaf_intrinsic(B, rng, teeth=teeth)
            tb = np.array([np.cos(Ib["theta"][0]), 0.0, np.sin(Ib["theta"][0])])
            bmb = SG.leaf_mesh(
                dict(Ib, ds=np.concatenate([[Ib["ds"][0] + 1.0], Ib["ds"][1:]])),
                np.array([Ib["p0"][0], 0.0, Ib["p0"][1]]) - tb,
                tb,
                np.array([-tb[2], 0.0, tb[0]]),
            )
        else:
            a_xy, ts2, rs = SG.stem_point(spec, up(nd["z"]))
            Ts = np.array([ts2[0], 0.0, ts2[1]])
            e = G.unit(np.cross(UP, Ts))
            rad = np.cos(phi[i]) * e + np.sin(phi[i]) * UP
            # angle above the horizontal, as the species holds each stage
            if nd["stage"] == "flower":
                el = rng.uniform(34, 52)
            elif nd["stage"] == "fruit":
                el = rng.uniform(40, 58)
            else:
                el = float(np.interp(nd["t"], [0, 1], [74, 46])) + rng.normal(0, 4)
            el *= DEG
            X = np.cos(el) * rad + np.sin(el) * Ts
            Z = -np.sin(el) * rad + np.cos(el) * Ts
            o3 = np.array([a_xy[0], 0.0, a_xy[1]]) + rad * rs * 0.85
            M = SG._matrix(X, np.cross(Z, X), Z, o3, sc)
            B = SG.synth_organ([0.0, 0.0], 0.0, bl, 0.34 * bl, stem_r=0.0, kind="bract")
            Ib = SG.leaf_intrinsic(B, rng, teeth=teeth)
            eb = max(el - rng.uniform(8, 16) * DEG, 6 * DEG)  # the bract sits under its flower
            bmb = SG.leaf_mesh(
                Ib,
                o3 - 0.8 * Ts,
                np.cos(eb) * rad + np.sin(eb) * Ts,
                np.cross(Ts, rad),
                droop=rng.uniform(4, 16),
                twist=rng.normal(0, 8),
                fold=rng.uniform(10, 18),
                wave=rng.uniform(0.5, 1.1),
                rng=rng,
                nv=6,
            )
        items.append(_item(f"{kind.capitalize()}_{i:02d}", kind, nd["cluster"], mb, nd["basis"], M))
        items.append(_item(f"Bract_{i:02d}", "bract_assumed", nd["cluster"], bmb, "assumed"))
    if nodes:  # the very tip: a tuft of the youngest bracts around the last buds (assumed)
        H = float(spec["stem"]["axis_mm"][-1][1])
        for k in range(5):
            rng = np.random.default_rng([seed, 800 + k])
            L = rng.uniform(4.5, 7.5)
            a_xy, ts2, rs = SG.stem_point(spec, H - 3.0 + 0.5 * k)
            if pose == "pressed":
                sd = (1 if k % 2 == 0 else -1) * (-1 if mirror else 1)
                hb = np.degrees(np.arctan2(ts2[1], ts2[0])) - sd * (8 + 7 * k)
                B = SG.synth_organ(a_xy, hb, L, 0.3 * L, stem_r=0.5 * rs, kind="bract")
                Ib = SG.leaf_intrinsic(B, rng, teeth=False)
                tb = np.array([np.cos(Ib["theta"][0]), 0.0, np.sin(Ib["theta"][0])])
                mb = SG.leaf_mesh(
                    Ib, np.array([Ib["p0"][0], 0.0, Ib["p0"][1]]), tb, np.array([-tb[2], 0.0, tb[0]])
                )
            else:
                Ts = np.array([ts2[0], 0.0, ts2[1]])
                ph = phi[len(nodes) - 1] + (k + 1) * SG.GOLDEN * DEG
                rad = np.cos(ph) * G.unit(np.cross(UP, Ts)) + np.sin(ph) * UP
                el = rng.uniform(66, 82) * DEG
                B = SG.synth_organ([0.0, 0.0], 0.0, L, 0.3 * L, stem_r=0.0, kind="bract")
                Ib = SG.leaf_intrinsic(B, rng, teeth=False)
                mb = SG.leaf_mesh(
                    Ib,
                    np.array([a_xy[0], 0.0, a_xy[1]]) + rad * rs * 0.6,
                    np.cos(el) * rad + np.sin(el) * Ts,
                    np.cross(Ts, rad),
                    droop=rng.uniform(0, 10),
                    fold=rng.uniform(15, 25),
                    rng=rng,
                    nv=6,
                )
            items.append(_item(f"Bract_apex{k}", "bract_assumed", -2, mb, "assumed"))
    return items


# ----------------------------------------------------------------------------- plan
def _fit_hidden_leaf(spec, S, K, M0, px_mm, x0, yb, y_f):
    """A leaf under another leaf shows as silhouette the first model leaves uncovered inside that
    leaf's own pixels. Fit one species-shaped leaf to the largest such patch."""
    import press as P

    leaf_px = np.zeros_like(S)
    for o in spec["organs"]:
        if o["kind"] in LEAFY:
            leaf_px |= K["owner"] == o["id"] + 1
    R = S & ~ndi.binary_dilation(M0, iterations=1) & leaf_px
    R[:y_f] = False
    lab, n = ndi.label(R)
    if n == 0:
        return None
    area = ndi.sum(R, lab, range(1, n + 1))
    j = int(np.argmax(area)) + 1
    px_cm = px_mm * 10
    if area[j - 1] / px_cm**2 < 1.0:
        return None
    Rc = lab == j
    host = int(np.bincount(K["owner"][Rc]).argmax()) - 1
    oh = spec["organs"][host]
    ys, xs = np.where(K["owner"] == host + 1)
    pad = 70
    y0c, y1c = max(ys.min() - pad, 0), min(ys.max() + pad, S.shape[0])
    x0c, x1c = max(xs.min() - pad, 0), min(xs.max() + pad, S.shape[1])
    Sc, Rcc = S[y0c:y1c, x0c:x1c], Rc[y0c:y1c, x0c:x1c]
    rng = np.random.default_rng(0)
    best = (-1e9, None)
    zh = oh["attach_mm"][1]
    for z0 in np.arange(zh - 45, zh + 3.1, 3.0):
        a_xy, _, rs = SG.stem_point(spec, z0)
        for el in np.arange(15, 86, 5.0):
            hd = el if oh["side"] > 0 else 180.0 - el
            for L in np.arange(25, 86, 5.0):
                for wl in (0.30, 0.38, 0.46):
                    o = SG.synth_organ(a_xy, hd, L, wl * L, stem_r=rs)
                    o["id"] = HIDDEN_ID
                    it = dict(kind="leaf", mb=pressed_leaf(o, 1, teeth=False), M=np.eye(4))
                    m = P.raster([it], px_mm, Sc.shape, x0 - x0c, yb - y0c)
                    J = int((m & Rcc).sum()) - 1.5 * int((m & ~Sc).sum())
                    if J > best[0]:
                        best = (J, (float(z0), float(hd), float(L), float(wl)))
    del rng
    z0, hd, L, wl = best[1]
    a_xy, _, rs = SG.stem_point(spec, z0)
    o = SG.synth_organ(a_xy, hd, L, wl * L, stem_r=rs)
    o.update(
        id=HIDDEN_ID,
        basis="sheet",
        host=host,
        area_cm2=round(float(area[j - 1]) / px_cm**2, 3),
        fit=dict(
            z_mm=z0,
            heading_deg=hd,
            length_mm=L,
            width_over_length=wl,
            patch_cm2=round(float(area[j - 1]) / px_cm**2, 3),
            patch_covered=round(
                float(
                    (
                        P.raster(
                            [
                                dict(
                                    kind="leaf",
                                    mb=pressed_leaf(o | {"id": HIDDEN_ID}, 1, teeth=False),
                                    M=np.eye(4),
                                )
                            ],
                            px_mm,
                            Sc.shape,
                            x0 - x0c,
                            yb - y0c,
                        )
                        & Rcc
                    ).sum()
                    / Rcc.sum()
                ),
                3,
            ),
        ),
    )
    return o


def _lower_leaves(spec, seed=1):
    """Leaves below the lowest one on the sheet (assumed: the sheet shows that stretch bare).
    Spaced like the measured leaves, older toward the base."""
    lf = [o for o in spec["organs"] if o["kind"] == "leaf"]
    zs = np.sort([o["attach_mm"][1] for o in lf])
    step = float(np.median(np.diff(zs)))
    ratio = float(np.median([o["max_width_mm"] / o["length_mm"] for o in lf]))
    rng = np.random.default_rng([seed, 11])
    out = []
    z = zs[0] - step * rng.uniform(0.9, 1.2)
    while z > 18:
        L = float(np.interp(z, [20, 110, 180], [34, 52, 58]) * rng.uniform(0.92, 1.08))
        out.append(
            dict(
                z=float(z),
                length=L,
                width=L * ratio * rng.uniform(0.9, 1.1),
                age=float(np.clip(1.1 - z / 175.0, 0, 1)),
            )
        )
        z -= step * rng.uniform(0.85, 1.15)
    return out[::-1], step, ratio


def plan(spec, sil_path, seed=1, hidden="fit"):
    """hidden: "fit" searches for the leaf under another leaf (about 1 minute); pass a saved
    hidden-leaf record (or None) to reuse an earlier search."""
    import extract as E
    import press as P

    spec = copy.deepcopy(spec)
    zf = SG.classify(spec)
    for k, o in enumerate(spec["organs"]):
        if o["id"] != k:
            raise ValueError(f"organ id {o['id']} is not its index {k}")
        o["basis"] = "measured"
    real, K = E.extract(sil_path)
    if len(real["organs"]) != len(spec["organs"]):
        raise ValueError("specimen.json does not match this silhouette")
    px_mm, px_cm = real["px_per_cm"] / 10.0, real["px_per_cm"]
    x0, yb = real["x_base_px"], real["y_base_px"]
    S = K["plant"] & ~K["root"]
    y_f = int(round(yb - zf * px_mm))
    base = [dict(kind="stem", mb=pressed_stem(spec), M=np.eye(4))]
    base += [
        dict(kind=o["kind"], mb=pressed_leaf(o, seed), M=np.eye(4))
        for o in spec["organs"]
        if o["kind"] in LEAFY
    ]
    M0 = P.raster(base, px_mm, S.shape, x0, yb)
    if hidden == "fit":
        hidden = _fit_hidden_leaf(spec, S, K, M0, px_mm, x0, yb, y_f)
    if hidden is not None:
        M0 |= P.raster(
            [dict(kind="leaf", mb=pressed_leaf(hidden, seed), M=np.eye(4))],
            px_mm,
            S.shape,
            x0,
            yb,
        )
    M0[yb + 1 :] = False
    # ---- flower count: the area per flower whose pressed spike comes closest to the outline's
    sil_top = float(S[:y_f].sum()) / px_cm**2
    table = []
    for a in A_CHOICES:
        nodes = raceme_nodes(spec, a, seed)
        M = M0 | P.raster(raceme_items(spec, nodes, "pressed", seed), px_mm, S.shape, x0, yb)
        table.append(
            dict(
                a_cm2=a,
                organs=len(nodes),
                from_clusters=sum(nd["cluster"] >= 0 for nd in nodes),
                model_cm2=round(float(M[:y_f].sum()) / px_cm**2, 3),
                overlap=round(P.overlap(S[:y_f], M[:y_f]), 4),
            )
        )
    pick = min(table, key=lambda r: (abs(r["model_cm2"] - sil_top), -r["a_cm2"]))
    lower, step, ratio = _lower_leaves(spec, seed)
    # root clump as measured: width and depth of the root mask below the crown
    ys, xs = np.where(K["root"])
    spec["restored"] = dict(
        hidden_leaf=hidden,
        a_cm2=pick["a_cm2"],
        count_table=table,
        silhouette_spike_cm2=round(sil_top, 3),
        nodes=raceme_nodes(spec, pick["a_cm2"], seed),
        lower_leaves=lower,
        leaf_step_mm=round(step, 1),
        leaf_width_over_length=round(ratio, 3),
        root=dict(
            width_mm=round(float(xs.max() - xs.min() + 1) / px_mm, 1),
            depth_mm=round(float(ys.max() - yb) / px_mm, 1),
        ),
    )
    return spec


# ----------------------------------------------------------------------------- living parts
def living_stem(spec):
    """Upright stem for the living pose: the sheet's tilt removed, kinks from pressing smoothed
    out, and a steady taper fitted to the measured widths (a pressed stem flattens unevenly)."""
    A = np.asarray(spec["stem"]["axis_mm"], float)
    r = np.asarray(spec["stem"]["radius_mm"], float)
    al = -np.arctan2(A[-1, 0], A[-1, 1])
    xu = A[:, 0] * np.cos(al) + A[:, 1] * np.sin(al)
    zu = -A[:, 0] * np.sin(al) + A[:, 1] * np.cos(al)
    zz = np.linspace(0.0, float(zu[-1]), 260)
    xx = ndi.gaussian_filter1d(np.interp(zz, zu, xu), 18.0 / (zz[1] - zz[0]), mode="nearest")
    xx -= xx[0]
    slope, icpt = theilslopes(r, A[:, 1])[:2]
    if slope >= 0:
        raise ValueError("stem does not taper; cannot fit a radius")
    rr = np.clip(icpt + slope * zz, 0.5, None) * (1 + 0.25 * np.exp(-zz / 12.0))
    rr[-3:] *= np.array([0.8, 0.5, 0.15])
    liv = dict(stem=dict(axis_mm=np.stack([xx, zz], -1).tolist(), radius_mm=rr.tolist()))
    return liv, (lambda z: float(np.interp(z, A[:, 1], zu)))


def stem_mesh(liv, rng, zf_up):
    """Ridged stem with sparse upward hairs, denser in the spike (species character)."""
    A = np.asarray(liv["stem"]["axis_mm"], float)
    rad = np.asarray(liv["stem"]["radius_mm"], float)
    path = np.stack([A[:, 0], np.zeros(len(A)), A[:, 1]], -1)
    H = float(A[-1, 1])
    T = G.path_tangents(path)
    N = G.transport(T, np.array([1.0, 0, 0]))
    B = np.cross(T, N)
    ang = np.linspace(0, 2 * np.pi, 21)
    q = A[:, 1] / H
    P = np.empty((len(A), 21, 3))
    for j in range(len(A)):
        rib = 1 + 0.20 * np.cos(2.5 * (ang - 1.2 * q[j])) ** 2 * (0.5 + 0.5 * q[j])
        P[j] = path[j] + (rad[j] * rib)[:, None] * (np.cos(ang)[:, None] * N[j] + np.sin(ang)[:, None] * B[j])
    UV = np.stack(
        [
            np.broadcast_to((ang / (2 * np.pi))[None, :], P.shape[:2]),
            np.broadcast_to(q[:, None], P.shape[:2]),
        ],
        -1,
    )
    mb = G.MB()
    mb.grid(P, UV, G.M_GREEN, flip=True)
    for _ in range(700):
        hh = H * rng.uniform(0.03, 1.0) ** 0.6
        if rng.random() > 0.12 + 0.88 * (hh / H) ** 2:
            continue
        j = int(np.clip(np.searchsorted(A[:, 1], hh), 1, len(A) - 2))
        a = rng.uniform(0, 2 * np.pi)
        o = np.cos(a) * N[j] + np.sin(a) * B[j]
        mb.hair(
            path[j] + rad[j] * 1.03 * o,
            G.unit(o + T[j] * rng.uniform(0.0, 0.9)),
            rng.uniform(0.3, 0.9),
            0.015,
            G.M_HAIR,
            rng,
        )
    return mb


def root_mesh(rng, r_base, width, depth):
    """Knobby rootstock and tangled fibrous roots of mixed thickness, kept inside the width and
    depth of the clump on the sheet (form assumed)."""
    mb = G.MB()
    U = rng.uniform
    q = np.linspace(0, 1, 10)
    stock = 0.30 * depth
    mb.tube(
        np.stack([0.6 * np.sin(q * 4), 0.5 * np.sin(q * 5 + 1), 1.0 - (stock + 1.0) * q], -1),
        r_base
        * (1.05 + 0.9 * np.sin(np.pi * q) ** 0.7)
        * (1 + 0.12 * np.sin(q * 9 + 1.0))
        * np.where(q > 0.9, 0.6, 1.0),
        12,
        M_ROOT,
        (0, 1, 0, 1),
        ribs=4,
        rib_amp=0.12,
        n0=(1, 0, 0),
    )
    reach = 0.5 * width
    for _ in range(64):
        kind = int(rng.choice(3, p=[0.2, 0.55, 0.25]))  # thick, medium, fine
        r0 = (U(0.8, 1.2), U(0.4, 0.7), U(0.18, 0.3))[kind]
        L = U(0.5, 1.0) * depth * (1.0, 0.85, 0.6)[kind]
        az = U(0, 2 * np.pi)
        z0 = -U(0.05, 1.0) * stock
        a0 = U(45, 105) * DEG  # from straight down; fibrous roots leave the crown sideways
        n = 18
        u = np.linspace(0, 1, n)
        ang = a0 * (1 - 0.55 * u**0.8) + 0.45 * np.sin(u * U(6, 13) + U(0, 6))
        azu = az + 0.9 * np.sin(u * U(3, 9) + U(0, 6))
        d = np.stack([np.sin(ang) * np.cos(azu), np.sin(ang) * np.sin(azu), -np.cos(ang)], -1)
        off = np.concatenate([[[0, 0, 0]], np.cumsum(d[1:] * (L / (n - 1)), 0)])
        lat = np.hypot(off[:, 0], off[:, 1]).max()
        if lat > reach * 1.2:  # as wide as the clump on the sheet
            off[:, :2] *= reach * 1.2 / lat
        low = -(off[:, 2].min())
        if low > depth + z0:  # and as deep
            off[:, 2] *= (depth + z0) / low
        p = np.array([0.0, 0.0, z0]) + off
        mb.tube(p, r0 * (1 - 0.8 * u) + 0.06, 6, M_ROOT, (0, 1, 0, 1), n0=(0.3, 0.9, 0.1))
        for _ in range(int(rng.integers(2, 6))):  # fine side roots
            k = int(rng.integers(3, n - 3))
            dv = G.unit(rng.normal(0, 1, 3) + np.array([0, 0, -0.4]))
            sv = np.linspace(0, 1, 7)[:, None]
            wig = np.sin(sv * U(4, 9)) * G.unit(rng.normal(0, 1, 3)) * U(0.4, 1.2)
            mb.tube(
                p[k] + sv * dv * U(3, 10) + wig,
                0.10 * (1 - 0.7 * sv[:, 0]) + 0.03,
                4,
                M_ROOT,
                (0, 1, 0, 1),
                n0=(0.2, 0.3, 0.9),
            )
    return mb


def _spiral(n_total, idx, sides, rng):
    """Golden-angle directions for every node, phased to agree with the pressed sides of the
    measured leaves; a measured leaf the spiral puts on the wrong side is turned the shortest
    way onto the side seen on the sheet."""
    idx, sides = np.asarray(idx), np.asarray(sides, float)
    top = (-1, -1e9, 0.0, 1)
    for c in (1, -1):
        for p0 in np.arange(0, 360, 2.0):
            cs = np.cos((p0 + c * SG.GOLDEN * idx) * DEG)
            m, qv = int((np.sign(cs) == sides).sum()), float((cs * sides).sum())
            if (m, qv) > top[:2]:
                top = (m, qv, p0, c)
    m, _, p0, c = top
    phi = (p0 + c * SG.GOLDEN * np.arange(n_total) + rng.normal(0, 7, n_total)) * DEG
    turned = 0
    for i, sd in zip(idx, sides):
        if np.sign(np.cos(phi[i])) != sd:
            up_half = 1.0 if np.sin(phi[i]) >= 0 else -1.0
            phi[i] = up_half * (75.0 if sd > 0 else 105.0) * DEG
            turned += 1
    return phi, m, turned


def _living_intrinsic(I, o, ratio):
    """Undo what pressing did to a blade: most of the sideways bend of the midrib, a lengthwise
    fold (a blade far narrower than its neighbors), an edge lost under another leaf."""
    th = I["theta"]
    Wl, Wh = I["W_lo"], I["W_hi"]
    TD = 3.0  # tooth depth: the scan resolves about 0.3 mm, the species has teeth near 1 mm
    J = dict(
        I,
        theta=th[0] + 0.35 * (th - th[0]),
        w_lo=np.clip(Wl + TD * (I["w_lo"] - Wl), 0, None),
        w_hi=np.clip(Wh + TD * (I["w_hi"] - Wh), 0, None),
    )
    f, why = 1.0, []
    if o["max_width_mm"] / o["length_mm"] < 0.6 * ratio:
        f = ratio * o["length_mm"] / max(2 * max(Wl.max(), Wh.max()), 1e-6)
        why.append("unfolded")
    if o.get("merged") or f != 1.0:
        Wm = np.maximum(Wl, Wh) * f
        J.update(
            w_lo=np.clip(Wm + TD * (I["w_lo"] - Wl), 0, None),
            w_hi=np.clip(Wm + TD * (I["w_hi"] - Wh), 0, None),
            W_lo=Wm,
            W_hi=Wm,
        )
        if o.get("merged"):
            why.append("completed")
    return J, why


def build(rspec, pose, seed=1, lower_leaves=True, mirror=False, teeth=True):
    """Restored specimen. "pressed": as it lay on the sheet (sheet parts only). "living": upright,
    with the lower leaves, roots and basal bud."""
    if pose not in ("pressed", "living"):
        raise ValueError(pose)
    R = rspec["restored"]
    zf = SG.classify(rspec)
    leafy = [o for o in rspec["organs"] if o["kind"] in LEAFY]
    hidden = R["hidden_leaf"]
    nodes = R["nodes"]
    items = []
    if pose == "pressed":
        items.append(_item("Stem", "stem", -1, pressed_stem(rspec), "measured"))
        for o in leafy:
            items.append(
                _item(
                    f"Leaf_{o['id']:02d}",
                    o["kind"],
                    o["id"],
                    pressed_leaf(o, seed, teeth),
                    "measured",
                )
            )
        if hidden is not None:
            items.append(
                _item(
                    "Leaf_hidden",
                    "leaf",
                    HIDDEN_ID,
                    pressed_leaf(hidden, seed, teeth),
                    "sheet",
                )
            )
        items += raceme_items(rspec, nodes, "pressed", seed, mirror=mirror, teeth=teeth)
        return items, dict(lowest_flower_mm=zf)

    liv, up = living_stem(rspec)
    rng = np.random.default_rng([seed, 3])
    items.append(_item("Stem", "stem", -1, stem_mesh(liv, rng, up(zf) if zf else None), "measured"))
    # ---- every node from the base up, on one spiral
    lows = R["lower_leaves"] if lower_leaves else []
    seq = [("low", d["z"], d) for d in lows] + [("leaf", o["attach_mm"][1], o) for o in leafy]
    if hidden is not None:
        seq.append(("leaf", hidden["attach_mm"][1], hidden))
    seq.sort(key=lambda s: s[1])
    n_veg = len(seq)
    idx = [i for i, s in enumerate(seq) if s[0] == "leaf" and s[2]["id"] != HIDDEN_ID]
    phi, matched, turned = _spiral(
        n_veg + len(nodes),
        idx,
        [seq[i][2]["side"] for i in idx],
        np.random.default_rng([seed, 5]),
    )
    ratio = R["leaf_width_over_length"]
    z_low = min(o["attach_mm"][1] for o in leafy)  # lowest leaf on the sheet
    z_mid = float(np.median([o["attach_mm"][1] for o in leafy]))
    checks, notes, clouds, shifted, states = [], {}, [], 0, {}
    for i, (what, z, o) in enumerate(seq):
        a_xy, ts2, rs = SG.stem_point(liv, up(z))
        Ts = np.array([ts2[0], 0.0, ts2[1]])
        e = G.unit(np.cross(UP, Ts))
        axis3 = np.array([a_xy[0], 0.0, a_xy[1]])
        wither = False
        if what == "low":
            # The sheet shows this stretch bare. By flowering the species has dropped its lowest
            # leaves; what is left hangs withered, and only the top of the stretch is yellowing.
            f = z / z_low
            state = "scar" if f < 0.47 else ("withered" if f < 0.70 else "yellowing")
            states[state] = states.get(state, 0) + 1
            if state == "scar":
                rad = np.cos(phi[i]) * e + np.sin(phi[i]) * UP
                q = np.linspace(0, 1, 4)
                mb = G.MB()
                mb.tube(
                    axis3 + rad * rs * 0.8 + q[:, None] * (rad * 1.2 + Ts * 0.3),
                    0.85 * (1 - q) + 0.25,
                    6,
                    M_ROOT,
                    (0, 1, 0, 1),
                    n0=tuple(Ts),
                )
                items.append(_item(f"Leaf_scar{i:02d}", "leaf_scar", -3, mb, "assumed", on_sheet=False))
                continue
            wither = state == "withered"

        def make(ph):
            rad = np.cos(ph) * e + np.sin(ph) * UP
            o3 = axis3 + rad * rs * 0.7
            if what == "low":
                orng = np.random.default_rng([seed, 300 + i])
                B = SG.synth_organ(
                    [0.0, 0.0], 0.0, o["length"], o["width"] * (0.65 if wither else 1.0), stem_r=0.0
                )
                I = SG.leaf_intrinsic(B, orng, teeth=teeth)
                al = (orng.uniform(60, 80) if wither else orng.uniform(55, 72)) * DEG
                mb = SG.leaf_mesh(
                    I,
                    o3,
                    np.cos(al) * Ts + np.sin(al) * rad,
                    np.cross(Ts, rad),
                    droop=orng.uniform(110, 150) if wither else orng.uniform(40, 60),
                    twist=orng.normal(0, 25 if wither else 9),
                    fold=orng.uniform(30, 42) if wither else orng.uniform(10, 18),
                    wave=orng.uniform(1.8, 2.4) if wither else orng.uniform(0.6, 1.2),
                    rng=orng,
                )
                return mb, I, [], orng
            orng = np.random.default_rng([seed, o["id"]])
            I = SG.leaf_intrinsic(o, orng, teeth=teeth)
            J, why = _living_intrinsic(I, o, ratio)
            _, ts_s, _ = SG.stem_point(rspec, z)
            t_p = np.array([np.cos(I["theta"][0]), np.sin(I["theta"][0])])
            # angle from the stem as measured on the sheet, held to what a living leaf does
            alpha = float(np.clip(np.arccos(np.clip(t_p @ ts_s, -1, 1)), 35 * DEG, 70 * DEG))
            big = o["length_mm"] > 35
            mb = SG.leaf_mesh(
                J,
                o3,
                np.cos(alpha) * Ts + np.sin(alpha) * rad,
                np.cross(Ts, rad),
                droop=orng.uniform(14, 30) if big else orng.uniform(6, 16),
                twist=orng.normal(0, 7),
                fold=orng.uniform(10, 18),
                wave=orng.uniform(0.5, 1.1),
                rng=orng,
            )
            return mb, I, why, orng

        def blade(mb):  # blade points away from the leaf's own base
            P = mb.v[0]
            return P[np.linalg.norm(P - axis3, axis=1) > 7.0]

        # turn a leaf a little around the stem if its blade would pass through an earlier one
        best = None
        measured = what == "leaf" and o["id"] != HIDDEN_ID
        for dph in (0, 18, -18, 36, -36):
            ph = phi[i] + dph * DEG
            if measured and np.sign(np.cos(ph)) != o["side"]:
                continue
            got = make(ph)
            pts = blade(got[0])
            gap = min((float(t.query(pts)[0].min()) for t in clouds), default=9e9) if len(pts) else 9e9
            if best is None or gap > best[0]:
                best = (gap, ph, dph, got)
            if gap > 1.5:
                break
        _, phi[i], dph, (mb, I, why, orng) = best
        shifted += int(dph != 0)
        if len(blade(mb)):
            clouds.append(cKDTree(blade(mb)))
        if what == "low":
            # object color multiplies the leaf texture, whose mean is (0.045, 0.128, 0.017) linear
            if wither:  # dry: tan to dark brown
                sh = orng.uniform(0.7, 1.1)
                col = (2.4 * sh, 0.47 * sh, 1.4 * sh, 1.0)
            else:
                k = float(np.interp(f, [0.70, 1.0], [1.0, 0.5]))
                col = (1 + 4.5 * k, 1 + 1.4 * k, 1 + 0.6 * k, 1.0)
            items.append(
                _item(f"Leaf_low{i:02d}", "leaf_lower", -3, mb, "assumed", color=col, on_sheet=False)
            )
            continue
        if why:
            notes[o["id"]] = why
        col = None
        if z < z_mid and i < n_veg * 0.55:
            kk = orng.uniform(0.04, 0.16)  # the oldest leaves still on the plant are a little yellow
            col = (1 + 4.5 * kk, 1 + 1.4 * kk, 1 + 0.6 * kk, 1.0)
        hid = o["id"] == HIDDEN_ID
        items.append(
            _item(
                "Leaf_hidden" if hid else f"Leaf_{o['id']:02d}",
                o["kind"],
                o["id"],
                mb,
                "sheet" if hid else "measured",
                color=col,
            )
        )
        if not hid:
            checks.append(
                dict(
                    id=o["id"],
                    node_mm=round(z, 2),
                    side=int(np.sign(np.cos(phi[i]))),
                    length_mm=round(float(I["ds"].sum()), 2),
                )
            )
    items += raceme_items(liv, nodes, "living", seed, phi=phi[n_veg:], up=up, teeth=teeth)
    if lower_leaves:
        rr = np.random.default_rng([seed, 13])
        r0 = float(liv["stem"]["radius_mm"][0])
        items.append(
            _item(
                "Roots",
                "root",
                -4,
                root_mesh(rr, r0, R["root"]["width_mm"], R["root"]["depth_mm"]),
                "sheet",
                on_sheet=False,
            )
        )
        # the spur on the root crown: read as next year's basal bud (assumed)
        q = np.linspace(0, 1, 7)
        d = G.unit(np.array([-0.75, 0.2, 0.62]))
        mb = G.MB()
        mb.tube(
            np.array([-r0 * 0.6, 0.0, 1.5]) + q[:, None] * d * 7.0,
            1.5 * (1 - q**1.6) + 0.12,
            8,
            G.M_CALYX,
            (0, 1, 0, 1),
            n0=(0, 1, 0),
        )
        items.append(_item("Basal_bud", "basal_bud", -5, mb, "assumed", on_sheet=False))
    info = dict(
        lowest_flower_mm=up(zf) if zf else None,
        spiral_match=matched,
        turned_to_sheet_side=turned,
        measured_leafy=len(idx),
        living_changes=notes,
        measured_check=checks,
        turned_to_clear_a_neighbor=shifted,
        lower_nodes=states,
        root_depth_mm=R["root"]["depth_mm"],
    )
    return items, info


if __name__ == "__main__":
    sil, src, dst = sys.argv[1:4]
    keep = "fit"
    if "--keep-hidden" in sys.argv:  # reuse the hidden leaf already in OUT.json
        keep = json.load(open(dst))["restored"]["hidden_leaf"]
    out = plan(json.load(open(src)), sil, hidden=keep)
    json.dump(out, open(dst, "w"), indent=1)
    R = out["restored"]
    h = R["hidden_leaf"]
    print("hidden leaf:", None if h is None else h["fit"])
    print(f"silhouette above the first flower node: {R['silhouette_spike_cm2']} cm2")
    for r in R["count_table"]:
        print(
            f"  a={r['a_cm2']:.2f} cm2: {r['organs']} flowers and buds ({r['from_clusters']} from clusters), pressed area {r['model_cm2']} cm2, overlap {r['overlap']}{'   <- chosen' if r['a_cm2'] == R['a_cm2'] else ''}"
        )
    st = [nd["stage"] for nd in R["nodes"]]
    print("spike:", {s: st.count(s) for s in ("flower", "fruit", "bud")})
    print(
        f"lower leaves (assumed): {len(R['lower_leaves'])} at {[round(d['z']) for d in R['lower_leaves']]} mm; step {R['leaf_step_mm']} mm"
    )
    print("root clump:", R["root"])
