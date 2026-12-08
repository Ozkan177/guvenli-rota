## 5.4 Optional observer removal (extra feature)

<!-- Owners: Furkan Şenol (core module, Task 12a, PR #23), Feyiz Ali Bozkurt (demo, Task 12b, and this text).
Sources: src/guvenli_rota/routing/observer_removal.py, tests/test_observer_removal.py,
scripts/demo_observer_removal.py, tests/test_demo_observer_removal.py, reports/checks/demo_observer_removal.csv,
reports/checks/demo_observer_removal_tasks.csv, reports/figures/demo_observer_removal.png, CLAUDE.md (meeting 5
notes and the decision of 03.12.2026). Checked on 08.12.2026. -->

This section describes an optional planning mode. It is off by default, and the main pipeline (sections
5.1-5.3, the demo and the experiment in section 8) does not use it. It can be removed together with its own
files without changing any other section, test or script.

**Idea.** At meeting 5 (24.11.2026) the supervisor suggested an optional mode. When a route reaches an observer
that stands on or next to the way, that observer can be removed, and from that point on its view is no longer
counted in the route cost. While the route is still approaching the observer, its view counts as usual. The scope
stays the same as in the rest of the project: visibility and route planning only.

**Method.** The mode is implemented in `routing/observer_removal.py` and reuses the visibility module and the A*
cost model of section 5.3 without changing them.
- Visibility is computed once per observer. The sum of these layers is the same visibility cost that the normal
  planner uses.
- A* searches a layered grid with states (row, column, k). In layer k = 0 no observer has been removed and the
  visibility term is the sum over all observers. In layer k = i observer i has been removed and its layer is left
  out of the sum.
- A move from layer 0 to layer i is allowed only in observer i's cell or in one of its 8 neighbours. The move can
  carry an optional removal cost (`removal_cost_s`, default 0). Moves inside a layer use the same slope multiplier,
  impassable slope, blocked buildings and edge cost as the normal A*.
- At most one observer can be removed. The code keeps the layer change in one helper, so more removals would
  need a set of removed observers instead of a single index.
- The heuristic is the straight-line distance times the smallest cell multiplier over all layers. It never
  overestimates the remaining cost in any layer, and a layer change does not move the route, so the heuristic is
  admissible and consistent and the first route that reaches the goal is optimal.

Because removal is optional, the cost of the removal route is never higher than the cost of the unseen route
planned without removal at the same `w_vis`. A test checks this for several weights and removal costs.

**Demo.** `scripts/demo_observer_removal.py` uses the synthetic scene of the main demo (hills, seed 4, 10 m,
building density 0.02, 4 observers, day) and compares three routes for every task: the fastest route
(`w_vis = 0`), the unseen route (`w_vis = 5`, no removal) and the removal route (`w_vis = 5`, removal cost 0).
The visible fraction counts 1 m samples along the route that lie in a cell seen by an observer that has not been
removed yet. For the removal route we also give the visible fraction as if no observer had been removed.

Task T3, the task shown in the main demo:
<!-- reports/checks/demo_observer_removal.csv -->

| Route | Removed observer | Length (m) | Longer than fastest | Visible | Visible, no observer removed |
|---|---|---|---|---|---|
| Fastest (`w_vis = 0`) | none | 2503 | 0 % | 83.0 % | 83.0 % |
| Unseen (`w_vis = 5`) | none | 2943 | 17.6 % | 9.8 % | 9.8 % |
| Removal (`w_vis = 5`) | G3 | 2942 | 17.5 % | 3.8 % | 26.8 % |

The fastest and unseen rows are the same as in the main demo (`reports/checks/demo_unseen.csv`). The removal route
has almost the same length as the unseen route, but it goes over G3's position and removes it there. After that
point the part of the route that only G3 can see no longer counts, so the visible fraction falls from 9.8 % to
3.8 %. The same route would be visible 26.8 % of the way if G3 stayed. Figure 5.x
(`reports/figures/demo_observer_removal.png`) shows the three routes, the removal point and the area that only G3
sees.

Over all 10 tasks of the same scene an observer is removed in 7 (G2 and G4 three times each, G3 once)
<!-- reports/checks/demo_observer_removal_tasks.csv -->. Compared with the unseen route, the removal route is
shorter in 6 of these 7 tasks, in T3 by only 1 m (median −3.0 %, range −12.8 % to +1.0 %) and less visible in 5 (median
−1.4 percentage points, range −6.0 to +4.5). In T4 the visible fraction stays the same and the route is 3.9 %
shorter. In T5 the route is 12.8 % shorter but 4.5 points more visible: the planner weighs length and visibility
together, and here it saves more length than it loses in visibility cost. In the other 3 tasks no observer is
near enough to a useful route, and the removal route is the unseen route.

**Limitations.**
- The demo covers one scene, one seed and one resolution. There is no statistical test, and the numbers only
  show that the mode works as intended.
- With a removal cost of 0, removing an observer is free, so the planner takes any small gain. This is why an
  observer is removed in 7 of 10 tasks. Other removal costs were not studied.
- At most one observer can be removed.
- The visible fraction of the removal route depends on the assumption that a removed observer no longer sees
  anything. Before the route reaches the observer, the route is still in its view.

**Tests.** `tests/test_observer_removal.py` (11 tests) checks the mode on small grids that can be verified by
hand: with no observers or a very high removal cost the result equals the normal planner; in a corridor seen by a
single observer the removal route is shorter and nothing is visible after the removal; removal only happens in
the observer's cell or its neighbours; an observer whose cell and neighbours cannot be reached is never removed; and the cost never exceeds the
cost of the route without removal. `tests/test_demo_observer_removal.py` (4 tests) checks the demo on a small
scene that has tasks with and without a removal.
