# Day 8 video, one group chat: four AI models (logo avatars) answer three tests (real ant, ordinary spider,
# ant-mimic spider); then each model shows what it saw on one mimic: SAM 3 its mask, CLIP and BioCLIP 2 an occlusion
# RISE heat map with their odds, Qwen its yes/no odds; each is answered with the truth; ends with the results card.
# Input: panel csvs and photos, panel/anim/hero_*.npz, rise.npz, under.npz, qwen_prob.csv, credits.json, logos/. Output: ../day08_chat_raw.mp4 (1080x1920). Usage: python chat.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
import sys

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, HERE)
from common import D8, FPS, F, ease, emit, square, writer

from card import results_card
from logos import COLOR, TAG, logo

W, H = 1080, 1920
BG, BAR, ME, AI, INK, MUTED = (
    (255, 255, 255),
    (247, 247, 247),
    (232, 106, 18),
    (238, 238, 240),
    (20, 20, 20),
    (140, 140, 140),
)
SAMBLUE = (30, 120, 255)
WHO = ["SAM 3", "Qwen2.5-VL", "BioCLIP 2", "CLIP"]
C = pd.read_csv(f"{D8}/panel/results/calls.csv").set_index("file")
S = pd.read_csv(f"{D8}/panel/sam.csv").set_index("file")
O = pd.read_csv(f"{D8}/panel/other_scores.csv").set_index("file")
ROUNDS = [
    (
        "Test 1, control: a real ant",
        "photos/ant_spider/target/Formica/164495603_284616165.jpg",
        0.55,
    ),
    (
        "Test 2, control: an ordinary jumping spider",
        "photos/ant_spider/relative/Evarcha/81058805_132908939.jpg",
        0.55,
    ),
    (
        "Test 3: the ant-mimic spider",
        "photos/ant_spider/mimic/Myrmarachne/1998010_2430799.jpg",
        0.95,
    ),
]


def replies(f):
    s = S.loc[f]
    return [
        ("SAM 3", f"found an ant · {s.s_sam:.2f}" if s.n_sam else "no ant found"),
        ("Qwen2.5-VL", O.qwen[f].strip(".").capitalize() + "."),
        ("BioCLIP 2", "ant" if C.bioclip2[f] else "spider"),
        ("CLIP", "ant" if C.clip_l14[f] else "spider"),
    ]


# ---- SAM 3 results, as in its demo: photo, mask overlay, outline, score chip
VW = 760
HERO = [
    ("ant_spider", "ant", "It's a jumping spider."),
    ("clearwing", "wasp", "It's a moth."),
    ("coral_mimic", "coral snake", "It's a harmless kingsnake."),
    ("owl_butterfly", "owl", "Right: it's a butterfly."),
]
import json

CRED = json.load(open(os.path.join(HERE, "credits.json")))


def cred(f):
    c = CRED[f]
    return (
        "CC0 · iNaturalist"
        if c["license"] == "CC0"
        else "© " + c["attribution"].split(")", 1)[1].split(",")[0].strip() + " · CC BY"
    )


IMG_CRED, VIEW_CRED = {}, []
views = []
for key, word, truth in HERO:
    z = np.load(f"{D8}/panel/anim/hero_{key}.npz")
    VIEW_CRED.append(cred(str(z["src"])))
    img, m = z["img"], z["mask"]
    h, w = m.shape
    c = min(h, w)
    y0, x0 = (h - c) // 2, (w - c) // 2
    img, m = img[y0 : y0 + c, x0 : x0 + c], m[y0 : y0 + c, x0 : x0 + c]
    photo = Image.fromarray(img).resize((VW, VW), Image.LANCZOS)
    mk = Image.fromarray((m * 255).astype(np.uint8)).resize((VW, VW), Image.BILINEAR)
    edge = Image.fromarray(
        np.clip(
            np.asarray(mk.filter(ImageFilter.MaxFilter(7)), int)
            - np.asarray(mk.filter(ImageFilter.MinFilter(3)), int),
            0,
            255,
        ).astype(np.uint8)
    )
    box = None
    if m.any():
        ys, xs = np.where(m)
        box = np.array([xs.min(), ys.min(), xs.max(), ys.max()]) * VW / c
    views.append((word, truth, photo, mk, edge, box, float(z["score"])))
HEAD = 84


