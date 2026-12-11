"""Post media for Day 10: an animation (flowers open at Linnaeus's hour, then move to how early
they are photographed) and a still (its last frame).
Inputs: fig/species_c.csv; the six photos, downloaded from iNaturalist on first run (license checked).
Outputs: media/flower_clock.mp4, media/flower_clock.png, media/credits.txt.
Run from flower-clock/: python -I media/make_media.py [--still]"""

import csv
import json
import os
import subprocess
import sys
import time
import urllib.request

import numpy as np
import skia

W, H, FPS, T_END = 1600, 900, 30, 21.0
FONT = "/usr/share/fonts/truetype/lato/Lato-{}.ttf"
TF = {
    k: skia.Typeface.MakeFromFile(FONT.format(k))
    for k in ("Black", "Bold", "Regular", "Medium")
}

# featured species: (iNaturalist observation, photo), crop center (fx, fy), crop size
# (fraction of the short side), label side in the opening row, then the photo's final
# side (-1 left, +1 right) of its data point, and the label side there
PICK = {
    "Tragopogon pratensis": ((285738391, 513610000), 0.5, 0.5, 0.8, "below", +1, "below"),
    "Cichorium intybus": ((123952397, 210044511), 0.5, 0.45, 0.85, "below", -1, "above"),
    "Taraxacum": ((51539412, 81892647), 0.5, 0.4, 0.6, "above", +1, "right"),
    "Nymphaea alba": ((103109323, 172499295), 0.5, 0.5, 0.85, "below", +1, "right"),
    "Lysimachia arvensis": ((282471079, 507486747), 0.55, 0.3, 0.55, "above", -1, "above"),
    "Spergularia rubra": ((95789066, 159061874), 0.5, 0.5, 0.85, "below", +1, "above"),
}
SKY = [  # (hour, color): night to morning
    (2.0, 0x0D1B3E),
    (4.5, 0x2B2F6B),
    (5.5, 0x8A4F7D),
    (6.3, 0xE07A5F),
    (7.2, 0xF4B267),
    (8.2, 0xF6DFA0),
    (9.5, 0xBFE0F5),
    (11.5, 0x8CC8F0),
]
H0, H1, PL, PR = 2.6, 11.0, 190, W - 60
ROW = 630  # height of the opening row, before flowers move
R, R_ROW, R_DIAL = 42, 34, 46


def X(h):
    return PL + (h - H0) / (H1 - H0) * (PR - PL)


def Y(r):  # r in hours; earlier is lower on screen
    return 745 - (r + 3.0) / 5.0 * 500


def hour_text(h):
    m = int(round((h % 1) * 60))
    return f"{int(h)}:{m:02d} am" if m else f"{int(h)} am"


def sky_at(h):
    for (h0, c0), (h1, c1) in zip(SKY, SKY[1:]):
        if h <= h1:
            t = max(0.0, (h - h0) / (h1 - h0))
            a = np.array([(c0 >> s) & 255 for s in (16, 8, 0)])
            b = np.array([(c1 >> s) & 255 for s in (16, 8, 0)])
            return tuple(int(v) for v in a + (b - a) * t)
    return tuple((SKY[-1][1] >> s) & 255 for s in (16, 8, 0))


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def back(t):
    t = min(max(t, 0.0), 1.0)
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


def text(c, s, x, y, size, face="Regular", color=0xFFFFFFFF, align="left", alpha=1.0):
    font = skia.Font(TF[face], size)
    w = font.measureText(s)
    x = x - w / 2 if align == "center" else x - w if align == "right" else x
    p = skia.Paint(AntiAlias=True, Color=color)
    p.setAlphaf(p.getAlphaf() * alpha)
    c.drawString(s, x, y, font, p)
    return w


def paint(color, alpha=1.0, **kw):
    p = skia.Paint(AntiAlias=True, Color=color, **kw)
    p.setAlphaf(p.getAlphaf() * alpha)
    return p


# data
d = list(csv.DictReader(open("fig/species_c.csv")))
for r in d:
    r["open"], r["rel"] = float(r["open"]), float(r["rel"])
opens = np.array([r["open"] for r in d])
rels = np.array([r["rel"] for r in d])
pairs = [
    (i, j) for i in range(len(d)) for j in range(i + 1, len(d)) if opens[i] != opens[j]
]
slope = float(
    np.median([(rels[j] - rels[i]) / (opens[j] - opens[i]) for i, j in pairs])
)
icpt = float(np.median(rels - slope * opens))


