# Workflow figure for one tree, 2x2: photo -> SAM 3 tree mask -> MoGe-2 3D points -> height, beside the USGS LiDAR
# points around the same tree. Panels 3 and 4 share one vertical scale (meters).
# Input: PTS.npz from photo_points.py, figures/scene_<TAG>.npz (stem at its center unless --oid, a survey tree), or
# SAMPLES.jsonl in place of SCENE_TAG: surface (dsm) and ground (dtm) model values at 1 m offsets dx, dy from the stem
# (UK Environment Agency rasters, sampled by syc_sample.py); surface cells > 0.5 m above ground count as returns.
# Usage: python workflow_fig.py PTS.npz SCENE_TAG OUT.png --credit TEXT --lidar TEXT --name TEXT [--oid N]
import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render_scene as rs

ap = argparse.ArgumentParser()
for a in ("pts", "tag", "out"):
    ap.add_argument(a)
ap.add_argument("--credit", required=True)  # panel 1 subtitle: photo source and license
ap.add_argument("--lidar", required=True)  # panel 4 subtitle: LiDAR source and year
ap.add_argument(
    "--name", required=True
)  # title, e.g. "The Big Tree, a bur oak in Missouri"
ap.add_argument("--oid", type=int)
A = ap.parse_args()
S = 2  # supersampling
PW, PH, HEAD, GAP, TITLE = (
    820,
    660,
    140,
    70,
    110,
)  # panel, panel header, gaps, figure title (output px)
W, H = 2 * PW + 3 * GAP, TITLE + 2 * (HEAD + PH) + GAP
INK, ORANGE, MUTED, GRID, BG = (
    (40, 40, 40),
    (201, 102, 43),
    (130, 130, 130),
    (225, 223, 216),
    (251, 250, 247),
)
F = lambda w, s: ImageFont.truetype(f"fonts/Inter-{w}.ttf", s * S)
canvas = Image.new("RGB", (W * S, H * S), BG)
dr = ImageDraw.Draw(canvas)
X0 = [GAP + (i % 2) * (PW + GAP) for i in range(4)]  # panel left edges
Y0 = [
    TITLE + (i // 2) * (HEAD + PH + GAP // 2) + HEAD for i in range(4)
]  # panel top edges

d = np.load(A.pts)
img, m, P = d["img"], d["mask"], d["points"]
h_photo = float(d["h3d"])
if A.tag.endswith(".jsonl"):
    import json
    R = [r for r in map(json.loads, open(A.tag)) if r["z"] is not None]
    gr = [r for r in R if r["k"] == "dtm"]
    z0 = min(r["z"] for r in gr)
    gnear = lambda r: min(gr, key=lambda q: (q["dx"] - r["dx"]) ** 2 + (q["dy"] - r["dy"]) ** 2)["z"]
    R = gr + [r for r in R if r["k"] == "dsm" and r["z"] - gnear(r) > 0.5]
    pts = {k: np.array(v, float) for k, v in dict(x=[r["dx"] for r in R], y=[r["dy"] for r in R], z=[r["z"] - z0 for r in R],
                                                     c=[2 if r["k"] == "dtm" else 1 for r in R]).items()}
    T = None
else:
    pts, T = rs.load(A.tag)
if (
    A.oid is not None
):  # a survey tree: stem = inventory point, height from results/per_tree.csv
    t = T[T.oid == A.oid].iloc[0]
    sx, sy, g0, h_lidar = t.ex, t.ny, t.g0, float(t.lidar_h)
else:  # same rule as ept_heights.py: highest non-ground return within 3 m of the stem point minus
    # the median ground return within 3 m (6 m if fewer than 3 ground points)
    rr = np.hypot(pts["x"], pts["y"])
    gz = pts["z"][(pts["c"] == 2) & (rr <= 3)]
    if len(gz) < 3:
        gz = pts["z"][(pts["c"] == 2) & (rr <= 6)]
    sx, sy, g0 = 0.0, 0.0, float(np.median(gz))
    h_lidar = float(pts["z"][(pts["c"] != 2) & (rr <= 3)].max() - g0)
hmax = max(h_photo, h_lidar) * 1.2
ppm = (PH - 30) / hmax  # output px per meter, panels 3 and 4
base_y = Y0[2] + PH - 10  # ground line of panels 3 and 4


def head(i, title, sub):
    dr.text(
        (X0[i] * S, (Y0[i] - HEAD + 14) * S), title, font=F("SemiBold", 54), fill=INK
    )
    dr.text(
        (X0[i] * S, (Y0[i] - HEAD + 82) * S), sub, font=F("Regular", 40), fill=MUTED
    )


def photo_panel(i, im):
    im = Image.fromarray(im)
    sc = min(PW / im.width, PH / im.height)
    im = im.resize((int(im.width * sc * S), int(im.height * sc * S)), Image.LANCZOS)
    ox, oy = X0[i] * S + (PW * S - im.width) // 2, Y0[i] * S + (PH * S - im.height) // 2
    canvas.paste(im, (ox, oy))
    return sc, ox, oy


dr.text(
    (GAP * S, 26 * S),
    f"{A.name}: photo {h_photo:.1f} m, LiDAR {h_lidar:.1f} m",
    font=F("SemiBold", 62),
    fill=INK,
)

# 1 photo, 2 mask with its top and bottom
photo_panel(0, img)
over = img.astype(float).copy()
over[~m] = over[~m] * 0.35 + 255 * 0.65
over[m] = over[m] * 0.45 + np.array(ORANGE) * 0.55
sc, ox, oy = photo_panel(1, over.astype(np.uint8))
ys = np.where(m.any(1))[0]
for yy in (ys.min(), ys.max()):
    dr.line(
        [(X0[1] * S, oy + yy * sc * S), ((X0[1] + PW) * S, oy + yy * sc * S)],
        fill=INK,
        width=3 * S,
    )
head(0, "1  One photo", A.credit)
head(1, "2  Find the tree", "SAM 3 model; its top and base")

# 3 photo points: frame with "up" along base->top, viewed 35 degrees around it to show depth
y0, y1 = ys.min(), ys.max()
k = max(1, round(0.03 * (y1 - y0 + 1)))
r = np.arange(m.shape[0])[:, None]
band = lambda sel: np.median(P[sel & np.isfinite(P).all(-1)], 0)
top, bot = band(m & (r >= y0) & (r < y0 + k)), band(m & (r > y1 - k) & (r <= y1))
u = (top - bot) / np.linalg.norm(top - bot)
s_ax = np.cross(u, [0, 0, 1.0])
s_ax /= np.linalg.norm(s_ax)
d_ax = np.cross(s_ax, u)
ok = np.isfinite(P).all(-1) & (P[..., 2] < bot[2] + 25)
rng = np.random.default_rng(0)
sel = np.flatnonzero(ok.ravel())
sel = rng.choice(sel, min(len(sel), 300000), replace=False)
Q, col, inm = P.reshape(-1, 3)[sel] - bot, img.reshape(-1, 3)[sel], m.ravel()[sel]
th = np.radians(35)
hz = Q @ s_ax * np.cos(th) + Q @ d_ax * np.sin(th)
vt = Q @ u
dep = -(Q @ s_ax) * np.sin(th) + Q @ d_ax * np.cos(th)
cx = (X0[2] + PW / 2 - 40) * S
keep = (np.abs(hz) * ppm < PW / 2 - 60) & (vt > -0.3)  # nothing below the tree's base
o = np.argsort(-dep[keep])
px = (cx + hz[keep][o] * ppm * S).astype(int)
py = ((base_y - vt[keep][o] * ppm) * S).astype(int)
c = col[keep][o].astype(float)
c[~inm[keep][o]] = c[~inm[keep][o]] * 0.35 + 255 * 0.65
arr = np.asarray(canvas).copy()
for dx in range(S):
    for dy in range(S):
        arr[np.clip(py + dy, 0, H * S - 1), np.clip(px + dx, 0, W * S - 1)] = c.astype(
            np.uint8
        )
canvas.paste(Image.fromarray(arr))
dr = ImageDraw.Draw(canvas)
head(2, "3  Photo to 3D points", "MoGe-2 depth model, in meters")

# 4 LiDAR: points in a 6 m slab through the stem, side view
L = dict(x=pts["x"] - sx, y=pts["y"] - sy, h=pts["z"] - g0)
slab = (np.abs(L["y"]) < 3) & (np.abs(L["x"]) * ppm < PW / 2 - 60) & (L["h"] > -1)
cx4 = (X0[3] + PW / 2 - 40) * S
near = np.hypot(L["x"], L["y"]) <= 3
if T is None and A.tag.endswith(".jsonl"):  # 1 m surface model: side profile along the W-E transect (dy = 0)
    on = (L["y"] == 0) & (np.abs(L["x"]) <= 12) & (np.abs(L["x"]) * ppm < PW / 2 - 60)
    gx = np.sort(np.unique(L["x"][on & (pts["c"] == 2)]))
    gh = np.array([L["h"][on & (pts["c"] == 2) & (L["x"] == v)][0] for v in gx])
    xs = np.arange(gx.min(), gx.max() + 1)
    ground = np.interp(xs, gx, gh)
    surf = ground.copy()
    for i, v in enumerate(xs):
        k_ = on & (pts["c"] == 1) & (L["x"] == v)
        if k_.any():
            surf[i] = max(surf[i], L["h"][k_].max())
    P_ = lambda x_, h_: (cx4 + x_ * ppm * S, (base_y - h_ * ppm) * S)
    for sel, fill in ((np.ones(len(xs), bool), (120, 120, 114)),):
        i0, i1 = np.flatnonzero(sel)[[0, -1]]
        poly = [P_(xs[i], surf[i]) for i in range(i0, i1 + 1)] + [P_(xs[i], ground[i]) for i in range(i1, i0 - 1, -1)]
        dr.polygon(poly, fill=fill)
    dr.line([P_(x_, h_) for x_, h_ in zip(xs, ground)], fill=MUTED, width=3 * S)
else:
    for nr, fill, rad in ((False, (170, 170, 162), 2.5), (True, INK, 3)):
        k_ = slab & (near == nr)
        for x_, h_ in zip(L["x"][k_], L["h"][k_]):
            X, Y = cx4 + x_ * ppm * S, (base_y - h_ * ppm) * S
            dr.ellipse(
                [X - rad * S / 2, Y - rad * S / 2, X + rad * S / 2, Y + rad * S / 2],
                fill=fill,
            )
head(3, "4  Check: laser scan from aircraft", A.lidar)

# shared meter grid (labels on a background chip so points never cover them) and height bars
for i, h_, colr in ((2, h_photo, ORANGE), (3, h_lidar, INK)):
    xl, xr = X0[i] * S, (X0[i] + PW) * S
    for g in range(0, int(hmax) + 1, 10):
        yy = (base_y - g * ppm) * S
        dr.line([(xl, yy), (xr, yy)], fill=GRID, width=S)
        lab = f"{g} m"
        bb = dr.textbbox((xl, yy - 46 * S), lab, font=F("Regular", 38))
        dr.rectangle(
            [bb[0] - 4 * S, bb[1] - 2 * S, bb[2] + 4 * S, bb[3] + 2 * S], fill=BG
        )
        dr.text((xl, yy - 46 * S), lab, font=F("Regular", 38), fill=MUTED)
    bx = xr - 50 * S
    dr.line([(bx, base_y * S), (bx, (base_y - h_ * ppm) * S)], fill=colr, width=9 * S)
    dr.text(
        (bx - 16 * S, (base_y - h_ * ppm + 4) * S),
        f"{h_:.1f} m",
        font=F("SemiBold", 58),
        fill=colr,
        anchor="ra",
    )

canvas.resize((W, H), Image.LANCZOS).save(A.out)
print(A.out, W, H, round(h_photo, 2), round(h_lidar, 2))
