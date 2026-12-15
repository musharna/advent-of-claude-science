"""Post 3 animation: one short scene per disguise kind (mimicry tag, masquerade outline, camouflage search that finds
nothing, false-head boxes), then a 2x2 summary. Per-photo calls: fixed/v4_calls_clip_l14.csv (spider zero=True),
panel4/sam4.csv (seahorse best 0.0); rates as in stills.py. Output post3_fieldguide.mp4 (1080x1350, 30 fps).
Usage: .venv-video/bin/python -I post3_guide_anim.py [t ...]  (times = stills to fhvid/)"""

import multiprocessing as mp
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import skia
from PIL import Image, ImageOps

import masquerade as M
import post2_falsehead_anim as P2

W, H, FPS, E, C, text, stroke = M.W, M.H, M.FPS, M.E, M.C, M.text, M.stroke
INK, DIM, RULE, RED = M.INK, M.DIM, M.RULE, M.BAD_R
SERIF_I, SANS, SANS_SB, SANS_B = M.SERIF_I, M.SANS, M.SANS_SB, M.SANS_B
BLUE, AMBER = (46, 104, 170), (196, 128, 36)
PX, PY, PW, PH = 60, 250, 960, 720
SPIDER = "/home/mjarnold/advent-of-claude-science/day08-mimics/panel/photos/ant_spider/mimic/Myrmarachne/1998010_2430799.jpg"
SEAHORSE = "/home/mjarnold/advent-work/mimics/panel4/photos/coral_seahorse/mimic/Hippocampus_bargibanti/258432376_463666305.jpg"
SEAHORSE_BOX = (355, 375, 640, 885)  # body in the 1024 px photo, placed by eye


def plate_from(path, cx, cy, width):
    """4:3 crop of `width` px centered near (cx, cy) in the <=1024 px photo; returns the array and a mapper."""
    im = Image.open(path).convert("RGB")
    im.thumbnail((1024, 1024))
    im = ImageOps.autocontrast(im, cutoff=0.5)
    width = min(width, im.width, im.height * PW / PH)
    hgt = width * PH / PW
    l = min(max(cx - width / 2, 0), im.width - width)
    t = min(max(cy - hgt / 2, 0), im.height - hgt)
    a = np.asarray(
        im.crop((int(l), int(t), int(l + width), int(t + hgt))).resize(
            (PW, PH), Image.LANCZOS
        )
    )
    s = PW / width
    return a, lambda x, y: (PX + (x - l) * s, PY + (y - t) * s)


def sk(a):
    return M.sk(np.dstack([a, np.full(a.shape[:2], 255)]))


SP_A, _ = plate_from(SPIDER, 540, 320, 960)
SH_A, SH_MAP = plate_from(SEAHORSE, 512, 610, 1024)
SH_RECT = (*SH_MAP(*SEAHORSE_BOX[:2]), *SH_MAP(*SEAHORSE_BOX[2:]))
TW = M.PL["twig_stick"]
FH = P2.SH[0]
PLATES = [sk(SP_A), TW["img"], sk(SH_A), FH["img"]]

SCENES = [  # kind, name, verdict, verdict color, evidence strength, stat line, small line
    (
        "mimicry",
        "Look dangerous",
        "Fools AI that names the photo",
        RED,
        "strong",
        "Ant-mimic spiders called “ant”: 70%. Real spiders: 3%.",
        "CLIP, iNaturalist photos",
    ),
    (
        "masquerade",
        "Look like a thing",
        "Fools AI that names the photo",
        RED,
        "strong",
        "Stick insects called “twig”: 76%. Other insects: 4%.",
        "CLIP, iNaturalist photos",
    ),
    (
        "camouflage",
        "Blend in",
        "Hides some animals from AI",
        AMBER,
        "mixed",
        "Pygmy seahorses missed: 74%. Other seahorses: 18%.",
        "SAM 3. Leaf-tailed geckos missed 35% vs 0%; bark moths 2% vs 7%.",
    ),
    (
        "false heads",
        "Misdirect",
        "May fool AI that finds body parts",
        AMBER,
        "suggestive",
        "Head put at the tail end: 28% of hairstreaks, 5% of relatives.",
        "SAM 3, iNaturalist photos",
    ),
]
T_S0, DUR = 3.0, 8.5
T_SUM = T_S0 + 4 * DUR
T_STOP = T_SUM + 7.0


