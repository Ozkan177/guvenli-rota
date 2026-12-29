<!-- Part A: paper skeleton. Condensed from docs/final_report/ (the long version with source notes). Every
number here comes from that version and its sources under reports/checks/. IEEE references, numbered in
order of first citation; the list is at the end of this file. Target length: 6-10 pages in Word. -->

# Part A — Paper Skeleton

## Title and Abstract

**Visibility-Aware Safe Route Planning on Synthetic and Real-Data Terrain, with Verified Justification of
Route Choice**

A field team or vehicle that has to travel from A to B often needs a route that observers cannot see. Such a
route is longer than the fastest one, and open data for real terrain cannot say how accurate
a visibility estimate is. We present a route planner that treats being seen as a cost and checks that cost
against a known ground truth. Scenes come from two sources that share one format: synthetic 3D scenes with
terrain, buildings, vehicles and observers, where the geometry is fully known, and real-data scenes of
Antalya built from the Copernicus elevation model, OpenStreetMap buildings and ESA WorldCover. The view of
each observer, limited by range, field of view and eye height, is summed into a visibility layer, and
weighted A\* trades slope-weighted travel cost against it. Ray tracing against exact building prisms gives
the ground truth. In 50 tasks on synthetic hill scenes with 2 % building cover, the visibility-aware route
cut the visible share of the route from a median 20.4 % to 1.5 % for a median 4.7 % longer path, and was
less visible in 49 of the 50 tasks. In the same setting, the grid's mean absolute error against ground truth
grew from 1.4 percentage points at 5 m to 7.1 at 30 m. The finished system will add a connectivity cost, a Pareto set of
routes from NAMOA\* and NSGA-II, and a Turkish explanation of the chosen route in which every number is
checked against the planner.

## I. Introduction

A team or vehicle that has to reach a target in the field needs a route that is short, safe and, ideally,
keeps its communication link alive. These goals pull in different directions. The quickest route may cross
open ground in full view of an observer, while the route that stays hidden may be long and may pass through
valleys where the mobile signal drops. With several costs there is usually no single best route, only a set
of routes in which none is better than another on every cost. The people who rely on such a plan also need
to know why the planner chose one route and not another before they trust it.

Two things are missing in current tools. Road-network route planners optimise travel time on roads and have
no notion of who can see a place, and GIS tools that can compute a viewshed leave it to the user to turn that
viewshed into a route cost. More importantly, when a planner runs on real terrain, nobody can say how close
its visibility estimate is to what an observer would actually see. Our first feasibility study made this
concrete. We downloaded open elevation, land-cover, road, cell-site and mobile-speed data for three regions
in Turkey and aligned them on a 30 m grid. The data was usable for slope, land cover and roads, but the
elevation model already contains roof and tree tops, land cover cannot tell a field from a building at the
scale that matters for line of sight, and nothing in the open data records what an observer can see. A
visibility estimate from real data could be computed, but its error could not be measured.

The project was therefore refocused on one question: how can a team get from A to B without being seen? The
planner runs in two environments. In synthetic 3D scenes we generate the terrain, buildings, vehicles and
observers ourselves, so the true answer is known. In real-data scenes a converter writes the same format from
the Copernicus elevation model [1], OpenStreetMap buildings [2] and ESA WorldCover [3], so the same planner
runs on a real place, much like a digital twin. The scope is limited to visibility and route planning.

This paper makes three contributions. First, a single scene format shared by synthetic and real-data scenes,
which lets one planner run on both without changes. Second, a weighted A\* router whose cost combines distance,
slope and the number of observers that see a cell, with a heuristic that keeps it optimal. Third, an
evaluation that measures the planner's visibility estimate against ray-traced ground truth at three grid
resolutions, which shows how much a coarse grid misleads the planner. The finished system adds the
multi-objective search, a connectivity cost and the verified explanation described in Section III.

