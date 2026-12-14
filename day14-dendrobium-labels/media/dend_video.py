"""Part 2 social video: the chloroplast label check on Dendrobium (24 of 1,753; one study's crossed labels).
In: ../results/calls.tsv + ../results/confirm/, cands.json + photos/ (iNaturalist, license checked live), fonts/.
Out: dend.mp4 (silent; 1080x1350, 30 fps), cues_dend.json (cues for audio/mix_dend.py), contact_sheet.png; stills in TMP.
Run from media/: python -I dend_video.py [--stills T1,T2,..] [--sheet] [--video]  (skia 144)"""

import csv
import json
import math
import os
import random
import subprocess
import sys
import time
import urllib.request

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
W, H, FPS = 1080, 1350, 30
PI = math.pi
TMP = os.path.join(os.environ.get("TMPDIR", "/tmp"), "dend_video")
os.makedirs(TMP, exist_ok=True)
CALLS = os.path.join(os.path.dirname(HERE), "results", "calls.tsv")
CONFD = os.path.join(os.path.dirname(HERE), "results", "confirm")  # per-sample gene check (read only)
CJK = f"{HERE}/fonts/NotoSansCJKjp-Regular-subset.otf"  # only the credit's 4 glyphs; OFL text alongside

BG, PINK, CREAM, WHITE = 0xFF1A1230, 0xFFE8559A, 0xFFF6EBD9, 0xFFF4F1FA
MUTED, TEAL, AMBER, GREEN = 0xFFBFB6D6, 0xFF7DF9C8, 0xFFF2C14E, 0xFF5DBB63
GRAY, OFFC = (
    0xFF6F6787,
    0xFFDCE68A,
)  # OFFC: officinale-labeled glyphs (the photo's yellow-green)
TF = {
    k: skia.Typeface.MakeFromFile(f"{HERE}/fonts/Lato-{k}.ttf")
    for k in ("Black", "Bold", "Regular", "Italic", "BoldItalic", "BlackItalic")
}
TF["CJK"] = skia.Typeface.MakeFromFile(CJK)  # None (assert below) if missing
for _k, _v in TF.items():
    assert _v is not None, _k


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def back(t):
    t = min(max(t, 0.0), 1.0)
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


def seg(t, a, b):
    return ease((t - a) / (b - a))


def lerp(a, b, k):
    return a + (b - a) * k


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def paint(color, alpha=1.0, **kw):
    p = skia.Paint(AntiAlias=True, Color=color, **kw)
    p.setAlphaf(p.getAlphaf() * clamp(alpha))
    return p


def mix(c1, c2, k):
    out = 0xFF000000
    for sh in (16, 8, 0):
        a, b = (c1 >> sh) & 255, (c2 >> sh) & 255
        out |= int(clamp(a + (b - a) * k, 0, 255)) << sh
    return out


def glowp(color, alpha, sigma, **kw):
    p = paint(color, alpha, **kw)
    if sigma > 0.2:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return p


def stroke(color, alpha, w, sigma=0.0, cap=skia.Paint.kRound_Cap):
    p = glowp(color, alpha, sigma, StrokeWidth=w, Style=skia.Paint.kStroke_Style)
    p.setStrokeCap(cap)
    return p


def radial(cx, cy, r, colors, pos=None):
    return skia.GradientShader.MakeRadial((cx, cy), max(r, 0.5), colors, pos)


SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


# ---------------------------------------------------------------- data (every on-screen number is asserted here)
def load():
    rows = [
        r
        for r in csv.DictReader(open(CALLS), delimiter="\t")
        if r["call"] in ("MATCH", "MISMATCH", "UNCERTAIN")
    ]
    mm = [r for r in rows if r["call"] == "MISMATCH"]
    off = [r for r in rows if "officinale" in r["label"] or "catenatum" in r["label"]]
    tw = [r for r in rows if r["bioproject"] == "PRJNA596360"]
    assert len(rows) == 1753 and len(mm) == 24, (len(rows), len(mm))
    assert round(100 * 24 / 1753, 1) == 1.4
    assert len({r["bioproject"] for r in rows}) == 167
    assert len({r["bioproject"] for r in mm}) == 10
    assert len(off) == 926 and sum(r["call"] == "MISMATCH" for r in off) == 2
    assert len(tw) == 9 and all(
        r["label"] == "Dendrobium nobile"
        and r["best"] == "Dendrobium officinale"
        and r["call"] == "MISMATCH"
        for r in tw
    )
    bd = [float(r["best_dis"]) for r in tw]
    ld = [float(r["label_dis"]) for r in tw]
    assert round(100 * min(bd), 1) == 0.2 and round(100 * max(bd), 1) == 0.3, bd
    assert {round(100 * x, 1) for x in ld} == {1.9}, ld
    # gene check, PREREG rule: a sample is CONFIRMED if every gene with coverage >= 0.5 is CONFIRMED (>= 1 covered)
    conf, notc = set(), set()
    for run in sorted(r["run"] for r in mm):
        genes = [
            ln.rstrip("\n").split("\t")
            for ln in open(f"{CONFD}/{run}.tsv")
            if ln.strip()
        ]
        cov = [g for g in genes if float(g[1]) >= 0.5]
        (conf if cov and all(g[4] == "CONFIRMED" for g in cov) else notc).add(run)
    assert len(conf) == 20 and len(notc) == 4 and len(conf) + len(notc) == 24
    assert notc == {"SRR32941076", "SRR32941110", "SRR3932145", "SRR29002513"}, notc
    assert {r["run"] for r in tw} <= conf  # 9 of 9 here
    return rows, sorted(zip(bd, ld, [r["run"] for r in tw])), conf


ROWS, TWBARS, CONF = load()
TWIST = "PRJNA596360"

# ---------------------------------------------------------------- field layout: one clump per study (world units)
D = 1.0


def rad(n):
    return D * (0.56 * math.sqrt(n) + 0.6)


def spiral(i):
    rr, a = D * 0.56 * math.sqrt(i + 0.5) if i else 0.0, i * 2.39996
    return rr * math.cos(a), rr * math.sin(a)


def build_field():
    studies = {}
    for r in ROWS:
        studies.setdefault(r["bioproject"], []).append(r)
    for lst in studies.values():
        lst.sort(key=lambda r: (r["call"] != "MISMATCH", r["run"]))
    order = sorted(studies, key=lambda b: (-len(studies[b]), b))
    # candidate centres on a fine grid, sorted by an elliptical radius (field is wider than tall)
    g = np.arange(-60, 60.001, 0.2)
    gx, gy = np.meshgrid(g, g)
    cand = np.stack([gx.ravel(), gy.ravel()], 1)
    cand = cand[np.argsort((cand[:, 0] / 1.3) ** 2 + cand[:, 1] ** 2, kind="stable")]
    clear = np.full(len(cand), np.inf)  # distance to the nearest placed clump's edge
    cen = {}
    for b in order:
        r = rad(len(studies[b]))
        i = int(np.argmax(clear >= r + 0.3))
        assert clear[i] >= r + 0.3, b
        cen[b] = (float(cand[i, 0]), float(cand[i, 1]))
        clear = np.minimum(
            clear, np.hypot(cand[:, 0] - cen[b][0], cand[:, 1] - cen[b][1]) - r
        )
    tiles = []
    for b, lst in studies.items():
        for i, r in enumerate(lst):
            x, y = spiral(i)
            tiles.append(
                dict(
                    run=r["run"],
                    bp=b,
                    mm=r["call"] == "MISMATCH",
                    off="officinale" in r["label"] or "catenatum" in r["label"],
                    p=(cen[b][0] + x, cen[b][1] + y),
                )
            )
    return tiles, cen, {b: rad(len(v)) for b, v in studies.items()}


