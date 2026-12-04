"""Question picture: three flowers as people see them and in ultraviolet, the third one's UV
hidden. Inputs: pairs/<id>_{vis,uv,mask}.png. Output: out/question.png.
Usage: python question_fig.py"""

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
# the hidden one is from the outside test set; uv4plants gives no species names
SHOW = [
    "c_Ranunculus_acris_Meadow_buttercup_Vis_UV_IR_comparison",
    "c_Jacobaea_maritima_Silver_Ragwort_flowers_Vis_UV_IR_compariso",
    "u_touko14a03",
]
NAMES = ["meadow buttercup", "silver ragwort", "and this one?"]
CREDIT = [
    "Photos cropped, UV in gray. Buttercup and ragwort: Dave Kennard, Wikimedia Commons, "
    "CC BY-SA 4.0 and 3.0.",
    "Right: Lasse Ylianttila, uv4plants.org, CC BY-SA 4.0. This picture: CC BY-SA 4.0.",
]
CELL, PAD, BG, INK = 420, 18, (251, 250, 247), (27, 27, 27)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def crop_square(pid, kind, margin=0.15):
    """Square around the largest flower, kept inside the photo."""
    p = os.path.join(HERE, "pairs", pid)
    m = np.asarray(Image.open(p + "_mask.png")) > 127
    if pid.startswith("u_"):
        m[int(0.92 * m.shape[0]) :] = False
    comp, n = ndimage.label(m)
    big = np.argmax(ndimage.sum(m, comp, range(1, n + 1))) + 1
    ys, xs = np.where(comp == big)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    side = max(np.ptp(ys), np.ptp(xs)) * (1 + 2 * margin)
    im = Image.open(p + f"_{kind}.png").convert("RGB")
    if kind == "uv":
        im = im.convert("L").convert("RGB")
    bottom = (
        int(0.92 * im.height) if pid.startswith("u_") else im.height
    )  # above the copyright line
    side = min(side, im.width, bottom)
    x0 = int(np.clip(cx - side / 2, 0, im.width - side))
    y0 = int(np.clip(cy - side / 2, 0, bottom - side))
    return im.crop((x0, y0, x0 + int(side), y0 + int(side))).resize((CELL, CELL), Image.LANCZOS)


def main():
    f = ImageFont.truetype(FONT, 30)
    fs = ImageFont.truetype(FONT, 22)
    lw = 230
    W = lw + 3 * CELL + 4 * PAD
    H = 2 * CELL + 3 * PAD + 60 + 80
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    for j, (pid, name) in enumerate(zip(SHOW, NAMES)):
        x = lw + PAD + j * (CELL + PAD)
        d.text((x + CELL / 2, 30), name, font=f, fill=INK, anchor="mm")
        out.paste(crop_square(pid, "vis"), (x, 60))
        y2 = 60 + CELL + PAD
        if j < 2:
            out.paste(crop_square(pid, "uv"), (x, y2))
        else:
            d.rectangle((x, y2, x + CELL, y2 + CELL), fill=(40, 40, 40))
            q = ImageFont.truetype(FONT, 160)
            d.text(
                (x + CELL / 2, y2 + CELL / 2),
                "?",
                font=q,
                fill=(230, 230, 230),
                anchor="mm",
            )
    d.text((PAD, 60 + CELL / 2), "what we see", font=f, fill=INK, anchor="lm")
    d.text((PAD, 60 + CELL + PAD + CELL / 2), "ultraviolet", font=f, fill=INK, anchor="lm")
    for k, line in enumerate(CREDIT):
        d.text((PAD, H - 58 + 30 * k), line, font=fs, fill=(80, 80, 80), anchor="lm")
    out.save(os.path.join(HERE, "out", "question.png"))
    print("wrote out/question.png", out.size)


if __name__ == "__main__":
    main()
