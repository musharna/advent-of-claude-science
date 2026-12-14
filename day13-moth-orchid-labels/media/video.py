"""One-shot camera dive: labeled flower -> cell -> chloroplast -> ring genome -> reads/letters -> back out to 355 samples.
In: phal_video.py (helpers), fonts/, photos/, and ../{results/calls.tsv,counts/SRR31313217.counts.tsv,data/table2.json,ref/aph_noIRa.fa}.
Out: video.mp4 (no sound; crf 16, preset slow), cues.json (sound cues for audio/mix.py).
Run from media/: python -I video.py [--stills T1,T2,..] [--strip A,B,FPS] [--video]  (skia-python 144, numpy)"""

import json
import math
import os
import random
import re
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = HERE
sys.path.insert(0, MEDIA)
os.chdir(MEDIA)
import phal_video as pv
import skia

W, H, FPS = 1080, 1350, 30
PI = math.pi
PD = os.path.dirname(HERE)
TMP = os.path.join(os.environ.get("TMPDIR", "/tmp"), "orchid_video")
os.makedirs(TMP, exist_ok=True)
BG, PINK, CREAM, WHITE = pv.BG, pv.PINK, pv.CREAM, pv.WHITE
MUTED, TEAL, AMBER, GREEN = 0xFFBFB6D6, 0xFF7DF9C8, 0xFFF2C14E, 0xFF5DBB63
STROMA, GRAY = 0xFF10302A, 0xFF6F6787
seg, ease, back = pv.seg, pv.ease, pv.back


def lerp(a, b, k):
    return a + (b - a) * k


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lz(z, a, b):
    """0 at zoom a, 1 at zoom b (log scale, eased); works for a > b too."""
    return ease((math.log(z) - math.log(a)) / (math.log(b) - math.log(a)))


# ---------------------------------------------------------------- data
SHOW = "SRR31313217"
SITES6 = [  # (pos, aphrodite, pulcherrima, equestris, read letter, reads) from counts + table2
    (52236, "A", "G", "G", "G", 8),
    (52243, "G", "A", "G", "A", 9),
    (52278, "T", "C", "T", "C", 11),
    (52364, "G", "A", "G", "A", 9),
    (52407, "A", "G", "A", "G", 13),
    (52460, "C", "T", "C", "T", 13),
]
SCORES = [
    ("pulcherrima", 1.1),
    ("deliciosa", 14.9),
    ("wilsonii", 16.2),
    ("lowii", 17.4),
    ("equestris", 19.5),
    ("aphrodite", 22.2),
]


def load():
    import json

    T = json.load(open(f"{PD}/data/table2.json"))
    sites = {int(k): v for k, v in T["sites"].items()}
    cnt = {}
    for line in open(f"{PD}/counts/{SHOW}.counts.tsv"):
        p, *x = line.split()
        cnt[int(p)] = sum(map(int, x))
    pul = "MG459020.1"
    cov = sorted(p for p, v in sites.items() if pul in v and cnt.get(p, 0) >= 3)
    assert len(cov) == 434, len(cov)
    for p, a, pu, e, r, n in SITES6:
        v = sites[p]
        assert (v["NC_007499.1"], v[pul], v["NC_017609.1"]) == (a, pu, e) and cnt[
            p
        ] == n, p
    seq = "".join(
        ln.strip() for ln in open(f"{PD}/ref/aph_noIRa.fa") if not ln.startswith(">")
    )
    rows = [ln.rstrip("\n").split("\t") for ln in open(f"{PD}/results/calls.tsv")][1:]
    return sorted(sites), cov, seq, rows


ALL_SITES, COV, SEQ, ROWS = load()
GLEN = len(SEQ)  # 123,232 (one inverted repeat removed)
KBP = (SITES6[0][0] + SITES6[-1][0]) / 2

# ---------------------------------------------------------------- world geometry (photo = 1 unit wide)
P0 = (0.0, -0.1)
BUD = (376 / 683 - 0.5, 370 / 1024 * 1.5 - 0.75)
RC = 0.0012  # cell hex radius
CHL = (BUD[0] + 0.00042, BUD[1] + 0.00028)
CHA, CHB, CHROT = 0.00017, 0.0001, 12.0
RR = 0.00003  # genome ring radius
RING = CHL
KPT = (RING[0], RING[1] - RR)  # top of ring = cluster
ZH = 4.0 / (1080 * 2 * PI * RR / GLEN)  # 4 px per letter
TAG = (0.2, -0.04)

# ---------------------------------------------------------------- field layout from calls.tsv
D = 1.3
FIXANG = {"PRJNA1185114": 128.0, "PRJNA1140195": 90.0, "PRJNA288388": 52.0}


def build_field():
    studies = {}
    for r in ROWS:
        bp = r[4] or "(none)"
        studies.setdefault(bp, []).append((r[1], r[5]))
    for bp, lst in studies.items():
        lst.sort(key=lambda x: (x[1] not in ("MATCH", "MISMATCH"), x[0] != SHOW, x[0]))

    def rad(n):
        return D * (0.56 * math.sqrt(n) + 0.6)

    def pack(sizes):
        placed = []
        big = 0.0
        for key, n in sorted(sizes, key=lambda x: (-x[1], x[0] not in FIXANG, x[0])):
            r = rad(n)
            if not placed:
                placed.append((key, 0.0, 0.0, r))
                big = r
                continue
            if key in FIXANG:
                a = math.radians(FIXANG[key])
                d = big + r + 0.8
                placed.append((key, d * math.cos(a), d * math.sin(a), r))
                continue
            best = None
            for k in range(1, 4000):
                rr = 0.18 * k
                for j in range(int(6 + rr * 2)):
                    a = 2 * PI * j / int(6 + rr * 2) + 0.7 * k
                    x, y = rr * math.cos(a), rr * math.sin(a) * 1.12
                    if y + r < big * 0.75 and all(
                        math.hypot(x - px, y - py) >= r + pr + 0.35
                        for _, px, py, pr in placed
                    ):
                        best = (x, y)
                        break
                if best:
                    break
            placed.append((key, best[0], best[1], r))
        return {k: (x, y) for k, x, y, _ in placed}

    def spiral(i):
        rr, a = D * 0.56 * math.sqrt(i + 0.5) if i else 0.0, i * 2.39996
        return rr * math.cos(a), rr * math.sin(a)

    c549 = pack([(k, len(v)) for k, v in studies.items()])
    callable_ = {
        k: [s for s in v if s[1] in ("MATCH", "MISMATCH")] for k, v in studies.items()
    }
    tiles = []
    for bp, lst in studies.items():
        ci = 0
        for i, (run, call) in enumerate(lst):
            ok = call in ("MATCH", "MISMATCH")
            x0, y0 = spiral(i)
            p549 = (c549[bp][0] + x0, c549[bp][1] + y0)
            if ok:
                x1, y1 = spiral(ci)
                p355 = (c549[bp][0] + x1, c549[bp][1] + y1)
                ci += 1
            else:
                p355 = None
            tiles.append(dict(run=run, bp=bp, call=call, p549=p549, p355=p355))
    s = next(t for t in tiles if t["run"] == SHOW)
    ox, oy = s["p549"]
    for t in tiles:
        t["p549"] = (t["p549"][0] - ox, t["p549"][1] - oy)
        if t["p355"]:
            t["p355"] = (t["p355"][0] - ox, t["p355"][1] - oy)
    cen355 = {k: (v[0] - ox, v[1] - oy) for k, v in c549.items() if callable_[k]}
    return tiles, cen355, {k: rad(len(v)) for k, v in callable_.items() if v}


TILES, CEN355, RAD355 = build_field()
assert len(TILES) == 549 and sum(t["p355"] is not None for t in TILES) == 355
assert sum(t["call"] == "MISMATCH" for t in TILES) == 16
assert len(CEN355) == 42


def bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (
        (min(xs) + max(xs)) / 2,
        (min(ys) + max(ys)) / 2,
        max(xs) - min(xs) + 2 * D,
        max(ys) - min(ys) + 2 * D,
    )


def fit(pts, w, h, ycen):
    b = bbox(pts)
    z = min(w / b[2], h / b[3]) / 1080
    return (b[0], b[1] + (675 - ycen) / (z * 1080)), z


FLAG = {"PRJNA1185114": 0, "PRJNA1140195": 1, "PRJNA288388": 2}
FC1, ZF1 = fit(
    [t["p549"] for t in TILES], 1000, 560, 600
)  # leaves the bottom band for the set-aside tag
FC2, ZF2 = fit([t["p355"] for t in TILES if t["p355"]], 1000, 620, 560)
FC3, ZF3 = fit(
    [t["p355"] for t in TILES if t["p355"] and t["bp"] in FLAG], 940, 480, 790
)  # the three flagged studies

# ---------------------------------------------------------------- timeline (cumulative, so beats keep their order)
T_DIVE = 3.0
T_CELL = T_DIVE + 3.0
T_GHOST = T_CELL + 1.4
T_HOLD = T_GHOST + 3.5
T_RING = T_HOLD + 1.5
R0 = T_RING - 0.8  # ring captions
RD = R0 + 2.85  # read captions
T_RHOLD = RD + 3.15
T_K = T_RHOLD + 1.4
T_ROWS = T_K + 4.6
T_VOTE = T_K + 6.5
T_RAIN = T_VOTE + 2.4
T_NUM = T_RAIN + 1.2
T_VERD = T_NUM - 0.2
T_OUT = T_VERD + 4.6
T_FIELD = T_OUT + 1.3
T_DROP = T_FIELD + 0.4
T_REGROUP = T_FIELD + 3.3
T_LIGHT = T_FIELD + 4.5
TOUR0 = T_FIELD + 6.0
TOUR = [
    (TOUR0, TOUR0 + 0.7, TOUR0 + 2.3),
    (TOUR0 + 2.3, TOUR0 + 2.9, TOUR0 + 4.5),
    (TOUR0 + 4.5, TOUR0 + 5.1, TOUR0 + 6.7),
]
CALL = [
    (TOUR0 + 0.5, TOUR0 + 2.85),
    (TOUR0 + 2.85, TOUR0 + 5.2),
    (TOUR0 + 5.2, TOUR0 + 7.55),
]
T_FIN = TOUR0 + 7.5  # settled on the three flagged clumps
T_PUNCH = CALL[2][1] + 2.65
T_END = round(T_PUNCH + 3.0, 2)
ZC = 0.06  # close-up zoom on one study clump
GH = (CHL[0], CHL[1] - 0.00022)
KC = (KPT[0], KPT[1] + (675 - 270) / (1080 * ZH))
RC_ = (RING[0], RING[1] - 0.0000075)


