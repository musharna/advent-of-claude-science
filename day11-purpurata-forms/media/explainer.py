"""Day 11 explainer video, 7 screens: the question; label, measure, learn (the map), test, a miss, grade.
Inputs: results/, data/manifest_U2b.csv + labels_U2b.csv, media/data/ (mapdata.py), media/photos/ (fetch_photos.py).
Outputs: media/explainer.mp4 (video); media/explainer_{learn,test,grade}.png (stills); frame_0..6.png (frames DIR).
Usage: uv run --no-project --with skia-python --with numpy python -I media/explainer.py video | stills | frames DIR"""

import csv
import json
import os
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import style as S

text, sans, P, lines, NAME, ncol = S.text, S.sans, S.P, S.lines, S.NAME, S.ncol
XR, YB, SOFT, AMBER = S.XR, S.YB, S.SOFT, S.AMBER

# ---- data: every number on screen is read here, with asserts
R = json.load(open(f"{DAY}/results/results_confirm.json"))["axes"]["lipcolor"]
PRED = list(csv.DictReader(open(f"{DAY}/results/preds_confirm_lipcolor.csv")))
M = np.load(f"{HERE}/data/map.npz")
CLASSES, EVAL = R["train_classes"], R["eval_classes"]
CL, YTR = list(M["CL"]), M["Y"]
N_TRAIN = len(YTR)
assert (
    sorted(CL) == sorted(CLASSES)
    and N_TRAIN == R["train_n"] == 1839
    and len(PRED) == R["n"] == 195
)
COUNT = {k: int((YTR == k).sum()) for k in CLASSES}
Z_CARNEA = M["z_carnea"]
assert (
    len(Z_CARNEA) == 1792
)  # "1,792 numbers" in the copy (OrchidCLIP's fused embedding)

EX_CARNEA, EX_WERK = (
    "8317941750",
    "49997472787",
)  # training photos of steps 1-2 (CC BY 2.0)
TITLE = {
    r["id"]: r["title"]
    for r in csv.DictReader(open(f"{DAY}/data/manifest_U2b.csv"))
    if r["id"] in (EX_CARNEA, EX_WERK)
}
LAB = {
    r["id"]: r["lipcolor"] for r in csv.DictReader(open(f"{DAY}/data/labels_U2b.csv"))
}
assert LAB[EX_CARNEA] == "carnea" and LAB[EX_WERK] == "slate"

REC = {}
for k in EVAL:
    rows = [p for p in PRED if p["judged"] == k]
    REC[k] = (sum(p["pred_orchidclip"] == k for p in rows), len(rows))
assert abs(np.mean([a / b for a, b in REC.values()]) - R["orchidclip"]["ba"]) < 1e-9
assert sum(n for _, n in REC.values()) == len(PRED)
BA_CLIP, BA_HIST = (
    round(100 * R["orchidclip"]["ba"]),
    round(100 * R["hist_global"]["ba"]),
)
N_EVAL, MIN_PLANTS = len(EVAL), 5
for k in CLASSES:  # graded forms = those with at least MIN_PLANTS test plants
    assert (k in EVAL) == (
        len({p["plant_id"] for p in PRED if p["judged"] == k}) >= MIN_PLANTS
    ), k
assert set(p["source"] for p in PRED) == {
    "aos",
    "caob",
    "smithsonian",
}  # award, show, garden records
assert len({p["plant_id"] for p in PRED}) == R["plants"] == 133

PROB = {
    r["photo_key"]: r
    for r in csv.DictReader(open(f"{HERE}/data/probs_smithsonian.csv"))
}
CAR = PROB["si_SG-2009-1651_A_JO"]  # the test plant of step 4
assert CAR["recorded"] == "carnea" == CAR["model_call"]
SCORES = sorted(((float(CAR[k]), k) for k in CLASSES), reverse=True)
assert SCORES[0][1] == "carnea"

