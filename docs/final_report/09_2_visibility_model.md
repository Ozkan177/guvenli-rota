## 9.2 Visibility model and grid effects

<!-- Owner: Furkan Şenol. Sources: docs/final_report/08_experiments.md (sections 8.5-8.6),
reports/checks/exp_visibility_summary.csv, reports/checks/exp_visibility.csv,
src/guvenli_rota/visibility/ground_truth.py, src/guvenli_rota/visibility/observer.py,
src/guvenli_rota/connectivity/line_of_sight.py, src/guvenli_rota/scene/synthetic.py,
scripts/exp_visibility.py, scripts/build_real_scene.py, tests/test_ground_truth.py. -->

The visibility results in section 8 show both what the model captures and where its approximations limit what
can be concluded.

**Synthetic ground truth vs real scenes.** In synthetic scenes every building, vehicle and terrain height is
known by construction, so routes can be scored against ray-traced ground truth (section 5.2). Real-data scenes
have no equivalent reference: open datasets do not record walls, fences, parked vehicles or tree heights, and
98.36 % of Antalya buildings lack height tags in OSM (section 9.1). Real-data runs therefore verify that the
pipeline runs on open data (RQ3), not that its visibility percentages match field sight lines.

<!-- docs/final_report/09_1_data.md (98.36 % default heights); docs/final_report/08_experiments.md section 8.3 -->

**Grid resolution and building rasterisation (H4).** Two opposing raster effects depend on cell size:
- **At 30 m, small buildings vanish and visibility is overstated.** Under the cell-centre rule
  (`all_touched = False`, section 5.1), a building smaller than a 30 m cell often covers no cell centre and is
  omitted from the grid. Against ray-traced ground truth, the 30 m grid overstates visibility by a mean of
  **+2.45 pp** (2 % buildings) and **+3.84 pp** (10 % buildings), with mean absolute errors of **7.07 pp** and
  **5.04 pp**, Spearman rank correlation falling to **0.84** and **0.61** (from **0.97** and **0.88** at 5 m),
  and single-route errors reaching up to 40 pp. This also degrades route quality (H5): with 2 % buildings, the
  unseen route's median visible share on the 5 m reference grows from **1.5 %** when planned at 5 m to **6.5 %**
  when planned at 30 m; with 10 % buildings at 30 m, the unseen route is more visible than the fastest route in
  **10 of 50** tasks (rank-biserial **−0.49**, compared with **−1.00** at 5 m).
- **At 5 and 10 m, bilinear interpolation slightly understates visibility.** Because almost every 8–30 m
  building covers at least one cell centre at fine resolution, building omission is small. Instead, bilinear
  sampling across the sharp height step at rasterised building edges in `line_of_sight` widens building shadows
  into neighbouring free cells, yielding small negative mean errors (**−0.87** and **−1.36 pp** at 2 %
  buildings; **−0.21** and **−0.06 pp** at 10 %) and mean absolute errors of **1.41 / 2.59 pp** (2 %) and
  **0.45 / 1.12 pp** (10 %) (section 8.6).

<!-- reports/checks/exp_visibility_summary.csv (h4gt_*, h5_*); reports/checks/exp_visibility.csv (mean error_gt_pp);
docs/final_report/08_experiments.md sections 8.5 and 8.6 -->

**Limits of the ray-traced reference.** `visibility/ground_truth.py` removes building rasterisation error by
extruding exact polygon prisms, and agrees with `observer_viewshed` on 98.63 % of passable cells on a small 5 m
scene. It is still bounded by the underlying elevation data: its ground mesh is triangulated from the 5 m
synthetic terrain grid rather than a continuous analytical surface, so terrain detail finer than 5 m is absent
from both the planner and the reference. On real scenes with `terrain_is_surface = true`, obstacle extrusion is
skipped and the mesh reflects only the 30 m DSM. Practically, full-scale evaluation also depends on Intel Embree
(`embreex`): one 60-route experiment seed runs in about 30 s with Embree but did not finish within an hour on
trimesh's fallback ray-triangle backend.

<!-- src/guvenli_rota/visibility/ground_truth.py docstring; tests/test_ground_truth.py (98.63 % passable agreement);
scripts/exp_visibility.py docstring (Embree ~30 s/seed vs >1 h fallback) -->

**Simplifications in the visibility model.** Several physical and operational factors are left out in Senior
Design I:
- **No trees or vegetation.** Although the scene format reserves `kind = "tree"` for obstacles, synthetic scenes
  place only buildings and vehicles (`scene/synthetic.py`), and the Antalya converter does not extrude WorldCover
  tree cover into 3-D obstacles. Open canopy and treeline concealment are therefore ignored.
- **Binary visibility without detection probability.** Each cell is strictly visible or hidden
  (`observer_viewshed` returns booleans, summed by `visibility_cost`). The model does not decay detection chance
  with distance, account for contrast or background clutter, or measure exposure duration in seconds.
- **Night only shortens range.** Switching from `time = "day"` to `time = "night"` only replaces `range_day_m`
  with `range_night_m` (1,500 m to 300 m for ground observers; 3,000 m to 600 m for the Antalya tower). Ambient
  lighting, shadow contrast and night-vision or thermal sensors are not modelled.
- **Static observers and geometric line of sight.** Observers stay at fixed coordinates and headings; line of
  sight ignores diffraction and keeps `earth_curvature = False` in `observer_viewshed` (negligible at 1.5 km).

<!-- src/guvenli_rota/scene/synthetic.py (make_obstacles, make_observers); src/guvenli_rota/visibility/observer.py;
src/guvenli_rota/connectivity/line_of_sight.py; scripts/build_real_scene.py (OBSERVERS) -->

Trees from WorldCover, distance-dependent detection probability, time spent in view, and richer observer and
night models are planned as model extensions in Senior Design II (section 10.2).