def clump_cam(bp):
    x, y = CEN355[bp]
    return (x, y + 60 / (ZC * 1080))


CAM = (
    [
        (0.0, P0, 1.0),
        (T_DIVE, P0, 1.2),
        (T_CELL, BUD, 330.0),
        (T_GHOST, GH, 950.0),
        (T_HOLD, GH, 1050.0),
        (T_RING, RC_, 15000.0),
        (T_RHOLD, RC_, 16500.0),
        (T_K, KC, ZH),
        (T_OUT, KC, ZH),
        (T_FIELD, FC1, ZF1),
        (T_REGROUP, FC1, ZF1),
        (T_REGROUP + 1.0, FC2, ZF2),
        (TOUR0, FC2, ZF2 * 1.02),
    ]
    + [
        k
        for bp, (t0, t1, t2) in zip(FLAG, TOUR)
        for k in ((t1, clump_cam(bp), ZC), (t2, clump_cam(bp), ZC * 1.03))
    ]
    + [(T_FIN, FC3, ZF3), (T_END, (FC3[0] + 0.5, FC3[1] - 0.3), ZF3 * 1.08)]
)


def camera(t):
    for (t0, c0, z0), (t1, c1, z1) in zip(CAM, CAM[1:]):
        if t <= t1 or t1 == CAM[-1][0]:
            k = ease((t - t0) / (t1 - t0))
            if (
                t1 == T_K
            ):  # arrive early, settle late, so the letters are readable sooner
                k = 1 - (1 - k) ** 2
            if t1 == T_END:  # final drift never stops
                k = (t - t0) / (t1 - t0)
            z = math.exp(lerp(math.log(z0), math.log(z1), k))
            if abs(math.log(z1 / z0)) < 0.2:
                return (lerp(c0[0], c1[0], k), lerp(c0[1], c1[1], k)), z
            if z1 > z0:  # zoom in: target slides to center at constant screen speed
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


# ---------------------------------------------------------------- type: one scale, whole-line reveal, shadows
# Narration: bare shadowed text in the top band. Tags naming a thing in the world: dark pill beside it.
S_H, S_M, S_S, S_XS = 64, 44, 32, 28
XC, MAXW, TOPY = 500, 880, 104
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
        f = skia.Font(pv.TF[face], key[1])
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
        _FONTS[key] = f
    return _FONTS[key]


def words(s, face):
    out, cur = [], []
    for i, chunk in enumerate(s.split("*")):
        f = ITAL[face] if i % 2 else face
        for p in re.split(r"( |\n)", chunk):
            if p in (" ", "\n"):
                if cur:
                    out.append(cur)
                    cur = []
                if p == "\n":
                    out.append("\n")
            elif p:
                cur.append((p, f))
    if cur:
        out.append(cur)
    return out


def width(s, size, face="Bold"):
    ws = [w for w in words(s, face) if w != "\n"]
    return sum(fnt(f, size).measureText(ch) for w in ws for ch, f in w) + fnt(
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
):
    """Draw wrapped text; a K string rises and fades in line by line from its t0."""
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
        ww = sum(fnt(f, size).measureText(ch) for ch, f in w)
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
            a, dy = alpha * k, (1 - k) * 14
        if a <= 0.003 or not line:
            continue
        lw = sum(ww for _, ww in line) + sp * (len(line) - 1)
        x0 = x - lw / 2 if align == "center" else x - lw if align == "right" else x
        yy = y + li * size * lh + dy
        if (
            t0 is not None
            and not own
            and alpha > 0.5
            and not s.startswith(("Photo:", "It shows"))
        ):
            if x0 + lw > SAFE_R + 2 or yy + size * 0.22 > SAFE_B + 2 or x0 < -2:
                VIOL.add((round(NOW[0], 1), s[:30]))
        if pill > 0:
            r = skia.RRect.MakeRectXY(
                skia.Rect.MakeXYWH(x0 - 16, yy - size * 0.98, lw + 32, size * 1.34),
                12,
                12,
            )
            cv.drawRRect(r, pv.paint(0xFF120C22, a * pill))
        xx = x0
        for w, ww in line:
            for ch, f in w:
                font = fnt(f, size)
                if shadow and not own and pill <= 0:
                    sh = pv.paint(0xFF000000, 0.6 * a)
                    sh.setMaskFilter(SHADOW)
                    cv.drawString(ch, xx, yy + 3, font, sh)
                cv.drawString(ch, xx, yy, font, pv.paint(color, a))
                xx += font.measureText(ch)
            xx += sp
    return len(lines)


def narr(c, t, key, size=S_M, face="Black", color=WHITE, y=TOPY, alpha=1.0):
    """Top-band narration; returns the baseline for a following sub-line."""
    n = say(c, T(key), XC, y, size, face, color, alpha * ta(t, key))
    return y + max(n, len(TX[key][2].split("\n"))) * size * 1.18 + 2


def tag(c, t, key, x, y, color=WHITE, face="Black", alpha=1.0, align="center"):
    say(c, T(key), x, y, S_S, face, color, alpha * ta(t, key), align=align, pill=PILL)


tx("hook1", 0.04, T_DIVE, "Some public orchid\nDNA samples")
tx("hook2", 0.3, T_DIVE, "don't match their label")
tx("credit", 0.0, 99, "Photo: Pauline Carmel Joy Eje (CC BY, iNaturalist)")
tx("credit2", 0.0, 99, "It shows the species, not the sampled plant")
tx("bud", T_DIVE + 0.2, T_DIVE + 1.7, "a flower bud")
tx("cell", T_DIVE + 1.5, T_CELL + 0.2, "one bud cell")
tx("chl", T_CELL - 0.6, T_GHOST, "chloroplasts carry their own DNA")
tx("mom", T_GHOST, T_HOLD, "seed plant (mother)")
tx("pol", T_GHOST, T_HOLD, "pollen parent")
tx("notp", T_GHOST + 0.9, T_HOLD, "chloroplasts\nnot passed on")
tx("names1", T_GHOST + 0.85, T_HOLD, "So chloroplast DNA names")
tx("names2", T_GHOST + 1.0, T_HOLD, "the mother line's species")
tx("ring1", R0, RD, "Chloroplast genome:")
tx("ring2", R0 + 0.2, RD, "a ring of ~150,000 DNA letters")
tx("reads", RD, T_RHOLD + 0.6, "The sample's first 2 million reads")
tx("snap", RD + 0.35, T_RHOLD + 0.6, "chloroplast reads snap on (minimap2)")
tx("t1", T_K - 1.0, T_K + 1.6, "21 reference genomes differ at 8,050 sites")
tx(
    "t2",
    T_K + 1.6,
    T_K + 4.6,
    "Six of the sites where *aphrodite*\nand *pulcherrima* differ",
)
tx("t2b", T_K + 4.6, T_K + 6.4, "Elsewhere, the two mostly agree")
tx("t3", T_K + 6.4, T_K + 9.1, "Reads that disagree with\na reference turn pink")
tx("hdr", T_VOTE + 0.1, T_OUT, "Share of reads that disagree")
tx("more", T_NUM, T_OUT, "+15 more references")
tx("verdict", T_VERD, T_OUT + 0.15, "Mother line: *pulcherrima*, not *aphrodite*")
tx(
    "rules",
    T_VERD + 0.5,
    T_OUT + 0.15,
    "Rules fixed in advance: near-perfect fit,\nlabel's species clearly worse",
)
tx("back", T_OUT + 0.15, T_FIELD - 0.05, "back out…")
tx("n549", T_FIELD + 0.1, T_FIELD + 2.45, "549 public moth orchid DNA samples (NCBI)")
tx(
    "drop",
    T_FIELD + 0.3,
    T_FIELD + 5.95,
    "194 set aside:\nhybrid or genus-only label,\nno reference for the label,\ntoo few sites, no close reference",
)
tx("n355", T_FIELD + 2.45, T_FIELD + 4.95, "355 checked; one clump per study")
tx("n16", T_FIELD + 4.95, T_FIELD + 9.4, "16 of 355 (4.5%) don't match their label")
tx("st3", T_FIELD + 5.3, T_FIELD + 9.4, "all in 3 of 42 studies")
tx("blast", T_FIELD + 9.4, T_FIELD + 12.3, "Later gene check (BLAST,\npooled): all 3 agree")
for _i, _w in enumerate(CALL):
    tx(f"cal{_i}", _w[0], _w[1], "")
tx("cav", CALL[2][1], T_PUNCH, "Cause unknown: e.g. a hybrid, or a mix-up")
tx("punch", T_PUNCH, 99, "Either way, the label doesn't name the mother line.")
LABS = [
    ("flower buds: 9 of 9", "“*aphrodite*” → *pulcherrima*"),
    ("pedicels: 4 of 4", "“*aphrodite*” → *pulcherrima*"),
    ("3 seed samples", "“*equestris*” → *aphrodite* group"),
]
GROUPS = [
    ("hook1", "hook2"),
    ("names1", "names2"),
    ("ring1", "ring2"),
    ("reads", "snap"),
    ("verdict", "rules"),
    ("n16", "st3"),
]  # read together, so they share one time budget