Section II reviews related work. Section III describes the proposed system and Section IV what is
implemented today. Section V reports the first results, Section VI discusses their limits, and Section VII
concludes with the plan for the next semester.

## II. Related Work

**Search algorithms.** A\* [4] finds a least-cost path in a graph, guided by a heuristic estimate of the
remaining cost, and returns an optimal path when the heuristic never overestimates. It is the usual basis
for grid path planning on terrain; Taşar and Karakaya [5], for example, extend it to plan paths for unmanned
vehicles in complex terrain. When there are several criteria, a weighted sum gives one route per weight.
NAMOA\* [6] extends A\* to several cost criteria and returns the exact Pareto set, and the evolutionary
algorithm NSGA-II [7] returns an approximate Pareto set by sorting a population of solutions by
non-domination. Our router is weighted A\*; NAMOA\* and NSGA-II are planned.

**Road-network route planners.** OSRM [8], GraphHopper [9] and Valhalla [10] are open-source planners for
OpenStreetMap road networks. They differ in how they set costs. OSRM fixes the weight of each road in a
profile when the data is preprocessed, while GraphHopper's custom models and Valhalla's costing options set it
at query time and can use slope and avoid given polygons. All three search a road graph, whereas our routes
cross open terrain. None of them has an observer model: an area can be blocked or penalised as a whole, but no
cost comes from who can see a place, and each request gives one route or a few alternatives, not a Pareto set.

**Least-cost paths in GIS.** GIS packages solve a problem closer to ours, a least-cost path across a raster.
GRASS GIS builds a cumulative cost surface with `r.cost`, or a walking-time surface from elevation and a
friction raster with `r.walk`, and traces the path back with `r.path` [11]. ArcGIS Pro offers the same chain
with Distance Accumulation and Optimal Path As Line [12]. A visibility raster could be passed to these tools
as the cost or friction, but it has to be computed elsewhere, the tools do not check the route against ground
truth, and they need a GIS installation. We use the same idea, a per-cell cost times the distance moved on
eight neighbours, but search from one start to one goal with A\*.

**Visibility analysis.** A viewshed marks the cells of an elevation grid that can be seen from a viewpoint.
De Floriani and Magillo [13] survey the classic grid algorithms: R3 traces a separate line of sight to every
cell and is the usual accuracy baseline, while R2, XDraw and sweep-line methods give up some accuracy or memory
for speed. The external-memory sweep line of Haverkort et al. [14] is the algorithm behind GRASS GIS
`r.viewshed` [11]. A QGIS plugin computes single and cumulative viewsheds of several observers [15], and
ArcGIS Pro has Viewshed and Geodesic Viewshed [12]. A viewshed depends on its input. Fisher [16] showed that
different implementations give different visible areas on the same elevation model, and Riggs and Dean [17]
and Lagner et al. [18] found that coarse grids and missing buildings and vegetation make digital viewsheds
overstate the visible area. None of these tools is linked to a route search, and each one needs a GIS
installation. Our line-of-sight module follows the R3 idea on the scene grid, and the ray-traced reference
in Section III measures the grid error that [16]–[18] describe.

**Routes that stay out of sight.** Robotics has studied this problem as covert path planning. Marzouqi and
Jarvis [19] give each free cell of a grid map a cost for the risk of being seen by hostile sentries and use a
distance transform to find a path that is short and rarely seen. Our cost is built in the same way, but our
scenes have terrain and buildings with heights, our observers have a range, field of view and eye height, and
we check the grid estimate of each route against ray-traced ground truth.

**Explaining plans.** Explainable planning studies how a planner can justify its choice to a person [20].
Contrastive explanations answer "why this plan and not that one?" by solving again with a restriction [21],
which is how our planned "why not through X?" questions work. Large language models are poor planners on
their own but useful inside a loop where an external checker verifies their output [22], and an explanation
is only useful if it is faithful to the model it explains [23]. An et al. [24] combine a language model with a
logic-based framework to explain the choices of a search algorithm. Our planned justification follows this
line: the model writes the explanation, and a rule-based verifier checks every number against the planner.