def pill(c, x, y, s, col, a, size=28):
    if a <= 0.003:
        return
    lw = M.font(SANS_SB, size).measureText(s) + 22
    x = min(max(x, PX), PX + PW - lw)
    c.drawRect(
        skia.Rect.MakeXYWH(x, y, lw, size + 14),
        skia.Paint(AntiAlias=True, Color4f=C(col, a)),
    )
    text(c, s, x + 11, y + size + 2, size, SANS_SB, (255, 255, 255), a)


def hanging_tag(c, u, a, word, t_in=0.8):
    """CLIP's call as the masquerade video's specimen tag, dropping in at the plate's lower left."""
    drop = (1 - E(u, t_in, t_in + 0.6)) * -60
    tx, ty = PX + 250, PY + PH - 40 + drop
    ta = a * E(u, t_in, t_in + 0.4)
    pin = (tx - 175, PY + PH - 120)
    c.drawLine(pin[0], pin[1], tx - 168, ty - 2, stroke(DIM, ta, 2))
    c.drawCircle(pin[0], pin[1], 7, skia.Paint(AntiAlias=True, Color4f=C(RED, ta)))
    M.tag(c, tx, ty, "CLIP says", f"“{word}”", RED, ta)


def scene_body(c, i, u, a):
    if i == 0:
        hanging_tag(c, u, a, "an ant")
        pill(
            c, PX + PW - 360, PY + 24, "It’s a jumping spider", BLUE, a * E(u, 2.6, 3.1)
        )
    elif i == 1:
        r = E(u, 2.2, 3.0)
        if r > 0:
            c.drawImage(
                TW["dim"],
                PX,
                PY,
                skia.SamplingOptions(),
                skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a * r)),
            )
            ring = TW["ring"] & (TW["ang"] <= E(u, 2.2, 3.4) * 1.02)
            rgba = np.zeros((PH, PW, 4), np.uint8)
            rgba[ring] = (*M.TAG, 255)
            c.drawImage(
                M.sk(rgba),
                PX,
                PY,
                skia.SamplingOptions(),
                skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a)),
            )
        hanging_tag(c, u, a, "a twig")
        pill(c, PX + PW - 360, PY + 24, "It’s a stick insect", BLUE, a * E(u, 2.8, 3.3))
    elif i == 2:
        # SAM 3's search: a box roams the photo, then comes back empty
        sa = a * E(u, 0.6, 0.9) * (1 - E(u, 2.5, 2.8))
        if sa > 0:
            # along the top and right edges, around the seahorse, never over it
            p = E(u, 0.6, 2.5) * 2
            if p < 1:
                bx, by = PX + 150 + (PW - 300) * p, PY + 90
            else:
                bx, by = PX + PW - 150, PY + 90 + (PH - 180) * (p - 1)
            c.drawRect(
                skia.Rect.MakeXYWH(bx - 90, by - 70, 180, 140),
                stroke((255, 255, 255), sa, 4),
            )
            pill(c, bx - 90, by - 114, "SAM 3: “seahorse”?", DIM, sa, 24)
        pill(c, PX + 24, PY + 24, "SAM 3: no seahorse found", RED, a * E(u, 2.7, 3.1))
        ra = E(u, 3.3, 4.2)
        if ra > 0:
            x0, y0, x1, y1 = SH_RECT
            rect = skia.Rect.MakeLTRB(x0 - 30, y0 - 30, x1 + 30, y1 + 30)
            c.drawArc(rect, -90, 360 * ra, False, stroke(BLUE, a, 5))
            pill(c, x1 + 20, y0 + 40, "pygmy seahorse", BLUE, a * E(u, 3.9, 4.3))
    else:
        P2.trace(c, FH["ai"], E(u, 0.8, 1.6), RED, a)
        P2.label(c, FH["ai"], "SAM 3: “head”", RED, a * E(u, 1.4, 1.8))
        P2.trace(c, FH["real"], E(u, 2.6, 3.3), BLUE, a)
        P2.label(c, FH["real"], "real head", BLUE, a * E(u, 3.1, 3.5))


