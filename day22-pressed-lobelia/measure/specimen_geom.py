"""Turns the measurements in specimen.json into meshes, pressed flat or standing (numpy only).
Leaves keep their measured length, midrib and width in both; direction, droop, fold and wave are assumed.
build() returns items {name, kind, organ, mb, M}; world point = M[:3, :3] @ local + M[:3, 3], in mm."""

import os
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "species"))
import lob_geom as G  # noqa: E402
from lob_textures import leaf_shape  # noqa: E402

DEG = np.pi / 180.0
GOLDEN = 137.5
# Outline roughness (perimeter / twice the length): leaves here have 1.18 to 1.53, the lowest flower 2.09.
RAGGED_FLOWER = 1.8
BRACT_SOLIDITY = 0.85
N_ST = 28


def classify(spec):
    """Tag every organ leaf / bract / flower / bud; return the height of the lowest flower node."""
    organs = spec["organs"]
    zf = min(
        (o["attach_mm"][1] for o in organs if o.get("ragged", 0) >= RAGGED_FLOWER),
        default=None,
    )
    for o in organs:
        if "kind" in o:
            continue
        if zf is None or o["attach_mm"][1] < zf:
            o["kind"] = "leaf"
        elif o["solidity"] >= BRACT_SOLIDITY:
            o["kind"] = "bract"
        elif o["length_mm"] >= 18.0:
            o["kind"] = "flower"
        else:
            o["kind"] = "bud"
    return zf


def synth_organ(
    attach,
    heading_deg,
    length,
    width,
    stem_r=1.5,
    bend_deg=0.0,
    kind="leaf",
    shape=None,
):
    """An organ record built from known numbers (planted truth, generic plants, assumed bracts).

    heading_deg: direction of the midrib at its base in the sheet plane, 0 = +X, 90 = +Z.
    bend_deg: total in-plane turn of the midrib from base to tip.
    """
    edges = np.linspace(0, 1, N_ST + 1)
    u = 0.5 * (edges[:-1] + edges[1:])
    uu = np.linspace(0, 1, 201)
    th = (heading_deg + bend_deg * uu) * DEG
    d = np.stack([np.cos(th), np.sin(th)], -1) * (length / 200.0)
    a = np.asarray(attach, float)
    c0, s0 = np.cos(heading_deg * DEG), np.sin(heading_deg * DEG)
    base = a + stem_r / max(abs(c0), 0.3) * np.array([c0, s0])  # where the midrib leaves the stem
    C = base + np.concatenate([[[0, 0]], np.cumsum(0.5 * (d[1:] + d[:-1]), 0)])
    w = 0.5 * width * (leaf_shape(u) if shape is None else shape(u))
    mid = np.stack([np.interp(u, uu, C[:, 0]), np.interp(u, uu, C[:, 1])], -1)
    return {
        "attach_mm": [float(a[0]), float(a[1])],
        "side": 1 if np.cos(heading_deg * DEG) >= 0 else -1,
        "length_mm": float(length),
        "max_width_mm": float(2 * w.max()),
        "base_mm": base.tolist(),
        "tip_mm": C[-1].tolist(),
        "midrib_mm": mid.tolist(),
        "lo_mm": w.tolist(),
        "hi_mm": w.tolist(),
        "cut_lo": [0] * N_ST,
        "cut_hi": [0] * N_ST,
        "merged": False,
        "solidity": 0.95,
        "ragged": 1.2,
        "stem_gap_mm": 0.0,
        "kind": kind,
    }


def stem_point(spec, z):
    """Axis point (X, Z), unit tangent and radius of the stem at height z."""
    A = np.asarray(spec["stem"]["axis_mm"], float)
    r = np.asarray(spec["stem"]["radius_mm"], float)
    x = float(np.interp(z, A[:, 1], A[:, 0]))
    dz = 4.0
    t = np.array(
        [
            np.interp(z + dz, A[:, 1], A[:, 0]) - np.interp(z - dz, A[:, 1], A[:, 0]),
            2 * dz,
        ]
    )
    return np.array([x, z]), t / np.linalg.norm(t), float(np.interp(z, A[:, 1], r))


