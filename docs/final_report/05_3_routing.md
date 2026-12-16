## 5.3 Routing

<!-- Owner: Muhammed İkbal Ceyhan. Sources: src/guvenli_rota/routing/astar.py (module docstring, constants,
astar(), AStarResult), src/guvenli_rota/routing/scene_route.py, tests/test_astar.py,
tests/test_astar_visibility.py, tests/test_scene_route.py, tests/test_integration.py, scripts/demo_unseen_route.py
(W_UNSEEN), scripts/exp_visibility.py (W_VIS), docs/gorev_sirasi_ve_promptlar.md (Task 7 prompt),
docs/final_report/04_requirements.md (R-2). Checked against main on 16.12.2026. -->

The router finds a route between two cells of the scene grid. It uses weighted A* (Hart et al., 1968). The
cost of a route combines its length, the slope it crosses and, optionally, how many observers see it. The
architecture around it is in section 5.0. This section covers the search itself (`routing/astar.py`) and the
glue to the scene format (`routing/scene_route.py`).

### Grid and moves

The search runs directly on the scene arrays, without building a graph. Each cell is a node.

- **8 neighbours.** A move goes to one of the 8 neighbouring cells. An orthogonal move is one cell long and a
  diagonal move is √2 cells long.
- **No corner cutting.** A diagonal move is allowed only when both orthogonal cells it passes between are
  passable. A route therefore cannot squeeze diagonally between two building cells.
- **Impassable cells.** A cell cannot be entered when:
  - its slope is above the slope limit, by default `DEFAULT_MAX_SLOPE_DEG = 30`;
  - its slope is not a finite number (nodata);
  - it is marked in the `blocked` mask (buildings and vehicles, see below).
- **Invalid input.** A start or goal outside the grid or on an impassable cell raises an error. When the goal
  cannot be reached, the result is an empty path with infinite cost.

<!-- astar.py: _MOVES, passable_mask(), "no corner cutting" check in astar(), ValueError checks.
tests/test_astar.py: test_no_corner_cutting_between_impassable_cells, test_nodata_is_impassable,
test_slope_threshold_is_configurable, test_invalid_start_or_goal, test_no_route.
tests/test_astar_visibility.py: test_blocked_cells_are_never_entered, test_blocked_start_or_goal_raises. -->

### Cost model

Every passable cell gets a cost multiplier:

```
multiplier(cell) = 1 + slope_deg(cell) / SLOPE_SCALE_DEG + w_vis * visibility(cell)
edge_cost(a, b)  = distance(a, b) * (multiplier(a) + multiplier(b)) / 2
```

`distance` is the cell size for an orthogonal move and the cell size times √2 for a diagonal move. The
cost of a route is the sum of its edge costs.

- **Slope.** `SLOPE_SCALE_DEG = 10`, so a 10° slope doubles the cost of a metre. Flat ground has
  multiplier 1, and a 30° slope, the default limit, has multiplier 4.
- **Visibility.** `visibility(cell)` is the visibility layer of section 5.2. It gives the number of observers
  that see the cell, or their weighted sum. It is 0 on hidden cells. `w_vis` sets how much one metre in sight
  of one observer costs, compared with one metre of flat ground.
- **Averaging over the edge.** An edge takes the mean multiplier of its two cells. This makes the cost the
  same in both directions.

The cost is linear in `w_vis`. Two consequences follow, and both are tested:

- With `w_vis = 0`, or without a visibility layer, the router gives the same path, cost and number of
  expanded cells as the slope-only router, bit for bit.
- A larger `w_vis` never gives a route with a larger total visibility cost. The planner gives up length to
  stay out of sight, never the other way round.

<!-- astar.py: SLOPE_SCALE_DEG = 10.0, slope_multiplier(), mult = ... + w_vis * vis, new_g = ... in astar().
tests/test_astar.py::test_multiplier_values (0 -> 1.0, 10 -> 2.0, 30 -> 4.0).
tests/test_astar_visibility.py: test_w_vis_zero_and_no_blocked_is_slope_only,
test_route_visibility_does_not_increase_with_w_vis, test_visible_cells_do_not_increase_with_w_vis.
visibility/observer.py::visibility_cost (weighted sum of observer viewsheds). -->