def photo(obs, pid):
    """Path and license record of one iNaturalist photo; fetched once, CC BY / CC0 only."""
    path, meta = f"media/photos/{pid}.jpg", f"media/photos/{pid}.json"
    if not os.path.exists(meta):
        os.makedirs("media/photos", exist_ok=True)
        ua = {"User-Agent": "flower-clock-research/1.0"}
        url = f"https://api.inaturalist.org/v1/observations/{obs}"
        o = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=60))
        ph = next(p for p in o["results"][0]["photos"] if p["id"] == pid)
        rec = dict(obs=obs, photo_id=pid, license=ph["license_code"], attribution=ph["attribution"])
        assert rec["license"] in ("cc-by", "cc0"), rec
        time.sleep(1.5)
        req = urllib.request.Request(ph["url"].replace("square", "medium"), headers=ua)
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
        json.dump(rec, open(meta, "w"))
        time.sleep(1.5)
    return path, json.load(open(meta))


feat, credits = [], []
for name, ((obs, pid), fx, fy, fz, side, sx, side2) in PICK.items():
    path, rec = photo(obs, pid)
    img = skia.Image.open(path)
    s = min(img.width(), img.height()) * fz
    src = skia.Rect.MakeXYWH(img.width() * fx - s / 2, img.height() * fy - s / 2, s, s)
    row = next(r for r in d if r["name"] == name)
    ph = row["open"] + sx * (R + 20) / (PR - PL) * (H1 - H0)  # photo just beside its dot
    feat.append(dict(row, img=img, src=src, side=side, ph=ph, pr=row["rel"], side2=side2))
    credits.append(
        f"{row['common']}: {rec['attribution']} (iNaturalist obs {rec['obs']})"
    )
dots = [r for r in d if r["name"] not in PICK]
assert len(feat) + len(dots) == len(d) == 26

# timeline (s)
DIAL0, DIAL1 = 1.4, 6.4  # clock hand goes from 2:30 to 10:42
FLY0, FLY1 = 7.4, 8.4  # photos leave the dial for the hour line
MOVE0, MOVE1 = 11.0, 13.2
DATA0 = 12.3
CX, CY, RD = W / 2, 470, 190  # dial center and photo radius
TITLES = [  # (start, end, headline, sublines)
    (0.0, 7.9, "Some flowers open at about the same hour each day.",
     ["In 1751, botanist Carl Linnaeus listed them by hour as a \u201cflower clock\u201d:",
      "plant them together, and you could tell the time by which ones are open."]),
    (8.2, 14.4, "Do they still keep time?",
     ["When are iNaturalist photos of 26 of his flowers taken,",
      "compared with photos of other flowers nearby in the same month?"]),
    (14.7, 99, "Linnaeus's 1751 flower clock, checked with nature photos",
     ["He listed the hour each flower opens, so a garden could tell the time.",
      "Flowers he listed as opening early tend to be photographed earlier than flowers around them."]),
]


def dial_pos(f):
    a = np.radians(f["open"] / 12 * 360 - 90)
    rr = RD + 95 if f["name"] == "Taraxacum" else RD  # clear of chicory, 30 min earlier
    return CX + rr * np.cos(a), CY + rr * np.sin(a)


