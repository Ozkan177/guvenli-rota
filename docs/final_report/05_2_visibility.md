## 5.2 Visibility

<!-- Owner: Furkan Şenol. Sources: src/guvenli_rota/connectivity/line_of_sight.py,
src/guvenli_rota/visibility/observer.py, src/guvenli_rota/visibility/ground_truth.py,
src/guvenli_rota/routing/scene_route.py (scene_visibility, DEFAULT_TARGET_HEIGHT_M),
src/guvenli_rota/scene/synthetic.py (make_observers, PERSON_EYE_HEIGHT_M, TOWER_EYE_HEIGHT_M),
docs/scene_format.md, scripts/exp_visibility.py (Embree timing),
tests/test_line_of_sight.py, tests/test_observer_visibility.py, tests/test_ground_truth.py. -->

The visibility step turns a scene into a per-cell cost grid for the router (section 5.0). It is split into two
parts: a grid viewshed used during planning, and a 3-D ray-traced model used only as an evaluation reference.

### Line of sight on the surface raster

`connectivity/line_of_sight.py` (`line_of_sight`) computes a boolean visibility map from one source cell to
every cell of a 2-D surface raster (`scene.surface()`, section 5.1).

- **Profile sampling.** For every target cell within `max_range` (Euclidean cell-centre distance), the segment
  between the source and target cell centres is split into `max(ceil(dist / cell_size), 1)` equal steps—one
  sample per cell spacing. Intermediate elevation samples are read with bilinear interpolation (`_bilinear`) on
  the four surrounding cell centres.
- **Line test.** The sight line runs linearly from `surface[source] + antenna_height` to
  `surface[target] + receiver_height`. A target is hidden if any intermediate surface sample rises strictly
  above that line. No Fresnel zone or diffraction is modelled.
- **Earth curvature and refraction.** An optional flag (`earth_curvature`, default `False`) adds an Earth bulge
  term with standard atmospheric refraction (`k = 4/3`, `R = 6,371,000 m`):
  `d * (d_total - d) / (2 * k * R)`. Observer visibility leaves this flag off because observer ranges are at
  most 1.5 km.
- **Edge and no-data rules.** The source cell is always visible. Cells beyond `max_range` or with `NaN`
  elevation are not visible. `NaN` samples along a profile do not block the line.
- **Memory chunking.** Targets are sorted near to far and processed in chunks capped at `CHUNK_CELLS = 2^21`
  (2,097,152) target-sample pairs at once, so large grids do not exhaust memory.

<!-- src/guvenli_rota/connectivity/line_of_sight.py: _bilinear, line_of_sight, EARTH_RADIUS_M = 6_371_000.0,
REFRACTION_K = 4 / 3, CHUNK_CELLS = 1 << 21 -->

The defaults of `line_of_sight` (`antenna_height = 30.0 m`, `receiver_height = 1.5 m`, `max_range = 10,000 m`)
were written for base-station line of sight in Phase 0 (`scripts/los_demo.py`). For observer visibility, the
caller supplies the observer's eye height and range and uses `DEFAULT_TARGET_HEIGHT_M = 1.7 m` as the target
height above the surface.

<!-- src/guvenli_rota/routing/scene_route.py: DEFAULT_TARGET_HEIGHT_M = 1.7;
src/guvenli_rota/visibility/observer.py: observer_viewshed(..., target_height=1.7) -->

### Observer model

`visibility/observer.py` (`observer_viewshed`) wraps `line_of_sight` with the observer attributes defined in
`observers.json` (section 5.1):

- **Position.** World coordinates `(x, y)` are snapped to the enclosing grid cell (`_world_to_cell`, matching
  `Scene.world_to_cell`). An observer outside the grid raises `ValueError`.
- **Day and night range.** `time = "day"` selects `range_day_m` and `time = "night"` selects `range_night_m`.
  In the synthetic generator, the defaults are 1,500 m by day and 300 m by night.