TILES, CEN, RAD = build_field()
assert len(TILES) == 1753 and sum(t["mm"] for t in TILES) == 24
MMB = sorted({t["bp"] for t in TILES if t["mm"]})
P0 = next(t["p"] for t in TILES if t["bp"] == TWIST and t["run"] == TWBARS[0][2])
TW_C = CEN[TWIST]


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (
        (min(xs) + max(xs)) / 2,
        (min(ys) + max(ys)) / 2,
        max(xs) - min(xs) + 2 * D,
        max(ys) - min(ys) + 2 * D,
    )


def fit(pts, w, h, xcen, ycen):
    b = bbox(pts)
    z = min(w / b[2], h / b[3]) / W
    return (b[0] + (W / 2 - xcen) / (z * W), b[1] + (H / 2 - ycen) / (z * W)), z


XC = 500  # text and layout centre (right edge keeps 120 px clear for app buttons)
FC1, ZF1 = fit([t["p"] for t in TILES], 960, 740, XC, 725)
FC2, ZF2 = fit(
    [t["p"] for t in TILES], 960, 340, XC, 930
)  # officinale beat: field in the lower band
FC3, ZF3 = fit(
    [t["p"] for t in TILES], 880, 560, XC, 640
)  # end card: room below for the credit
RRW = 0.3  # ring radius inside the start glyph (world)
ZR = 320 / RRW / W  # ring at 320 px
RINGC = (P0[0] - (XC - W / 2) / (ZR * W), P0[1] - (700 - H / 2) / (ZR * W))
ZT = 25 / 0.44 / W  # twist close-up: 25 px glyphs
TWC = (TW_C[0] - (XC - W / 2) / (ZT * W), TW_C[1] - (300 - H / 2) / (ZT * W))

# ---------------------------------------------------------------- timeline (s)
T_PULL, T_FIELD = 3.4, 5.4
T_N24 = 6.3
T_LIGHT = 6.4
T_ST = 7.3  # study rings: the 24 sit in 10 clumps
T_OFF = T_N24 + 2.05
T_TW = T_OFF + 2.95
T_TAG = [T_TW + 1.0, T_TW + 1.9, T_TW + 2.9]
T_BARS = T_TW + 3.7
T_SIDE = T_TW + 6.4
T_GENE = T_SIDE + 2.75
T_BACK = T_GENE + 0.7
T_TWEND = (
    T_GENE + 0.5
)  # tags and bars stay until the gene line is up: no empty frame between
T_RING2 = (
    T_GENE + 1.6
)  # the other 11 confirmed get rings as the camera reaches the wide shot
T_EC = T_GENE + 3.55  # closing line and credit together, then end once both are read
T_END = round(T_EC + 5.95, 2)

CAM = [
    (0.0, RINGC, ZR * 0.97),
    (T_PULL, RINGC, ZR * 1.03),
    (T_FIELD, FC1, ZF1),
    (T_OFF - 0.2, FC1, ZF1 * 1.02),
    (T_OFF + 0.9, FC2, ZF2),
    (T_TW - 0.25, FC2, ZF2 * 1.02),
    (T_TW + 1.15, TWC, ZT),
    (T_BACK - 0.1, TWC, ZT * 1.04),
    (T_BACK + 1.3, FC1, ZF1),
    (T_EC - 0.2, FC1, ZF1 * 1.01),
    (T_EC + 0.9, FC3, ZF3),
    (T_END, (FC3[0] + 1.2, FC3[1] - 0.6), ZF3 * 1.05),
]


def camera(t):
    for (t0, c0, z0), (t1, c1, z1) in zip(CAM, CAM[1:]):
        if t <= t1 or t1 == CAM[-1][0]:
            k = ease((t - t0) / (t1 - t0))
            if t1 == T_END:  # final drift never stops
                k = (t - t0) / (t1 - t0)
            z = math.exp(lerp(math.log(z0), math.log(z1), k))
            if abs(math.log(z1 / z0)) < 0.2:
                return (lerp(c0[0], c1[0], k), lerp(c0[1], c1[1], k)), z
            if z1 > z0:  # zoom in: target slides to centre at constant screen speed
                f = (z0 / z) * (1 - k)
                return (c1[0] + (c0[0] - c1[0]) * f, c1[1] + (c0[1] - c1[1]) * f), z
            f = (z1 / z) * k
            return (c0[0] + (c1[0] - c0[0]) * f, c0[1] + (c1[1] - c0[1]) * f), z
    return CAM[-1][1], CAM[-1][2]


class View:
    def __init__(self, t):
        (self.cx, self.cy), self.z = camera(t)
        self.k = self.z * W

    def s(self, p):
        return (p[0] - self.cx) * self.k + W / 2, (p[1] - self.cy) * self.k + H / 2


# ---------------------------------------------------------------- type (Part 1 rules: whole-line reveal, shadows, safe zone)
S_H, S_M, S_S, S_XS = 64, 44, 32, 28
MAXW, TOPY = 880, 104
SAFE_R, SAFE_B = W - 120, H - 220
NOW, TXT, VIOL = [0.0], [None], set()
ITAL = {"Regular": "Italic", "Bold": "BoldItalic", "Black": "BlackItalic"}
_FONTS = {}
PILL = 0.82


class K(str):
    """Text with a reveal start time."""

    def __new__(cls, s, t0):
        o = str.__new__(cls, s)
        o.t0 = t0
        return o


TX = {}


def tx(key, t0, t1, s):
    TX[key] = (t0, t1, s)


def T(key):
    return K(TX[key][2], TX[key][0])


def ta(t, key, fade=0.25):
    t0, t1, _ = TX[key]
    return (1.0 if t >= t0 else 0.0) * (1 - seg(t, t1 - fade, t1))


def fnt(face, size):
    key = (face, round(size, 1))
    if key not in _FONTS:
        f = skia.Font(TF[face], key[1])
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
        _FONTS[key] = f
    return _FONTS[key]


def words(s, face):
    """Split into words of (text, face, accent) pieces; *...* is italic, ~...~ is the accent colour."""
    out, cur, buf, ital, acc = [], [], "", False, False
    for ch in s + " ":
        if ch in "*~ \n" and buf:
            cur.append((buf, ITAL[face] if ital else face, acc))
            buf = ""
        if ch == "*":
            ital = not ital
        elif ch == "~":
            acc = not acc
        elif ch in " \n":
            if cur:
                out.append(cur)
                cur = []
            if ch == "\n":
                out.append("\n")
        else:
            buf += ch
    return out


