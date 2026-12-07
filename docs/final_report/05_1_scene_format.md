## 5.1 Scene format

<!-- Owner: Özkan Damdelen. Sources: docs/scene_format.md (format v0.1), src/guvenli_rota/scene/core.py,
tests/test_scene.py, src/guvenli_rota/scene/synthetic.py, data/scenes/antalya_dem*/scene.json (local),
git log of docs/scene_format.md. -->

Every test case reaches the planner through one scene format, whether it was generated or built from real
data. The synthetic generator and the real-data converter both write it. The planner, the visibility module
and the evaluation scripts only read it, so they do not need to know where a scene came from. This is what lets
the same code run in both environments (RQ3).

### Folder layout

A scene is one folder:

| File | Content | Required |
|---|---|---|
| `scene.json` | Metadata: name, source, seed, CRS, resolution, width, height, origin, `terrain_is_surface` | yes |
| `terrain.tif` | Ground elevation in metres, float32 GeoTIFF | yes |
| `obstacles.geojson` | Buildings, vehicles and trees as footprint polygons, each with a height | yes, may be empty |
| `observers.json` | Observers: position, eye height, day and night range, field of view, heading | yes, may be empty |
| `tasks.json` | Start and goal points, each with a mode (pedestrian or vehicle) and a time (day or night) | yes, at least one |
| `landcover.tif` | ESA WorldCover classes on the same grid | no, real scenes only |

All scenes use EPSG:32636 (UTM zone 36N), so every distance is in metres. Real scenes use real UTM
coordinates. Synthetic scenes use the same CRS with a local origin.

### Terrain and surface

Line of sight is computed on a surface that includes everything that blocks the view, not on bare ground.
How that surface is built depends on the terrain source, and `scene.json` records this in
`terrain_is_surface`:

- **Bare-ground terrain** (`terrain_is_surface = false`, synthetic scenes): the surface is the terrain plus the
  rasterised obstacle heights. Where obstacles overlap in a cell, the tallest one counts.
- **Surface-model terrain** (`terrain_is_surface = true`): the Copernicus DEM is a digital surface model and
  already contains building and tree tops, so the surface is the terrain alone. Adding the OSM buildings on top
  would count them twice.

For Antalya the converter writes two variants so the two cases can be compared:
- `antalya_dem`: the DEM as the surface, with OSM buildings as obstacles only.
- `antalya_dem_buildings`: building cells in the DEM replaced by an interpolated ground estimate, then the OSM
  buildings added as prisms.

<!-- data/scenes/antalya_dem/scene.json and antalya_dem_buildings/scene.json, field "notes" -->

### From polygons to cells

Obstacles are stored as polygons, but routing and the grid visibility model work on cells. A cell counts as
covered by an obstacle when its centre lies inside the footprint (`obstacle_mask()`). A footprint that touches
a cell without covering its centre is not rasterised. This rule is simple and the same at every resolution,
but it has a cost. A building smaller than a cell can miss every cell centre and disappear from a coarse grid.
The planner then treats that ground as open and visible. This is one of the grid errors that H4 measures
(section 8). The ray-traced ground truth does not have this problem, because it uses the polygons themselves
(section 5.2).

### Validation

`Scene.load` checks a folder before anything uses it, and every error names the file and the field. Examples:

- **`scene.json`:**
  - a missing required field;
  - an unsupported `format_version`;
  - a real scene without a `region`;
  - a synthetic scene without a seed.
- **Rasters:** a raster whose size does not match `width` and `height` in `scene.json`.
- **`obstacles.geojson`:**
  - an obstacle that is not a polygon, or has an unknown `kind` or `height_source`;
  - an obstacle entirely outside the scene. One that is only partly outside gives a warning, and only the part
    inside is used.
- **Observers and tasks:**
  - an observer outside the scene;
  - a task whose start or goal is outside the scene;
  - an unknown `mode` or `time`.

`tests/test_scene.py` covers each of these cases. It also covers:
- a save-and-load round trip;
- the cell-centre rule;
- both surface rules;
- the conversion between world coordinates and cells.

### Synthetic scenes at several resolutions

The experiments compare the same scene at 5, 10 and 30 m. For that comparison to be fair, only the grid may
change between resolutions. The generator therefore places obstacles, observers and tasks on a 5 m base grid
and reuses them at every resolution of a seed. Only the terrain changes: the coarser terrain is the block
mean of the 5 m terrain. The experiment script
checks this before planning and stops with an error if two resolutions of a seed differ. Scenes are rebuilt
from their seed whenever they are needed and are not stored in git.

<!-- scene/synthetic.py: BASE_RESOLUTION_M = 5, block_mean in make_scene; tests/test_synthetic.py::test_make_scene_is_the_same_world_at_every_resolution;
scripts/exp_visibility.py: check_same_points -->

### Versioning

The current format is version 0.1. A change to the format goes through its own pull request. That pull request
updates `docs/scene_format.md` and `format_version`, and the team is told before the change. Since the
format was written (19.11.2026), its fields have not changed: the synthetic generator, the Antalya converter, the
visibility module, the router, the demo and the experiment have all used it as it is.
