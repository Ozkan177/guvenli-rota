# Güvenli Rota: Safe Route Planning for Mission-Critical Systems

CSE 491 Senior Design, Group 7, Akdeniz University, Department of Computer Engineering.
Advisor: Asst. Prof. Dr. Taner Danışman.
Team: Özkan Damdelen (lead), Muhammed İkbal Ceyhan, Feyiz Ali Bozkurt, Furkan Şenol.

The system proposes several routes for a field team or vehicle. Each route has three costs: travel time,
risk, and quality of the communication link. Because these objectives conflict, the planner returns a
Pareto set of non-dominated routes instead of a single best one. When the user picks a route, a language
model explains in Turkish why it was chosen and why the others were not. Every number in the explanation
is checked against the planner's own computation, and explanations that do not match are not shown.

## Status

- Phase 0 (data feasibility) is done: five open datasets are downloaded for three test regions and
  aligned on a common 30 m grid. See `reports/veri_fizibilite_raporu.md`.
- On `main` (PRs #1-#24): the planner runs in two environments, synthetic 3D scenes where the ground truth
  is known and scenes built from real open data, both in one scene format (`docs/scene_format.md`).
  - Scene format: load, save, validate, `surface()` (`src/guvenli_rota/scene/core.py`).
  - Synthetic scene generator: flat and hills terrain, buildings, vehicles, observers and tasks from a seed,
    at 5, 10 and 30 m (`src/guvenli_rota/scene/synthetic.py`).
  - Antalya real-data scenes from Copernicus DEM, OSM buildings and WorldCover, in two variants, DEM only
    and DEM + buildings (`src/guvenli_rota/scene/converter.py`, `scripts/build_real_scene.py`).
  - Line of sight and observer visibility (range, field of view, eye height, day/night) as a cost layer
    (`src/guvenli_rota/connectivity/`, `src/guvenli_rota/visibility/`).
  - A* with slope and visibility cost, routed directly on scenes (`src/guvenli_rota/routing/`).
  - End-to-end demo, fastest route vs unseen route (see [Demo](#demo)), and the first experiment, first run
    (see [Experiments](#experiments)).
  - Ray-traced ground-truth visibility on a triangle mesh of the scene (`src/guvenli_rota/visibility/ground_truth.py`).
  - Optional observer removal mode, an extra feature suggested by the advisor (`src/guvenli_rota/routing/observer_removal.py`).
- In progress (December 2026): scenario settings and integration tests, new observer positions in the Antalya
  scene, a rerun of the experiment with building densities 0.02 and 0.10, and a demo of the observer removal
  mode.
- Senior Design II: multi-objective search (NAMOA*, NSGA-II), the Turkish justification by a language model
  and a map interface.

Tests run on every pull request (`.github/workflows/tests.yml`). On `main` there are 231 tests; 4 of them need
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
- **Synthetic** (seeds 0-4, 10 m, building density 0.02, 4 observers): the task whose fastest route is the
  most visible, among tasks where the unseen route is at most 30 % longer.
- **Antalya**: of the 5 tasks in `tasks.json`, the one whose fastest route is the most visible.

Visibility is day-time for every task. "Fastest" means least slope-weighted cost, not least length.

Current result (`reports/checks/demo_unseen.csv`):

| Scene | Task | Route | Length (m) | Length increase | Visible |
|---|---|---|---|---|---|
| synthetic_hills_s4_10m | T3 | fastest | 2503 | 0.0 % | 83.0 % |
| synthetic_hills_s4_10m | T3 | unseen | 2943 | 17.6 % | 9.8 % |
| antalya_dem_buildings | T2 | fastest | 9987 | 0.0 % | 3.1 % |
| antalya_dem_buildings | T2 | unseen | 9915 | -0.7 % | 0.0 % |

In the Antalya scene the three observers see only 3.2 % of the cells, so no task has a strongly visible
fastest route. The cause is the terrain, not the visibility code: on a flat surface the tower observer G1
sees its whole 3 km range (28 % of the scene), but on the scene terrain, even without buildings, it sees
2.9 %. The plateau top around G1 hides the city below.

## Experiments

First experiment (Task 8): on synthetic hills scenes, how visible are the fastest route (`w_vis = 0`) and
the unseen route (`w_vis = 5`), and how far is the planner's own estimate from a finer grid and from
ray-traced ground truth?

```bash
python scripts/exp_visibility.py --raycast   # ~2.5 min with Embree; --n-tasks, --seeds, --building-density,
                                             # --n-observers, --w-vis, --raycast-step-m, --raycast-mesh-res
```

Setup: seeds 0-4, resolutions 5, 10 and 30 m, `make_scene` defaults (3 km x 3 km, building density 0.10,
3 observers, 10 tasks), day-time visibility. Obstacles, observers and tasks are the same at every resolution
of a seed. Each route is sampled every 1 m and its visible share is measured twice: on the visibility grid of
the route's own resolution (estimate) and on the 5 m grid of the same seed (reference). With `--raycast` it
is also measured against ray-traced ground truth (`src/guvenli_rota/visibility/ground_truth.py`): a triangle
mesh of the 5 m terrain with every building and vehicle as an exact prism, one 3-D ray per sample and observer.
Ray tracing needs Embree (`embreex` in `requirements.txt`); without it the run takes hours. On 20 routes,
Embree and trimesh's own ray-triangle backend gave identical results.

Outputs: `reports/checks/exp_visibility.csv` (one row per seed, resolution, task and route) and
`reports/checks/exp_visibility_summary.csv` (one row per building density and resolution). Several building
densities can be run in one call (`--building-density 0.02 0.1`); both tables have a `building_density` column.

Current result (`reports/checks/exp_visibility_summary.csv`, 50 task pairs per resolution, no route skipped):

| Resolution | Fastest route visible, median (Q1-Q3) | Unseen route visible, median (Q1-Q3) | Unseen lower / higher / equal | Wilcoxon p | Rank-biserial | Length increase, median (Q1-Q3) |
|---|---|---|---|---|---|---|
| 5 m | 0.19 % (0-2.54) | 0 % (0-0) | 26 / 0 / 24 | 2.98e-08 | -1.00 | 0 % (0-0.18) |
| 10 m | 0.22 % (0-2.31) | 0 % (0-1.34) | 22 / 3 / 25 | 0.00014 | -0.81 | 0 % (0-0.53) |
| 30 m | 0.18 % (0-2.65) | 0 % (0-0.66) | 19 / 5 / 26 | 0.0138 | -0.57 | 0.11 % (0-3.71) |

| Resolution | Spearman rho, estimate vs reference | Mean absolute error | Error (estimate - reference), median (Q1-Q3) |
|---|---|---|---|
| 5 m | 1 (same grid by definition) | 0 pp | 0 pp (0-0) |
| 10 m | 0.84 | 0.78 pp | 0 pp (-0.19-0) |
| 30 m | 0.73 | 4.33 pp | 0 pp (0-3.38) |

The same comparison against ray-traced ground truth (100 routes per resolution):

| Resolution | Spearman rho, estimate vs ground truth | Mean absolute error | Error (estimate - ground truth), median (Q1-Q3) | Mean error |
|---|---|---|---|---|
| 5 m | 0.82 | 0.31 pp | 0 pp (-0.31-0) | -0.15 pp |
| 10 m | 0.79 | 0.89 pp | 0 pp (-0.19-0) | +0.07 pp |
| 30 m | 0.69 | 4.38 pp | 0 pp (0-3.69) | +4.09 pp |

Visible shares are reference values (5 m grid). With the default 10 % building cover the routes are hardly
visible: the median fastest route spends about 0.2 % of its length in view, the most visible one 13 %, and
in 23-24 of the 50 tasks both routes are fully hidden. Of the tasks whose fastest route is visible at all,
the unseen route is less visible in 26 of 26 at 5 m, 22 of 27 at 10 m and 19 of 26 at 30 m. At 10 and 30 m
the unseen route is planned on the coarse grid, and in 3 and 5 tasks it is more visible on the 5 m reference
than the fastest route. The effect is consistent but small in absolute terms, because there is little
visibility to remove in these scenes. The 30 m estimate is further from the 5 m reference than the 10 m one
(mean absolute error 4.33 vs 0.78 percentage points). Against ray-traced ground truth the error also grows
with cell size (mean absolute error 0.31, 0.89 and 4.38 pp at 5, 10 and 30 m), which is what H4 predicts.
At 30 m the grid overstates visibility: its estimate is above ground truth for 43 of 100 routes and below for
15. The 5 m grid stays close to ground truth (0.31 pp), so the 5 m reference used above is a reasonable
stand-in. These are first-run numbers with little visibility in the scenes; the final results come from the
rerun after Task 11. Run time on one desktop: 150 s with ray tracing (137 s without).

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
| Özkan Damdelen (lead) | Ozkan177 | Phase 0 data pipeline and feasibility report (`scripts/download_*.py`, `scripts/check_*.py`, `scripts/build_grid.py`, `scripts/h1_antalya.py`; committed before the PR workflow started), scene format (`src/guvenli_rota/scene/core.py`), evaluation metrics (`src/guvenli_rota/evaluation/`), end-to-end demo (`scripts/demo_unseen_route.py`), first experiment (`scripts/exp_visibility.py`), CI and project documents | #1, #4, #5, #6, #7, #8, #14, #15, #17, #18, #19, #20, #21, #22 |
| Muhammed İkbal Ceyhan | muhammedceyhan | Weighted A* with visibility cost and routing on scenes (`src/guvenli_rota/routing/`), synthetic scene generator (`src/guvenli_rota/scene/synthetic.py`, `scripts/make_synthetic_scenes.py`) | #3, #9, #10, #16 |
| Feyiz Ali Bozkurt | Bozkurt-FeyizAli | OSM building layer (`scripts/build_buildings.py`, `scripts/check_buildings.py`), real-data scene converter (`src/guvenli_rota/scene/converter.py`, `scripts/build_real_scene.py`) | #2, #12 |
| Furkan Şenol | Nightwolf37 | Line of sight (`src/guvenli_rota/connectivity/`, `scripts/los_demo.py`), observer visibility and ray-traced ground truth (`src/guvenli_rota/visibility/`), observer removal mode (`src/guvenli_rota/routing/observer_removal.py`) | #11, #13, #23, #24 |

## AI use

This repository was set up with assistance from Claude Code.
