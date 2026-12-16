# 3. Related work

<!-- Owners: Muhammed İkbal Ceyhan (3.1), Furkan Şenol (3.2). Sources for 3.1: docs/final_report/12_references.md
(A*, NAMOA*, NSGA-II, Taşar & Karakaya), the official documentation pages named in the comments below (read on
16.12.2026), the abstract of Marzouqi & Jarvis (2006) on Cambridge Core, Crossref record of its DOI
(checked 16.12.2026), src/guvenli_rota/routing/astar.py, section 5.3. -->

This section has two parts. Section 3.1 covers route planning: the search algorithms we build on, comparable
route planners and GIS tools, and work on routes that stay out of sight. Section 3.2 covers visibility and
viewshed analysis and the comparable GIS tools.

## 3.1 Route planning and comparable route planners

### Search algorithms

**A\*.** Hart et al. (1968) introduced A\*. It finds a least-cost path in a graph, guided by a heuristic
estimate of the remaining cost. If the heuristic never overestimates, the path A\* returns is optimal. Our router
is A\* on the scene grid. Its heuristic is the straight-line distance times the smallest cost multiplier
(section 5.3).

**Terrain routing with A\*.** Taşar and Karakaya (2025) build on A\* to plan paths for unmanned vehicles in
complex terrain. Like our router, they plan on terrain rather than on a road network. Our router does not use
their extensions.

**Multi-objective search.** Our router adds slope and visibility into one cost with a fixed weight `w_vis`, so
each run gives one route. Two methods give a set of routes in which no route is better than another on every
criterion (a Pareto set):

- NAMOA\* (Mandow & Pérez de la Cruz, 2005) extends A\* to several cost criteria and returns the exact
  Pareto set.
- NSGA-II (Deb et al., 2002) is an evolutionary algorithm. It sorts a population of solutions by
  non-domination and returns an approximate Pareto set.

Both were in the proposal and are planned for Senior Design II (section 10).

<!-- 12_references.md, 12.1 (Hart et al., 1968; Taşar & Karakaya, 2025; Mandow & Pérez de la Cruz, 2005;
Deb et al., 2002); astar.py module docstring (heuristic); 04_requirements.md FR-2; 10_senior_design_2.md WP A. -->

### Road-network route planners

OSRM, GraphHopper and Valhalla are open-source route planners for OpenStreetMap road networks. All three
return a route between two points, and all three can return alternative routes.

- **OSRM** speeds up the search with Contraction Hierarchies or Multi-Level Dijkstra. Its car, bicycle and foot
  profiles are Lua scripts. They are applied when the OSM data is preprocessed, not at query time. A profile
  can read elevation data, but the car profile does not use it.
- **GraphHopper** offers Dijkstra, A\* and their bidirectional variants, with Contraction Hierarchies or
  landmarks as speed-up. Its custom models set the speed and priority of each road segment at query time.
  They can use the average slope of a segment, and they can block or penalise areas given as GeoJSON polygons.
- **Valhalla** computes the cost of each road segment at query time from costing options. The pedestrian and
  bicycle options include `use_hills`, and `exclude_polygons` avoids roads that cross given areas.

**What they lack for our problem.** All three search a road graph. Our routes cross open terrain, so the
search space is every passable cell of the scene. None of them has an observer model: an area can be blocked
or penalised as a whole, but no cost comes from who can see a place. Their costs are travel time or a
weighted time and distance, so they also give one route per request, not a Pareto set.

**What we took.** We used none of them. Their pedestrian and vehicle profiles show the kind of separation that
requirement R-2 asks for, which our router does not have yet (section 5.3).

