"""Round-2 AOS test photos (analysis only; all rights reserved): for each species in species.tsv, search rows, then the
primary photo of (a) every award whose epithet names exactly one color class and (b) one award for each of up to 20
plants (seed 0) whose epithet names no form ("typical"). Pacing 3-5 s; resumable.
Outputs: data/aos/search_rows.json, data/aos/records.tsv, photos in /mnt/c/advent-bulk/color-forms/aos_r2/<AwardID>.jpg."""

import collections
import csv
import json
import os
import random
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.expanduser("~/advent-work/purpurata-forms/scripts"))
import aos_client as a

from lexicon import classes

HERE = os.path.dirname(os.path.abspath(__file__))
D, IMG = f"{HERE}/data/aos", "/mnt/c/advent-bulk/color-forms/aos_r2"
PY = os.path.expanduser("~/miniconda3/envs/orchidroots-lab/bin/python")
LOGIN = os.path.expanduser("~/advent-work/purpurata-forms/scripts/aos_login.py")
N_PLAIN = 20
os.makedirs(D, exist_ok=True)
os.makedirs(IMG, exist_ok=True)
MISSING = f"{D}/missing_images.tsv"


def pause():
    time.sleep(random.uniform(3, 5))


s, relogged = a.session(), 0


def get(url, ok404=False, **kw):
    global s, relogged
    for attempt in range(3):
        r = s.get(url, timeout=90, allow_redirects=False, **kw)
        if r.status_code == 200:
            return r
        if r.status_code == 404 and ok404:
            return None
        if r.status_code in (301, 302, 401, 403) and relogged < 5:
            print(f"auth lost ({r.status_code}); re-login", flush=True)
            subprocess.run([PY, LOGIN], check=True, capture_output=True)
            s, relogged = a.session(), relogged + 1
            pause()
            continue
        print(f"HTTP {r.status_code} {url} {kw} attempt {attempt}", flush=True)
        time.sleep(20)
    raise RuntimeError(f"giving up: {url} {kw} HTTP {r.status_code}")


SP = [
    r["aos_species"]
    for r in csv.DictReader(open(f"{HERE}/species.tsv"), delimiter="\t")
]
ENTER = f"{HERE}/data/species_enter.txt"  # species with >= 2 training classes (manifest_r2.py); others cannot enter
if os.path.exists(ENTER):
    SP = [s for s in SP if s in set(open(ENTER).read().split("\n"))]
sf = f"{D}/search_rows.json"
rows = json.load(open(sf)) if os.path.exists(sf) else {}
for sp in SP:
    if sp in rows:
        continue
    got, page = [], 1
    while True:
        j = a.basic_search(s, sp, page=page, size=500)["Data"]
        got += j["Data"]
        pause()
        if page * 500 >= j["Total"] or not j["Data"]:
            break
        page += 1
    assert len(got) == j["Total"], (sp, len(got), j["Total"])
    rows[sp] = got
    json.dump(rows, open(sf, "w"))
print("search rows:", sum(len(v) for v in rows.values()), flush=True)


def norm(c):
    return re.sub(r"[^a-z0-9 ]", "", (c or "").lower()).strip()


recs = []
for sp in SP:
    g, ep = sp.split()
    form, plain = [], collections.defaultdict(list)
    for r in rows[sp]:
        cls, ws = classes(r.get("Epithet"))
        if (
            r["Genus"] != g
            or r.get("Hybrid")
            or not ws
            or ws[0] != ep
            or not r.get("HasImages")
            or not r.get("PrimaryImg")
        ):
            continue
        if len(cls) == 1 and "multi" not in cls:
            form.append(dict(r, species=sp, label=next(iter(cls))))
        elif not cls and len(ws) == 1:
            plain[norm(r.get("CultivarName")) or f"award{r['AwardID']}"].append(r)
    keys = sorted(plain)
    random.Random(0).shuffle(keys)
    pl = [
        dict(min(plain[k], key=lambda x: x["AwardID"]), species=sp, label="typical")
        for k in keys[:N_PLAIN]
    ]
    recs += form + pl
print(
    f"{len(recs)} awards to fetch:",
    dict(collections.Counter(r["label"] for r in recs)),
    flush=True,
)
gone = {l.split("\t")[0] for l in open(MISSING)} if os.path.exists(MISSING) else set()
n = 0
for i, r in enumerate(recs):
    aid, out = str(r["AwardID"]), f"{IMG}/{r['AwardID']}.jpg"
    if os.path.exists(out) or aid in gone:
        continue
    path, name = r["PrimaryImg"].split("/")
    name = re.sub(r"_thumb\.jpg$", "", name)
    x = get(
        "https://op.aos.org/AwardImage/View",
        ok404=True,
        params={"ImagePath": path, "Name": name, "thumb": "false"},
    )
    pause()
    if x is None:
        open(MISSING, "a").write(f"{aid}\t{r['PrimaryImg']}\n")
        gone.add(aid)
        print(f"404 image {aid}", flush=True)
        continue
    if not x.headers.get("content-type", "").startswith("image/"):
        raise RuntimeError(f"not an image: {aid} {r['PrimaryImg']} {x.headers}")
    open(out + ".part", "wb").write(x.content)
    os.replace(out + ".part", out)
    n += 1
    if n % 25 == 0:
        print(
            f"{time.strftime('%H:%M')} {i + 1}/{len(recs)} awards, {n} new images",
            flush=True,
        )
cols = [
    "AwardID",
    "Genus",
    "Epithet",
    "CultivarName",
    "AwardTypeCode",
    "EventDateString",
    "PrimaryImg",
]
with open(f"{D}/records.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["species", "label"] + cols + ["image"])
    for r in recs:
        if str(r["AwardID"]) in gone:
            continue
        assert os.path.exists(f"{IMG}/{r['AwardID']}.jpg"), r["AwardID"]
        w.writerow(
            [r["species"], r["label"]]
            + [str(r.get(c, "")).replace("\t", " ") for c in cols]
            + [f"{r['AwardID']}.jpg"]
        )
print(
    f"DONE {len(recs)} awards, {len(gone)} missing, {sum(1 for _ in os.scandir(IMG))} images in {IMG}",
    flush=True,
)