### Heuristic

The heuristic is the Euclidean distance to the goal times the smallest multiplier among passable cells. It
never overestimates the remaining cost (it is admissible), with or without the visibility term:

- every multiplier is at least 1, because slope, visibility and `w_vis` are all non-negative;
- every edge therefore costs at least its length times the smallest multiplier;
- no grid path is shorter than the straight line to the goal.

The heuristic is also consistent, so each cell is expanded at most once. On flat ground with no
visibility term it is the straight-line distance itself. On scenes where every passable cell is sloped or seen,
the smallest multiplier is above 1 and the heuristic is tighter.

Two kinds of tests check this. Hand-solved small grids fix the path and the cost. Random grids are compared
with NetworkX's A* on an independent graph built with the same cost model: 25 grids with slope only, and 20
grids with visibility and blocked cells. In every case the cost matches NetworkX, and the heuristic at the
start is not above the found cost.

<!-- astar.py module docstring ("Heuristic: ..."), h() in astar(); tests/test_astar.py::test_matches_networkx_astar
(parametrize seed range(25)); tests/test_astar_visibility.py::test_matches_networkx_with_visibility_and_blocked
(parametrize seed range(20)). -->

### Fastest route and unseen route

The demo and the experiment plan every task twice:

- **Fastest route, `w_vis = 0`.** The route with the lowest slope-weighted cost. It is not always the route
  with the fewest metres, because a longer flat route can cost less than a shorter steep one.
- **Unseen route, `w_vis = 5`.** One metre seen by one observer costs as much as 5 extra metres of flat
  ground.

The value 5 was chosen by hand. The prompt for the demo (Task 7) suggested trying several values, such as
0.5, 2 and 5. The demo uses 5, and the experiment script uses the same default so that the two agree. No
search over `w_vis` was run, and the repository gives no further reason for this value. Other values can be
set with `--w-vis` in `scripts/exp_visibility.py`.

<!-- scripts/demo_unseen_route.py: W_UNSEEN = 5.0; scripts/exp_visibility.py: W_VIS = 5.0, --w-vis;
docs/gorev_sirasi_ve_promptlar.md, Task 7 prompt ("w_vis birkaç değer, örneğin 0,5 / 2 / 5");
docs/proje_durumu.md (Task 8 prompt: "demoyla aynı olsun diye w_vis = 5"). -->

### Result

`astar()` returns an `AStarResult`:

| Field | What it holds |
|---|---|
| `path` | Cells `(row, col)` from start to goal. Empty if there is no route. |
| `cost` | Total edge cost, in metres times multiplier. Infinite if there is no route. |
| `visibility_cost` | Sum over the route's edges of edge length times the mean visibility of its two cells, in metres times observers. It is not scaled by `w_vis`, so routes planned with different weights can be compared. |
| `visible_cells` | Number of route cells with visibility above 0. |
| `expanded` | Number of cells taken off the open list and expanded. It measures the search effort. |

`visibility_cost` and `visible_cells` are computed on the router's own grid. The visible share reported in
section 8 is a separate measure. There, the route is resampled every 1 m and checked against the grid or
against ray-traced ground truth (`evaluation/metrics.py`).

<!-- astar.py: AStarResult, _route_visibility(); tests/test_astar_visibility.py::test_visibility_fields_on_a_hand_solved_route;
section 8.1 for the visible share. -->

### Routing on a scene

`routing/scene_route.py` connects the scene format (section 5.1), the visibility module (section 5.2) and A*.
For a scene it prepares three layers:

- **Slope** from the ground terrain (`scene.terrain`), not from the surface, with central differences. A 10 m
  building wall therefore does not appear as a cliff.
- **Blocked cells** from `scene.obstacle_mask()`. Buildings and vehicles are never entered.
- **Visibility** from `scene_visibility()`. It sums the observers' views on the surface (terrain plus
  obstacles) for a target 1.7 m above the ground, and it is 0 on obstacle cells.