# ---- map: LDA 2-D view of the model's 128 numbers (mapdata.py)
TR, TE, CEN = M["lda_tr"], M["lda_te"], M["lda_cen"]
CALL_TE, REC_TE, PID, PLANT = (
    M["call_te"],
    M["rec_te"],
    list(M["pid_te"]),
    list(M["plant_te"]),
)
assert list(CALL_TE) == [p["pred_orchidclip"] for p in PRED]


def nearest(V):
    return np.array(CL)[((V[:, None, :] - CEN[None]) ** 2).sum(-1).argmin(1)]


I_CAR = [i for i, p in enumerate(PLANT) if p == "si:2009-1651A"]
assert len(I_CAR) == 1 and CALL_TE[I_CAR[0]] == "carnea" == REC_TE[I_CAR[0]]
NEAR_CAR = str(nearest(TE[I_CAR])[0])
assert NEAR_CAR == "russelliana"
I_SCH = [i for i, p in enumerate(PLANT) if p == "si:2008-3286A"]
assert len(I_SCH) == 3 and all(
    CALL_TE[i] == "slate" and REC_TE[i] == "roxo" for i in I_SCH
)  # "its 3 photos"
SCH_KEYS = ["si_" + PID[i].removeprefix("si_") for i in I_SCH]
for k in SCH_KEYS:
    sc = {c: float(PROB[k][c]) for c in CLASSES}
    assert (
        PROB[k]["recorded"] == "roxo"
        and max(sc, key=sc.get) == "slate"
        and abs(sum(sc.values()) - 1) < 0.01
    )

LO, HI = np.percentile(TR, 0.5, 0), np.percentile(TR, 99.5, 0)
MAPLAB = {
    "slate": "coerulea / werkhauseri",
    "roxo": "schusteriana / roxo-violeta",
}  # merged names, scripts/label.py
OFF = {
    "rubra": (-150, 52),
    "sanguinea": (-40, -34),
    "semialba": (-10, 70),
    "slate": (-60, -40),
    "roxo": (-60, -8),
    "alba": (-60, -30),
    "carnea": (-60, 50),
    "russelliana": (-120, 40),
}  # label offsets (px), display only


def xy(v, rect):
    u = (np.asarray(v) - LO) / (HI - LO)
    return rect.left() + 30 + u[..., 0] * (rect.width() - 60), rect.bottom() - 30 - u[
        ..., 1
    ] * (rect.height() - 60)


def photo_file(name):
    p = f"{HERE}/photos/{name}"
    assert os.path.exists(p), f"{p} missing: run media/fetch_photos.py"
    return skia.Image.open(p)


IMG_CARNEA = photo_file(f"flickr_{EX_CARNEA}.jpg")
IMG_WERK = photo_file(
    "_Rollisson_ex_Lindl_Gard_Chron_1855_319_1855_49997472787_jpg.jpg"
)
IMG_TEST = photo_file("SG_2009_1651_A_JO.jpg")
IMG_SCH = photo_file("SG_2008_3286_A_JO3.jpg")

# ---- timing: each beat starts once the previous one is built and read
FADE = 0.25  # element fade-in
XF = 0.175  # half of the 0.35 s screen change: old screen fades out, then the new one fades in
WPS = 4.0  # reading speed, words per second
HOLD = 1.0  # after the last line is read


def wc(*rows):
    return sum(len(s.split()) for s in rows)


def plan(beats):
    """beats: (key, words to read, build seconds) -> start times, screen duration."""
    t, T = 0.3, {}
    for key, words, build in beats:
        T[key] = t
        t += build + words / WPS
    return T, t + HOLD + XF


def r(lt, t0, d=FADE):
    return S.ease((lt - t0) / d)


def L(c, a, fn):
    """Draw fn() at opacity a (a group fade for helpers that take no alpha)."""
    if a <= 0.004:
        return
    if a >= 0.996:
        fn()
        return
    c.saveLayerAlpha(None, int(255 * a))
    fn()
    c.restore()


def title(c, a, rows):
    lines(c, rows, 60, 262, 66, sans(56, 650), S.INK, a)


def credit(c, rows, a):
    for k, row in enumerate(rows):
        text(c, row, 60, YB - 44 * (len(rows) - 1 - k), sans(30), S.DIM, a=a)


