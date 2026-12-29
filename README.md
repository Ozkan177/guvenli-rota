# Güvenli Rota: Safe Route Planning for Mission-Critical Systems

CSE 491 Senior Design, Group 7, Akdeniz University, Department of Computer Engineering.
Advisor: Assoc. Prof. Dr. Taner Danışman.
Team: Özkan Damdelen (lead), Muhammed İkbal Ceyhan, Feyiz Ali Bozkurt, Furkan Şenol.

The system proposes several routes for a field team or vehicle. Each route has three costs: travel time,
risk, and quality of the communication link. Because these objectives conflict, the planner returns a
Pareto set of non-dominated routes instead of a single best one. When the user picks a route, a language
model explains in Turkish why it was chosen and why the others were not. Every number in the explanation
is checked against the planner's own computation, and explanations that do not match are not shown.

## Status

- Phase 0 (data feasibility) is done: five open datasets are downloaded for three test regions and
  aligned on a common 30 m grid. See `reports/veri_fizibilite_raporu.md`.
- On `main` (PRs #1-#52): the planner runs in two environments, synthetic 3D scenes where the ground truth
  is known and scenes built from real open data, both in one scene format (`docs/scene_format.md`).
  - Scene format: load, save, validate, `surface()` (`src/guvenli_rota/scene/core.py`).
  - Synthetic scene generator: flat and hills terrain, buildings, vehicles, observers and tasks from a seed,
    at 5, 10 and 30 m, with a minimum distance between observers and optional 10 m tower observers
    (`src/guvenli_rota/scene/synthetic.py`).
  - Antalya real-data scenes from Copernicus DEM, OSM buildings and WorldCover, in two variants, DEM only
    and DEM + buildings, with 20 seeded tasks (pedestrian/vehicle, day/night)
    (`src/guvenli_rota/scene/converter.py`, `scripts/build_real_scene.py`).
  - Line of sight and observer visibility (range, field of view, eye height, day/night) as a cost layer
    (`src/guvenli_rota/connectivity/`, `src/guvenli_rota/visibility/`).
  - A* with slope and visibility cost, routed directly on scenes (`src/guvenli_rota/routing/`).
  - End-to-end demo, fastest route vs unseen route (see [Demo](#demo)), and the first experiment with two
    building densities and ray-traced ground truth (see [Experiments](#experiments)).
  - Integration tests from scene to routes (`tests/test_integration.py`).
  - Ray-traced ground-truth visibility on a triangle mesh of the scene (`src/guvenli_rota/visibility/ground_truth.py`).
  - Optional observer removal mode, an extra feature suggested by the advisor, with its own demo
    (`src/guvenli_rota/routing/observer_removal.py`, `scripts/demo_observer_removal.py`).
- Final report: the long version is in `docs/final_report/` (`scripts/build_report.py`), the version in the
  course template in `docs/final_paper/` (`scripts/build_paper.py`).
- Senior Design II: multi-objective search (NAMOA*, NSGA-II), the Turkish justification by a language model
  and a map interface.

Tests run on every pull request (`.github/workflows/tests.yml`). On `main` there are 304 tests; 5 of them need
the Antalya scenes under `data/scenes/` and are skipped in CI, where the data is not available.

```bash
pip install -e . && pytest -q
```

## Repository layout

```
src/guvenli_rota/   Python package
scripts/            download, clip and check scripts
notebooks/          exploratory notebooks
config/             region definitions and settings
data/raw/           downloaded data per region (not in git)
data/processed/     aligned 30 m grids (not in git)
reports/            feasibility report and figures
docs/               scene format and project documents
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .               # makes src/guvenli_rota importable
cp .env.example .env             # then put your OpenCelliD token in .env
```

## Reproducing Phase 0

```bash
python scripts/download_dem.py
python scripts/download_worldcover.py
python scripts/download_osm.py          # ~650 MB Geofabrik extract
python scripts/download_ookla.py
python scripts/download_opencellid.py   # or place 286.csv.gz in data/raw/opencellid/ by hand
python scripts/extract_osm_masts.py
python scripts/check_dem.py; python scripts/check_worldcover.py; python scripts/check_osm.py
python scripts/check_ookla.py; python scripts/check_opencellid.py; python scripts/plot_quicklook.py
python scripts/build_grid.py; python scripts/check_grid.py
PYTHONPATH=src python scripts/build_buildings.py
PYTHONPATH=src python scripts/check_buildings.py
python scripts/h1_antalya.py; python scripts/check_needs.py
```

Results: `reports/veri_fizibilite_raporu.md` (feasibility report, Turkish), tables in `reports/checks/`, figures in `reports/figures/`.
The building layer is stored as `data/processed/<region>/buildings.tif`, where each cell
contains the estimated building footprint fraction from 0 to 1. Its alignment and
WorldCover/slope checks are written to `reports/checks/buildings.csv`.

## Demo

End-to-end run: scene, then observer visibility, then the fastest route (`w_vis = 0`) and the unseen route
(`w_vis = 5`), then a figure and a table. It runs on a synthetic hills scene and on the Antalya real-data scene.

```bash
PYTHONPATH=src python scripts/build_real_scene.py   # once, builds data/scenes/antalya_dem_buildings (~8 min)
python scripts/demo_unseen_route.py                 # ~35 s
```

Outputs: `reports/figures/demo_unseen_synthetic.png`, `reports/figures/demo_unseen_antalya.png` and
`reports/checks/demo_unseen.csv`.

How the task in each figure is chosen:
- **Synthetic** (seeds 0-4, 10 m, building density 0.02, 4 observers at least 1000 m apart): the task whose
  fastest route is the most visible, among tasks where the unseen route is at most 30 % longer.
- **Antalya**: of the pedestrian tasks in `tasks.json`, the one whose fastest route is the most visible.

Only pedestrian tasks are used. The planner does not use the vehicle mode yet, and the Antalya vehicle
endpoints depend on the local OSM road raster. Visibility is day-time for every task. "Fastest" means least
slope-weighted cost, not least length.

Current result (`reports/checks/demo_unseen.csv`):

| Scene | Task | Route | Length (m) | Length increase | Visible |
|---|---|---|---|---|---|
| synthetic_hills_s2_10m | T8 | fastest | 2760 | 0.0 % | 60.1 % |
| synthetic_hills_s2_10m | T8 | unseen | 2877 | 4.2 % | 10.6 % |
| antalya_dem_buildings | T6 | fastest | 8612 | 0.0 % | 60.3 % |
| antalya_dem_buildings | T6 | unseen | 11362 | 31.9 % | 0.0 % |

The Antalya observers were placed so that they watch the hand-picked tasks' fastest routes (Task 11b,
`scripts/build_real_scene.py`), so a strongly visible fastest route there is partly a choice of scenario.
T6 is one of the generated tasks, not one of the hand-picked ones.

## Experiments

First experiment (Task 8): on synthetic hills scenes, how visible are the fastest route (`w_vis = 0`) and
the unseen route (`w_vis = 5`), and how far is the planner's own estimate from a finer grid and from
ray-traced ground truth?

```bash
python scripts/exp_visibility.py --building-density 0.02 0.1 --n-observers 4 --raycast   # ~5.5 min with Embree
# other options: --n-tasks, --seeds, --w-vis, --raycast-step-m, --raycast-mesh-res
```

Setup: hills scenes (3 km x 3 km), seeds 0-4, resolutions 5, 10 and 30 m, building density 2 % and 10 %,
4 observers at least 1000 m apart (`min_spacing_m` default), 10 tasks, `w_vis = 5` for the unseen route,
day-time visibility. Obstacles, observers and tasks are the same at every resolution of a seed. Each route is
sampled every 1 m and its visible share is measured three times: on the visibility grid of the route's own
resolution (estimate), on the 5 m grid of the same seed (reference), and against ray-traced ground truth
(`src/guvenli_rota/visibility/ground_truth.py`): a triangle mesh of the 5 m terrain with every building and
vehicle as an exact prism, one 3-D ray per sample and observer. Ray tracing needs Embree (`embreex` in
`requirements.txt`); without it the run takes hours. On 20 routes, Embree and trimesh's own ray-triangle
backend gave identical results.

Outputs: `reports/checks/exp_visibility.csv` (one row per building density, seed, resolution, task and route)
and `reports/checks/exp_visibility_summary.csv` (one row per building density and resolution).

Current result (`reports/checks/exp_visibility_summary.csv`, 50 task pairs and 100 routes per row, no route
skipped). Visible shares are reference values (5 m grid).

**H5: fastest vs unseen route**

| Buildings | Resolution | Fastest route visible, median (Q1-Q3) | Unseen route visible, median (Q1-Q3) | Unseen lower / higher / equal | Wilcoxon p | Rank-biserial | Length increase, median (Q1-Q3) |
|---|---|---|---|---|---|---|---|
| 2 % | 5 m | 20.4 % (12.5-27.3) | 1.5 % (0-4.6) | 49 / 0 / 1 | 3.6e-15 | -1.00 | 4.7 % (1.1-9.6) |
| 2 % | 10 m | 20.0 % (12.6-27.4) | 4.1 % (1.0-9.6) | 47 / 0 / 3 | 1.4e-14 | -1.00 | 4.9 % (1.5-8.0) |
| 2 % | 30 m | 19.1 % (13.0-26.0) | 6.5 % (1.9-11.7) | 46 / 2 / 2 | 3.9e-13 | -0.98 | 5.7 % (1.6-13.1) |
| 10 % | 5 m | 1.3 % (0-4.5) | 0 % (0-0.4) | 36 / 0 / 14 | 2.9e-11 | -1.00 | 0.2 % (0-1.3) |
| 10 % | 10 m | 0.9 % (0-4.4) | 0.5 % (0-1.8) | 28 / 3 / 19 | 1.0e-05 | -0.91 | 0.1 % (0-0.8) |
| 10 % | 30 m | 1.2 % (0-3.9) | 0.5 % (0-2.9) | 24 / 10 / 16 | 0.013 | -0.49 | 0.9 % (0-3.6) |

**H4: grid estimate vs ray-traced ground truth** (100 routes per row; the 5 m grid reference gives a similar
picture, see the summary CSV)

| Buildings | Resolution | Spearman rho | Mean absolute error | Error (estimate - ground truth), median (Q1-Q3) | Mean error |
|---|---|---|---|---|---|
| 2 % | 5 m | 0.97 | 1.41 pp | -0.40 pp (-1.48-0.06) | -0.87 pp |
| 2 % | 10 m | 0.95 | 2.59 pp | -0.77 pp (-2.77-0.18) | -1.36 pp |
| 2 % | 30 m | 0.84 | 7.07 pp | 0.08 pp (-3.28-7.76) | +2.45 pp |
| 10 % | 5 m | 0.88 | 0.45 pp | 0 pp (-0.51-0) | -0.21 pp |
| 10 % | 10 m | 0.75 | 1.12 pp | 0 pp (-0.81-0.12) | -0.06 pp |
| 10 % | 30 m | 0.61 | 5.04 pp | 0 pp (-0.52-3.47) | +3.84 pp |

What the numbers say:
- **H5.** With 2 % buildings the fastest route spends a median 20 % of its length in view (up to 50 %), and
  the unseen route cuts this to 1.5 % at 5 m for a median 4.7 % longer route. The unseen route is less
  visible in 49 of 50 tasks at 5 m and 46 of 50 at 30 m. With 10 % buildings the scenes give little cover to
  remove: the median fastest route is visible for 1.3 % of its length and in 13-14 of 50 tasks both routes
  are fully hidden. The effect is still consistent but weaker, and at 30 m the unseen route, planned on the
  coarse grid, is more visible on the 5 m reference than the fastest route in 10 of 50 tasks.
- **H4.** In both settings the error against ground truth grows with cell size (mean absolute error 1.41,
  2.59 and 7.07 pp with 2 % buildings; 0.45, 1.12 and 5.04 pp with 10 %), and the rank agreement falls
  (Spearman rho 0.97 to 0.84 and 0.88 to 0.61). At 30 m the grid tends to overstate visibility (mean error
  +2.45 and +3.84 pp); at 5 and 10 m it slightly understates it.

Run time on one desktop: 333 s for both settings with ray tracing.

## Data sources

| Dataset | Use | Access | License |
|---|---|---|---|
| Copernicus DEM GLO-30 (2021) | elevation, slope | `s3://copernicus-dem-30m/` (public) | Copernicus DEM licence, DOI 10.5270/ESA-c5d3d65 |
| ESA WorldCover 10 m 2021 v200 | land cover | `s3://esa-worldcover/v200/2021/map/` (public) | CC BY 4.0, DOI 10.5281/zenodo.7254221 |
| OpenStreetMap | road network | Geofabrik `turkey-261001.osm.pbf` | ODbL |
| OpenCelliD (MCC 286) | cell tower locations | opencellid.org, token required | CC BY-SA 4.0 |
| Ookla Speedtest open data | measured mobile speed | `s3://ookla-open-data/parquet/performance/type=mobile/` (public) | CC BY-NC-SA 4.0 |

Raw data is not stored in this repository. Each download is logged in `data/data_manifest.csv`
(source, version, date, size, SHA256) so the inputs can be reproduced.

## Attribution

- Contains modified Copernicus DEM data © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018,
  provided under COPERNICUS by the European Union and ESA.
- © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by the
  ESA WorldCover consortium.
- © OpenStreetMap contributors.
- OpenCelliD Project, licensed under CC BY-SA 4.0. Layers derived from it are shared under the same license.
- Speedtest® by Ookla® Global Fixed and Mobile Network Performance Maps, licensed under CC BY-NC-SA 4.0.
  https://github.com/teamookla/ookla-open-data

## Team and contributions

| Member | GitHub username | Responsible for | Pull requests |
|---|---|---|---|
| Özkan Damdelen (lead) | Ozkan177 | Phase 0 data pipeline and feasibility report (`scripts/download_*.py`, `scripts/check_*.py`, `scripts/build_grid.py`, `scripts/h1_antalya.py`; committed before the PR workflow started), scene format (`src/guvenli_rota/scene/core.py`), evaluation metrics (`src/guvenli_rota/evaluation/`), end-to-end demo (`scripts/demo_unseen_route.py`), first experiment (`scripts/exp_visibility.py`), CI and project documents | #1, #4, #5, #6, #7, #8, #14, #15, #17, #18, #19, #20, #21, #22, #25, #26, #27, #28, #29, #36, #37, #38, #39, #40, #43, #44, #45, #51 |
| Muhammed İkbal Ceyhan | muhammedceyhan | Weighted A* with visibility cost and routing on scenes (`src/guvenli_rota/routing/`), synthetic scene generator (`src/guvenli_rota/scene/synthetic.py`, `scripts/make_synthetic_scenes.py`), scenario settings and integration tests (`tests/test_integration.py`) | #3, #9, #10, #16, #35, #46 |
| Feyiz Ali Bozkurt | Bozkurt-FeyizAli | OSM building layer (`scripts/build_buildings.py`, `scripts/check_buildings.py`), real-data scene converter (`src/guvenli_rota/scene/converter.py`, `scripts/build_real_scene.py`), Antalya observers and task generator, observer removal demo (`scripts/demo_observer_removal.py`) | #2, #12, #30, #31, #32, #33, #34, #41, #42, #50, #52 |
| Furkan Şenol | Nightwolf37 | Line of sight (`src/guvenli_rota/connectivity/`, `scripts/los_demo.py`), observer visibility and ray-traced ground truth (`src/guvenli_rota/visibility/`), observer removal mode (`src/guvenli_rota/routing/observer_removal.py`) | #11, #13, #23, #24, #47, #48, #49 |

## AI use

This repository was set up with assistance from Claude Code.