The visibility layer is the slow part, and it does not depend on `w_vis`. It is computed once per scene and
time of day, and the same layer is passed to every route of that scene. `plan_route()` takes world
coordinates, and `plan_task()` takes one entry of `tasks.json`. If no layer is passed, they compute it
themselves, also for `w_vis = 0`. Every result therefore reports how visible its route is.

Synthetic and real-data scenes go through the same functions. Nothing in `scene_route.py` checks where a scene
came from. The experiment (`scripts/exp_visibility.py`) and the integration tests use `plan_task()`. The demo
calls `astar()` with the same three layers. This is the routing part of RQ3 (section 8.3).

One difference comes from the data, not from the code. For `antalya_dem`, the terrain is a surface model
(`terrain_is_surface = true`), so the slope still contains building edges.

<!-- scene_route.py: terrain_slope_deg(), scene_visibility(), plan_route(), plan_task(), module docstring
(antalya_dem slope note); DEFAULT_TARGET_HEIGHT_M = 1.7.
tests/test_scene_route.py: test_terrain_slope_ignores_buildings, test_scene_visibility_on_the_wall_scene,
test_fastest_route_is_seen_and_hidden_route_goes_behind_the_wall, test_visibility_is_computed_when_not_given,
test_w_vis_zero_is_plain_astar_on_terrain_slope_with_obstacles_blocked.
scripts/demo_unseen_route.py: scene_layers(), plan() call astar() directly. -->

### Parameters

| Parameter | Value | Where in the code |
|---|---|---|
| Moves | 8 neighbours, no corner cutting | `routing/astar.py`, `_MOVES` and the corner check in `astar()` |
| Slope limit | 30° | `routing/astar.py`, `DEFAULT_MAX_SLOPE_DEG` (argument `max_slope_deg`) |
| Slope scale | 10° (multiplier 2 at 10°, 4 at 30°) | `routing/astar.py`, `SLOPE_SCALE_DEG` |
| Visibility weight, fastest route | 0 | `astar(w_vis=0.0)` default; `plan_task(w_vis=0.0)` |
| Visibility weight, unseen route | 5 (chosen by hand) | `scripts/demo_unseen_route.py`, `W_UNSEEN`; `scripts/exp_visibility.py`, `W_VIS` |
| Target height for visibility | 1.7 m | `routing/scene_route.py`, `DEFAULT_TARGET_HEIGHT_M` |
| Heuristic | Euclidean distance × smallest multiplier | `routing/astar.py`, `h()` in `astar()` |
| Blocked cells | Obstacle cells (cell-centre rule, section 5.1) | `Scene.obstacle_mask()`, passed by `scene_route.plan_route()` |

<!-- values read from the files named in the last column on main, 16.12.2026 -->

### Limitations

- **No vehicle mode yet.** Every task has a `mode`, but the router does not read it. The Antalya vehicle tasks
  are planned with the pedestrian slope cost and slope limit, without roads. The demo and the experiment
  therefore use pedestrian tasks only (section 4, R-2).
- **One weighted sum, one route.** Length, slope and visibility are combined into one cost with fixed
  weights, so each run gives one route. The user cannot see the trade-off between the criteria. A Pareto set
  from NAMOA* or NSGA-II is planned for Senior Design II (section 10).
- **Fixed weights.** The slope scale (10°) and `w_vis = 5` were set by hand. They were not fitted to walking
  times or tuned on data.
- **Day-time only.** The demo and the experiment evaluate every task with day-time visibility, including tasks
  marked "night". `plan_task()` itself takes the task's `time`.
- **Grid moves.** Routes follow cell centres in 8 directions, so they can be slightly longer than a path that
  may turn at any angle.

<!-- scene_route.py (no use of task["mode"]); scripts/demo_unseen_route.py docstring (pedestrian only,
day-time only); docs/final_report/04_requirements.md (R-2, FR-2); section 10. -->

<!-- REFERENCES for section 12: Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the
heuristic determination of minimum cost paths. IEEE Transactions on Systems Science and Cybernetics, 4(2),
100-107. https://doi.org/10.1109/TSSC.1968.300136 (already in 12.1) -->