def nwords(k):
    s = " ".join(LABS[int(k[3:])]) if k.startswith("cal") else TX[k][2]
    return sum(any(ch.isalnum() for ch in w) for w in s.split())  # arrows are not words


def check_text():
    bad = []
    for ks in [(k,) for k in TX] + GROUPS:
        t0, t1 = min(TX[k][0] for k in ks), min(T_END, max(TX[k][1] for k in ks))
        n = sum(nwords(k) for k in ks)
        if (t1 - t0 - 0.25) < 0.3 * n - 1e-6:
            bad.append((ks, round(t1 - t0 - 0.25, 2), n))
    assert T_END - TX["punch"][0] >= 2.5 + 0.25
    assert T_END <= 54.0, T_END
    assert not bad, bad


# ---------------------------------------------------------------- shared drawing helpers
def mix(c1, c2, k):
    out = 0xFF000000
    for sh in (16, 8, 0):
        a, b = (c1 >> sh) & 255, (c2 >> sh) & 255
        out |= int(clamp(a + (b - a) * k, 0, 255)) << sh
    return out


def glowp(color, alpha, sigma, **kw):
    p = pv.paint(color, alpha, **kw)
    if sigma > 0.2:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return p


def stroke(color, alpha, w, sigma=0.0, cap=skia.Paint.kRound_Cap):
    p = glowp(color, alpha, sigma, StrokeWidth=w, Style=skia.Paint.kStroke_Style)
    p.setStrokeCap(cap)
    return p


def radial(cx, cy, r, colors, pos=None):
    return skia.GradientShader.MakeRadial((cx, cy), max(r, 0.5), colors, pos)


def draw_ellipse(c, x, y, a, b, rot, p):
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.drawOval(skia.Rect.MakeLTRB(-a, -b, a, b), p)
    c.restore()


def shadow_rrect(c, rect, rad, alpha, dy=3.0, sigma=3.0):
    c.drawRRect(
        skia.RRect.MakeRectXY(rect.makeOffset(0, dy), rad, rad),
        glowp(0xFF000000, alpha, sigma),
    )


SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


# ---------------------------------------------------------------- photo: flower / bark split (2.5D drift) and a flat-color version for the hand-off
def _posterize(rgb, k, seed, med=7):
    import numpy as np
    from scipy import ndimage

    sm = np.stack([ndimage.median_filter(rgb[..., ch], med) for ch in range(3)], -1)
    sm = np.stack([ndimage.gaussian_filter(sm[..., ch], 1.5) for ch in range(3)], -1)
    px = sm.reshape(-1, 3)
    rng = np.random.default_rng(seed)
    sample = px[rng.choice(len(px), 30000, replace=False)]
    cen = sample[rng.choice(len(sample), k, replace=False)]
    for _ in range(12):
        lab = ((sample[:, None, :] - cen[None]) ** 2).sum(-1).argmin(1)
        cen = np.stack(
            [sample[lab == j].mean(0) if (lab == j).any() else cen[j] for j in range(k)]
        )
    lab = np.concatenate(
        [
            ((px[i : i + 200000, None, :] - cen[None]) ** 2).sum(-1).argmin(1)
            for i in range(0, len(px), 200000)
        ]
    ).reshape(rgb.shape[:2])
    lab = ndimage.median_filter(lab, 5)
    out = cen[lab]
    edge = (np.diff(lab, axis=0, prepend=lab[:1]) != 0) | (
        np.diff(lab, axis=1, prepend=lab[:, :1]) != 0
    )
    edge = ndimage.gaussian_filter(edge.astype(np.float32), 0.8)
    lum = out.mean(-1, keepdims=True)
    out = lum + (out - lum) * 1.25  # a little extra saturation, like the drawn layers
    return out * (1 - 0.15 * np.clip(edge * 2, 0, 1))[..., None]


def _split_photo():
    import numpy as np
    from scipy import ndimage

    a = pv.IM_L.toarray(colorType=skia.kRGBA_8888_ColorType).astype(np.float32)
    luma = 0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]
    m = np.clip((luma - 135) / 45, 0, 1)
    m = ndimage.gaussian_filter(ndimage.maximum_filter(m, 5), 1.5)
    inv = 1 - m
    num = np.stack(
        [ndimage.gaussian_filter(a[..., ch] * inv, 14) for ch in range(3)], -1
    )
    den = ndimage.gaussian_filter(inv, 14)[..., None] + 1e-3
    bg = a[..., :3] * inv[..., None] + (num / den) * m[..., None]

    def mk(rgb, alpha):
        x = np.dstack([np.clip(rgb, 0, 255) * alpha[..., None], alpha * 255])
        return skia.Image.fromarray(
            np.ascontiguousarray(x.astype(np.uint8)),
            colorType=skia.kRGBA_8888_ColorType,
            alphaType=skia.kPremul_AlphaType,
        )

    one = np.ones_like(m)
    fl = a[..., :3]
    for _ in range(3):  # painterly: edge-preserving smoothing keeps the yellow lip, drops photo texture
        fl = np.stack([ndimage.median_filter(fl[..., ch], 9) for ch in range(3)], -1)
    fl = np.stack([ndimage.gaussian_filter(fl[..., ch], 1.2) for ch in range(3)], -1)
    ms = ndimage.binary_fill_holes(ndimage.binary_closing(m > 0.5, iterations=6))  # solid petal shapes
    ms = ndimage.gaussian_filter(ms.astype(np.float32), 3.0)
    soft = (
        np.stack([ndimage.gaussian_filter(bg[..., ch], 10) for ch in range(3)], -1)
        * 0.85
    )  # painted backdrop
    return mk(a[..., :3], m), mk(bg, one), mk(fl, ms), mk(soft, one)


IMG = pv.IM_L
FG, BGIMG, FG_S, BG_S = _split_photo()


def draw_photo(c, v, t, a, styl=False):
    if a <= 0.003:
        return
    x0, y0 = v.s((-0.5, -0.75))
    x1, y1 = v.s((0.5, 0.75))
    ph = math.sin(0.45 * t)

    def rect(sc, dx, dy):
        cx, cy = W / 2, H / 2
        return skia.Rect.MakeLTRB(
            cx + (x0 - cx) * sc + dx,
            cy + (y0 - cy) * sc + dy,
            cx + (x1 - cx) * sc + dx,
            cy + (y1 - cy) * sc + dy,
        )

    fg, bg = (FG_S, BG_S) if styl else (FG, BGIMG)
    pb = pv.paint(WHITE, a)
    if not styl:
        pb.setImageFilter(skia.ImageFilters.Blur(1.4, 1.4))
    c.drawImageRect(bg, rect(1.015 + 0.006 * ph, -5 * ph, -3 * ph), SAMP, pb)
    c.drawImageRect(fg, rect(1.0, 4 * ph, 2 * ph), SAMP, pv.paint(WHITE, a))


def draw_tag(c, v, t, a):
    if a <= 0:
        return
    x, y = v.s(TAG)
    x += 4 * math.sin(0.45 * t)
    sc = v.z
    if sc < 0.05 or sc > 30:
        return
    c.save()
    c.translate(x, y)
    c.scale(sc, sc)
    c.rotate(5 * math.exp(-0.8 * t) * math.sin(4 * t))
    wv, h0 = 420, 190
    c.drawLine(0, -70, 0, 50, stroke(CREAM, a, 3))
    path = skia.Path()
    pts = [
        (-wv / 2 + 30, 50),
        (wv / 2 - 30, 50),
        (wv / 2, 80),
        (wv / 2, 50 + h0),
        (-wv / 2, 50 + h0),
        (-wv / 2, 80),
    ]
    path.addPoly(pts, True)
    c.save()
    c.translate(0, 8)
    c.drawPath(path, glowp(0xFF000000, 0.45 * a, 10))
    c.restore()
    p = pv.paint(CREAM, a)
    p.setShader(
        skia.GradientShader.MakeLinear(
            [(0, 50), (0, 50 + h0)], [0xFFFBF3E4, 0xFFEADCC3]
        )
    )
    c.drawPath(path, p)
    c.drawCircle(0, 68, 8, pv.paint(BG, a))
    say(c, "LABEL", 0, 118, 28, "Black", 0xFF5A4A3A, a, own=True)
    say(c, "*P. aphrodite*", 0, 166, 44, "Bold", 0xFF2A1F14, a, own=True)
    say(c, "public DNA sample", 0, 210, 28, "Regular", 0xFF5A4A3A, a, own=True)
    c.restore()


# ---------------------------------------------------------------- bud and cells
BW, BH, BROT = 0.0125, 0.019, -8.0


def bud_path(v, grow=1.0):
    p = skia.Path()
    p.moveTo(0, -1)
    p.cubicTo(0.55, -0.85, 1.0, -0.1, 0.85, 0.45)
    p.cubicTo(0.7, 0.95, -0.7, 0.95, -0.85, 0.45)
    p.cubicTo(-1.0, -0.1, -0.55, -0.85, 0, -1)
    sx, sy = v.s(BUD)
    m = skia.Matrix()
    m.setScale(BW * v.k * grow, BH * v.k * grow)
    m.postRotate(BROT)
    m.postTranslate(sx, sy)
    p.transform(m)
    return p