def _one_peak(w, tol=0.08):
    """The species' leaves are unlobed: hold a half-width profile to one rise and one fall.

    Returns the largest such profile under w (peak sought in the middle of the blade), plus a
    small tolerance. What this trims is usually a second leaf lying under the first.
    """
    n = len(w)
    a, b = int(0.25 * n), int(0.8 * n)
    p = a + int(np.argmax(w[a:b]))
    ws = ndi.median_filter(w, 7, mode="nearest")  # a narrow notch is damage, not a lobe boundary
    env = ws.copy()
    env[: p + 1] = np.minimum.accumulate(ws[: p + 1][::-1])[::-1]
    env[p:] = np.minimum.accumulate(ws[p:])
    return np.minimum(w, env + tol * w[p])


def leaf_intrinsic(o, rng, teeth=True):
    """Blade shape that both poses share: arc length rows, heading in the blade plane, half-widths."""
    base, tip = np.asarray(o["base_mm"], float), np.asarray(o["tip_mm"], float)
    mid = np.asarray(o["midrib_mm"], float)
    lo, hi = np.asarray(o["lo_mm"], float), np.asarray(o["hi_mm"], float)
    cl, ch = np.asarray(o["cut_lo"], bool), np.asarray(o["cut_hi"], bool)
    # an edge hidden under a neighbor is completed from the free edge of the same leaf (assumed)
    lo2 = _one_peak(np.where(cl & ~ch, np.maximum(lo, hi), lo))
    hi2 = _one_peak(np.where(ch & ~cl, np.maximum(lo, hi), hi))
    pts = np.vstack([base, mid, tip])
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    keep = np.concatenate([[True], seg > 1e-6])
    pts, lo_k, hi_k = (
        pts[keep],
        np.concatenate([[lo2[0] * 0.85], lo2, [0.0]])[keep],
        np.concatenate([[hi2[0] * 0.85], hi2, [0.0]])[keep],
    )
    if len(pts) < 4:
        raise ValueError("organ has no usable midrib")
    s_k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    S = float(s_k[-1])
    # rows: even spacing plus the tooth corners
    n_teeth = int(np.clip(S / 3.0, 5, 24)) if teeth else 0
    rows = set(np.round(np.linspace(0, 1, 46), 5))
    tooth = []
    for _ in range(2):
        e = [0.08]
        while n_teeth and e[-1] < 0.95:
            e.append(e[-1] + (0.88 / n_teeth) * rng.uniform(0.6, 1.45))
        e = np.array(e)
        depth = rng.uniform(0.15, 0.45, max(len(e) - 1, 1))
        tooth.append((e, depth))
        for a, b in zip(e[:-1], e[1:]):
            rows.add(round(float(a + 0.78 * (b - a)), 5))
            rows.add(round(float(b), 5))
    u = np.array(sorted(x for x in rows if 0 <= x <= 1))
    kp = [0]
    for i in range(1, len(u)):
        if u[i] - u[kp[-1]] > 0.004 or i == len(u) - 1:
            kp.append(i)
    u = u[kp]
    u[-1] = 0.998
    s = u * S
    X, Z = np.interp(s, s_k, pts[:, 0]), np.interp(s, s_k, pts[:, 1])
    W_lo, W_hi = np.interp(s, s_k, lo_k), np.interp(s, s_k, hi_k)

    def saw(side):
        e, depth = tooth[side]
        if len(e) < 2:
            return np.zeros_like(u)
        k = np.clip(np.searchsorted(e, u, side="right") - 1, 0, len(e) - 2)
        ph = np.clip((u - e[k]) / (e[k + 1] - e[k]), 0, 1)
        sw = np.where(ph < 0.78, (ph / 0.78) ** 1.4, 1 - (ph - 0.78) / 0.22)
        inside = (u >= e[0]) & (u <= e[-1])
        env = G.sm(u / 0.14) * (1 - G.sm((u - 0.90) / 0.10))
        return np.where(inside, (sw - 0.5) * depth[k] * env, 0.0)  # straddles the measured edge

    w_lo = np.clip(W_lo + saw(0), 0, None)
    w_hi = np.clip(W_hi + saw(1), 0, None)
    d = np.stack([np.diff(X), np.diff(Z)], -1)
    ds = np.linalg.norm(d, axis=1)
    theta = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    # a real midrib has no kinks: smooth its heading over about 4% of its length (both poses);
    # more for a leaf lying across another, whose midrib estimate is pulled by the hidden edge
    sig = 0.15 if o.get("merged") else 0.04
    um = 0.5 * (u[1:] + u[:-1])
    Kw = np.exp(-0.5 * ((um[:, None] - um[None, :]) / sig) ** 2) * ds[None, :]
    theta = (Kw @ theta) / Kw.sum(1)
    p0 = np.array([X[0], Z[0]])
    gap = float(o.get("stem_gap_mm", 0.0))
    if gap > 0:  # the stretch between the contact point and the edge of the stem
        ds = np.concatenate([[ds[0] + gap], ds[1:]])
        p0 = p0 - gap * np.array([np.cos(theta[0]), np.sin(theta[0])])
    return dict(
        u=u,
        ds=ds,
        theta=theta,
        w_lo=w_lo,
        w_hi=w_hi,
        W_lo=W_lo,
        W_hi=W_hi,
        S=S,
        p0=p0,
    )