**Where this project sits.** No tool we found combines terrain routing, an observer model with range, field
of view and eye height, a check of the visibility estimate against ground truth, and a verified explanation
of the chosen route. The first three are working now; the Pareto set and the explanation are the next step.

## III. Proposed System

Fig. 1 shows the architecture. Solid boxes are implemented, dashed boxes are planned for Senior Design II, and
the dotted box is an optional mode.

![Fig. 1. System architecture. Scenes from both sources pass through one scene format to the visibility layer, the router and the evaluation.](../../reports/figures/architecture.png){width=100%}

**Scene format.** Every test case reaches the planner as a scene folder: metadata (coordinate system,
resolution, origin, seed or region), a ground elevation raster, obstacle polygons with heights, observers
and tasks. Observers have a position, eye height, day and night range, field of view and heading; tasks have
a start, a goal, a mode (pedestrian or vehicle) and a time (day or night). All coordinates are in UTM zone
36N, so distances are in metres, and the files are standard GeoTIFF, GeoJSON and JSON. The synthetic
generator and the real-data converter only write scenes, and every later step only reads them. This is the
central design decision: the format is the only interface between where the data comes from and what is done
with it, so the same planner runs on both kinds of scene. Line of sight is computed on a surface that holds
everything that blocks the view. For bare-ground terrain this is the terrain plus the rasterised obstacle
heights. The Copernicus model already contains roof and tree tops, so on its own it is the surface. When
OpenStreetMap buildings are added, their cells are first lowered to an estimated ground level, so that no
building is counted twice.

**Visibility model.** For each observer, line of sight is traced over the surface grid, terrain plus the
heights of buildings and vehicles, from its eye (1.7 m above the ground, or 10 m on a tower) to a target
1.7 m above every cell within its range and field of view. The profile is sampled with bilinear
interpolation, and a cell is seen when no sample rises above the line. Night shortens the range from 1500 m
to 300 m. The visibility layer is the sum of the observers' views, set to zero on obstacle cells, so a cell
seen by two observers costs twice as much as a cell seen by one. On a 3 km hill scene at 10 m with five
observers the layer takes 2.1 s by day and 0.05 s by night, and on the 30 m Antalya scene 0.3 s. Obstacles are
polygons, while the
grid works with cells, and a cell counts as covered when its centre lies inside a footprint. A building
smaller than a cell can therefore miss every cell centre and vanish from a coarse grid. To measure this
error we built an independent reference: the terrain becomes a triangle mesh, every obstacle becomes an exact
prism, and one 3D ray is cast from each observer to each 1 m sample of a route, using the Embree ray tracer
[25]. On a small 5 m scene the reference agreed with the grid viewshed on 98.6 % of passable cells.

**Routing.** The router is A\* on the scene grid with eight neighbours. A diagonal move may not cut between two
blocked cells, buildings and vehicles are never entered, and slopes above 30° cannot be crossed. Each cell
has a cost multiplier

m(cell) = 1 + slope(cell) / 10° + w_vis · v(cell),

where v is the visibility layer, and a move costs its length times the mean multiplier of its two cells.
With w_vis = 0 the router returns the fastest route, the one with the least slope-weighted cost. With w_vis =
5 one metre in view of one observer costs as much as five metres of flat ground, and the router returns the
unseen route. The heuristic is the straight-line distance times the smallest multiplier in the grid, which
never overestimates the remaining cost, so every route is optimal for its cost. Because the cost is linear
in w_vis, a larger weight never gives a more visible route. Slope comes from the ground terrain, not the
surface, so a building wall does not look like a cliff.

**Optional observer removal.** At the advisor's suggestion, an optional mode lets the route remove one
observer once it reaches it, after which that observer's view no longer counts. It searches a layered grid
in which each layer stands for "no observer removed" or "observer i removed". The mode is off by default and
lives in its own module, which no part of the main pipeline imports, so it can be removed without changing
anything else.

