"""Download each site's full public tree inventory (points in WGS84) to data/<site>/inventory.csv.
Pages 2 s apart. Heights are left in the service's unit (feet at all four sites)."""
import csv, json, sys, time, signal, urllib.parse, urllib.request
from pathlib import Path
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1800)
SITES = {
 'vt': ('https://arcgis-central-prod.aws.gis.cloud.vt.edu/arcgis/rest/services/facilities/Campus_Trees/FeatureServer/0',
        dict(oid='objectid', height='height', species='scientificname', status='status', date='collectiondate')),
 'pdx': ('https://services.arcgis.com/quVN97tn06YNGj9s/arcgis/rest/services/Park_Tree_Assessment/FeatureServer/0',
        dict(oid='OBJECTID', height='TreeHeight', species='Species', status='Condition', date='Inventory_Date')),
 'nn': ('https://services6.arcgis.com/SiUAoHzWN11AIADA/arcgis/rest/services/Trees_Public_View/FeatureServer/1',
        dict(oid='OBJECTID', height='height', species='genus', status='Condition', date='created_date')),
 'wl': ('https://services.arcgis.com/xOD9qWN2fUcwxnUM/arcgis/rest/services/Test_Tree_Inventory/FeatureServer/0',
        dict(oid='OBJECTID', height='Total_Tree_Height', species='Scientific_Name', status='Is_the_Tree_Alive', date='CreationDate', removed='Date_Removed')),
}
def main():
    for site in sys.argv[1:] or SITES:
        url, f = SITES[site]
        out = Path('data') / site; out.mkdir(parents=True, exist_ok=True)
        rows, off, page = [], 0, 1000
        while True:
            q = urllib.parse.urlencode(dict(where='1=1', outFields=','.join(f.values()), outSR=4326, returnGeometry='true',
                                            orderByFields=f['oid'], resultOffset=off, resultRecordCount=page, f='json'))
            d = json.load(urllib.request.urlopen(f'{url}/query?{q}', timeout=60))
            if 'error' in d: raise SystemExit(f'{site}: {d["error"]}')
            feats = d['features']
            for x in feats:
                a, g = x['attributes'], x.get('geometry') or {}
                rows.append({k: a.get(v) for k, v in f.items()} | dict(lon=g.get('x'), lat=g.get('y')))
            off += len(feats); time.sleep(2)
            if not feats or not d.get('exceededTransferLimit'): break
        with open(out / 'inventory.csv', 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        print(site, len(rows), 'rows', flush=True)


if __name__ == '__main__':
    main()
