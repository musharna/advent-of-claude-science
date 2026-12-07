"""Download the inventory photos listed in results/photos.csv (<oid>_<attachment id>) from each
city's public ArcGIS attachment endpoint into photos/<site>/, 2 s apart. The photos are not
redistributed here (no open license). usage: fetch_photos.py [SITE ...]"""
import sys, time, urllib.request, pandas as pd
from pathlib import Path
from fetch_inventory import SITES
p = pd.read_csv('results/photos.csv')
for site in sys.argv[1:] or p.site.unique():
    url = SITES[site][0]; out = Path('photos') / site; out.mkdir(parents=True, exist_ok=True)
    for ph in p[p.site == site].photo:
        f = out / f'{ph}.jpg'
        if f.exists(): continue
        oid, att = ph.split('_')
        f.write_bytes(urllib.request.urlopen(f'{url}/{oid}/attachments/{att}', timeout=120).read()); time.sleep(2)
    print(site, len(list(out.glob('*.jpg'))), 'photos', flush=True)