**Planned components.** The finished system keeps this pipeline and adds four parts. A connectivity layer
estimates link quality from line of sight to cell sites, giving a third cost next to travel and visibility.
NAMOA\* and NSGA-II replace the single weighted route with a Pareto set over the three costs. An evidence
record stores the costs of the chosen route and its alternatives, and answers "why not through X?" by forcing
the route through X and solving again. A small language model, run locally, writes a Turkish justification
from this record. A rule-based verifier checks every number and comparison in it, and after three failed
attempts a template text is shown instead. The user works through a web map: they pick the start and goal,
place observers, set the weights, and see the routes with their justification.

## IV. Implementation

**Technology stack.** The system is a Python package with command-line scripts. NumPy and SciPy handle the
grids and the statistical tests; rasterio, pyproj and Shapely handle the geodata; trimesh with Embree does the
ray tracing. Line of sight and A\* are our own code, because the observer model needs per-observer range,
field of view and eye height on our grid, and because both have to run inside the test suite without a GIS
installation. The package has 11 modules, and about 300 automated tests run with pytest on every pull request
in GitHub Actions. Every member works on a feature branch and merges into main through a pull request. All
members used Claude Code (Anthropic), an AI coding assistant, to write and test code and to draft documents,
including this report (`docs/final_report/11_ai_use.md`).

**Data pipeline.** The first phase downloads five open datasets: the Copernicus elevation model [1],
OpenStreetMap [2], ESA WorldCover [3], OpenCelliD cell sites [26] and Ookla mobile speed tiles [27]. They are
clipped to three test regions (peri-urban Antalya, the Saklıkent mountains and the Konya plain) and aligned on
a common 30 m grid. Road graphs are read with OSMnx [28]. Each downloaded file is logged with its SHA256
checksum. When a second download gave different checksums for identical data, we found that the file bytes
change with the compression settings, so a script now hashes the decoded pixels instead.

**Synthetic scenes.** The generator builds a 3 km × 3 km scene from a terrain type and a seed (Fig. 2). Flat
scenes have 1-4 m of relief and hill scenes 50-150 m. Buildings 3-30 m high cover a chosen share of the
area, and there are vehicles, observers at least 1000 m apart (some optionally on 10 m towers) and ten tasks
between opposite edges. The terrain is made at 5 m, and the 10 m and 30 m versions are its block means, while
obstacles, observers and tasks are the same at every resolution. The three resolutions of a seed therefore
describe the same world, which the resolution experiment needs.

![Fig. 2. Synthetic hills scene, seed 0, at 5, 10 and 30 m: 77 m of relief and about 2,600 buildings covering 10 % of the area.](../../reports/figures/synthetic/synthetic_hills_s0.png){width=100%}

**Real-data scenes.** The converter builds the Antalya scene (about 10 km × 10 km, 30 m) in two variants: the
elevation model alone, and the elevation model with building cells lowered to an estimated ground level and
the 29,347 OpenStreetMap buildings added back as prisms. Only 1.6 % of these buildings carry a height or
level tag, so the others get a default height of 6 m. The vehicle endpoints of the generated tasks depended on
a road raster that differed slightly between two machines, so the task cells are now read from a committed
table.

**Problems solved.** With trimesh's own ray tracer, the ground truth for one seed of the experiment did not
finish in an hour. We switched to Embree, checked that both gave identical results on 20 routes, and the full
experiment of 600 routes now takes about five and a half minutes. Keeping the CI installation small required importing plotting
libraries only inside the functions that use them.

**Difference from the design.** Four parts of Section III are not implemented yet: the connectivity cost, the
multi-objective search, the evidence record with the justification, and the map interface. The router also
ignores the task mode, so vehicle tasks are planned like pedestrian ones, and length, slope and visibility
are combined into one weighted cost. These gaps follow from the change of focus in the middle of the
semester: building the synthetic scenes and the ground truth came first, because without them no visibility
result could be checked.