def width(s, size, face="Bold"):
    ws = [w for w in words(s, face) if w != "\n"]
    return sum(fnt(f, size).measureText(ch) for w in ws for ch, f, _ in w) + fnt(
        face, size
    ).measureText(" ") * (len(ws) - 1)


SHADOW = skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 3.0)


def say(
    c,
    s,
    x,
    y,
    size,
    face="Bold",
    color=WHITE,
    alpha=1.0,
    align="center",
    pill=0.0,
    maxw=MAXW,
    own=False,
    shadow=True,
    lh=1.18,
    check=True,
    acc=OFFC,
    rise=14.0,
):
    """Draw wrapped text; a K string rises (rise px) and fades in line by line from its t0."""
    if alpha <= 0.003 or size < 4:
        return 0
    cv = c if own or TXT[0] is None else TXT[0]
    sp = fnt(face, size).measureText(" ")
    lines, cw = [[]], 0.0
    for w in words(s, face):
        if w == "\n":
            lines.append([])
            cw = 0.0
            continue
        ww = sum(fnt(f, size).measureText(ch) for ch, f, _ in w)
        if lines[-1] and cw + sp + ww > maxw:
            lines.append([])
            cw = 0.0
        cw += (sp if lines[-1] else 0.0) + ww
        lines[-1].append((w, ww))
    t0 = getattr(s, "t0", None)
    for li, line in enumerate(lines):
        a, dy = alpha, 0.0
        if t0 is not None:
            k = ease((NOW[0] - t0 - 0.12 * li) / 0.35)
            a, dy = alpha * k, (1 - k) * rise
        if a <= 0.003 or not line:
            continue
        lw = sum(ww for _, ww in line) + sp * (len(line) - 1)
        x0 = x - lw / 2 if align == "center" else x - lw if align == "right" else x
        yy = y + li * size * lh + dy
        if check and t0 is not None and not own and alpha > 0.5:
            if x0 + lw > SAFE_R + 2 or yy + size * 0.22 > SAFE_B + 2 or x0 < 40:
                VIOL.add((round(NOW[0], 1), s[:30]))
        if pill > 0:
            r = skia.RRect.MakeRectXY(
                skia.Rect.MakeXYWH(x0 - 16, yy - size * 0.98, lw + 32, size * 1.34),
                12,
                12,
            )
            cv.drawRRect(r, paint(0xFF120C22, a * pill))
        xx = x0
        for w, ww in line:
            for ch, f, ac in w:
                font = fnt(f, size)
                if shadow and not own and pill <= 0:
                    sh = paint(0xFF000000, 0.6 * a)
                    sh.setMaskFilter(SHADOW)
                    cv.drawString(ch, xx, yy + 3, font, sh)
                cv.drawString(ch, xx, yy, font, paint(acc if ac else color, a))
                xx += font.measureText(ch)
            xx += sp
    return len(lines)


def narr(c, t, key, size=S_M, face="Black", color=WHITE, y=TOPY, alpha=1.0):
    """Top-band narration; returns the baseline for a following sub-line."""
    n = say(c, T(key), XC, y, size, face, color, alpha * ta(t, key))
    return y + max(n, len(TX[key][2].split("\n"))) * size * 1.18 + 2


def mixed(c, s, x, y, size, face, color, alpha):
    """One centred line in Lato with CJK characters from Noto (photo credits)."""
    runs, cur, cj = [], "", None
    for ch in s:
        isc = ord(ch) > 0x2E7F
        if cj is not None and isc != cj:
            runs.append((cur, cj))
            cur = ""
        cur, cj = cur + ch, isc
    runs.append((cur, cj))
    fs = [fnt("CJK" if isc else face, size) for _, isc in runs]
    w = sum(f.measureText(r) for (r, _), f in zip(runs, fs))
    xx = x - w / 2
    for (r, _), f in zip(runs, fs):
        assert all(g != 0 for g in f.textToGlyphs(r)), f"missing glyph in {r!r}"
        c.drawString(r, xx, y, f, paint(color, alpha))
        xx += f.measureText(r)


# ---------------------------------------------------------------- photos (license re-checked live against iNaturalist)
def photo(pid):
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


IM_O, CR_O = photo(733618186)  # D. officinale
IM_N, CR_N = photo(97602994)  # D. nobile


def who(cr):
    return cr["attribution"].split("(c) ")[1].split(",")[0]


FOC_O, FOC_N = (
    (0.42, 0.30),
    (0.56, 0.50),
)  # where the flowers are in each photo (fraction of width, height)


def card(c, im, rect, alpha=1.0, zoom=1.0, focus=(0.5, 0.5), rad=24.0, shadow=True):
    if alpha <= 0.003 or rect.width() < 2 or rect.height() < 2:
        return
    w, h = rect.width(), rect.height()
    rr = skia.RRect.MakeRectXY(rect, rad, rad)
    if shadow:
        c.drawRRect(
            skia.RRect.MakeRectXY(rect.makeOffset(0, 10), rad, rad),
            glowp(0xFF000000, 0.4 * alpha, 10),
        )
    c.save()
    c.clipRRect(rr, True)
    s = min(im.width() / w, im.height() / h) / zoom
    sw, sh = w * s, h * s
    x0 = clamp(focus[0] * im.width() - sw / 2, 0, im.width() - sw)
    y0 = clamp(focus[1] * im.height() - sh / 2, 0, im.height() - sh)
    c.drawImageRect(
        im, skia.Rect.MakeXYWH(x0, y0, sw, sh), rect, SAMP, paint(WHITE, alpha)
    )
    c.restore()


# ---------------------------------------------------------------- text (every line here is checked for reading time)
tx("p2", 0.04, T_N24, "Part 2")
tx("hook1", 0.2, T_N24, "Same chloroplast check,")
tx("hook2", 0.45, T_N24, "new orchid: *Dendrobium*")
tx("p1", 1.2, T_N24, "Part 1: 16 of 355 moth orchid samples\ndidn't match their label")
tx("n24", T_N24, T_OFF, "24 of 1,753 (1.4%) don't match")
tx("off1", T_OFF, T_TW, "Medicinal ~*D. officinale*~:")
tx("off2", T_OFF + 0.35, T_TW, "only 2 of 926 don't match")
tx("one", T_TW + 0.1, T_SIDE, "One 2019 study")
TAGS = [
    ("STUDY SAYS", "*officinale*"),
    ("9 SAMPLE RECORDS", "*nobile*"),
    ("CHLOROPLASTS", "*officinale*"),
]
for _i, (_a, _b) in enumerate(TAGS):
    tx(f"tag{_i}", T_TAG[_i], T_TWEND, f"{_a}\n{_b}")