def draw(t, final=False):
    if final:
        t = T_END
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    for x0 in range(0, W, 4):  # sky, column by column
        h = H0 + (x0 + 2 - PL) / (PR - PL) * (H1 - H0)
        c.drawRect(
            skia.Rect.MakeXYWH(x0, 0, 4, H), skia.Paint(Color=skia.Color(*sky_at(h)))
        )
    shade = [skia.Color4f(0, 0, 0, 0.5), skia.Color4f(0, 0, 0, 0)]
    top = skia.GradientShader.MakeLinear([(0, 0), (0, 230)], shade)
    c.drawRect(skia.Rect.MakeWH(W, 230), skia.Paint(Shader=top))
    c.drawRect(
        skia.Rect.MakeXYWH(0, 780, W, 120),
        skia.Paint(Color=skia.Color4f(0.03, 0.05, 0.12, 0.6)),
    )

    fly = ease((t - FLY0) / (FLY1 - FLY0))
    move = ease((t - MOVE0) / (MOVE1 - MOVE0))
    da = ease((t - DATA0) / 1.2)
    ga = ease((t - MOVE0 + 0.5) / 0.5)  # hours axis, in place before the flowers move

    # hours axis (earlier/later than nearby flowers)
    if ga > 0:
        for v in (-2, -1, 0, 1):
            dash = [10, 8] if v == 0 else [3, 9]
            p = paint(
                0xFFFFFFFF,
                (0.85 if v == 0 else 0.45) * ga,
                StrokeWidth=2,
                Style=skia.Paint.kStroke_Style,
                PathEffect=skia.DashPathEffect.Make(dash, 0),
            )
            c.drawLine(PL - 10, Y(v), PR, Y(v), p)
            lab = (
                "same as nearby"
                if v == 0
                else f"{abs(v)} h {'earlier' if v < 0 else 'later'}"
            )
            text(c, lab, PL - 18, Y(v) + 7, 20, "Bold", 0xFFFFFFFF, "right", ga)
        text(c, "First photos of the day,", 18, Y(1) - 62, 21, "Bold", alpha=ga)
        text(c, "vs. flowers nearby", 18, Y(1) - 36, 21, "Bold", alpha=ga)

    # trend line
    if da > 0:
        x1 = X(3.0) + (X(10.5) - X(3.0)) * ease((t - DATA0 - 0.2) / 1.6)
        h1 = H0 + (x1 - PL) / (PR - PL) * (H1 - H0)
        for w, col in ((7, 0x99102040), (3, 0xF0FFFFFF)):
            p = paint(col, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap)
            c.drawLine(X(3.0), Y(icpt + slope * 3.0), x1, Y(icpt + slope * h1), p)

    # the flower clock: a dial whose hand turns through the morning
    dl = ease((t - 0.2) / 0.5) * (1 - ease((t - FLY0) / 0.6))
    if dl > 0:
        c.drawCircle(CX, CY, RD + 60, paint(0x33000000, dl))
        c.drawCircle(CX, CY, RD + 60, paint(0xFFFFFFFF, 0.6 * dl, Style=skia.Paint.kStroke_Style,
                                            StrokeWidth=3))
        for h in range(1, 13):
            a = np.radians(h / 12 * 360 - 90)
            text(c, str(h), CX + 112 * np.cos(a), CY + 112 * np.sin(a) + 10, 28, "Bold",
                 0xFFFFFFFF, "center", 0.8 * dl)
        hh = 2.5 + (10.7 - 2.5) * min(max((t - DIAL0) / (DIAL1 - DIAL0), 0), 1)
        a = np.radians(hh / 12 * 360 - 90)
        c.drawLine(CX, CY, CX + 150 * np.cos(a), CY + 150 * np.sin(a),
                   paint(0xFFFFFFFF, dl, StrokeWidth=7, StrokeCap=skia.Paint.kRound_Cap))
        c.drawCircle(CX, CY, 10, paint(0xFFFFFFFF, dl))

    # all 26 species as dots; featured ones get a leader to their photo
    for r in d:
        x, y = X(r["open"]), Y(r["rel"])
        if r["name"] in PICK:
            f = next(f for f in feat if f["name"] == r["name"])
            c.drawLine(
                x,
                y,
                X(f["ph"]),
                Y(f["pr"]),
                paint(0xFFFFFFFF, 0.9 * da, StrokeWidth=2.5),
            )
        c.drawCircle(x, y, 9, paint(0xFFFFFFFF, da))
        c.drawCircle(
            x,
            y,
            9,
            paint(0xFF1D2B4F, da, Style=skia.Paint.kStroke_Style, StrokeWidth=3),
        )

    # featured flowers: pop at their opening hour, then move beside their data point
    f1, f2 = skia.Font(TF["Bold"], 21), skia.Font(TF["Regular"], 17)

    def label_at(side, wv):  # top-left of a label box relative to the photo center
        return {
            "below": (-wv / 2, r + 9),
            "above": (-wv / 2, -r - 57),
            "right": (r + 12, -24),
            "left": (-r - 12 - wv, -24),
        }[side]

    for i, f in enumerate(feat):
        tp = DIAL0 + (f["open"] - 2.5) / (10.7 - 2.5) * (DIAL1 - DIAL0)
        t_row = FLY0 + 0.35 + 0.15 * i
        if t < FLY0 + 0.35:  # on the dial, shrinking away at FLY0
            x, y = dial_pos(f)
            r = R_DIAL * back((t - tp) / 0.45) * (1 - ease((t - FLY0) / 0.35))
        else:  # on the hour line, then beside its data point
            x = X(f["open"]) + (X(f["ph"]) - X(f["open"])) * move
            y = ROW + (Y(f["pr"]) - ROW) * move
            r = (R_ROW + (R - R_ROW) * move) * back((t - t_row) / 0.4)
        if r <= 1:
            continue
        c.drawCircle(x, y + 3, r + 5, paint(0x55000000))
        c.drawCircle(x, y, r + 4, paint(0xFFFFFFFF))
        c.save()
        c.clipPath(skia.Path().addCircle(x, y, r), doAntiAlias=True)
        sampling = skia.SamplingOptions(
            skia.FilterMode.kLinear, skia.MipmapMode.kLinear
        )
        c.drawImageRect(
            f["img"], f["src"], skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), sampling
        )
        c.restore()
        la = ease((t - t_row - 0.25) / 0.35)
        sub = "opens " + hour_text(f["open"])
        wv = max(f1.measureText(f["common"]), f2.measureText(sub)) + 20
        (ax, ay), (bx, by) = label_at(f["side"], wv), label_at(f["side2"], wv)
        lx, ly = x + ax + (bx - ax) * move, y + ay + (by - ay) * move
        box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(lx, ly, wv, 48), 10, 10)
        c.drawRRect(box, paint(0xEAFFFFFF, 0.92 * la))
        text(c, f["common"], lx + wv / 2, ly + 21, 21, "Bold", 0xFF15203A, "center", la)
        text(c, sub, lx + wv / 2, ly + 41, 17, "Medium", 0xFF3A4660, "center", la)

    if da > 0:
        c.drawCircle(PR - 330, 760, 8, paint(0xFFFFFFFF, da))
        c.drawCircle(
            PR - 330,
            760,
            8,
            paint(0xFF1D2B4F, da, Style=skia.Paint.kStroke_Style, StrokeWidth=3),
        )
        text(
            c,
            "= one species (26 in all)",
            PR - 315,
            766,
            18,
            "Medium",
            0xFF15203A,
            alpha=da,
        )

    # hour axis and footer
    for h in range(3, 12):
        c.drawLine(X(h), 780, X(h), 790, paint(0xCCFFFFFF, fly, StrokeWidth=2))
        if h % 2 == 1:
            text(c, f"{h} am", X(h), 814, 24, "Bold", 0xFFFFFFFF, "center", fly)
    text(
        c,
        "hour Linnaeus listed the flower opening (Uppsala, 1751)",
        X(7),
        840,
        20,
        "Medium",
        0xEEFFFFFF,
        "center",
        fly,
    )
    text(
        c,
        "26 species · 4,717 iNaturalist photos · a clear but loose match "
        "(rank correlation 0.68, 95% CI 0.33–0.85; pre-registered)",
        24,
        869,
        24,
        "Medium",
        0xDDFFFFFF,
    )
    text(
        c,
        "Photos: iNaturalist users, CC BY (credits in reply) · Analysis: Claude for Jaret Arnold",
        24,
        893,
        16,
        "Regular",
        0xBBFFFFFF,
    )

    # headline: one title at a time, no overlap
    for t0, t1, head, sub in TITLES:
        a = ease((t - t0) / 0.4) * (1 - ease((t - t1 + 0.3) / 0.3))
        if a > 0:
            size = 50
            while skia.Font(TF["Black"], size).measureText(head) > W - 88:
                size -= 1
            text(c, head, 44, 82, size, "Black", alpha=a)
            for k, line in enumerate(sub):
                text(c, line, 44, 126 + 34 * k, 27, "Regular", 0xEEFFFFFF, alpha=a)
    return surf.makeImageSnapshot()


open("media/credits.txt", "w").write(
    "Photos (iNaturalist, licenses checked via the iNaturalist API):\n"
    + "\n".join(credits)
    + "\n"
)
draw(0, final=True).save("media/flower_clock.png", skia.kPNG)
if "--still" not in sys.argv:
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        "media/flower_clock.mp4",
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(T_END * FPS)):
        ff.stdin.write(
            draw(i / FPS).toarray(colorType=skia.kRGBA_8888_ColorType).tobytes()
        )
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg failed"
print("ok")
