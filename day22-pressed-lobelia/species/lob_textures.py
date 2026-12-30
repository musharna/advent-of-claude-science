"""Procedural textures for the Lobelia siphilitica model (numpy only, no bpy).

Arrays are indexed [row = V, col = U] with row 0 at V = 0 (bottom), values sRGB 0..1.
"""

import struct
import zlib

import numpy as np


def write_png(path, arr):
    """arr: H x W x 3 float (0..1) or uint8, row 0 = bottom (V = 0)."""
    a = np.asarray(arr)
    if a.dtype != np.uint8:
        a = (np.clip(a, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    a = a[::-1]  # PNG row 0 is the top
    h, w, c = a.shape
    assert c == 3, c
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, w * 3)], axis=1).tobytes()

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        f.write(chunk(b"IEND", b""))


def sm(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(img, col, w):
    """Blend an RGB color into img (H,W,3) with weight w (H,W)."""
    col = np.asarray(col, float)
    return img + (col[None, None, :] - img) * np.clip(w, 0, 1)[..., None]


def value_noise(shape, freq, rng):
    h, w = shape
    gy, gx = freq
    g = rng.random((gy + 2, gx + 2))
    y = np.linspace(0, gy, h, endpoint=False)
    x = np.linspace(0, gx, w, endpoint=False)
    yi = y.astype(int)
    xi = x.astype(int)
    yf = y - yi
    xf = x - xi
    yf = yf * yf * (3 - 2 * yf)
    xf = xf * xf * (3 - 2 * xf)
    a = g[yi][:, xi]
    b = g[yi][:, xi + 1]
    c = g[yi + 1][:, xi]
    d = g[yi + 1][:, xi + 1]
    return (a * (1 - xf) + b * xf) * (1 - yf)[:, None] + (c * (1 - xf) + d * xf) * yf[:, None]


def fbm(shape, freq, rng, octaves=4):
    out = np.zeros(shape)
    amp = 1.0
    tot = 0.0
    fy, fx = freq
    for _ in range(octaves):
        out += amp * value_noise(shape, (fy, fx), rng)
        tot += amp
        amp *= 0.5
        fy *= 2
        fx *= 2
    return out / tot


def worley(shape, cells, rng):
    """Returns F1, F2 (in cell units) of a jittered-grid cellular noise."""
    h, w = shape
    cy, cx = cells
    pts = rng.random((cy + 2, cx + 2, 2))
    y = (np.arange(h) + 0.5) / h * cy
    x = (np.arange(w) + 0.5) / w * cx
    yy, xx = np.meshgrid(y, x, indexing="ij")
    iy = yy.astype(int)
    ix = xx.astype(int)
    f1 = np.full((h, w), 9.0)
    f2 = np.full((h, w), 9.0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cyi = iy + dy
            cxi = ix + dx
            p = pts[cyi + 1, cxi + 1]
            d = np.hypot(cyi + p[..., 0] - yy, cxi + p[..., 1] - xx)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            f1 = np.where(closer, d, f1)
    return f1, f2


def leaf_shape(u):
    """Canonical normalized half-width of the lamina (max 1) at u in [0,1]. Shared with geometry."""
    u = np.clip(u, 0.0, 1.0)
    p, q = 1.25, 0.95
    f = u**p * (1 - u) ** q
    fmax = (p / (p + q)) ** p * (q / (p + q)) ** q
    return 0.10 * (1 - u) ** 5 + f / fmax * 0.985


def leaf_maps(rng, W=2048, H=768):
    """Albedo (sRGB), tangent-space normal map, and height for a lanceolate, pinnately veined leaf.

    U runs base -> tip; V = 0.5 + 0.48 * v with v in [-1, 1] across the (width-normalized) lamina.
    """
    u = (np.arange(W) + 0.5) / W
    v = ((np.arange(H) + 0.5) / H - 0.5) / 0.48
    U, V = np.meshgrid(u, v)
    av = np.clip(np.abs(V), 0, 1)
    shape_u = leaf_shape(U)

    # --- secondary veins: straight lines in q-space, arching toward the apex in leaf space
    g = 0.55 * av + 0.45 * av**2.3
    q = U - 0.19 * g * (0.55 + 0.75 * (1 - U))
    n_sec = 10
    base = np.linspace(0.05, 0.86, n_sec)
    step = base[1] - base[0]
    dq = np.full((H, W), 9.0)
    for side in (0, 1):
        starts = base + rng.uniform(-0.22, 0.22, n_sec) * step + (0.45 * step if side else 0.0)
        m = (V > 0) if side else (V <= 0)
        dside = np.full((H, W), 9.0)
        for s0 in starts:
            dside = np.minimum(dside, np.abs(q - s0))
        dq = np.where(m, dside, dq)
    wq = 0.0030 * (1.0 - 0.55 * av)
    fade = 1.0 - sm((av - 0.80) / 0.20)
    sec = np.exp(-((dq / wq) ** 2)) * fade
    sec_soft = np.exp(-((dq / (wq * 3.2)) ** 2)) * fade
    bulge = sm(dq / (0.5 * step)) ** 0.8

    # --- midrib (physical width tapers; V is width-normalized so divide by the outline)
    mid_w = (0.030 * (1 - 0.82 * U) + 0.006) / np.maximum(shape_u, 0.06)
    mid = np.exp(-((V / mid_w) ** 2))
    mid_soft = np.exp(-((V / (mid_w * 2.4)) ** 2))

    # --- tertiary reticulation at two scales
    f1, f2 = worley((H, W), (20, 66), rng)
    tert1 = 1.0 - sm((f2 - f1) / 0.10)
    f1b, f2b = worley((H, W), (52, 172), rng)
    tert2 = 1.0 - sm((f2b - f1b) / 0.14)
    cell = sm(f1b / 0.6)

    lo = fbm((H, W), (3, 7), rng, 4)
    fine = fbm((H, W), (60, 160), rng, 3)

    # --- height: veins impressed on the upper face, lamina puffed between them (rugose)
    height = (
        -1.00 * mid_soft
        - 0.55 * sec_soft
        - 0.12 * tert1 * (1 - sec_soft)
        - 0.07 * tert2
        + 0.32 * bulge * (1 - mid_soft)
        + 0.05 * cell
        + 0.06 * fine
    )

    # --- albedo
    img = np.empty((H, W, 3))
    img[:] = (0.165, 0.335, 0.105)
    img = mix(img, (0.245, 0.425, 0.125), sm((lo - 0.35) / 0.45) * 0.75)
    img = mix(img, (0.105, 0.250, 0.085), sm((0.45 - lo) / 0.4) * 0.55)
    img = mix(img, (0.125, 0.285, 0.090), (1 - bulge) * 0.25)
    vein_col = (0.50, 0.63, 0.28)
    img = mix(img, vein_col, 0.10 * tert2)
    img = mix(img, vein_col, 0.15 * tert1)
    img = mix(img, vein_col, 0.62 * sec)
    img = mix(img, (0.62, 0.73, 0.38), 0.88 * mid)
    img *= (0.94 + 0.12 * fine)[..., None]
    # a few small blemishes (old leaves in the field are never clean)
    for _ in range(4):
        cu, cv = rng.uniform(0.1, 0.92), rng.uniform(-0.8, 0.8)
        r = rng.uniform(0.004, 0.012)
        d2 = ((U - cu) / r) ** 2 + ((V - cv) / (r * 5.5)) ** 2
        img = mix(img, (0.36, 0.38, 0.16), 0.45 * np.exp(-d2))
        img = mix(img, (0.20, 0.16, 0.07), 0.6 * np.exp(-d2 * 6))

    # --- normal map
    k = 3.2
    dhy, dhx = np.gradient(height)
    nx, ny, nz = -k * dhx, -k * dhy, np.ones_like(height)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nrm = np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5
    hn = (height - height.min()) / (height.max() - height.min())
    return np.clip(img, 0, 1), nrm, hn


# ----------------------------------------------------------------------------- petals
N_TILES = 9
TILE = {
    "upper": 0,
    "lat": 1,
    "mid": 2,
    "bud_young": 3,
    "bud_mid": 4,
    "bud_mature": 5,
    "filament": 6,
    "anther": 7,
    "wilt": 8,
}
TUBE_V = 0.5  # V below this is the corolla tube, above is the free lobe

LOBE = (0.420, 0.330, 0.810)
LOBE_LIGHT = (0.530, 0.450, 0.870)
DEEP = (0.320, 0.215, 0.690)
DEEPV = (0.330, 0.180, 0.580)
TUBE = (0.610, 0.530, 0.860)
WHITE = (0.900, 0.890, 0.945)
PINKV = (0.520, 0.360, 0.800)


def petal_atlas(rng, TW=256, TH=1024):
    cu = ((np.arange(TW) + 0.5) / TW * 2 - 1)[None, :] * np.ones((TH, 1))
    V = ((np.arange(TH) + 0.5) / TH)[:, None] * np.ones((1, TW))
    acu = np.abs(cu)
    t = np.clip(V / TUBE_V, 0, 1)
    l = np.clip((V - TUBE_V) / (1 - TUBE_V), 0, 1)
    lobe_w = sm((V - TUBE_V + 0.02) / 0.04)
    atlas = np.zeros((TH, TW * N_TILES, 3))

    def veins(n, sharp, jitter):
        nz = fbm((TH, TW), (5, 3), rng, 3)
        return (0.5 + 0.5 * np.cos(cu * np.pi * n + (nz - 0.5) * jitter)) ** sharp

    def put(name, img):
        i = TILE[name]
        atlas[:, i * TW : (i + 1) * TW] = np.clip(img, 0, 1)

    def lower(asym):
        """asym=False: ventral petal (white on both seams); True: lateral (white only on +cu side)."""
        side_w = sm((cu - 0.30) / 0.45) if asym else sm((acu - 0.38) / 0.40)
        pal_w = sm((cu - 0.28) / 0.45) if asym else sm((acu - 0.34) / 0.40)
        # tube: lavender with broad white bands along the seams, violet veins
        tube = np.empty((TH, TW, 3))
        tube[:] = TUBE
        tube = mix(tube, WHITE, 0.62 * sm((side_w - 0.45) / 0.55) * sm(t / 0.25))
        tube = mix(tube, DEEPV, 0.50 * np.exp(-((cu / 0.075) ** 2)) * (1 - side_w))
        tube = mix(tube, DEEPV, 0.22 * veins(7, 5, 2.0) * (1 - side_w))
        if asym:
            tube = mix(tube, DEEPV, 0.32 * sm((-cu - 0.25) / 0.6))
        tube = mix(tube, (0.86, 0.90, 0.80), 0.7 * (1 - sm(t / 0.14)))
        # free lobe: saturated periwinkle, white swollen patch at the base toward the seams
        lobe = np.empty((TH, TW, 3))
        lobe[:] = LOBE
        mott = fbm((TH, TW), (9, 4), rng, 4)
        lobe = mix(lobe, LOBE_LIGHT, 0.55 * sm((mott - 0.45) / 0.35))
        lobe = mix(lobe, DEEP, 0.16 * veins(11, 6, 7.0) * sm(l / 0.2))
        lobe = mix(lobe, DEEP, 0.30 * np.exp(-((cu / 0.05) ** 2)) * sm(l / 0.15))
        lobe = mix(lobe, LOBE_LIGHT, 0.25 * np.exp(-((l / 0.30) ** 2)))
        lobe = mix(lobe, WHITE, 0.95 * np.exp(-((l / 0.26) ** 2.4)) * pal_w)
        lobe = mix(lobe, DEEP, 0.18 * sm((l - 0.75) / 0.25))
        return tube * (1 - lobe_w[..., None]) + lobe * lobe_w[..., None]

    put("mid", lower(False))
    put("lat", lower(True))

    # dorsal petals: darker violet striped tube, pinkish-violet lobes
    tube = np.empty((TH, TW, 3))
    tube[:] = (0.470, 0.370, 0.790)
    for c0 in (-0.62, 0.0, 0.62):
        tube = mix(tube, DEEPV, 0.62 * np.exp(-(((cu - c0) / 0.085) ** 2)))
    tube = mix(tube, DEEPV, 0.20 * veins(9, 5, 2.0))
    tube = mix(tube, (0.84, 0.88, 0.80), 0.7 * (1 - sm(t / 0.14)))
    lobe = np.empty((TH, TW, 3))
    lobe[:] = PINKV
    lobe = mix(lobe, LOBE, sm((l - 0.25) / 0.6))
    mott = fbm((TH, TW), (9, 4), rng, 4)
    lobe = mix(lobe, LOBE_LIGHT, 0.40 * sm((mott - 0.45) / 0.35))
    lobe = mix(lobe, DEEPV, 0.20 * veins(7, 6, 3.0))
    lobe = mix(lobe, DEEPV, 0.25 * np.exp(-((cu / 0.07) ** 2)))
    put("upper", tube * (1 - lobe_w[..., None]) + lobe * lobe_w[..., None])

    # closed buds: U wraps around the bud, 5 ribs = petal midveins
    uu = (cu + 1) / 2
    rib = 0.5 + 0.5 * np.cos(2 * np.pi * 5 * uu)
    fine = fbm((TH, TW), (40, 12), rng, 3)
    b = np.empty((TH, TW, 3))
    b[:] = (0.800, 0.850, 0.570)
    b = mix(b, (0.610, 0.740, 0.390), 0.55 * rib**2)
    b = mix(b, (0.800, 0.800, 0.860), 0.35 * sm((V - 0.55) / 0.4))
    put("bud_young", b * (0.95 + 0.1 * fine[..., None]))
    b = np.empty((TH, TW, 3))
    b[:] = (0.790, 0.840, 0.640)
    b = mix(b, (0.730, 0.700, 0.890), sm((V - 0.12) / 0.4))
    b = mix(b, (0.470, 0.400, 0.770), 0.62 * rib**3 * sm((V - 0.1) / 0.3))
    put("bud_mid", b * (0.95 + 0.1 * fine[..., None]))
    b = np.empty((TH, TW, 3))
    b[:] = (0.720, 0.670, 0.880)
    b = mix(b, DEEPV, 0.80 * rib**4)
    b = mix(b, (0.800, 0.780, 0.930), 0.42 * (1 - rib) ** 4)
    b = mix(b, (0.830, 0.860, 0.800), 0.75 * (1 - sm(V / 0.16)))
    put("bud_mature", b * (0.95 + 0.1 * fine[..., None]))

    # filament tube: pale at the base, violet-blue where exposed
    f = np.empty((TH, TW, 3))
    f[:] = (0.800, 0.780, 0.920)
    f = mix(f, (0.390, 0.240, 0.560), sm((V - 0.30) / 0.35))
    f = mix(f, (0.360, 0.200, 0.460), 0.35 * (0.5 + 0.5 * np.cos(2 * np.pi * 5 * uu)) ** 4)
    put("filament", f)

    # anther tube: lead gray, dark sutures and striations, pale tip
    a = np.empty((TH, TW, 3))
    a[:] = (0.450, 0.445, 0.440)
    stri = fbm((TH, TW), (3, 60), rng, 2)
    a = mix(a, (0.380, 0.360, 0.330), 0.6 * sm((stri - 0.4) / 0.3))
    a = mix(a, (0.150, 0.130, 0.125), 0.75 * (0.5 + 0.5 * np.cos(2 * np.pi * 5 * uu)) ** 7)
    a = mix(a, (0.780, 0.740, 0.620), sm((V - 0.93) / 0.05))
    a = mix(a, (0.560, 0.500, 0.700), 0.8 * (1 - sm(V / 0.10)))
    put("anther", a)
    # withered corolla: papery tan-brown with dull violet remnants toward the base
    wl = np.empty((TH, TW, 3))
    wl[:] = (0.560, 0.470, 0.350)
    wn = fbm((TH, TW), (6, 30), rng, 3)
    wl = mix(wl, (0.360, 0.270, 0.200), 0.7 * sm((wn - 0.40) / 0.3))
    wl = mix(wl, (0.470, 0.400, 0.560), 0.45 * sm((0.45 - V) / 0.4))
    put("wilt", wl)
    return atlas


if __name__ == "__main__":
    import sys

    out = sys.argv[1]
    rng = np.random.default_rng(7)
    alb, nrm, hgt = leaf_maps(rng)
    write_png(f"{out}/leaf_albedo.png", alb)
    write_png(f"{out}/leaf_normal.png", nrm)
    write_png(f"{out}/petal_atlas.png", petal_atlas(rng))
    print("wrote textures to", out)