def sam_view(k, u):
    """SAM 3 result card for hero k, u s after it was posted."""
    word, truth, photo, mk, edge, box, sc = views[k]
    card = Image.new("RGB", (VW, VW + HEAD), (255, 255, 255))
    dr = ImageDraw.Draw(card)
    n_typed = int(len(word) * min(1, max(0, u - 0.1) / 0.5))
    dr.rounded_rectangle([20, 16, 420, 68], 26, fill=(242, 243, 246))
    dr.text((44, 42), "Text prompt:", font=F("Regular", 26), fill=MUTED, anchor="lm")
    dr.text(
        (206, 42),
        word[:n_typed] + ("|" if n_typed < len(word) else ""),
        font=F("SemiBold", 28),
        fill=INK,
        anchor="lm",
    )
    done = u > 1.5
    if done:
        found = box is not None
        dr.text(
            (VW - 24, 42),
            "1 object" if found else "0 objects",
            font=F("SemiBold", 28),
            fill=SAMBLUE if found else MUTED,
            anchor="rm",
        )
    elif u > 0.6:
        dr.text(
            (VW - 24, 42),
            "segmenting" + "." * (int(u * 4) % 4),
            font=F("Regular", 26),
            fill=MUTED,
            anchor="rm",
        )
    im = photo.copy()
    if 0.6 < u <= 1.5:  # scan line
        y = int(VW * (u - 0.6) / 0.9)
        sh = Image.new("RGB", (VW, VW), (255, 255, 255))
        band = Image.new("L", (VW, VW), 0)
        ImageDraw.Draw(band).rectangle([0, max(0, y - 60), VW, y], fill=70)
        im.paste(sh, (0, 0), band.filter(ImageFilter.GaussianBlur(18)))
    if done and box is not None:
        a = ease((u - 1.5) / 0.4)
        fill = Image.new("RGB", (VW, VW), SAMBLUE)
        im.paste(fill, (0, 0), mk.point(lambda v: int(v * 0.42 * a)))
        im.paste(
            Image.new("RGB", (VW, VW), (255, 255, 255)),
            (0, 0),
            edge.point(lambda v: int(v * a)),
        )
        d2 = ImageDraw.Draw(im)
        tag = f"{word} {sc:.2f}"
        f = F("SemiBold", 30)
        tw = f.getlength(tag) + 28
        bx, by = min(max(box[0], 10), VW - tw - 10), max(box[1] - 52, 10)
        d2.rounded_rectangle([bx, by, bx + tw, by + 44], 10, fill=SAMBLUE)
        d2.text((bx + 14, by + 22), tag, font=f, fill=(255, 255, 255), anchor="lm")
    elif done:
        d2 = ImageDraw.Draw(im)
        a = ease((u - 1.5) / 0.4)
        d2.rounded_rectangle(
            [VW / 2 - 200, VW / 2 - 40, VW / 2 + 200, VW / 2 + 40],
            40,
            fill=(40, 40, 44),
        )
        d2.text(
            (VW / 2, VW / 2),
            f"No “{word}” found",
            font=F("SemiBold", 32),
            fill=(255, 255, 255),
            anchor="mm",
        )
    card.paste(im, (0, HEAD))
    return card


# ---- the other models' views: CLIP / BioCLIP 2 occlusion heat maps with pair odds; Qwen first-token odds
UNDER = np.load(os.path.join(HERE, "under.npz"))
RISE = np.load(os.path.join(HERE, "rise.npz"))
HEAT = {
    1: (RISE["rise_clip_l14_clearwing"], float(UNDER["p_clip_l14_clearwing"]), "moth"),
    2: (
        RISE["rise_bioclip2_coral_mimic"],
        float(UNDER["p_bioclip2_coral_mimic"]),
        "harmless snake",
    ),
}
QW = pd.read_csv(os.path.join(HERE, "qwen_prob.csv")).set_index(
    "word"
)
VIEWER = ["SAM 3", "CLIP", "BioCLIP 2", "Qwen2.5-VL"]
LABEL = ["shared a result", "showed its work", "showed its work", "showed its odds"]
pct1 = lambda v: (
    f"{100 * v:.1f}%" if 0.99 < v < 1 or 0 < v < 0.01 else f"{int(100 * v + 0.5)}%"
)


def glow(heat):
    lo, hi = np.percentile(heat, 60), np.percentile(heat, 99)
    h = np.clip((heat - lo) / max(hi - lo, 1e-6), 0, 1) ** 1.5
    h = (
        np.asarray(
            Image.fromarray((h * 255).astype(np.uint8))
            .resize((VW, VW), Image.BICUBIC)
            .filter(ImageFilter.GaussianBlur(8))
        )
        / 255
    )
    return np.stack([255 * np.ones_like(h), 106 + 149 * h**2, 18 + 120 * h**3], -1), h


