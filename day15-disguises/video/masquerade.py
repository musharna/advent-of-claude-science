"""Animation: masquerading animals named as the object they imitate by CLIP ViT-L/14 and BioCLIP 2, and a fix.
Beats: a twig that walks; four fooled animals (label tag says the object, outline reveals the animal, tag flips after
the fix); four not fooled; summary; photo credits. Inputs pick/*.jpg, pick/*_seg.npz, pick/picks*.csv.
Output masquerade.mp4 (silent, 1080x1350, 30 fps). Usage: ~/advent-work/.venv-video/bin/python masquerade.py [t ...] (stills)"""

import csv
import math
import multiprocessing as mp
import os
import signal
import subprocess
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(3600)

import numpy as np
import skia
from PIL import Image, ImageOps
from scipy import ndimage

os.chdir(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1350, 30
FONTS = "/home/mjarnold/advent-work/day08-id/fonts/"
PAPER, INK, DIM, RULE = (243, 238, 228), (36, 31, 27), (112, 102, 92), (214, 205, 190)
BARK, TAG, BAD_R, OK_G = (110, 82, 58), (250, 244, 226), (196, 58, 46), (40, 140, 90)
SERIF_I = skia.Typeface.MakeFromFile(FONTS + "Fraunces-Italic-Title.ttf")
SANS = skia.Typeface.MakeFromFile(FONTS + "Inter-Regular.ttf")
SANS_SB = skia.Typeface.MakeFromFile(FONTS + "Inter-SemiBold.ttf")
SANS_B = skia.Typeface.MakeFromFile(FONTS + "Inter-Display-Bold.ttf")

# (system, object word, truth word, heading, plural, CLIP before/after/relatives, BioCLIP 2 before/after/relatives,
#  BioCLIP 2 drop testable). Rates: fixed/v4_<model>.txt (zero-shot -> 5-fold CV), relatives: panel3/screen.csv;
#  BioCLIP 2 inchworm and spider fail the v4 ratio bar (CI upper 1.00): too few calls to tell.
PLATES = [
    (
        "twig_stick",
        "a twig",
        "an insect",
        "A stick insect",
        "Stick insects",
        (76, 2, 4),
        (89, 4, 0),
        True,
    ),
    (
        "twig_inchworm",
        "a twig",
        "a caterpillar",
        "An inchworm",
        "Inchworms",
        (32, 2, 4),
        (9, 2, 0),
        False,
    ),
    (
        "leaf_mantis",
        "a dead leaf",
        "a praying mantis",
        "A dead-leaf mantis",
        "Dead-leaf mantises",
        (38, 7, 3),
        (67, 0, 0),
        True,
    ),
    (
        "dropping_spider",
        "bird droppings",
        "a spider",
        "A bird-dropping spider",
        "Bird-dropping spiders",
        (35, 3, 0),
        (10, 2, 0),
        False,
    ),
]
NOT_FOOLED = [
    ("leaf_fish", "a fish", "leaf-like young fish"),
    ("leaf_katydid", "a katydid", "leaf katydid"),
    ("thorn_treehopper", "a treehopper", "thorn treehopper"),
    ("dropping_moth", "a moth", "bird-dropping moth"),
]
PICK = {r["system"]: r for r in csv.DictReader(open("pick/picks.csv"))}
PICK_NF = {r["system"]: r for r in csv.DictReader(open("pick/picks_notfooled.csv"))}

T_PLATE0, DUR, T_NF, T_SUM, T_CRED, T_STOP = 9.0, 7.5, 39.0, 45.0, 55.0, 60.0
PX, PY, PW, PH = 60, 214, 960, 720  # photo plate


def E(t, a, b):
    u = min(max((t - a) / (b - a), 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def C(rgb, a=1.0):
    return skia.Color4f(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, max(0.0, min(1.0, a)))


def font(tf, size):
    f = skia.Font(tf, size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def text(c, s, x, y, size, tf, col, a, align="left"):
    if a <= 0.003:
        return 0
    f = font(tf, size)
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    c.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color4f=C(col, a)))
    return w


def sk(a):
    a = np.ascontiguousarray(a.astype(np.uint8))
    return skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)


def load_plate(system):
    """Photo cropped to the plate's 4:3 around the animal; SAM 3 mask union; dimmed background; outline ring + angles."""
    im = ImageOps.autocontrast(
        Image.open(f"pick/{system}.jpg").convert("RGB"), cutoff=0.5
    )
    z = np.load(f"pick/{system}_seg.npz")
    if not len(z["masks"]):
        raise SystemExit(f"{system}: no mask in pick/{system}_seg.npz")
    m = z["masks"].any(0)
    w0, h0 = im.size
    s = min(w0 / PW, h0 / PH)
    cw, ch = PW * s, PH * s
    ys, xs = np.nonzero(m)
    cx, cy = xs.mean(), ys.mean()
    l, t = min(max(cx - cw / 2, 0), w0 - cw), min(max(cy - ch / 2, 0), h0 - ch)
    box = (int(l), int(t), int(l + cw), int(t + ch))
    a = np.asarray(im.crop(box).resize((PW, PH), Image.LANCZOS)).astype(np.float32)
    mk = (
        np.asarray(
            Image.fromarray(m.astype(np.uint8) * 255)
            .crop(box)
            .resize((PW, PH), Image.BILINEAR)
        )
        > 127
    )
    soft = ndimage.gaussian_filter(mk.astype(np.float32), 1.2)
    gray = a.mean(2, keepdims=True) * 0.42 + np.array(PAPER, np.float32) * 0.18
    dim = np.dstack([gray, (1 - soft) * 255])
    ring = ndimage.binary_dilation(mk, iterations=5) & ~ndimage.binary_dilation(
        mk, iterations=1
    )
    yy, xx = np.nonzero(mk)
    ang = (
        np.arctan2(
            *np.mgrid[0:PH, 0:PW] - np.array([yy.mean(), xx.mean()])[:, None, None]
        )
        + np.pi
    ) / (2 * np.pi)
    return dict(
        img=sk(np.dstack([a, np.full((PH, PW), 255.0)])),
        dim=sk(dim),
        ring=ring,
        ang=ang,
    )


def load_thumb(path, px=440):
    im = ImageOps.fit(
        ImageOps.autocontrast(Image.open(path).convert("RGB"), cutoff=0.5),
        (px, px),
        Image.LANCZOS,
    )
    return sk(np.dstack([np.asarray(im), np.full((px, px), 255)]))


PL = {p[0]: load_plate(p[0]) for p in PLATES}
NF = {s: load_thumb(PICK_NF[s]["file"]) for s, _, _ in NOT_FOOLED}


def tag(c, x, y, line1, line2, col, a, flip=1.0, rot=-4.0, scale=1.0):
    """Specimen label on a string: cream card, punched hole, two lines of text. flip in [-1, 1] squashes x."""
    if a <= 0.003:
        return
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(max(abs(flip), 0.02) * scale, scale)
    w, h = 400, 118
    sh = skia.Paint(
        AntiAlias=True,
        Color4f=C((0, 0, 0), 0.22 * a),
        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7),
    )
    path = skia.Path()
    path.moveTo(-w / 2 + 26, -h / 2)
    path.lineTo(w / 2, -h / 2)
    path.lineTo(w / 2, h / 2)
    path.lineTo(-w / 2 + 26, h / 2)
    path.lineTo(-w / 2, 0)
    path.close()
    c.save()
    c.translate(4, 6)
    c.drawPath(path, sh)
    c.restore()
    c.drawPath(path, skia.Paint(AntiAlias=True, Color4f=C(TAG, a)))
    c.drawPath(
        path,
        skia.Paint(
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=2,
            Color4f=C(RULE, a),
        ),
    )
    c.drawCircle(-w / 2 + 30, 0, 9, skia.Paint(AntiAlias=True, Color4f=C(DIM, a)))
    c.drawCircle(-w / 2 + 30, 0, 5, skia.Paint(AntiAlias=True, Color4f=C(TAG, a)))
    if flip > 0:
        text(c, line1, -w / 2 + 56, -12, 28, SANS_SB, DIM, a)
        text(c, line2, -w / 2 + 56, 34, 40, SERIF_I, col, a)
    c.restore()


