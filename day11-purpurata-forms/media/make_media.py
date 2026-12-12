"""Post media for Day 11: lip close-ups on plant tags; held-out judged photos sorted by a plain-color model's
calls, then OrchidCLIP's; the openly licensed test photos with the model's calls; the four pre-registered tests.
Inputs: results/preds_confirm_lipcolor.csv, results/results_confirm.json; photos downloaded on first run (Wikimedia
Commons licenses checked through its API; Smithsonian Gardens images are CC0); media/fonts (Kalam, OFL).
Outputs: media/forms.mp4, media/forms_*.png, media/credits.txt.
Run from day11-purpurata-forms/: uv run --no-project --with skia-python --with numpy python -I media/make_media.py"""

import csv
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
import skia

W, H, FPS, T_END = 1600, 900, 30, 39.5
BG = 0xFF15181D
FONT = "/usr/share/fonts/truetype/lato/Lato-{}.ttf"
TF = {
    k: skia.Typeface.MakeFromFile(FONT.format(k))
    for k in ("Black", "Bold", "Regular", "Medium")
}
TF["Hand"] = skia.Typeface.MakeFromFile("media/fonts/Kalam-Bold.ttf")
assert TF["Hand"] is not None, "media/fonts/Kalam-Bold.ttf missing"
UA = {"User-Agent": "advent-of-claude-science/1.0 (research figure)"}
OPEN = (
    "CC BY 2.0",
    "CC BY 3.0",
    "CC BY 4.0",
    "CC BY-SA 2.0",
    "CC BY-SA 3.0",
    "CC BY-SA 4.0",
    "CC0",
)
INK, TAG, MUTED, TXT = 0xFF20242B, 0xFFF4F1EA, 0xFF9AA0A8, 0xFFF3F1EC

# columns = the model's call; colors = the judges' form
FORMS = [
    "alba",
    "semialba",
    "carnea",
    "russelliana",
    "slate",
    "roxo",
    "rubra",
    "sanguinea",
    "other",
]
NAME = {
    "alba": "alba",
    "semialba": "semi-alba",
    "carnea": "carnea",
    "russelliana": "russelliana",
    "slate": "coerulea",
    "roxo": "schusteriana",
    "rubra": "rubra",
    "sanguinea": "sanguinea",
    "other": "other names",
}
COL = {
    "alba": 0xFFF4F1EA,
    "semialba": 0xFFE27AC0,
    "carnea": 0xFFF3B79B,
    "russelliana": 0xFFC4B0FF,
    "slate": 0xFF5F86D6,
    "roxo": 0xFF8E55C9,
    "rubra": 0xFFE8382E,
    "sanguinea": 0xFF8C1230,
    "other": 0xFF5A606B,
}
STRIPE = {**COL, "alba": 0xFFD8D4CA}  # alba's stripe must show on a white tag
# lip close-ups: source, id, lip center (fx, fy), crop size (fraction of the short side)
LIPS = {
    "alba": ("si", "SG-2002-1094_A_JO4", 0.53, 0.47, 0.3),
    "semialba": (
        "commons",
        "File:Cattleya purpurata fma. semi-alba ‘Caixinha do Seara’ (Lindl. & Paxton) Rollisson ex "
        "Lindl., Gard. Chron. 1855 319 (1855). (51230878654).jpg",
        0.48,
        0.74,
        0.36,
    ),
    "carnea": ("commons", "File:Cattleya purpurata carnea.jpg", 0.3, 0.26, 0.3),
    "slate": (
        "commons",
        "File:Cattleya purpurata fma. werkhauserii ‘Superior Labio’ (Lindl. & Paxton) Rollisson ex "
        "Lindl., Gard. Chron. 1855 319 (1855) (49997472787).jpg",
        0.5,
        0.58,
        0.8,
    ),
    "roxo": ("si", "SG-2008-3286_A_JO", 0.42, 0.5, 0.28),
    "sanguinea": (
        "commons",
        "File:Cattleya purpurata fma. sanguinea ‘Mentz’ (Lindl. & Paxton) Rollisson ex Lindl., "
        "Gard. Chron. 1855- 319 (1855) (35625906172).jpg",
        0.52,
        0.68,
        0.72,
    ),
}