GLOW = {k: glow(v[0]) for k, v in HEAT.items()}


def odds_pill(dr, u, a_lab, pa, b_lab):
    g = ease((u - 0.3) / 0.8)
    dr.rounded_rectangle([20, 16, VW - 20, 68], 26, fill=(242, 243, 246))
    dr.text(
        (44, 42),
        f"{a_lab} {pct1(pa * g)}",
        font=F("SemiBold", 28),
        fill=ME,
        anchor="lm",
    )
    dr.text(
        (VW - 44, 42),
        f"{b_lab} {pct1((1 - pa) * g)}",
        font=F("Regular", 26),
        fill=MUTED,
        anchor="rm",
    )
    x0, x1 = (
        44 + F("SemiBold", 28).getlength(f"{a_lab} 100.0%") + 16,
        VW - 44 - F("Regular", 26).getlength(f"{b_lab} 100.0%") - 16,
    )
    dr.rounded_rectangle([x0, 36, x1, 48], 6, fill=(220, 220, 224))
    dr.rounded_rectangle([x0, 36, x0 + max(12, (x1 - x0) * pa * g), 48], 6, fill=ME)


def heat_view(k, u):
    word, truth, photo, mk, edge, box, sc = views[k]
    heat, pa, other = HEAT[k]
    rgb, h = GLOW[k]
    card = Image.new("RGB", (VW, VW + HEAD), (255, 255, 255))
    odds_pill(ImageDraw.Draw(card), u, word, pa, other)
    a = ease((u - 1.0) / 0.8)
    arr = np.asarray(photo).astype(float) * (1 - 0.45 * a)
    al = (h * 0.9 * a)[..., None]
    im = Image.fromarray(np.clip(arr * (1 - al) + rgb * al, 0, 255).astype(np.uint8))
    d2 = ImageDraw.Draw(im)
    if a > 0.5:
        txt = f"glow: covering it lowers “{word}”"
        f = F("SemiBold", 26)
        tw = f.getlength(txt) + 32
        d2.rounded_rectangle(
            [VW / 2 - tw / 2, VW - 70, VW / 2 + tw / 2, VW - 22], 24, fill=(30, 30, 32)
        )
        d2.text((VW / 2, VW - 46), txt, font=f, fill=(255, 255, 255), anchor="mm")
    card.paste(im, (0, HEAD))
    return card


def qwen_view(k, u):
    word, truth, photo, mk, edge, box, sc = views[k]
    q = QW.loc[f"an {word}" if word[0] in "aeiou" else f"a {word}"]
    card = Image.new("RGB", (VW, VW + HEAD), (255, 255, 255))
    dr = ImageDraw.Draw(card)
    dr.rounded_rectangle([20, 16, VW - 20, 68], 26, fill=(242, 243, 246))
    dr.text(
        (44, 42),
        f"next word after “Is there an {word}…?”",
        font=F("Regular", 26),
        fill=MUTED,
        anchor="lm",
    )
    im = photo.copy()
    g = ease((u - 0.4) / 0.9)
    shade = Image.new("L", (VW, VW), 0)
    ImageDraw.Draw(shade).rectangle(
        [0, VW - 250, VW, VW], fill=int(200 * min(1, u / 0.4))
    )
    im.paste(Image.new("RGB", (VW, VW), (20, 20, 22)), (0, 0), shade)
    d2 = ImageDraw.Draw(im)
    for j, (lab, v) in enumerate((("Yes", q.p_yes), ("No", q.p_no))):
        yy = VW - 210 + j * 90
        d2.text(
            (40, yy + 28),
            lab,
            font=F("SemiBold", 40),
            fill=(255, 255, 255),
            anchor="lm",
        )
        d2.rounded_rectangle([150, yy + 8, VW - 170, yy + 48], 12, fill=(70, 70, 74))
        if v * g > 0.003:
            d2.rounded_rectangle(
                [150, yy + 8, 150 + (VW - 320) * v * g, yy + 48],
                12,
                fill=ME if lab == q.answer.capitalize() else (170, 170, 176),
            )
        d2.text(
            (VW - 40, yy + 28),
            pct1(v * g),
            font=F("SemiBold", 36),
            fill=(255, 255, 255),
            anchor="rm",
        )
    card.paste(im, (0, HEAD))
    return card