tx("bhdr", T_BARS, T_TWEND, "Disagreeing reads (lower = closer match):")
tx("bo", T_BARS + 0.6, T_TWEND, "*officinale* 0.2–0.3%")
tx("bn", T_BARS + 0.6, T_TWEND, "*nobile* 1.9%")
tx("side", T_SIDE, T_GENE, "The chloroplasts side with\nthe study's own description")
tx("gene", T_GENE, T_EC, "Gene check agrees:\n9 of 9 here, 20 of all 24")
tx("cav", T_EC, 99, "The DNA can't say how\nthe labels got crossed.")
tx(
    "end",
    T_EC,
    99,
    "Analysis and video by Claude (Anthropic),\ndirected by Jaret Arnold",
)
GROUPS = [
    ("p2", "hook1", "hook2", "p1"),
    ("off1", "off2"),
    ("one", "tag0", "tag1", "tag2", "bhdr", "bo", "bn"),
    ("cav", "end"),
]  # read together, so they share one time budget


def nwords(k):
    return sum(any(ch.isalnum() for ch in w) for w in TX[k][2].split())


def check_text():
    """Reading time: every line and every group of lines on screen together gets >= 0.3 s per word (+0.25 s fade)."""
    rep, bad = [], []
    for ks in [(k,) for k in TX] + GROUPS:
        t0, t1 = min(TX[k][0] for k in ks), min(T_END, max(TX[k][1] for k in ks))
        n = sum(nwords(k) for k in ks)
        have, need = t1 - t0 - 0.25, 0.3 * n
        rep.append((" + ".join(ks), n, round(have, 2), round(need, 2)))
        if have < need - 1e-6:
            bad.append(rep[-1])
    # one reader, 0.3 s per word, reading lines in order of appearance: each must be read before it fades
    r = 0.0
    for k in sorted(TX, key=lambda k: TX[k][0]):
        r = max(r, TX[k][0]) + 0.3 * nwords(k)
        ok = r <= min(T_END, TX[k][1]) - 0.25 + 1e-6
        rep.append(
            (
                "reader: " + k,
                nwords(k),
                round(r, 2),
                round(min(T_END, TX[k][1]) - 0.25, 2),
            )
        )
        if not ok:
            bad.append(rep[-1])
    assert 25.0 <= T_END <= 30.0, T_END
    assert T_GENE - T_SIDE - 0.25 >= 2.5 - 1e-6  # the twist line holds >= 2.5 s
    assert T_END - TX["cav"][0] >= 2.5 + 0.25
    return rep, bad


# ---------------------------------------------------------------- glyphs, ring, reads
def dendro(c, x, y, r, color, alpha=1.0, spin=0.0):
    """Dendrobium glyph: three narrow sepals, two petals, a round lip with an amber throat."""
    if alpha <= 0.003 or r < 0.5:
        return
    c.save()
    c.translate(x, y)
    c.rotate(spin)
    p = paint(color, alpha)
    for a, wd in ((-90, 0.17), (35, 0.17), (145, 0.17), (-20, 0.27), (200, 0.27)):
        c.save()
        c.rotate(a)
        c.drawOval(skia.Rect.MakeXYWH(0.05 * r, -wd * r, 0.95 * r, 2 * wd * r), p)
        c.restore()
    c.drawOval(skia.Rect.MakeLTRB(-0.3 * r, 0.0, 0.3 * r, 0.62 * r), p)
    c.drawCircle(0, 0.3 * r, 0.17 * r, paint(AMBER, alpha))
    c.restore()


def ring_strokes(c, draw, sw, a):
    """Part 1's lit genome ribbon: glow, body, specular core, second strand."""
    draw(0, stroke(0xFFFFE9C4, 0.35 * a, sw * 2.4, sw * 1.2))
    draw(0, stroke(0xFFB9A57E, a, sw))
    draw(-sw * 0.18, stroke(0xFFFFF7E6, 0.95 * a, sw * 0.34))
    draw(-sw * 1.55, stroke(CREAM, 0.55 * a, max(1.0, sw * 0.28)))


RNG = random.Random(11)
READS = []
for _n in range(70):
    READS.append(
        dict(
            th=RNG.uniform(-PI, PI),
            span=RNG.uniform(0.05, 0.09),
            t=RNG.uniform(0.55, 2.5),
            dir=RNG.uniform(-0.6, 0.6),
            lane=0,
        )
    )
READS.sort(key=lambda r: r["t"])
for _i, _r in enumerate(READS):  # greedy lanes so arcs don't overlap
    used = {
        q["lane"]
        for q in READS[:_i]
        if abs(math.remainder(q["th"] - _r["th"], 2 * PI))
        < (q["span"] + _r["span"]) / 2
    }
    _r["lane"] = min(set(range(40)) - used)


def capsule(c, x0, y0, x1, y1, col, a, w=6.0, glow=True):
    if glow:
        c.drawLine(x0, y0, x1, y1, stroke(col, 0.55 * a, w * 2.2, w * 0.9))
    c.drawLine(x0, y0, x1, y1, stroke(col, a, w))
    c.drawLine(x0, y0, x1, y1, stroke(0xFFFFFFFF, 0.5 * a, w * 0.3))


def draw_ring(c, v, t):
    """Chloroplast disc + genome ring + reads snapping on; shrinks into the start glyph on the pull-back."""
    rx, ry = v.s(P0)
    R = RRW * v.k
    if R < 3:
        return
    fade = clamp((R - 14) / 30)  # gone once it is glyph-sized
    disc = 3.4 * R
    dp = paint(WHITE, fade)
    dp.setShader(
        radial(
            rx,
            ry,
            disc,
            [0xFF1E5446, 0xFF13392F, 0xFF0B241F, 0x000B241F],
            [0.0, 0.45, 0.8, 1.0],
        )
    )
    c.drawCircle(rx, ry, disc, dp)
    a = seg(t, 0.0, 0.7) * fade
    glow = 1 + 0.6 * math.sin(PI * seg(t, 0.0, 1.4))
    sw = max(2.0, min(14.0, R * 0.03))
    c.drawCircle(rx, ry, R, stroke(0xFFFFE9C4, 0.25 * a * glow, sw * 5, sw * 4))
    ring_strokes(c, lambda d, p: c.drawCircle(rx, ry, R + d, p), sw, a)
    for r in READS:
        k = seg(t, r["t"] - 0.7, r["t"])
        if k <= 0:
            continue
        rad_ = R - sw * 2.2 - r["lane"] * 7 * R / 360
        th = r["th"]
        if k < 1:
            L = r["span"] * rad_
            for lag, al in ((0.16, 0.18), (0.08, 0.35), (0.0, 1.0)):  # comet trail
                kk = max(0.0, k - lag)
                dist = lerp(1500 * R / 360, rad_, kk)
                tt = th + r["dir"] * (1 - kk)
                x, y = rx + dist * math.cos(tt), ry + dist * math.sin(tt)
                dx, dy = -math.sin(tt) * L / 2, math.cos(tt) * L / 2
                capsule(
                    c,
                    x - dx,
                    y - dy,
                    x + dx,
                    y + dy,
                    TEAL,
                    fade * k * al,
                    max(1.5, 6 * R / 360),
                    al == 1.0,
                )
        else:
            fl = 1 - seg(t, r["t"], r["t"] + 0.35)
            col = mix(TEAL, WHITE, fl * 0.7)
            path = skia.Path()
            path.addArc(
                skia.Rect.MakeLTRB(rx - rad_, ry - rad_, rx + rad_, ry + rad_),
                math.degrees(th - r["span"] / 2),
                math.degrees(r["span"]),
            )
            ww = max(1.5, (5 + 3 * fl) * R / 360)
            c.drawPath(path, stroke(col, 0.5 * fade, ww * 2, ww * 0.8))
            c.drawPath(path, stroke(col, fade, ww))