def twig_path(x0, y0, L, wob=0.0):
    p = skia.Path()
    p.moveTo(x0, y0)
    for k in range(1, 9):
        p.lineTo(x0 + L * k / 8, y0 + math.sin(k * 1.7 + wob) * 3)
    return p


def stroke(col, a, w):
    return skia.Paint(
        AntiAlias=True,
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=w,
        Color4f=C(col, a),
        StrokeCap=skia.Paint.kRound_Cap,
        StrokeJoin=skia.Paint.kRound_Join,
    )


def title(c, t):
    a = E(t, 0.0, 0.6) * (1 - E(t, T_PLATE0 - 0.7, T_PLATE0 - 0.1))
    text(
        c,
        "Four twigs.",
        W / 2,
        200,
        58,
        SERIF_I,
        INK,
        a * (1 - E(t, 4.4, 4.8)),
        "center",
    )
    text(
        c,
        "Which one is not a twig?",
        W / 2,
        272,
        58,
        SERIF_I,
        INK,
        a * (1 - E(t, 4.4, 4.8)),
        "center",
    )
    text(
        c,
        "AI often names the disguise,",
        W / 2,
        200,
        58,
        SERIF_I,
        INK,
        a * E(t, 4.7, 5.3),
        "center",
    )
    text(
        c, "not the animal", W / 2, 272, 58, SERIF_I, INK, a * E(t, 4.7, 5.3), "center"
    )
    for i, y in enumerate([480, 600, 720, 840]):
        x0, L = 230 + (i % 2) * 40, 560
        live = i == 2
        g = E(t, 3.0, 4.0) if live else 0.0
        walk = max(0.0, t - 4.0) ** 2 * 140 if live else 0.0
        c.save()
        c.translate(walk, 0)
        ph = (t - 4.0) * 9 if live else 0.0
        if live and g > 0:
            # top view: front legs reach forward, hind legs back; femur out, tibia bent toward the ground
            for k, (fx, fwd) in enumerate(((0.62, 1.0), (0.5, 0.15), (0.38, -1.0))):
                for sgn in (-1, 1):
                    sw = (
                        math.sin(ph + k * math.pi + (sgn > 0) * math.pi)
                        * 14
                        * (t > 4.0)
                    )
                    bx = x0 + L * fx
                    kx, ky = bx + (fwd * 26 + sw * 0.5) * g, y + sgn * 34 * g
                    fx2, fy2 = kx + (fwd * 46 + sw) * g, ky + sgn * 22 * g
                    pth = skia.Path()
                    pth.moveTo(bx, y)
                    pth.lineTo(kx, ky)
                    pth.lineTo(fx2, fy2)
                    c.drawPath(pth, stroke(BARK, a, 3.5))
            for sgn in (-1, 1):
                pth = skia.Path()
                pth.moveTo(x0 + L, y)
                pth.quadTo(
                    x0 + L + 60 * g,
                    y + sgn * 30 * g,
                    x0 + L + 130 * g,
                    y + sgn * 52 * g,
                )
                c.drawPath(pth, stroke(BARK, a, 2.5))
        c.drawPath(twig_path(x0, y, L, i), stroke(BARK, a, 9))
        for fx, sgn in (
            (0.3, -1),
            (0.62, 1),
            (0.8, -1),
        ):  # side branches; on the live twig they fold away
            bx = x0 + L * fx
            pth = skia.Path()
            pth.moveTo(bx, y)
            pth.lineTo(bx + 50, y + sgn * 40)
            c.drawPath(pth, stroke(BARK, a * (1 - g), 5))
        c.restore()
    sub = a * E(t, 5.3, 5.9)
    text(
        c,
        "Two image models, CLIP and BioCLIP 2,",
        W / 2,
        1060,
        34,
        SANS,
        DIM,
        sub,
        "center",
    )
    text(
        c,
        "on iNaturalist photos, and a fix that teaches",
        W / 2,
        1110,
        34,
        SANS,
        DIM,
        sub,
        "center",
    )
    text(c, "them the difference", W / 2, 1160, 34, SANS, DIM, sub, "center")