## V. Preliminary Results

**End-to-end demo.** The demo runs the whole pipeline, from scene to visibility to the fastest and the
unseen route, on a synthetic hills scene and on the Antalya scene with buildings, with the same code. For each
scene it shows the task whose fastest route is the most visible (Fig. 3 and Fig. 4). In the synthetic scene
(seed 2, 10 m, task T8) the fastest route is 2,760 m long and in view on 60.1 % of its length; the unseen route
is 2,877 m (4.2 % longer) and in view on 10.6 %. In Antalya (task T6) the fastest route is 8,612 m and in
view on 60.3 %; the unseen route is fully hidden but 11,362 m long (31.9 % longer), because the observers
cover the centre of the region. The Antalya observers were placed by a stated rule to watch the fastest
routes of five hand-picked tasks (the other 15 tasks come from a seeded generator), so a strongly visible
fastest route there is partly a choice of scenario. On this 334 × 334 cell scene
the visibility layer took 0.30 s and the two routes 0.12 s and 0.23 s on one desktop, well within the 10 s
target for a query on a 10 km × 10 km area.

![Fig. 3. Synthetic hills scene, seed 2, task T8. Red: cells seen by an observer; black: buildings and vehicles. Orange: fastest route; blue: unseen route.](../../reports/figures/demo_unseen_synthetic.png){width=62%}

![Fig. 4. Antalya scene with buildings, task T6. The unseen route goes round the area watched by the observers.](../../reports/figures/demo_unseen_antalya.png){width=62%}