def fetch(kind, ident):
    """Local path and credit line of one photo; fetched once."""
    os.makedirs("media/photos", exist_ok=True)
    key = re.sub(r"[^A-Za-z0-9]+", "_", ident)[-60:]
    path, meta = f"media/photos/{key}.jpg", f"media/photos/{key}.json"
    if not os.path.exists(meta):
        if kind == "commons":
            q = urllib.parse.urlencode(
                dict(
                    action="query",
                    titles=ident,
                    prop="imageinfo",
                    iiprop="url|extmetadata",
                    iiurlwidth=1000,
                    format="json",
                )
            )
            req = urllib.request.Request(
                "https://commons.wikimedia.org/w/api.php?" + q, headers=UA
            )
            ii = list(
                json.load(urllib.request.urlopen(req, timeout=60))["query"][
                    "pages"
                ].values()
            )[0]["imageinfo"][0]
            m = ii["extmetadata"]
            lic = m["LicenseShortName"]["value"]
            assert lic in OPEN, (ident, lic)
            artist = re.sub(
                r"<[^>]+>", "", m.get("Artist", {}).get("value", "")
            ).strip()
            rec = dict(
                credit=f"{artist}, {lic}, Wikimedia Commons ({ii['descriptionurl']})",
                url=ii["thumburl"],
            )
        else:  # Smithsonian Gardens orchid collection, CC0 (Smithsonian Open Access)
            rec = dict(
                credit=f"Smithsonian Gardens ({ident}, photo James Osen), CC0",
                url=f"https://ids.si.edu/ids/deliveryService?id={ident}&max=1200",
            )
        time.sleep(2)
        body = urllib.request.urlopen(
            urllib.request.Request(rec["url"], headers=UA), timeout=60
        ).read()
        assert body[:3] == b"\xff\xd8\xff", (ident, body[:60])
        open(path, "wb").write(body)
        json.dump(rec, open(meta, "w"))
    return path, json.load(open(meta))["credit"]


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def back(t):
    t = min(max(t, 0.0), 1.0)
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


def paint(color, alpha=1.0, **kw):
    p = skia.Paint(AntiAlias=True, Color=color, **kw)
    p.setAlphaf(p.getAlphaf() * alpha)
    return p


def text(c, s, x, y, size, face="Regular", color=TXT, align="left", alpha=1.0):
    font = skia.Font(TF[face], size)
    w = font.measureText(s)
    x = x - w / 2 if align == "center" else x - w if align == "right" else x
    c.drawString(s, x, y, font, paint(color, alpha))
    return w


def tag_path(x, y, w, h, stake):
    """Plant label: rounded card (top edge at y) with a pointed stake below."""
    p = skia.Path()
    p.addRoundRect(skia.Rect.MakeXYWH(x - w / 2, y, w, h), w * 0.12, w * 0.12)
    s = w * 0.3
    p.moveTo(x - s / 2, y + h - 1)
    p.lineTo(x + s / 2, y + h - 1)
    p.lineTo(x + s / 2, y + h + stake * 0.8)
    p.lineTo(x, y + h + stake)
    p.lineTo(x - s / 2, y + h + stake * 0.8)
    p.close()
    return p


def label(c, s, x, y, size, alpha=1.0, stripe=None, stake=None):
    """A white plant label with a handwritten name (top center at x, y); optional colored stripe at the top."""
    font = skia.Font(TF["Hand"], size)
    w = max(font.measureText(s) + size * 1.1, size * 3)
    h = size * 1.55
    st = h * 0.9 if stake is None else stake
    c.save()
    c.translate(x, y)
    c.rotate(-1.5)
    p = tag_path(0, 0, w, h, st)
    c.save()
    c.translate(2, 4)
    c.drawPath(p, paint(0x55000000, alpha))
    c.restore()
    c.drawPath(p, paint(TAG, alpha))
    if stripe is not None:
        c.save()
        c.clipPath(p, doAntiAlias=True)
        c.drawRect(skia.Rect.MakeXYWH(-w / 2, 0, w, h * 0.26), paint(stripe, alpha))
        c.restore()
    c.drawString(s, -font.measureText(s) / 2, h * 0.74, font, paint(INK, alpha))
    c.restore()


