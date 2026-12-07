"""Oblique render of a LiDAR scene (figures/scene_<tag>.npz, tag = <site>_<name>) with the scored trees inside it:
black stick = LiDAR height, orange stick = height read from one phone photo (results/per_tree.csv).
Output: figures/scene_<tag>.png. usage: render_scene.py TAG [AZIMUTH_DEG]
render() is reused by scene_frames.py."""

import math
import sys

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from scipy.interpolate import NearestNDInterpolator
from scipy.spatial import cKDTree

S, WD, HT = 2, 1800, 1200  # supersampling factor, output size
INK, ORANGE = (40, 40, 40), (201, 102, 43)
VEG_H = np.array([0, 4, 12, 30], float)
VEG_C = (
    np.array([(196, 205, 168), (128, 160, 104), (63, 111, 74), (27, 64, 48)], float)
    / 255
)


def load(tag):
    site = tag.split("_")[0]
    d = np.load(f"figures/scene_{tag}.npz")
    x, y, z, c = d["x"], d["y"], d["z"], d["cls"]
    g = c == 2
    # ground = median class-2 z per 2 m cell, nearest cell elsewhere
    cells = pd.DataFrame(dict(i=np.floor(x[g] / 2), j=np.floor(y[g] / 2), z=z[g]))
    cells = cells.groupby(["i", "j"]).z.median().reset_index()
    ground = NearestNDInterpolator(
        np.c_[cells.i * 2 + 1, cells.j * 2 + 1], cells.z.values
    )
    hag = z - ground(x, y)
    keep = (hag > -1) & (hag < 50)  # drops stray noise points
    # wires and other thin unclassified returns: few neighbors within 1.5 m
    nb = cKDTree(np.c_[x, y, z]).query_ball_point(np.c_[x, y, z], 1.5, return_length=True)
    keep &= (c == 2) | (hag < 1.5) | (nb >= 5)
    pts = dict(x=x[keep], y=y[keep], z=z[keep], c=c[keep], hag=hag[keep])
    pts["cam"] = 190.0 * np.abs(x).max() / 70  # same framing for any box size
    t = pd.read_csv("results/per_tree.csv")
    t = t[(t.site == site) & t["pool"]].copy()
    k = math.cos(math.radians(float(d["lat"])))
    t["ex"] = (t.lon - float(d["lon"])) * 111320 * k
    t["ny"] = (t.lat - float(d["lat"])) * 110540
    half = np.abs(pts["x"]).max() - 5
    t = t[(t.ex.abs() < half) & (t.ny.abs() < half)].copy()
    t["g0"] = ground(t.ex.values, t.ny.values)
    return pts, t


def project(px, py, pz, az, cam_d, elev=math.radians(24)):
    """Perspective view from above, on the -y side after rotating the scene by az."""
    xr = px * math.cos(az) - py * math.sin(az)
    yr = px * math.sin(az) + py * math.cos(az)
    depth = cam_d + yr * math.cos(elev) - pz * math.sin(elev)
    up = pz * math.cos(elev) + yr * math.sin(elev)
    f = 1.85 * WD * S / 2
    return WD * S / 2 + f * xr / depth, HT * S * 0.53 - f * up / depth, depth


def render(pts, t, az_deg, grow_black=1.0, grow_orange=1.0):
    az = math.radians(az_deg)
    cam = pts["cam"]
    u, v, dep = project(pts["x"], pts["y"], pts["z"], az, cam)
    o = np.argsort(-dep)  # far to near
    u, v, dep, hag, c = u[o], v[o], dep[o], pts["hag"][o], pts["c"][o]
    col = np.stack([np.interp(hag, VEG_H, VEG_C[:, i]) for i in range(3)], 1)
    col[c == 2] = np.array([214, 208, 196]) / 255
    shade = 1.08 - (dep - dep.min()) / (dep.max() - dep.min()) * 0.25
    col = np.clip(col * shade[:, None], 0, 1)
    img = np.empty((HT * S, WD * S, 3), np.float32)
    img[:] = np.array([251, 250, 247]) / 255
    r = np.clip((3.2 * S * 260 * 70 / np.abs(pts["x"]).max() / dep).astype(int), 1, 6 * S)
    for rad in np.unique(r):  # small (far) splats first
        m = r == rad
        for du in range(-rad // 2, rad // 2 + 1):
            for dv in range(-rad // 2, rad // 2 + 1):
                uu, vv = (u[m] + du).astype(int), (v[m] + dv).astype(int)
                ok = (uu >= 0) & (uu < WD * S) & (vv >= 0) & (vv < HT * S)
                img[vv[ok], uu[ok]] = col[m][ok]
    im = Image.fromarray((img * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for ex, ny, g0, lh, ph in t[["ex", "ny", "g0", "lidar_h", "h_photo"]].values:
        # a short gray bar joins each tree's pair of sticks at the ground
        ends = [project(ex + o * math.cos(az), ny - o * math.sin(az), g0, az, cam)[:2] for o in (-1.6, 1.6)]
        dr.line(ends, fill=(120, 120, 114), width=6 * S)
        for off, h, colr in (
            (-1.3, lh * grow_black, INK),
            (1.3, ph * grow_orange, ORANGE),
        ):
            if h <= 0:
                continue
            sx, sy = ex + off * math.cos(az), ny - off * math.sin(az)
            a = project(sx, sy, g0, az, cam)[:2]
            b = project(sx, sy, g0 + h, az, cam)[:2]
            dr.line([a, b], fill=colr, width=9 * S)
            dr.ellipse(
                [b[0] - 11 * S, b[1] - 11 * S, b[0] + 11 * S, b[1] + 11 * S], fill=colr
            )
    return im.resize((WD, HT), Image.LANCZOS)


if __name__ == "__main__":
    tag = sys.argv[1]
    pts, t = load(tag)
    render(pts, t, float(sys.argv[2]) if len(sys.argv) > 2 else 30).save(
        f"figures/scene_{tag}.png"
    )
    print(tag, "trees drawn", len(t))
