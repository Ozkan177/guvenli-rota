# 1. Abstract

<!-- Owner: Özkan Damdelen. Written after sections 2-8; update it if their numbers change.
Sources: section 2 (problem and hypotheses), sections 5.1 and 5.4, section 8 (all numbers):
reports/checks/exp_visibility_summary.csv (H5 2 % / 5 m row: median 20.385 -> 1.5 %, length +4.665 %,
49 of 50, Wilcoxon p 3.55e-15; h4gt_mean_abs_diff_pp 5 m 1.41 / 0.448, 30 m 7.071 / 5.04),
reports/checks/demo_unseen.csv (Antalya: visibility 0.299 s, routes 0.116 and 0.23 s), reports/checks/h1.csv.
About 330 words without the keywords. -->

A field team or vehicle moving from A to B may need a route that observers cannot see. This project builds a
planner for such routes and measures how far its visibility estimate can be trusted.

**Two environments, one scene format.** The planner works in two kinds of scene:
- synthetic 3D scenes with terrain, buildings, vehicles and observers, where the true answer is known;
- real-data scenes for Antalya, built from the Copernicus elevation model, OpenStreetMap buildings and ESA
  WorldCover.

Both use one scene format, so the same code runs on both without changes.

**Method.** The view of each observer (range, field of view, eye height, day or night) becomes a visibility cost
layer on the grid. Weighted A* then balances slope-weighted travel cost against this layer: the fastest route
ignores it, and the unseen route avoids it. Ray tracing on a triangle mesh, with every building as an exact
prism, gives the ground truth. An optional mode, suggested by our advisor, lets the route remove an observer it
reaches.

**Results.** We tested 50 tasks on synthetic hill scenes:
- **H5.** With 2 % building cover, the unseen route cut the share of the route in view from a median 20 % to
  1.5 %, for a median 4.7 % longer path. It was less visible in 49 of 50 tasks (Wilcoxon p < 1e-14). With
  10 % building cover the routes were already mostly hidden, and the gain was small but consistent.
- **H4.** Against ground truth, the grid's mean absolute error grew from 0.4-1.4 percentage points at 5 m to 5-7 at
  30 m. At that resolution small buildings disappear from the grid, so it overstates visibility.

On the 10 km x 10 km Antalya scene, the visibility layer and each route took under 0.3 s. A Phase 0 pre-test
found only a weak link between cell-site density and measured mobile speed (H1).

The multi-objective search, the connectivity cost and the Turkish justification by a language model are
planned for Senior Design II.

**Keywords:** route planning, visibility analysis, viewshed, A* search, ray tracing, synthetic scenes, digital
twin