def draw_bud(c, v, a):
    if a <= 0:
        return
    sx, sy = v.s(BUD)
    r = BH * v.k
    c.drawPath(bud_path(v, 1.12), glowp(0xFFDDE59A, 0.35 * a, max(1, r * 0.12)))
    p = pv.paint(WHITE, a)
    p.setShader(
        radial(
            sx - 0.3 * BW * v.k,
            sy - 0.35 * r,
            r * 1.35,
            [0xFFEFF0B0, 0xFFC2CE72, 0xFF7C8E3A],
            [0.0, 0.55, 1.0],
        )
    )
    c.drawPath(bud_path(v), p)
    for dx in (-0.35, 0.0, 0.35):
        q = skia.Path()
        q.moveTo(sx + dx * 0.3 * BW * v.k, sy - 0.9 * r)
        q.quadTo(sx + dx * BW * v.k, sy, sx + dx * 0.8 * BW * v.k, sy + 0.8 * r)
        c.drawPath(q, stroke(0xFF6E8034, 0.35 * a, max(1.0, r * 0.02)))


def hexpts(cx, cy, r):
    return [
        (cx + r * math.cos(PI / 6 + k * PI / 3), cy + r * math.sin(PI / 6 + k * PI / 3))
        for k in range(6)
    ]


_CELLRNG = {}


def cell_content(i, j):
    if (i, j) not in _CELLRNG:
        R = random.Random(i * 7919 + j * 104729)
        chl = []
        for _ in range(9):
            for _ in range(30):
                a, rr = R.uniform(0, 2 * PI), R.uniform(0.25, 0.68)
                x, y = rr * math.cos(a), rr * math.sin(a)
                if math.hypot(x + 0.33, y + 0.17) > 0.38 and all(
                    math.hypot(x - u, y - w) > 0.25 for u, w, _ in chl
                ):
                    if (i, j) == (0, 0) and math.hypot(x - 0.35, y - 0.233) < 0.3:
                        continue
                    chl.append((x, y, R.uniform(0, 180)))
                    break
        _CELLRNG[(i, j)] = dict(
            chl=chl, jit=R.uniform(0.96, 1.0), tone=R.uniform(-0.06, 0.06)
        )
    return _CELLRNG[(i, j)]


def _noise_image():
    import numpy as np
    from scipy import ndimage

    n = np.random.default_rng(3).random((256, 256))
    n = ndimage.gaussian_filter(n, 1.2, mode="wrap") + 0.5 * ndimage.gaussian_filter(
        n, 5, mode="wrap"
    )
    n = (n - n.min()) / (n.max() - n.min())
    g = (90 + 76 * n).astype(np.uint8)
    a = np.dstack([g, g, g, np.full_like(g, 255)])
    return skia.Image.fromarray(
        np.ascontiguousarray(a), colorType=skia.kRGBA_8888_ColorType
    )


NOISE = _noise_image()
CORNER = {}


def draw_one_cell(c, v, t, sx, sy, r, a, cc, target):
    base = mix(0xFFD4E6A6, 0xFFB7D37E, 0.5 + cc["tone"] * 5)
    path = skia.Path()
    path.addPoly(hexpts(sx, sy, r * 0.97), True)
    p = pv.paint(base, a)
    if r > 10:
        p.setShader(
            radial(
                sx - 0.25 * r,
                sy - 0.3 * r,
                1.25 * r,
                [mix(base, 0xFFFFFFFF, 0.3), base, mix(base, 0xFF6F9049, 0.4)],
                [0.0, 0.55, 1.0],
            )
        )
        p.setAlphaf(a)
        p.setPathEffect(skia.CornerPathEffect.Make(r * 0.12))
    c.drawPath(path, p)
    if r > 25:
        w = stroke(0xFF4E6E35, a, max(1.0, r * 0.05))
        w.setPathEffect(skia.CornerPathEffect.Make(r * 0.12))
        c.drawPath(path, w)
        w2 = stroke(0xFFE8F2C8, 0.35 * a, max(0.8, r * 0.012))
        inner = skia.Path()
        inner.addPoly(hexpts(sx, sy, r * 0.92), True)
        w2.setPathEffect(skia.CornerPathEffect.Make(r * 0.12))
        c.drawPath(inner, w2)
        nx, ny, nr = sx - 0.33 * r, sy - 0.17 * r, 0.27 * r
        np_ = pv.paint(WHITE, a * 0.95)
        np_.setShader(
            radial(
                nx - 0.3 * nr,
                ny - 0.35 * nr,
                1.2 * nr,
                [0xFFD9C7F0, 0xFFB59BD8, 0xFF8A6DB5],
                [0, 0.6, 1],
            )
        )
        c.drawCircle(nx, ny, nr, np_)
        c.drawCircle(
            nx + 0.05 * nr, ny + 0.05 * nr, 0.37 * nr, pv.paint(0xFF7A5BA8, a * 0.9)
        )
        for u, w_, rot in cc["chl"]:
            x, y = sx + u * r, sy + w_ * r
            draw_ellipse(c, x, y, 0.135 * r, 0.08 * r, rot, pv.paint(0xFF3E8A44, a))
            draw_ellipse(
                c,
                x - 0.01 * r,
                y - 0.012 * r,
                0.11 * r,
                0.058 * r,
                rot,
                pv.paint(GREEN, a),
            )
            draw_ellipse(
                c,
                x - 0.03 * r,
                y - 0.03 * r,
                0.04 * r,
                0.018 * r,
                rot,
                pv.paint(0xFFB6EAA0, a * 0.7),
            )
    elif r > 4:
        for u, w_, rot in cc["chl"][:5]:
            c.drawCircle(sx + u * r, sy + w_ * r, 0.1 * r, pv.paint(GREEN, a))
    if target:
        draw_chloroplast(c, v, t, a, 0.9 * ta(t, "chl"))


def draw_cells(c, v, t, alpha):
    if alpha <= 0 or v.z > 2.5e5:
        return
    k = v.k
    rpx = RC * k
    dx, dy = math.sqrt(3) * RC, 1.5 * RC
    x0w, x1w = v.cx - W / 2 / k, v.cx + W / 2 / k
    y0w, y1w = v.cy - H / 2 / k, v.cy + H / 2 / k
    j0, j1 = (
        int(math.floor((y0w - BUD[1]) / dy)) - 1,
        int(math.ceil((y1w - BUD[1]) / dy)) + 1,
    )
    disc = 0.03
    cells = []
    for j in range(max(j0, -60), min(j1, 60) + 1):
        off = (j % 2) * dx / 2
        i0 = int(math.floor((x0w - BUD[0] - off) / dx)) - 1
        i1 = int(math.ceil((x1w - BUD[0] - off) / dx)) + 1
        for i in range(max(i0, -60), min(i1, 60) + 1):
            wx, wy = BUD[0] + i * dx + off, BUD[1] + j * dy
            if math.hypot(wx - BUD[0], wy - BUD[1]) > disc:
                continue
            sx, sy = v.s((wx, wy))
            if sx < -rpx or sx > W + rpx or sy < -rpx or sy > H + rpx:
                continue
            cc = cell_content(i, j)
            cells.append((sx, sy, rpx * cc["jit"], cc, (i, j) == (0, 0)))
    c.save()
    if v.z < 400:
        c.clipPath(bud_path(v, 1 + 2.5 * lz(v.z, 25, 90)), skia.ClipOp.kIntersect, True)
    sig = clamp(
        (rpx - 380) / 140, 0, 4.0
    )  # depth of field: neighbours soften as the focal cell fills the frame
    if sig > 0.3:
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(sig, sig)))
    for sx, sy, r, cc, tgt in cells:
        if not tgt:
            draw_one_cell(c, v, t, sx, sy, r, alpha, cc, False)
    if sig > 0.3:
        c.restore()
    for sx, sy, r, cc, tgt in cells:
        if tgt:
            draw_one_cell(c, v, t, sx, sy, r, alpha, cc, True)
    if v.z < 3000:
        m = skia.Matrix()
        m.setScale(rpx / 70, rpx / 70)
        bx, by = v.s(BUD)
        m.postTranslate(bx, by)
        npaint = skia.Paint(
            Shader=NOISE.makeShader(
                skia.TileMode.kRepeat, skia.TileMode.kRepeat, SAMP, m
            )
        )
        npaint.setBlendMode(skia.BlendMode.kOverlay)
        npaint.setAlphaf(0.28 * alpha)
        c.drawRect(skia.Rect.MakeWH(W, H), npaint)
    c.restore()


GRANA = [
    (
        random.Random(5 + n).uniform(-0.75, 0.75),
        random.Random(50 + n).uniform(-0.6, 0.6),
    )
    for n in range(40)
]
GRANA = [
    (x, y)
    for x, y in GRANA
    if x * x + y * y / 0.49 < 0.55 and math.hypot(x / 0.75, y / 0.75) > 0.45
][:14]
LAMELLAE = sorted(
    {
        tuple(
            sorted(
                (
                    i,
                    min(
                        (j for j in range(len(GRANA)) if j != i),
                        key=lambda j: math.dist(GRANA[i], GRANA[j]),
                    ),
                )
            )
        )
        for i in range(len(GRANA))
    }
)