- **Eye height.** `eye_height_m` is added to the surface elevation at the observer's cell. Ground observers use
  1.7 m (`PERSON_EYE_HEIGHT_M`) and tower observers use 10.0 m (`TOWER_EYE_HEIGHT_M`, controlled by
  `tower_fraction` in `scene/synthetic.py`).
- **Field of view and heading.** `fov_deg` is the horizontal field of view in `[0, 360]` degrees, centred on
  `heading_deg` (0° = north, clockwise). When `fov_deg < 360`, `_within_fov` keeps only cells whose bearing lies
  within `fov_deg / 2` of `heading_deg`, wrapping across north. When `fov_deg = 360`, `heading_deg` is ignored.
  Synthetic scenes draw `fov_deg` from `{360, 180, 120}` degrees and a uniform heading.
- **Immediate neighbourhood.** The observer's own cell and its eight immediate neighbours are always marked
  visible wherever the surface is not `NaN`, even outside `fov_deg` or when `max_range = 0`.

<!-- src/guvenli_rota/visibility/observer.py: observer_viewshed, _world_to_cell, _observer_range_fov,
_within_fov; src/guvenli_rota/scene/synthetic.py: make_observers, PERSON_EYE_HEIGHT_M = 1.7,
TOWER_EYE_HEIGHT_M = 10.0, range_day_m = 1500.0, range_night_m = 300.0, fov_choices = (360.0, 180.0, 120.0) -->

### Visibility cost layer

`visibility/observer.py` (`visibility_cost`) combines all observers on a scene into one `float64` grid of the
same shape as the surface:

- **Aggregation.** By default (`weights = None`), every observer gets weight `1.0`, so each cell holds the
  number of observers that see it. An optional `weights` sequence (one finite, non-negative float per observer)
  produces a weighted sum instead; observers with weight `0` are skipped.
- **Obstacle cells.** When `obstacle_mask` is supplied, obstacle cells are set to `0.0` (never `NaN`).
  `routing/scene_route.py` (`scene_visibility`) calls `visibility_cost` with `scene.surface()` and
  `obstacle_mask = scene.obstacle_mask()`. The router separately prevents routes from entering obstacle cells
  through its own `blocked` mask (section 5.3).
- **Reuse.** Because the cost layer does not depend on `w_vis`, `scene_visibility` is computed once per scene
  and reused for both the fastest and unseen routes (section 5.0).

<!-- src/guvenli_rota/visibility/observer.py: visibility_cost;
src/guvenli_rota/routing/scene_route.py: scene_visibility -->

### Grid viewshed run time and tests

In the benchmark recorded in `visibility/observer.py`, computing `visibility_cost` on a 3 km × 3 km synthetic
`hills` scene at 10 m resolution (300 × 300 cells) with 5 observers took a median of **2.14 s** for
`time = "day"` (1,500 m range) and **0.05 s** for `time = "night"` (300 m range). On the 30 m Antalya scene
(334 × 334 cells, 4 observers), the visibility layer took **0.30 s** (section 8.3).

<!-- src/guvenli_rota/visibility/observer.py module docstring; reports/checks/demo_unseen.csv: visibility_s 0.299 -->

Unit tests cover both modules:
- `tests/test_line_of_sight.py` (11 tests): flat terrain, wall and single-peak occlusion, low bump under a high
  antenna, range cutoff, antenna and receiver height sensitivity, `NaN` targets, Earth curvature horizon,
  out-of-grid error, and chunking equivalence.
- `tests/test_observer_visibility.py` (10 tests): range cutoff, 90° field of view, heading wrap-around across
  north, wall occlusion, shorter night range, immediate-neighbour override with `NaN`, unweighted and weighted
  multi-observer sums, obstacle cell zeroing, validation errors, and synthetic-scene integration.

<!-- tests/test_line_of_sight.py (11 test functions); tests/test_observer_visibility.py (10 test functions) -->