**First experiment.** We planned both routes for 10 tasks in each of five synthetic hill scenes, at 5, 10
and 30 m and with 2 % or 10 % building cover, with four observers per scene: 600 routes in total. Each route
was resampled every 1 m and measured on its own grid (the planner's estimate), on the 5 m grid and by ray
tracing (ground truth). Table I summarises the results.

*Table I. Visible share of the route (median over 50 tasks, on the 5 m reference), length increase of the
unseen route, and error of the grid estimate against ray-traced ground truth.*

| Buildings | Grid | Fastest route visible | Unseen route visible | Unseen less / more visible | Length increase | Error vs ground truth (MAE) | Spearman ρ |
|---|---|---|---|---|---|---|---|
| 2 % | 5 m | 20.4 % | 1.5 % | 49 / 0 | 4.7 % | 1.41 pp | 0.97 |
| 2 % | 10 m | 20.0 % | 4.1 % | 47 / 0 | 4.9 % | 2.59 pp | 0.95 |
| 2 % | 30 m | 19.1 % | 6.5 % | 46 / 2 | 5.7 % | 7.07 pp | 0.84 |
| 10 % | 5 m | 1.3 % | 0 % | 36 / 0 | 0.2 % | 0.45 pp | 0.88 |
| 10 % | 10 m | 0.9 % | 0.5 % | 28 / 3 | 0.1 % | 1.12 pp | 0.75 |
| 10 % | 30 m | 1.2 % | 0.5 % | 24 / 10 | 0.9 % | 5.04 pp | 0.61 |

With 2 % building cover the scene leaves much open ground, and the unseen route cuts the visible share from a
median 20.4 % to 1.5 % at 5 m for a median 4.7 % longer path (Wilcoxon signed-rank test [29], p = 3.6 ×
10⁻¹⁵). With 10 % cover the buildings already hide most routes, and the gain is small but still significant at
every resolution. Hypothesis H5, that a visibility-aware route is in view for a smaller share of its length
than the fastest route, is supported.

The grid estimate ranks routes by visibility well (all Spearman [30] correlations p < 10⁻¹⁰), but its error
grows with cell size, from 1.41 to 7.07 percentage points with 2 % buildings and from 0.45 to 5.04 with 10 %.
At 30 m the grid overstates visibility (mean signed error +2.45 and +3.84 points), because small buildings
vanish from the grid and the ground behind them counts as open. A coarse grid also weakens the routing
itself: at 30 m with 10 % buildings the unseen route is more visible than the fastest one in 10 of 50 tasks.
Hypothesis H4, that the grid estimate is related to ground truth and its error grows with cell size, is
supported.

**Other results.** A pre-test from the first phase compared cell-site density with Ookla mobile speed in
Antalya. The relation points the expected way but is weak (Spearman ρ = +0.18 for sites within 2 km, 303
tiles), so the connectivity hypothesis H1 is only partly supported. In the optional observer removal mode,
one task of a synthetic scene removes an observer near its start and cuts the visible share from 4.3 % to
1.5 % for a 0.5 % longer route; over ten tasks an observer is removed in seven. All automated tests pass on the
main branch, including 45 random grids on which our A\* finds routes of the same cost as NetworkX's A\* and an end-to-end
integration test on four small scenes.

## VI. Discussion and Limitations

The results show that one planner runs on synthetic and real-data scenes, that a visibility cost keeps routes
out of sight for a small increase in length, and that the grid resolution decides how far the visibility
estimate can be trusted. They do not show that the visibility estimate on real terrain is accurate. The open
data does not say where walls, trees or fences are, or how tall most buildings are, so the Antalya scene has
no ground truth.

Several limits follow from the data. The Copernicus model is a surface model, so its slope is too high inside
towns, and trees remain part of it in both Antalya variants. Most building heights are a 6 m default, which
makes tall blocks too low and the scene more open than it is. At 30 m the grid overstates visibility, as
Section V shows. Connectivity data is sparse outside the city: Ookla tiles cover 67.0 % of the Antalya region
but only 7.5 % of the Konya plain and 1.0 % of Saklıkent, and a missing tile cannot be told apart from missing
coverage.

Other limits come from the model and the experiment. The synthetic scenes are simple, with box-shaped
buildings and no trees. The experiment uses day-time visibility only, and all routes are planned as
pedestrian routes, although every task carries a mode. The weight w_vis = 5 and the slope scale of 10° were
set by hand. All 20 Antalya tasks share one observer setting, placed by a rule around five hand-picked tasks,
so the Antalya demo shows one chosen setting.

At 5 and 10 m the grid slightly understates visibility against ground truth (mean signed error −0.87 and
−1.36 points with 2 % buildings). A check over all 400 routes at these resolutions traced this to the bilinear
sampling of the line-of-sight profile. A building edge is a vertical step on the grid, bilinear sampling turns
it into a ramp up to one cell wide, and the building's shadow spreads into the free cell next to it. When
obstacle heights are sampled at the nearest cell instead, the error turns positive in every setting (+0.21 to
+1.15 points), because buildings and vehicles that miss a cell centre then disappear, the same effect that
dominates at 30 m. The ray-traced reference has limits of its own: its ground mesh comes from the 5 m terrain
grid, so terrain detail finer than 5 m is missing from both the planner and the reference. The visibility
model is binary, with no detection probability and no time in view, and night only shortens the range.

## VII. Conclusion and Future Work

We built a route planner that keeps a team out of sight of observers and runs, with the same code, on
synthetic scenes with known ground truth and on a real-data scene of Antalya. On synthetic hill scenes the
visibility-aware route cut the visible share of the route from a median 20.4 % to 1.5 % for a median 4.7 %
longer path, and ray tracing showed that the grid's visibility error grows from about 1 to about 7 percentage
points as the cells grow from 5 to 30 m.

Next semester follows the plan in Part B.5. We will add a connectivity cost from cell-site line of sight,
compute the Pareto set over travel, visibility and connectivity with NAMOA\* and NSGA-II and compare both with
a sweep of the weighted A\*, and build the evidence record with "why not" questions. On top of these come the
Turkish justification, checked by a rule-based verifier, and a web map interface. The model will also gain a
vehicle mode, trees that block the view and more real-data regions.

## References

[1] European Space Agency, "Copernicus Digital Elevation Model GLO-30," 2021 release, dataset, 2021, doi:
10.5270/ESA-c5d3d65.

[2] OpenStreetMap contributors, "OpenStreetMap data for Turkey," Geofabrik extract turkey-261001.osm.pbf,
dataset, 2026. [Online]. Available: https://download.geofabrik.de/europe/turkey.html

[3] D. Zanaga et al., "ESA WorldCover 10 m 2021 v200," dataset, Zenodo, 2022, doi: 10.5281/zenodo.7254221.

[4] P. E. Hart, N. J. Nilsson, and B. Raphael, "A formal basis for the heuristic determination of minimum
cost paths," *IEEE Trans. Syst. Sci. Cybern.*, vol. 4, no. 2, pp. 100–107, 1968, doi:
10.1109/TSSC.1968.300136.

[5] E. Taşar and S. Karakaya, "Enhanced A\*-based path planning for unmanned vehicles in complex terrains,"
in *Proc. ICNES 2025*, Siirt, Türkiye, 2025.

[6] L. Mandow and J. L. Pérez de la Cruz, "A new approach to multiobjective A\* search," in *Proc. 19th Int.
Joint Conf. Artif. Intell. (IJCAI)*, 2005.

[7] K. Deb, A. Pratap, S. Agarwal, and T. Meyarivan, "A fast and elitist multiobjective genetic algorithm:
NSGA-II," *IEEE Trans. Evol. Comput.*, vol. 6, no. 2, pp. 182–197, 2002, doi: 10.1109/4235.996017.

[8] Project OSRM, "Open Source Routing Machine." [Online]. Available: https://project-osrm.org/ (accessed
Dec. 16, 2026).

