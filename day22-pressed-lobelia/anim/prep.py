"""Outline pieces for the opening as smooth images, and where each starts and ends (mm on the hand outline).
Needs a Day 1 mask of the sheet photo, which is not in this repository; its output ../video/pieces/ is."""

import json
import os

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "video", "pieces")
os.makedirs(OUT, exist_ok=True)
DAY = os.path.dirname(HERE)
D1 = os.path.join(os.path.dirname(DAY), "day01-lobelia-silhouettes")
MM_A = 10 / 26.831  # mm per photo-frame pixel, from the ruler on the sheet
MM_H = 10 / 30.0  # mm per hand-outline pixel
X0, Y0 = 106.53, 1699.0  # crown of the plant in the hand outline
K, TX, TY = 0.875, 727.0, 104.0  # hand outline -> unfolded frame (template match, r = 0.988)
UP = 3


def save(mask, name):
    """Crop, enlarge and smooth a mask; returns its crop corner."""
    ys, xs = np.where(mask)
    x0, y0 = xs.min() - 4, ys.min() - 4
    m = np.zeros((ys.max() - y0 + 5, xs.max() - x0 + 5), np.float32)
    m[ys - y0, xs - x0] = 1
    b = cv2.resize(m, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    b = cv2.GaussianBlur(b, (0, 0), 1.3)
    a = np.clip((b - 0.36) / 0.28, 0, 1)
    rgba = np.zeros(a.shape + (4,), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = (a * 255).round()
    Image.fromarray(rgba).save(os.path.join(OUT, name + ".png"))
    return [int(x0), int(y0)]


def to_hand(G):
    """3x3: photo-frame pixel -> mm on the hand outline (x right of the crown, y down from it)."""
    S = np.array([[1 / K, 0, -TX / K], [0, 1 / K, -TY / K], [0, 0, 1]])
    M = np.array([[MM_H, 0, -X0 * MM_H], [0, MM_H, -Y0 * MM_H], [0, 0, 1]])
    return M @ S @ G


def ball(mask, r):
    """The root clump: what is left of the lower stem after a disk of radius r has swept off everything thin."""
    d = np.hypot(*np.mgrid[-r : r + 1, -r : r + 1]) <= r
    o = ndi.binary_opening(mask, d)
    lab, n = ndi.label(o)
    return lab == 1 + np.argmax(ndi.sum(o, lab, range(1, n + 1)))


z = np.load(os.path.join(HERE, "fold.npz"))
seg, G = z["seg"].copy(), z["G"]
root = ball(seg == 0, 6)
ry, rx = np.where(root)
yy, xx = np.mgrid[: seg.shape[0], : seg.shape[1]]
far = ndi.distance_transform_edt(~root) > 14
seg[(seg == 0) & far & (xx > rx.mean() - 5)] = -1  # one loose root thread, not in the hand outline
mv = dict(up=UP, mm_a=MM_A, mm_h=MM_H, crown=[X0, Y0], pieces={})
for k, name in ((0, "low"), (1, "high")):
    mv["pieces"][name] = dict(corner=save(seg == k, name), end=to_hand(G[k]).tolist())
im = np.array(Image.open(os.path.join(DAY, "measure", "Lobelia_Siphilitica1.png")).convert("LA"))
dark = (im[..., 0] < 128) & (im[..., 1] > 128)
lab, n = ndi.label(dark, np.ones((3, 3)))
sz = ndi.sum(dark, lab, range(1, n + 1))
hand = lab == np.argmax(sz) + 1
ys, xs = np.where(dark & ~hand)
mv["hand_corner"] = save(hand, "hand")
# fold: the middle of the seam where the two pieces touch
near = (seg == 0) & ndi.binary_dilation(seg == 1, iterations=3)
fy, fx = np.where(near)
low = fy >= np.quantile(fy, 0.85)  # the hinge end of the seam; the rest is a leaf lying over the lower stem
fy, fx = fy[low], fx[low]
mv["fold"] = [float(fx.mean()), float(fy.mean())]
F = np.array(mv["fold"])
for k, name in ((0, "low"), (1, "high")):  # a point inside each piece next to the fold, to draw the joint
    lab, n = ndi.label(seg == k, np.ones((3, 3)))
    big = lab == 1 + np.argmax(ndi.sum(seg == k, lab, range(1, n + 1)))
    py, px = np.where(big)
    q = np.hypot(px - F[0], py - F[1])
    w = q < q.min() + 9
    mv["pieces"][name]["joint"] = [float(px[w].mean()), float(py[w].mean())]
mv["root"] = [float(rx.mean()), float(ry.mean())]
low_hand = hand.copy()
low_hand[: int(Y0) - 60] = False
hy_, hx_ = np.where(ball(low_hand, 7))
mv["root_to"] = [float((hx_.mean() - X0) * MM_H), float((hy_.mean() - Y0) * MM_H)]
print("root clump", mv["root"], "->", mv["root_to"], "mm")
print("fold at", mv["fold"], "from", len(fx), "seam pixels")
# the loose leaf: where it lies on the sheet, and the turn and shift that lay it on the hand outline
A = np.array(Image.open(f"{D1}/cutout/masks/A/siphilitica.png").convert("L")) > 127
leaf = np.zeros_like(A)
leaf[1165:1305, 145:232] = A[1165:1305, 145:232]
mv["pieces"]["leaf"] = dict(corner=save(leaf, "leaf"))
r = 3.0  # px per mm for the fit
hy, hx = np.where(hand)
X, Zz = (hx - X0) * MM_H, (Y0 - hy) * MM_H
w = (Zz > 176) & (Zz < 232) & (X < 3.0)
T = np.zeros((300, 300), np.float32)
T[(Y0 - hy[w] * 1.0 - 0).astype(int) * 0 + ((232 - Zz[w]) * r).astype(int), ((X[w] + 60) * r).astype(int)] = 1
ly, lx = np.where(leaf)
c = np.array([lx.mean(), ly.mean()])
best = None
for deg in range(0, 360, 3):
    a = np.deg2rad(deg)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) * MM_A * r
    M = np.hstack([R, (np.array([150, 150]) - R @ c)[:, None]])
    q = cv2.warpAffine(leaf.astype(np.float32), M, (300, 300))
    ff = np.fft.ifft2(np.fft.fft2(T) * np.conj(np.fft.fft2(q))).real
    j = np.unravel_index(np.argmax(ff), ff.shape)
    inter = ff[j]
    iou = inter / (T.sum() + q.sum() - inter)
    if best is None or iou > best[0]:
        dy, dx = [(v + 150) % 300 - 150 for v in j]
        best = (float(iou), deg, float((150 + dx) / r - 60), float(232 - (150 + dy) / r))
print("loose leaf: overlap %.2f at %d deg, center (%.1f, %.1f) mm" % best)
mv["pieces"]["leaf"].update(center=c.tolist(), turn=best[1], to=[best[2], -best[3]])
mv["sheet"] = [[68, 185], [840, 197], [826, 1321], [57, 1316]]
json.dump(mv, open(os.path.join(OUT, "moves.json"), "w"), indent=1)