def marked_title(c, s, word, x, y, size, maxw, a, hl):
    """A post title wrapped at spaces; `word` gets an amber box that fades in with hl."""
    f = sans(size)
    out, line = [], ""
    for w_ in s.split(" "):
        trial = (line + " " + w_).strip()
        if f.measureText(trial) > maxw and line:
            out.append(line)
            line = w_
        else:
            line = trial
    out.append(line)
    yy = y
    for ln in out:
        xx = x
        for w_ in ln.split(" "):
            if word in w_.lower():
                bw = f.measureText(w_)
                box = skia.RRect.MakeRectXY(
                    skia.Rect.MakeXYWH(xx - 6, yy - size + 2, bw + 12, size + 14), 8, 8
                )
                c.drawRRect(box, P(AMBER, 0.25 * hl))
                c.drawRRect(box, P(AMBER, hl, stroke=2))
                text(
                    c,
                    w_,
                    xx,
                    yy,
                    sans(size, 650) if hl > 0.5 else f,
                    S.INK if hl > 0.5 else SOFT,
                    a=a,
                )
            else:
                text(c, w_, xx, yy, f, SOFT, a=a)
            xx += f.measureText(w_ + " ")
        yy += size + 14
    return yy


def grid_fill(c, z, x, y, w, frac, cols=64):
    """S.grid revealed row by row up to frac."""
    hgt = (len(z) // cols) * w / cols
    if frac > 0:
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(x - 2, y - 2, w + 4, (hgt + 4) * frac))
        S.grid(c, z, x, y, w, cols)
        c.restore()
    return hgt


def map_dots(c, rect, alpha_of):
    """Training dots in rect; alpha_of(class) gives each name group's opacity."""
    c.drawRRect(skia.RRect.MakeRectXY(rect, 18, 18), P(0xFFFFFFFF, 0.03))
    c.save()
    c.clipRRect(skia.RRect.MakeRectXY(rect, 18, 18), doAntiAlias=True)
    X, Y = xy(TR, rect)
    order = np.argsort([k in EVAL for k in YTR], kind="stable")  # gray first
    rad = 5 * min(1.0, rect.width() / 900) + 1
    for i in order:
        a = alpha_of(YTR[i])
        if a > 0.004:
            c.drawCircle(float(X[i]), float(Y[i]), rad, P(ncol(YTR[i]), a))
    c.restore()


def hood_labels(c, keys, a, rect, off=None):
    for k in keys:
        x, y = xy(CEN[CL.index(k)], rect)
        dx, dy = {**OFF, **(off or {})}.get(k, (0, -24))
        lab = MAPLAB.get(k, NAME[k])
        f = sans(30 if k in MAPLAB else 34, 700)
        tw = f.measureText(lab)
        tx = min(max(x + dx - tw / 2, 70), XR - tw)
        c.drawRRect(
            skia.RRect.MakeRectXY(
                skia.Rect.MakeXYWH(tx - 10, y + dy - 34, tw + 20, 46), 10, 10
            ),
            P(0xFF0E1117, 0.8 * a),
        )
        text(c, lab, tx, y + dy, f, ncol(k), a=a)


def stars(c, X, Y, a, drop, rad=22):
    for x, y in zip(X, Y):
        yy = float(y) - 70 * (1 - drop)
        c.drawCircle(float(x), yy, rad, P(0xFFFFFFFF, 0.9 * a, stroke=3))
        L(c, a, lambda: S.star(c, float(x), yy, 0xFFFFFFFF, rad * 0.65))


def pct(v):
    return f"{round(100 * float(v))}%"


# ---- screens. Each has a plan (reading-paced start times) and draws at local time lt.
Q = ["Can a model name forms", "of plants it has never seen?"]
T0, D0 = plan([("sp", 2, FADE), ("q", wc(*Q), FADE)])


def s0(c, lt):
    T = T0
    text(c, "Cattleya purpurata", 60, 700, S.italic(64), S.INK, a=r(lt, T["sp"]))
    lines(c, Q, 60, 800, 64, sans(50, 600), S.INK, r(lt, T["q"]))
    credit(c, ["Analysis: Claude for Jaret Arnold"], r(lt, T["q"]))


