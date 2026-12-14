"""Social video for the Phalaenopsis label check: a labeled 'aphrodite' gets a chloroplast test, the
mother turns out to be pulcherrima, then 355 samples are checked and 16 flip.
In: two iNaturalist photos (CC BY / CC0, license checked on download). Out: phal.mp4, phal.png, credits_phal.txt.
Helpers imported by video.py (fonts, colors, easing, photo loading); run alone it renders an earlier cut."""

import json
import math
import os
import random
import subprocess
import sys
import time
import urllib.request

import skia

W, H, FPS, T_END = 1080, 1350, 30, 26.0
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Lato-{}.ttf")
TF = {
    k: skia.Typeface.MakeFromFile(FONT.format(k))
    for k in ("Black", "Bold", "Regular", "Italic", "BoldItalic", "BlackItalic")
}
BG, INK, CREAM, PINK, WHITE = 0xFF1A1230, 0xFFFFFFFF, 0xFFF6EBD9, 0xFFE8559A, 0xFFF4F1FA
LABEL = (28889204, "aphrodite")  # (photo id, species) from cands.json
MOM = (762337591, "pulcherrima")


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def back(t):
    t = min(max(t, 0.0), 1.0)
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


def seg(t, a, b):
    return ease((t - a) / (b - a))


def paint(color, alpha=1.0, **kw):
    p = skia.Paint(AntiAlias=True, Color=color, **kw)
    p.setAlphaf(p.getAlphaf() * alpha)
    return p


def text(c, s, x, y, size, face="Regular", color=INK, align="left", alpha=1.0):
    font = skia.Font(TF[face], size)
    w = font.measureText(s)
    x = x - w / 2 if align == "center" else x - w if align == "right" else x
    c.drawString(s, x, y, font, paint(color, alpha))
    return w


def runs(c, parts, x, y, size, color=INK, align="center", alpha=1.0):
    """One line of mixed faces: parts = [(text, face), ...]."""
    fonts = [skia.Font(TF[f], size) for _, f in parts]
    w = sum(f.measureText(s) for (s, _), f in zip(parts, fonts))
    x = x - w / 2 if align == "center" else x
    for (s, _), f in zip(parts, fonts):
        c.drawString(s, x, y, f, paint(color, alpha))
        x += f.measureText(s)


def photo(pid):
    """Local copy of a candidate photo; license re-checked live against iNaturalist."""
    rec = next(
        r
        for v in json.load(open("cands.json")).values()
        for r in v
        if r["photo"] == pid
    )
    meta = f"photos/{pid}.json"
    if not os.path.exists(meta):
        os.makedirs("photos", exist_ok=True)
        ua = {"User-Agent": "orchid-label-check/1.0"}
        o = json.load(
            urllib.request.urlopen(
                urllib.request.Request(
                    f"https://api.inaturalist.org/v1/observations/{rec['obs']}",
                    headers=ua,
                ),
                timeout=60,
            )
        )
        ph = next(p for p in o["results"][0]["photos"] if p["id"] == pid)
        assert ph["license_code"] in ("cc-by", "cc0"), ph["license_code"]
        time.sleep(1.1)
        url = ph["url"].replace("square", "large")
        open(f"photos/{pid}.jpg", "wb").write(
            urllib.request.urlopen(
                urllib.request.Request(url, headers=ua), timeout=60
            ).read()
        )
        json.dump(
            dict(
                obs=rec["obs"],
                photo=pid,
                license=ph["license_code"],
                attribution=ph["attribution"],
            ),
            open(meta, "w"),
        )
        time.sleep(1.1)
    return skia.Image.open(f"photos/{pid}.jpg"), json.load(open(meta))


IM_L, CR_L = photo(LABEL[0])
IM_M, CR_M = photo(MOM[0])


def who(cr):
    return cr["attribution"].split("(c) ")[1].split(",")[0]


