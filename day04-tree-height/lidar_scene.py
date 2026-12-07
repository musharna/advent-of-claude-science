"""Fetch all USGS 3DEP points in a square around a point from the EPT copy on AWS.
Writes figures/scene_<TAG>.npz (TAG = <site>_<name>): x, y (m east/north of the center), z (m above the lowest ground
point), class. usage: lidar_scene.py TAG EPT_NAME LON LAT HALF_WIDTH_M"""
import io, json, math, sys, signal, urllib.request
from concurrent.futures import ThreadPoolExecutor
import laspy, numpy as np
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1800)
tag, name, lon, lat, half = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
base = f'https://s3-us-west-2.amazonaws.com/usgs-lidar-public/{name}'
get = lambda u: urllib.request.urlopen(u, timeout=120).read()
k = 1 / math.cos(math.radians(lat))
cx, cy = lon * 20037508.342789244 / 180, math.log(math.tan((90 + lat) * math.pi / 360)) * 6378137.0
R = half * k
ept = json.loads(get(f'{base}/ept.json')); b = ept['bounds']; size0 = b[3] - b[0]
hier = json.loads(get(f'{base}/ept-hierarchy/0-0-0-0.json')); need, stack = [], [(0, 0, 0, 0)]
while stack:
    D, X, Y, Z = stack.pop(); key = f'{D}-{X}-{Y}-{Z}'
    c = hier.get(key); s = size0 / 2 ** D; x0, y0 = b[0] + X * s, b[1] + Y * s
    if c is None or x0 > cx + R or x0 + s < cx - R or y0 > cy + R or y0 + s < cy - R: continue
    if c == -1: hier.update(json.loads(get(f'{base}/ept-hierarchy/{key}.json'))); c = hier[key]
    if c > 0: need.append(key)
    stack += [(D + 1, 2 * X + i, 2 * Y + j, 2 * Z + l) for i in (0, 1) for j in (0, 1) for l in (0, 1)]
def load(key):
    las = laspy.read(io.BytesIO(get(f'{base}/ept-data/{key}.laz')))
    x, y = np.asarray(las.x), np.asarray(las.y); m = (np.abs(x - cx) <= R) & (np.abs(y - cy) <= R)
    return np.c_[(x[m] - cx) / k, (y[m] - cy) / k, np.asarray(las.z)[m], np.asarray(las.classification)[m]]
with ThreadPoolExecutor(8) as ex: P = np.vstack(list(ex.map(load, need)))
P = P[(P[:, 3] != 7) & (P[:, 3] != 18)]
P[:, 2] -= np.percentile(P[P[:, 3] == 2, 2], 1)
np.savez_compressed(f'figures/scene_{tag}.npz', x=P[:, 0], y=P[:, 1], z=P[:, 2], cls=P[:, 3].astype(np.uint8), lon=lon, lat=lat)
print(tag, len(need), 'nodes', len(P), 'points', 'z range', P[:, 2].min().round(1), P[:, 2].max().round(1))
