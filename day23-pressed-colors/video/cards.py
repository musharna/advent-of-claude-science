"""Cut the pictures for the video and add the filter, which moves every petal pixel by one step in Lab color:
the guess minus the pressed color. In: full/{sheet}_pressed.jpg and full/{sheet}_living.jpg (full-size pictures,
links in ../README.md), petals/{sheet}.png (petal outlines), ../pairs.csv.
Out: cards/, colors.json."""

import csv
import json
import os
import sys

import cv2
import numpy as np
from skimage.color import deltaE_ciede2000, lab2rgb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from analyze import color_group  # noqa: E402

# width / height of the three card shapes
QUIZ, PAIR, INSET = 730 / 800, 505 / 720, 142 / 160
# sheet: shape of the pressed card, then center x, center y and height, in pixels, of the pressed and the living
# picture; living cards have the PAIR shape
WINDOWS = {
    "5107304311": (QUIZ, (1866, 1103, 457), (1070, 760, 760)),
    "4520747190": (QUIZ, (312, 1095, 470), (890, 850, 800)),
    "5210323349": (PAIR, (3280, 7386, 1196), (1333, 404, 171)),
    "5135406309": (PAIR, (4337, 2578, 1752), (642, 936, 536)),
    "5938779305": (PAIR, (2692, 4030, 480), (995, 1150, 600)),
}
# the small "pressed" picture, cut from the pressed card
INSETS = {
    "5210323349": (600, 840, 780),
    "5135406309": (580, 570, 840),
    "5938779305": (504, 736, 600),
}


def cut(im, x, y, height, shape, out=1440):
    h, w = im.shape[:2]
    height, width = int(height), int(height * shape)
    x0 = min(max(int(x - width / 2), 0), w - width)
    y0 = min(max(int(y - height / 2), 0), h - height)
    way = cv2.INTER_LANCZOS4 if height < out else cv2.INTER_AREA
    return cv2.resize(
        im[y0 : y0 + height, x0 : x0 + width],
        (round(out * shape), out),
        interpolation=way,
    )


def save(name, im):
    im = np.clip(im, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(HERE, "cards", name + ".jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 95])


def read(kind, sheet):
    return cv2.imread(os.path.join(HERE, "full", f"{sheet}_{kind}.jpg")).astype(np.float32)


def add_filter(im, petals, step):
    lab = cv2.cvtColor(im / 255, cv2.COLOR_BGR2Lab) + step
    lab = np.clip(lab, [0, -110, -110], [99, 110, 110]).astype(np.float32)
    moved = cv2.cvtColor(lab, cv2.COLOR_Lab2BGR).clip(0, 1) * 255
    return moved * petals + im * (1 - petals)


def wheel_colors(rows):
    """One record per pair for the color wheel."""
    out = []
    for row in rows:
        if row["kept"] == "0":
            continue
        lab = {k: np.array([float(row[f"{k}_{c}"]) for c in "Lab"]) for k in ("pressed", "guess", "living")}
        chroma = np.hypot(*lab["pressed"][1:])
        hue = np.degrees(np.arctan2(lab["pressed"][2], lab["pressed"][1])) % 360
        record = {k: (lab2rgb(v[None, None])[0, 0] * 255).round(1).tolist() for k, v in lab.items()}
        guess, pressed = (float(deltaE_ciede2000(lab[k], lab["living"])) for k in ("guess", "pressed"))
        record["sheet"] = row["sheet"]
        record["lab"] = lab["living"].tolist()
        record["family"] = str(color_group(lab["living"][None])[0])
        record["tan"] = bool(60 <= hue < 115 and 10 <= chroma < 40)
        record["vivid"] = bool(60 <= hue < 115 and chroma >= 40)
        record["closer"] = guess < pressed
        out.append(record)
    with open(os.path.join(HERE, "colors.json"), "w") as f:
        json.dump(out, f)


def main():
    os.makedirs(os.path.join(HERE, "cards"), exist_ok=True)
    table = list(csv.DictReader(open(os.path.join(HERE, "..", "pairs.csv"))))
    wheel_colors(table)
    rows = {r["sheet"]: r for r in table}
    for sheet, (shape, pressed, living) in WINDOWS.items():
        card = cut(read("pressed", sheet), *pressed, shape)
        save(f"{sheet}_pressed", card)
        save(f"{sheet}_living", cut(read("living", sheet), *living, PAIR))
        if sheet in INSETS:
            row = rows[sheet]
            step = [float(row[f"guess_{c}"]) - float(row[f"pressed_{c}"]) for c in "Lab"]
            petals = cv2.imread(os.path.join(HERE, "petals", sheet + ".png"), 0)[..., None] / 255
            save(f"{sheet}_filter", add_filter(card, petals, np.array(step, np.float32)))
            save(f"{sheet}_inset", cut(card, *INSETS[sheet], INSET, 480))


if __name__ == "__main__":
    main()
