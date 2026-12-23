## 5.4 Optional observer removal (extra feature)

<!-- Owners: Furkan Şenol (core module, Task 12a, PR #23), Feyiz Ali Bozkurt (demo, Task 12b, and this text).
Sources: src/guvenli_rota/routing/observer_removal.py, tests/test_observer_removal.py,
scripts/demo_observer_removal.py, tests/test_demo_observer_removal.py, reports/checks/demo_observer_removal.csv,
reports/checks/demo_observer_removal_tasks.csv, reports/figures/demo_observer_removal.png, CLAUDE.md (meeting 5
notes and the decision of 03.12.2026). Checked on 08.12.2026, rerun after Task 11 (PR #35). -->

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

**Demo.** `scripts/demo_observer_removal.py` uses a synthetic scene (hills, seed 4, 10 m, building density
0.02, 4 observers, day) with the observer placement of Task 11 (at least 1000 m between observers). It compares
three routes for every task: the fastest route (`w_vis = 0`), the unseen route (`w_vis = 5`, no removal) and the
removal route (`w_vis = 5`, removal cost 0). The visible fraction counts 1 m samples along the route that lie in a
cell seen by an observer that has not been removed yet. For the removal route we also give the visible fraction
as if no observer had been removed. The scene is not the one shown in section 8: the main demo picks its task
again after every change of the scenes, while this demo keeps seed 4 and task T3 as planned in Task 12.

Task T3:
<!-- reports/checks/demo_observer_removal.csv -->

| Route | Removed observer | Length (m) | Longer than fastest | Visible | Visible, no observer removed |
|---|---|---|---|---|---|
| Fastest (`w_vis = 0`) | none | 2503 | 0 % | 39.0 % | 39.0 % |
| Unseen (`w_vis = 5`) | none | 2594 | 3.6 % | 4.3 % | 4.3 % |
| Removal (`w_vis = 5`) | G2 | 2608 | 4.2 % | 1.5 % | 8.3 % |

Observer G2 stands about 290 m from the start of T3. The removal route makes a small detour to pass next to G2,
removes it there, and then follows the unseen route to the goal. It is 14 m (0.5 %) longer than the unseen route,
and its visible fraction falls from 4.3 % to 1.5 %. If G2 stayed, the same route would be visible 8.3 % of the
way, because the detour runs through G2's view. Figure 5.1 shows the three routes, the removal point and the area
that only G2 sees.

![Observer removal demo, synthetic hills scene, seed 4, task T3](../../reports/figures/demo_observer_removal.png)

*Figure 5.1. Observer removal on the synthetic hills scene (seed 4, 10 m, task T3). Orange line: fastest route; blue:
unseen route; dashed green: removal route. Star: the point where G2 is removed. Orange area: cells seen only by G2,
not counted after the removal; red area: cells seen by an observer that stays.*

Over all 10 tasks of the same scene an observer is removed in 7 (G2 three times, G3 and G4 twice each)
<!-- reports/checks/demo_observer_removal_tasks.csv -->. Compared with the unseen route, the removal route is less
visible in 4 of these 7 tasks (median −1.2 percentage points, range −6.2 to +0.9) and longer in 4 (median
+0.3 %, range −6.0 % to +3.0 %). The largest gain is in T7: 0.9 % longer and 6.2 points less visible. In 3
tasks the removal route is shorter but slightly more visible: in T2 and T6 it is 6.0 % and 5.3 % shorter and
0.2 points more visible than an unseen route that is visible 0.0 % of the way, and in T9 it is 3.1 % shorter and
0.9 points more visible. The planner weighs length and visibility together, and in these tasks it saves more
length than it loses in visibility cost. In the other 3 tasks no observer is near enough to a useful route, and
the removal route is the unseen route.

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