def scene(c, t, i):
    u = t - (T_S0 + i * DUR)
    if u < 0 or u > DUR:
        return
    kind, name, verdict, vcol, _, stat, small = SCENES[i]
    a = E(u, 0.0, 0.4) * (1 - E(u, DUR - 0.4, DUR))
    text(c, f"{i + 1} of 4  ·  {kind}", PX, 120, 30, SANS_SB, DIM, a)
    text(c, name, PX, 190, 56, SERIF_I, INK, a)
    c.drawImage(
        PLATES[i],
        PX,
        PY,
        skia.SamplingOptions(),
        skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), a)),
    )
    c.drawRect(skia.Rect.MakeXYWH(PX, PY, PW, PH), stroke(INK, a * 0.35, 1.5))
    scene_body(c, i, u, a)
    sa = a * E(u, 3.6, 4.0)
    text(c, verdict, PX, PY + PH + 72, 40, SANS_SB, vcol, sa)
    text(c, stat, PX, PY + PH + 128, 32, SANS, INK, sa)
    text(c, small, PX, PY + PH + 172, 26, SANS, DIM, sa)


def title(c, t):
    a = E(t, 0.0, 0.5) * (1 - E(t, T_S0 - 0.5, T_S0 - 0.1))
    text(c, "Four ways animals disguise.", W / 2, 600, 60, SERIF_I, INK, a, "center")
    text(
        c,
        "What does each one do to AI?",
        W / 2,
        680,
        60,
        SERIF_I,
        INK,
        a * E(t, 0.6, 1.1),
        "center",
    )


THUMB_W, THUMB_H = 470, 300
THUMBS = []
for img in PLATES:
    arr = np.asarray(
        Image.fromarray(img.toarray()[..., :3]).resize(
            (THUMB_W, int(THUMB_W * PH / PW)), Image.LANCZOS
        )
    )
    top = (arr.shape[0] - THUMB_H) // 2
    THUMBS.append(sk(arr[top : top + THUMB_H]))


def summary(c, t):
    a = E(t, T_SUM, T_SUM + 0.5)
    if a <= 0:
        return
    text(
        c,
        "What each disguise does to AI",
        W / 2,
        120,
        44,
        SERIF_I,
        INK,
        a,
        "center",
    )
    for k, (kind, name, verdict, vcol, strength, _, _) in enumerate(SCENES):
        ka = a * E(t, T_SUM + 0.3 + 0.35 * k, T_SUM + 0.8 + 0.35 * k)
        x, y = 60 + (k % 2) * (THUMB_W + 20), 170 + (k // 2) * 500
        c.drawImage(
            THUMBS[k],
            x,
            y,
            skia.SamplingOptions(),
            skia.Paint(AntiAlias=True, Color4f=C((255, 255, 255), ka)),
        )
        text(c, name, x, y + THUMB_H + 50, 36, SERIF_I, INK, ka)
        text(
            c,
            kind,
            x + M.font(SERIF_I, 36).measureText(name) + 12,
            y + THUMB_H + 50,
            22,
            SANS,
            DIM,
            ka,
        )
        text(c, verdict, x, y + THUMB_H + 92, 26, SANS_SB, vcol, ka)
        text(c, f"evidence: {strength}", x, y + THUMB_H + 128, 22, SANS, DIM, ka)
    ba = a * E(t, T_SUM + 2.2, T_SUM + 2.8)
    text(
        c,
        "Each disguise affects AI differently.",
        W / 2,
        1210,
        38,
        SANS_SB,
        INK,
        ba,
        "center",
    )
    text(
        c,
        "Photos (iNaturalist): Lek Khauv (CC BY); Lisa Bennett (CC BY); Piotr Lukasik (CC BY); public domain (CC0)",
        W / 2,
        1300,
        20,
        SANS,
        DIM,
        ba,
        "center",
    )


def render(t):
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        c.clear(C(M.PAPER))
        title(c, t)
        for i in range(4):
            scene(c, t, i)
        summary(c, t)
    return arr[..., :3].copy()


def job(i):
    return render(i / FPS).tobytes()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for s in map(float, sys.argv[1:]):
            Image.fromarray(render(s)).save(f"fhvid/g3_{s:04.1f}.png")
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
            "post3_fieldguide.mp4",
        ],
        stdin=subprocess.PIPE,
    )
    with mp.Pool(5) as pool:
        for b in pool.imap(job, range(n), chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    print("wrote post3_fieldguide.mp4", n / FPS, "s")
