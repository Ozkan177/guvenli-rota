<!-- Part B: record of this semester. Sources: README (Demo, Experiments, Team and contributions), docs/final_report/
04_requirements.md (status), 10_senior_design_2.md (plan), 11_ai_use.md, GitHub pull requests and
`git shortlog -sn --no-merges origin/main` (16.12.2026). Target length: 2-3 pages. -->

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Part B — Progress and Project Management

## B.1 What Was Built This Semester

The prototype is a Python library with command-line scripts; there is no graphical interface yet. Given a
scene, it computes what the observers can see and plans two routes for each task: the fastest route and a
route that stays out of sight. It then measures how much of each route is in view, on the grid and against
ray-traced ground truth, and writes a table and a figure.

The demonstration scenario runs `scripts/demo_unseen_route.py`, which takes about 35 s on one desktop.
A viewer sees the following, step by step:

1. A synthetic hills scene is generated from its seed: terrain, buildings, vehicles, four observers and ten
   tasks.
2. The observers' views are computed and summed into the visibility layer, drawn in red in Fig. 3.
3. For the task whose fastest route is the most visible, the fastest route (orange) and the unseen route
   (blue) are planned. The table shows 2,760 m and 60.1 % in view against 2,877 m and 10.6 % in view.
4. The same script, without changes, runs on the Antalya scene built from real data (Fig. 4). There the
   unseen route is fully hidden but 31.9 % longer, and each route is planned in under 0.3 s.
5. If time allows, the results of the experiment (Table I) and the optional observer removal mode are shown,
   along with the green test run on GitHub Actions.

The figures produced by this run are Fig. 3 and Fig. 4 in Part A. If the live run is too slow on the
presentation laptop, the saved figures and the table are shown instead.

## B.2 Capability Status

| Capability | Status | Note / known issue |
|--------------|--------|------------------|
| Common scene format (load, save, validate) | Implemented | Format version 0.1, unchanged since 19.11.2026. |
| Synthetic scene generator | Implemented | Flat and hills terrain, 5/10/30 m, observer spacing, tower observers. No trees. |
| Real-data scene (Antalya) | Implemented | Two variants. 98 % of building heights are a 6 m default. Saklıkent and Konya have data but no scene yet. |
| Observer visibility layer | Implemented | Range, field of view, heading, eye height, day and night. Overstates visibility at 30 m. |
| Ray-traced ground truth | Implemented | Needs the optional Embree backend to run in minutes. Synthetic scenes only. |
| Weighted A\* with slope and visibility cost | Implemented | w_vis = 5 chosen by hand. One route per run. |
| Demo and first experiment (H4, H5) | Implemented | Day-time visibility only. |
| Optional observer removal | Implemented (extra) | At most one observer; one scene in the demo. |
| Vehicle mode | Partially implemented | Tasks carry a mode, but the router plans every task as a pedestrian route. |
| Connectivity cost | Partially implemented | Line of sight to cell sites and the H1 pre-test only; no cost layer. |
| Multi-objective search (NAMOA\*, NSGA-II) | Not started | Senior Design II, WP1. |
| Evidence record and "why not" questions | Not started | Senior Design II, WP3. |
| Turkish justification with a verifier | Not started | Senior Design II, WP4. |
| Map interface | Not started | Senior Design II, WP5. |

## B.3 Repository and How to Run It

The repository is https://github.com/Ozkan177/guvenli-rota. The `main` branch holds the working code. Every
change is made on a `feature/<topic>` branch and merged into `main` through a pull request, and GitHub
Actions runs the test suite on every pull request. Large data is not stored in the repository; synthetic
scenes are rebuilt from their seed, and real data is downloaded by scripts.

To run the prototype on a clean machine with Python 3.10 or later:

1. Clone the repository and create a virtual environment: `python -m venv .venv`, then activate it.
2. Install the dependencies with `pip install -r requirements.txt`, then the package itself with
   `pip install -e .` from the repository folder.
3. Run the tests: `pytest -q`. The tests that need the Antalya scene are skipped until it is built.
4. Run the experiment on synthetic scenes, which needs no downloaded data:
   `python scripts/exp_visibility.py --building-density 0.02 0.1 --n-observers 4 --raycast`
   (about 5.5 minutes with Embree).