# ---------------------------------------------------------------- field
LIGHT_ORDER = {}
for _b in sorted(MMB, key=lambda b: (math.atan2(CEN[b][1], CEN[b][0]), b)):
    for _t in TILES:
        if _t["bp"] == _b and _t["mm"]:
            LIGHT_ORDER[_t["run"]] = len(LIGHT_ORDER)
OFF_X = sorted(t["p"][0] for t in TILES if t["off"])
OFF_CEN = (
    sum(t["p"][0] for t in TILES if t["off"]) / 926,
    sum(t["p"][1] for t in TILES if t["off"]) / 926,
)


def light_k(t, run):
    n = LIGHT_ORDER[run]
    return seg(t, T_LIGHT + 0.05 * n, T_LIGHT + 0.45 + 0.05 * n)


def draw_field(c, v, t):
    gr = 0.44 * v.k
    fa = clamp((60 - gr) / 28)  # glyphs appear as the ring shrinks to glyph size
    if fa <= 0:
        return
    offk = seg(t, T_OFF + 0.1, T_OFF + 0.9) * (1 - seg(t, T_TW - 0.1, T_TW + 0.6))
    twk = seg(t, T_TW - 0.1, T_TW + 0.9) * (1 - seg(t, T_BACK - 0.1, T_BACK + 0.9))
    endk = seg(t, T_EC - 0.2, T_EC + 0.5)
    items = []
    for t_ in TILES:
        sx, sy = v.s(t_["p"])
        if sx < -40 or sx > W + 40 or sy < -40 or sy > H + 40:
            continue
        col, al, rr, spin, glow = 0xFFE9E4F5, fa * 0.92, gr, 0.0, 0.0
        if t_["off"]:
            sweep = clamp((t_["p"][0] - OFF_X[0]) / (OFF_X[-1] - OFF_X[0]))
            col = mix(
                col,
                OFFC,
                seg(t, T_OFF + 0.1 + 0.6 * sweep, T_OFF + 0.4 + 0.6 * sweep)
                * (offk > 0),
            )
        elif offk > 0:
            al *= 1 - 0.6 * offk
        if t_["mm"]:
            k = light_k(t, t_["run"])
            if k > 0:
                col = mix(col, PINK, k)
                rr = gr * (1 + 0.8 * math.sin(PI * k) + 0.6 * k * (1 - 0.4 * twk))
                spin = 360 * k
                glow = (
                    k
                    * (0.85 + 0.15 * math.sin(3.0 * t + LIGHT_ORDER[t_["run"]]))
                    * (1 - 0.65 * twk)
                )
                if not t_["off"]:
                    glow *= 1 - 0.6 * offk
                    al = fa * (1 - 0.5 * offk)
        if t_["bp"] != TWIST:
            al *= 1 - 0.55 * twk
        al *= 1 - 0.55 * endk * (not t_["mm"])
        if t_["mm"] and endk > 0:  # the 24 keep breathing to the last frame
            ph = 2 * PI * t / 1.6 + 0.9 * LIGHT_ORDER[t_["run"]]
            rr *= 1 + 0.16 * endk * math.sin(ph)
            glow *= 1 + 0.35 * endk * math.sin(ph)
        items.append(
            (t_["bp"] != TWIST and twk > 0.05, sx, sy, rr, col, al, spin, glow, t_)
        )
    sig = 4.0 * twk
    for layer in (True, False) if sig > 0.3 else (None,):
        if layer:
            c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(sig, sig)))
        for blur, sx, sy, rr, col, al, spin, glow, t_ in items:
            if layer is not None and blur != layer:
                continue
            if glow > 0:
                c.drawCircle(
                    sx, sy, gr * 2.4, glowp(PINK, 0.7 * al * glow, max(1.0, gr * 1.1))
                )
            dendro(c, sx, sy, rr, col, al, spin)
        if layer:
            c.restore()
    # study rings: the 24 sit in 10 clumps
    ra = fa * seg(t, T_ST, T_ST + 0.5) * (1 - seg(t, T_OFF - 0.1, T_OFF + 0.4))
    if ra > 0:
        for i, b in enumerate(MMB):
            k = back(seg(t, T_ST + 0.04 * i, T_ST + 0.4 + 0.04 * i))
            cx, cy = v.s(CEN[b])
            c.drawCircle(
                cx, cy, (RAD[b] + 0.35) * v.k * k, stroke(PINK, 0.75 * ra, 2.5)
            )
    # the 2 officinale-labeled mismatches
    pa = fa * offk * seg(t, T_OFF + 1.3, T_OFF + 1.7)
    if pa > 0:
        for t_ in TILES:
            if t_["off"] and t_["mm"]:
                sx, sy = v.s(t_["p"])
                pr = gr * (2.0 + 0.25 * math.sin(4 * t))
                c.drawCircle(sx, sy, pr, stroke(WHITE, 0.9 * pa, 2.5))
    # gene check rings: the 9 here (close-up), then the other 11 confirmed (wide); the 4 unconfirmed stay plain
    ga = seg(t, T_GENE, T_GENE + 0.4) * (1 - seg(t, T_EC - 0.25, T_EC))
    if ga > 0:
        here = [x for x in TILES if x["bp"] == TWIST]
        rest = sorted(
            (x for x in TILES if x["run"] in CONF and x["bp"] != TWIST),
            key=lambda x: LIGHT_ORDER[x["run"]],
        )
        assert len(here) == 9 and len(rest) == 11
        for i, t_ in enumerate(here + rest):
            t0 = T_GENE + 0.05 * i if i < 9 else T_RING2 + 0.06 * (i - 9)
            k = back(seg(t, t0, t0 + 0.35))
            sx, sy = v.s(t_["p"])
            c.drawCircle(sx, sy, max(gr * 1.35, 16.0) * k, stroke(TEAL, ga, 3.0))


# ---------------------------------------------------------------- the twist: three tags tied to the 9-sample clump
TAGW, TAGH, TAGX0 = 720, 118, XC - 360
TAGY = [450, 590, 730]
BARX, BARMAX = 330, 470
BAR_Y = [940, 1025]


def tag_shape(x0, y0, w, h):
    p = skia.Path()
    p.addPoly(
        [
            (x0, y0 + 28),
            (x0 + 28, y0),
            (x0 + w, y0),
            (x0 + w, y0 + h),
            (x0 + 28, y0 + h),
            (x0, y0 + h - 28),
        ],
        True,
    )
    return p


def check_rect(t, name, x0, y0, x1, y1):
    if x0 < 40 or x1 > SAFE_R + 2 or y1 > SAFE_B + 2 or y0 < 0:
        VIOL.add((round(t, 1), name))


def thumb_rect(i):
    y0 = TAGY[i]
    return skia.Rect.MakeXYWH(TAGX0 + 50, y0 + 13, 92, 92)


