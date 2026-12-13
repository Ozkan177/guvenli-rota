"""Build the two Antalya real-data scenes and the building height report.

Usage: PYTHONPATH=src python scripts/build_real_scene.py [--regenerate-tasks]
Inputs:  data/raw/osm/turkey-261001.osm.pbf, data/processed/antalya_periurban/{dem,landcover,roads}.tif
Outputs: data/scenes/antalya_dem/, data/scenes/antalya_dem_buildings/
         reports/checks/real_scene_antalya_tasks.csv  (the 20 tasks; read if present, see below)
         reports/checks/real_scene_antalya.csv        (buildings per height source)
         reports/checks/real_scene_antalya_scene.csv  (building cell share, ground estimate)
         reports/figures/real_scene_antalya.png

Tasks (20): T1-T5 are hand-picked cells (row, col) on the 30 m grid: start and goal lie near
opposite edges of the region, so every route crosses the city, and none is a building cell. The
observers below were placed for these five tasks, so they are kept as they are.
T6-T20 come from converter.generate_tasks with TASK_SEED (P5b): endpoints outside buildings and
passable (slope <= 30 deg) in both scene variants, vehicle endpoints on an OSM car road (road codes
1-5 of scripts/build_grid.py), start and goal in the same connected region and at least
MIN_TASK_DISTANCE_M apart. TASK_MIX makes 5 tasks for each of pedestrian/vehicle x day/night over
all 20. The planner does not use the mode yet: vehicle tasks are routed like pedestrian ones.
The task cells are kept in the committed table reports/checks/real_scene_antalya_tasks.csv. If it
exists, the tasks are read from it and the generator is not run, so every machine builds the same
tasks.json. This matters because the generator draws from the local roads.tif, which can differ by a
few cells between machines (built with other library versions), and one changed candidate cell moves
every later draw. --regenerate-tasks runs the generator and rewrites the table. When the tasks are
read from the table, a vehicle point that is off a car road in the local roads.tif is only reported.

Observer cells were chosen from the fastest routes (w_vis = 0, scene_route.plan_task) of these tasks
on antalya_dem_buildings, with observer_viewshed in daylight (Task 11b, 08.12.2026):
- G1 candidates (10 m tower, 3000 m day range): non-building cells on the southern rim of the
  travertine plateau, i.e. DEM >= 150 m with a cell at least 40 m lower within 10 cells to the
  south/east (rows 100-214, cols 90-229, every 3rd cell; 496 candidates).
- G2/G3 candidates (1.7 m, 1500 m day range): non-building OSM road cells below 150 m that lie
  within 3 cells of a fastest route (306 candidates).
- Each candidate was ranked by the share of the fastest routes (1 m samples) it sees; the best
  combinations of the top candidates were then compared as a trio, and the trio that sees the most
  of the routes was kept: 19.7 % of the cells and 45.5 % of the fastest routes together, with at
  least 21 % of every task's route visible. The previous trio (G1 on the plateau tip at (185, 170),
  G2/G3 in the city centre) saw 3.9 % of the cells and 0.7 % of the routes, because the plateau
  hides the city from the old tower position and streets inside dense blocks see little.
- Every point is a non-building cell (checked below, the script stops otherwise).
"""
import numpy as np
import pandas as pd
import rasterio

from guvenli_rota.common import DATA, PROCESSED, RAW, REPORTS, load_regions
from guvenli_rota.routing.astar import passable_mask
from guvenli_rota.scene.converter import (VEHICLE_ROAD_CODES, buildings_to_grid, generate_tasks,
                                          height_source_counts, make_real_scenes, read_osm_buildings,
                                          read_task_table, write_task_table)
from guvenli_rota.scene.synthetic import slope_deg

REGION = "antalya_periurban"
PREFIX = "antalya"
PBF = RAW / "osm" / "turkey-261001.osm.pbf"
OUT = DATA / "scenes"
TASKS_CSV = REPORTS / "checks" / "real_scene_antalya_tasks.csv"

# id, (row, col), eye height, day range, night range, note
OBSERVERS = [
    ("G1", (202, 183), 10.0, 3000.0, 600.0, "10 m tower on the southern plateau rim above the city, 201 m DEM"),
    ("G2", (215, 106), 1.7, 1500.0, 300.0, "on a road at the western foot of the plateau, near T3 and T5"),
    ("G3", (69, 262), 1.7, 1500.0, 300.0, "on a road in the north-east, near T2 and T4"),
]
# id, start (row, col), goal (row, col), time
TASKS = [
    ("T1", (290, 10), (290, 323), "day"),     # west -> east across the southern city
    ("T2", (10, 250), (323, 250), "day"),     # north -> south along the eastern part
    ("T3", (60, 60), (300, 200), "day"),      # plateau -> city, down the escarpment
    ("T4", (318, 21), (15, 320), "day"),      # south-west -> north-east diagonal
    ("T5", (150, 5), (200, 325), "night"),    # west -> east below the plateau, at night
]
# generated tasks T6-T20 (P5b): with T1-T5 this gives 5 tasks per mode x time
TASK_SEED = 0
MIN_TASK_DISTANCE_M = 3000.0
TASK_MIX = ([("pedestrian", "day")] + [("pedestrian", "night")] * 4
            + [("vehicle", "day")] * 5 + [("vehicle", "night")] * 5)


