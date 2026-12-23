## 3.2 Visibility, viewshed and comparable GIS tools

<!-- Owner: Furkan Şenol. Sources: Crossref-verified journal publications (listed in the REFERENCES comment at the
end of this file); official documentation of GRASS GIS r.viewshed
(https://grass.osgeo.org/grass-stable/manuals/r.viewshed.html), QGIS Visibility Analysis plugin
(https://landscapearchaeology.org/qgis-visibility-analysis-manual/ and
https://plugins.qgis.org/plugins/ViewshedAnalysis/), and ArcGIS Pro Viewshed / Geodesic Viewshed
(https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/viewshed.html and
https://doc.esri.com/en/arcgis-pro/latest/tool-reference/3d-analyst/viewshed-2.html);
docs/final_report/05_0_architecture.md (Technology choices). -->

### Viewshed algorithms on elevation grids

A viewshed over a raster digital elevation model (DEM) marks every cell that has an unobstructed line of sight
from a viewpoint. Classic grid algorithms trade exactness for speed (De Floriani & Magillo, 2003; Izraelevitz,
2003):

- **R3** casts an independent line of sight from the observer to every target cell and tests every grid line
  intersection along the segment. It is the standard accuracy baseline on a raster grid, at the cost of
  `O(n^2)` time for an `n x n` grid (De Floriani & Magillo, 2003; Izraelevitz, 2003).
- **R2** reduces work by casting rays only to the cells on the grid boundary and evaluating interior cells as
  those rays pass near them, running in `O(n^2)` operations with far fewer line-of-sight traces than R3 while
  staying close to R3 in accuracy (De Floriani & Magillo, 2003; Izraelevitz, 2003).
- **XDraw** works outward from the observer in concentric rings, estimating the horizon height of each cell from
  two already-computed neighbours in the previous ring. It is much faster than R3 and R2, at the cost of
  accumulated approximation error along the wavefront; Izraelevitz (2003) extended XDraw with a reference-plane
  formulation to reduce that error.
- **Sweep-line algorithms** rotate a radial half-line 360° around the observer and maintain the terrain profile
  along the active ray in a balanced search tree, computing the viewshed in `O(n^2 log n)` time (De Floriani &
  Magillo, 2003). Haverkort, Toma, and Zhuang (2009) adapted this sweep strategy to external memory so very
  large DEMs can be processed with minimal disk I/O; their algorithm underlies GRASS GIS `r.viewshed`.

Our own `line_of_sight` module (section 5.2) follows the R3 idea—testing an independent bilinearly interpolated
profile to each target cell within `max_range`—vectorised in NumPy chunks so it stays simple and exact on our
scene grids.

### DEM resolution, DEM error and probabilistic viewsheds

Binary viewsheds on raster grids are sensitive to both the algorithm and the input elevation data, which is the
background for hypothesis H4 (section 2.3):

- **Algorithm and implementation differences.** Fisher (1993) showed that different GIS viewshed
  implementations produce noticeably different visible areas on the same DEM because of how they interpolate
  intervening elevations and represent observer and target offsets, and argued against treating a single binary
  viewshed as exact ground truth.
- **DEM resolution and data accuracy.** Generalising a DEM to a coarser resolution alters viewshed extent
  systematically (Fisher, 1996). Riggs and Dean (2007) found that even small elevation errors and coarser grid
  resolutions account for large discrepancies between predicted and field-surveyed viewsheds. Later studies
  comparing digital viewsheds against field or high-resolution references confirmed that coarse elevation models
  and missing surface features—such as buildings and vegetation—cause digital viewsheds to overestimate the
  visible area (Klouček, Lagner, & Šímová, 2015; Lagner, Klouček, & Šímová, 2018). This matches our H4 result
  at 30 m, where small buildings miss cell centres and the grid overstates visibility (section 8.6).
- **Probabilistic and fuzzy viewsheds.** Because DEM errors make binary visibility brittle, Fisher (1993) and
  later work introduced probable viewsheds (Monte Carlo elevation perturbations giving a probability of
  visibility per cell) and fuzzy viewsheds (graded visibility decaying with distance or atmospheric clarity).
  Leenders, van Oijen, Lindelauf, and Cule (2025) review how probable and fuzzy viewsheds are used in observer
  location problems. Our Senior Design I model remains binary, and distance-dependent detection probability is
  left to Senior Design II (section 10.2).

### Comparable GIS viewshed tools

General-purpose GIS packages already provide mature viewshed tools. We reviewed three widely used ones from
their official documentation before deciding to write our own Python visibility module (section 5.0, "Technology
choices"):

- **GRASS GIS `r.viewshed`** (Haverkort et al., 2009). Computes the viewshed of a single viewpoint
  (`coordinates`) on an elevation raster using the sweep-line algorithm, with optional internal or external
  memory mode (`memory`). Official options include `observer_elevation` (default 1.75 m), `target_elevation`
  (default 0.0 m), `max_distance`, horizontal sector `direction_range=min,max`, Earth curvature (`-c`), and
  atmospheric refraction (`-r`, `refraction_coeff`). Outputs are a raster of vertical viewing angles, a binary
  raster (`-b`), or elevation difference (`-e`). It is open source (GPL), fast on huge rasters, and scriptable
  from Python (`grass.script` / `grass.tools`). For our project, however, it evaluates one observer per call
  (no built-in weighted multi-observer cost layer or day/night profile switching), has no connection to route
  search, and requires a GRASS GIS installation that is not part of our lightweight Python CI environment.
  <!-- https://grass.osgeo.org/grass-stable/manuals/r.viewshed.html -->
- **QGIS Visibility Analysis plugin** (Čučković, 2016). An open-source (GPL) QGIS Processing plugin that takes
  a DEM raster and a vector layer of viewpoints prepared by `Create viewpoints`. Per-observer attributes set
  `observer height`, `target height`, maximum `radius of analysis`, optional `inner radius`, horizontal
  `azimuth start/stop`, and vertical `upper/lower angle`, with optional Earth curvature and refraction. It
  produces binary viewsheds, cumulative viewsheds (combining multiple observers by addition, minimum or
  maximum), depth below horizon, horizon edges, intervisibility networks, and total visibility indices. Like
  `r.viewshed`, it is built for standalone landscape analysis inside QGIS (requiring QGIS core and PyQt
  libraries), is not linked to path planning, has no day/night observer switching or vector-prism ground truth,
  and cannot run directly inside our headless Python test suite.
  <!-- https://landscapearchaeology.org/qgis-visibility-analysis-manual/ ;
  https://plugins.qgis.org/plugins/ViewshedAnalysis/ -->
- **ArcGIS Pro Viewshed and Geodesic Viewshed (Viewshed 2).** ArcGIS Pro offers the classic Spatial Analyst
  `Viewshed` tool (local horizon test over a surface raster from point or polyline observers, with an optional
  Above Ground Level raster) and the newer `Geodesic Viewshed` tool (historically `Viewshed 2`), which
  transforms the elevation surface into geocentric 3-D coordinates and casts independent sight lines to cell
  centres, with optional GPU acceleration. `Geodesic Viewshed` accepts constant or per-observer field values for
  observer elevation, observer offset, surface offset, inner and outer radius, horizontal start/end angles
  (0–360° clockwise from north), and vertical upper/lower angles (−90° to +90°), outputting either observer
  count (`Frequency`) or observer identity (`Observers`). It is proprietary and requires a commercial ArcGIS Pro
  and Spatial Analyst or 3D Analyst licence, so it does not fit an open-source, CI-tested pipeline, and it is
  not coupled to a visibility-aware route planner or a vector-prism ground-truth benchmark.
  <!-- https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/viewshed.html ;
  https://doc.esri.com/en/arcgis-pro/latest/tool-reference/3d-analyst/viewshed-2.html -->

**Why we wrote our own visibility module.** Consistent with the technology choices in section 5.0, our pipeline
needs a visibility layer that reads our shared scene format directly, supports per-observer eye height, day and
night range, horizontal field of view, heading, optional observer weights and obstacle-cell zeroing as NumPy
arrays, feeds straight into A*, and runs inside GitHub Actions CI using only standard Python packages. Writing
both the grid viewshed and the 3-D vector-prism ray tracer inside `guvenli_rota` also lets us measure grid
resolution error (H4) directly under controlled conditions.

### Comparison

| Tool or method | Input | Observer settings (range, angle, height) | Output | Linked to routing? | Open source |
|---|---|---|---|---|---|
| GRASS GIS `r.viewshed` | Elevation raster + 1 observer coordinate per call | `max_distance`, `direction_range`, `observer_elevation`, `target_elevation`, curvature/refraction | Binary, viewing angle, or elevation-difference raster | No | Yes (GPL) |
| QGIS Visibility Analysis plugin | DEM raster + observer point layer | `radius`, `inner radius`, `azimuth start/stop`, vertical angles, `observer height`, `target height`, curvature/refraction | Binary or cumulative viewshed raster, depth below horizon, horizon, intervisibility network | No | Yes (GPL) |
| ArcGIS Pro `Viewshed` / `Geodesic Viewshed` (`Viewshed 2`) | Surface raster + point or polyline observer layer | Inner/outer radius, horizontal and vertical scan angles, observer elevation/offset, surface offset | Frequency or observer-ID raster, optional AGL raster | No | No (proprietary) |
| **This project** | Shared scene (`terrain.tif`, `obstacles.geojson`, `observers.json`) | Per-observer `range_day_m`/`range_night_m`, `fov_deg`, `heading_deg`, `eye_height_m`, `target_height` (1.7 m), optional weights | Weighted multi-observer cost grid for A* + 3-D vector-prism ray-traced ground truth | Yes (weighted A*, section 5.3) | Yes (Python package) |

<!-- REFERENCES for section 12:
Čučković, Z. (2016). Advanced viewshed analysis: A Quantum GIS plug-in for the analysis of visual landscapes. *The Journal of Open Source Software, 1*(4), 32. https://doi.org/10.21105/joss.00032
De Floriani, L., & Magillo, P. (2003). Algorithms for visibility computation on terrains: A survey. *Environment and Planning B: Planning and Design, 30*(5), 709-728. https://doi.org/10.1068/b12979
Fisher, P. F. (1993). Algorithm and implementation uncertainty in viewshed analysis. *International Journal of Geographical Information Systems, 7*(4), 331-347. https://doi.org/10.1080/02693799308901965
Fisher, P. (1996). Propagating effects of database generalization on the viewshed. *Transactions in GIS, 1*(2), 69-81. https://doi.org/10.1111/j.1467-9671.1996.tb00035.x
Haverkort, H., Toma, L., & Zhuang, Y. (2009). Computing visibility on terrains in external memory. *ACM Journal of Experimental Algorithmics, 13*. https://doi.org/10.1145/1412228.1412233
Izraelevitz, D. (2003). A fast algorithm for approximate viewshed computation. *Photogrammetric Engineering & Remote Sensing, 69*(7), 767-774. https://doi.org/10.14358/PERS.69.7.767
Klouček, T., Lagner, O., & Šímová, P. (2015). How does data accuracy influence the reliability of digital viewshed models? A case study with wind turbines. *Applied Geography, 64*, 46-54. https://doi.org/10.1016/j.apgeog.2015.09.005
Lagner, O., Klouček, T., & Šímová, P. (2018). Impact of input data (in)accuracy on overestimation of visible area in digital viewshed models. *PeerJ, 6*, e4835. https://doi.org/10.7717/peerj.4835
Leenders, N., van Oijen, J., Lindelauf, R., & Cule, B. (2025). Uncertainty in visibility: A scoping review of the probable and fuzzy viewshed for observer location optimization. *International Journal of Geographical Information Science, 40*(7), 1993-2022. https://doi.org/10.1080/13658816.2025.2581833
Riggs, P. D., & Dean, D. J. (2007). An investigation into the causes of errors and inconsistencies in predicted viewsheds. *Transactions in GIS, 11*(2), 175-196. https://doi.org/10.1111/j.1467-9671.2007.01040.x
GRASS Development Team. (2026). *r.viewshed — GRASS GIS manual*. https://grass.osgeo.org/grass-stable/manuals/r.viewshed.html
Čučković, Z. (2026). *QGIS Visibility Analysis plugin manual*. https://landscapearchaeology.org/qgis-visibility-analysis-manual/
Esri. (2026). *Geodesic Viewshed (3D Analyst Tools) — ArcGIS Pro documentation*. https://doc.esri.com/en/arcgis-pro/latest/tool-reference/3d-analyst/viewshed-2.html
Esri. (2026). *Viewshed (Spatial Analyst Tools) — ArcGIS Pro documentation*. https://doc.esri.com/en/arcgis-pro/latest/tool-reference/spatial-analyst/viewshed.html
-->
