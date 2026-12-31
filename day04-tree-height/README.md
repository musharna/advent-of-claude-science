# Day 4: how tall is a tree, from one photo?

A depth model turns a single photo into 3D points; the distance between the top and the base of the
tree gives its height. This checks those heights for city trees against airborne LiDAR.

![photo height vs LiDAR height in three cities](figures/photo_vs_lidar.png)

Rechecked on [Day 18](../day18-correction/): holds. Tall trees read short and small ones tall, more than first posted (Known
issues).

## Data

- Photos and inventory heights: public tree inventories with photo attachments (ArcGIS feature
  services in `fetch_inventory.py`): Virginia Tech campus, Blacksburg VA (800 trees sampled from the
  2017-18 survey); Willamalane Park and Recreation District, Springfield OR; Portland Parks and
  Recreation park tree assessment, OR. 5,317 photos taken by survey crews (EXIF, where present:
  iPhones and iPads). They have no open license and are not included; `fetch_photos.py` downloads
  the ones listed in `results/photos.csv`.
- LiDAR: USGS 3DEP point clouds (public domain), read from the EPT copies on AWS:
  `VA_South_Central_B1_2017`, `OR_McKenzieRiver_1_2021`, `OR_OLCMetro_2019`.

## Files

| Path | What it is |
|---|---|
| `measure.py`, `measure_exif.py`, `_sam3.py`, `scene_check.py` | Photo heights and the sky/ground check, as run (GPU) |
| `collect_photo_heights.py` | Gathers their output into `results/photo_heights.csv` |
| `fetch_inventory.py`, `make_trees.py`, `ept_heights.py` | Inventories, tree tables, LiDAR heights |
| `score_sites.py`, `cross_city.py` | Scores per city; a calibration carried between cities |
| `fig_scatter.R`, `lidar_scene.py`, `render_scene.py`, `scene_frames.py` | Figure and clip (`video/scene_pdx_tall.mp4`) |
| `size_fig.py`, `workflow_fig.py`, `syc_sample.py` | Height-class figure; the Sycamore Gap figure and its LiDAR samples |
| `sam_moge.py`, `photo_points.py`, `depth_models.py`, `compare_models.py`, `compare_score.py`, `compare_paired.py` | Three depth models on the same masks (GPU), their scores, paired bootstrap |
| `fonts/` | Inter (SIL Open Font License, `OFL.txt`), used in the figures and clip |
| `results/photo_heights.csv` | One row per photo: `site`, `photo` (`<objectid>_<attachment id>`), `reader`, `usable`, `h3d` (m), `pix_frac` (tree height / image height), `sky_frac`, `ground_frac` |
| `results/per_tree.csv` | One row per tree: `height_m` (inventory), `lidar_h`, `nn_m` (nearest inventory tree, m), `isolated`, `h_photo` (median over usable photos), `pool` (scored) |
| `results/sites.csv` | Per city: `rho_ref` (inventory vs LiDAR), `rho` (photo vs LiDAR, 95% bootstrap CI), `slope` (Deming, logs), `err_uncal`, `bias_uncal` (median and median absolute log error), `err_cal20`, `err_base20`, `pct_draws_beat` (20 reference trees, below) |
| `results/cross_city.csv` | Per city: error with a calibration fit on the other cities; photo/LiDAR ratios under 5 m and over 20 m |
| `results/compare_models.csv` | One row per usable photo of a scored tree (488): height per model, `<model>` (top to base) and `<model>_plane` (base depth x mask height / focal length) |
| `results/compare_scores.csv`, `results/compare_paired.csv` | Per city and model: `rho`, `err` (typical error); `d_rho`, `d_err` = model minus MoGe-2 with 95% paired-bootstrap CI |
| `results/sycamore_ea_samples.jsonl` | Sycamore Gap: `k` (`dsm` first-return surface or `dtm` ground), `dx`, `dy` (m east, north of the stem), `z` (m) |

## Methods

1. Tree mask: SAM 3, prompt "tree", largest instance. Usable photo: mask top and bottom inside the
   frame, mask 5% of the image or more, no second tree half its size, SAM 3 "sky" and "ground" 1% of
   the image or more.
2. Height: MoGe-2 (ViT-L, `Ruicheng/moge-2-vitl-normal`) metric point map; distance between the
   median 3D point of the mask's top 3% of rows and of its bottom 3%. Per tree, the median over
   usable photos.
3. LiDAR height: highest non-noise return within 3 m of the inventory point minus the median ground
   return within 3 m (6 m if fewer than 3 ground points).
4. Trees scored: usable photo, no other inventory tree within 5 m, LiDAR height over 1 m, inventory
   and LiDAR heights within a factor of 2.
5. Twenty reference trees: 200 draws of 20 trees per city, fit log LiDAR on log photo height, score
   the other trees. A draw counts as a win when its error is under 0.8 times that of guessing the
   20 trees' median height.

MoGe 3.0.0 code, SAM 3 in transformers 5.17; laspy 2.7.0, scipy 1.18.1, pandas 3.1.2; R 4.5.3,
ggplot2 4.0.2.

## Results

| City | Trees | Rank correlation | Slope | Typical error | With 20 reference trees |
|---|---|---|---|---|---|
| Blacksburg, VA | 166 | 0.86 (0.77-0.91) | 0.70 | 25% | 22% |
| Springfield, OR | 132 | 0.74 (0.62-0.84) | 0.72 | 29% | 29% |
| Portland, OR | 180 | 0.80 (0.70-0.88) | 0.73 | 33% | 30% |