TT1 = ["Labels come from the posts"]
NOTE1 = ["Synonyms merge into one name."]
SUM1 = f"{N_TRAIN:,} photos, {len(CLASSES)} names."
T1, D1 = plan(
    [
        ("t", wc(*TT1), FADE),
        ("i1", 3, FADE),
        ("h1", 0, 0.5),
        ("c1", 1, FADE),
        ("i2", 3, FADE),
        ("h2", 0, 0.5),
        ("c2", 1, FADE),
        ("note", wc(*NOTE1), FADE),
        ("sum", wc(SUM1), FADE),
    ]
)


def s1(c, lt):
    T = T1
    title(c, r(lt, T["t"]), TT1)
    for j, (img, pid, word, key, y) in enumerate(
        (
            (IMG_CARNEA, EX_CARNEA, "carnea", "carnea", 360),
            (IMG_WERK, EX_WERK, "werkhauserii", "slate", 740),
        )
    ):
        a = r(lt, T[f"i{j + 1}"])
        L(c, a, lambda: S.photo(c, img, 60, y, 300, 300, 0.5, 0.45))
        text(c, "post title:", 400, y + 34, sans(28), S.DIM, a=a)
        t = TITLE[pid].split(" (Lindl.")[0]  # verbatim title, author citation dropped
        yy = marked_title(
            c, f"“{t}”", word, 400, y + 86, 34, XR - 400, a, r(lt, T[f"h{j + 1}"])
        )
        L(
            c,
            r(lt, T[f"c{j + 1}"]),
            lambda: (
                S.arrow(c, 420, yy + 6, 500, yy + 6),
                S.chip(c, key, 520, yy - 32, 34),
            ),
        )
    lines(c, NOTE1, 60, 1150, 48, sans(40), SOFT, r(lt, T["note"]))
    text(c, SUM1, 60, 1290, sans(48, 650), S.INK, a=r(lt, T["sum"]))
    credit(
        c,
        ["Photos and titles: orchoholic; Motohiro Sunouchi", "(CC BY 2.0), via Flickr"],
        r(lt, T["i2"]),
    )


TT2 = ["Each photo becomes", "1,792 numbers"]
T2, D2 = plan(
    [
        ("t", wc(*TT2), FADE),
        ("ph", 0, FADE),
        ("box", 3, FADE),
        ("grid", 0, 1.6),
        ("leg", 4, FADE),
    ]
)


def s2(c, lt):
    T = T2
    title(c, r(lt, T["t"]), TT2)
    L(c, r(lt, T["ph"]), lambda: S.photo(c, IMG_CARNEA, 60, 400, 330, 330, 0.5, 0.45))

    def box():
        S.arrow(c, 410, 565, 500, 565)
        rr = skia.RRect.MakeRectXY(
            skia.Rect.MakeXYWH(520, 430, XR - 4 - 520, 270), 18, 18
        )
        c.drawRRect(rr, P(0xFFFFFFFF, 0.05))
        c.drawRRect(rr, P(0xFFFFFFFF, 0.25, stroke=2))
        cx = (520 + XR - 4) / 2
        text(c, "two image", cx, 552, sans(48, 650), S.INK, "c")
        text(c, "models", cx, 612, sans(48, 650), S.INK, "c")

    L(c, r(lt, T["box"]), box)
    L(c, r(lt, T["grid"]), lambda: S.arrow(c, 740, 720, 740, 790))
    grid_fill(c, Z_CARNEA, 60, 820, XR - 60, S.ease((lt - T["grid"]) / 1.6))
    a = r(lt, T["leg"])
    for x, lab, z in ((60, "below average", -2.0), (440, "above average", 2.0)):
        c.drawRect(skia.Rect.MakeXYWH(x, 1336, 38, 38), P(S.zcolor(z), a))
        c.drawRect(
            skia.Rect.MakeXYWH(x, 1336, 38, 38), P(0xFFFFFFFF, 0.25 * a, stroke=1)
        )
        text(c, lab, x + 54, 1368, sans(36), SOFT, a=a)
    credit(c, ["Photo: orchoholic (CC BY 2.0), via Flickr"], r(lt, T["ph"]))