def draw_chloroplast(c, v, t, a, pulse=0.0):
    sx, sy = v.s(CHL)
    ax, bx = CHA * v.k, CHB * v.k
    if ax < 3:
        return
    inside = lz(v.z, 2500, 9000)
    c.save()
    c.translate(sx, sy)
    c.rotate(CHROT)
    if inside < 1:
        c.drawOval(
            skia.Rect.MakeLTRB(-ax * 1.12, -bx * 1.16, ax * 1.12, bx * 1.16),
            glowp(0xFF8BE07A, 0.45 * a * (1 - inside), max(1, ax * 0.12)),
        )
    body = pv.paint(WHITE, a)
    body.setShader(
        radial(
            -0.3 * ax,
            -0.35 * bx,
            1.25 * ax,
            [
                mix(0xFF9EDC86, 0xFF1A4A3C, inside),
                mix(0xFF4FA64F, STROMA, inside),
                mix(0xFF2C6E35, 0xFF0B241F, inside),
            ],
            [0.0, 0.55, 1.0],
        )
    )
    c.drawOval(skia.Rect.MakeLTRB(-ax, -bx, ax, bx), body)
    c.drawOval(
        skia.Rect.MakeLTRB(-ax, -bx, ax, bx),
        stroke(0xFFB3E68E, a, max(1.5, ax * 0.025)),
    )
    c.drawOval(
        skia.Rect.MakeLTRB(-ax * 0.955, -bx * 0.93, ax * 0.955, bx * 0.93),
        stroke(0xFF8CCB6E, 0.6 * a, max(1.0, ax * 0.012)),
    )
    if ax > 25 and inside < 0.98:
        a = a * (1 - inside)
        lam = stroke(mix(0xFF3F8C46, 0xFF214F44, inside), 0.7 * a, max(0.8, ax * 0.008))
        for i, j in LAMELLAE:
            c.drawLine(
                GRANA[i][0] * ax,
                GRANA[i][1] * bx,
                GRANA[j][0] * ax,
                GRANA[j][1] * bx,
                lam,
            )
        disc = pv.paint(mix(0xFF2E7A3A, 0xFF1D5040, inside), a)
        hi = stroke(
            mix(0xFF8FD27C, 0xFF3F7F64, inside),
            0.8 * a,
            max(0.6, ax * 0.005),
            cap=skia.Paint.kButt_Cap,
        )
        for gx, gy in GRANA:
            for q in range(5):
                x, y = gx * ax - 0.08 * ax, gy * bx - 0.11 * bx + q * 0.045 * bx
                c.drawRoundRect(
                    skia.Rect.MakeXYWH(x, y, 0.16 * ax, 0.032 * bx),
                    0.016 * ax,
                    0.016 * ax,
                    disc,
                )
                c.drawLine(
                    x + 0.012 * ax, y + 0.004 * bx, x + 0.148 * ax, y + 0.004 * bx, hi
                )
    if pulse > 0:
        c.drawOval(
            skia.Rect.MakeLTRB(-ax * 1.25, -bx * 1.35, ax * 1.25, bx * 1.35),
            stroke(TEAL, a * pulse, 5, 2),
        )
    c.restore()


# ---------------------------------------------------------------- lineage glimpse (in screen px around the chloroplast)
# ---------------------------------------------------------------- lineage glimpse (screen px around the chloroplast)
def draw_ghost(c, v, t):
    TG = T_GHOST
    g = seg(t, TG - 0.3, TG + 0.2) * (1 - seg(t, T_HOLD - 0.1, T_HOLD + 0.5))
    dim = seg(t, TG - 0.3, TG + 0.2) * (1 - seg(t, T_HOLD + 0.9, T_HOLD + 1.4))
    if dim <= 0:
        return
    vg = pv.paint(WHITE, 0.7 * dim)
    vg.setShader(radial(W / 2, H * 0.45, 900, [0xCC0D0A1A, 0xF20D0A1A], [0.3, 1.0]))
    c.drawRect(skia.Rect.MakeWH(W, H), vg)
    cx, cy = v.s(CHL)
    pulse = seg(t, TG + 2.3, TG + 2.6) * (1 - seg(t, TG + 2.9, TG + 3.6))
    draw_chloroplast(c, v, t, 1.0, pulse)
    if g <= 0:
        return
    mom, pol, seed = (cx - 270, cy - 500), (cx + 270, cy - 500), (cx, cy - 250)
    for o in (mom, pol):
        c.drawCircle(o[0], o[1], 150, glowp(CREAM, 0.12 * g, 40))
    pv.orchid(c, mom[0], mom[1], 118, CREAM, 0.55 * g)
    pv.orchid(c, pol[0], pol[1], 118, CREAM, 0.55 * g)
    for x, y in ((-30, -20), (25, 15), (-10, 30)):
        c.drawCircle(mom[0] + x, mom[1] + y, 14, glowp(0xFF8BE07A, 0.6 * g, 5))
        c.drawCircle(mom[0] + x, mom[1] + y, 9, pv.paint(GREEN, g))

    def qpath(a0):
        return (a0[0], a0[1] + 100), (a0[0], seed[1] - 40), (seed[0], seed[1] - 30)

    def qpt(a0, k):
        (x0, y0), (x1, y1), (x2, y2) = qpath(a0)
        return (
            (1 - k) ** 2 * x0 + 2 * (1 - k) * k * x1 + k * k * x2,
            (1 - k) ** 2 * y0 + 2 * (1 - k) * k * y1 + k * k * y2,
        )

    for a0 in (mom, pol):
        (x0, y0), (x1, y1), (x2, y2) = qpath(a0)
        path = skia.Path()
        path.moveTo(x0, y0)
        path.quadTo(x1, y1, x2, y2)
        c.drawPath(path, stroke(CREAM, 0.55 * g, 3))
    c.drawLine(
        seed[0], seed[1] + 30, cx, cy - CHB * v.k - 12, stroke(CREAM, 0.55 * g, 3)
    )
    sk = seg(t, TG + 1.1, TG + 1.6)
    sp = pv.paint(WHITE, g)
    sp.setShader(
        radial(
            seed[0] - 8,
            seed[1] - 6,
            40,
            [mix(0xFFB8A878, 0xFFE9D59A, sk), mix(0xFF8A7A5A, 0xFFC9B27A, sk)],
        )
    )
    draw_ellipse(
        c, seed[0], seed[1], 34 * (1 + 0.15 * sk), 22 * (1 + 0.15 * sk), -20, sp
    )

    def dot(x, y, r, col, al):
        c.drawCircle(x, y, r * 1.8, glowp(col, 0.5 * al, r * 0.8))
        c.drawCircle(x, y, r, pv.paint(col, al))

    for n in range(3):
        k = seg(t, TG + 0.3 + 0.2 * n, TG + 1.3 + 0.2 * n)
        if 0 < k < 1:
            dot(*qpt(mom, k), 9, 0xFF7FD67A, g)
    k = seg(t, TG + 0.3, TG + 1.4)
    if 0 < k < 1:
        x, y = qpt(pol, k)
        dot(x, y, 20, AMBER, 0.85 * g)
        c.drawCircle(x, y, 7, pv.paint(PINK, g))
    for n, (ox, oy) in enumerate(
        ((-14, -10), (12, 9))
    ):  # the pollen's chloroplasts drop away
        kd = seg(t, TG + 0.6 + 0.1 * n, TG + 1.9 + 0.1 * n)
        x, y = qpt(pol, min(seg(t, TG + 0.3, TG + 1.4), 0.32 + 0.05 * n))
        if seg(t, TG + 0.3, TG + 0.35) > 0:
            x, y = x + ox + 30 * kd, y + oy + 120 * kd
            dot(x, y, 10, 0xFF8BE07A, g * (1 - kd))
            c.drawCircle(x, y, 10, stroke(WHITE, g * (1 - kd), 2))
    k = seg(t, TG + 1.5, TG + 2.4)
    if 0 < k < 1:
        dot(seed[0], lerp(seed[1] + 30, cy - CHB * v.k, k), 10, 0xFF7FD67A, g)
    tag(c, t, "mom", mom[0], mom[1] - 150, CREAM, "Bold", g)
    tag(c, t, "pol", pol[0], pol[1] - 150, CREAM, "Bold", g)
    fx, fy = qpt(pol, 0.345)
    fx, fy = fx + 29, fy + 120  # where the pollen's chloroplasts fade out
    la = g * ta(t, "notp")
    if la > 0:
        c.drawLine(fx, fy + 8, fx + 28, fy + 46, stroke(AMBER, 0.9 * la, 2.5))
        c.drawCircle(fx, fy, 7, stroke(AMBER, 0.9 * la, 2.5))
    tag(c, t, "notp", fx + 30, fy + 84, AMBER, "Bold", g)


# ---------------------------------------------------------------- ring genome and reads
RNG = random.Random(11)
READS = []
for n in range(150):
    th = -PI / 2 + RNG.uniform(-0.08, 0.08) if n < 30 else RNG.uniform(-PI, PI)
    READS.append(
        dict(
            th=th,
            span=RNG.uniform(0.05, 0.09),
            t=RNG.uniform(RD - 1.0, RD + 2.85),
            dir=RNG.uniform(-0.6, 0.6),
            lane=0,
        )
    )
READS.sort(key=lambda r: r["t"])
for i, r in enumerate(READS):  # greedy lanes so arcs don't overlap
    used = {
        q["lane"]
        for q in READS[:i]
        if abs(math.remainder(q["th"] - r["th"], 2 * PI)) < (q["span"] + r["span"]) / 2
    }
    r["lane"] = min(set(range(40)) - used)
JUNK = [
    dict(
        th=RNG.uniform(-PI, PI),
        t=RNG.uniform(RD - 0.8, RD + 3.1),
        d=RNG.uniform(-0.5, 0.5),
    )
    for _ in range(60)
]


def theta(bp):
    return -PI / 2 + 2 * PI * (bp - KBP) / GLEN


def ring_strokes(c, draw, sw, a):
    """Lit ribbon: glow, body, specular core, second strand."""
    draw(0, stroke(0xFFFFE9C4, 0.35 * a, sw * 2.4, sw * 1.2))
    draw(0, stroke(0xFFB9A57E, a, sw))
    draw(-sw * 0.18, stroke(0xFFFFF7E6, 0.95 * a, sw * 0.34))
    draw(-sw * 1.55, stroke(CREAM, 0.55 * a, max(1.0, sw * 0.28)))