def off_card_rect(t):
    """The officinale photo: blooms out of the field, then flies into the first tag's thumbnail."""
    k = back(seg(t, T_OFF + 0.4, T_OFF + 1.2))
    big = skia.Rect.MakeXYWH(XC - 200, 215, 400, 490)
    fly = seg(t, T_TW - 0.2, T_TW + 1.1)
    v = View(t)
    ox, oy = v.s(OFF_CEN)
    if fly <= 0:
        return skia.Rect.MakeLTRB(
            lerp(ox, big.left(), k),
            lerp(oy, big.top(), k),
            lerp(ox, big.right(), k),
            lerp(oy, big.bottom(), k),
        ), 1.0
    tr = thumb_rect(0)
    return skia.Rect.MakeLTRB(
        *(
            lerp(a, b, fly)
            for a, b in zip(
                (big.left(), big.top(), big.right(), big.bottom()),
                (tr.left(), tr.top(), tr.right(), tr.bottom()),
            )
        )
    ), lerp(1.0, 1.8, fly)


def draw_twist(c, v, t):
    out = seg(
        t, T_TWEND - 0.25, T_TWEND
    )  # same fade as the twist's text lines (t1 = T_TWEND)
    if t < T_TW - 0.3 or out >= 1:
        return 0.0
    a_all = 1 - out
    gr = 0.44 * v.k
    cx, cy = v.s(TW_C)
    cb = cy + (RAD[TWIST] - 0.3) * v.k  # bottom of the clump
    flipc = seg(t, T_TAG[2] + 0.45, T_TAG[2] + 0.8)
    photo_a = 0.0
    for i in range(3):  # strings first, so the tags cover them
        k = seg(t, T_TAG[i], T_TAG[i] + 0.5)
        if k > 0:
            hx, hy = TAGX0 + 22, TAGY[i] + TAGH / 2
            st = skia.Path()  # string from the tag's hole up to the clump
            st.moveTo(hx, hy)
            st.cubicTo(hx - 50, hy - 60, cx - 60, cb + 50, cx, cb - 6)
            c.drawPath(st, stroke(CREAM, 0.7 * a_all * min(1.0, k * 2.5), 2.5))
    for i, (top, spec) in enumerate(TAGS):
        k = seg(t, T_TAG[i], T_TAG[i] + 0.5)
        if k <= 0:
            continue
        x0, y0 = TAGX0, TAGY[i]
        sq = back(k)  # flips open (squash in y)
        ty = y0 + TAGH / 2
        a = a_all * min(1.0, k * 2.5)
        hx, hy = x0 + 22, y0 + TAGH / 2
        c.save()
        c.translate(0, ty)
        c.scale(1, max(0.001, sq))
        c.translate(0, -(y0 + TAGH / 2))
        shp = tag_shape(x0, y0, TAGW, TAGH)
        c.save()
        c.translate(0, 8)
        c.drawPath(shp, glowp(0xFF000000, 0.45 * a * clamp(sq), 10))
        c.restore()
        bp = paint(CREAM, a)
        bp.setShader(
            skia.GradientShader.MakeLinear(
                [(0, y0), (0, y0 + TAGH)], [0xFFFBF3E4, 0xFFEADCC3]
            )
        )
        c.drawPath(shp, bp)
        if flipc > 0 and i in (0, 2):
            c.drawPath(shp, stroke(TEAL, a * flipc, 5))
        if flipc > 0 and i == 1:
            c.drawPath(shp, stroke(PINK, a * flipc, 5))
        c.drawCircle(hx, hy, 8, paint(BG, a))
        if (
            i > 0 or k >= 1
        ):  # tag 0's thumbnail is drawn unsquashed below while its tag flips open
            im, foc = (IM_N, FOC_N) if i == 1 else (IM_O, FOC_O)
            card(c, im, thumb_rect(i), a, 1.8, foc, 12, shadow=False)
            photo_a = max(photo_a, a)
        say(
            c,
            top,
            x0 + 166,
            y0 + 46,
            30,
            "Black",
            0xFF5A4A3A,
            a,
            align="left",
            own=True,
        )
        say(
            c,
            spec,
            x0 + 166,
            y0 + 96,
            S_M,
            "Bold",
            0xFF2A1F14,
            a,
            align="left",
            own=True,
        )
        c.restore()
        if (
            i == 0 and k < 1 and t >= T_TW + 1.1
        ):  # the landed card, not squashed with the opening tag
            card(c, IM_O, thumb_rect(0), a_all, 1.8, FOC_O, 12, shadow=False)
            photo_a = max(photo_a, a_all)
        if a_all > 0.5 and k >= 1:
            check_rect(t, f"tag{i}", x0, y0, x0 + TAGW, y0 + TAGH)
        # reading text is drawn in-tag (own canvas) so register the tag line for the safe-zone check above
    # a teal line joins the two officinale tags (study, chloroplasts), passing outside the nobile tag
    if flipc > 0:
        xr, xb = TAGX0 + TAGW, TAGX0 + TAGW + 48
        y_a, y_b = TAGY[0] + TAGH / 2, TAGY[2] + TAGH / 2
        jp = skia.Path()
        jp.moveTo(xr, y_a)
        jp.lineTo(xb - 20, y_a)
        jp.quadTo(xb, y_a, xb, y_a + 20)
        jp.lineTo(xb, y_b - 20)
        jp.quadTo(xb, y_b, xb - 20, y_b)
        jp.lineTo(xr, y_b)
        trim = skia.TrimPathEffect.Make(0.0, ease(flipc))
        for p_ in (glowp(TEAL, 0.5 * a_all, 6), stroke(TEAL, a_all, 5)):
            p_.setStyle(skia.Paint.kStroke_Style)
            p_.setStrokeWidth(5)
            p_.setStrokeCap(skia.Paint.kRound_Cap)
            if trim is not None:  # None when the trim is the whole path
                p_.setPathEffect(trim)
            c.drawPath(jp, p_)
        for yy, kk in ((y_a, flipc), (y_b, seg(flipc, 0.85, 1.0))):
            c.drawCircle(xr, yy, 8 * kk, paint(TEAL, a_all))
        if a_all > 0.5 and flipc >= 1:
            check_rect(t, "join", xr - 8, y_a - 8, xb + 3, y_b + 8)
    # disagreement bars: 9 samples x (officinale, nobile)
    ba = a_all * seg(t, T_BARS, T_BARS + 0.4)
    if ba > 0:
        say(
            c,
            T("bhdr"),
            TAGX0,
            BAR_Y[0] - 42,
            S_S,
            "Black",
            WHITE,
            ba * ta(t, "bhdr"),
            align="left",
        )
        for row, (key, col, idx) in enumerate((("bo", TEAL, 0), ("bn", WHITE, 1))):
            name, val = TX[key][2].split(" ")
            ra = ba * seg(t, TX[key][0], TX[key][0] + 0.3)
            say(
                c,
                K(name, TX[key][0]),
                BARX - 16,
                BAR_Y[row] + 26,
                S_S,
                "Bold",
                col,
                ra * ta(t, key),
                align="right",
            )
            Lmax = 0.0
            for j, bars in enumerate(TWBARS):
                g = seg(t, T_BARS + 0.7 + 0.04 * j, T_BARS + 1.3 + 0.04 * j)
                L = BARMAX * bars[idx] / 0.0194 * g
                Lmax = max(Lmax, L)
                if L < 0.5:
                    continue
                r = skia.Rect.MakeXYWH(BARX, BAR_Y[row] + j * 7, L, 5)
                c.drawRect(r, glowp(PINK, 0.3 * ba, 4))
                bpp = paint(WHITE, ba)
                bpp.setShader(
                    skia.GradientShader.MakeLinear(
                        [(BARX, 0), (BARX + BARMAX, 0)], [0xFFD9407F, 0xFFFF8CC0]
                    )
                )
                c.drawRect(r, bpp)
            say(
                c,
                K(val, TX[key][0] + 0.7),
                BARX + Lmax + 14,
                BAR_Y[row] + 26,
                S_S,
                "Bold",
                col,
                ra * ta(t, key) * seg(t, T_BARS + 1.1, T_BARS + 1.4),
                align="left",
            )
        if a_all > 0.5 and t > T_BARS + 1.5:
            check_rect(
                t,
                "bars",
                BARX,
                BAR_Y[0] - 70,
                BARX + BARMAX + 14 + width("1.9%", S_S),
                BAR_Y[1] + 63,
            )
    return photo_a


