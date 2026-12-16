# 7. Implementation

<!-- Owners: Muhammed İkbal Ceyhan (7.1, 7.2), Feyiz Ali Bozkurt (7.3). Sources for 7.1-7.2: src/guvenli_rota/
(module docstrings), scripts/ (docstrings), config/regions.yaml, pyproject.toml, tests/ (docstrings and test
names), .github/workflows/tests.yml, git log of .github/workflows/tests.yml, `pytest -q` and
`pytest --collect-only -q` on branch feature/report-routing (from main 48417ac), 16.12.2026. -->

This section describes how the code is organised (7.1), how it is tested (7.2) and how the results can be
reproduced (7.3). Section 5.0 gives the architecture and the technology choices.

## 7.1 Package layout and scripts

The code has two parts:
- **the package** `src/guvenli_rota/`, which holds the reusable logic and is installed with `pip install -e .`;
- **the scripts** in `scripts/`, which download data, build grids and scenes, and run the demo and the
  experiment.

Results go to `reports/` and data to `data/`. Large data is not stored in git.

### Package

| Folder | Module | Task |
|---|---|---|
| `scene/` | `core.py` | The `Scene` class: load, save and validate a scene folder; surface, obstacle mask and coordinate conversion (section 5.1). |
| | `synthetic.py` | Builds a synthetic scene from a seed: terrain, buildings, vehicles, observers and tasks, at 5, 10 or 30 m. |
| | `converter.py` | Builds the real-data scenes from the common 30 m grid and the OSM buildings. |
| `connectivity/` | `line_of_sight.py` | Line of sight from one point to every cell of a grid. Written for cell site antennas in Phase 0, now also used for observers. |
| `visibility/` | `observer.py` | The view of one observer (range, field of view, heading, eye height, day or night) and the summed visibility layer (section 5.2). |
| | `ground_truth.py` | Ray-traced 3D visibility against a triangle mesh of the scene, used as ground truth (section 5.2). |
| `routing/` | `astar.py` | Weighted A* on the grid (section 5.3). |
| | `scene_route.py` | Routing on a scene: slope, blocked cells and the visibility layer, then A* (section 5.3). |
| | `observer_removal.py` | The optional observer removal mode (section 5.4). No main-pipeline module imports it. |
| `evaluation/` | `metrics.py` | Route length, resampling every 1 m, visible share, length increase and the paired statistics of section 8. |
| (top level) | `common.py` | Shared paths, the region list from `config/regions.yaml` and the download manifest. |

<!-- module docstrings in src/guvenli_rota/; connectivity/line_of_sight.py is imported by visibility/observer.py;
routing/__init__.py does not export observer_removal (decision of 03.12.2026, CLAUDE.md). -->

### Scripts

There are 27 scripts in four groups. Each one gives its inputs and outputs in its docstring.

| Group | Scripts | What they do |
|---|---|---|
| Phase 0: download and check | `download_dem.py`, `download_worldcover.py`, `download_osm.py`, `download_ookla.py`, `download_opencellid.py`, `extract_osm_masts.py`; `check_dem.py`, `check_worldcover.py`, `check_osm.py`, `check_ookla.py`, `check_opencellid.py`, `check_needs.py`, `check_data_pixels.py`, `plot_quicklook.py`; `h1_antalya.py`, `los_demo.py`, `astar_demo.py` | Download and clip the open data for the three regions and log each file in the manifest. Check each data set and draw quick-look figures. Run the H1 pre-test and the first line-of-sight and A* demos. |
| Grid and scenes | `build_grid.py`, `check_grid.py`, `build_buildings.py`, `check_buildings.py`, `build_real_scene.py`, `make_synthetic_scenes.py` | Put elevation, slope, land cover and roads on one 30 m grid per region and check the alignment. Rasterise the OSM buildings. Build the two Antalya scenes and write the synthetic scenes with a top view of each. |
| Demo and experiment | `demo_unseen_route.py`, `exp_visibility.py`, `demo_observer_removal.py` | The end-to-end demo, the first experiment (H4, H5) and the observer removal demo. They write the tables in `reports/checks/` and the figures in `reports/figures/`. |
| Report | `build_report.py` | Joins the sections in `docs/final_report/` into `reports/final_report.md` and lists the sections without a file and the lines still marked as open. |