def plate(c, t, i):
    s, obj, truth, head, plural, cl, bc, bc_ok = PLATES[i]
    u = t - (T_PLATE0 + i * DUR)
    if u < 0 or u > DUR:
        return
    a = E(u, 0.0, 0.5) * (1 - E(u, DUR - 0.4, DUR))
    P = PL[s]
    text(c, f"{i + 1} of 4", PX, 112, 30, SANS_SB, DIM, a)
    text(c, "What is this?", PX, 172, 48, SERIF_I, INK, a * (1 - E(u, 2.6, 3.0)))
    text(c, head, PX, 172, 48, SERIF_I, INK, a * E(u, 2.9, 3.4))
    text(
        c,
        PICK[s]["species"],
        PX + PW,
        172,
        30,
        SERIF_I,
        DIM,
        a * E(u, 2.9, 3.4),
        "right",
    )
    c.drawImage(
        P["img"],
        PX,
        PY,
        skia.SamplingOptions(),
        skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a)),
    )
    r = E(u, 2.4, 3.2)
    if r > 0:
        c.drawImage(
            P["dim"],
            PX,
            PY,
            skia.SamplingOptions(),
            skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a * r)),
        )
        ring = P["ring"] & (P["ang"] <= E(u, 2.4, 3.6) * 1.02)
        rgba = np.zeros((PH, PW, 4), np.uint8)
        rgba[ring] = (*TAG, 255)
        c.drawImage(
            sk(rgba),
            PX,
            PY,
            skia.SamplingOptions(),
            skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a)),
        )
    c.drawRect(skia.Rect.MakeXYWH(PX, PY, PW, PH), stroke(INK, a * 0.35, 1.5))
    # the label: CLIP's call on this photo, flipping to its call after the fix (photo held out of the fix's training)
    f = 1.0 if u < 4.2 else math.cos(math.pi * E(u, 4.2, 4.8))
    drop = (1 - E(u, 0.6, 1.2)) * -60
    tx, ty = PX + 250, PY + PH - 40 + drop
    ta = a * E(u, 0.6, 1.0)
    pin = (tx - 175, PY + PH - 120)
    c.drawLine(pin[0], pin[1], tx - 168, ty - 2, stroke(DIM, ta, 2))
    c.drawCircle(
        pin[0],
        pin[1],
        7,
        skia.Paint(AntiAlias=True, Color4f=C(BAD_R if f > 0 else OK_G, ta)),
    )
    if f > 0:
        tag(c, tx, ty, "CLIP says", f"\u201c{obj}\u201d", BAD_R, ta, f)
    else:
        tag(c, tx, ty, "CLIP, after the fix", f"\u201c{truth}\u201d", OK_G, ta, -f)
    # numbers: share of photos of this kind of animal called the object word, before -> after the fix
    sa = a * E(u, 1.2, 1.8)
    fa = a * E(u, 4.6, 5.2)
    word = obj.removeprefix("a ")
    y = PY + PH + 72
    text(c, f"{plural} called \u201c{word}\u201d", PX, y, 34, SANS_SB, INK, sa)
    for k, (name, (b, af, _), ok) in enumerate(
        (("CLIP", cl, True), ("BioCLIP 2", bc, bc_ok))
    ):
        yy = y + 58 + k * 54
        text(c, name, PX, yy, 34, SANS, DIM, sa)
        text(c, f"{b}%", PX + 330, yy, 40, SANS_B, BAD_R, sa, "right")
        text(c, "\u2192", PX + 385, yy, 36, SANS, DIM, fa, "center")
        text(c, f"{af}%", PX + 520, yy, 40, SANS_B, OK_G if ok else DIM, fa, "right")
        if not ok:
            text(c, "too few to tell", PX + 545, yy, 28, SANS, DIM, fa)
    text(
        c,
        f"Related species without the disguise: CLIP: {cl[2]}%, BioCLIP 2: {bc[2]}%",
        PX,
        y + 58 + 2 * 54 + 4,
        28,
        SANS,
        DIM,
        sa,
    )
    text(
        c,
        "After the fix: new photos of the same species",
        PX,
        y + 58 + 3 * 54 + 4,
        28,
        SANS,
        DIM,
        fa,
    )


