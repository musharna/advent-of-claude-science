"""Still images for the split posts: post2_scorecard.png (fix before/after, CLIP ViT-L/14) and post4_fieldguide.png
(four disguise kinds vs AI). Numbers from mimics/fixed/v4_clip_l14.txt, octopus/results_v4.txt, panel4/sam4.txt,
panel5/fh.txt. Usage: .venv-video/bin/python -I stills.py"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import skia
from PIL import Image, ImageOps

import masquerade as M

W, H, C, text = M.W, M.H, M.C, M.text
PAPER, INK, DIM, RULE, BAD_R, OK_G = M.PAPER, M.INK, M.DIM, M.RULE, M.BAD_R, M.OK_G
SERIF_I, SANS, SANS_SB = M.SERIF_I, M.SANS, M.SANS_SB
GOOD, AMBER = (46, 104, 170), (196, 128, 36)  # blue/red for colorblind readers


def save(draw, out):
    arr = np.zeros((H, W, 4), np.uint8)
    with skia.Surface(arr) as c:
        c.clear(C(PAPER))
        draw(c)
    Image.fromarray(arr[..., :3].copy()).save(out)
    print("wrote", out)


def scorecard(c):
    text(c, "A small add-on fixes the", 60, 120, 52, SERIF_I, INK, 1)
    text(c, "disguises it was trained on", 60, 184, 52, SERIF_I, INK, 1)
    text(
        c,
        "Share of photos CLIP calls the disguise, before → after the fix",
        60,
        240,
        26,
        SANS,
        DIM,
        1,
    )
    X0, X1 = 620, 1000
    secs = [
        (
            "Trained on (scored on held-out photos)",
            [
                ("Ant-mimic spider", "“ant”", 70, 13),
                ("Clearwing moth", "“wasp”", 90, 11),
                ("Coral snake mimic", "“coral snake”", 90, 16),
                ("Stick insect", "“twig”", 76, 2),
                ("Dead-leaf mantis", "“dead leaf”", 38, 7),
                ("Dropping spider", "“bird droppings”", 35, 3),
            ],
        ),
        (
            "The real things are still recognized",
            [
                ("Ants", "“ant”", 94, 88),
                ("Coral snakes", "“coral snake”", 97, 87),
                ("Wasps", "“wasp”", 100, 97),
            ],
        ),
        (
            "Never trained on",
            [
                ("Wasp-mimic hoverflies\u2020", "“wasp”", 34, 10),
                ("Viceroy butterfly", "“monarch”", 73, 74),
                ("Stick insect, left out", "“twig”", 76, 33),
                ("Mimic octopus*", "“sea snake”", 39, 42),
            ],
        ),
    ]
    y = 300
    for k in range(0, 101, 25):
        x = X0 + (X1 - X0) * k / 100
        text(c, f"{k}%", x, y - 14, 20, SANS, DIM, 1, "center")
    for title, rows in secs:
        y += 40
        text(c, title, 60, y, 28, SANS_SB, INK, 1)
        y += 14
        c.drawLine(60, y, X1, y, M.stroke(RULE, 1, 1.5))
        y += 40
        for name, word, b, a in rows:
            text(c, name, 60, y + 8, 26, SANS, INK, 1)
            text(
                c,
                word,
                66 + M.font(SANS, 26).measureText(name),
                y + 8,
                24,
                SERIF_I,
                DIM,
                1,
            )
            xb, xa = X0 + (X1 - X0) * b / 100, X0 + (X1 - X0) * a / 100
            c.drawLine(X0, y, X1, y, M.stroke(RULE, 1, 1))
            good = (a < b - 5) if "recognized" not in title else (a >= b - 10)
            col = GOOD if good else BAD_R
            c.drawLine(xb, y, xa, y, M.stroke(col, 0.8, 5))
            c.drawCircle(xb, y, 9, skia.Paint(AntiAlias=True, Color4f=C(DIM, 1)))
            c.drawCircle(xa, y, 11, skia.Paint(AntiAlias=True, Color4f=C(col, 1)))
            text(
                c,
                f"{b} → {a}",
                X1 + 10 if False else X0 - 16,
                y + 8,
                22,
                SANS_SB,
                col,
                1,
                "right",
            )
            y += 50
    for x, col in ((68, DIM), (190, GOOD), (300, BAD_R)):
        c.drawCircle(x, H - 94, 9, skia.Paint(AntiAlias=True, Color4f=C(col, 1)))
    text(c, "before", 84, H - 86, 22, SANS, DIM, 1)
    text(c, "after", 206, H - 86, 22, SANS, DIM, 1)
    text(c, "not fixed", 316, H - 86, 22, SANS, DIM, 1)
    text(
        c,
        "*BioCLIP 2, frames of one video (CLIP 31 \u2192 27)   \u2020bee-mimic hoverflies were in training",
        60,
        H - 122,
        22,
        SANS,
        DIM,
        1,
    )
    text(
        c,
        "Each model picks one of two words: the disguise or the animal.  Advent of Claude Science",
        60,
        H - 50,
        22,
        SANS,
        DIM,
        1,
    )


def thumb(path, size):
    im = ImageOps.fit(Image.open(path).convert("RGB"), (size, size), Image.LANCZOS)
    return skia.Image.fromarray(
        np.dstack([np.asarray(im), np.full((size, size), 255, np.uint8)])
    )


P4 = "/home/mjarnold/advent-work/mimics/panel4/"
D8 = "/home/mjarnold/advent-of-claude-science/day08-mimics/panel/"
GUIDE = [
    (
        "Look dangerous",
        "mimicry",
        D8 + "photos/ant_spider/mimic/Myrmarachne/1998010_2430799.jpg",
        "Fools AI that names the photo",
        "Ant-mimic spiders called “ant” 70%, real spiders 3% (CLIP)",
        "strong",
    ),
    (
        "Look like a thing",
        "masquerade",
        "pick/twig_stick.jpg",
        "Fools AI that names the photo",
        "Stick insects called “twig” 76%, other insects 4% (CLIP)",
        "strong",
    ),
    (
        "Blend in",
        "camouflage",
        P4
        + "photos/coral_seahorse/mimic/Hippocampus_bargibanti/258432376_463666305.jpg",
        "Hides some animals from AI",
        "Pygmy seahorses missed 74%, other seahorses 18%; leaf-tailed geckos 35% vs 0%; bark moths found (SAM 3)",
        "mixed",
    ),
    (
        "Misdirect",
        "false heads",
        "FALSEHEAD",
        "May fool AI that finds body parts",
        "Hairstreaks: head placed at the tail end 28%, relatives 5% (SAM 3)",
        "suggestive",
    ),
]
CREDITS = "Photos (iNaturalist, CC BY): Lek Khauv; Lisa Bennett; Piotr Lukasik; {fh}"


def fieldguide(c, fh_path, fh_credit):
    text(c, "Four ways animals disguise,", 60, 120, 52, SERIF_I, INK, 1)
    text(c, "and what each one does to AI", 60, 184, 52, SERIF_I, INK, 1)
    y = 250
    for name, kind, path, verdict, ev, strength in GUIDE:
        c.drawLine(60, y, W - 60, y, M.stroke(RULE, 1, 1.5))
        p = fh_path if path == "FALSEHEAD" else path
        c.drawImage(thumb(p, 190), 60, y + 19)
        x = 290
        text(c, name, x, y + 62, 38, SERIF_I, INK, 1)
        text(
            c,
            kind,
            x + M.font(SERIF_I, 38).measureText(name) + 16,
            y + 62,
            24,
            SANS,
            DIM,
            1,
        )
        text(
            c,
            verdict,
            x,
            y + 112,
            30,
            SANS_SB,
            BAD_R if verdict.startswith("Fools") else AMBER,
            1,
        )
        words, line, ly = ev.split(), "", y + 156
        for w_ in words:
            if M.font(SANS, 24).measureText(line + " " + w_) > W - 60 - x:
                text(c, line.strip(), x, ly, 24, SANS, DIM, 1)
                line, ly = "", ly + 32
            line += " " + w_
        text(c, line.strip(), x, ly, 24, SANS, DIM, 1)
        text(c, f"evidence: {strength}", W - 60, y + 62, 22, SANS, DIM, 1, "right")
        y += 228
    c.drawLine(60, y, W - 60, y, M.stroke(RULE, 1, 1.5))
    text(
        c,
        "Each kind fools AI in a different way.",
        60,
        y + 62,
        34,
        SANS_SB,
        INK,
        1,
    )
    text(c, CREDITS.format(fh=fh_credit), 60, H - 36, 20, SANS, DIM, 1)


if __name__ == "__main__":
    save(scorecard, "post2_scorecard.png")
    fh = (
        sys.argv[1:3]
        if len(sys.argv) > 2
        else (
            P4
            + "photos/coral_seahorse/mimic/Hippocampus_bargibanti/258432376_463666305.jpg",
            "TBD",
        )
    )
    save(lambda c: fieldguide(c, *fh), "post4_fieldguide.png")