GROUPS = sorted(
    EVAL, key=lambda k: -COUNT[k]
)  # dots arrive by name, biggest group first
TT3 = ["It learns which number", "patterns go with each name."]
CAP3 = ["Flattened to 2-D: a sketch, not the model.", "Gray: rarer names."]
STEP_G = 0.12
T3, D3 = plan(
    [
        ("t", wc(*TT3), FADE),
        ("dots", 0, 0.5 + STEP_G * len(GROUPS)),
        ("cap", wc(*CAP3), FADE),
    ]
)
MAP3 = skia.Rect.MakeXYWH(60, 420, 900, 800)


def s3(c, lt):
    T = T3
    title(c, r(lt, T["t"]), TT3)

    def t_group(k):
        return T["dots"] + (0.0 if k not in EVAL else 0.4 + STEP_G * GROUPS.index(k))

    map_dots(c, MAP3, lambda k: 0.55 * r(lt, t_group(k), 0.35))
    for k in EVAL:
        hood_labels(c, [k], r(lt, t_group(k) + 0.15), MAP3)
    lines(c, CAP3, 60, 1300, 46, sans(40), SOFT, r(lt, T["cap"]))


MINI = skia.Rect.MakeXYWH(640, 560, 260, 260)
TT4 = [f"Test: {R['plants']} plants it never saw"]
SUB4 = f"{len(PRED)} photos; names from award, show and garden records"
BIG4 = ["It scores each name by weighing", "the 1,792 numbers. Highest score wins."]
PICK4 = f"Pick: {NAME[SCORES[0][1]]}. Right."
LOC4 = ["on the map"]
T4, D4 = plan(
    [
        ("t", wc(*TT4), FADE),
        ("sub", wc(SUB4), FADE),
        ("big", wc(*BIG4), FADE),
        ("ph", 1, FADE),
        ("star", wc(*LOC4), 0.6),
        ("bars", 0, 1.3),
        ("pick", wc(PICK4), FADE),
    ]
)


def s4(c, lt):
    T = T4
    title(c, r(lt, T["t"]), TT4)
    text(c, SUB4, 60, 336, sans(30), S.DIM, a=r(lt, T["sub"]))
    lines(c, BIG4, 60, 420, 52, sans(40, 600), S.INK, r(lt, T["big"]))
    L(c, r(lt, T["ph"]), lambda: S.photo(c, IMG_TEST, 60, 540, 300, 300, 0.51, 0.38))
    L(c, r(lt, T["ph"]), lambda: S.arrow(c, 210, 856, 210, 906))  # photo -> its scores
    map_dots(
        c,
        MINI,
        lambda k: r(lt, T["star"]) * (0.6 if k in ("carnea", NEAR_CAR) else 0.1),
    )
    X, Y = xy(TE[I_CAR], MINI)
    stars(c, X, Y, r(lt, T["star"]), S.ease((lt - T["star"]) / 0.5), rad=14)
    lines(c, LOC4, 640, 866, 40, sans(30), S.DIM, r(lt, T["star"]))
    for i, (p, k) in enumerate(SCORES[:5]):
        y = 920 + i * 72
        t0 = T["bars"] + 0.15 * i
        a = r(lt, t0)
        text(c, NAME[k], 60, y + 40, sans(34, 600 if i == 0 else 400), ncol(k), a=a)
        c.drawRect(skia.Rect(320, y + 16, 820, y + 34), P(S.TRACK, a))
        g = S.ease((lt - t0) / 0.6)
        c.drawRect(skia.Rect(320, y + 16, 320 + 500 * p * g, y + 34), P(ncol(k), a))
        text(
            c,
            f"{round(100 * p)}%",
            XR - 22,
            y + 40,
            sans(32, 600),
            S.INK,
            "r",
            r(lt, t0 + 0.4),
        )
    rest = 1 - sum(p for p, _ in SCORES[:5])
    text(
        c,
        f"{len(CLASSES) - 5} other names: {round(100 * rest)}% together",
        60,
        1306,
        sans(30),
        S.DIM,
        a=r(lt, T["bars"] + 0.9),
    )
    pk = r(lt, T["pick"])
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect(44, 922, XR - 4, 986), 14, 14),
        P(0xFFFFFFFF, 0.9 * pk, stroke=3),
    )
    text(c, PICK4, 60, 1390, sans(44, 650), S.INK, a=pk)
    credit(c, ["Photo: Smithsonian Gardens (CC0)"], r(lt, T["ph"]))