def leaf_mesh(
    I,
    origin,
    t0,
    l0,
    droop=0.0,
    twist=0.0,
    fold=0.0,
    wave=0.0,
    rng=None,
    nv=10,
    back=1.0,
):
    """Sweep the shared blade shape from a starting frame. With droop = twist = fold = wave = 0 and
    a frame in the sheet plane this is exactly the measured pressed outline."""
    u, ds, th = I["u"], I["ds"], I["theta"]
    n_rows = len(u)
    t, lat = G.unit(np.asarray(t0, float)), G.unit(np.asarray(l0, float))
    nrm = np.cross(t, lat)
    C = np.empty((n_rows, 3))
    Lf = np.empty((n_rows, 3))
    Nf = np.empty((n_rows, 3))
    C[0] = np.asarray(origin, float)
    Lf[0], Nf[0] = lat, nrm
    for k in range(n_rows - 1):
        if k > 0:
            R = G.rot_axis(nrm, th[k] - th[k - 1])  # measured in-plane curve of the midrib
            dd = droop * DEG * (u[k] ** 1.35 - u[k - 1] ** 1.35)
            R = G.rot_axis(R @ lat, dd) @ R
            if twist:
                R = G.rot_axis(R @ t, twist * DEG * (u[k] - u[k - 1])) @ R
            t, lat, nrm = R @ t, R @ lat, R @ nrm
        C[k + 1] = C[k] + t * ds[k]
        Lf[k + 1], Nf[k + 1] = lat, nrm
    v = np.linspace(-1, 1, nv + 1)
    av = np.abs(v)
    ph = rng.uniform(0, 2 * np.pi, 2) if (rng is not None and wave) else (0.0, 0.0)
    fw = rng.uniform(2.2, 3.8) if (rng is not None and wave) else 0.0
    P = np.empty((n_rows, nv + 1, 3))
    UV = np.empty((n_rows, nv + 1, 2))
    Wm = max(float(max(I["W_lo"].max(), I["W_hi"].max())), 1e-6)
    for j in range(n_rows):
        y = np.where(v < 0, v * I["w_lo"][j], v * I["w_hi"][j])
        fol = fold * DEG * (1 - 0.5 * u[j])
        zz = np.abs(y) * np.sin(fol) * (1 - 0.35 * av) + wave * 0.055 * Wm * av**2 * np.where(
            v < 0,
            np.sin(2 * np.pi * fw * u[j] + ph[0]),
            np.sin(2 * np.pi * fw * u[j] + ph[1]),
        ) * G.sm(u[j] / 0.2)
        P[j] = C[j][None, :] + (y * np.cos(fol))[:, None] * Lf[j][None, :] + zz[:, None] * Nf[j][None, :]
        wn = np.where(v < 0, I["W_lo"][j], I["W_hi"][j])
        UV[j, :, 0] = 0.002 + 0.996 * u[j]
        UV[j, :, 1] = 0.5 + 0.48 * np.clip(y / np.maximum(wn, 1e-6), -1.04, 1.04)
    mb = G.MB()
    mb.grid(P, UV, G.M_LEAF)
    sel = np.arange(0, n_rows, 2)
    mr = 0.011 * 2 * Wm * (1 - 0.85 * u[sel]) + 0.05
    mb.tube(
        C[sel] - Nf[sel] * (mr * 0.55)[:, None],
        mr,
        6,
        G.M_GREEN,
        (0, 1, 0.3, 0.9),
        n0=tuple(Lf[0]),
    )
    return mb


