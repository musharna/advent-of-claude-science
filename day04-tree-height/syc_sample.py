# Slow WMS GetFeatureInfo sampler (EA rate limit): DTM at 5 points, FZ DSM on a 1 m grid within 4 m of the Sycamore Gap trunk
# (Wikidata point -> BNG 376183.6, 567729.7), plus a 33 m W-E transect. Appends to OUT; resumes. Usage: python syc_sample.py
import json, os, time, urllib.request, urllib.error
E0, N0 = 376184, 567730
OUT = "results/sycamore_ea_samples.jsonl"
L = {"dsm": ("lidar-composite-digital-surface-model-first-return-dsm-1m", "Lidar_Composite_Elevation_FZ_DSM_1m"),
     "dtm": ("lidar-composite-digital-terrain-model-dtm-1m", "Lidar_Composite_Elevation_DTM_1m")}
done = {(r["k"], r["dx"], r["dy"]) for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
todo = [("dtm", dx, dy) for dx, dy in ((0, 0), (-3, 0), (3, 0), (0, -3), (0, 3))]
todo += [("dsm", dx, dy) for dy in range(-4, 5) for dx in range(-4, 5) if dx * dx + dy * dy <= 16]
todo += [("dsm", dx, 0) for dx in range(-16, 17)] + [("dtm", dx, 0) for dx in range(-16, 17, 2)]  # W-E transect for the side view
for k, dx, dy in todo:
    if (k, dx, dy) in done: continue
    svc, lay = L[k]; e, n = E0 + dx, N0 + dy
    u = (f"https://environment.data.gov.uk/spatialdata/{svc}/wms?service=WMS&version=1.3.0&request=GetFeatureInfo&layers={lay}&query_layers={lay}"
         f"&crs=EPSG:27700&bbox={e-0.5},{n-0.5},{e+0.5},{n+0.5}&width=1&height=1&i=0&j=0&info_format=application/json&styles=")
    while True:
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60)); break
        except urllib.error.HTTPError as ex:
            if ex.code != 429: raise
            time.sleep(12)
    f = d["features"]
    with open(OUT, "a") as fh:
        fh.write(json.dumps(dict(k=k, dx=dx, dy=dy, z=f[0]["properties"]["Elevation"] if f else None)) + "\n")
    time.sleep(12)
print("SAMPLE_DONE", len(todo))
