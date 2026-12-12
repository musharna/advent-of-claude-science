# Pull AOS OrchidPro award records + all award photos for C. purpurata / C. intermedia (held-out confirmation set).
# Input data/aos/records_raw.json (BasicSearch); output data/aos/awards/<AwardID>.json, images on /mnt/c, data/aos/records.tsv.
import sys, os, json, time, random, re, csv, subprocess
sys.path.insert(0, os.path.dirname(__file__)); import aos_client as a
D = os.path.expanduser("~/advent-work/purpurata-forms/data/aos"); IMG = "/mnt/c/advent-bulk/purpurata/aos"
os.makedirs(f"{D}/awards", exist_ok=True); os.makedirs(IMG, exist_ok=True)
PY = os.path.expanduser("~/miniconda3/envs/orchidroots-lab/bin/python")
def pause(): time.sleep(random.uniform(3, 5))
recs = [r for r in json.load(open(f"{D}/records_raw.json"))
        if r["Genus"] == "Cattleya" and not r["Hybrid"] and re.match(r"(purpurata|intermedia)\b", r["Epithet"])]
recs = list({r["AwardID"]: r for r in recs}.values())
print(f"{len(recs)} awards to fetch", flush=True)
s = a.session(); relogged = 0
def get(url, **kw):
    global s, relogged
    for attempt in range(3):
        r = s.get(url, timeout=90, allow_redirects=False, **kw)
        if r.status_code == 200: return r
        if r.status_code in (301, 302, 401, 403) and relogged < 5:
            print(f"auth lost ({r.status_code}) at {url}; re-login", flush=True)
            subprocess.run([PY, os.path.join(os.path.dirname(__file__), "aos_login.py")], check=True, capture_output=True)
            s = a.session(); relogged += 1; pause(); continue
        print(f"HTTP {r.status_code} {url} {kw} attempt {attempt}", flush=True); time.sleep(20)
    raise RuntimeError(f"giving up: {url} {kw} HTTP {r.status_code}")
n_img = 0
for i, r in enumerate(recs):
    aid = r["AwardID"]; jf = f"{D}/awards/{aid}.json"
    if os.path.exists(jf): d = json.load(open(jf))
    else:
        d = get("https://op.aos.org/Award/Get", params={"AwardID": aid}).json(); pause()
        json.dump(d, open(jf, "w"))
    for im in d.get("AwardImages") or []:
        out = f"{IMG}/{aid}_{im['Rank']}.jpg"
        if os.path.exists(out): continue
        x = get("https://op.aos.org/AwardImage/View", params={"ImagePath": im["Path"], "Name": im["Name"], "thumb": "false"})
        if not x.headers.get("content-type", "").startswith("image/"): raise RuntimeError(f"not an image: {aid} {im} {x.headers}")
        open(out + ".part", "wb").write(x.content); os.replace(out + ".part", out); n_img += 1; pause()
    if i % 25 == 0: print(f"{i+1}/{len(recs)} awards, {n_img} new images", flush=True)
cols = ["AwardID","AwardNumber","Genus","Epithet","CultivarName","AwardTypeCode","Score","EventDateString","EventName","CountryRegionCode","Exhibitor1","Exhibitor2","Photographer","Description"]
with open(f"{D}/records.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(cols + ["n_images", "images"])
    for r in recs:
        d = json.load(open(f"{D}/awards/{r['AwardID']}.json"))
        ims = list(dict.fromkeys(f"{r['AwardID']}_{im['Rank']}.jpg" for im in d.get("AwardImages") or []))  # 3 awards list one image twice (re-upload, same Name and Rank)
        missing = [x for x in ims if not os.path.exists(f"{IMG}/{x}")]
        if missing: raise RuntimeError(f"missing images after crawl: {missing}")
        w.writerow([str(r[c]).replace("\t", " ").replace("\n", " ") for c in cols] + [len(ims), ";".join(ims)])
print(f"DONE {len(recs)} awards, {sum(1 for _ in os.scandir(IMG))} images in {IMG}", flush=True)