def cell_xy(transform, rc):
    r, c = rc
    x, y = transform * (c + 0.5, r + 0.5)
    return round(float(x), 2), round(float(y), 2)


def check_points(mask, allowed, tasks, roads, strict_roads=True):
    """Stop if an observer is in a building, or a task point is in a building or impassable.

    A vehicle point off a car road in the local roads.tif stops the build with ``strict_roads`` (freshly
    generated tasks) and is only reported otherwise (tasks read from the committed table)."""
    for oid, rc, *_ in OBSERVERS:
        assert not mask[rc], f"observer {oid} at cell {rc} is inside a building"
    for tid, start, goal, mode, _ in tasks:
        for name, rc in (("start", start), ("goal", goal)):
            assert not mask[rc], f"task {tid} {name} at cell {rc} is inside a building"
            assert allowed[rc], f"task {tid} {name} at cell {rc} is impassable"
            if mode == "vehicle" and roads[rc] not in VEHICLE_ROAD_CODES:
                msg = f"vehicle task {tid} {name} at cell {rc} is off a car road in the local roads.tif"
                assert not strict_roads, msg
                print(f"note: {msg} (road code {int(roads[rc])}); kept from {TASKS_CSV.name}")


def scene_tasks(transform, tasks):
    return [{"id": tid, "start": list(cell_xy(transform, s)), "goal": list(cell_xy(transform, g)),
             "mode": mode, "time": time} for tid, s, g, mode, time in tasks]