# ---------------------------------------------------------------- scene (one sub-frame): returns scene and text layers
PHOTO_A = [0.0]
SCR = 330  # top scrim height (squashed during the close-up so the clump stays bright)


def credit_line(c, a, both):
    if a <= 0.003:
        return
    c.drawRect(skia.Rect.MakeXYWH(0, H - 96, W, 96), paint(0xFF000000, 0.45 * a))
    for k, txt1, txt2 in (
        (
            float(
                both < 0.5
            ),  # one-frame swap: never two credits overlapping, never a photo without one
            f"Photo: {who(CR_O)} (CC BY, iNaturalist)",
            "It shows the species, not the sampled plants",
        ),
        (
            float(both >= 0.5),
            f"Photos: {who(CR_O)}, {who(CR_N)} (CC BY, iNaturalist)",
            "They show the species, not the sampled plants",
        ),
    ):
        if k > 0.003:
            mixed(c, txt1, W / 2, H - 56, 30, "Bold", WHITE, a * k)
            mixed(c, txt2, W / 2, H - 18, 30, "Regular", 0xFFE0DAEA, a * k)


def scene(t):
    NOW[0] = t
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.clear(BG)
    c.drawRect(
        skia.Rect.MakeWH(W, H),
        skia.Paint(Shader=radial(W / 2, H * 0.42, 900, [0xFF2A1D4A, BG])),
    )
    tsurf = skia.Surface(W, H)
    TXT[0] = tsurf.getCanvas()
    TXT[0].clear(0)
    v = View(t)
    draw_field(c, v, t)
    draw_ring(c, v, t)
    # scrim so top-band narration stays clean over the glyphs
    sp = skia.Paint(
        Shader=skia.GradientShader.MakeLinear(
            [(0, 0), (0, SCR)], [0xF2140E26, 0xF2140E26, 0x00140E26], [0.0, 0.55, 1.0]
        )
    )
    sp.setAlphaf(clamp((60 - 0.44 * v.k) / 28))
    c.save()
    c.scale(
        1,
        lerp(
            1.0,
            0.6,
            seg(t, T_TW + 0.3, T_TW + 1.0) * (1 - seg(t, T_BACK, T_BACK + 0.6)),
        ),
    )
    c.drawRect(skia.Rect.MakeWH(W, SCR), sp)
    c.restore()
    # officinale photo card (blooms out of the field, then becomes tag 1's thumbnail)
    pa = draw_twist(c, v, t)
    if T_OFF + 0.4 <= t < T_TW + 1.1:  # drawn over the first tag as it lands there
        r, zm = off_card_rect(t)
        ca = clamp(seg(t, T_OFF + 0.4, T_OFF + 0.7))
        fly = seg(t, T_TW - 0.2, T_TW + 1.1)
        card(c, IM_O, r, ca, zm, FOC_O, lerp(24, 12, fly), shadow=fly < 0.85)
        pa = max(pa, ca)
    both = seg(t, T_TAG[1], T_TAG[1] + 0.3)
    PHOTO_A[0] = max(PHOTO_A[0], pa)
    # narration, top band
    say(c, T("p2"), XC, 96, S_M, "Black", TEAL, ta(t, "p2"))
    say(c, T("hook1"), XC, 176, S_H, "Black", WHITE, ta(t, "hook1"))
    say(c, T("hook2"), XC, 252, S_H, "Black", PINK, ta(t, "hook2"))
    say(
        c, T("p1"), XC, 1082, S_S, "Bold", MUTED, ta(t, "p1"), pill=PILL, maxw=760, lh=1.1, rise=6.0
    )  # 20 px clear of the ring, bottom line inside the safe zone while it rises
    narr(c, t, "n24", color=PINK)
    y = narr(c, t, "off1")
    narr(c, t, "off2", color=PINK, y=y)
    narr(c, t, "one")
    narr(c, t, "side", color=TEAL)
    narr(c, t, "gene", color=TEAL)
    narr(c, t, "cav")
    say(c, T("end"), XC, 1040, S_S, "Bold", WHITE, ta(t, "end"))
    credit_line(TXT[0], pa, both)
    TXT[0] = None
    rgba = skia.kRGBA_8888_ColorType
    return (
        surf.makeImageSnapshot().toarray(colorType=rgba),
        tsurf.makeImageSnapshot().toarray(
            colorType=rgba, alphaType=skia.kPremul_AlphaType
        ),
    )  # finish() reads the text layer as premultiplied; the default export is unpremul (fades looked like cuts)


# ---------------------------------------------------------------- finishing: motion blur, bloom, grade, vignette, grain (Part 1)
NMAX = 24


def motion(t):
    """Sub-frames and shutter for frame time t: 180 degrees, shortened where streaks would band."""
    d = 0.5 / FPS
    (c0, z0), (c1, z1) = camera(max(0, t - d)), camera(min(T_END, t + d))
    px = (
        abs(math.log(z1 / z0)) * 700
        + math.hypot(c1[0] - c0[0], c1[1] - c0[1]) * (z0 + z1) / 2 * W
    )
    sh = 0.5
    n = int(clamp(math.ceil(px * sh / 4), 1, NMAX))
    if px * sh / n > 6:
        sh = n * 6 / px
    if 0.3 < t < 2.6:
        n = max(n, 3)  # reads in flight
    return n, sh / FPS