<!-- ls scripts/*.py = 27 on 16.12.2026; one-line summaries from each script's docstring. -->

## 7.2 Testing

### What the tests check

The tests are in `tests/`, one file per module or script. `pytest -q` collects 300 tests in 17 files.
Parametrised tests count once per parameter set.

| Area | Test file (tests) | What is checked |
|---|---|---|
| Scene format | `test_scene.py` (28) | Save and load round trip, the cell-centre rule, both surface rules, coordinate conversion, and validation errors that name the file and the field. |
| Synthetic scenes | `test_synthetic.py` (41) | The same seed gives the same scene, coarse terrain is the block mean of the 5 m terrain, the points are the same at every resolution, building cover, observer spacing and tower observers. |
| Real-data scenes | `test_real_scene.py` (31) | Building height rules, the ground estimate under buildings, the two Antalya variants and the committed task table. |
| Line of sight | `test_line_of_sight.py` (11) | A hill hides the cells behind it, range, antenna and receiver height, Earth curvature, and that splitting the work into chunks gives the same result. |
| Observer visibility | `test_observer_visibility.py` (10) | Range, field of view and heading, a wall that hides cells, the shorter night range, and that the layer of two observers is the sum of their single layers. |
| Ground truth | `test_ground_truth.py` (7) | Rays against a wall and a ridge, a thin wall that the grid misses, and agreement with the grid viewshed on a small 5 m scene. |
| A\* | `test_astar.py` (34), `test_astar_visibility.py` (50) | Hand-solved small grids, slope limit, nodata, corner cutting, blocked cells and invalid input. A larger `w_vis` never gives a more visible route. On 45 random grids the result matches NetworkX's A\* on an independent graph. |
| Routing on scenes | `test_scene_route.py` (6) | A wall scene where the fastest route is seen and the unseen route goes behind the wall. Slope ignores buildings. |
| Observer removal | `test_observer_removal.py` (11), `test_demo_observer_removal.py` (4) | The optional mode of section 5.4 and its demo. |
| Evaluation | `test_metrics.py` (18) | Length, resampling, visible share, the same share at 30 m and 5 m for the same route, and the paired statistics on hand-computed cases. |
| Demo and experiment | `test_demo_unseen_route.py` (5), `test_exp_visibility.py` (14) | Task selection, one row per route, the 5 m estimate equals the 5 m reference, the summary on a hand-computed table, and the ground-truth columns. |
| Manifest and report | `test_manifest.py` (4), `test_build_report.py` (10) | One manifest row per file. The report sections are joined in order, source comments are removed, and open lines are listed. |
| Integration | `test_integration.py` (16) | The whole main pipeline, see below. |

Three kinds of checks recur:
- **Hand-solved cases.** Small grids whose answer can be worked out on paper.
- **Properties.** Statements that must hold for any input, for example that the unseen route is never more
  visible than the fastest one.
- **Independent implementations.** NetworkX's A\* for the router, and ray tracing for the grid viewshed.

<!-- pytest --collect-only -q: per-file counts above, 300 collected (16.12.2026); test names in each file;
test_astar.py::test_matches_networkx_astar (25 seeds) and test_astar_visibility.py::test_matches_networkx_with_visibility_and_blocked
(20 seeds) = 45 random grids. -->

### Integration test

`tests/test_integration.py` runs the main pipeline end to end:

1. Build the scene (`make_scene`).
2. Compute the visibility layer (`scene_visibility`).
3. Plan the fastest route (`w_vis = 0`) and the unseen route (`w_vis = 5`) for every task (`plan_task`).
4. Save the scene, load it again and plan again.

It does this for four small scenes (600 m × 600 m, so the file runs in a few seconds):
- hills, 10 m, without and with tower observers;
- flat, 10 m;
- hills, 30 m, with tower observers.

For each scene it checks four things:
- both routes join start and goal through neighbouring cells;
- no route enters an obstacle cell;
- the unseen route is not more visible than the fastest one;
- the loaded scene gives the same routes.

<!-- tests/test_integration.py: module docstring, CASES, the four test functions (4 cases x 4 tests = 16). -->

### Continuous integration

GitHub Actions runs `pytest -q` on every pull request and on every push to `main`. This has been in place since
19.11.2026. The job:
- uses Python 3.11 on Ubuntu;
- installs only the packages the tests need: numpy, scipy, networkx, pyyaml, pyproj, rasterio, shapely,
  trimesh, rtree and pytest;
- installs the package itself with `pip install -e . --no-deps`.

pandas and matplotlib are not installed in CI. Some tests load the demo and experiment scripts, and those
scripts write tables with pandas and draw figures with matplotlib. These two libraries are therefore imported
inside the functions that use them, not at the top of the file. A test can then load a script without them.
The same rule applies to `common.py`. The rule is written in `CLAUDE.md`.

Embree is not installed in CI either. The ground-truth tests then use trimesh's own ray-triangle backend with
rtree. They are skipped only if trimesh or rtree is missing.

<!-- .github/workflows/tests.yml; git log --diff-filter=A .github/workflows/tests.yml: 33fec3d, 19.11.2026;
lazy imports: src/guvenli_rota/common.py (lines 46, 59), scripts/demo_unseen_route.py (112, 115, 157),
scripts/demo_observer_removal.py (120, 123, 184); tests/test_demo_unseen_route.py loads the script with
importlib; visibility/ground_truth.py (backend "embree" or "triangle"); tests/test_ground_truth.py and
tests/test_exp_visibility.py (pytest.importorskip("trimesh"), ("rtree")). -->

### Skipped tests and current count

Five tests in `test_real_scene.py` check the built Antalya scenes in `data/scenes/`. These scenes are not in git
(section 7.3), so the tests are skipped when the scenes have not been built. This is always the case in CI.

On 16.12.2026, `pytest -q` gave **295 passed, 5 skipped** in about 5 s. The run was on a machine without the
Antalya scenes, on a branch from `main` (commit `48417ac`). On a machine with the scenes built, all 300 run.

<!-- pytest -q -rs on 16.12.2026: "295 passed, 5 skipped in 5.04s"; skip reason "data/scenes/antalya_dem not
built, run scripts/build_real_scene.py" (test_real_scene.py lines 213, 221, 230, 237, 247). Section 5.0 gives
281 tests on 14.12.2026, before PR #41-#43. -->
