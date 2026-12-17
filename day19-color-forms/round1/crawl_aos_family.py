"""AOS OrchidPro awards with a form word in the epithet, for the species in aos_count.py: search rows, award records
and all award photos (analysis only; all rights reserved). Pacing 3-5 s per request; resumable.
Outputs: data/aos/search_rows.json, data/aos/awards/<AwardID>.json, photos in /mnt/c/advent-bulk/color-forms/aos,
data/aos/records.tsv. Usage: python crawl_aos_family.py (orchidroots-lab env)"""
import sys, os, json, time, random, csv, subprocess
sys.path.insert(0, os.path.expanduser("~/advent-work/purpurata-forms/scripts")); import aos_client as a
from aos_count import SP, FORM  # species list and form regex from the count probe
HERE = os.path.dirname(os.path.abspath(__file__)); D = f"{HERE}/data/aos"; IMG = "/mnt/c/advent-bulk/color-forms/aos"
PY = os.path.expanduser("~/miniconda3/envs/orchidroots-lab/bin/python")
LOGIN = os.path.expanduser("~/advent-work/purpurata-forms/scripts/aos_login.py")
os.makedirs(f"{D}/awards", exist_ok=True); os.makedirs(IMG, exist_ok=True)
def pause(): time.sleep(random.uniform(3, 5))
s = a.session(); relogged = 0
MISSING = f"{D}/missing_images.tsv"  # images AOS lists but serves as 404 (permanent): logged, not fetched
def get(url, ok404=False, **kw):
    global s, relogged
    for attempt in range(3):
        r = s.get(url, timeout=90, allow_redirects=False, **kw)
        if r.status_code == 200: return r
        if r.status_code == 404 and ok404: return None
        if r.status_code in (301, 302, 401, 403) and relogged < 5:
            print(f"auth lost ({r.status_code}); re-login", flush=True)
            subprocess.run([PY, LOGIN], check=True, capture_output=True); s = a.session(); relogged += 1; pause(); continue
        print(f"HTTP {r.status_code} {url} {kw} attempt {attempt}", flush=True); time.sleep(20)
    raise RuntimeError(f"giving up: {url} {kw} HTTP {r.status_code}")
sf = f"{D}/search_rows.json"
if os.path.exists(sf): rows = json.load(open(sf))
else:
    rows = {}
    for sp in SP:
        j = a.basic_search(s, sp, size=500)["Data"]; assert len(j["Data"]) == j["Total"], sp
        rows[sp] = j["Data"]; pause()
    json.dump(rows, open(sf, "w"))
recs = {}
for sp, rs in rows.items():
    ep = sp.split()[1]
    for r in rs:
        e = r.get("Epithet") or ""
        if r["Genus"] == sp.split()[0] and not r.get("Hybrid") and e.lower().startswith(ep) and FORM.search(e):
            recs[r["AwardID"]] = dict(r, species=sp)
recs = list(recs.values()); print(f"{len(recs)} form awards to fetch", flush=True)
n_img = 0
for i, r in enumerate(recs):
    aid = r["AwardID"]; jf = f"{D}/awards/{aid}.json"
    if os.path.exists(jf): d = json.load(open(jf))
    else:
        d = get("https://op.aos.org/Award/Get", params={"AwardID": aid}).json(); pause(); json.dump(d, open(jf, "w"))
    for im in d.get("AwardImages") or []:
        out = f"{IMG}/{aid}_{im['Rank']}.jpg"
        if os.path.exists(out): continue
        x = get("https://op.aos.org/AwardImage/View", ok404=True, params={"ImagePath": im["Path"], "Name": im["Name"], "thumb": "false"})
        if x is None:
            open(MISSING, "a").write(f"{aid}\t{im['Rank']}\t{im['Path']}\t{im['Name']}\n"); print(f"404 image {aid}_{im['Rank']}", flush=True); pause(); continue
        if not x.headers.get("content-type", "").startswith("image/"): raise RuntimeError(f"not an image: {aid} {im} {x.headers}")
        open(out + ".part", "wb").write(x.content); os.replace(out + ".part", out); n_img += 1; pause()
    if i % 25 == 0: print(f"{time.strftime('%H:%M')} {i+1}/{len(recs)} awards, {n_img} new images", flush=True)
cols = ["AwardID","AwardNumber","Genus","Epithet","CultivarName","AwardTypeCode","Score","EventDateString","EventName","CountryRegionCode","Exhibitor1","Exhibitor2","Photographer","Description"]
with open(f"{D}/records.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["species"] + cols + ["n_images", "images"])
    for r in recs:
        d = json.load(open(f"{D}/awards/{r['AwardID']}.json"))
        ims = list(dict.fromkeys(f"{r['AwardID']}_{im['Rank']}.jpg" for im in d.get("AwardImages") or []))
        gone = {f"{l.split(chr(9))[0]}_{l.split(chr(9))[1]}.jpg" for l in open(MISSING)} if os.path.exists(MISSING) else set()
        ims = [x for x in ims if x not in gone]
        missing = [x for x in ims if not os.path.exists(f"{IMG}/{x}")]
        if missing: raise RuntimeError(f"missing images after crawl: {missing}")
        w.writerow([r["species"]] + [str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols] + [len(ims), ";".join(ims)])
print(f"DONE {len(recs)} awards, {sum(1 for _ in os.scandir(IMG))} images in {IMG}", flush=True)