def not_fooled(c, t):
    a = E(t, T_NF, T_NF + 0.5) * (1 - E(t, T_SUM - 0.4, T_SUM))
    if a <= 0:
        return
    text(c, "Not every disguise works on AI", W / 2, 150, 50, SERIF_I, INK, a, "center")
    text(
        c,
        "Both models named these four correctly",
        W / 2,
        206,
        32,
        SANS,
        DIM,
        a,
        "center",
    )
    for k, (s, truth, common) in enumerate(NOT_FOOLED):
        x, y = 80 + (k % 2) * 480, 236 + (k // 2) * 540
        ka = a * E(t, T_NF + 0.3 + 0.3 * k, T_NF + 0.8 + 0.3 * k)
        c.drawImage(
            NF[s],
            x,
            y,
            skia.SamplingOptions(),
            skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), ka)),
        )
        text(c, common, x, y + 478, 30, SERIF_I, INK, ka)
        text(c, f"\u201c{truth}\u201d \u2713", x, y + 516, 30, SANS_SB, OK_G, ka)


SUM = [
    ("4 of 11 disguises fooled both models", SERIF_I, 46, INK),
    ("far more often than undisguised relatives.", SERIF_I, 46, INK),
    ("", None, 0, None),
    ("The fix: a small add-on to each model,", SANS, 34, INK),
    ("trained on photos of these animals.", SANS, 34, INK),
    ("It works on new photos of the same species.", SANS, 34, INK),
    ("Rare-species accuracy (2,662 photos): unchanged.", SANS, 34, INK),
    ("Disguises left out of its training mostly still fool it.", SANS, 34, INK),
    ("", None, 0, None),
    ("Birds fall for the same twigs (Skelhorn et al. 2010, Science).", SANS, 28, DIM),
]