def plot(dem_scene, bld_scene, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource

    x0, y0 = dem_scene.meta["origin"]
    h, w = dem_scene.shape
    res = dem_scene.resolution
    extent = (x0, x0 + w * res, y0 - h * res, y0)
    mask = dem_scene.obstacle_mask()
    lowered = dem_scene.terrain - bld_scene.terrain

    fig, axes = plt.subplots(1, 2, figsize=(15, 7))
    ax = axes[0]
    shade = LightSource(azdeg=315, altdeg=45).hillshade(dem_scene.terrain, dx=res, dy=res, vert_exag=2)
    ax.imshow(shade, cmap="gray", extent=extent)
    ax.imshow(np.ma.masked_where(~mask, mask), cmap="autumn", alpha=0.6, extent=extent)
    for o in dem_scene.observers:
        ax.plot(o["x"], o["y"], "^", ms=11, mec="k", mfc="cyan" if o["eye_height_m"] > 2 else "lime")
        ax.annotate(o["id"], (o["x"], o["y"]), xytext=(5, 5), textcoords="offset points", weight="bold")
    for t in dem_scene.tasks:
        (sx, sy), (gx, gy) = t["start"], t["goal"]
        color = "magenta" if t["mode"] == "vehicle" else "blue"
        ax.annotate("", (gx, gy), (sx, sy), arrowprops=dict(arrowstyle="->", color=color,
                                                            ls="--" if t["time"] == "night" else "-"))
        ax.annotate(t["id"], (sx, sy), xytext=(3, 3), textcoords="offset points", color=color, fontsize=7)
    ax.set_title("antalya: DEM hillshade, OSM building cells (orange), observers (cyan = 10 m tower,\n"
                 "green = 1.7 m), tasks (blue = pedestrian, magenta = vehicle, dashed = night)")
    ax = axes[1]
    im = ax.imshow(np.ma.masked_where(~mask, lowered), cmap="viridis", extent=extent)
    fig.colorbar(im, ax=ax, label="DEM - estimated ground (m)")
    ax.set_title("antalya_dem_buildings: terrain lowered under building cells")
    for a in axes:
        a.set_xlabel("x (m, EPSG:32636)")
        a.set_ylabel("y (m)")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def load_tasks(allowed, roads, res, regenerate=False):
    """The 20 tasks: from TASKS_CSV if it exists (unless ``regenerate``), else hand-picked + generated.

    Returns ``(tasks, from_table)``."""
    hand = [(tid, s, g, "pedestrian", time) for tid, s, g, time in TASKS]
    if TASKS_CSV.exists() and not regenerate:
        tasks = read_task_table(TASKS_CSV, shape=allowed.shape)
        if tasks[:len(hand)] != hand:
            raise SystemExit(f"{TASKS_CSV}: T1-T{len(hand)} differ from TASKS in this script; "
                             "fix one of them or run with --regenerate-tasks")
        print(f"tasks: {len(tasks)} read from {TASKS_CSV}")
        return tasks, True
    generated = generate_tasks(allowed, roads, TASK_MIX, TASK_SEED, MIN_TASK_DISTANCE_M / res,
                               first_id=len(hand) + 1)
    tasks = hand + generated
    sources = {t[0]: "hand-picked" for t in hand} | {t[0]: f"generate_tasks seed {TASK_SEED}" for t in generated}
    TASKS_CSV.parent.mkdir(parents=True, exist_ok=True)
    write_task_table(TASKS_CSV, tasks, res, sources)
    print(f"tasks: {len(hand)} hand-picked + {len(generated)} generated (seed {TASK_SEED}), wrote {TASKS_CSV}")
    return tasks, False


def main():
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--regenerate-tasks", action="store_true",
                    help=f"run the task generator and rewrite {TASKS_CSV.name} instead of reading it")
    args = ap.parse_args()
    if not PBF.exists():
        raise FileNotFoundError(f"Missing Geofabrik extract: {PBF}. Run scripts/download_osm.py first.")
    region = load_regions()[REGION]

    raw = read_osm_buildings(PBF, {REGION: region})[REGION]
    buildings = buildings_to_grid(raw, region["utm_bounds"])
    print(f"{REGION}: {len(raw)} OSM buildings in the lon/lat box, {len(buildings)} inside the UTM grid")

    heights = pd.DataFrame(height_source_counts(buildings))
    heights.insert(0, "region", REGION)
    (REPORTS / "checks").mkdir(parents=True, exist_ok=True)
    heights.to_csv(REPORTS / "checks" / "real_scene_antalya.csv", index=False)
    print(heights.to_string(index=False))

    with rasterio.open(PROCESSED / REGION / "dem.tif") as src:
        dem, transform = src.read(1), src.transform
    with rasterio.open(PROCESSED / REGION / "landcover.tif") as src:
        assert src.transform == transform and src.shape == dem.shape, "landcover grid differs from DEM grid"
        landcover = src.read(1)
    assert np.isfinite(dem).all(), "DEM has nodata cells"

    observers = []
    for oid, rc, eye, day, night, _ in OBSERVERS:
        x, y = cell_xy(transform, rc)
        observers.append({"id": oid, "x": x, "y": y, "eye_height_m": eye, "range_day_m": day,
                          "range_night_m": night, "fov_deg": 360.0, "heading_deg": 0.0})
    with rasterio.open(PROCESSED / REGION / "roads.tif") as src:
        assert src.transform == transform and src.shape == dem.shape, "roads grid differs from DEM grid"
        roads = src.read(1)
    hand = [(tid, s, g, "pedestrian", time) for tid, s, g, time in TASKS]

    dem_scene, bld_scene = make_real_scenes(
        PREFIX, REGION, dem, transform, buildings, observers, scene_tasks(transform, hand), landcover=landcover,
        notes="OSM Geofabrik turkey-261001; building height from OSM height, building:levels x 3 m, else 6 m.")
    mask = dem_scene.obstacle_mask()
    res = float(transform.a)
    allowed = ~mask
    for scene in (dem_scene, bld_scene):
        allowed &= passable_mask(slope_deg(scene.terrain, res))
    tasks, from_table = load_tasks(allowed, roads, res, regenerate=args.regenerate_tasks)
    check_points(mask, allowed, tasks, roads, strict_roads=not from_table)
    dem_scene.tasks = scene_tasks(transform, tasks)
    bld_scene.tasks = scene_tasks(transform, tasks)
    for scene in (dem_scene, bld_scene):
        scene.save(OUT / scene.meta["name"])
        print(f"wrote {OUT / scene.meta['name']}")

    ref = pd.read_csv(REPORTS / "checks" / "buildings.csv").set_index("region").loc[REGION]
    lowered = (dem_scene.terrain - bld_scene.terrain)[mask]
    cell_pct = round(100 * float(mask.mean()), 2)
    summary = pd.DataFrame([{
        "region": REGION,
        "n_buildings": len(buildings),
        "building_cell_pct": cell_pct,
        "buildings_csv_area_pct": float(ref.building_area_pct),
        "diff_pct_points": round(cell_pct - float(ref.building_area_pct), 2),
        "ground_lowering_mean_m": round(float(lowered.mean()), 2),
        "ground_lowering_median_m": round(float(np.median(lowered)), 2),
        "ground_lowering_max_m": round(float(lowered.max()), 2),
        "building_cells_unchanged_pct": round(100 * float((lowered == 0).mean()), 2),
    }])
    summary.to_csv(REPORTS / "checks" / "real_scene_antalya_scene.csv", index=False)
    print(summary.T.to_string(header=False))

    plot(dem_scene, bld_scene, REPORTS / "figures" / "real_scene_antalya.png")


if __name__ == "__main__":
    main()