<!-- OSRM: https://project-osrm.org/ (road networks, OSM, BSD-2-Clause);
https://github.com/Project-OSRM/osrm-backend (CH and MLD, alternatives=true);
https://github.com/Project-OSRM/osrm-backend/blob/master/docs/profiles.md (Lua profiles, used at preprocessing
"NOT at query time", elevation "not currently used in the car profile").
GraphHopper: https://github.com/graphhopper/graphhopper (Dijkstra, A*, bidirectional variants, CH by default,
alternative routes, Apache License 2.0); https://github.com/graphhopper/graphhopper/blob/master/docs/core/routing.md
(speed mode CH, hybrid mode landmarks, flexible mode); https://github.com/graphhopper/graphhopper/blob/master/docs/core/custom-models.md
(speed, priority, average_slope, areas, priority 0 blocks an area).
Valhalla: https://valhalla.github.io/valhalla/ (OSM, runtime costing, MIT License);
https://valhalla.github.io/valhalla/api/route/api-reference/ (costing models, use_hills, exclude_polygons,
alternates). R-2: 04_requirements.md. -->

### Least-cost path tools in GIS

GIS packages solve a problem closer to ours: a least-cost path across a raster.

- **GRASS GIS `r.cost`** builds a raster of the cumulative cost of reaching each cell from start points,
  over a cost raster. It moves in 8 directions by default, or 16 with the knight's move. It can stop at
  given points or at a maximum cost. `r.path` then follows the movement-direction raster back to trace the
  least-cost path.
- **GRASS GIS `r.walk`** works the same way, but its cost is walking time. The time comes from elevation with
  a formula based on Naismith's rule, with different costs for uphill, moderate downhill and steep downhill.
  A friction raster adds time per metre, scaled by a factor `lambda`. Its manual says the costs are computed
  with Dijkstra's algorithm.
- **ArcGIS Pro.** The Distance Accumulation tool builds the cumulative cost raster from a cost raster and
  barriers. It can add the true surface distance and vertical and horizontal factors, so slope can enter the
  cost. Optimal Path As Line then traces the path from that raster and its back-direction raster. The older
  Cost Distance tool is marked as deprecated. All three tools need the Spatial Analyst extension.

**What they lack for our problem.** Their cost raster can hold any value. A visibility layer could therefore
be passed as the cost or friction raster, and `r.walk` with `lambda` would then give a cost much like ours.
But the visibility layer has to be computed elsewhere, for example with a viewshed for each observer
(section 3.2). The tools do not check the route against ground truth, and they do not give a Pareto set. They
also need a GIS installation, so they cannot run inside our test suite in CI (section 5.0). ArcGIS Pro is
commercial software.

**What we took.** Our router uses the same idea: a per-cell cost times the distance moved, on 8 neighbours.
It differs in three ways:
- it searches from one start to one goal with A\*, instead of building the cost to every cell;
- it averages the cost of the two cells of a move (section 5.3);
- its slope cost is a simple multiplier, not a walking-time model like `r.walk`.