[9] GraphHopper, "GraphHopper routing engine." [Online]. Available: https://github.com/graphhopper/graphhopper
(accessed Dec. 16, 2026).

[10] Valhalla, "Valhalla routing engine." [Online]. Available: https://valhalla.github.io/valhalla/ (accessed
Dec. 16, 2026).

[11] GRASS Development Team, "GRASS GIS 8.4 reference manual: r.cost, r.walk, r.path, r.viewshed." [Online]. Available:
https://grass.osgeo.org/grass84/manuals/ (accessed Dec. 16, 2026).

[12] Esri, "ArcGIS Pro tool reference: Distance Accumulation, Optimal Path As Line, Viewshed, Geodesic
Viewshed."
[Online]. Available: https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/ (accessed
Dec. 16, 2026).

[13] L. De Floriani and P. Magillo, "Algorithms for visibility computation on terrains: A survey," *Environ.
Plann. B: Plann. Des.*, vol. 30, no. 5, pp. 709–728, 2003, doi: 10.1068/b12979.

[14] H. Haverkort, L. Toma, and Y. Zhuang, "Computing visibility on terrains in external memory," *ACM J.
Exp. Algorithmics*, vol. 13, 2009, doi: 10.1145/1412228.1412233.

[15] Z. Čučković, "Advanced viewshed analysis: A Quantum GIS plug-in for the analysis of visual landscapes,"
*J. Open Source Softw.*, vol. 1, no. 4, p. 32, 2016, doi: 10.21105/joss.00032.

[16] P. F. Fisher, "Algorithm and implementation uncertainty in viewshed analysis," *Int. J. Geogr. Inf.
Syst.*, vol. 7, no. 4, pp. 331–347, 1993, doi: 10.1080/02693799308901965.

[17] P. D. Riggs and D. J. Dean, "An investigation into the causes of errors and inconsistencies in predicted
viewsheds," *Trans. GIS*, vol. 11, no. 2, pp. 175–196, 2007, doi: 10.1111/j.1467-9671.2007.01040.x.

