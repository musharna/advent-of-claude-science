"""Gather the per-photo measurements (measure.py / measure_exif.py output + scene_check.py) into
results/photo_heights.csv: site, photo, reader, usable, h3d, pix_frac, area_frac, top_in, bot_in, sky_frac, ground_frac.
Base variant, main 'tree' instance only. usage: collect_photo_heights.py"""
import pandas as pd
from pathlib import Path
RUNS = {  # site: (measure output, scene output, reader)
    'vt': ('~/tall_height_2026-11-02/out/heights.csv', '~/tall_height_2026-11-02/scene.csv', 'measure.py'),
    'wl': ('~/tall_height_r3/wl/out/heights.csv', '~/tall_height_r3/wl/scene.csv', 'measure.py'),
    'nn': ('~/tall_height_r3/nn/out_exif/heights.csv', '~/tall_height_r3/nn/scene.csv', 'measure_exif.py'),
    'pdx': ('~/tall_height_r3/pdx/out_exif/heights.csv', '~/tall_height_r3/pdx/scene.csv', 'measure_exif.py')}
out = []
for site, (h, sc, reader) in RUNS.items():
    h = pd.read_csv(Path(h).expanduser()); h = h[(h.kind == 'plant') & (h.variant == 'base')]
    h = h.merge(pd.read_csv(Path(sc).expanduser()), on='photo', how='left')
    h.insert(0, 'site', site); h['reader'] = reader
    out.append(h[['site', 'photo', 'reader', 'usable', 'h3d', 'pix_frac', 'area_frac', 'top_in', 'bot_in', 'second_ratio',
                  'rot', 'cue', 'sky_frac', 'ground_frac']])
o = pd.concat(out); o.to_csv('results/photo_heights.csv', index=False)
print(o.groupby('site').size().to_dict(), 'scene missing', int(o.sky_frac.isna().sum()))
