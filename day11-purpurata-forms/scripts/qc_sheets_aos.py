# Contact sheets for AOS hash-duplicate candidates (labeled rows): left = AOS photo, right = matched Flickr/confirm photo.
import csv, os
from PIL import Image, ImageDraw
M = list(csv.DictReader(open("data/confirm/manifest.tsv"), delimiter="\t"))
path = {r["photo_id"]: r["path"] for r in M}
C = [r for r in M if r["source"] == "aos" and r["label_status"] == "ok" and r["dup_flag"] and not r["flickr_clone_match"]]
def other(w):
    return f"/mnt/c/advent-bulk/purpurata/{w.split(':',1)[1]}.jpg" if w.startswith("flickr:") else path[w]
H = 300; per = 8
for s in range(0, len(C), per):
    rows = C[s:s + per]; sheet = Image.new("RGB", (2 * H + 40, len(rows) * (H + 24)), "white"); d = ImageDraw.Draw(sheet)
    for i, r in enumerate(rows):
        y = i * (H + 24)
        for j, p in enumerate([r["path"], other(r["dup_with"])]):
            im = Image.open(p).convert("RGB"); im.thumbnail((H, H)); sheet.paste(im, (j * (H + 40), y + 20))
        d.text((4, y + 2), f"#{s+i+1} {r['photo_id']} vs {r['dup_with']}  d{r['dup_dhash']} p{r['dup_phash']}", fill="black")
    sheet.save(f"data/confirm/qc_aos/sheet_{s//per+1:02d}.jpg", quality=85)
print(len(C), "pairs")