def assign_azimuths(sides, rng=None):
    """Spiral directions around the stem that agree best with the side each organ was pressed to.

    Returns azimuths (rad; 0 = +X, the right of the sheet), the count the spiral matched before
    mirroring, and the same count for shuffled sides (mean and 95th percentile over 400 shuffles).
    """
    sides = np.asarray(sides, float)
    n = len(sides)
    i = np.arange(n)

    def best(sd):
        top = (-1, -1e9, 0.0, 1)
        for c in (1, -1):
            for p0 in np.arange(0, 360, 2.0):
                cs = np.cos((p0 + c * GOLDEN * i) * DEG)
                m, q = int((np.sign(cs) == sd).sum()), float((cs * sd).sum())
                if (m, q) > top[:2]:
                    top = (m, q, p0, c)
        return top

    m, _, p0, c = best(sides)
    phi = (p0 + c * GOLDEN * i) * DEG
    wrong = np.sign(np.cos(phi)) != sides
    phi = np.where(wrong, np.pi - phi, phi)  # the side seen on the sheet wins over the spiral
    r2 = np.random.default_rng(0)
    null = np.array([best(r2.permutation(sides))[0] for _ in range(400)])
    return phi, m, float(null.mean()), float(np.percentile(null, 95))


def _matrix(X, Y, Z, o, scale=1.0, squash_y=1.0):
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = (
        X * scale,
        Y * scale * squash_y,
        Z * scale,
        o,
    )
    return M


