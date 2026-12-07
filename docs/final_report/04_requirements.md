# 4. Requirements

<!-- Owner: Özkan Damdelen. Sources: CSE 491 proposal section 5 (local docx, not in git), CLAUDE.md
(meeting 3-5 notes), docs/scene_format.md, reports/veri_fizibilite_raporu.md section 7,
reports/checks/demo_unseen.csv, .github/workflows/tests.yml. Status as of 07.12.2026 (main after PR #26). -->

The proposal listed six functional and three non-functional requirements. The change of focus after the fourth
meeting (section 2.2) changed some of them, and meetings 3 and 4 added new ones. This section lists all of them
with their status at the end of Senior Design I:

- **Done:** works on `main` and is covered by tests.
- **Partly done:** part of it works and the rest is listed.
- **Changed:** replaced by a different requirement after the change of focus.
- **Moved:** planned for Senior Design II.

## 4.1 Functional requirements from the proposal

| ID | Requirement (proposal) | Status | Where / note |
|---|---|---|---|
| FR-1 | The user picks start and goal points on a map and sets weights for time, risk and connectivity. | Partly done, map moved | Start and goal come from `tasks.json` in the scene. One weight, `w_vis`, trades slope-weighted cost against visibility. The map interface and the connectivity weight are planned for Senior Design II. |
| FR-2 | The system computes a route with weighted A* and shows the Pareto set from NAMOA* or NSGA-II. | Partly done | Weighted A* with slope and visibility cost works on every scene (`routing/astar.py`, `routing/scene_route.py`). NAMOA* and NSGA-II are moved to Senior Design II. |
| FR-3 | The system produces a JSON evidence record of the chosen route and at least two alternatives. | Moved | Depends on the multi-objective search. |
| FR-4 | The system writes a Turkish justification, verifies each claim, retries up to three times, then falls back to a template. | Moved | Senior Design II. |
| FR-5 | The system answers "why not through X?" by forcing the route through X and re-solving. | Moved | Senior Design II. |
| FR-6 | The user can mark observation points that feed the visibility term of the risk layer. | Done, extended | Observers are part of every scene (`observers.json`), each with its own position, eye height, day and night range, field of view and heading. Their combined view is the visibility cost layer used by A* (`visibility/observer.py`). |

## 4.2 Non-functional requirements from the proposal

| ID | Requirement (proposal) | Status | Evidence |
|---|---|---|---|
| NFR-1 | A weighted A* query on a 10 x 10 km area returns in at most 10 s. | Met for A* | On the Antalya scene (334 x 334 cells at 30 m, about 10 x 10 km) one route took 0.17 s (fastest) and 0.29 s (unseen), after 0.27 s for the visibility layer, on one desktop. <!-- reports/checks/demo_unseen.csv, rows antalya_dem_buildings T2: astar_s 0.165 and 0.286, visibility_s 0.273 --> This is the planner alone; there is no interface yet. |
| NFR-2 | The language model runs locally on an 8 GB GPU in 4-bit form. | Moved | No language model in Senior Design I. |
| NFR-3 | All data sources are open and cited under their licences. | Done | Five open datasets with licences and attribution in the README ("Data sources", "Attribution"). Every download is logged with its SHA256 in `data/data_manifest.csv`. |

## 4.3 Requirements added during the semester

| ID | Requirement | From | Status | Where / note |
|---|---|---|---|---|
| R-1 | Constraints are not fixed; they can be set per mission. | Meeting 3 | Partly done | `w_vis` and the slope limit (`max_slope_deg`, default 30°) are arguments of every planning call, and observers and tasks are set per scene. There is no user interface for them yet. |
| R-2 | Separate pedestrian and vehicle modes; vehicles need roads or passable terrain and a lower slope limit. | Meeting 3 | Partly done | Every task carries a `mode` (`pedestrian` or `vehicle`), and Phase 0 showed that OSM road types and WorldCover classes can separate the two networks (feasibility report, section 7). The planner does not yet use `mode`: all routes in this report use the same slope cost and slope limit. |
| R-3 | Day and night, with different visibility. | Meeting 3 | Done | Each observer has a day and a night range, and `plan_task` uses the time of the task. The experiments in section 8 use day-time visibility only. |
| R-4 | Balance between staying safe and keeping the communication link. | Meeting 3 | Moved | Needs the connectivity cost and the multi-objective search (Senior Design II). Phase 0 found that in rural areas "no coverage" and "no data" cannot be told apart with open data (feasibility report, section 7). |
| R-5 | A controllable 3D scene with buildings, vehicles and observers, where the unseen route is found by line of sight. | Meeting 4 | Done | Synthetic scene generator (`scene/synthetic.py`), line of sight and observer visibility (`connectivity/`, `visibility/`). |
| R-6 | A converter that writes real elevation and map data in the same format. | Meeting 4 | Done | `scene/converter.py`, `scripts/build_real_scene.py` (Antalya, two variants). |
| R-7 | One scene format for synthetic and real scenes, used by the same planner code. | Meeting 4 | Done | `docs/scene_format.md`, `scene/core.py` (section 5.1). The demo runs the same code on both (`scripts/demo_unseen_route.py`). |
| R-8 | Ground truth for visibility in synthetic scenes. | Meeting 4 | Done | Ray tracing on a triangle mesh with the obstacles as exact prisms (`visibility/ground_truth.py`), used as the H4 reference in the experiment. |
| R-9 | Optional mode in which an observer reached by the route can be removed. | Meeting 5 | Core done, extra feature | `routing/observer_removal.py`. Off by default; the main pipeline does not use it (section 5.4). |

## 4.4 Reproducibility and quality

| Requirement | Status | How it is checked |
|---|---|---|
| Every input can be rebuilt from scripts. | Done | Download and check scripts for every dataset, `data/data_manifest.csv` with SHA256, and a pixel-level check of the elevation and land-cover rasters (`scripts/check_data_pixels.py`). |
| Synthetic scenes are reproducible. | Done | Scenes are regenerated from a seed and are not stored in git. The same seed gives the same scene (tests in `tests/test_synthetic.py`). |
| Tests run on every pull request. | Done | GitHub Actions runs `pytest` on every pull request and on `main` (`.github/workflows/tests.yml`). On `main` there are 235 tests; 4 need the Antalya scenes and are skipped in CI. <!-- local pytest -q on main after PR #26: 235 passed; CI: 231 passed, 4 skipped --> |