def draw_ring(c, v, t, a):
    if a <= 0:
        return
    rx, ry = v.s(RING)
    R = RR * v.k
    if R < 4:
        return
    sw = max(2.0, min(14.0, R * 0.025))
    if R < 20000:
        ring_strokes(c, lambda d, p: c.drawCircle(rx, ry, R + d, p), sw, a)
    else:
        ring_strokes(
            c,
            lambda d, p: c.drawLine(rx - 4000, ry - R - d, rx + 4000, ry - R - d, p),
            sw,
            a,
        )
    sa = a * seg(t, T_RHOLD - 0.4, T_RHOLD + 0.4)
    if sa > 0 and R < 20000:
        p1, p2 = (
            stroke(CREAM, sa * 0.35, 1.5, cap=skia.Paint.kButt_Cap),
            stroke(AMBER, sa, 2.5, cap=skia.Paint.kButt_Cap),
        )
        for bp in ALL_SITES[::3]:
            th = theta(bp)
            c.drawLine(
                rx + (R + sw) * math.cos(th),
                ry + (R + sw) * math.sin(th),
                rx + (R + sw + 8) * math.cos(th),
                ry + (R + sw + 8) * math.sin(th),
                p1,
            )
        for bp in COV:
            th = theta(bp)
            c.drawLine(
                rx + (R + sw) * math.cos(th),
                ry + (R + sw) * math.sin(th),
                rx + (R + sw + 18) * math.cos(th),
                ry + (R + sw + 18) * math.sin(th),
                p2,
            )


def capsule(c, x0, y0, x1, y1, col, a, w=6.0, glow=True):
    if glow:
        c.drawLine(x0, y0, x1, y1, stroke(col, 0.55 * a, w * 2.2, w * 0.9))
    c.drawLine(x0, y0, x1, y1, stroke(col, a, w))
    c.drawLine(x0, y0, x1, y1, stroke(0xFFFFFFFF, 0.5 * a, w * 0.3))


def draw_reads(c, v, t, a):
    if a <= 0 or t < RD - 1.8:
        return
    rx, ry = v.s(RING)
    R = RR * v.k
    sw = max(2.0, min(14.0, R * 0.025))
    for r in READS:
        k = seg(t, r["t"] - 0.7, r["t"])
        if k <= 0:
            continue
        rad = R - sw * 2.2 - r["lane"] * 7
        th = r["th"]
        if k < 1:
            L = r["span"] * rad
            for lag, al in ((0.16, 0.18), (0.08, 0.35), (0.0, 1.0)):  # comet trail
                kk = max(0.0, k - lag)
                dist = lerp(1500, rad, kk)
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
                    a * k * al,
                    6 if al == 1 else 4,
                    al == 1.0,
                )
        else:
            fl = 1 - seg(t, r["t"], r["t"] + 0.35)
            col = mix(TEAL, WHITE, fl * 0.7)
            if rad * r["span"] > 3000:
                if abs(math.remainder(th + PI / 2, 2 * PI)) > 0.2:
                    continue
                a0, a1 = th - r["span"] / 2, th + r["span"] / 2
                capsule(
                    c,
                    rx + rad * math.cos(a0),
                    ry + rad * math.sin(a0),
                    rx + rad * math.cos(a1),
                    ry + rad * math.sin(a1),
                    col,
                    a,
                    5,
                )
                continue
            path = skia.Path()
            path.addArc(
                skia.Rect.MakeLTRB(rx - rad, ry - rad, rx + rad, ry + rad),
                math.degrees(th - r["span"] / 2),
                math.degrees(r["span"]),
            )
            c.drawPath(path, stroke(col, 0.5 * a, 10 + 4 * fl, 4))
            c.drawPath(path, stroke(col, a, 5 + 3 * fl))
    for j in JUNK:
        k = (t - (j["t"] - 0.8)) / 1.8
        if 0 < k < 1:
            th = j["th"]
            dist = (
                1500 - 1500 * k * 1.25
                if k < 0.55
                else lerp(1500 - 1500 * 0.6875, 1600, (k - 0.55) / 0.45)
            )
            tt = th + j["d"] * k
            x, y = rx + dist * math.cos(tt), ry + dist * math.sin(tt)
            L = 0.07 * R
            dx, dy = -math.sin(tt) * L / 2, math.cos(tt) * L / 2
            capsule(
                c, x - dx, y - dy, x + dx, y + dy, GRAY, a * math.sin(PI * k), 5, False
            )


# ---------------------------------------------------------------- letters: strand, read columns, reference rows, scoreboard
COLS = {"A": 0xFF6CCB7A, "C": 0xFF6FA8F5, "G": 0xFFF2C14E, "T": 0xFFF07A7A}
SLOT = [250 + i * 136 for i in range(6)]
TILE, STEP, TOP = 30, 32, 44
BY = TOP + 13 * STEP + 30  # first reference row
REFS = ["aphrodite", "pulcherrima", "equestris"]
BAR0, BARMAX, BSTEP = 214, 520, 34