def build(spec, pose, seed=1, teeth=True, stem_sides=16):
    """All organs of the specimen in `pose` ("pressed" or "living")."""
    if pose not in ("pressed", "living"):
        raise ValueError(pose)
    zf = classify(spec)
    organs = spec["organs"]
    items = []
    # ---- stem: measured axis in the sheet plane, measured radius
    A = np.asarray(spec["stem"]["axis_mm"], float)
    r = np.asarray(spec["stem"]["radius_mm"], float)
    path = np.stack([A[:, 0], np.zeros(len(A)), A[:, 1]], -1)
    if pose == "living":  # carry the stem a little way into the ground
        path = np.vstack([path[0] + [0, 0, -10.0], path])
        r = np.concatenate([[r[0]], r])
    mb = G.MB()
    mb.tube(
        path,
        r,
        stem_sides,
        G.M_GREEN,
        (0, 1, 0, 1),
        ribs=5,
        rib_amp=0.05 if pose == "living" else 0.0,
        n0=(1, 0, 0),
    )
    items.append(dict(name="Stem", kind="stem", organ=-1, mb=mb, M=np.eye(4)))
    # ---- directions around the stem
    info = {}
    if pose == "living":
        phi, m, null_mean, null_p95 = assign_azimuths([o["side"] for o in organs])
        info = dict(spiral_match=m, n_nodes=len(organs), null_mean=null_mean, null_p95=null_p95)
    for k, o in enumerate(organs):
        a_xy, ts2, rs = stem_point(spec, o["attach_mm"][1])
        Ts = np.array([ts2[0], 0.0, ts2[1]])
        orng = np.random.default_rng([seed, k])
        if o["kind"] in ("leaf", "bract"):
            I = leaf_intrinsic(o, orng, teeth=teeth)
            t_p = np.array([np.cos(I["theta"][0]), 0.0, np.sin(I["theta"][0])])
            if pose == "pressed":
                l_p = np.array([-t_p[2], 0.0, t_p[0]])
                o3 = np.array([I["p0"][0], 0.0, I["p0"][1]]) - 1.0 * t_p
                I2 = dict(I, ds=np.concatenate([[I["ds"][0] + 1.0], I["ds"][1:]]))
                mb = leaf_mesh(I2, o3, t_p, l_p)
            else:
                alpha = float(np.arccos(np.clip(t_p @ Ts, -1, 1)))  # measured angle from the stem
                e = G.unit(np.cross([0.0, 1.0, 0.0], Ts))
                rad = np.cos(phi[k]) * e + np.sin(phi[k]) * np.array([0.0, 1.0, 0.0])
                t0 = np.cos(alpha) * Ts + np.sin(alpha) * rad
                l0 = np.cross(Ts, rad)
                o3 = np.array([a_xy[0], 0.0, a_xy[1]]) + rad * rs * 0.7
                big = o["length_mm"] > 35
                mb = leaf_mesh(
                    I,
                    o3,
                    t0,
                    l0,
                    droop=orng.uniform(6, 18) if big else orng.uniform(3, 12),
                    twist=orng.normal(0, 10),
                    fold=orng.uniform(8, 17),
                    wave=orng.uniform(0.5, 1.2),
                    rng=orng,
                )
            items.append(dict(name=f"Leaf_{k:02d}", kind=o["kind"], organ=k, mb=mb, M=np.eye(4)))
            continue
        # ---- flower or bud: species form at the measured node, side and size (form is assumed)
        n_f = int(np.clip(round(o.get("area_cm2", 1.3) / 1.3), 1, 3))  # a big blob holds several
        for fi in range(n_f):
            items += _flower(
                spec,
                o,
                f"{k:02d}{'abc'[fi]}",
                k,
                fi - 0.5 * (n_f - 1),
                pose,
                phi[k] if pose == "living" else 0.0,
                np.random.default_rng([seed, k, fi]),
                teeth,
            )
    # ---- tip of the spike: three small buds (assumed; the species ends in a bud cluster)
    H = float(A[-1, 1])
    phi_end = float(phi[-1]) if pose == "living" and len(organs) else 0.0
    tip_buds = ((9.0, 11.0), (5.0, 8.5), (1.5, 6.5)) if zf is not None else ()  # only on a spike
    for i, (dz, L) in enumerate(tip_buds):
        side = 1 if i % 2 == 0 else -1
        a_xy, ts2, rs = stem_point(spec, H - dz)
        hd = np.arctan2(ts2[1], ts2[0]) - side * 24 * DEG
        base = a_xy + rs * np.array([side, 0.0])
        tip = base + L * np.array([np.cos(hd), np.sin(hd)])
        o_t = dict(attach_mm=a_xy.tolist(), side=side, base_mm=base.tolist(), tip_mm=tip.tolist(), kind="bud")
        items += _flower(
            spec,
            o_t,
            f"tip{i}",
            -2,
            0.0,
            pose,
            phi_end + (i + 1) * GOLDEN * DEG,
            np.random.default_rng([seed, 900 + i]),
            teeth,
            gam_range=(18.0, 30.0),
        )
    return items, dict(info, lowest_flower_mm=zf)