def card(c, im, cx, cy, w, h, alpha=1.0, rot=0.0, zoom=1.0):
    c.save()
    c.translate(cx, cy)
    c.rotate(rot)
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 28, 28)
    c.drawRRect(
        r.makeOffset(0, 14) if hasattr(r, "makeOffset") else r,
        paint(0xFF000000, 0.35 * alpha),
    )
    c.clipRRect(r, True)
    s = min(im.width() / w, im.height() / h) / zoom
    sw, sh = w * s, h * s
    src = skia.Rect.MakeXYWH((im.width() - sw) / 2, (im.height() - sh) / 2, sw, sh)
    p = paint(0xFFFFFFFF, alpha)
    c.drawImageRect(
        im, src, skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), skia.SamplingOptions(), p
    )
    c.restore()


def tag(c, x, y, ang, lines, alpha=1.0, scale=1.0, stamp=0.0):
    """Luggage tag hanging from (x, y), swinging by ang degrees; optional LABEL ≠ DNA stamp."""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(scale, scale)
    c.drawLine(0, 0, 0, 60, paint(CREAM, alpha, StrokeWidth=3, Style=skia.Paint.kStroke_Style))
    w, h = 360, 120
    path = skia.Path()
    for i, (px, py) in enumerate([(-w / 2 + 30, 60), (w / 2 - 30, 60), (w / 2, 90), (w / 2, 60 + h),
                                  (-w / 2, 60 + h), (-w / 2, 90)]):
        path.moveTo(px, py) if i == 0 else path.lineTo(px, py)
    path.close()
    c.drawPath(path, paint(CREAM, alpha))
    c.drawCircle(0, 76, 8, paint(BG, alpha))
    text(c, lines[0], 0, 122, 26, "Bold", 0xFF5A4A3A, "center", alpha)
    text(c, lines[1], 0, 158, 34, "BoldItalic", 0xFF2A1F14, "center", alpha)
    if stamp > 0:
        c.save()
        c.translate(0, 238)
        c.rotate(-8)
        k = 1.8 - 0.8 * back(stamp)
        c.scale(k, k)
        a = alpha * min(1, stamp * 3)
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-160, -34, 320, 68), 12, 12)
        c.drawRRect(rr, paint(CREAM, 0.85 * a))
        c.drawRRect(rr, paint(PINK, a, StrokeWidth=8, Style=skia.Paint.kStroke_Style))
        text(c, "LABEL ≠ DNA", 0, 16, 44, "Black", PINK, "center", a)
        c.restore()
    c.restore()


def orchid(c, x, y, r, color, alpha=1.0, spin=0.0):
    """Moth-orchid glyph: three sepals, two broad petals, a lip."""
    c.save()
    c.translate(x, y)
    c.rotate(spin)
    p = paint(color, alpha)
    for a, wd in ((-90, 0.22), (30, 0.22), (150, 0.22), (-20, 0.42), (200, 0.42)):
        c.save()
        c.rotate(a)
        c.drawOval(skia.Rect.MakeXYWH(0, -wd * r, 1.0 * r, 2 * wd * r), p)
        c.restore()
    c.drawCircle(0, 0.32 * r, 0.26 * r, paint(0xFFF2C14E, alpha))
    c.restore()


_R = random.Random(3)
DNA = "".join(_R.choice("ACGT") for _ in range(4000))
random.seed(20261213)
N, NBAD, COLS = 355, 16, 19
BAD = set(random.sample(range(N), NBAD))
ORDER = sorted(BAD, key=lambda i: random.random())
MUTED = 0xFFBFB6D6
# timeline (s)
T_SCAN, T_REVEAL, T_STATS, T_OUT, T_GRID, T_FLIP, T_END_CARD = 2.6, 5.8, 7.4, 11.2, 11.75, 13.2, 20.0