Typical error = exp(median absolute log error) - 1. Trees under 5 m read 1.43 to 1.88 times their LiDAR
height (n 20-49 per city) and trees over 20 m 0.72 to 0.77 times (n 10, 11, 39). Against the
inventories' field heights the pattern holds but is weaker: slope 0.80 to 0.92, under 5 m 1.25 to 1.40
times, over 20 m 0.70 to 0.82 times. A calibration fit on the other two cities made Blacksburg (25% to
34%) and Portland (33% to 38%) worse and left Springfield the same. Twenty reference trees beat a guess
of their median height in 85 to 100% of draws but missed the bar set for them (typical error 22% or less
and 90% of draws won, in every city): only Blacksburg meets the error bar (22%; 29%, 30%), and
Springfield wins 85%. 12 to 24% of the tallest third of trees had a usable photo, against 29 to 44% of
the shortest third.

Other depth models, same masks and trees: Depth Pro 2 H+ (Apple; research-only weights) with the plane
height ranked trees better than MoGe-2 in all three cities (0.93 vs 0.86, 0.81 vs 0.74, 0.83 vs 0.80;
paired CIs exclude 0) with no clear change in typical error (21 vs 25%, 22 vs 29%, 35 vs 33%; CIs
include 0). Top to base, Depth Anything 3 metric ranked trees far worse (0.03, 0.17, 0.33; sky bleeds
into the crown edge); Depth Pro 2 ranked them worse in Blacksburg (0.61 vs 0.86), about the same in
Springfield (0.76 vs 0.74) and better in Portland (0.83 vs 0.80, paired CI +0.01 to +0.05).

## Example: Sycamore Gap, England

![one photo to height, beside LiDAR](figures/workflow_sycamore.png)

Photo "Sycamore gap!" by Mollyyyyanders, May 2023, CC BY-SA 4.0 (Wikimedia Commons); felled
September 2023. LiDAR: Environment Agency 1 m composite first-return surface and ground models
(survey of January 2018, Open Government Licence), read point by point by WMS. Height = highest surface
value within 3 m of the stem minus the median ground: 13.8 m; the photo reads 16.1 m. The figure contains the photo and
is CC BY-SA 4.0 too.

## Known issues

- Some usable photos are bark or leaf close-ups that SAM 3 still calls a tree; they read far too
  short (the low points in Portland and Springfield).
- For trees under 5 m the inventory heights are also 1.18 to 1.39 times LiDAR, so LiDAR may miss
  small treetops or the trees grew after the flight; part of the small-tree excess may be the
  reference.
- Blacksburg and Springfield photos were read without EXIF rotation (`reader` = `measure.py`);
  "up" is taken from where SAM 3 finds sky.
- LiDAR flights: 2017 (Blacksburg), 2021 (Springfield), 2019 (Portland); photo dates are unknown.
- Sycamore Gap: the LiDAR is leaf-off and 5 years older than the photo, both of which make it read low.
- Heights are compressed more than the Deming slope says: with inventory height as an instrument for LiDAR the
  slope is 0.66, 0.61 and 0.59 (Blacksburg, Springfield, Portland; pooled 0.60, 0.55-0.65), not 0.70-0.73.
  Binned on the geometric mean of LiDAR and inventory heights, trees under 5 m read 1.28, 1.57 and 1.47 times,
  not 1.43-1.88 (`audit/`).
- Twenty reference trees "win" only against guessing their median height. A species lookup (median LiDAR height
  of other trees of the species) is as close in Blacksburg (23% vs 22%) and closer in Portland (22% vs 27%),
  though worse in Springfield (47% vs 29%) (`audit/`).
- The Depth Pro 2 comparison sets its plane height against MoGe-2 top to base. With the plane height for both,
  Depth Pro 2 ranks better by +0.06 (0.03-0.10), +0.04 (0.00-0.08) and +0.04 (0.02-0.06), so the Springfield CI
  touches 0 (`audit/`).
- The sky and ground check (Methods 1) and the factor-of-2 rule (Methods 4) were chosen while looking at Blacksburg
  and Springfield; Springfield's rank correlation was 0.59 before the factor-of-2 rule. Portland, measured after both
  were fixed, is the test of them. A fourth city, Newport News VA (94 trees with LiDAR), was measured and is not shown.

## Run

`fetch_inventory.py`, `make_trees.py`, `ept_heights.py <site> <EPT name>`, `score_sites.py`,
`cross_city.py`, `Rscript fig_scatter.R`; the clip: `lidar_scene.py pdx_tall OR_OLCMetro_2019
-122.694405 45.573015 70`, `scene_frames.py`. Remeasuring photos needs `fetch_photos.py`, a CUDA GPU
and the gated `facebook/sam3` weights, then `collect_photo_heights.py` with its paths changed.
`size_fig.py`. Sycamore Gap: `syc_sample.py` (about 1 request in 5 passes the rate limit, so it is
slow), `photo_points.py "Sycamore gap!.jpg" syc.npz` (GPU), then `workflow_fig.py syc.npz
results/sycamore_ea_samples.jsonl figures/workflow_sycamore.png` with the `--credit`, `--lidar` and
`--name` labels shown in the figure.

Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