def _flower(spec, o, tag, organ, shift, pose, phi, orng, teeth, gam_range=(50.0, 80.0)):
    """One flower or bud with its bract. shift moves it along the stem and fans it, for blobs that
    hold more than one flower."""
    dz = 7.0 * shift
    a_xy, ts2, rs = stem_point(spec, o["attach_mm"][1] + dz)
    Ts = np.array([ts2[0], 0.0, ts2[1]])
    base = np.asarray(o["base_mm"], float) + dz * ts2
    v = np.asarray(o["tip_mm"], float) - np.asarray(o["base_mm"], float)
    c, s = np.cos(14 * DEG * shift), np.sin(14 * DEG * shift)
    tip = base + np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])
    chord = float(np.linalg.norm(tip - base))
    if o["kind"] == "flower":
        fmb, _ = G.build_open_flower(orng)
    else:
        fmb, _ = G.build_bud(orng, float(np.clip((chord - 6.0) / 14.0, 0.2, 1.0)))
    xmax = float(np.concatenate(fmb.v, 0)[:, 0].max())
    sc = float(np.clip(chord / xmax, 0.6, 1.15))
    d2 = (tip - base) / max(chord, 1e-6)
    bract_len = float(np.clip(0.8 * chord, 7.0, 26.0))
    if pose == "pressed":
        Xf = np.array([d2[0], 0.0, d2[1]])
        Zf = np.array([-d2[1], 0.0, d2[0]]) * (1 if d2[0] >= 0 else -1)
        Yf = np.cross(Zf, Xf)
        o3 = np.array([base[0], 0.0, base[1]]) - 1.0 * Xf
        M = _matrix(Xf, Yf, Zf, o3, sc, 0.05)
        hb = np.degrees(np.arctan2(d2[1], d2[0])) - 18.0 * (1 if d2[0] >= 0 else -1)
        B = synth_organ(a_xy, hb, bract_len, 0.27 * bract_len, stem_r=rs, kind="bract")
        Ib = leaf_intrinsic(B, orng, teeth=teeth)
        tb = np.array([np.cos(Ib["theta"][0]), 0.0, np.sin(Ib["theta"][0])])
        ob = np.array([Ib["p0"][0], 0.0, Ib["p0"][1]]) - 1.0 * tb
        bmb = leaf_mesh(
            dict(Ib, ds=np.concatenate([[Ib["ds"][0] + 1.0], Ib["ds"][1:]])),
            ob,
            tb,
            np.array([-tb[2], 0.0, tb[0]]),
        )
    else:
        # angle from the stem, held to the range the species shows in life
        gam = float(np.clip(np.degrees(np.arccos(np.clip(d2 @ ts2, -1, 1))), *gam_range)) * DEG
        ph = phi + 0.5 * shift
        e = G.unit(np.cross([0.0, 1.0, 0.0], Ts))
        rad = np.cos(ph) * e + np.sin(ph) * np.array([0.0, 1.0, 0.0])
        Xf = np.cos(gam) * Ts + np.sin(gam) * rad
        Zf = np.sin(gam) * Ts - np.cos(gam) * rad
        Yf = np.cross(Zf, Xf)
        o3 = np.array([a_xy[0], 0.0, a_xy[1]]) + rad * rs * 0.8
        M = _matrix(Xf, Yf, Zf, o3, sc)
        B = synth_organ([0.0, 0.0], 0.0, bract_len, 0.27 * bract_len, stem_r=0.0, kind="bract")
        Ib = leaf_intrinsic(B, orng, teeth=teeth)
        gb = min(gam + 18.0 * DEG, 100.0 * DEG)
        bmb = leaf_mesh(
            Ib,
            o3 - 0.6 * Ts,
            np.cos(gb) * Ts + np.sin(gb) * rad,
            np.cross(Ts, rad),
            droop=orng.uniform(8, 25),
            twist=orng.normal(0, 8),
            fold=orng.uniform(12, 22),
            wave=orng.uniform(0.4, 1.0),
            rng=orng,
            nv=6,
        )
    return [
        dict(name=f"Flower_{tag}", kind=o["kind"], organ=organ, mb=fmb, M=M),
        dict(name=f"Bract_{tag}", kind="bract_assumed", organ=organ, mb=bmb, M=np.eye(4)),
    ]


def world_vertices(item):
    V = np.concatenate(item["mb"].v, 0)
    M = item["M"]
    return V @ M[:3, :3].T + M[:3, 3]