def draw_strip(c, v, t, a_strand, a):
    if a_strand <= 0:
        return
    kx, ky = v.s(KPT)
    s = v.z / ZH
    pxbp = 4.0 * s

    def X(bp):
        return kx + (bp - KBP) * pxbp

    def Y(dy):
        return ky + dy * s

    def SX(x):
        return kx + (x - 540) * s

    lo, hi = int(KBP - (kx + 50) / pxbp), int(KBP + (W - kx + 50) / pxbp)
    if pxbp > 0.6:
        hgt = max(16 * s, 12)
        c.drawRect(
            skia.Rect.MakeLTRB(0, ky - hgt / 2 - 6, W, ky + hgt / 2 + 6),
            glowp(0xFFFFE9C4, 0.25 * a_strand, 8),
        )
        for bp in range(max(0, lo), min(GLEN, hi)):
            c.drawRect(
                skia.Rect.MakeXYWH(X(bp), ky - hgt / 2, max(0.8, pxbp - 0.8), hgt),
                pv.paint(COLS[SEQ[bp]], a_strand * 0.9),
            )
        c.drawRect(
            skia.Rect.MakeLTRB(0, ky - hgt / 2, W, ky - hgt / 2 + hgt * 0.3),
            pv.paint(WHITE, 0.18 * a_strand),
        )
    sa = a_strand * seg(t, T_K - 1.1, T_K - 0.4)
    for bp in ALL_SITES:
        if lo <= bp <= hi:
            c.drawLine(
                X(bp),
                Y(-22),
                X(bp),
                Y(-12),
                stroke(CREAM, sa * 0.6, 2 * s, cap=skia.Paint.kButt_Cap),
            )
    for bp in COV:
        if lo <= bp <= hi:
            path = skia.Path()
            path.addPoly(
                [(X(bp), Y(-12)), (X(bp) - 8 * s, Y(-28)), (X(bp) + 8 * s, Y(-28))],
                True,
            )
            c.drawPath(path, pv.paint(AMBER, sa))
    if a <= 0:
        return
    colk = [seg(t, T_K - 0.7 + 0.45 * i, T_K - 0.4 + 0.45 * i) for i in range(6)]
    vote_row, vote_k = None, 0.0
    for r in range(3):
        k0 = T_VOTE + 0.8 * r
        if k0 <= t < k0 + 0.8:
            vote_row, vote_k = r, (t - k0) / 0.8
    for i, (p, ap, pu, eq, rl, n) in enumerate(SITES6):
        if colk[i] <= 0:
            continue
        sx = SX(SLOT[i])
        c.drawLine(
            X(p), Y(-12), sx, Y(TOP - 10), stroke(AMBER, a * colk[i] * 0.8, 2 * s)
        )
        for j in range(n):
            kj = seg(
                t, T_K - 0.7 + 0.45 * i + 0.03 * j, T_K - 0.35 + 0.45 * i + 0.03 * j
            )
            if kj <= 0:
                continue
            y = Y(TOP + j * STEP) - (1 - back(kj)) * 40 * s
            col, glow = CREAM, 0.0
            if vote_row is not None and rl != (ap, pu, eq)[vote_row]:
                glow = math.sin(PI * min(1, vote_k * 1.6)) if vote_k < 0.62 else 0
                col = mix(CREAM, PINK, glow)
            rect = skia.Rect.MakeXYWH(sx - TILE / 2 * s, y, TILE * s, TILE * s)
            shadow_rrect(c, rect, 5 * s, 0.45 * a * kj)
            if glow > 0:
                c.drawRRect(
                    skia.RRect.MakeRectXY(rect, 5 * s, 5 * s),
                    glowp(PINK, 0.6 * a * kj * glow, 6),
                )
            tp = pv.paint(WHITE, a * kj)
            tp.setShader(
                skia.GradientShader.MakeLinear(
                    [(0, y), (0, y + TILE * s)], [mix(col, WHITE, 0.25), col]
                )
            )
            c.drawRRect(skia.RRect.MakeRectXY(rect, 5 * s, 5 * s), tp)
            say(
                c,
                rl,
                sx,
                y + 24 * s,
                S_XS * s,
                "Black",
                0xFF2A1F14,
                a * kj,
                shadow=False,
                maxw=999,
            )
    rowk = seg(t, T_ROWS, T_ROWS + 0.5)
    for r, name in enumerate(REFS):
        if rowk <= 0:
            break
        y = Y(BY + 42 * r)
        al = a * rowk
        say(
            c,
            f"*{name}*",
            SX(222) - 30 * (1 - rowk),
            y + 11 * s,
            S_S * s,
            "Bold",
            PINK if vote_row == 0 and r == 0 else WHITE,
            al,
            align="right",
        )
        for i, site in enumerate(SITES6):
            L = site[1 + r]
            sx = SX(SLOT[i])
            done = t >= T_VOTE + 0.8 * r + 0.4
            fill = (GREEN if site[4] == L else PINK) if done else 0xFF3A3256
            rect = skia.Rect.MakeXYWH(sx - 17 * s, y - 17 * s, 34 * s, 34 * s)
            shadow_rrect(c, rect, 6 * s, 0.4 * al)
            c.drawRRect(
                skia.RRect.MakeRectXY(rect, 6 * s, 6 * s),
                pv.paint(fill, al * (0.92 if done else 1)),
            )
            say(c, L, sx, y + 10 * s, S_XS * s, "Black", WHITE, al, maxw=999)
    hb = Y(BY + 140)
    say(
        c, T("hdr"), SX(40), hb, S_S * s, "Black", WHITE, a * ta(t, "hdr"), align="left"
    )
    say(
        c,
        T("more"),
        SX(960),
        hb,
        S_XS * s,
        "Regular",
        MUTED,
        a * ta(t, "more"),
        align="right",
    )
    grow = seg(t, T_RAIN, T_NUM - 0.1)
    verdict = seg(t, TX["verdict"][0], TX["verdict"][0] + 0.4)
    for b, (name, pct) in enumerate(SCORES):
        yb = Y(BY + 175 + b * BSTEP)
        early = name in REFS
        rk = (
            seg(t, T_VOTE, T_VOTE + 0.4)
            if early
            else seg(t, T_RAIN - 0.2, T_RAIN + 0.3)
        )
        if rk <= 0:
            continue
        al = a * rk
        part = 0.0
        if early:
            r = REFS.index(name)
            nd = sum(n for (p, *x, rl, n) in SITES6 if rl != x[r])
            part = seg(t, T_VOTE + 0.8 * r + 0.25, T_VOTE + 0.8 * r + 0.8) * (
                0.35 if nd else 0
            )
        L = BARMAX * pct / SCORES[-1][1] * (lerp(part, 1.0, grow) if early else grow)
        col = mix(WHITE, TEAL, verdict) if name == "pulcherrima" else WHITE
        say(
            c,
            f"*{name}*",
            SX(BAR0 - 12),
            yb + 10 * s,
            S_XS * s,
            "Bold",
            col,
            al,
            align="right",
        )
        if L > 0.5:
            rect = skia.Rect.MakeXYWH(SX(BAR0), yb - 12 * s, L * s, 24 * s)
            c.drawRRect(
                skia.RRect.MakeRectXY(rect, 6 * s, 6 * s), glowp(PINK, 0.35 * al, 6)
            )
            bp_ = pv.paint(WHITE, al)
            bp_.setShader(
                skia.GradientShader.MakeLinear(
                    [(SX(BAR0), 0), (SX(BAR0 + BARMAX), 0)], [0xFFD9407F, 0xFFFF8CC0]
                )
            )
            c.drawRRect(skia.RRect.MakeRectXY(rect, 6 * s, 6 * s), bp_)
            c.drawRect(
                skia.Rect.MakeXYWH(
                    SX(BAR0) + 4 * s, yb - 9 * s, max(0, L * s - 8 * s), 3 * s
                ),
                pv.paint(WHITE, 0.25 * al),
            )
        na = a * seg(t, T_NUM, T_NUM + 0.3)
        say(
            c,
            f"{pct:.1f}%",
            SX(BAR0 + L + 10),
            yb + 10 * s,
            S_XS * s,
            "Bold",
            col,
            na,
            align="left",
        )
        tagw = width(f"{pct:.1f}%", S_XS * s, "Bold")
        if name in ("aphrodite", "pulcherrima"):
            say(
                c,
                "label" if name == "aphrodite" else "closest",
                SX(BAR0 + L + 26) + tagw,
                yb + 10 * s,
                S_XS * s,
                "Black",
                PINK if name == "aphrodite" else TEAL,
                na * verdict,
                align="left",
            )
    for r in range(3):  # disagreeing letters fly into their reference's bar
        k0 = T_VOTE + 0.8 * r + 0.15
        bidx = [x[0] for x in SCORES].index(REFS[r])
        tgt = (SX(BAR0 + 30), Y(BY + 175 + bidx * BSTEP))
        m = 0
        for i, (p, ap, pu, eq, rl, n) in enumerate(SITES6):
            if rl == (ap, pu, eq)[r]:
                continue
            for j in range(n):
                kk = seg(t, k0 + 0.004 * m, k0 + 0.45 + 0.004 * m)
                m += 1
                if 0 < kk < 1:
                    x = lerp(SX(SLOT[i]), tgt[0] + 40 * math.sin(m), kk)
                    y = (
                        lerp(Y(TOP + j * STEP + 16), tgt[1], kk)
                        - 120 * math.sin(PI * kk) * s
                    )
                    c.drawCircle(x, y, 9 * s, glowp(PINK, 0.5 * a * (1 - kk * kk), 4))
                    c.drawRoundRect(
                        skia.Rect.MakeXYWH(x - 7 * s, y - 7 * s, 14 * s, 14 * s),
                        3 * s,
                        3 * s,
                        pv.paint(PINK, a * (1 - kk * kk)),
                    )
    R = random.Random(4)
    for q in range(160):  # rain from all the other sites
        t0 = R.uniform(T_RAIN - 0.1, T_NUM - 0.7)
        kk = seg(t, t0, t0 + 0.6)
        b = R.randrange(6)
        side = R.choice((-1, 1))
        y0r, xr = R.uniform(-40, 300), R.uniform(0, 200)
        if 0 < kk < 1:
            x0, y0 = W / 2 + side * 620, Y(y0r)
            x1, y1 = SX(BAR0 + 20 + xr), Y(BY + 175 + b * BSTEP)
            x, y = lerp(x0, x1, kk), lerp(y0, y1, kk)
            c.drawCircle(x, y, 7, glowp(PINK, 0.45 * a * (1 - kk * kk), 3))
            c.drawRoundRect(
                skia.Rect.MakeXYWH(x - 5, y - 5, 10, 10),
                3,
                3,
                pv.paint(PINK, a * (1 - kk * kk) * 0.9),
            )


# ---------------------------------------------------------------- field of samples
ORDER16 = {
    x["run"]: n
    for n, x in enumerate(
        sorted(
            (x for x in TILES if x["call"] == "MISMATCH"),
            key=lambda x: (FLAG[x["bp"]], x["run"] != SHOW, x["run"]),
        )
    )
}


def tour_focus(t):
    for i, (t0, _, _) in enumerate(TOUR):
        if t0 <= t < (TOUR[i + 1][0] if i < 2 else TOUR[2][2]):
            return list(FLAG)[i]
    return None


def draw_field(c, v, t, a):
    if a <= 0:
        return
    rg = seg(t, T_REGROUP, T_REGROUP + 1.2)
    gr = 0.5 * v.k * 0.88
    focus = tour_focus(t)
    sig_close = 5.0 * (lz(v.z, ZF2 * 1.3, ZC) if v.z > ZF2 * 1.3 else 0.0)
    fin = seg(t, TOUR[2][2], T_FIN)
    items = []
    for t_ in TILES:
        px, py = t_["p549"]
        col, al, rad = 0xFFE9E4F5, a, gr
        if t_["p355"] is None:  # set aside: gray out, sink a little, fade in place
            R = random.Random(zlib.crc32(t_["run"].encode()))
            kd = seg(
                t, T_DROP + 0.4 + R.uniform(0, 0.9), T_DROP + 1.3 + R.uniform(0, 0.9)
            )
            col = mix(0xFFE9E4F5, GRAY, seg(t, T_DROP - 0.2, T_DROP + 0.3))
            py += kd * 0.6
            al = a * (1 - kd)
            if al <= 0:
                continue
        else:
            px, py = lerp(px, t_["p355"][0], rg), lerp(py, t_["p355"][1], rg)
        mm = t_["call"] == "MISMATCH"
        if not mm:
            al *= 1 - 0.6 * fin
        sx, sy = v.s((px, py))
        if sx < -60 or sx > W + 60 or sy < -60 or sy > H + 60:
            continue
        spin, glow = 0.0, 0.0
        if mm:
            n = ORDER16[t_["run"]]
            k = seg(t, T_LIGHT + 0.07 * n, T_LIGHT + 0.45 + 0.07 * n)
            if k > 0:
                col = mix(col, PINK, k)
                rad = gr * (1 + 0.5 * math.sin(PI * k) + 0.15 * k)
                spin = (
                    360 * k
                )  # one full turn, so it lands as the same upright orchid glyph
                glow = k * (0.85 + 0.15 * math.sin(3.0 * t + n)) * (1 + 0.4 * fin)
        blur = (focus is not None and t_["bp"] != focus and sig_close > 0.3) or (
            fin > 0 and not mm
        )
        items.append((blur, sx, sy, rad, col, al, spin, glow, t_["run"] == SHOW))
    sig = max(sig_close if focus is not None else 0.0, 2.5 * fin)
    passes = (
        (True, False) if sig > 0.3 else (None,)
    )  # far clumps in a blurred layer, focus sharp on top
    for layer in passes:
        if layer:
            c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(sig, sig)))
        for blur, sx, sy, rad, col, al, spin, glow, show in items:
            if layer is not None and blur != layer:
                continue
            if glow > 0:
                c.drawCircle(sx, sy, gr * 1.7, glowp(PINK, 0.55 * al * glow, gr * 0.8))
            if show:
                c.drawCircle(
                    sx,
                    sy,
                    gr * 1.45,
                    stroke(TEAL, al * (1 - seg(t, T_DROP, T_DROP + 0.4)), 2.5),
                )
            pv.orchid(c, sx, sy, rad, col, al, spin)
        if layer:
            c.restore()
    for bp, idx in FLAG.items():
        la = a * ta(t, f"cal{idx}")
        if la <= 0:
            continue
        cx, cy = v.s(CEN355[bp])
        r = RAD355[bp] * v.k
        t0 = CALL[idx][0]
        y = 1010  # screen-fixed under the framed clump, so pans never drag the caption
        say(c, K(LABS[idx][0], t0), XC, y, S_S, "Black", WHITE, la, pill=PILL)
        say(c, K(LABS[idx][1], t0 + 0.15), XC, y + 48, S_S, "Bold", PINK, la, pill=PILL)


