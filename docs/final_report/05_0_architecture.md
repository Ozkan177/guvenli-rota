# 5. System design

<!-- Owner: Özkan Damdelen. Sources: src/guvenli_rota/ (module docstrings), scripts/, tests/, pyproject.toml,
requirements.txt, .github/workflows/tests.yml, docs/scene_format.md, CLAUDE.md (data source notes and the
decision of 03.12.2026), scripts/exp_visibility.py docstring (Embree timing), visibility/ground_truth.py
docstring (timing without Embree). Checked against main on 14.12.2026. -->

This section starts with the overall architecture, the data model and the technology choices (5.0). The
following subsections describe the parts in detail:
- 5.1 the scene format;
- 5.2 the visibility model;
- 5.3 routing;
- 5.4 the optional observer removal mode.

## 5.0 Architecture, data model and technology choices

### Architecture

The system is a Python package (`src/guvenli_rota/`) plus command-line scripts (`scripts/`). The package holds
the reusable logic and is covered by unit tests. The scripts download data, build scenes and run the demo and
the experiments, and they write their results to `reports/`.

Every run goes through the same pipeline:

| Step | What happens | Module |
|---|---|---|
| 1. Scene | A synthetic scene is generated from a seed, or a real-data scene is built from open data. Both are written in the common scene format. | `scene/synthetic.py`, `scene/converter.py`, `scene/core.py` |
| 2. Visibility | The view of every observer is computed on the scene surface and summed into a visibility cost layer. | `connectivity/line_of_sight.py`, `visibility/observer.py` |
| 3. Routing | Weighted A* finds the fastest route (`w_vis = 0`) and the unseen route (`w_vis > 0`). | `routing/astar.py`, `routing/scene_route.py` |
| 4. Evaluation | Each route is resampled every 1 m and its visible share is measured on a grid. With ray tracing, it is also measured against ground truth. | `evaluation/metrics.py`, `visibility/ground_truth.py` |
| 5. Output | Tables (CSV) and figures (PNG) under `reports/`, used by the README and this report. | `scripts/demo_unseen_route.py`, `scripts/exp_visibility.py` |

Two design rules hold the pipeline together:

- **The scene format is the only interface between "where the data comes from" and "what is done with it".**
  The generator and the converter only write scenes. Every later step only reads them. This is why the same
  planner runs on synthetic and real scenes without changes (RQ3, section 8.3).
- **Extra features stay outside the main pipeline.** The observer removal mode (5.4) lives in its own module,
  script and tests. No main-pipeline module imports it, so it can be removed without breaking anything
  (decision of 03.12.2026).

### Data model

| Object | Content | Where it is defined |
|---|---|---|
| Scene | Metadata (CRS, resolution, origin, seed or region), terrain raster, obstacle polygons with heights, observers, tasks, optional land cover | `docs/scene_format.md`, `scene/core.py` (`Scene`) |
| Derived grids | Surface (terrain plus obstacle heights, or the DEM itself for real scenes), obstacle mask, ground slope, visibility cost. All on the scene grid. | `Scene.surface()`, `Scene.obstacle_mask()`, `scene_route.scene_visibility()` |
| Route | Cell path, total cost, visibility cost and visible cell count (A* result), and world coordinates for evaluation | `routing/astar.py` (`AStarResult`), `evaluation/metrics.py` |
| Result tables | One row per route or per summary group, with every setting in its own column | `reports/checks/*.csv` |

All coordinates are in EPSG:32636 (UTM zone 36N), so every distance is in metres. Scenes are folders of
standard files (JSON, GeoTIFF, GeoJSON), so they can be opened in GIS tools as well as in our code. Synthetic
scenes are not stored in git, because they are rebuilt from their seed. Real-data inputs are logged with
their SHA256 checksums in `data/data_manifest.csv` (section 7).

### Technology choices

| Need | Choice | Why | Alternatives considered |
|---|---|---|---|
| Language | Python 3.10+ (CI on 3.11) | The whole team knows it, and it has mature libraries for rasters, geometry and statistics. | — |
| Grid arithmetic and statistics | NumPy, SciPy | Every layer is an array of the same shape, so operations are vectorised. SciPy provides the Wilcoxon and Spearman tests. | — |
| Geodata | rasterio, pyproj, Shapely (GeoPandas only in one Phase 0 check) | Reading Cloud Optimized GeoTIFF windows without downloading whole tiles, CRS handling, building polygons. | GDAL directly (rasterio wraps it with a simpler API) |
| OpenStreetMap | Geofabrik extract read with osmium and OSMnx | A dated, reproducible file. | The Overpass API, dropped because it returned HTTP 502 under load (section 6) |
| Ookla data | DuckDB | Reads only the needed rows of remote Parquet files, instead of downloading 190 MB per quarter. | — |
| Line of sight and visibility | Our own grid implementation | We need per-observer range, field of view, heading, eye height and day/night range on our scene grid, in CI without a GIS installation. | GIS viewshed tools (section 3), which do not run inside our test suite |
| Route search | Our own A* on the grid | The cost combines slope and a weighted visibility layer, obstacles are blocked, diagonal moves may not cut corners, and the heuristic must stay admissible (5.3). Working directly on the arrays avoids building a graph of every cell. | A general graph library |
| Ground truth | trimesh with Embree | It is an independent method: 3D rays against exact building prisms instead of grid cells. With Embree, one experiment seed takes about 30 s; without it, one seed did not finish in an hour. | trimesh's own ray-triangle backend, kept as a fallback; it gave identical results on 20 routes |
| Figures and tables | matplotlib, pandas | Standard, scriptable outputs that are written to `reports/` and regenerated from scripts. | — |
| Tests and CI | pytest, GitHub Actions | Tests run on every pull request (from PR #4 on). Only the packages the tests need are installed in CI. | — |

The heavier libraries, pandas and matplotlib, are imported inside the functions that need them. This keeps
the CI installation small: CI installs numpy, scipy, networkx, pyyaml, pyproj, rasterio, shapely, trimesh and
rtree.

### Interface approach

Senior Design I has no graphical interface. The system is used through scripts with documented options, for
example `python scripts/exp_visibility.py --building-density 0.02 0.1 --raycast`. Its outputs are CSV tables
and PNG figures. Each script states its inputs and outputs in its docstring, and the README gives the commands.
Senior Design II adds a map interface: a web map (Leaflet) with a Python backend, as planned in the proposal.
There the user picks start and goal points and sets the weights (FR-1) (section 10). Because the planner is
already a library with a small entry point (`scene_route.plan_route`), the backend can call it directly.

### Code size and tests

The package has 2,687 lines of Python in 11 modules (not counting `__init__.py`), and there are 26 scripts and
16 test files. On `main`, `pytest -q` runs 281 tests locally. The tests that need the locally built Antalya
scenes are skipped when the scenes are missing, as in CI.

<!-- wc -l src/guvenli_rota/**/*.py = 2687 (main at 14.12.2026, before PR #41/#42); ls scripts/*.py = 26;
ls tests/test_*.py = 16; pytest -q: 281 passed (README, Status). Update after the last merge. -->
