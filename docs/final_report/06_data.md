## 6. Data

<!-- Owner: Feyiz Ali Bozkurt. Sources: reports/veri_fizibilite_raporu.md (Phase 0, 28.10.2026), reports/checks/*.csv,
config/regions.yaml, scripts/build_grid.py, scripts/check_grid.py, scripts/build_buildings.py,
src/guvenli_rota/scene/synthetic.py, scripts/make_synthetic_scenes.py, src/guvenli_rota/scene/converter.py,
scripts/build_real_scene.py, data/data_manifest.csv. Numbers were checked against these files on 08.12.2026. -->

The planner works in two environments (section 2): synthetic scenes that we generate, and real-data scenes
built from open data. This section describes the open data we evaluated in Phase 0, the common grid built from
it, and how both kinds of scene are produced. Their shared format is described in section 5.1. The limitations
of the data are discussed in section 9.

### 6.1 Open datasets and test regions

In Phase 0 we checked whether the open datasets named in the proposal can be downloaded, cover our test regions
and are detailed enough for the project. Every download is recorded with its source, date and SHA256 checksum
in `data/data_manifest.csv` (section 7), and every number below is produced by a script under `scripts/`.

We used three provisional test regions of about 10 km x 10 km each (`config/regions.yaml`): a peri-urban area
in Antalya (Konyaaltı/Kepez), a mountain area near Saklıkent (Taurus Mountains) and a plain near Çumra (Konya).
Each region is a square of 10.02 km, or 334 x 334 cells of 30 m, in UTM zone 36N (EPSG:32636). The Antalya box
was moved north after the first check, because about 20% of the original box was sea; the final box has 0.03%
water.
<!-- config/regions.yaml (comments); reports/checks/worldcover.csv: pct_water 0.03 for antalya_periurban -->

| Dataset | Use in the project | Coverage of the three regions | Decision |
|---|---|---|---|
| Copernicus DEM GLO-30 (2021) | Elevation and slope | Complete, 0% void | Used |
| ESA WorldCover 10 m 2021 v200 | Land cover | Complete, 0% nodata | Used |
| OpenStreetMap (Geofabrik extract of 01.10.2026) | Roads and building footprints | All three regions | Used |
| Ookla Speedtest open data, mobile tiles | Measured mobile speed | Area covered in 2026 Q3: Antalya 67.0%, Konya 7.5%, Saklıkent 1.0% | Main connectivity source; conditional in rural areas |
| OpenCelliD (MCC 286) | Cell site positions | 269 cells in the Antalya box, none in the other two | Conditional: peri-urban region only, as auxiliary data |

<!-- reports/checks/dem.csv (void_pct 0.0), worldcover.csv (nodata_pct 0.0), ookla.csv (area_pct_latest),
opencellid.csv (cells_in_box); decisions from reports/veri_fizibilite_raporu.md, section 1 -->

The three regions differ as intended. WorldCover classes 43.2% of the Antalya box as built-up and 35.8% as
tree cover, 77.8% of the Saklıkent box as grassland, and 81.3% of the Konya box as cropland. Elevation ranges
from 19 to 309 m in Antalya, 999 to 2651 m in Saklıkent and 1003 to 1042 m in Konya.
<!-- reports/checks/worldcover.csv; reports/checks/dem.csv (z_min, z_max) -->

The connectivity data turned out to be much weaker than the terrain data. Ookla tiles are about 480 m wide and,
outside the city, few and thinly sampled: in Konya 90.6% and in Saklıkent 75.0% of the 2026 Q3 tiles have fewer
than five tests. OpenCelliD lists only 20,310 cells for all of Turkey, and all positions in the Antalya box are
estimates (`changeable = 1`, 100%). The H1 pre-test built on these data is reported in section 8. After meeting 4
(11.11.2026) the project focus moved to visibility, and the connectivity layer was not developed further this
semester.
<!-- reports/checks/ookla.csv (pct_tiles_lt5_tests); reports/checks/opencellid.csv (changeable_pct);
20,310 cells: reports/veri_fizibilite_raporu.md, section 3.5 -->

### 6.2 Common 30 m grid

For each region, four layers were brought onto the same grid (EPSG:32636, 30 m, 334 x 334 cells) by
`scripts/build_grid.py`: elevation (bilinear resampling), slope (computed from the resampled elevation),
land cover (WorldCover resampled with the `mode` rule, so class codes are never averaged) and roads (OSM ways
rasterised with their road class).

`scripts/check_grid.py` tests the alignment in three ways. First, all layers must have the same CRS, transform
and shape, with the origin on the 30 m lattice. Second, the grid values in 2000 random cells are compared with
the raw source read at the same points, and again at points shifted by one cell; if the grid is aligned, the
unshifted comparison must agree best. Third, OSM road nodes must fall on road cells. All checks passed in all
three regions:

| Region | DEM median abs. error, unshifted / best 1-cell shift (m) | Land cover agreement, unshifted / best 1-cell shift | OSM road nodes on road cells |
|---|---|---|---|
| Antalya | 0.37 / 0.80 | 92.5% / 75.1% | 100% |
| Saklıkent | 1.85 / 4.75 | 97.5% / 87.6% | 100% |
| Konya | 0.09 / 0.18 | 96.8% / 89.8% | 100% |

<!-- reports/checks/grid.csv -->

A building layer was added to the same grid from OSM building footprints (`scripts/build_buildings.py`).
Each cell stores the share of its area covered by buildings, computed on 10 x 10 sub-cells. Antalya has 29,888
OSM buildings covering 7.22% of the region; 87.9% of that building area lies in cells that WorldCover calls
built-up. In Saklıkent (341 buildings, 0.04% of the area) and Konya (2,419 buildings, 0.34%) buildings are rare.
Conversely, OSM buildings cover only 13.88% of the WorldCover built-up area in Antalya, because a built-up
30 m cell also contains streets, yards and gardens.
<!-- reports/checks/buildings.csv -->

### 6.3 Synthetic scenes

Synthetic scenes give us a world whose geometry we know exactly, so visibility can be checked against a ground
truth (sections 5.2 and 8). They are produced by `src/guvenli_rota/scene/synthetic.py` and written to disk by
`scripts/make_synthetic_scenes.py`:

- **Size and frame:** 3 km x 3 km in a local frame of EPSG:32636, so all distances are in metres.
- **Terrain types:** `flat`, a plain at about 1000 m with 1-4 m of relief; and `hills`, four to seven Gaussian
  hills plus smoothed noise at 300, 100 and 30 m, rescaled to 50-150 m of relief.
- **Obstacles:** buildings are axis-aligned rectangles with sides of 8-30 m and heights of 3-30 m, at least 3 m
  apart and only on ground with a slope of at most 20°. They are added until their footprints reach the target
  building density (default 10% of the area). Ten vehicles (2 x 5 m, 1.5 m high) are placed on free ground.
- **Observers and tasks:** observers stand at free points with an eye height of 1.7 m, a day range of 1500 m and
  a night range of 300 m; their field of view (360°, 180° or 120°) and heading are drawn from the seed. Since
  Task 11a, any two observers are at least 1000 m apart in a 3 km scene (`min_spacing_m`; a third of the scene
  side in smaller scenes), and an optional share of them stand on 10 m towers (`tower_fraction`, default 0).
  Both settings only move or raise the observers; terrain, obstacles and tasks of a seed stay the same. Each task
  has its start and goal in bands near opposite edges of the scene, so every route crosses it.
- **Resolutions:** the terrain is always generated at 5 m. The 10 m and 30 m grids are block means of the 5 m
  grid, and obstacles, observers and tasks are generated once in world coordinates. The three resolutions of
  one seed therefore describe the same world, which is what the resolution comparison of H4 needs.
- **Seeds:** each part of a scene (terrain, obstacles, observers, tasks) draws from its own random generator
  seeded with the scene seed. The same seed always gives the same scene, and changing for example the building
  density does not move the hills.

The default set is both terrain types, seeds 0-4 and the three resolutions (30 scenes). Scenes are not
committed: they are regenerated from their seed (section 7). One top-view figure per terrain type and seed is
kept in `reports/figures/synthetic/`.
<!-- src/guvenli_rota/scene/synthetic.py (module docstring, make_terrain, make_obstacles, make_observers,
make_tasks); scripts/make_synthetic_scenes.py (usage line: kinds flat hills, seeds 0-4, resolutions 5 10 30) -->

<!-- min_spacing_m and tower_fraction: make_observers docstring and default_min_spacing_m in
src/guvenli_rota/scene/synthetic.py (Task 11a, PR #35). The scene count does not change. -->

![Synthetic hills scene, seed 0, at 5, 10 and 30 m](../../reports/figures/synthetic/synthetic_hills_s0.png)

*Figure 6.1. One synthetic hills scene (seed 0) at the three resolutions. At 30 m a building that does not cover a
cell centre disappears from the grid (section 5.1).*

### 6.4 Real-data scene: Antalya

The real-data converter (`src/guvenli_rota/scene/converter.py`, run by `scripts/build_real_scene.py`) writes the
Antalya region in the same scene format, on the common 30 m grid (334 x 334 cells):

- **Terrain:** the Copernicus DEM. This is a surface model that already contains roofs and tree tops.
- **Obstacles:** OSM building footprints, projected to EPSG:32636 and clipped to the region. Of the 29,888
  buildings that intersect the region's longitude/latitude box, 29,347 remain inside the UTM grid.
- **Land cover:** WorldCover classes on the same grid (`landcover.tif`).
- **Observers:** three hand-placed observers, one 10 m tower and two people at 1.7 m (placement below).
- **Tasks:** 20 tasks, five for each combination of pedestrian or vehicle and day or night. T1-T5 are
  hand-picked pedestrian tasks with start and goal near opposite edges of the region; the observers were
  placed for these five. T6-T20 come from a seeded generator (`converter.generate_tasks`, seed 0): endpoints
  lie outside buildings on passable ground in both variants, vehicle endpoints lie on an OSM road a car can use
  (motorway to residential and service roads, no tracks or footways), and start and goal are in the same
  connected region and at least 3 km apart. The planner does not use the mode yet, so vehicle tasks are routed
  like pedestrian ones.
<!-- real_scene_antalya_scene.csv (n_buildings 29347); scripts/build_real_scene.py (OBSERVERS, TASKS, TASK_MIX,
module docstring); reports/checks/real_scene_antalya_tasks.csv; P5b, PR #33;
29,888 from reports/checks/buildings.csv (building_count) -->

**Building heights.** OSM rarely records how tall a building is. The converter uses the `height` tag when it is
valid, otherwise `building:levels` x 3 m, otherwise a default of 6 m, and stores the source of each height. In
Antalya only 42 buildings (0.14%) have a `height` tag and 440 (1.50%) have a number of levels; the other 28,865
(98.36%) get the 6 m default. Building heights in the real scene are therefore mostly an assumption.

| Height source | Buildings | Share | Median height (m) |
|---|---|---|---|
| OSM `height` tag | 42 | 0.14% | 12.0 |
| OSM `building:levels` x 3 m | 440 | 1.50% | 27.0 |
| Default 6 m | 28,865 | 98.36% | 6.0 |

<!-- reports/checks/real_scene_antalya.csv -->

**Two variants.** Because the DEM already contains the buildings, adding the OSM buildings on top would count
them twice (section 5.1). The converter therefore writes two scenes:

- `antalya_dem`: the DEM is the surface (`terrain_is_surface = true`). The OSM buildings are stored as obstacles,
  so the router does not enter them, but they are not added to the surface.
- `antalya_dem_buildings`: in building cells the DEM is replaced by an estimate of the ground, and the OSM
  buildings are added on top as prisms (`terrain_is_surface = false`). The ground under a building cell is
  interpolated from the nearest non-building cells (inverse distance weighting, GDAL FillNodata) and is never
  allowed to rise above the DEM. We did not use the lowest neighbouring cell instead, because many building
  cells in Antalya lie inside large blocks without any non-building neighbour, and on a slope the lowest
  neighbour puts the ground too low.

A cell counts as a building cell when its centre lies inside a footprint (section 5.1). With this rule 7.18% of
the Antalya cells are building cells, against a building area share of 7.22% from the sub-cell layer in 6.2, a
difference of 0.04 percentage points. The ground estimate lowers the DEM in building cells by 0.78 m on average
(median 0.36 m, maximum 9.71 m), and 33.73% of the building cells are not lowered at all. These small changes
show that a 30 m surface model keeps little of the individual buildings: most of their height is already
smoothed away in the DEM. A test checks that both variants load, that the building cell share matches the
building layer, and that outside building cells the surface of `antalya_dem_buildings` equals the DEM.
<!-- reports/checks/real_scene_antalya_scene.csv; tests/test_real_scene.py; converter.ground_under_buildings docstring -->

**Observer placement.** In the first version the three observers together saw 3.9% of the cells and 0.7% of the
fastest routes of the five tasks: the tower stood on the tip of the travertine plateau, which hid the city below
it, and the two people stood on streets inside dense blocks. In Task 11b the observers were moved by a stated
rule. The tower candidates were non-building cells on the southern rim of the plateau, and the ground candidates
were non-building road cells within three cells of a fastest route. Each candidate was ranked by the share of
the fastest routes it sees by day, and the best trio was kept. The new observers together see 19.7% of the cells
and 45.5% of the fastest routes, and at least 21% of each task's route.
<!-- scripts/build_real_scene.py module docstring (Task 11b, PR #31). Visibility measured with visibility/observer.py observer_viewshed by day on antalya_dem_buildings;
route shares on 1 m samples (evaluation/metrics.py visible_fraction). -->

![Antalya real-data scene](../../reports/figures/real_scene_antalya.png)

*Figure 6.2. Antalya real-data scene. Left: DEM hillshade, OSM building cells, observers and tasks (blue =
pedestrian, magenta = vehicle, dashed = night). Right: how much the ground estimate lowers the DEM in building cells of `antalya_dem_buildings`.*
