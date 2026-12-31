"""Find pressed sheets on GBIF that link to a photo of the living plant: same species, same day, within 200 m.
Run: python 1_find.py TAG FAMILY,FAMILY,... SHEETS_PER_FAMILY   Out: found/TAG.jsonl"""

import os, json, urllib.request, urllib.parse, sys, time, concurrent.futures as cf

tag, fams, per = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
G = "https://api.gbif.org/v1/"
A = G + "occurrence/"
bad = [0]


def get(u):
    for k in range(3):
        try:
            return json.loads(
                urllib.request.urlopen(
                    urllib.request.Request(u, headers={"User-Agent": "photo-check/1.0"}), timeout=25
                ).read()
            )
        except Exception:
            time.sleep(1.5)
    bad[0] += 1
    return None


med = lambda o: [
    (m.get("identifier"), m.get("license")) for m in o.get("media", []) if m.get("identifier")
]


def one(o):
    q = get(A + f"{o['key']}/experimental/related") or {}
    c = [
        x
        for x in q.get("relatedOccurrences", [])
        if x["occurrence"].get("basisOfRecord") == "HUMAN_OBSERVATION"
        and "SAME_DATE" in x["reasons"]
        and "WITHIN_200m" in x["reasons"]
    ]
    if not c:
        return None
    c.sort(key=lambda x: "SAME_RECORDER_NAME" not in x["reasons"])
    l = get(A + c[0]["occurrence"]["gbifId"])
    if not l or not med(l):
        return None
    return dict(
        family=o.get("family"),
        species=o.get("species"),
        genus=o.get("genus"),
        date=(o.get("eventDate") or "")[:10],
        sheet=o["key"],
        inst=o.get("institutionCode"),
        sheet_img=med(o)[:2],
        obs=c[0]["occurrence"]["gbifId"],
        obs_url=l.get("references"),
        live_img=med(l)[:4],
        holder=l.get("rightsHolder") or l.get("recordedBy"),
        same_person="SAME_RECORDER_NAME" in c[0]["reasons"],
    )


os.makedirs("found", exist_ok=True)
f = open(f"found/{tag}.jsonl", "w")
n = k = 0
t = time.time()
for fam in fams:
    key = (get(G + "species/match?rank=FAMILY&kingdom=Plantae&name=" + fam) or {}).get("usageKey")
    if not key:
        print("no key", fam)
        continue
    for off in range(0, per, 100):
        if time.time() - t > 560:
            break
        R = get(
            A
            + "search?"
            + urllib.parse.urlencode(
                dict(
                    basisOfRecord="PRESERVED_SPECIMEN",
                    mediaType="StillImage",
                    isInCluster="true",
                    year="2012,2025",
                    familyKey=key,
                    limit=100,
                    offset=off * 3,
                )
            )
        )
        if not R:
            continue
        with cf.ThreadPoolExecutor(5) as ex:
            for r in ex.map(one, R["results"]):
                n += 1
                if r:
                    f.write(json.dumps(r) + "\n")
                    f.flush()
                    k += 1
        if R["endOfRecords"]:
            break
print(tag, "sheets", n, "pairs", k, "failed calls", bad[0], "sec", round(time.time() - t))