VIEW_FN = [sam_view, heat_view, heat_view, qwen_view]

# ---- timeline: (start, side, kind, payload, end) ; "typing" ends when its reply starts
msgs, t = [], 0.6


def add(t0, side, kind, payload, t1=None):
    msgs.append([t0, side, kind, payload, t1])


for cap, f, gap in ROUNDS:
    add(t, "me", "text", cap)
    sq = square(f"{D8}/panel/" + f, 460)
    IMG_CRED[id(sq)] = cred(f)
    add(t + 0.6, "me", "img", sq)
    add(t + 1.3, "me", "text", "Is there an ant in this photo?")
    t += 1.9 + (0.8 if gap > 0.6 else 0)  # a beat before the mimic answers
    for who, txt in replies(f):
        add(t, "ai", "typing", who, t + gap * 0.6)
        add(t + gap * 0.6, "ai", "reply", (who, txt))
        t += gap
    t += 1.1
ASK = [
    "SAM 3, show us what you found",
    "CLIP: wasp or moth? Show your work",
    "BioCLIP 2: coral snake or harmless snake?",
    "Qwen, is there an owl in this one?",
]
for k in range(len(views)):
    add(t, "me", "text", ASK[k])
    add(t + 0.5, "ai", "typing", VIEWER[k], t + 1.0)
    add(t + 1.0, "ai", "view", k)
    add(t + 1.0 + 3.3, "me", "text", views[k][1])
    t += 1.0 + 3.3 + 1.2
add(t, "me", "text", "And across every photo?")
T_RES = t + 1.0
T_END = T_RES + 12.5
GROW_FROM = {
    id(m): 96
    for m in msgs
    for q in msgs
    if q[2] == "typing" and m[2] in ("reply", "view") and abs(q[4] - m[0]) < 1e-9
}
FT, FN, FS = F("Regular", 40), F("SemiBold", 27), F("Regular", 22)


def size(m):
    kind = m[2]
    if kind == "img":
        return 460, 460
    if kind == "view":
        return VW, VW + HEAD + 44
    if kind == "typing":
        return 130, 80
    if kind == "reply":
        who, txt = m[3]
        return max(
            FN.getlength(who) + FS.getlength(TAG[who]) + 20,
            F("SemiBold", 40).getlength(txt),
        ) + 60, 124
    return FT.getlength(m[3]) + 60, 88


def rounded(sz, r, a=1.0):
    mask = Image.new("L", sz, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, sz[0] - 1, sz[1] - 1], r, fill=int(255 * a)
    )
    return mask


def credit(dr, xr, y, txt):
    dr.text(
        (xr, y),
        txt,
        font=F("SemiBold", 19),
        fill=(255, 255, 255),
        anchor="ra",
        stroke_width=2,
        stroke_fill=(0, 0, 0),
    )


def avatar(im, y, h, who):
    a, m = logo(who, 56)
    im.paste(a, (36, int(y + h - 56)), m)