<!-- GRASS GIS 8.4 manual: https://grass.osgeo.org/grass84/manuals/r.cost.html (cumulative cost, 8 directions,
-k knight's move "16 directions", start/stop points, max_cost, outdir with r.path);
https://grass.osgeo.org/grass84/manuals/r.walk.html (elevation and friction inputs, Aitken 1977 / Langmuir 1984
"based on Naismith's rule", uphill / moderate downhill / steep downhill terms, lambda, "computed using
Dijkstra's algorithm"); https://grass.osgeo.org/grass84/manuals/r.path.html; licence GPL v2 or later:
https://github.com/OSGeo/grass/blob/main/COPYING. The 8.4 pages carry a banner that a newer manual exists.
ArcGIS Pro: https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/distance-accumulation.html
(cost raster, barriers, surface raster, vertical and horizontal factors, "Requires Spatial Analyst");
https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/optimal-path-as-line.html;
https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/cost-distance.html ("Legacy", "This
tool is deprecated"). r.cost's manual does not name its algorithm; it uses "a minimum heap". -->

### Planning routes that stay out of sight

Robotics has studied this problem as covert path planning. Marzouqi and Jarvis (2006) plan a stealthy path
for a mobile robot on a grid map of a cluttered environment. Each free cell gets a cost for the risk of being
seen by any hostile sentry. A distance transform then gives the least visibility-distance cost to the goal from
every cell, and the path follows the steepest descent from the start. The approach is tested in simulation and
on a robot, and can work with different levels of knowledge about the map and the sentries.

Our cost is built the same way: a per-cell visibility term added to a distance cost. Three things differ:
- **Terrain and observers.** Our scenes have terrain and buildings with heights. Each observer has a range,
  a field of view, an eye height and a day and night range (section 5.2).
- **Search.** We search one start-goal pair with A\* instead of building a cost field over the whole map.
- **Checking the cost.** We check the grid estimate of a route's visibility against ray-traced ground truth
  (section 8).

Like Marzouqi and Jarvis (2006), we give one route per run, not a Pareto set.

<!-- https://www.cambridge.org/core/journals/robotica/article/abs/new-visibilitybased-pathplanning-approach-for-covert-robotic-navigation/95C12DD934B68D590B1B44C329AA1026
(abstract only; full text not read): "grid-based environment map", "cost value at each free-space location that
presents the risk of being seen by any sentry", "distance transform", "steepest descent trajectory",
"simulated and physical experiments", "different levels of initial knowledge". Crossref record of
10.1017/S0263574706002931: Robotica 24(6), 759-773, 2006. -->

### Comparison

| System | Searches on | Cost | Observer visibility | Several criteria / Pareto set | Open source |
|---|---|---|---|---|---|
| OSRM | OSM road graph | Weight from a Lua profile, fixed at preprocessing | No | No (alternative routes) | Yes (BSD-2-Clause) |
| GraphHopper | OSM road graph | Custom model: speed and priority, can use average slope and polygon areas | No | No (alternative routes) | Yes (Apache 2.0) |
| Valhalla | OSM road graph | Costing options at query time, `use_hills`, excluded polygons | No | No (alternative routes) | Yes (MIT) |
| GRASS GIS `r.cost` | Raster | Any cost raster | No (a visibility raster could be the cost) | No | Yes (GPL v2+) |
| GRASS GIS `r.walk` | Raster | Walking time from elevation + `lambda` × friction raster | No (a visibility raster could be the friction) | No | Yes (GPL v2+) |
| ArcGIS Pro Distance Accumulation + Optimal Path As Line | Raster | Cost raster, surface distance, vertical and horizontal factors | No (a visibility raster could be the cost) | No | No (Spatial Analyst extension) |
| Marzouqi & Jarvis (2006) | Grid map | Distance + risk of being seen by sentries | Yes (sentries) | No | Not stated |
| This project | Scene grid (5-30 m) | Distance × (1 + slope / 10° + `w_vis` × observers that see the cell) | Yes: range, field of view, eye height, day/night; checked against ray tracing | No (planned for Senior Design II) | Code in the course repository; no licence file yet |

<!-- rows 1-7: the documentation and abstract cited in the comments above; last row: routing/astar.py,
routing/scene_route.py, visibility/observer.py, visibility/ground_truth.py, section 10; no LICENSE file in the
repository root on 16.12.2026. -->

<!-- REFERENCES for section 12:
Marzouqi, M. S., & Jarvis, R. A. (2006). New visibility-based path-planning approach for covert robotic
navigation. Robotica, 24(6), 759-773. https://doi.org/10.1017/S0263574706002931 [new; checked against Crossref
on 16.12.2026]

Already in 12.1: Hart et al. (1968); Mandow & Pérez de la Cruz (2005); Deb et al. (2002); Taşar & Karakaya (2025).

Software documentation (for 12.3, as project links):
OSRM, https://project-osrm.org/ and https://github.com/Project-OSRM/osrm-backend
GraphHopper, https://github.com/graphhopper/graphhopper
Valhalla, https://valhalla.github.io/valhalla/
GRASS GIS 8.4 manual (r.cost, r.walk, r.path), https://grass.osgeo.org/grass84/manuals/
ArcGIS Pro Spatial Analyst tool reference (Distance Accumulation, Optimal Path As Line, Cost Distance),
https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/
-->