def summary(c, t):
    a = E(t, T_SUM, T_SUM + 0.5) * (1 - E(t, T_CRED - 0.4, T_CRED))
    y = 330
    for k, (s, tf, sz, col) in enumerate(SUM):
        if tf:
            text(
                c,
                s,
                W / 2,
                y,
                sz,
                tf,
                col,
                a * E(t, T_SUM + 0.45 * k, T_SUM + 0.45 * k + 0.5),
                "center",
            )
        y += 70 if sz >= 40 else (58 if sz else 44)


def credits(c, t):
    a = E(t, T_CRED, T_CRED + 0.5)
    if a <= 0:
        return
    text(c, "Photos (iNaturalist)", W / 2, 360, 34, SERIF_I, INK, a, "center")
    y = 430
    for r in list(PICK.values()) + list(PICK_NF.values()):
        cr = r["credit"].replace("(c) ", "© ").replace(", some rights reserved", "")
        cr = "CC0" if r["license"] == "cc0" else cr
        text(c, f"{r['species']} — {cr}", W / 2, y, 27, SANS, DIM, a, "center")
        y += 46
    text(c, "Advent of Claude Science", W / 2, y + 60, 26, SANS_SB, DIM, a, "center")


def frame(c, t):
    c.clear(C(PAPER))
    title(c, t)
    for i in range(4):
        plate(c, t, i)
    not_fooled(c, t)
    summary(c, t)
    credits(c, t)


def render(t):
    arr = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(arr)
    with surf as c:
        frame(c, t)
    return arr[..., :3].copy()


def job(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for s in map(float, sys.argv[1:]):
            Image.fromarray(render(s)).save(f"still_{s:04.1f}.png")
        sys.exit(0)
    n = int(T_STOP * FPS)
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "masquerade.mp4",
        ],
        stdin=subprocess.PIPE,
    )
    with mp.Pool(5) as pool:
        for k, b in enumerate(pool.imap(job, range(n), chunksize=4)):
            ff.stdin.write(b)
    ff.stdin.close()
    ff.wait()
    print("wrote masquerade.mp4", n, "frames", n / FPS, "s")
