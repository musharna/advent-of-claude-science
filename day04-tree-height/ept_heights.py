"""Per-tree LiDAR height from a USGS 3DEP EPT dataset on AWS (EPSG:3857, z in m).
Rules (agrigen readout 3, amendment B): ground = median class-2 z within 3 m of the stem point
(6 m if < 3 points); top = max z of non-noise points (class != 7, 18) within 3 m; lidar_h = top - ground.
isolated = no other inventory tree (whole inventory) within 5 m.
usage: ept_heights.py SITE EPT_NAME [N_PILOT]   reads data/SITE/trees.csv + inventory.csv, writes data/SITE/lidar.csv"""
import io, json, math, sys, time, signal, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import laspy, numpy as np, pandas as pd
from scipy.spatial import cKDTree
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3 * 3600)

site, name = sys.argv[1], sys.argv[2]
pilot = int(sys.argv[3]) if len(sys.argv) > 3 else 0
base = f'https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{name}'
d = Path('data') / site

def get(url, tries=5):
    for k in range(tries):
        try: return urllib.request.urlopen(url, timeout=120).read()
        except Exception as e:
            if k == tries - 1: raise RuntimeError(f'{url}: {e}')
            time.sleep(5 * (k + 1))

def merc(lon, lat):
    return np.asarray(lon) * 20037508.342789244 / 180, np.log(np.tan((90 + np.asarray(lat)) * np.pi / 360)) * 6378137.0

trees = pd.read_csv(d / 'trees.csv')
if pilot: trees = trees.sample(pilot, random_state=0)
inv = pd.read_csv(d / 'inventory.csv').dropna(subset=['lon', 'lat'])
lat0 = float(trees.lat.median()); k = 1 / math.cos(math.radians(lat0))   # mercator m per ground m
tx, ty = merc(trees.lon.values, trees.lat.values)
R = 6.0 * k + 1.0
ept = json.loads(get(f'{base}/ept.json'))
b = np.array(ept['bounds'], float); size0 = b[3] - b[0]

def hits(D, X, Y):
    s = size0 / 2 ** D; x0, y0 = b[0] + X * s, b[1] + Y * s
    return np.any((tx + R >= x0) & (tx - R <= x0 + s) & (ty + R >= y0) & (ty - R <= y0 + s))

hier, need, stack = {}, [], [(0, 0, 0, 0)]
hier.update(json.loads(get(f'{base}/ept-hierarchy/0-0-0-0.json')))
while stack:
    D, X, Y, Z = stack.pop(); key = f'{D}-{X}-{Y}-{Z}'
    c = hier.get(key)
    if c is None or not hits(D, X, Y): continue
    if c == -1:
        hier.update(json.loads(get(f'{base}/ept-hierarchy/{key}.json'))); c = hier[key]
        if c == -1: raise RuntimeError(f'hierarchy loop at {key}')
    if c > 0: need.append(key)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                stack.append((D + 1, 2 * X + dx, 2 * Y + dy, 2 * Z + dz))
print(f'{site}: {len(trees)} trees, {len(need)} EPT nodes', flush=True)

kd = cKDTree(np.c_[tx, ty])
pts = []  # x, y, z, class kept within R of any tree
nbytes = 0
def load(key):
    raw = get(f'{base}/ept-data/{key}.laz')
    las = laspy.read(io.BytesIO(raw))
    x, y = np.asarray(las.x), np.asarray(las.y)
    dist, _ = kd.query(np.c_[x, y], distance_upper_bound=R)
    m = np.isfinite(dist)
    return len(raw), np.c_[x[m], y[m], np.asarray(las.z)[m], np.asarray(las.classification)[m]]
t0 = time.time()
with ThreadPoolExecutor(8) as ex:
    for i, (n, p) in enumerate(ex.map(load, need)):
        nbytes += n; pts.append(p)
        if i % 200 == 0: print(f'  node {i}/{len(need)} {nbytes/1e6:.0f} MB {time.time()-t0:.0f}s', flush=True)
P = np.vstack(pts) if pts else np.zeros((0, 4))
print(f'fetched {nbytes/1e6:.0f} MB, {len(P)} points kept, {time.time()-t0:.0f}s', flush=True)

keep = (P[:, 3] != 7) & (P[:, 3] != 18)
P = P[keep]
pk = cKDTree(P[:, :2]) if len(P) else None
ix, iy = merc(inv.lon.values, inv.lat.values); ikd = cKDTree(np.c_[ix, iy])
rows = []
for i, t in enumerate(trees.itertuples()):
    near = pk.query_ball_point([tx[i], ty[i]], 3.0 * k) if pk is not None else []
    g = [j for j in near if P[j, 3] == 2]
    if len(g) < 3: g = [j for j in pk.query_ball_point([tx[i], ty[i]], 6.0 * k) if P[j, 3] == 2] if pk is not None else []
    if near and len(g) >= 3:
        gz, tz = float(np.median(P[g, 2])), float(P[near, 2].max()); lh = round(tz - gz, 2)
    else: gz = tz = lh = np.nan
    dd, jj = ikd.query([tx[i], ty[i]], k=2)
    nn = (dd[1] if inv.oid.values[jj[0]] == t.oid else dd[0]) / k
    rows.append(dict(oid=t.oid, n_pts=len(near), ground_z=gz, top_z=tz, lidar_h=lh, nn_m=round(nn, 2), isolated=int(nn > 5.0)))
out = pd.DataFrame(rows)
out.to_csv(d / ('lidar_pilot.csv' if pilot else 'lidar.csv'), index=False)
print(f'LIDAR_DONE {site} trees {len(out)}, with lidar_h {int(out.lidar_h.notna().sum())}, isolated {int(out.isolated.sum())}', flush=True)