SMALL = skia.Rect.MakeXYWH(60, 320, 640, 640)
TT5 = ["Where it goes wrong"]
T5, D5 = plan(
    [
        ("t", wc(*TT5), FADE),
        ("map", 0, 0.4),
        ("lab", 0, FADE),
        ("star", 3, 0.6),
        ("hdr", 3, FADE),
        ("rows", 0, 1.5),
        ("rec", 4, FADE),
    ]
)


def s5(c, lt):
    T = T5
    title(c, r(lt, T["t"]), TT5)
    map_dots(
        c, SMALL, lambda k: r(lt, T["map"]) * (0.5 if k in ("roxo", "slate") else 0.12)
    )
    hood_labels(
        c,
        ["roxo", "slate"],
        r(lt, T["lab"]),
        SMALL,
        dict(slate=(-20, 44), roxo=(-10, 44)),
    )  # clear of stars
    X, Y = xy(TE[I_SCH], SMALL)
    stars(c, X, Y, r(lt, T["star"]), S.ease((lt - T["star"]) / 0.5), rad=22)
    L(
        c,
        r(lt, T["map"]),
        lambda: S.photo(c, IMG_SCH, 720, 320, XR - 4 - 720, 300, 0.56, 0.4),
    )
    lines(
        c, ["stars: its", "3 photos"], 720, 676, 40, sans(30), S.DIM, r(lt, T["star"])
    )
    text(c, "Its 3 photos' scores:", 60, 1030, sans(36, 600), S.INK, a=r(lt, T["hdr"]))
    for j, k in enumerate(SCH_KEYS):
        y = 1090 + j * 56
        a = r(lt, T["rows"] + 0.4 * j)
        text(c, f"photo {j + 1}", 60, y, sans(34), S.DIM, a=a)
        text(c, "coerulea", 220, y, sans(34, 600), ncol("slate"), a=a)
        text(c, pct(PROB[k]["slate"]), 480, y, sans(34, 650), S.INK, "r", a)
        text(c, "schusteriana", 540, y, sans(34, 600), ncol("roxo"), a=a)
        text(c, pct(PROB[k]["roxo"]), 900, y, sans(34, 650), S.INK, "r", a)
    S.segs(
        c,
        [
            ("on record  ", sans(38), S.DIM),
            (NAME["roxo"], sans(38, 650), ncol("roxo")),
            ("    model  ", sans(38), S.DIM),
            (NAME["slate"], sans(38, 650), ncol("slate")),
        ],
        60,
        1300,
        a=r(lt, T["rec"]),
    )
    credit(c, ["Photo: Smithsonian Gardens (CC0)"], r(lt, T["map"]))


TT6 = ["Grade each pick", "against the record"]
HDR6 = "Share named right, per form:"
NOTE6 = [f"({N_EVAL} forms with {MIN_PLANTS}+ test plants)"]
AVG6 = "Average, each form equal:"
CLR6 = ["same method, colors only"]
T6, D6 = plan(
    [
        ("t", wc(*TT6), FADE),
        ("hdr", wc(HDR6), FADE),
        ("note", wc(*NOTE6), FADE),
        ("bars", 0, 0.6 + 0.15 * N_EVAL),
        ("avg", wc(AVG6), FADE),
        ("m", 2, FADE),
        ("h", wc(*CLR6), FADE),
    ]
)