def mini_tag(c, x, y, col, alpha, outline=False):
    """A small label marker for one test photo (center x, top y), colored by the judges' form."""
    p = tag_path(x, y, 12, 11, 7)
    c.drawPath(p, paint(col, alpha))
    if outline:
        c.drawPath(p, paint(BG, alpha, Style=skia.Paint.kStroke_Style, StrokeWidth=1.2))


def photo(c, img, src, rect, radius, alpha=1.0):
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(rect, radius, radius), doAntiAlias=True)
    c.saveLayerAlpha(rect, int(255 * alpha))
    c.drawImageRect(
        img,
        src,
        rect,
        skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear),
    )
    c.restore()
    c.restore()


def cover(img, rect_w, rect_h, fx=0.5, fy=0.5, zoom=1.0):
    """Source rect that fills rect_w x rect_h around (fx, fy) of the image."""
    iw, ih = img.width(), img.height()
    s = min(iw / rect_w, ih / rect_h) / zoom
    sw, sh = rect_w * s, rect_h * s
    x0 = min(max(iw * fx - sw / 2, 0), iw - sw)
    y0 = min(max(ih * fy - sh / 2, 0), ih - sh)
    return skia.Rect.MakeXYWH(x0, y0, sw, sh)


# ---- data
P = list(csv.DictReader(open("results/preds_confirm_lipcolor.csv")))
R = json.load(open("results/results_confirm.json"))["axes"]
EV = R["lipcolor"]["eval_classes"]
assert len(P) == R["lipcolor"]["n"] == 195 and set(EV) == set(FORMS[:-1])
for p in P:
    for k in ("pred_histogram", "pred_orchidclip"):
        p[k] = p[k] if p[k] in EV else "other"
BA = {f: R["lipcolor"][f]["ba"] for f in ("hist_global", "orchidclip")}
for f, k in (
    ("hist_global", "pred_histogram"),
    ("orchidclip", "pred_orchidclip"),
):  # check against the scored run
    got = np.mean([np.mean([p[k] == j for p in P if p["judged"] == j]) for j in EV])
    assert abs(got - BA[f]) < 1e-9, (f, got, BA[f])
SI = [p for p in P if p["source"] == "smithsonian"]
N_SI_CLIP = sum(p["judged"] == p["pred_orchidclip"] for p in SI)
N_SI_HIST = sum(p["judged"] == p["pred_histogram"] for p in SI)
N_SI_PLANTS = len({p["plant_id"] for p in SI})
assert len(SI) == 10, len(SI)  # the photo grid below is 5 x 2

COLX = {f: 262 + i * 156 for i, f in enumerate(FORMS)}
BASE, PITCH, VP, NX = 760, 19, 22, 7