GRADE = skia.ColorFilters.Matrix(
    [1.06, 0, 0, 0, -0.018, 0, 1.06, 0, 0, -0.03, 0, 0, 1.06, 0, -0.006, 0, 0, 0, 1, 0]
)
THRESH = skia.ColorFilters.Matrix(
    [2.4, 0, 0, 0, -1.45, 0, 2.4, 0, 0, -1.45, 0, 0, 2.4, 0, -1.45, 0, 0, 0, 1, 0]
)
VIGNETTE = skia.Paint(
    Shader=radial(
        W / 2,
        H / 2,
        0.62 * math.hypot(W, H),
        [0x00000000, 0x00000000, 0x70000000],
        [0.0, 0.62, 1.0],
    )
)
GRAIN = np.random.default_rng(9).normal(0, 1.3, (4, H, W)).astype(np.float32)


def finish(sc, tx_, i):
    rgba = skia.kRGBA_8888_ColorType
    simg = skia.Image.fromarray(
        np.ascontiguousarray(sc), colorType=rgba, alphaType=skia.kPremul_AlphaType
    )
    timg = skia.Image.fromarray(
        np.ascontiguousarray(tx_), colorType=rgba, alphaType=skia.kPremul_AlphaType
    )
    out = skia.Surface(W, H)
    c = out.getCanvas()
    c.drawImage(simg, 0, 0, skia.SamplingOptions(), skia.Paint(ColorFilter=GRADE))
    sw, sh = W // 4, H // 4
    s1 = skia.Surface(sw, sh)
    s1.getCanvas().drawImageRect(
        simg, skia.Rect.MakeWH(sw, sh), SAMP, skia.Paint(ColorFilter=THRESH)
    )
    s2 = skia.Surface(sw, sh)
    s2.getCanvas().drawImage(
        s1.makeImageSnapshot(),
        0,
        0,
        skia.SamplingOptions(),
        skia.Paint(ImageFilter=skia.ImageFilters.Blur(5, 5)),
    )
    bp = skia.Paint(BlendMode=skia.BlendMode.kPlus)
    bp.setAlphaf(0.42 * (1 - 0.8 * PHOTO_A[0]))
    c.drawImageRect(s2.makeImageSnapshot(), skia.Rect.MakeWH(W, H), SAMP, bp)
    c.drawRect(skia.Rect.MakeWH(W, H), VIGNETTE)
    c.drawImage(timg, 0, 0)
    arr = out.makeImageSnapshot().toarray(colorType=rgba).astype(np.float32)
    g = np.roll(GRAIN[i % 4], (i * 37) % H, axis=0)
    arr[..., :3] += g[..., None]
    arr[..., 3] = 255
    return np.clip(arr, 0, 255).astype(np.uint8)


def frame(i, nmax=None):
    t = i / FPS
    n, shutter = motion(t)
    n = n if nmax is None else min(n, nmax)
    PHOTO_A[0] = 0.0
    if n == 1:
        sc, tx_ = scene(t)
    else:
        acc, tx_ = None, None
        for j in range(n):
            a, b = scene(
                min(T_END - 1e-3, max(0.0, t + ((j + 0.5) / n - 0.5) * shutter))
            )
            acc = a.astype(np.float32) if acc is None else acc + a
            if j == n // 2:
                tx_ = b  # text stays crisp: taken from one sub-frame, never accumulated
        sc = (acc / n + 0.5).astype(np.uint8)
    return finish(sc, tx_, i)


# ---------------------------------------------------------------- sound cues (kinds must be in audio mix.py's MAP)
def cues():
    out = []
    for (t0, c0, z0), (t1, c1, z1) in zip(CAM, CAM[1:]):
        if abs(math.log(z1 / z0)) >= 0.2:
            out += [
                dict(t=round(t0, 2), kind="whoosh_start"),
                dict(t=round(t1, 2), kind="whoosh_end"),
            ]
    out += [
        dict(t=round(b / 12, 3), kind="read_snap")
        for b in sorted({math.floor(r["t"] * 12) for r in READS})
    ]
    out.append(dict(t=round(T_LIGHT, 2), kind="light_24", db=-4))
    out.append(dict(t=round(T_ST, 2), kind="callout", db=-4))
    out += [
        dict(t=round(T_OFF + 0.1, 2), kind="tile_tint"),
        dict(t=round(T_OFF + 0.5, 2), kind="tile_photo"),
    ]
    out += [dict(t=round(T_TAG[i], 2), kind="callout") for i in (0, 1)]
    out.append(dict(t=round(T_TAG[2], 2), kind="reveal_chloroplasts"))
    out.append(dict(t=round(T_BARS + 0.7, 2), kind="bar_fill"))
    out.append(dict(t=round(T_SIDE, 2), kind="punchline", db=6))  # the big cue: the twist line
    out.append(dict(t=round(T_GENE, 2), kind="numbers"))
    out.append(dict(t=round(T_BACK + 0.15, 2), kind="light_24", db=-4))
    out.append(dict(t=round(T_RING2, 2), kind="tile_rings"))
    out.append(dict(t=round(T_EC + 0.1, 2), kind="reveal_close", db=-6))  # soft
    return dict(duration=T_END, cues=sorted(out, key=lambda d: d["t"]))


def save(arr, path):
    skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType).save(path, skia.kPNG)


if __name__ == "__main__":
    rep, bad = check_text()
    print(
        "reading time (lines/groups: words, seconds on screen minus fade, seconds needed):"
    )
    for r in rep:
        print("  ", r)
    assert not bad, bad
    print("text lines:")
    for k, (t0, t1, s) in TX.items():
        print(f"  {t0:5.2f}-{min(t1, T_END):5.2f}  {s!r}")
    print("T_END", T_END)
    if "--stills" in sys.argv:
        for x in (
            float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")
        ):
            save(frame(int(round(x * FPS))), f"{TMP}/s_{x:05.2f}.png")
        print("stills ok; safe-zone violations:", sorted(VIOL))
    if "--sheet" in sys.argv:
        ts = [1.0, 2.5, 4.6, 7.0, 9.6, 12.6, 15.5, 17.4, 19.2, 21.2, 23.4, 27.5]
        sh = skia.Surface(4 * 270, 3 * 338)
        for n, x in enumerate(ts):
            im = skia.Image.fromarray(
                frame(int(round(x * FPS))), colorType=skia.kRGBA_8888_ColorType
            )
            sh.getCanvas().drawImageRect(
                im, skia.Rect.MakeXYWH((n % 4) * 270, (n // 4) * 338, 270, 338), SAMP
            )
            f = fnt("Bold", 20)
            sh.getCanvas().drawString(
                f"{x:.1f}s", (n % 4) * 270 + 214, (n // 4) * 338 + 160, f, paint(TEAL)
            )
        sh.makeImageSnapshot().save(f"{HERE}/contact_sheet.png", skia.kPNG)
        print("sheet ok; safe-zone violations:", sorted(VIOL))
    if "--video" in sys.argv:
        json.dump(cues(), open(f"{HERE}/cues_dend.json", "w"), indent=1)
        ff = subprocess.Popen(
            [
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
                "-preset",
                "slow",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                f"{HERE}/dend.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(int(round(T_END * FPS))):
            ff.stdin.write(frame(i).tobytes())
        ff.stdin.close()
        assert ff.wait() == 0, "ffmpeg failed"
        print("video ok; safe-zone violations:", sorted(VIOL))