[18] O. Lagner, T. Klouček, and P. Šímová, "Impact of input data (in)accuracy on overestimation of visible
area in digital viewshed models," *PeerJ*, vol. 6, p. e4835, 2018, doi: 10.7717/peerj.4835.

[19] M. S. Marzouqi and R. A. Jarvis, "New visibility-based path-planning approach for covert robotic
navigation," *Robotica*, vol. 24, no. 6, pp. 759–773, 2006, doi: 10.1017/S0263574706002931.

[20] T. Chakraborti, S. Sreedharan, and S. Kambhampati, "The emerging landscape of explainable automated
planning & decision making," in *Proc. 29th Int. Joint Conf. Artif. Intell. (IJCAI-20), Survey Track*,
2020, doi: 10.24963/ijcai.2020/669.

[21] B. Krarup, S. Krivic, D. Magazzeni, D. Long, M. Cashmore, and D. E. Smith, "Contrastive explanations of
plans through model restrictions," *J. Artif. Intell. Res.*, vol. 72, pp. 533–612, 2021, doi:
10.1613/jair.1.12813.

[22] S. Kambhampati et al., "Position: LLMs can't plan, but can help planning in LLM-modulo frameworks," in
*Proc. 41st Int. Conf. Mach. Learn. (ICML)*, PMLR 235, 2024, doi: 10.48550/arXiv.2402.01817.

[23] A. Jacovi and Y. Goldberg, "Towards faithfully interpretable NLP systems: How should we define and
evaluate faithfulness?," in *Proc. 58th Annu. Meeting Assoc. Comput. Linguistics (ACL)*, 2020, doi:
10.48550/arXiv.2004.03685.

[24] Z. An et al., "Combining LLMs with logic-based framework to explain MCTS," in *Proc. 24th Int. Conf.
Auton. Agents Multiagent Syst. (AAMAS)*, extended abstract, 2025, doi: 10.48550/arXiv.2505.00610.

[25] I. Wald, S. Woop, C. Benthin, G. S. Johnson, and M. Ernst, "Embree: A kernel framework for efficient CPU
ray tracing," *ACM Trans. Graph.*, vol. 33, no. 4, Art. no. 143, 2014, doi: 10.1145/2601097.2601199.

[26] Unwired Labs, "OpenCelliD: Open database of cell towers," MCC 286 file, dataset, 2026. [Online].
Available: https://opencellid.org

[27] Ookla, "Speedtest by Ookla global fixed and mobile network performance maps," mobile tiles 2024 Q1–2026
Q3, dataset, 2026. [Online]. Available: https://github.com/teamookla/ookla-open-data

[28] G. Boeing, "OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street
networks," *Comput. Environ. Urban Syst.*, vol. 65, pp. 126–139, 2017, doi:
10.1016/j.compenvurbsys.2017.05.004.

[29] F. Wilcoxon, "Individual comparisons by ranking methods," *Biometrics Bull.*, vol. 1, no. 6, pp. 80–83,
1945, doi: 10.2307/3001968.

[30] C. Spearman, "The proof and measurement of association between two things," *Amer. J. Psychol.*,
vol. 15, no. 1, pp. 72–101, 1904, doi: 10.2307/1412159.

<!-- Sources: [1]-[7], [19]-[30] from docs/final_report/12_references.md and the reference note at the end of
PR #46's 03_1_routing.md (Marzouqi & Jarvis, checked against Crossref 16.12.2026); [8]-[12] from the
documentation pages named in PR #46's 03_1_routing.md (read 16.12.2026), with r.viewshed and the ArcGIS
viewshed tools from PR #49's 03_2_visibility.md; [13]-[18] from the reference note in PR #49 (DOIs checked
against Crossref 18.12.2026). Section III's visibility details, 98.6 % and timings come from PR #47's
05_2_visibility.md; Section VI's understatement analysis from PR #47's 8.6 and reports/checks/h4_understatement.csv. The datasets' licence attribution
texts are in the README ("Attribution"). -->
