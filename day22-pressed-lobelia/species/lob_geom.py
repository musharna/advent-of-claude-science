"""Parametric geometry for Lobelia siphilitica (numpy only, no bpy). All lengths in millimetres.

Flower frame: origin at the pedicel base, +X along pedicel -> corolla tube, +Z dorsal
(the side carrying the split and the two erect lobes once the flower has resupinated), Y lateral.
Angles around the tube are measured from +Y toward +Z, so 90 deg is dorsal, -90 deg ventral.

Measurements follow Missouri Plants (Yatskievych, Steyermark's Flora of Missouri) and
Minnesota Seasons; see README.md for the table.
"""

import numpy as np

from lob_textures import N_TILES, TILE, TUBE_V, leaf_shape

DEG = np.pi / 180.0


def sm(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def rot_axis(axis, ang):
    x, y, z = unit(axis)
    c, s = np.cos(ang), np.sin(ang)
    C = 1 - c
    return np.array(
        [
            [c + x * x * C, x * y * C - z * s, x * z * C + y * s],
            [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
            [z * x * C - y * s, z * y * C + x * s, c + z * z * C],
        ]
    )


def slerp(a, b, t):
    a, b = unit(a), unit(b)
    d = np.clip(np.dot(a, b), -1, 1)
    om = np.arccos(d)
    if om < 1e-6:
        return a
    return (np.sin((1 - t) * om) * a + np.sin(t * om) * b) / np.sin(om)


def transport(T, n0):
    """Rotation-minimizing normals along unit tangents T (n,3), starting from n0."""
    n = n0 - np.dot(n0, T[0]) * T[0]
    n = unit(n)
    out = [n]
    for i in range(1, len(T)):
        ax = np.cross(T[i - 1], T[i])
        s = np.linalg.norm(ax)
        if s > 1e-10:
            n = rot_axis(ax / s, np.arctan2(s, np.dot(T[i - 1], T[i]))) @ n
        n = unit(n - np.dot(n, T[i]) * T[i])
        out.append(n)
    return np.array(out)


def path_tangents(P):
    T = np.gradient(P, axis=0)
    return unit(T)


class MB:
    """Mesh accumulator: vertices, faces (tri/quad), per-corner UVs, per-face material slot."""

    def __init__(self):
        self.v, self.f, self.uv, self.mat = [], [], [], []
        self.n = 0

    def grid(self, P, UV, mat, flip=False):
        P = np.asarray(P, float)
        nr, nc = P.shape[:2]
        idx = self.n + np.arange(nr * nc).reshape(nr, nc)
        self.v.append(P.reshape(-1, 3))
        self.n += nr * nc
        a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
        ua, ub, uc, ud = UV[:-1, :-1], UV[1:, :-1], UV[1:, 1:], UV[:-1, 1:]
        if flip:
            quads = np.stack([a, d, c, b], -1).reshape(-1, 4)
            uvq = np.stack([ua, ud, uc, ub], -2).reshape(-1, 4, 2)
        else:
            quads = np.stack([a, b, c, d], -1).reshape(-1, 4)
            uvq = np.stack([ua, ub, uc, ud], -2).reshape(-1, 4, 2)
        self.f.extend(map(tuple, quads.tolist()))
        self.uv.extend(uvq.reshape(-1, 2).tolist())
        self.mat.extend([mat] * len(quads))

    def tube(
        self,
        path,
        radii,
        nsides,
        mat,
        uv_rect,
        ribs=0,
        rib_amp=0.0,
        n0=(0, 0, 1),
        phase=0.0,
        squash=None,
    ):
        """Sweep a circle along path. uv_rect = (u0, u1, v0, v1): U around, V along."""
        path = np.asarray(path, float)
        T = path_tangents(path)
        N = transport(T, np.asarray(n0, float))
        B = np.cross(T, N)
        ang = np.linspace(0, 2 * np.pi, nsides + 1)
        r = np.asarray(radii, float)[:, None] * (1 + rib_amp * np.cos(ribs * ang + phase))[None, :]
        cy, sz = np.cos(ang), np.sin(ang)
        if squash is not None:
            sz = sz * squash
        P = path[:, None, :] + r[..., None] * (
            cy[None, :, None] * N[:, None, :] + sz[None, :, None] * B[:, None, :]
        )
        u0, u1, v0, v1 = uv_rect
        seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        s = s / max(s[-1], 1e-9)
        UV = np.stack(
            [
                np.broadcast_to(u0 + (u1 - u0) * ang / (2 * np.pi), P.shape[:2]),
                np.broadcast_to((v0 + (v1 - v0) * s)[:, None], P.shape[:2]),
            ],
            -1,
        )
        self.grid(P, UV, mat, flip=True)

    def hair(self, base, direction, length, radius, mat, rng, bend=0.35):
        d = unit(direction)
        ref = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        a = unit(np.cross(d, ref))
        b = np.cross(d, a)
        kink = (a * rng.uniform(-1, 1) + b * rng.uniform(-1, 1)) * bend * length
        ring0 = [base + radius * (np.cos(t) * a + np.sin(t) * b) for t in (0, 2.094, 4.189)]
        mid = base + d * length * 0.55 + kink * 0.35
        ring1 = [mid + 0.55 * radius * (np.cos(t) * a + np.sin(t) * b) for t in (0, 2.094, 4.189)]
        tip = base + d * length + kink
        i = self.n
        self.v.append(np.array(ring0 + ring1 + [tip]))
        self.n += 7
        for k in range(3):
            k2 = (k + 1) % 3
            self.f.append((i + k, i + k2, i + 3 + k2, i + 3 + k))
            self.mat.append(mat)
            self.uv.extend([[0.5, 0.5]] * 4)
            self.f.append((i + 3 + k, i + 3 + k2, i + 6))
            self.mat.append(mat)
            self.uv.extend([[0.5, 0.5]] * 3)

    def arrays(self, scale=1.0):
        V = np.concatenate(self.v, 0) * scale if self.v else np.zeros((0, 3))
        return V, self.f, np.asarray(self.uv, float), self.mat


# material slots shared by every organ mesh
M_LEAF, M_PETAL, M_GREEN, M_ANTHER, M_HAIR, M_CALYX = 0, 1, 2, 3, 4, 5
MATERIAL_NAMES = ["LS_Leaf", "LS_Corolla", "LS_Stem", "LS_Anther", "LS_Hair", "LS_Calyx"]


def tile_uv(name, cu, v, mirror=False):
    """Map (cu in [-1,1], v in [0,1]) into a petal-atlas tile, with a 2 % gutter."""
    i = TILE[name]
    cu = -cu if mirror else cu
    u = (i + 0.5 + 0.48 * cu) / N_TILES
    return np.stack([u, 0.004 + 0.992 * v], -1)


# ----------------------------------------------------------------------------- corolla
def _centerline(c0, t0, keys, length, s):
    """Integrate a centerline whose tangent slerps through keys = [(s, dir), ...] at samples s."""
    ks = [0.0] + [k[0] for k in keys]
    kd = [unit(t0)] + [unit(k[1]) for k in keys]
    T = []
    for si in s:
        j = min(np.searchsorted(ks, si, side="right") - 1, len(ks) - 2)
        w = sm((si - ks[j]) / (ks[j + 1] - ks[j]))
        T.append(slerp(kd[j], kd[j + 1], w))
    T = np.array(T)
    C = [np.asarray(c0, float)]
    for j in range(1, len(s)):
        C.append(C[-1] + 0.5 * (T[j - 1] + T[j]) * (s[j] - s[j - 1]) * length)
    return np.array(C), T


def _arc(a, kap):
    """Offsets (lateral, normal) of a point at arc length a on a circle of curvature kap."""
    ka = kap * a
    small = np.abs(ka) < 1e-6
    safe = np.where(small, 1.0, ka)
    return a * np.where(small, 1.0, np.sin(ka) / safe), a * np.where(small, 0.5 * ka, (1 - np.cos(ka)) / safe)


def palate(a_abs, d, a_seam):
    """Height (mm) of the two white swellings at the base of the lower lip.

    a_abs: arc distance from the ventral midline; d: distance past the throat (negative in the tube).
    """
    return 1.05 * np.exp(-(((d - 1.7) / 1.9) ** 2)) * np.exp(-(((a_abs - a_seam) / 1.30) ** 2))


class LipSheet:
    """The lower lip as one sheet: the ventral 216 degrees of the throat unrolling and bending down.

    The three lower petals are strips of this sheet, so they stay fused at the base of the lip and
    hang together as an apron, as in the living flower.
    """

    def __init__(self, x_throat, Rt, dR, dirs, length, kappa_end, unroll_mm):
        radial = np.array([0.0, 0.0, -1.0])  # ventral midline, theta = -90 deg
        self.Rt = Rt
        self.length = length
        self.kappa_end = kappa_end
        self.unroll = unroll_mm
        self.s = np.linspace(0, 1, 161)
        c0 = np.array([x_throat, 0, 0]) + Rt * radial
        t0 = unit(np.array([1.0, 0, 0]) + dR * radial)
        self.C, self.T = _centerline(c0, t0, dirs, length, self.s)
        self.N = transport(self.T, -radial)

    def frame(self, d):
        x = np.clip(d / self.length, 0, 1) * (len(self.s) - 1)
        i = int(min(np.floor(x), len(self.s) - 2))
        f = x - i
        C = self.C[i] * (1 - f) + self.C[i + 1] * f
        T = unit(self.T[i] * (1 - f) + self.T[i + 1] * f)
        n = self.N[i] * (1 - f) + self.N[i + 1] * f
        n = unit(n - np.dot(n, T) * T)
        kap = (1.0 / self.Rt) * (1 - sm(d / self.unroll)) + self.kappa_end * sm(d / self.unroll)
        return C, T, n, np.cross(n, T), kap


def petal(
    mb,
    rng,
    theta_c,
    x0,
    tube_len,
    R_fn,
    ang_lo,
    ang_hi,
    lobe,
    tile,
    mirror,
    sheet=None,
    n_tube=14,
    n_lobe=34,
    n_col=16,
):
    """One of the five petals: a 72-degree strip of the tube continuing into a free lobe.

    ang_lo/ang_hi(tau) give the angular half-widths (rad) toward decreasing/increasing theta;
    edges of neighbors coincide exactly wherever the tube is fused, so they weld.
    With sheet=LipSheet the lobe is laid out on the shared lower-lip sheet.
    """
    c = np.linspace(-1, 1, n_col + 1)
    Rt = R_fn(1.0)
    a_seam = Rt * 36 * DEG
    rows_P, rows_UV = [], []
    # --- tube
    for tau in np.linspace(0, 1, n_tube + 1):
        x = x0 + tube_len * tau
        R = R_fn(tau)
        th = theta_c + np.where(c < 0, c * ang_lo(tau), c * ang_hi(tau))
        dth = np.abs((th + 90 * DEG + np.pi) % (2 * np.pi) - np.pi)
        Rr = R - palate(Rt * dth, (tau - 1) * tube_len, a_seam)
        rows_P.append(np.stack([np.full_like(th, x), Rr * np.cos(th), Rr * np.sin(th)], -1))
        rows_UV.append(tile_uv(tile, c, np.full_like(c, tau * TUBE_V), mirror))
    # --- free lobe
    s = (np.arange(n_lobe + 1) / n_lobe) ** 1.25 * 0.985
    a_lo0, a_hi0 = Rt * ang_lo(1.0), Rt * ang_hi(1.0)
    L = lobe["length"]
    if sheet is None:
        dR = (R_fn(1.0) - R_fn(0.97)) / (0.03 * tube_len)
        radial = np.array([0.0, np.cos(theta_c), np.sin(theta_c)])
        c0 = np.array([x0 + tube_len, 0, 0]) + Rt * radial
        C, T = _centerline(c0, unit(np.array([1.0, 0, 0]) + dR * radial), lobe["dirs"], L, s)
        N = transport(T, -radial)
        jm = len(s) // 2  # twist so the adaxial face ends up looking toward lobe["face"]
        want = np.asarray(lobe["face"], float)
        want = unit(want - np.dot(want, T[jm]) * T[jm])
        tw_full = np.arctan2(np.dot(np.cross(N[jm], want), T[jm]), np.dot(N[jm], want))
    for j in range(1, len(s)):
        sj = s[j]
        z = np.clip((sj - 0.30) / 0.70, 0, 1)
        prof = (1 - z ** lobe.get("tip_pow", 1.7)) ** 1.1
        b = sm(sj / 0.30)
        hw_lo = (a_lo0 * (1 - b) + lobe["half_width"] * b) * prof
        hw_hi = (a_hi0 * (1 - b) + lobe["half_width"] * b) * prof
        hw = 0.5 * (hw_lo + hw_hi)
        a_loc = np.where(c < 0, c * hw_lo, c * hw_hi)
        if sheet is None:
            tw = tw_full * sm(sj / 0.40) + lobe.get("curl", 0.0) * sm((sj - 0.45) / 0.55)
            n = rot_axis(T[j], tw) @ N[j]
            Tj, Cj = T[j], C[j]
            t = np.cross(n, Tj)
            kap = (1.0 / Rt) * (1 - sm(sj / 0.28)) + lobe["kappa"] * sm(sj / 0.28)
            lat, up = _arc(a_loc, kap)
        else:
            d = sj * L
            Cj, Tj, n, t, kap = sheet.frame(d)
            a = lobe["a_center"] + lobe["div"] * d + a_loc
            lat, up = _arc(a, kap)
            up = up + palate(np.abs(a), d, a_seam)
        up = up - lobe.get("keel", 0.0) * hw * (c**2) * sm(sj / 0.3)
        up = up + (
            lobe.get("wave", 0.0)
            * np.sin(2 * np.pi * (1.6 * sj + lobe.get("phase", 0)))
            * np.abs(c) ** 2
            * np.sign(c)
            * hw
        )
        up = up - lobe.get("sink", 0.0) * sm(sj / 0.15)
        up = up - lobe.get("reflex", 0.0) * L * sm((sj - 0.55) / 0.45) ** 2
        rows_P.append(Cj[None, :] + lat[:, None] * t[None, :] + up[:, None] * n[None, :])
        rows_UV.append(tile_uv(tile, c, np.full_like(c, TUBE_V + (1 - TUBE_V) * sj / 0.985), mirror))
    P = np.array(rows_P)
    mb.grid(P, np.array(rows_UV), M_PETAL)
    return {"s": s, "P": P, "n_tube": n_tube}


def corolla_open(mb, rng, x0, p):
    """Bilabiate, dorsally split, fenestrate corolla. Returns throat info for the staminal column."""
    tube_len = p["tube_len"]
    R0, Rt = p["R0"], p["Rt"]

    def R_fn(tau):
        return R0 + (Rt - R0) * (0.25 * tau + 0.75 * tau**1.6)

    half = 36 * DEG

    def full(tau):
        return half

    def fen(tau):  # lateral slit (fenestra) between dorsal and ventral-lateral petals
        w = sm((tau - 0.10) / 0.12) * (1 - sm((tau - 0.50) / 0.14))
        return half - 4.5 * DEG * w

    def slit(
        tau,
    ):  # dorsal split, open to the base, just wide enough for the filament tube
        return half - (3.0 + 6.5 * tau**1.3) * DEG

    beta = p["lip_bend"] * DEG
    dm = np.array([np.cos(beta), 0, -np.sin(beta)])
    dm2 = np.array([np.cos(beta - 14 * DEG), 0, -np.sin(beta - 14 * DEG)])
    dR = (R_fn(1.0) - R_fn(0.97)) / (0.03 * tube_len)
    L = p["lobe_len"]
    sheet = LipSheet(
        x0 + tube_len,
        Rt,
        dR,
        [(0.22, dm), (1.0, dm2)],
        L * 1.06,
        kappa_end=-0.060,
        unroll_mm=1.8,
    )
    lw = p["lobe_w"]
    a72 = Rt * 72 * DEG
    out = {}
    # ventral (middle) lobe of the lower lip
    lobe = dict(
        length=L,
        half_width=lw,
        keel=0.20,
        wave=0.05,
        a_center=0.0,
        div=0.0,
        phase=rng.random(),
        reflex=0.02,
    )
    out["mid"] = petal(mb, rng, -90 * DEG, x0, tube_len, R_fn, full, full, lobe, "mid", False, sheet)
    # lateral lobes of the lower lip: same sheet, diverging, tucked just behind the middle lobe
    for sgn, th in ((+1, -18 * DEG), (-1, -162 * DEG)):
        lobe = dict(
            length=L * rng.uniform(0.94, 1.02),
            half_width=lw * 0.97,
            keel=0.20,
            wave=0.06,
            a_center=sgn * a72,
            div=sgn * p["lat_div"],
            sink=0.30,
            phase=rng.random(),
            reflex=0.05,
        )
        if sgn > 0:  # theta -18: increasing theta -> fenestra with the dorsal petal
            petal(mb, rng, th, x0, tube_len, R_fn, full, fen, lobe, "lat", True, sheet)
        else:  # theta -162: decreasing theta -> fenestra
            petal(mb, rng, th, x0, tube_len, R_fn, fen, full, lobe, "lat", False, sheet)
    # two dorsal lobes: narrow, erect, recurved, margins inrolled and ciliate
    for sgn, th in ((+1, 54 * DEG), (-1, 126 * DEG)):
        e = p["up_spread"]
        d1 = unit([0.30, sgn * e * 0.7, 0.93])
        d2 = unit([-0.05, sgn * e, 0.92])
        d3 = unit([-0.80 * p["up_recurve"], sgn * e * 1.5, 0.45])
        d4 = unit([-0.70, -sgn * 0.45, 0.25 - 0.85 * p["up_hook"]])
        lobe = dict(
            length=p["up_len"],
            half_width=p["up_w"],
            kappa=0.42,
            keel=0.0,
            wave=0.10,
            dirs=[(0.20, d1), (0.55, d2), (0.80, d3), (1.0, d4)],
            tip_pow=2.4,
            face=[0.75, -sgn * 0.6, 0.0],
            curl=sgn * 1.25,
            phase=rng.random(),
        )
        if sgn > 0:
            info = petal(mb, rng, th, x0, tube_len, R_fn, fen, slit, lobe, "upper", False)
        else:
            info = petal(mb, rng, th, x0, tube_len, R_fn, slit, fen, lobe, "upper", True)
        # cilia on the margins of the distal half
        P = info["P"]
        nt = info["n_tube"]
        for _ in range(26):
            j = rng.integers(nt + int(0.5 * (len(P) - nt)), len(P) - 1)
            base = P[j, int(rng.choice([0, P.shape[1] - 1]))]
            inward = unit(P[j, P.shape[1] // 2] - base + 1e-9)
            d = unit(-0.3 * inward + rng.normal(0, 0.6, 3) + np.array([0.6, 0, 0.2]))
            mb.hair(base, d, rng.uniform(0.6, 1.4), 0.014, M_HAIR, rng)
    # a few hairs at the tips of the lower lobes and along the outside of the tube
    Pm = out["mid"]["P"]
    for _ in range(5):
        j = rng.integers(len(Pm) - 5, len(Pm))
        mb.hair(
            Pm[j, rng.integers(0, Pm.shape[1])],
            unit(rng.normal(0, 0.5, 3) + [0, 0, -1]),
            rng.uniform(0.5, 1.0),
            0.015,
            M_HAIR,
            rng,
        )
    for _ in range(26):
        tau = rng.uniform(0.05, 0.95)
        th = rng.uniform(-200, 20) * DEG
        R = R_fn(tau)
        base = np.array([x0 + tube_len * tau, R * np.cos(th), R * np.sin(th)])
        d = unit(np.array([rng.uniform(-0.1, 0.5), np.cos(th), np.sin(th)]))
        mb.hair(base, d, rng.uniform(0.4, 1.0), 0.015, M_HAIR, rng)
    return {"R_fn": R_fn, "tube_len": tube_len}


def staminal_column(mb, rng, x0, R_fn, tube_len, p):
    """Filament tube lying in the dorsal split, capped by the bearded gray anther tube."""
    n = 28
    q = np.linspace(0, 1, n)
    fil_len = tube_len + p["fil_exsert"]
    x = x0 + 0.4 + fil_len * q
    tau = np.clip((x - x0) / tube_len, 0, 1)
    past = np.clip(x - x0 - tube_len, 0, None)
    w = sm(q / 0.40)
    z = 0.35 * (1 - w) + R_fn(tau) * 0.93 * w + 0.55 * past
    path = np.stack([x, np.zeros(n), z], -1)
    rad = 0.72 * (1 - 0.06 * q)
    i = TILE["filament"]
    mb.tube(
        path,
        rad,
        10,
        M_PETAL,
        ((i + 0.03) / N_TILES, (i + 0.97) / N_TILES, 0.01, 0.99),
        ribs=5,
        rib_amp=0.04,
    )
    # anther tube: curves down toward the lower lip, rounded bearded tip
    T_end = unit(path[-1] - path[-2])
    m = 18
    drop = p["anther_drop"] * DEG
    al = p["anther_len"]
    pts = [path[-1]]
    T = T_end
    for k in range(1, m + 1):
        T = rot_axis([0, 1, 0], drop * sm(k / (m * 0.75))) @ T_end
        pts.append(pts[-1] + T * al / m)
    pts = np.array(pts)
    qq = np.linspace(0, 1, m + 1)
    rr = 0.72 + (0.90 - 0.72) * sm(qq / 0.18)
    rr = rr * (1 - 0.42 * sm((qq - 0.40) / 0.60))  # blunt cone
    rr = rr * np.sqrt(np.clip(1 - np.clip((qq - 0.88) / 0.12, 0, 1) ** 2, 0.004, 1))
    i = TILE["anther"]
    mb.tube(
        pts,
        rr,
        15,
        M_ANTHER,
        ((i + 0.03) / N_TILES, (i + 0.97) / N_TILES, 0.01, 0.99),
        ribs=5,
        rib_amp=0.06,
    )
    # white beard on the two lower anthers
    down = unit(np.cross(T, [0, 1, 0]))
    if down[2] > 0:
        down = -down
    for _ in range(44):
        k = int(rng.integers(m - 3, m + 1))
        a = rng.uniform(-1.1, 1.1)
        base = pts[k] + rr[k] * 0.9 * (np.cos(a) * down + np.sin(a) * np.array([0, 1.0, 0]))
        d = unit(T * 1.0 + down * rng.uniform(0.1, 1.0) + rng.normal(0, 0.25, 3))
        mb.hair(base, d, rng.uniform(0.40, 0.90), 0.013, M_HAIR, rng, bend=0.15)
    return pts


# ----------------------------------------------------------------------------- calyx
def calyx(mb, rng, x_ped, p):
    """Hypanthium (inferior ovary) + 5 ciliate, auricled calyx lobes. Returns x of the rim."""
    hyp_len, Rr = p["hyp_len"], p["hyp_R"]
    n = 9
    q = np.linspace(0, 1, n)
    path = np.stack([x_ped + hyp_len * q, np.zeros(n), np.zeros(n)], -1)
    rad = 0.55 + (Rr - 0.55) * np.sin(q * np.pi / 2) ** 0.75
    mb.tube(path, rad, 20, M_CALYX, (0, 1, 0, 0.2), ribs=10, rib_amp=0.05)
    x_rim = x_ped + hyp_len
    for _ in range(int(p["hairiness"] * 26)):
        qq = rng.uniform(0.15, 1.0)
        th = rng.uniform(0, 2 * np.pi)
        r = 0.55 + (Rr - 0.55) * np.sin(qq * np.pi / 2) ** 0.75
        o = np.array([0, np.cos(th), np.sin(th)])
        mb.hair(
            np.array([x_ped + hyp_len * qq, 0, 0]) + r * o,
            unit(o + [rng.uniform(-0.3, 0.5), 0, 0] + rng.normal(0, 0.2, 3)),
            rng.uniform(0.5, 1.2),
            0.014,
            M_HAIR,
            rng,
        )
    sep_len = p["sep_len"]
    for k in range(5):
        th = (-54 + 72 * k) * DEG + rng.normal(0, 0.03)
        o = np.array([0, np.cos(th), np.sin(th)])
        lat = np.array([0, -np.sin(th), np.cos(th)])
        L = sep_len * rng.uniform(0.9, 1.1)
        a0 = p["sep_spread0"] * DEG + rng.normal(0, 0.05)
        a1 = p["sep_spread1"] * DEG + rng.normal(0, 0.10)
        nr, nc = 14, 4
        s = np.linspace(0, 1, nr + 1)
        ang = a0 + (a1 - a0) * s**1.4
        T = np.cos(ang)[:, None] * np.array([1.0, 0, 0]) + np.sin(ang)[:, None] * o
        C = [np.array([x_rim - 0.15, 0, 0]) + (Rr - 0.05) * o]
        for j in range(1, nr + 1):
            C.append(C[-1] + T[j] * L / nr)
        C = np.array(C)
        nout = np.cross(T, lat)  # points outward (abaxial side)
        nout = nout * np.sign(np.einsum("ij,j->i", nout, o))[:, None]
        hw = p["sep_w"] * ((1 - s) ** 1.15 * 0.97 + 0.03)
        c = np.linspace(-1, 1, nc + 1)
        P = (
            C[:, None, :]
            + (c[None, :] * hw[:, None])[..., None] * lat[None, None, :]
            + (0.22 * hw[:, None] * (c[None, :] ** 2))[..., None] * (-nout[:, None, :])
        )
        UV = np.stack(
            [
                np.broadcast_to((0.22 + 0.6 * s)[:, None], P.shape[:2]),
                np.broadcast_to(0.5 + 0.085 * c[None, :], P.shape[:2]),
            ],
            -1,
        )
        mb.grid(P, UV, M_CALYX, flip=True)
        # marginal cilia + a few on the back of the midrib
        ncil = int(30 * p["hairiness"])
        for side in (0, -1):
            sg = -1.0 if side == 0 else 1.0
            for j in rng.choice(np.arange(0, nr), ncil, replace=True):
                base = P[j, side] + (P[j + 1, side] - P[j, side]) * rng.random()
                d = unit(sg * lat * 1.0 + nout[j] * rng.uniform(0.0, 0.8) + T[j] * rng.uniform(-0.2, 0.6))
                mb.hair(base, d, rng.uniform(0.9, 2.2), 0.014, M_HAIR, rng)
        for j in rng.choice(np.arange(0, nr - 2), max(2, ncil // 2), replace=True):
            mb.hair(
                P[j, nc // 2],
                unit(nout[j] + T[j] * rng.uniform(-0.2, 0.5)),
                rng.uniform(0.6, 1.3),
                0.014,
                M_HAIR,
                rng,
            )
        # auricles: a pair of reflexed leafy flaps at the base of each lobe
        for sg in (-1.0, 1.0):
            La = p["auricle_len"] * rng.uniform(0.75, 1.2)
            na, nca = 6, 2
            sa = np.linspace(0, 1, na + 1)
            base = C[0] + sg * lat * hw[0] * 0.72
            dang = 0.9 + 1.3 * sa  # curls back and outward over the hypanthium
            Ta = (
                -np.sin(dang)[:, None] * np.array([1.0, 0, 0]) * 1.0
                + np.cos(dang)[:, None] * o * 0.75
                + sg * 0.30 * lat[None, :]
            )
            Ta = unit(Ta)
            Ca = [base]
            for j in range(1, na + 1):
                Ca.append(Ca[-1] + Ta[j] * La / na)
            Ca = np.array(Ca)
            hwa = 0.95 * p["sep_w"] * (np.sin(np.pi * (0.25 + 0.75 * sa)) ** 0.8) * (1 - sa**3)
            ca = np.linspace(-1, 1, nca + 1)
            Pa = Ca[:, None, :] + (ca[None, :] * hwa[:, None])[..., None] * lat[None, None, :]
            UVa = np.stack(
                [
                    np.broadcast_to((0.30 + 0.2 * sa)[:, None], Pa.shape[:2]),
                    np.broadcast_to(0.62 + 0.06 * ca[None, :], Pa.shape[:2]),
                ],
                -1,
            )
            mb.grid(Pa, UVa, M_CALYX)
            for _ in range(int(4 * p["hairiness"])):
                j = rng.integers(1, na)
                mb.hair(
                    Pa[j, rng.choice([0, -1])],
                    unit(Ta[j] + sg * lat + rng.normal(0, 0.4, 3)),
                    rng.uniform(0.6, 1.3),
                    0.014,
                    M_HAIR,
                    rng,
                )
    return x_rim


def pedicel(mb, rng, length, p):
    n = 7
    q = np.linspace(0, 1, n)
    path = np.stack([length * q, np.zeros(n), -0.5 * np.sin(np.pi * q) * 0.6], -1)
    mb.tube(path, 0.42 + 0.14 * q, 8, M_GREEN, (0, 1, 0, 0.2))
    for _ in range(int(14 * p["hairiness"])):
        qq = rng.uniform(0, 1)
        th = rng.uniform(0, 2 * np.pi)
        o = np.array([0, np.cos(th), np.sin(th)])
        mb.hair(
            np.array([length * qq, 0, 0]) + 0.45 * o,
            unit(o + [rng.uniform(-0.2, 0.6), 0, 0]),
            rng.uniform(0.4, 1.0),
            0.014,
            M_HAIR,
            rng,
        )
    # paired bracteoles above the middle
    for sg in (-1.0, 1.0):
        xb = length * rng.uniform(0.55, 0.8)
        s = np.linspace(0, 1, 5)
        C = np.array([xb, sg * 0.45, 0])[None, :] + s[:, None] * 1.6 * unit([0.75, sg * 0.6, 0.15])[None, :]
        hw = 0.16 * (1 - s) + 0.02
        P = np.stack(
            [
                C + hw[:, None] * np.array([0, 0, 1.0]),
                C - hw[:, None] * np.array([0, 0, 1.0]),
            ],
            1,
        )
        UV = np.stack(
            [
                np.broadcast_to((0.3 + 0.2 * s)[:, None], (5, 2)),
                np.broadcast_to(np.array([0.6, 0.64])[None, :], (5, 2)),
            ],
            -1,
        )
        mb.grid(P, UV, M_LEAF)


# ----------------------------------------------------------------------------- flowers / buds
def flower_params(rng):
    U = rng.uniform
    return dict(
        ped_len=U(4.5, 7.5),
        hyp_len=U(2.8, 3.5),
        hyp_R=U(2.0, 2.3),
        sep_len=U(8.0, 11.0),
        sep_w=U(1.25, 1.55),
        sep_spread0=U(8, 16),
        sep_spread1=U(20, 36),
        auricle_len=U(2.8, 3.8),
        hairiness=U(0.8, 1.2),
        tube_len=U(13.0, 15.0),
        R0=U(2.15, 2.35),
        Rt=U(3.0, 3.3),
        lobe_len=U(8.0, 9.5),
        lobe_w=U(3.0, 3.4),
        lip_bend=U(98, 118),
        lat_div=U(0.10, 0.24),
        up_len=U(8.5, 10.0),
        up_w=U(1.35, 1.6),
        up_spread=U(0.30, 0.48),
        up_recurve=U(0.6, 1.1),
        up_hook=U(0.5, 1.2),
        fil_exsert=U(2.0, 3.2),
        anther_len=U(3.8, 4.6),
        anther_drop=U(42, 62),
    )


def build_open_flower(rng):
    """Open flower: total corolla ~23-25 mm (flora range 16-32 mm)."""
    p = flower_params(rng)
    mb = MB()
    pedicel(mb, rng, p["ped_len"], p)
    x_rim = calyx(mb, rng, p["ped_len"], p)
    x0 = x_rim - 0.35
    info = corolla_open(mb, rng, x0, p)
    staminal_column(mb, rng, x0, info["R_fn"], info["tube_len"], p)
    return mb, p


def build_bud(rng, t):
    """Closed bud, t in (0,1]: 0 = tiny cream-green, 1 = full-size striped violet, about to open."""
    p = flower_params(rng)
    cs = 0.45 + 0.55 * sm(t / 0.6)
    p.update(
        ped_len=p["ped_len"] * (0.45 + 0.5 * t),
        hyp_len=p["hyp_len"] * cs * 0.9,
        hyp_R=p["hyp_R"] * cs * 0.9,
        sep_len=p["sep_len"] * (0.72 + 0.33 * sm(t / 0.5)),
        sep_w=p["sep_w"] * cs,
        sep_spread0=4 + 4 * t,
        sep_spread1=6 + 14 * t,
        auricle_len=p["auricle_len"] * cs,
        hairiness=p["hairiness"] * 1.15,
    )
    mb = MB()
    pedicel(mb, rng, p["ped_len"], p)
    x_rim = calyx(mb, rng, p["ped_len"], p)
    x0 = x_rim - 0.3
    Lb = 3.5 + 15.0 * t
    rmax = 1.2 + 1.7 * sm(t / 0.9)
    r0 = p["hyp_R"] * 0.82
    n = 28
    q = np.linspace(0, 0.992, n)
    pitch = (10 + 12 * t) * DEG * q**1.5 - 4 * DEG
    T = np.stack([np.cos(pitch), np.zeros(n), np.sin(pitch)], -1)
    path = [np.array([x0, 0, 0.0])]
    for j in range(1, n):
        path.append(path[-1] + T[j] * Lb * (q[j] - q[j - 1]))
    path = np.array(path)
    qa = 0.58
    r = np.where(
        q < qa,
        r0 + (rmax - r0) * sm(q / qa),
        rmax * (1 - np.clip((q - qa) / (1 - qa), 0, 1) ** 1.8) ** 0.85,
    )
    tile = "bud_young" if t < 0.36 else ("bud_mid" if t < 0.68 else "bud_mature")
    i = TILE[tile]
    mb.tube(
        path,
        r,
        20,
        M_PETAL,
        ((i + 0.03) / N_TILES, (i + 0.97) / N_TILES, 0.01, 0.99),
        ribs=5,
        rib_amp=0.13,
        phase=np.pi / 2,
        squash=0.92,
    )
    for _ in range(int(36 + 30 * t)):
        j = rng.integers(2, n - 3)
        th = rng.uniform(0, 2 * np.pi)
        o = np.array([0, np.cos(th), np.sin(th)])
        mb.hair(
            path[j] + r[j] * o,
            unit(o + [0.3, 0, 0] + rng.normal(0, 0.25, 3)),
            rng.uniform(0.6, 1.4),
            0.015,
            M_HAIR,
            rng,
        )
    return mb, p


def build_fruit(rng):
    """Spent flower: swelling capsule inside the persistent calyx, capped by the withered corolla."""
    p = flower_params(rng)
    p.update(
        hyp_len=rng.uniform(5.5, 7.0),
        hyp_R=rng.uniform(2.7, 3.2),
        sep_spread0=rng.uniform(4, 10),
        sep_spread1=rng.uniform(10, 22),
    )
    mb = MB()
    pedicel(mb, rng, p["ped_len"], p)
    x_rim = calyx(mb, rng, p["ped_len"], p)
    n = 16
    q = np.linspace(0, 1, n)
    L = rng.uniform(9.0, 13.0)
    pitch = -(rng.uniform(25, 60) * DEG) * q**1.3 + 0.25 * np.sin(q * 9 + rng.uniform(0, 6))
    yaw = rng.normal(0, 0.35) * q + 0.2 * np.sin(q * 7 + rng.uniform(0, 6))
    T = np.stack([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)], -1)
    path = [np.array([x_rim - 0.4, 0, 0.0])]
    for j in range(1, n):
        path.append(path[-1] + T[j] * L / (n - 1))
    r = (1.5 * (1 - q) ** 0.7 + 0.25) * (1 + 0.18 * np.sin(q * 11 + rng.uniform(0, 6)))
    i = TILE["wilt"]
    mb.tube(
        np.array(path),
        r,
        10,
        M_PETAL,
        ((i + 0.03) / N_TILES, (i + 0.97) / N_TILES, 0.01, 0.99),
        ribs=5,
        rib_amp=0.30,
        squash=0.6,
    )
    return mb, p


# ----------------------------------------------------------------------------- leaves
def build_leaf(
    rng,
    length,
    width,
    n_teeth=20,
    arch0=40.0,
    droop=55.0,
    fold=16.0,
    wave=1.0,
    twist=0.0,
    nv=10,
    hairs=0,
    tooth_amp=0.045,
    base_rows=44,
):
    """Sessile lanceolate-elliptic leaf with irregularly serrate margins.

    Local frame: origin at the insertion, +X away from the stem, +Z up (adaxial).
    length/width in mm (width = full blade width).
    """
    W = width / 2.0
    # irregular forward-pointing teeth, independent on the two margins
    teeth = []
    for side in range(2):
        edges = [0.07]
        while edges[-1] < 0.955:
            edges.append(edges[-1] + (0.90 / n_teeth) * rng.uniform(0.55, 1.5))
        edges = np.array(edges)
        amps = rng.uniform(0.45, 1.35, len(edges) - 1) * tooth_amp
        teeth.append((edges, amps))
    u_rows = set(np.round(np.linspace(0, 1, base_rows), 5))
    for edges, _ in teeth:
        for a, b in zip(edges[:-1], edges[1:]):
            u_rows.add(round(float(a + 0.78 * (b - a)), 5))
            u_rows.add(round(float(b), 5))
    u = np.array(sorted(x for x in u_rows if 0 <= x <= 1.0))
    keep = [0]
    for i in range(1, len(u)):
        if u[i] - u[keep[-1]] > 0.0035 or i == len(u) - 1:
            keep.append(i)
    u = u[keep]
    u[-1] = 0.997

    def tooth_profile(side):
        edges, amps = teeth[side]
        k = np.clip(np.searchsorted(edges, u, side="right") - 1, 0, len(edges) - 2)
        ph = np.clip((u - edges[k]) / (edges[k + 1] - edges[k]), 0, 1)
        saw = np.where(ph < 0.78, (ph / 0.78) ** 1.4, 1 - (ph - 0.78) / 0.22)
        inside = (u >= edges[0]) & (u <= edges[-1])
        env = sm(u / 0.12) * (1 - sm((u - 0.90) / 0.10))
        return np.where(inside, saw * amps[k] * env, 0.0)

    shape = leaf_shape(u)
    w_lo = W * (shape + tooth_profile(0))
    w_hi = W * (shape + tooth_profile(1))
    v = np.linspace(-1, 1, nv + 1)
    # midrib curve: rises from the stem then arches over
    pitch = (arch0 - droop * u**1.35) * DEG
    yaw = rng.normal(0, 4.0) * DEG * u
    T = np.stack([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)], -1)
    C = [np.zeros(3)]
    for j in range(1, len(u)):
        C.append(C[-1] + 0.5 * (T[j] + T[j - 1]) * (u[j] - u[j - 1]) * length)
    C = np.array(C)
    N = transport(T, np.array([0, 0, 1.0]))
    tw = twist * DEG * u
    ph_lo, ph_hi = rng.uniform(0, 2 * np.pi, 2)
    f_wave = rng.uniform(2.2, 3.8)
    P = np.empty((len(u), nv + 1, 3))
    UV = np.empty((len(u), nv + 1, 2))
    for j in range(len(u)):
        n = rot_axis(T[j], tw[j]) @ N[j]
        lat = np.cross(n, T[j])
        y = np.where(v < 0, v * w_lo[j], v * w_hi[j])
        fol = fold * DEG * (1 - 0.5 * u[j])
        av = np.abs(v)
        wl = 0.5 * (w_lo[j] + w_hi[j])
        zz = (
            np.abs(y) * np.tan(fol) * (1 - 0.35 * av)  # shallow V, margins rolling flat
            - 0.10 * wl * av**2.2
            + wave
            * 0.055
            * W
            * av**2
            * np.where(
                v < 0,
                np.sin(2 * np.pi * f_wave * u[j] + ph_lo),
                np.sin(2 * np.pi * f_wave * u[j] + ph_hi),
            )
            * sm(u[j] / 0.2)
        )
        P[j] = C[j][None, :] + y[:, None] * lat[None, :] + zz[:, None] * n[None, :]
        # V normalized by the *untoothed* outline so veins do not follow the teeth
        vn = y / max(W * shape[j], 1e-6)
        UV[j, :, 0] = 0.002 + 0.996 * u[j]
        UV[j, :, 1] = 0.5 + 0.48 * np.clip(vn, -1.04, 1.04)
    mb = MB()
    mb.grid(P, UV, M_LEAF)
    # raised midrib on the lower face
    sel = np.arange(0, len(u), 2)
    mr = 0.011 * width * (1 - 0.85 * u[sel]) + 0.05
    mid_path = C[sel] - N[sel] * (mr * 0.55)[:, None]
    mb.tube(mid_path, mr, 6, M_GREEN, (0, 1, 0.3, 0.9), n0=(0, 1, 0))
    for _ in range(hairs):
        j = rng.integers(1, len(u) - 1)
        side = rng.choice([0, nv])
        sg = -1.0 if side == 0 else 1.0
        lat = np.cross(N[j], T[j])
        mb.hair(
            P[j, side],
            unit(sg * lat + N[j] * rng.uniform(-0.3, 0.6) + T[j] * 0.3),
            rng.uniform(0.5, 1.2),
            0.015,
            M_HAIR,
            rng,
        )
    return mb


# ----------------------------------------------------------------------------- stem
def stem_axis(h, H, sway):
    """Gently swaying erect axis; h, H in mm. Returns xyz."""
    q = np.clip(h / H, 0, None)  # below ground the axis is straight (q**1.6 is NaN for q < 0)
    x = sway[0] * q**1.6 * H * 0.035 + sway[2] * np.sin(q * 5.1 + sway[3]) * 2.5 * q
    y = sway[1] * q**1.8 * H * 0.030 + sway[2] * np.cos(q * 4.3 + sway[4]) * 2.0 * q
    return np.stack([x, y, h], -1)


def stem_radius(h, H, h_raceme):
    q = np.clip(h / H, 0, 1)
    r = 3.3 - 1.5 * q
    top = np.clip((h - h_raceme) / (H - h_raceme), 0, 1)
    return r * (1 - 0.62 * top**1.2) * (1 + 0.25 * np.exp(-h / 12.0))


def build_stem(rng, H, h_raceme, sway, n_rings=220, n_sides=20):
    h = np.linspace(-6.0, H, n_rings)
    path = stem_axis(h, H, sway)
    rad = stem_radius(h, H, h_raceme)
    rad[-3:] *= np.array([0.8, 0.5, 0.15])
    mb = MB()
    # angular (ridged) stem: 5 low ribs that spiral slowly, as left by decurrent leaf bases
    T = path_tangents(path)
    N = transport(T, np.array([1.0, 0, 0]))
    B = np.cross(T, N)
    ang = np.linspace(0, 2 * np.pi, n_sides + 1)
    q = (h - h[0]) / (h[-1] - h[0])
    P = np.empty((n_rings, n_sides + 1, 3))
    for j in range(n_rings):
        rib = 1 + 0.15 * np.cos(5 * (ang - 1.2 * q[j])) ** 2 * (0.5 + 0.5 * q[j])
        r = rad[j] * rib
        P[j] = path[j][None, :] + r[:, None] * (np.cos(ang)[:, None] * N[j] + np.sin(ang)[:, None] * B[j])
    UV = np.stack(
        [
            np.broadcast_to((ang / (2 * np.pi))[None, :], P.shape[:2]),
            np.broadcast_to(q[:, None], P.shape[:2]),
        ],
        -1,
    )
    mb.grid(P, UV, M_GREEN, flip=True)
    # short ascending hairs, mostly on the angles and denser in the inflorescence
    for _ in range(1100):
        hh = H * rng.uniform(0.03, 1.0) ** 0.6
        if rng.random() > 0.25 + 0.75 * (hh / H) ** 2:
            continue
        j = int(np.clip(np.searchsorted(h, hh), 1, n_rings - 2))
        a = rng.uniform(0, 2 * np.pi)
        o = np.cos(a) * N[j] + np.sin(a) * B[j]
        mb.hair(
            path[j] + rad[j] * 1.03 * o,
            unit(o + T[j] * rng.uniform(0.0, 0.9)),
            rng.uniform(0.35, 1.1),
            0.015,
            M_HAIR,
            rng,
        )
    return mb