def draw(t):
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.clear(BG)
    g = skia.GradientShader.MakeRadial((W / 2, 520), 700, [0x55583A8C, 0x001A1230])
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Shader=g))
    out1 = seg(t, T_OUT, T_OUT + 0.45)
    if t < T_OUT + 0.5:
        slide = seg(t, T_REVEAL, T_REVEAL + 0.9)
        cx = W / 2 - 230 * slide
        w = 640 - 220 * slide
        hh = 820 - 260 * slide
        cy = 640 - 20 * slide
        card(c, IM_L, cx, cy, w, hh, 1 - out1)
        swing = 9 * math.exp(-1.0 * t) * math.sin(5 * t)
        tx = (cx + w / 2 - 70) * (1 - slide) + cx * slide
        tag(c, tx, 250 + 50 * slide, swing - 6 * (1 - slide), ("LABEL SAYS", f"P. {LABEL[1]}"), 1 - out1,
            scale=1 - 0.2 * slide, stamp=seg(t, T_REVEAL + 1.2, T_REVEAL + 1.6))
        # hook
        a = 1 - seg(t, T_SCAN - 0.3, T_SCAN)
        text(c, "Some orchids' DNA", W / 2, 120, 62, "Black", INK, "center", a)
        text(c, "disagrees with their label", W / 2, 190, 62, "Black", PINK, "center", a)
        # scan
        if T_SCAN <= t < T_REVEAL + 0.3:
            k = (t - T_SCAN) / 1.6
            y0 = cy - hh / 2 + (k % 1) * hh
            a = seg(t, T_SCAN, T_SCAN + 0.3) * (1 - seg(t, T_REVEAL - 0.2, T_REVEAL + 0.3))
            c.drawRect(skia.Rect.MakeXYWH(cx - w / 2, y0 - 3, w, 6), paint(0xFF7DF9C8, a))
            c.drawRect(skia.Rect.MakeXYWH(cx - w / 2, y0 - 60, w, 60), skia.Paint(
                Shader=skia.GradientShader.MakeLinear([(0, y0 - 60), (0, y0)], [0x007DF9C8, 0x557DF9C8])))
            f = skia.Font(TF["Bold"], 26)
            for row in range(3):
                s = DNA[int(t * 40) + row * 37: int(t * 40) + row * 37 + 36]
                c.drawString(s, W / 2 - f.measureText(s) / 2, 1085 + row * 34, f,
                             paint(0xFF7DF9C8, a * (0.9 - 0.18 * row)))
        a = seg(t, T_SCAN, T_SCAN + 0.4) * (1 - seg(t, T_REVEAL - 0.3, T_REVEAL))
        text(c, "Chloroplast DNA comes from the mother", W / 2, 120, 48, "Bold", INK, "center", a)
        text(c, "so it shows the species of its mother line", W / 2, 185, 44, "Regular", INK, "center",
             seg(t, T_SCAN + 0.4, T_SCAN + 0.8) * (1 - seg(t, T_REVEAL - 0.3, T_REVEAL)))
        # reveal
        m = seg(t, T_REVEAL + 0.3, T_REVEAL + 1.1)
        if m > 0:
            card(c, IM_M, W / 2 + 230 + 300 * (1 - back(m)), 600, 420, 560, m * (1 - out1), rot=3 * (1 - m))
            runs(c, [("Mother line: ", "Black"), ("P. pulcherrima", "BoldItalic")], W / 2 + 230, 930, 36, PINK,
                 alpha=seg(t, T_REVEAL + 0.8, T_REVEAL + 1.2) * (1 - out1))
        runs(c, [("Its chloroplast says ", "Black"), ("pulcherrima", "BoldItalic")], W / 2, 150, 58,
             alpha=seg(t, T_REVEAL + 0.4, T_REVEAL + 0.9) * (1 - out1))
        text(c, '9 of 9 "aphrodite" samples in one study', W / 2, 1060, 42, "Bold", INK, "center",
             seg(t, T_STATS, T_STATS + 0.4) * (1 - out1))
        text(c, "4 of 4 in another", W / 2, 1120, 42, "Bold", INK, "center",
             seg(t, T_STATS + 0.6, T_STATS + 1.0) * (1 - out1))
        # credits next to the photos
        a = 1 - out1
        text(c, f"Photos: {who(CR_L)}, {who(CR_M)} (CC BY, iNaturalist)", W / 2, 1200, 24, "Regular", MUTED,
             "center", a)
        text(c, "They show the species, not the sampled plants", W / 2, 1234, 24, "Regular", MUTED, "center", a)
    if t >= T_GRID:
        cell = 46
        gx0 = (W - COLS * cell) / 2 + cell / 2
        gy0 = 290
        dim = 1 - 0.75 * seg(t, T_END_CARD - 0.6, T_END_CARD)
        for i in range(N):
            r_, q = divmod(i, COLS)
            x, y = gx0 + q * cell, gy0 + r_ * cell
            a = seg(t, T_GRID + 0.003 * i, T_GRID + 0.3 + 0.003 * i)
            col, spin, rad = WHITE, 0.0, 19
            if i in BAD:
                j = ORDER.index(i)
                k = seg(t, T_FLIP + 0.18 * j, T_FLIP + 0.35 + 0.18 * j)
                if k > 0:
                    col, spin = PINK, 360 * k
                    rad = 19 * (1 + 0.8 * math.sin(math.pi * k) + 0.3 * k)
            fade = 1 - 0.5 * seg(t, T_FLIP + 3.2, T_FLIP + 3.8) if col == WHITE else 1.0
            orchid(c, x, y, rad * a, col, a * dim * (0.85 * fade if col == WHITE else 1.0), spin)
        a = seg(t, T_GRID, T_GRID + 0.5) * dim
        text(c, "355 moth orchid samples", W / 2, 140, 62, "Black", INK, "center", a)
        text(c, "in NCBI's public DNA archive that could be checked", W / 2, 205, 36, "Regular", INK,
             "center", seg(t, T_GRID + 0.3, T_GRID + 0.8) * dim)
        k = seg(t, T_FLIP, T_FLIP + 0.18 * NBAD + 0.35)
        if k > 0:
            a = (1 - seg(t, T_END_CARD - 0.6, T_END_CARD))
            n = min(NBAD, int(k * NBAD + 1e-4))
            runs(c, [(f"{n} of 355", "Black")] + ([("  (4.5%)", "Black")] if n == NBAD else []), W / 2, 1215,
                 80, PINK, alpha=a)
            text(c, "carry another species' chloroplast", W / 2, 1265, 36, "Bold", INK, "center", a)
            text(c, "from 3 of 42 studies", W / 2, 1305, 30, "Regular", MUTED, "center",
                 seg(t, T_FLIP + 3.2, T_FLIP + 3.6) * a)
        e = seg(t, T_END_CARD, T_END_CARD + 0.5)
        if e > 0:
            runs(c, [("A hybrid with a ", "Bold"), ("pulcherrima", "BoldItalic"), (" mother line?", "Bold")],
                 W / 2, 560, 48, alpha=e)
            text(c, "A mix-up somewhere?", W / 2, 630, 48, "Bold", INK, "center",
                 seg(t, T_END_CARD + 0.8, T_END_CARD + 1.2))
            text(c, "The DNA can't say which.", W / 2, 750, 48, "Regular", INK, "center",
                 seg(t, T_END_CARD + 1.8, T_END_CARD + 2.2))
            runs(c, [("Only that its mother line isn't ", "Black"), ("aphrodite", "BlackItalic")], W / 2, 820,
                 46, PINK, alpha=seg(t, T_END_CARD + 2.6, T_END_CARD + 3.0))
    return surf.makeImageSnapshot()


if __name__ == "__main__":
    open("credits_phal.txt", "w").write(
        "Photos (iNaturalist, licenses checked via the iNaturalist API; they show the species, not the sampled"
        " plants):\n"
        f"P. aphrodite: {CR_L['attribution']} (obs {CR_L['obs']})\n"
        f"P. pulcherrima: {CR_M['attribution']} (obs {CR_M['obs']})\n")
    for ts in (0.8, 4.0, 9.0, 17.5, 25.0):
        draw(ts).save(f"phal_t{ts:04.1f}.png", skia.kPNG)
    draw(17.5).save("phal.png", skia.kPNG)
    if "--still" not in sys.argv:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt",
                               "yuv420p", "-crf", "18", "-movflags", "+faststart", "phal.mp4"],
                              stdin=subprocess.PIPE)
        for i in range(int(T_END * FPS)):
            ff.stdin.write(draw(i / FPS).toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        ff.stdin.close()
        assert ff.wait() == 0, "ffmpeg failed"
    print("ok")
