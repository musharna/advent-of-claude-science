# Human mimetic fidelity (fidelityHR) per hoverfly species, read from Penney et al. 2012 Nature Fig. 3: gray bar
# length in pixels (bars run from the smallest to the largest species score) and the W/B model label.
# Input: refs/p15_0_R116.jpg (figure as embedded in the White Rose author copy). Output: penney_fidelity.csv.
import csv

import numpy as np
from PIL import Image

SP = [
    "Syritta pipiens",
    "Temnostoma alternans",
    "Spilomyia longicornis",
    "Spilomyia sayi",
    "Eumerus strigatus",
    "Merodon equestris",
    "Helophilus pendulus",
    "Eristalis arbustorum",
    "Eristalis interrupta",
    "Eristalis tenax",
    "Neoascia podagrica",
    "Melanostoma mellinum",
    "Melanostoma scalare",
    "Platycheirus peltatus",
    "Platycheirus manicatus",
    "Platycheirus scutatus",
    "Platycheirus granditarsa",
    "Platycheirus clypeatus",
    "Platycheirus nigrofemoratus",
    "Sphaerophoria scripta",
    "Epistrophe eligans",
    "Leucozona lucorum",
    "Syrphus ribesii",
    "Syrphus vitripennis",
    "Dasysyrphus albostriatus",
    "Eupeodes corollae",
    "Eupeodes luniger",
    "Eupeodes latifasciatus",
    "Meliscaeva auricollis",
    "Episyrphus balteatus",
    "Scaeva pyrastri",
]
MODEL = "WWWWWBWBBBWWWWWWWWWWBBWWWWWWWWW"
a = np.asarray(Image.open("refs/p15_0_R116.jpg").convert("L")).astype(int)
x0, x1 = 770, 965  # bar column, left of the W/B divider line
gray = (a[:, x0:x1] > 60) & (
    a[:, x0:x1] < 170
)  # filled (gray) bars; open bars are white with black edges
yc = np.linspace(
    33, 1403, len(SP)
)  # row centers of the species labels (first and last read off the figure)
out = []
for sp, m, y in zip(SP, MODEL, yc):
    band = gray[
        int(y) - 22 : int(y) + 2
    ]  # the gray bar sits in the upper half of each row
    cols = np.where(band.sum(0) >= 3)[0]
    out.append((sp, m, int(y), int(cols.max() - cols.min() + 1) if len(cols) else 0))
lo, hi = min(o[3] for o in out), max(o[3] for o in out)
with open("penney_fidelity.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["species", "model", "bar_px", "fidelity_hr_scaled"])
    for sp, m, y, px in out:
        w.writerow([sp, m, px, round((px - lo) / (hi - lo), 3)])
        print(f"{sp:28s} {m} y{y:5d} {px:4d}")