### Ray-traced ground truth

To measure grid resolution error (H4) without relying on another raster viewshed, `visibility/ground_truth.py`
evaluates visibility by 3-D ray casting over a triangle mesh of the scene:

- **Terrain mesh.** `scene_to_mesh` builds two triangles per grid quad connecting the cell centres of
  `scene.terrain` (skipping faces with `NaN` corners). `terrain_elevation` interpolates ground height on the
  exact same quad triangulation so ray endpoints lie on the mesh surface.
- **Exact obstacle prisms.** When `terrain_is_surface` is `False`, each polygon in `scene.obstacles` with
  `height_m > 0` is extruded directly into vertical wall triangles (sunk 0.5 m below the terrain base to avoid
  leaks on slopes) and a triangulated roof cap (a two-triangle split for simple convex quadrilaterals, and
  Shapely constrained Delaunay triangulation otherwise). Footprints are never rasterised. When
  `terrain_is_surface` is `True`, extrusion is skipped so obstacles already present in the DSM are not counted
  twice.
- **Ray test and route sampling.** `point_visible` places the observer eye at exact world coordinates
  `(ox, oy, z_ground + eye_height_m)` and each target at `(px, py, z_ground + 1.7 m)`. Points outside the
  scene, active range, or horizontal field of view are rejected first; the rest are tested in chunks of 2,048
  rays (`multiple_hits = False`), and a hit strictly between `1e-4 m` from the eye and `1e-4 m` before the
  target blocks sight. `route_visibility` resamples the route polyline every 1 m
  (`evaluation/metrics.py`, `resample_route`) and counts a sample as visible if at least one observer has an
  unobstructed ray to it.
- **Backends and speed.** The module automatically uses Intel Embree (Wald et al., 2014) via `embreex`
  (`trimesh.ray.ray_pyembree`) when installed, and falls back to `trimesh.ray.ray_triangle` (using `rtree`)
  otherwise. On 20 routes, both backends gave identical visible shares. Without Embree, a 10 km route (10,001
  samples, 3 observers) on a 3 km × 3 km 10 m `hills` mesh (191,632 triangles) took **0.25 s** to build the
  mesh and **104.14 s** to cast rays (**104.39 s** total), and one full experiment seed (60 routes, ~180 km on
  a 5 m mesh) did not finish within an hour. With Embree, one seed took about **30 s** on one desktop.
- **Agreement and tests.** On a 300 m × 300 m 5 m `hills` scene (`seed = 0`, 5 % building cover, 1 observer,
  day), `point_visible` agreed with `observer_viewshed` on **98.63 %** of passable cells and **97.14 %** of all
  cells (2.53 s without Embree). `tests/test_ground_truth.py` (7 tests) checks flat ground and wall occlusion
  by day and night, field-of-view filtering, an unrasterised 1 m wall on a 30 m grid that still blocks rays,
  terrain ridge occlusion, multi-observer route visibility, the 5 m agreement check, and `terrain_is_surface`
  handling.
- **Why it is a grid-independent reference—and its limit.** Because obstacles remain exact vector prisms and
  routes are tested at exact 1 m points, small buildings that fall between cell centres on a coarse grid still
  cast shadows. The reference is not fully continuous, however: its ground surface is still the triangulated
  5 m terrain grid, so any terrain detail finer than 5 m is absent from both the grid viewshed and the mesh.

<!-- src/guvenli_rota/visibility/ground_truth.py (module docstring, scene_to_mesh, terrain_elevation,
point_visible, route_visibility, ray_backend, _RAY_EPS_M = 1e-4, _PRISM_BASE_SINK_M = 0.5,
_RAY_CHUNK_SIZE = 2048); scripts/exp_visibility.py docstring (Embree ~30 s/seed vs >1 h without Embree,
20-route backend identity); tests/test_ground_truth.py (7 test functions) -->
