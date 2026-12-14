"""Build real-data scenes (docs/scene_format.md) from the common 30 m grid and OSM buildings.

Two variants per region:

- ``<prefix>_dem``: terrain.tif is the Copernicus DEM, which is a surface model (DSM) and already
  contains roofs and tree tops, so ``terrain_is_surface = true``. OSM buildings are written to
  obstacles.geojson (the planner uses them as blocked cells) but are not added to the surface.
- ``<prefix>_dem_buildings``: the DEM is replaced by an estimate of the ground under building cells
  (see :func:`ground_under_buildings`) and the OSM buildings are added back as prisms,
  ``terrain_is_surface = false``.

The OSM reader needs ``osmium`` and is imported lazily, so the rest of this module (height rules,
ground estimate, scene assembly) can be tested without it.
"""
import re

import numpy as np
from pyproj import Transformer
from shapely import set_precision, transform as transform_coords
from shapely.geometry import Polygon, box, mapping

from guvenli_rota.scene.core import FORMAT_VERSION, Scene

LEVEL_HEIGHT_M = 3.0
DEFAULT_HEIGHT_M = 6.0
MAX_HEIGHT_M = 300.0  # anything taller in this region is a tagging error
FEET_TO_M = 0.3048
HEIGHT_TAGS = ("height", "building:levels")

_NUMBER = re.compile(r"[-+]?\d+(?:[.,]\d+)?")


def _first_number(text):
    m = _NUMBER.search(text)
    return float(m.group().replace(",", ".")) if m else None


def parse_height(value):
    """Metres from an OSM ``height`` tag ("12", "12 m", "12,5", "40 ft", "40'"), or None if unusable."""
    if value is None:
        return None
    text = str(value).strip().lower()
    h = _first_number(text)
    if h is None:
        return None
    if "ft" in text or "'" in text or "feet" in text:
        h *= FEET_TO_M
    return h if 0 < h <= MAX_HEIGHT_M else None


def parse_levels(value):
    """Number of floors from ``building:levels`` ("3", "3.5", "2;3" -> 3), or None if unusable."""
    if value is None:
        return None
    numbers = [_first_number(part) for part in str(value).split(";")]
    numbers = [n for n in numbers if n is not None]
    if not numbers:
        return None
    levels = max(numbers)
    return levels if 0 < levels <= MAX_HEIGHT_M / LEVEL_HEIGHT_M else None


def building_height(tags):
    """(height_m, height_source) for one building from its OSM tags.

    Rule: a valid ``height`` tag wins (``osm_height``); else ``building:levels`` x 3 m (``osm_levels``);
    else 6 m (``default``). Values that cannot be parsed or are outside (0, 300] m are ignored.
    """
    h = parse_height(tags.get("height"))
    if h is not None:
        return h, "osm_height"
    levels = parse_levels(tags.get("building:levels"))
    if levels is not None:
        return levels * LEVEL_HEIGHT_M, "osm_levels"
    return DEFAULT_HEIGHT_M, "default"


def _osm_handler_class():
    import osmium

    class BuildingHandler(osmium.SimpleHandler):
        """Closed OSM ways tagged ``building`` that intersect one of the lon/lat boxes."""

        def __init__(self, boxes):
            super().__init__()
            self.boxes = boxes
            self.buildings = {name: [] for name in boxes}

        def way(self, way):
            if "building" not in way.tags or not way.is_closed():
                return
            points = [(node.lon, node.lat) for node in way.nodes if node.location.valid()]
            if len(points) < 4:
                return
            geometry = Polygon(points)
            if not geometry.is_valid:
                geometry = geometry.buffer(0)
            if geometry.is_empty:
                return
            tags = {k: way.tags.get(k) for k in HEIGHT_TAGS if k in way.tags}
            for name, region_box in self.boxes.items():
                if geometry.intersects(region_box):
                    self.buildings[name].append((geometry, tags))

    return BuildingHandler


