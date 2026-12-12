"""U2b metadata harvest: reuses harvest.py's call/search/slices (same 1.5 s spacing, same extras) for 20 new text
queries (survey 12-11, incl. Portuguese spellings) plus Flickr group pools (search-hidden photos).
Usage: python3 scripts/harvest_U2b.py data/flickr_raw_U2b.jsonl"""

import json
import sys

src = open(__file__.replace("harvest_U2b.py", "harvest.py")).read()
exec(src.split("out, seen = ")[0])  # KEY, call(), search(), slices(), walltime guard
signal.alarm(3 * 3600)

QUERIES = ["purpurata estriata", "purpurata sanguínea", "purpurata ardosia", "purpurata suave", "purpurata delicata",
           "purpurata argolao", "purpurata marginata", "purpurata roxo bispo", "purpurata mandayana",
           "purpurata virginalis", "purpurata flâmea", "purpurata semi alba", "purpurata werkhäuseri",
           "purpurata anelata", "intermedia flamea", "intermedia amethystina", "intermedia vinicolor",
           "intermedia suave", "intermedia orlata", "intermedia aquinii"]
# survey's 3 pools + 5 broader Cattleya pools found by flickr.groups.search 12-11 (titles filter species later)
GROUPS = ["1396887@N24", "1406699@N21", "1401223@N23", "354041@N24", "802844@N22", "2134581@N20", "554031@N25",
          "20706293@N00"]
out = open(sys.argv[1], "a")
if len(sys.argv) > 2:  # resume: pools only (12-11 run 1 stopped at pool 802844@N22's 10,000-record pagination limit)
    QUERIES, GROUPS = [], sys.argv[2].split(",")
for q in QUERIES:
    n = 0
    for lo, hi, tot in slices(q, 946684800, int(time.time())):
        if tot == 0:
            continue
        for page in range(1, tot // 500 + 2):
            ph = search(q, lo, hi, page, 500)["photo"]
            for x in ph:
                x["query"] = q
                out.write(json.dumps(x) + "\n")
                n += 1
            if len(ph) < 500:
                break
    out.flush()
    print(f"{q}: {n} records", flush=True)
for g in GROUPS:
    n, page = 0, 1
    while True:
        try:
            d = call(method="flickr.groups.pools.getPhotos", group_id=g, per_page=500, page=page, extras=EXTRAS)["photos"]
        except RuntimeError as e:
            if "Pagination limit" not in str(e):
                raise
            print(f"pool:{g}: pagination limit at page {page}", flush=True)
            break
        for x in d["photo"]:
            x["query"] = f"pool:{g}"
            out.write(json.dumps(x) + "\n")
            n += 1
        if page >= int(d["pages"]):
            break
        page += 1
    for w in ("purpurata", "intermedia"):  # older pool photos past the pagination limit: text search inside the pool
        for page in range(1, 21):
            ph = call(method="flickr.photos.search", group_id=g, text=w, per_page=500, page=page, extras=EXTRAS,
                      content_type=1, media="photos")["photos"]
            for x in ph["photo"]:
                x["query"] = f"poolsearch:{g}:{w}"
                out.write(json.dumps(x) + "\n")
                n += 1
            if page >= int(ph["pages"]):
                break
    out.flush()
    print(f"pool:{g}: {n} records (pool reports {d['total']})", flush=True)