# ---------------------------------------------------------------- scene (one sub-frame): returns scene and text layers
PHOTO_A = [0.0]  # bloom backs off on the photo (white petals clip)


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
    z = v.z
    field_a = lz(z, 0.24, 0.12) if z < 0.24 else 0.0
    draw_field(c, v, t, field_a)
    if field_a > 0:  # scrim so top-band narration stays clean over the glyphs
        sp = skia.Paint(
            Shader=skia.GradientShader.MakeLinear(
                [(0, 0), (0, 380)], [0xF2140E26, 0xF2140E26, 0x00140E26], [0.0, 0.62, 1.0]
            )
        )
        sp.setAlphaf(field_a)
        c.drawRect(skia.Rect.MakeWH(W, 380), sp)
    photo_a = (lz(z, 0.12, 0.24) if z < 0.24 else 1.0) * (
        1 - lz(z, 1.3, 2.0) if z > 1.3 else 1.0
    )
    styl_a = lz(z, 1.3, 2.0) * (1 - lz(z, 14, 30)) if 1.3 < z < 30 else 0.0
    PHOTO_A[0] = max(PHOTO_A[0], photo_a, styl_a)
    if z > 0.12:
        draw_photo(c, v, t, styl_a, styl=True)
        draw_photo(c, v, t, photo_a)
        draw_tag(c, v, t, photo_a * (1 - lz(z, 1.205, 1.32)) if z > 1.205 else photo_a)
    if 1.6 < z < 400:
        draw_bud(c, v, lz(z, 1.9, 2.6))
    if z < 65:
        bx, by = v.s(BUD)
        ba = ta(t, "bud")
        if ba > 0:
            c.drawLine(bx + 26, by - 26, bx + 70, by - 70, stroke(WHITE, ba, 3))
            tag(c, t, "bud", bx + 62, by - 82, align="left")
    if z >= 13:
        draw_cells(c, v, t, lz(z, 13, 35))
        if z > 2.5e5:
            c.clear(STROMA)
    if z > 12:
        cx, cy = v.s(BUD)
        tag(c, t, "cell", cx, cy - RC * v.k * 0.7)
        sx, sy = v.s(CHL)
        tag(c, t, "chl", sx, sy + CHB * v.k + 62)
    draw_ghost(c, v, t)
    ring_a = lz(z, 2500, 7000) * (1 - lz(z, 6e5, 1.5e6)) if z > 2500 else 0.0
    draw_ring(c, v, t, ring_a)
    draw_reads(c, v, t, ring_a * (1 - seg(t, T_K - 0.5, T_K - 0.05)))
    strip_a = lz(z, 4e5, 1.2e6) if z > 4e5 else 0.0
    draw_strip(c, v, t, strip_a, strip_a * (1 - seg(t, T_OUT - 0.1, T_OUT + 0.45)))
    # narration, top band
    say(c, T("hook1"), XC, 105, S_H, "Black", WHITE, ta(t, "hook1"))
    say(c, T("hook2"), XC, 262, S_H, "Black", PINK, ta(t, "hook2"))
    narr(c, t, "names1")
    narr(c, t, "names2", y=TOPY + 52)
    narr(c, t, "ring1")
    narr(c, t, "ring2", face="Bold", y=TOPY + 52)
    y = narr(c, t, "reads", color=TEAL)
    narr(c, t, "snap", S_S, "Bold", y=y - 4)
    narr(c, t, "t1", face="Bold")
    narr(c, t, "t2", face="Bold")
    narr(c, t, "t2b", face="Bold")
    narr(c, t, "t3", face="Bold")
    y = narr(c, t, "verdict")
    narr(c, t, "rules", S_S, "Regular", MUTED, y=y - 4)
    narr(c, t, "back")
    narr(c, t, "n549")
    narr(c, t, "n355")
    y = narr(c, t, "n16", color=PINK)
    narr(c, t, "st3", S_S, "Bold", y=y - 4)
    narr(c, t, "blast", face="Bold", color=TEAL)
    narr(c, t, "cav", face="Bold")
    say(c, T("punch"), XC, TOPY + 14, S_H, "Black", PINK, ta(t, "punch"), maxw=860)
    tag(c, t, "drop", XC, 960, 0xFFD9D2EA, "Bold")
    ca = max(photo_a, styl_a) if z > 0.12 else 0.0
    if ca > 0:
        c.drawRect(
            skia.Rect.MakeXYWH(0, H - 96, W, 96), pv.paint(0xFF000000, 0.45 * ca)
        )
        say(c, T("credit"), W / 2, H - 56, S_XS, "Bold", WHITE, ca, maxw=1000)
        say(c, T("credit2"), W / 2, H - 20, S_XS, "Regular", 0xFFE0DAEA, ca, maxw=1000)
    TXT[0] = None
    rgba = skia.kRGBA_8888_ColorType
    return surf.makeImageSnapshot().toarray(
        colorType=rgba
    ), tsurf.makeImageSnapshot().toarray(
        colorType=rgba, alphaType=skia.kPremul_AlphaType
    )  # finish() wraps this layer as premultiplied; the default export is unpremultiplied


# ---------------------------------------------------------------- finishing: motion blur, bloom, grade, vignette, grain
NMAX = 24


def motion(t):
    """Sub-frames and shutter for frame time t: 180 degrees, shortened where streaks would band."""
    d = 0.5 / FPS
    (c0, z0), (c1, z1) = camera(max(0, t - d)), camera(min(T_END, t + d))
    px = (
        abs(math.log(z1 / z0)) * 700
        + math.hypot(c1[0] - c0[0], c1[1] - c0[1]) * (z0 + z1) / 2 * W
    )  # px per frame
    sh = 0.5
    n = int(clamp(math.ceil(px * sh / 4), 1, NMAX))
    if px * sh / n > 6:
        sh = n * 6 / px
    if RD - 1.8 < t < RD + 3.0:
        n = max(n, 3)  # reads in flight
    if T_VOTE < t < T_NUM:
        n = max(n, 2)  # votes in flight
    return n, sh / FPS


def grade_matrix():
    con, lift = 1.06, (0.012, 0.0, 0.024)
    b = 0.5 * (1 - con)
    return skia.ColorFilters.Matrix(
        [
            con,
            0,
            0,
            0,
            b + lift[0],
            0,
            con,
            0,
            0,
            b + lift[1],
            0,
            0,
            con,
            0,
            b + lift[2],
            0,
            0,
            0,
            1,
            0,
        ]
    )


GRADE = grade_matrix()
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
GRAIN = None


def finish(sc, tx_, i):
    import numpy as np

    global GRAIN
    if GRAIN is None:
        GRAIN = np.random.default_rng(9).normal(0, 1.3, (4, H, W)).astype(np.float32)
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
    import numpy as np

    t = i / FPS
    n, shutter = motion(t)
    n = n if nmax is None else min(n, nmax)
    PHOTO_A[0] = 0.0
    if n == 1:
        sc, tx_ = scene(t)
    else:
        acc_s, tx_ = None, None
        for j in range(n):
            a, b = scene(
                min(T_END - 1e-3, max(0.0, t + ((j + 0.5) / n - 0.5) * shutter))
            )
            acc_s = a.astype(np.float32) if acc_s is None else acc_s + a
            if j == n // 2:
                tx_ = b  # text stays crisp: taken from one sub-frame, never accumulated
        sc = (acc_s / n + 0.5).astype(np.uint8)
    return finish(sc, tx_, i)


# ---------------------------------------------------------------- sound-design cue list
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
    out += [dict(t=round(T_K - 0.7 + 0.45 * i, 2), kind="tile_drop") for i in range(6)]
    out += [dict(t=round(T_VOTE + 0.8 * r + 0.6, 2), kind="bar_fill") for r in (0, 2)]
    out += [
        dict(t=round(T_RAIN, 2), kind="bar_fill"),
        dict(t=round(T_NUM, 2), kind="numbers"),
    ]
    out.append(dict(t=round(T_VERD, 2), kind="reveal_mother_line"))
    starts = sorted(
        {
            min(
                n
                for r, n in ORDER16.items()
                if next(x for x in TILES if x["run"] == r)["bp"] == bp
            )
            for bp in FLAG
        }
    )
    out += [dict(t=round(T_LIGHT + 0.07 * n, 2), kind="light_16") for n in starts]
    out += [dict(t=round(CALL[i][0], 2), kind="callout") for i in range(3)]
    out.append(dict(t=round(T_PUNCH, 2), kind="punchline"))
    return dict(duration=T_END, cues=sorted(out, key=lambda d: d["t"]))


if __name__ == "__main__":
    check_text()
    if "--stills" in sys.argv:
        for x in (
            float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")
        ):
            i = int(round(x * FPS))
            skia.Image.fromarray(frame(i), colorType=skia.kRGBA_8888_ColorType).save(
                f"{TMP}/v4s_{x:05.2f}.png", skia.kPNG
            )
        print("stills ok", sorted(VIOL))
    if "--strip" in sys.argv:
        a, b, f = (float(x) for x in sys.argv[sys.argv.index("--strip") + 1].split(","))
        for k in range(int((b - a) * f) + 1):
            i = int(round((a + k / f) * FPS))
            skia.Image.fromarray(
                frame(i, nmax=3), colorType=skia.kRGBA_8888_ColorType
            ).save(f"{TMP}/v4t_{k:03d}.png", skia.kPNG)
        print("strip", k + 1, "safe-zone violations:", sorted(VIOL))
    if "--video" in sys.argv:
        json.dump(cues(), open(f"{HERE}/cues.json", "w"), indent=1)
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
                f"{HERE}/video.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        for i in range(int(round(T_END * FPS))):
            ff.stdin.write(frame(i).tobytes())
        ff.stdin.close()
        assert ff.wait() == 0, "ffmpeg failed"
        print("video ok; safe-zone violations:", sorted(VIOL))