def read_osm_buildings(pbf, regions):
    """{region name: [(lon/lat Polygon, height tags dict), ...]} from an OSM pbf (one pass for all regions)."""
    handler = _osm_handler_class()({name: box(*r["bbox"]) for name, r in regions.items()})
    handler.apply_file(str(pbf), locations=True)
    return handler.buildings


def buildings_to_grid(buildings, utm_bounds, crs="EPSG:32636"):
    """Project (lon/lat polygon, tags) pairs to ``crs``, clip to ``utm_bounds`` and add heights.

    Returns a list of dicts with ``geometry`` (shapely, in ``crs``), ``height_m`` and ``height_source``.
    Footprints that fall outside the box after projection are dropped.
    """
    to_utm = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    grid_box = box(*utm_bounds)
    out = []
    for geometry, tags in buildings:
        g = transform_coords(geometry, to_utm, interleaved=False).intersection(grid_box)
        if g.geom_type == "GeometryCollection":
            polys = [p for p in g.geoms if p.geom_type in ("Polygon", "MultiPolygon")]
            g = polys[0] if len(polys) == 1 else None
        if g is None or g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon") or g.area <= 0:
            continue
        height, source = building_height(tags)
        out.append({"geometry": g, "height_m": round(height, 2), "height_source": source})
    return out


def height_source_counts(buildings):
    """Rows (height_source, n_buildings, pct, median/min/max height) for the height source report."""
    rows = []
    n = len(buildings)
    for source in ("osm_height", "osm_levels", "default"):
        h = np.array([b["height_m"] for b in buildings if b["height_source"] == source])
        rows.append({
            "height_source": source,
            "n_buildings": int(h.size),
            "pct": round(100 * h.size / n, 2) if n else 0.0,
            "height_median_m": float(np.median(h)) if h.size else None,
            "height_min_m": float(h.min()) if h.size else None,
            "height_max_m": float(h.max()) if h.size else None,
        })
    return rows


def obstacle_features(buildings, precision_m=0.01):
    """GeoJSON features (kind=building) for Scene.obstacles, coordinates rounded to ``precision_m``."""
    return [{
        "type": "Feature",
        "geometry": mapping(set_precision(b["geometry"], precision_m)),
        "properties": {"kind": "building", "height_m": b["height_m"], "height_source": b["height_source"]},
    } for b in buildings]


def ground_under_buildings(dsm, building_mask, max_search_cells=100):
    """Estimate bare ground in building cells from the surrounding non-building DSM cells.

    Method: inverse-distance interpolation from the nearest non-building cells
    (``rasterio.fill.fillnodata``, the GDAL FillNodata algorithm), then capped at the original DSM
    so the ground is never above the surface. Non-building cells are returned unchanged.

    Why this and not "lowest neighbour": in Antalya the building cells form large connected blocks,
    so many building cells have no non-building neighbour at all, and on a slope the lowest neighbour
    puts the ground below the downhill edge of the block. Interpolation from the block's edge follows
    the slope across the block. Its limitation: the open cells next to buildings still hold some
    roof and tree height in a 30 m DSM, so the estimated ground can stay a few metres too high.
    """
    from rasterio.fill import fillnodata

    dsm = np.asarray(dsm, dtype=np.float32)
    building_mask = np.asarray(building_mask, dtype=bool)
    if not building_mask.any():
        return dsm.copy()
    if building_mask.all():
        raise ValueError("every cell is a building cell, there is no ground to interpolate from")
    filled = fillnodata(dsm.copy(), mask=(~building_mask).astype("uint8"),
                        max_search_distance=max_search_cells, smoothing_iterations=0)
    ground = np.where(building_mask, np.minimum(filled, dsm), dsm).astype(np.float32)
    return ground