5. For the full demo, download the data and build the Antalya scene once, following the README ("Reproducing
   Phase 0"), then run `PYTHONPATH=src python scripts/build_real_scene.py` and
   `python scripts/demo_unseen_route.py`. The OpenCelliD download needs a free token in a `.env` file.

The README lists every script with its inputs and outputs.

## B.4 Individual Contributions

The pull request numbers and commit counts below are from the repository on 16.12.2026 (commits on `main`
without merge commits).

| Member | Work carried out | Evidence (commits, documents, tests) |
|-------|----------------|----------------|
| Özkan Damdelen (team lead) | Phase 0 data pipeline and feasibility report; scene format; evaluation metrics; end-to-end demo; first experiment with the ray-traced reference; CI; project plans and status notes; report sections 1, 2, 4, 5.0, 5.1, 8, 10, 11, 12, the report assembly and this report. | 100 commits; PRs #1, #4-#8, #14, #15, #17-#22, #25-#29, #36-#40, #43-#45; `scene/core.py`, `evaluation/metrics.py`, `scripts/demo_unseen_route.py`, `scripts/exp_visibility.py`; `tests/test_scene.py`, `test_metrics.py`, `test_exp_visibility.py`. |
| Muhammed İkbal Ceyhan | Weighted A\* with slope and visibility cost; routing on scenes; synthetic scene generator; scenario settings (observer spacing, tower observers); integration tests; report sections 3.1, 5.3, 7.1-7.2. | 19 commits; PRs #3, #9, #10, #16, #35, #46; `routing/astar.py`, `routing/scene_route.py`, `scene/synthetic.py`; `tests/test_astar*.py`, `test_synthetic.py`, `test_integration.py`. |
| Furkan Şenol | Line of sight; observer visibility layer; ray-traced ground truth; observer removal mode; review of the experiment; check of the grid's understatement at 5 and 10 m; report sections 3.2, 5.2, 8.6, 9.2. | 22 commits; PRs #11, #13, #23, #24, #47-#49; `connectivity/line_of_sight.py`, `visibility/observer.py`, `visibility/ground_truth.py`, `routing/observer_removal.py`, `scripts/check_h4_understatement.py`; their tests. |
| Feyiz Ali Bozkurt | OSM building layer; real-data scene converter; Antalya observers and tasks; observer removal demo; report sections 5.4, 6, 7.3, 9. | 27 commits; PRs #2, #12, #30-#34, #41, #42; `scene/converter.py`, `scripts/build_real_scene.py`, `scripts/demo_observer_removal.py`; `tests/test_real_scene.py`, `test_demo_observer_removal.py`. |

<!-- TBD before submission: update the commit counts and PR lists after the last merge (Feyiz's PR #50 and this
report's PR #51; İkbal's and Furkan's counts are from main on 23.12.2026, without merge commits). Özkan's Phase 0 work was committed before the pull request workflow started. -->

## B.5 Plan for Senior Design Project II

| WP | Remaining work | Responsible | Target period |
|--|---------------|-------|----|
| WP1 | Multi-objective search: NAMOA\* and NSGA-II on travel, visibility and connectivity, compared with a sweep of weighted A\* (run time, memory, hypervolume). | Özkan Damdelen, Muhammed İkbal Ceyhan | Weeks 2-6 |
| WP2 | Connectivity cost from line of sight to cell sites, checked against Ookla tiles where they exist. | Feyiz Ali Bozkurt, Furkan Şenol | Weeks 2-6 |
| WP3 | Evidence record (JSON) and "why not through X?" questions by forced re-solving. | Özkan Damdelen, Feyiz Ali Bozkurt | Weeks 5-9 |
| WP4 | Turkish justification by a local language model, with a rule-based verifier and a template fallback. | Muhammed İkbal Ceyhan, Furkan Şenol | Weeks 8-12 |
| WP5 | Map interface (Leaflet with a Python backend): start, goal, observers, weights, routes with justification. | Furkan Şenol, Özkan Damdelen | Weeks 9-13 |
| WP6 | Integration, vehicle mode, experiments on synthetic and real scenes, conference paper and demo. | All members | Weeks 13-15 |

Weeks 1-2 are for agreeing the scope with the supervisor. The two open questions from the fifth meeting are
whether sparse buildings or tower observers give the more realistic scenario, and whether a ready-made 3D game
map should complement our own ray-traced ground truth.

## B.6 Use of AI Tools

Every member used Claude Code (Anthropic), an AI coding assistant, to write and test code, run the tests and
scripts, and draft documents, including this report. The team decided the research questions, the data
sources, the scope and the scene format, and each member committed their own work under their own GitHub
account after running the tests. Every number in this report comes from a script output in the repository.
The prompts are kept in the repository, and the full statement, with an example of an error of the tool that
was caught, is in the README and in `docs/final_report/11_ai_use.md`.