def s6(c, lt):
    T = T6
    title(c, r(lt, T["t"]), TT6)
    text(c, HDR6, 60, 410, sans(36, 600), S.INK, a=r(lt, T["hdr"]))
    for i, k in enumerate(sorted(EVAL, key=lambda k: -REC[k][0] / REC[k][1])):
        n_right, n = REC[k]
        y = 474 + i * 72
        t0 = T["bars"] + 0.15 * i
        a = r(lt, t0)
        g = S.ease((lt - t0) / 0.6)
        text(c, NAME[k], 60, y + 40, sans(34, 600), ncol(k), a=a)
        c.drawRect(skia.Rect(300, y + 16, 760, y + 34), P(S.TRACK, a))
        c.drawRect(
            skia.Rect(300, y + 16, 300 + 460 * n_right / n * g, y + 34), P(S.INK, a)
        )
        text(
            c,
            f"{n_right} of {n}",
            XR - 22,
            y + 40,
            sans(32),
            S.DIM,
            "r",
            r(lt, t0 + 0.4),
        )
    lines(c, NOTE6, 60, 456, 40, sans(30), S.DIM, r(lt, T["note"]))
    text(c, AVG6, 60, 1110, sans(38), SOFT, a=r(lt, T["avg"]))
    a = r(lt, T["m"])
    text(c, f"{BA_CLIP}%", 60, 1240, sans(100, 650), S.INK, a=a)
    text(c, "the model", 300, 1218, sans(40, 600), S.INK, a=a)
    a = r(lt, T["h"])
    text(c, f"{BA_HIST}%", 60, 1380, sans(100, 650), S.DIM, a=a)
    lines(c, CLR6, 300, 1358, 44, sans(40), S.DIM, a)
    credit(c, ["Analysis: Claude for Jaret Arnold"], r(lt, T["bars"]))


# (screen, step shown in the header, seconds on screen from its reading plan)
SCREENS = [
    (s0, None, D0),
    (s1, 1, D1),
    (s2, 2, D2),
    (s3, 3, D3),
    (s4, 4, D4),
    (s5, 4, D5),
    (s6, 5, D6),
]
STARTS = np.cumsum([0] + [s[2] for s in SCREENS])
DUR = float(STARTS[-1])


def frame_at(t):
    surf, c = S.new_surface()
    text(c, "ADVENT OF CLAUDE SCIENCE · DAY 11", 60, 96, S.mono(36), S.DIM)
    n = len(SCREENS)
    i = min(int(np.searchsorted(STARTS, t, side="right")) - 1, n - 1)
    fn, step, dur = SCREENS[i]
    lt = t - STARTS[i]
    fin = S.ease(lt / XF) if i > 0 else 1.0
    fout = 1 - S.ease((lt - (dur - XF)) / XF) if i < n - 1 else 1.0
    if step:  # the step label holds still when the neighboring screen has the same step
        a_in = 1.0 if (i > 0 and SCREENS[i - 1][1] == step) else fin * r(lt, 0)
        a_out = 1.0 if (i < n - 1 and SCREENS[i + 1][1] == step) else fout
        text(c, f"STEP {step} OF 5", 60, 186, S.mono(34, 500), AMBER, a=a_in * a_out)
    L(c, fin * fout, lambda: fn(c, lt))
    return surf


def final(i):
    """Screen i fully built, just before its fade-out."""
    return frame_at(float(STARTS[i]) + SCREENS[i][2] - XF - 0.05)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    print(
        "starts", [round(float(s), 2) for s in STARTS[:-1]], "duration", round(DUR, 2)
    )
    if mode == "video":
        S.encode(f"{HERE}/explainer.mp4", int(round(DUR * 30)), frame_at)
    if mode == "stills":
        for i, name in ((3, "learn"), (4, "test"), (6, "grade")):
            S.save(final(i), f"{HERE}/explainer_{name}.png")
    if mode == "frames":
        os.makedirs(sys.argv[2], exist_ok=True)
        for i in range(len(SCREENS)):
            S.save(final(i), os.path.join(sys.argv[2], f"frame_{i}.png"))