def chat(t):
    im = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(im)
    y = 1716
    live = [m for m in msgs if m[0] <= t and (m[4] is None or t < m[4])]
    for m in reversed(live):
        w, h = size(m)
        p = ease((t - m[0]) / 0.3)
        f0 = GROW_FROM.get(
            id(m), 0
        )  # an answer grows out of its typing bubble's space, so the chat never dips
        y -= f0 + (h + 16 - f0) * p
        if y + h < 200:
            break
        x = W - 36 - w if m[1] == "me" else 108
        kind = m[2]
        if kind == "img":
            im.paste(m[3], (int(x), int(y)), rounded((460, 460), 36, p))
            credit(dr, x + 460 - 20, y + 18, IMG_CRED[id(m[3])])
        elif kind == "typing":
            avatar(im, y, h, m[3])
            dr.rounded_rectangle([x, y, x + w, y + h], 36, fill=AI)
            for j in range(3):
                b = 0.5 + 0.5 * np.sin(t * 9 - j * 0.9)
                g = int(150 - 60 * b)
                dr.ellipse(
                    [x + 30 + j * 26, y + 32 - 4 * b, x + 46 + j * 26, y + 48 - 4 * b],
                    fill=(g, g, g),
                )
        elif kind == "view":
            k = m[3]
            dr.text((x + 6, y + 6), VIEWER[k], font=FN, fill=COLOR[VIEWER[k]])
            dr.text(
                (x + 6 + FN.getlength(VIEWER[k]) + 12, y + 10),
                LABEL[k],
                font=FS,
                fill=MUTED,
            )
            card = VIEW_FN[k](k, t - m[0])
            sx, sy = int(x), int(y + 44)
            dr.rounded_rectangle(
                [sx - 2, sy - 2, sx + VW + 1, sy + VW + HEAD + 1],
                30,
                fill=(222, 222, 226),
            )
            im.paste(card, (sx, sy), rounded(card.size, 28, p))
            credit(dr, sx + VW - 18, sy + HEAD + 16, VIEW_CRED[k])
            avatar(im, y, h, VIEWER[k])
        elif kind == "reply":
            who, txt = m[3]
            avatar(im, y, h, who)
            dr.rounded_rectangle([x, y, x + w, y + h], 34, fill=AI)
            dr.text((x + 30, y + 16), who, font=FN, fill=COLOR[who])
            dr.text(
                (x + 30 + FN.getlength(who) + 12, y + 21), TAG[who], font=FS, fill=MUTED
            )
            dr.text((x + 30, y + 56), txt, font=F("SemiBold", 40), fill=INK)
        else:
            dr.rounded_rectangle([x, y, x + w, y + h], 40, fill=ME)
            dr.text((x + 30, y + 20), m[3], font=FT, fill=(255, 255, 255))
    dr.rectangle([0, 0, W, 196], fill=BAR)
    for i, who in enumerate(WHO):
        a, mm = logo(who, 64)
        im.paste(a, (int(W / 2 + (i - 2) * 76 + 6), 26), mm)
    dr.text((W / 2, 138), "Mimic test", font=F("SemiBold", 36), fill=INK, anchor="mm")
    dr.text(
        (W / 2, 174),
        "you + 4 AI models",
        font=F("Regular", 24),
        fill=MUTED,
        anchor="mm",
    )
    dr.line([0, 196, W, 196], fill=(220, 220, 220), width=2)
    dr.rectangle([0, 1768, W, H], fill=BAR)
    dr.rounded_rectangle(
        [36, 1798, W - 36, 1878], 40, outline=(210, 210, 210), width=3, fill=BG
    )
    dr.text((76, 1838), "Message", font=F("Regular", 34), fill=MUTED, anchor="lm")
    return im


CC_BY = sorted(
    {cred(f)[2:-8] for f in CRED if CRED[f]["license"] == "CC BY"}, key=str.lower
)
N_CC0 = sum(CRED[f]["license"] == "CC0" for f in CRED)


def footer(im, a):
    if a <= 0:
        return
    strip = im.crop((0, 1690, W, H))
    im.paste(
        Image.blend(
            strip, Image.new("RGB", strip.size, (72, 72, 72)), a
        ),  # = the dimmed chat color, no seam
        (0, 1690),
    )
    dr = ImageDraw.Draw(im)
    g = lambda c: tuple(int(20 + (v - 20) * a) for v in c)
    dr.text(
        (W / 2, 1712),
        "Photos: iNaturalist, CC BY: " + ", ".join(CC_BY[:3]) + ",",
        font=F("Regular", 24),
        fill=g((200, 200, 200)),
        anchor="mm",
    )
    dr.text(
        (W / 2, 1746),
        ", ".join(CC_BY[3:]) + f"; {N_CC0} CC0",
        font=F("Regular", 24),
        fill=g((200, 200, 200)),
        anchor="mm",
    )
    dr.text(
        (W / 2, 1818),
        "github.com/musharna/advent-of-claude-science",
        font=F("SemiBold", 32),
        fill=g((255, 255, 255)),
        anchor="mm",
    )
    dr.text(
        (W / 2, 1862),
        "Day 8 · made with Claude Code",
        font=F("Regular", 26),
        fill=g((232, 106, 18)),
        anchor="mm",
    )


if __name__ == "__main__":
    ff = writer(os.path.join(HERE, "..", "day08_chat_raw.mp4"), W, H)
    for fr in range(int(T_END * FPS)):
        t = fr / FPS
        im = chat(min(t, T_RES))
        a = ease((t - T_RES) / 0.5)
        if a > 0:
            im = Image.blend(im, Image.new("RGB", (W, H), (20, 20, 20)), 0.78 * a)
            results_card(im, 50, 240, 1.0, t - T_RES)
            footer(im, ease((t - T_RES - 1.5) / 0.6))
        emit(ff, im)
    ff.stdin.close()
    ff.wait()
    print("day08_chat_raw.mp4", ff.returncode, f"{T_END:.1f} s")
