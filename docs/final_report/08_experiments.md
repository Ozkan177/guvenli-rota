# 8. Experiments and results

<!-- Owners: Özkan Damdelen, Furkan Şenol (H4 interpretation). Sources: reports/checks/h1.csv,
reports/veri_fizibilite_raporu.md section 5, reports/checks/demo_unseen.csv, reports/figures/demo_unseen_*.png,
reports/checks/exp_visibility.csv and exp_visibility_summary.csv (run of 08.12.2026, after Task 11, PR #37),
src/guvenli_rota/evaluation/metrics.py, scripts/demo_unseen_route.py, scripts/exp_visibility.py,
Furkan Şenol's review comment on PR #26. Numbers were checked against these files on 08.12.2026. -->

This section reports three results:
- the Phase 0 pre-test of H1;
- the end-to-end demo on a synthetic and a real-data scene;
- the first experiment, which tests H5 and H4 on synthetic scenes.

Every number below comes from a CSV file under `reports/checks/`. Each table names its source file.

## 8.1 Measures

- **Visible share of a route.** The route is resampled every 1 m along its cell centres, and the visible share
  is the percentage of samples in a cell seen by at least one observer (`evaluation/metrics.py`,
  `visible_fraction`). Visibility is day-time and the target is 1.7 m above the surface.
- **Fastest and unseen route.** The fastest route is planned with `w_vis = 0`, that is, with the least
  slope-weighted cost; it is not always the one with the fewest metres. The unseen route uses `w_vis = 5`.
  Both avoid building cells and slopes above 30° (section 5.3).
- **Length increase.** The length of the unseen route relative to the fastest route of the same task, in
  percent.
- **H5 test.** For each task, the visible share of the fastest route is paired with that of the unseen route
  and compared with a two-sided Wilcoxon signed-rank test (Wilcoxon, 1945). Tasks where both shares are equal
  are dropped. The effect size is the matched-pairs rank-biserial correlation, from −1 (the unseen route is
  always less visible) to +1 (always more visible).
- **H4 measures.** The planner's estimate is the visible share measured on the grid of the route's own
  resolution. It is compared with two references:
  - the 5 m grid of the same seed;
  - ray-traced ground truth (section 5.2).

  Agreement is given as the Spearman rank correlation (Spearman, 1904) and as the mean absolute error in
  percentage points (pp). The signed error (estimate − ground truth) shows whether the grid over- or
  understates visibility.

## 8.2 H1 pre-test (Phase 0)

H1 says that a connectivity estimate from cell site positions is positively related to the mobile speed
measured by Ookla. Phase 0 tested a simple version in the Antalya region, without line of sight. For each Ookla
tile we counted the OpenCelliD sites within 2 km and the distance to the nearest site, and compared them with
the tile's download speed (Spearman correlation, 1000-sample bootstrap for the 95 % interval).

| Sample | Tiles | Measure | Spearman ρ with download speed [95 % CI] |
|---|---|---|---|
| 2026 Q3 | 303 | Sites within 2 km | +0.175 [+0.058, +0.281] |
| 2026 Q3 | 303 | Distance to nearest site | −0.104 [−0.225, +0.013] |
| 11 quarters pooled | 383 | Sites within 2 km | +0.340 [+0.240, +0.431] |
| 11 quarters pooled | 383 | Distance to nearest site | −0.249 [−0.351, −0.149] |

<!-- reports/checks/h1.csv, rows 2026Q3 and pooled_2024Q1-2026Q3, target avg_d_kbps -->

The relations point the expected way but are weak. In the main 2026 Q3 sample only the site count has an
interval that excludes zero. Pooling eleven quarters strengthens both, as expected when each tile has more
tests behind it. Latency shows no relation (feasibility report, section 5). Two things limit this result:
- OpenCelliD has many gaps: many fast tiles have no site within 2 km.
- Both site density and speed grow with urbanisation, and this pre-test does not separate the two.

H1 is therefore only partly supported. Connectivity moved to Senior Design II after the change of focus
(section 2.2).

## 8.3 End-to-end demo

The demo (`scripts/demo_unseen_route.py`) runs the whole pipeline on one synthetic and one real-data scene:
scene, then observer visibility, then the fastest and the unseen route, then a figure and a table. The planner
code is the same for both scenes. Only the scene folder differs, which answers RQ3 for this pipeline.

How the task in each figure is chosen:
- **Synthetic scene** (hills, 10 m, 2 % building cover, 4 observers, seeds 0-4): the task whose fastest
  route is the most visible, among tasks where the unseen route is at most 30 % longer.
- **Antalya scene** (`antalya_dem_buildings`, 30 m): the most visible fastest route among the pedestrian
  tasks.

Only pedestrian tasks are used, because the planner does not use the vehicle mode yet (section 4, R-2).

| Scene | Task | Route | Length (m) | Length increase | Visible share |
|---|---|---|---|---|---|
| synthetic_hills_s2_10m | T8 | fastest | 2760 | 0.0 % | 60.1 % |
| synthetic_hills_s2_10m | T8 | unseen | 2877 | 4.2 % | 10.6 % |
| antalya_dem_buildings | T6 | fastest | 8612 | 0.0 % | 60.3 % |
| antalya_dem_buildings | T6 | unseen | 11362 | 31.9 % | 0.0 % |

<!-- reports/checks/demo_unseen.csv -->

![Demo, synthetic scene](../../reports/figures/demo_unseen_synthetic.png)

*Figure 8.1. Synthetic hills scene, seed 2, task T8. Red: cells seen by an observer by day; black: buildings
and vehicles. The fastest route (orange) and the unseen route (blue).*

![Demo, Antalya scene](../../reports/figures/demo_unseen_antalya.png)

*Figure 8.2. Antalya scene with buildings, task T6. The unseen route goes round the area watched by the
observers.*

In both scenes the unseen route stays out of sight for most of its length:
- **Synthetic scene:** it costs 4.2 % more length.
- **Antalya:** it is fully hidden but 31.9 % longer, because the observers cover the centre of the region and
  the route has to go round them.

The Antalya observers were placed on purpose so that they watch the fastest routes of the hand-picked tasks
(Task 11b, section 6). A strongly visible fastest route in that scene is therefore partly a choice of scenario.
T6 itself is one of the generated tasks, not a hand-picked one. Before Task 11 the Antalya observers saw only
3.2 % of the scene, and the most visible fastest route was in view for 3.1 % of its length.

<!-- before Task 11: reports/checks/demo_unseen.csv before PR #37 (git show 54d8b7b:reports/checks/demo_unseen.csv), T2 fastest 3.1 %; 3.2 % of cells from docs/proje_durumu.md section 5 before PR #37 -->

The planner is fast enough for interactive use on this scene. On the Antalya scene (334 x 334 cells, about
10 km x 10 km):
- the visibility layer took 0.30 s;
- the fastest route took 0.12 s;
- the unseen route took 0.23 s.

This is within NFR-1 (section 4.2).

<!-- reports/checks/demo_unseen.csv: visibility_s 0.299, astar_s 0.116 and 0.23 -->

## 8.4 First experiment: setup

`scripts/exp_visibility.py` runs the comparison on many tasks:
- **Scenes:** synthetic hills scenes of 3 km x 3 km, seeds 0-4, at 5, 10 and 30 m.
- **Building cover:** two settings, 2 % and 10 %, each with 10 vehicles.
- **Observers:** 4, at least 1000 m apart. Each has a 1.7 m eye height, a 1500 m day range, and a field of
  view and heading drawn from the seed.
- **Tasks:** 10 per scene, with start and goal near opposite edges.

Obstacles, observers and tasks of a seed are the same at every resolution (section 5.1). Only the grid changes.

For every task, both routes are planned on the grid of each resolution. That gives 2 settings x 5 seeds x 3
resolutions x 10 tasks x 2 routes = 600 routes. None was skipped.

Each route is measured three ways:
- on its own grid (the planner's estimate);
- on the 5 m grid (the reference used for H5);
- by ray tracing against a mesh of the 5 m terrain with every obstacle as an exact prism, with one 3-D ray per
  1 m sample and observer (ground truth).

The whole run took 333 s on one desktop with the Embree ray tracer.

## 8.5 H5: does the unseen route stay out of sight?

| Buildings | Resolution | Fastest route visible, median (Q1-Q3) | Unseen route visible, median (Q1-Q3) | Unseen lower / higher / equal | Wilcoxon p | Rank-biserial | Length increase, median (Q1-Q3) |
|---|---|---|---|---|---|---|---|
| 2 % | 5 m | 20.4 % (12.5-27.3) | 1.5 % (0-4.6) | 49 / 0 / 1 | 3.6e-15 | −1.00 | 4.7 % (1.1-9.6) |
| 2 % | 10 m | 20.0 % (12.6-27.4) | 4.1 % (1.0-9.6) | 47 / 0 / 3 | 1.4e-14 | −1.00 | 4.9 % (1.5-8.0) |
| 2 % | 30 m | 19.1 % (13.0-26.0) | 6.5 % (1.9-11.7) | 46 / 2 / 2 | 3.9e-13 | −0.98 | 5.7 % (1.6-13.1) |
| 10 % | 5 m | 1.3 % (0-4.5) | 0 % (0-0.4) | 36 / 0 / 14 | 2.9e-11 | −1.00 | 0.2 % (0-1.3) |
| 10 % | 10 m | 0.9 % (0-4.4) | 0.5 % (0-1.8) | 28 / 3 / 19 | 1.0e-05 | −0.91 | 0.1 % (0-0.8) |
| 10 % | 30 m | 1.2 % (0-3.9) | 0.5 % (0-2.9) | 24 / 10 / 16 | 0.013 | −0.49 | 0.9 % (0-3.6) |

<!-- reports/checks/exp_visibility_summary.csv: h5_*, median/q1/q3_length_increase_pct; 50 task pairs per row.
Visible shares are on the 5 m reference grid. -->

**With 2 % buildings,** the scene leaves a lot of open ground:
- The fastest route spends a median 20 % of its length in view, and up to about 50 %.
- At 5 m, the unseen route cuts this to a median 1.5 %, for a route that is a median 4.7 % longer.
- It is less visible in 49 of 50 tasks at 5 m and in 46 of 50 at 30 m, and the rank-biserial correlation is
  close to −1.

**With 10 % buildings,** the buildings already hide most routes:
- The fastest route is in view for a median 1.3 % of its length.
- In 13 to 14 of the 50 tasks, both routes are fully hidden.
- The unseen route is still less visible more often than not, and the Wilcoxon test is significant at every
  resolution. The absolute gain is small, because there is little visibility to remove.

**Coarse grids weaken the effect.** The unseen route is planned on its own grid but measured on the 5 m
reference, so a coarse grid can mislead the planner. At 30 m with 10 % buildings, the unseen route is more
visible than the fastest route in 10 of 50 tasks, and the effect size falls to −0.49. With 2 % buildings
the median visible share of the unseen route rises from 1.5 % at 5 m to 6.5 % at 30 m. This link between H5
and H4 is the practical cost of a coarse grid: the planner hides the route less well than it believes.

**H5 is supported in both settings.** The effect is large when the scene has open ground, and small but
consistent when the buildings already hide most routes.

## 8.6 H4: how far is the grid from ground truth?

| Buildings | Resolution | Spearman ρ vs ground truth | Mean absolute error | Error (estimate − ground truth), median (Q1-Q3) | Over / under / equal | Mean error |
|---|---|---|---|---|---|---|
| 2 % | 5 m | 0.97 | 1.41 pp | −0.40 pp (−1.48 to 0.06) | 26 / 69 / 5 | −0.87 pp |
| 2 % | 10 m | 0.95 | 2.59 pp | −0.77 pp (−2.77 to 0.18) | 28 / 64 / 8 | −1.36 pp |
| 2 % | 30 m | 0.84 | 7.07 pp | 0.08 pp (−3.28 to 7.76) | 51 / 42 / 7 | +2.45 pp |
| 10 % | 5 m | 0.88 | 0.45 pp | 0 pp (−0.51 to 0) | 21 / 49 / 30 | −0.21 pp |
| 10 % | 10 m | 0.75 | 1.12 pp | 0 pp (−0.81 to 0.12) | 28 / 41 / 31 | −0.06 pp |
| 10 % | 30 m | 0.61 | 5.04 pp | 0 pp (−0.52 to 3.47) | 42 / 33 / 25 | +3.84 pp |

<!-- reports/checks/exp_visibility_summary.csv: h4gt_*; over/under/equal and mean error computed from
reports/checks/exp_visibility.csv, column error_gt_pp (100 routes per row). All Spearman p < 1e-10. -->

**H4 is supported in both settings.** As the cells get larger:
- the mean absolute error against ground truth grows, from 1.41 to 7.07 pp with 2 % buildings and from 0.45 to
  5.04 pp with 10 %;
- the rank agreement falls, from ρ = 0.97 to 0.84 and from 0.88 to 0.61.

All correlations are significant (p < 1e-10). The grid estimate still ranks routes by visibility well, but
its error on a single route can be large: at 30 m it is off by up to 40 pp.

**The error changes sign with cell size.**
- **At 5 and 10 m** the grid slightly understates visibility: more routes are under ground truth than over it
  (see the cause below).
- **At 30 m** the grid overstates visibility (mean error +2.45 and +3.84 pp). A building smaller than a 30 m
  cell often covers no cell centre, so it disappears from the grid and the ground behind it counts as open
  (section 5.1). This is the effect the advisor saw in the first demo (meeting 5).

**Comparison with the 5 m grid reference.** The 5 m grid follows the same pattern as ground truth:
- 10 m: ρ = 0.95 with 2.65 pp error (2 % buildings), ρ = 0.80 with 1.01 pp (10 %);
- 30 m: ρ = 0.83 with 7.10 pp (2 %), ρ = 0.63 with 4.98 pp (10 %).

It is a reasonable stand-in when ray tracing is not available. It does, however, hide the 5 m grid's own
error, which ray tracing puts at 0.45 to 1.41 pp.

<!-- reports/checks/exp_visibility_summary.csv: h4_spearman_rho, h4_mean_abs_diff_pp -->

**Why the 5 and 10 m grids understate visibility.** The negative bias comes from bilinear interpolation across
rasterised building walls in `line_of_sight` (`connectivity/line_of_sight.py`, `_bilinear` on `scene.surface()`).
Because `surface()` adds building height directly to ground elevation, a building edge is a vertical step on the
grid. Bilinear sampling smooths that step into a ramp that extends up to one cell width (5 or 10 m) into adjacent
free cells, blocking rays that pass beside a building outside its true vector prism. Two other candidate causes
do not explain the bias, checked across all 400 routes at 5 and 10 m (`scripts/check_h4_understatement.py`):
zeroing obstacle cells in `visibility_cost` has no effect on `visible_est_pct` because A* blocks
`scene.obstacle_mask()` and forbids diagonal corner cutting (0.0 % of 1 m route samples fall inside an obstacle
cell on the route's own grid), and evaluating ray-traced ground truth at cell centres instead of exact 1 m sample
points leaves the mean error nearly unchanged (−0.86 and −1.35 pp at 2 % buildings; −0.21 and −0.12 pp at 10 %).
Without buildings, terrain-only errors stay small (−0.11 to +0.18 pp). When `obstacle_heights` is sampled by
nearest cell instead of bilinearly while keeping bilinear terrain, the bias flips positive in every setting
(+1.15 and +1.04 pp at 2 % buildings; +0.21 and +0.56 pp at 10 %), because the remaining cell-centre
rasterisation rule (`all_touched = False`) drops small vehicles and building edges that miss cell centres—the
same omission effect that dominates at 30 m.

<!-- scripts/check_h4_understatement.py, reports/checks/h4_understatement.csv (400 routes: hills, seeds 0-4,
5 and 10 m, 2 % and 10 % buildings); src/guvenli_rota/connectivity/line_of_sight.py (_bilinear);
src/guvenli_rota/routing/astar.py (blocked cells, no corner cutting) -->

## 8.7 Summary

| Question | Answer from this section |
|---|---|
| RQ1 / H5: does the unseen route stay out of sight, and at what length? | Yes. With open ground the visible share falls from a median 20 % to 1.5 % for 4.7 % more length (5 m). With dense buildings the gain is small but consistent. Supported. |
| RQ2 / H4: how much does the grid resolution change the visibility estimate? | The error against ray-traced ground truth grows with cell size, to 5-7 pp at 30 m, where the grid overstates visibility. Supported. |
| RQ3: does one planner run on synthetic and real-data scenes? | Yes. The same code produced the demo on both, and an Antalya route takes well under a second. |
| H1: are site positions related to measured speed? | Weakly. Expected direction, small correlations, limited by OpenCelliD gaps. Partly supported. |

The limits of these results are covered in section 9:
- the synthetic scenes are simple;
- the experiment uses day-time visibility only;
- only pedestrian routing is used;
- the Antalya visibility cannot be checked against ground truth.