def make_real_scenes(name_prefix, region_key, dem, transform, buildings, observers, tasks,
                     landcover=None, crs="EPSG:32636", notes=""):
    """The two real-scene variants as Scene objects: (``<prefix>_dem``, ``<prefix>_dem_buildings``).

    ``dem`` is the DSM on the grid given by the rasterio ``transform`` (square cells, north up),
    ``buildings`` the output of :func:`buildings_to_grid`.
    """
    res = float(transform.a)
    if not np.isclose(-transform.e, res):
        raise ValueError("grid cells must be square and north up")
    h, w = dem.shape
    meta = {
        "format_version": FORMAT_VERSION, "source": "real", "region": region_key, "seed": None,
        "crs": crs, "resolution_m": res, "width": w, "height": h,
        "origin": [float(transform.c), float(transform.f)],
    }
    obstacles = obstacle_features(buildings)
    dem_scene = Scene(
        meta=meta | {"name": f"{name_prefix}_dem", "terrain_is_surface": True,
                     "notes": f"Copernicus DEM GLO-30 as surface; OSM buildings as obstacles only. {notes}".strip()},
        terrain=dem, obstacles=obstacles, observers=observers, tasks=tasks, landcover=landcover)
    ground = ground_under_buildings(dem, dem_scene.obstacle_mask())
    bld_scene = Scene(
        meta=meta | {"name": f"{name_prefix}_dem_buildings", "terrain_is_surface": False,
                     "notes": ("Copernicus DEM with building cells replaced by an interpolated ground "
                               f"estimate; OSM buildings added as prisms. {notes}").strip()},
        terrain=ground, obstacles=obstacles, observers=observers, tasks=tasks, landcover=landcover)
    return dem_scene, bld_scene


# OSM road raster codes (scripts/build_grid.py) that a car can drive on: motorway/trunk (1), primary (2),
# secondary (3), tertiary (4), residential/unclassified/living_street/service/road (5).
# Tracks (6), paths and footways (7) and other ways (8) are left out.
VEHICLE_ROAD_CODES = (1, 2, 3, 4, 5)


def generate_tasks(allowed, road_codes, mix, seed, min_distance_cells, first_id=1, max_tries=1000):
    """Seeded start/goal cells for tasks on a real-scene grid.

    Rule, applied to the tasks in ``mix`` order with one ``numpy.random.default_rng(seed)``:

    - pedestrian endpoints are drawn uniformly from ``allowed`` cells (the caller passes the cells
      that are outside buildings and passable in every scene variant);
    - vehicle endpoints are drawn uniformly from ``allowed`` cells whose ``road_codes`` value is in
      :data:`VEHICLE_ROAD_CODES`, i.e. on an OSM road a car can use;
    - the goal lies in the same 4-connected region of ``allowed`` as the start, so a route exists,
      and at least ``min_distance_cells`` from it in a straight line, so routes cross the region;
    - if no goal fits, a new start is drawn (at most ``max_tries`` times, then ``ValueError``).

    Args:
        allowed: (H, W) bool array of cells a task point may use.
        road_codes: (H, W) integer OSM road raster on the same grid (0 = no road).
        mix: sequence of ``(mode, time)`` pairs, ``mode`` in {"pedestrian", "vehicle"},
            ``time`` in {"day", "night"}; one task per pair.
        seed: integer seed; the same inputs and seed give the same tasks.
        min_distance_cells: smallest straight-line start-goal distance, in cells.
        first_id: number of the first task id (``T<first_id>``).

    Returns:
        list of ``(id, (row, col) start, (row, col) goal, mode, time)``.
    """
    from scipy import ndimage

    allowed = np.asarray(allowed, dtype=bool)
    road_codes = np.asarray(road_codes)
    if allowed.shape != road_codes.shape:
        raise ValueError(f"allowed {allowed.shape} and road_codes {road_codes.shape} differ in shape")
    labels, _ = ndimage.label(allowed)  # 4-connected regions
    candidates = {
        "pedestrian": np.argwhere(allowed),
        "vehicle": np.argwhere(allowed & np.isin(road_codes, VEHICLE_ROAD_CODES)),
    }
    rng = np.random.default_rng(seed)
    tasks = []
    for i, (mode, time) in enumerate(mix):
        if mode not in candidates:
            raise ValueError(f"unknown mode {mode!r}")
        if time not in ("day", "night"):
            raise ValueError(f"unknown time {time!r}")
        cells = candidates[mode]
        if len(cells) == 0:
            raise ValueError(f"no candidate cells for {mode} tasks")
        cell_labels = labels[cells[:, 0], cells[:, 1]]
        for _ in range(max_tries):
            start = cells[rng.integers(len(cells))]
            dist = np.hypot(*(cells - start).T)
            ok = np.flatnonzero((cell_labels == labels[tuple(start)]) & (dist >= min_distance_cells))
            if len(ok):
                goal = cells[ok[rng.integers(len(ok))]]
                break
        else:
            raise ValueError(f"no {mode} start/goal pair at least {min_distance_cells} cells apart "
                             f"after {max_tries} tries")
        tasks.append((f"T{first_id + i}", (int(start[0]), int(start[1])), (int(goal[0]), int(goal[1])),
                      mode, time))
    return tasks