def slots(key):
    """Marker positions: each column stacks bottom-up, the model's correct calls first, then by judged form."""
    pos = {}
    for f in FORMS:
        members = [i for i, p in enumerate(P) if p[key] == f]
        members.sort(
            key=lambda i: (
                P[i]["judged"] != f,
                FORMS.index(P[i]["judged"]),
                P[i]["photo_id"],
            )
        )
        for n, i in enumerate(members):
            pos[i] = (COLX[f] + (n % NX - (NX - 1) / 2) * PITCH, BASE - (n // NX) * VP)
    return pos


SH, SC = slots("pred_histogram"), slots("pred_orchidclip")
rng = np.random.default_rng(3)
DROP = {i: 8.4 + 2.0 * rng.random() for i in range(len(P))}  # when each marker falls in
MOVE = {
    i: 13.9 + 1.2 * rng.random() for i in range(len(P))
}  # when it moves to OrchidCLIP's column

imgs, credits = {}, []
for f, (kind, ident, fx, fy, fz) in LIPS.items():
    path, cr = fetch(kind, ident)
    img = skia.Image.open(path)
    s = min(img.width(), img.height()) * fz
    imgs[f] = (
        img,
        skia.Rect.MakeXYWH(img.width() * fx - s / 2, img.height() * fy - s / 2, s, s),
    )
    credits.append(f"{NAME[f]} lip: {cr}")
si_imgs = {}
for p in SI:
    ident = p["photo_id"].removeprefix("si_")
    path, cr = fetch("si", ident)
    si_imgs[p["photo_id"]] = skia.Image.open(path)
    credits.append(f"test photo: {cr}")

# timeline (s): lip intro, the ten open test photos, all 195 test photos, the four tests
INTRO = [f for f in FORMS if f in LIPS]
INTRO_OUT = 6.3
SI0, SI_OUT = 7.0, 15.6
SHIFT = 8.9  # the column scene runs on t - SHIFT
UP1 = 7.4  # column heads pop in
HIST0, CLIP0 = 9.0, 13.7
HI0, HI1 = 17.8, 21.4  # rubra / sanguinea highlight
OUT0 = 21.7
BARS0 = 31.2
# open test photos: crop center and zoom where the default crop misses the lip
SICROP = {"si_SG-2015-1230A-101": (0.37, 0.21, 1.9)}
TITLES = [
    (
        0.0,
        6.6,
        "Growers name forms of Cattleya purpurata by the lip",
        [
            "Can AI learn the names from 1,839 Flickr photos",
            "labeled by the people who posted them?",
        ],
    ),
    (
        6.9,
        15.9,
        "Ten test photos anyone can check",
        [
            f"Smithsonian Gardens, {N_SI_PLANTS} plants, none in the training photos.",
            "Tag: the recorded form. Below: what OrchidCLIP, the trained model, calls it.",
        ],
    ),
    (
        SHIFT + 7.3,
        SHIFT + 21.9,
        "All 195 test photos, of 133 award, show and garden plants",
        [
            "None are in the Flickr photos. Each tag is one photo, colored by its",
            "recorded form, in the column of the form the model calls it.",
        ],
    ),
    (
        31.0,
        99,
        "It beat plain color in all four tests planned in advance",
        [
            "Average hit rate per form on the test photos (lines: 95% CIs).",
            "Planned before scoring, scored once.",
        ],
    ),
]
AXES = [
    ("lipcolor", "C. purpurata lip color", "8 forms (of 12 it knows); 133 plants"),
    ("petal", "C. purpurata petal pattern", "flammea, striata, venosa; 81 plants"),
    ("icolor", "C. intermedia color", "coerulea vs alba (of 6 it knows); 30 plants"),
    (
        "ipattern",
        "C. intermedia pattern",
        "aquinii vs orlata (of 3 it knows); 82 plants",
    ),
]
PLAIN, CLIPC = 0xFF9AA0A8, 0xFF7DB3FF
GOOD, BAD = 0xFF7BD88F, 0xFFFF7A6E


def head_tile(c, f, x, y, s, alpha):
    """Column head: the form's lip close-up (or its color) as a rounded square of side s centered at x, y."""
    if s <= 1:
        return
    rect = skia.Rect.MakeXYWH(x - s / 2, y - s / 2, s, s)
    c.drawRRect(
        skia.RRect.MakeRectXY(rect.makeOffset(0, 4), s * 0.12, s * 0.12),
        paint(0x66000000, alpha),
    )
    if f in imgs:
        photo(c, *imgs[f], rect, s * 0.12, alpha)
    else:
        c.drawRRect(
            skia.RRect.MakeRectXY(rect, s * 0.12, s * 0.12), paint(0xFF22262E, alpha)
        )
        if f == "other":
            text(c, "?", x, y + s * 0.2, s * 0.55, "Bold", MUTED, "center", alpha)
        else:  # no openly licensed photo of this form: its color only
            c.drawCircle(x, y, s * 0.28, paint(COL[f], alpha))


def draw_intro(c, t):
    out = 1 - ease((t - INTRO_OUT) / 0.5)
    if out <= 0:
        return
    for j, f in enumerate(INTRO):
        x0, y0, s0 = 800 + (j - 2.5) * 245, 395, 215
        head_tile(c, f, x0, y0, s0 * back((t - 0.9 - 0.3 * j) / 0.45), out)
        la = ease((t - 1.2 - 0.3 * j) / 0.4)
        if la > 0:
            label(c, NAME[f], x0, y0 + s0 / 2 + 22, 30, la * out)


def draw_columns(c, t):
    t = t - SHIFT
    out = 1 - ease((t - OUT0) / 0.6)
    if out <= 0 or t < UP1 - 0.2:
        return
    for k, f in enumerate(FORMS):
        head_tile(c, f, COLX[f], 330, 92 * back((t - UP1 - 0.05 * k) / 0.4), out)
    ha = ease((t - UP1) / 0.5) * out
    if ha > 0:
        for f in FORMS:
            label(c, NAME[f], COLX[f], 384, 22, ha, stripe=STRIPE[f], stake=8)
            note = {
                "rubra": "no open photo",
                "russelliana": "no open photo",
                "other": "not tested",
            }
            if f in note:
                text(c, note[f], COLX[f], 458, 18, "Medium", MUTED, "center", ha)
        text(c, "the model's call:", 26, 288, 24, "Bold", alpha=ha)
        c.drawLine(
            120, BASE + 26, W - 12, BASE + 26, paint(0xFF3A3F48, ha, StrokeWidth=2)
        )
    if t > HIST0 - 0.4:  # score line
        for lab, val, col, a in (  # one score at a time, no cross-fade
            (
                "Plain color only (color histograms):",
                BA["hist_global"],
                PLAIN,
                ease((t - HIST0) / 0.5) * (1 - ease((t - CLIP0) / 0.3)),
            ),
            (
                "OrchidCLIP, an orchid photo model:",
                BA["orchidclip"],
                CLIPC,
                ease((t - CLIP0 - 0.3) / 0.35),
            ),
        ):
            if a > 0:
                w = text(c, lab, 26, 522, 30, "Bold", alpha=a * out)
                text(
                    c,
                    f"{round(100 * val)}%",
                    26 + w + 16,
                    527,
                    52,
                    "Black",
                    col,
                    alpha=a * out,
                )
                text(
                    c,
                    "of each form's photos called right, on average",
                    26 + w + 136,
                    522,
                    25,
                    "Medium",
                    MUTED,
                    alpha=a * out,
                )
    hi = ease((t - HI0) / 0.5) * (1 - ease((t - HI1) / 0.5))
    for i, p in enumerate(P):  # markers
        fall = ease((t - DROP[i]) / 0.7)
        if fall <= 0:
            continue
        hx, hy = SH[i]
        mv = ease((t - MOVE[i]) / 0.9)
        cx, cy = SC[i]
        x = hx + (cx - hx) * mv
        y = (565 + (hy - 565) * fall) + (cy - hy) * mv - 90 * np.sin(np.pi * mv)
        dim = 1 - 0.75 * hi * (p["pred_orchidclip"] not in ("rubra", "sanguinea"))
        mini_tag(
            c,
            x,
            y - 9,
            COL[p["judged"]],
            fall * out * dim,
            outline=p["judged"] == "alba",
        )
    if hi > 0:
        x1 = COLX["sanguinea"] + 75
        n_rs = sum(
            p["judged"] == "rubra" and p["pred_orchidclip"] == "sanguinea" for p in P
        )
        n_sr = sum(
            p["judged"] == "sanguinea" and p["pred_orchidclip"] == "rubra" for p in P
        )
        text(
            c,
            "Still mixed up: rubra and sanguinea,",
            x1,
            600,
            26,
            "Bold",
            align="right",
            alpha=hi * out,
        )
        text(
            c,
            f"two red-lipped forms ({n_rs} + {n_sr} photos swapped)",
            x1,
            634,
            26,
            "Medium",
            align="right",
            alpha=hi * out,
        )


def mark(c, x, y, ok, alpha):
    """Check mark or cross centered at x, y (Lato has neither glyph)."""
    pp = paint(
        GOOD if ok else BAD,
        alpha,
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=4,
        StrokeCap=skia.Paint.kRound_Cap,
    )
    path = skia.Path()
    if ok:
        path.moveTo(x - 9, y)
        path.lineTo(x - 3, y + 7)
        path.lineTo(x + 10, y - 9)
    else:
        path.moveTo(x - 8, y - 8)
        path.lineTo(x + 8, y + 8)
        path.moveTo(x + 8, y - 8)
        path.lineTo(x - 8, y + 8)
    c.drawPath(path, pp)


def draw_smithsonian(c, t):
    a = ease((t - SI0) / 0.5) * (1 - ease((t - SI_OUT) / 0.5))
    if a <= 0:
        return
    cw, ch, gap = 272, 204, 22
    x0 = (W - (5 * cw + 4 * gap)) / 2
    for k, p in enumerate(SI):
        r, q = divmod(k, 5)
        x, y = x0 + q * (cw + gap), 228 + r * (ch + 92)
        pa = a * ease((t - SI0 - 0.2 - 0.12 * k) / 0.4)
        if pa <= 0:
            continue
        img = si_imgs[p["photo_id"]]
        fx, fy, zm = SICROP.get(p["photo_id"], (0.5, 0.45, 1.15))
        photo(
            c,
            img,
            cover(img, cw, ch, fx, fy, zm),
            skia.Rect.MakeXYWH(x, y, cw, ch),
            14,
            pa,
        )
        label(
            c,
            NAME[p["judged"]],
            x + 70,
            y + ch - 34,
            21,
            pa,
            stripe=STRIPE[p["judged"]],
            stake=12,
        )
        ra = a * ease((t - SI0 - 1.8 - 0.12 * k) / 0.4)
        if ra > 0:
            ok = p["pred_orchidclip"] == p["judged"]
            w = text(
                c, "OrchidCLIP: ", x + 4, y + ch + 44, 24, "Medium", MUTED, alpha=ra
            )
            w += text(
                c,
                NAME[p["pred_orchidclip"]],
                x + 4 + w,
                y + ch + 44,
                24,
                "Bold",
                alpha=ra,
            )
            mark(c, x + 22 + w, y + ch + 36, ok, ra)
    sa = a * ease((t - SI0 - 3.4) / 0.5)
    if sa > 0:
        w = text(
            c,
            f"OrchidCLIP {N_SI_CLIP} of {len(SI)}",
            26,
            820,
            30,
            "Bold",
            CLIPC,
            alpha=sa,
        )
        w += text(
            c,
            f"   ·   plain color {N_SI_HIST} of {len(SI)}",
            26 + w,
            820,
            30,
            "Bold",
            PLAIN,
            alpha=sa,
        )
        text(
            c,
            "   ·   the schusteriana plant was called coerulea in all three photos",
            26 + w,
            820,
            24,
            "Medium",
            MUTED,
            alpha=sa,
        )


def draw_bars(c, t):
    ba_ = ease((t - BARS0) / 0.6)
    if ba_ <= 0:
        return
    X0, X1 = 640, 1500

    def bx(v):
        return X0 + v * (X1 - X0)

    for v in (0, 0.25, 0.5, 0.75, 1.0):
        c.drawLine(bx(v), 250, bx(v), 790, paint(0xFF2A2E36, ba_, StrokeWidth=2))
        text(c, f"{int(100 * v)}%", bx(v), 824, 22, "Medium", MUTED, "center", ba_)
    for k, (ax, lab, sub) in enumerate(AXES):
        y = 300 + k * 128
        a = R[ax]
        text(c, lab, 40, y + 4, 27, "Bold", alpha=ba_)
        text(c, sub, 40, y + 38, 23, "Medium", MUTED, alpha=ba_)
        for j, (f, col, nm) in enumerate(
            (("hist_global", PLAIN, "plain color"), ("orchidclip", CLIPC, "OrchidCLIP"))
        ):
            g = ease((t - BARS0 - 0.4 - 0.25 * k - 0.5 * j) / 0.8)
            yy = y - 18 + j * 36
            v = a[f]["ba"]
            c.drawRoundRect(
                skia.Rect.MakeLTRB(X0, yy, bx(v * g), yy + 26), 4, 4, paint(col, ba_)
            )
            end = bx(v * g)
            if f == "orchidclip" and g > 0.95:  # 95% CI: light whisker with a dark halo
                lo, hi_ = a[f]["ci"]
                for wd, cc in ((6, BG), (2.5, TXT)):
                    pp = paint(cc, ba_, StrokeWidth=wd, StrokeCap=skia.Paint.kRound_Cap)
                    c.drawLine(bx(lo), yy + 13, bx(hi_), yy + 13, pp)
                    for e in (lo, hi_):
                        c.drawLine(bx(e), yy + 4, bx(e), yy + 22, pp)
                end = max(end, bx(hi_))
            la = ease(
                (t - BARS0 - 1.2 - 0.25 * k - 0.5 * j) / 0.3
            )  # value once the bar has settled
            if la > 0:
                text(
                    c,
                    f"{round(100 * v)}%",
                    end + 12,
                    yy + 22,
                    24,
                    "Bold",
                    col,
                    alpha=ba_ * la,
                )
            text(c, nm, X0 - 12, yy + 21, 21, "Medium", col, "right", ba_)
        dash = skia.DashPathEffect.Make([5, 5], 0)
        c.drawLine(
            bx(a["chance"]),
            y - 26,
            bx(a["chance"]),
            y + 54,
            paint(TXT, 0.8 * ba_, StrokeWidth=2, PathEffect=dash),
        )
    text(
        c,
        "dashed line: guessing among all the names the model knows",
        X1,
        234,
        22,
        "Medium",
        MUTED,
        "right",
        ba_,
    )


def draw(t):
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    c.clear(BG)
    draw_intro(c, t)
    draw_smithsonian(c, t)
    draw_columns(c, t)
    draw_bars(c, t)
    text(
        c,
        "Trained on Flickr photos labeled by the people who posted them. AOS and CAOB test photos not shown "
        "(all rights reserved).",
        26,
        866,
        19,
        "Medium",
        0xFFB9BEC6,
    )
    text(
        c,
        "Photos: Wikimedia Commons (CC BY, CC BY-SA), Smithsonian Gardens (CC0), cropped; credits in reply · "
        "Analysis: Claude for Jaret Arnold",
        26,
        892,
        17,
        "Regular",
        MUTED,
    )
    for t0, t1, head, sub in TITLES:  # one headline at a time
        a = ease((t - t0) / 0.4) * (1 - ease((t - t1 + 0.3) / 0.3))
        if a > 0:
            size = 48
            while skia.Font(TF["Black"], size).measureText(head) > W - 80:
                size -= 1
            text(c, head, 26, 78, size, "Black", alpha=a)
            for k, line in enumerate(sub):
                text(c, line, 26, 124 + 38 * k, 31, "Regular", 0xFFDADDE2, alpha=a)
    return surf.makeImageSnapshot()


open("media/credits.txt", "w").write(
    "Photos, cropped (licenses checked on download):\n"
    + "\n".join(credits)
    + "\nTag font: Kalam (Indian Type Foundry), SIL Open Font License (media/fonts/OFL.txt)\n"
)
draw(5.5).save("media/forms_intro.png", skia.kPNG)
draw(SHIFT + 17.2).save("media/forms_sorted.png", skia.kPNG)
draw(SI_OUT - 0.6).save("media/forms_smithsonian.png", skia.kPNG)
draw(T_END).save("media/forms_bars.png", skia.kPNG)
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
    ]
    cmd += [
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
        "media/forms.mp4",
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(T_END * FPS)):
        ff.stdin.write(
            draw(i / FPS).toarray(colorType=skia.kRGBA_8888_ColorType).tobytes()
        )
    ff.stdin.close()
    assert ff.wait() == 0, "ffmpeg failed"
print("ok")