TASK_TABLE_FIELDS = ("id", "mode", "time", "start_row", "start_col", "goal_row", "goal_col", "distance_m",
                     "source")


def write_task_table(path, tasks, resolution_m, sources):
    """Write tasks ``(id, (row, col) start, (row, col) goal, mode, time)`` as a CSV task table.

    ``sources`` maps each task id to a short note on where its cells came from (e.g. "hand-picked").
    The table is committed, so every machine builds the scenes with the same task cells.
    """
    import csv

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TASK_TABLE_FIELDS, lineterminator="\n")
        writer.writeheader()
        for tid, (sr, sc), (gr, gc), mode, time in tasks:
            writer.writerow({"id": tid, "mode": mode, "time": time, "start_row": sr, "start_col": sc,
                             "goal_row": gr, "goal_col": gc,
                             "distance_m": round(resolution_m * float(np.hypot(gr - sr, gc - sc)), 1),
                             "source": sources[tid]})


def read_task_table(path, shape=None):
    """Tasks ``(id, (row, col) start, (row, col) goal, mode, time)`` from a table written by
    :func:`write_task_table`. Raises ``ValueError`` naming the row and column of the first problem:
    missing columns, unknown mode or time, duplicate id, or (with ``shape``) a cell outside the grid."""
    import csv

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in TASK_TABLE_FIELDS[:7] if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns {missing}")
        rows = list(reader)
    tasks, seen = [], set()
    for i, row in enumerate(rows, start=2):  # line 1 is the header
        where = f"{path}, line {i}"
        tid = row["id"]
        if tid in seen:
            raise ValueError(f"{where}: duplicate task id {tid!r}")
        seen.add(tid)
        if row["mode"] not in ("pedestrian", "vehicle"):
            raise ValueError(f"{where}: unknown mode {row['mode']!r}")
        if row["time"] not in ("day", "night"):
            raise ValueError(f"{where}: unknown time {row['time']!r}")
        try:
            start = (int(row["start_row"]), int(row["start_col"]))
            goal = (int(row["goal_row"]), int(row["goal_col"]))
        except ValueError as err:
            raise ValueError(f"{where}: cell is not an integer ({err})") from None
        if shape is not None:
            for name, (r, c) in (("start", start), ("goal", goal)):
                if not (0 <= r < shape[0] and 0 <= c < shape[1]):
                    raise ValueError(f"{where}: {name} cell {(r, c)} is outside the {shape} grid")
        tasks.append((tid, start, goal, row["mode"], row["time"]))
    if not tasks:
        raise ValueError(f"{path}: no tasks")
    return tasks
