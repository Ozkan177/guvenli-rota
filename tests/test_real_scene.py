"""Real-data scene converter: height rules, ground estimate, scene assembly, and the built Antalya scenes."""
import csv
import warnings

import numpy as np
import pytest
from rasterio.transform import from_origin
from shapely.geometry import box

from guvenli_rota.common import DATA, REPORTS
from guvenli_rota.scene import Scene
from guvenli_rota.scene.converter import (VEHICLE_ROAD_CODES, building_height, buildings_to_grid,
                                          generate_tasks, ground_under_buildings, height_source_counts,
                                          make_real_scenes, parse_height, parse_levels, read_task_table,
                                          write_task_table)

TASKS_CSV = REPORTS / "checks" / "real_scene_antalya_tasks.csv"

SCENES = DATA / "scenes"


@pytest.mark.parametrize("tags, expected", [
    ({"height": "12"}, (12.0, "osm_height")),
    ({"height": "12.5 m", "building:levels": "10"}, (12.5, "osm_height")),
    ({"height": "7,5"}, (7.5, "osm_height")),
    ({"height": "100 ft"}, (30.48, "osm_height")),
    ({"building:levels": "4"}, (12.0, "osm_levels")),
    ({"height": "yes", "building:levels": "2"}, (6.0, "osm_levels")),
    ({"height": "0", "building:levels": "2;3"}, (9.0, "osm_levels")),
    ({"building:levels": "-1"}, (6.0, "default")),
    ({}, (6.0, "default")),
])
def test_building_height_rules(tags, expected):
    h, source = building_height(tags)
    assert source == expected[1]
    assert h == pytest.approx(expected[0])


def test_parsers_reject_nonsense():
    assert parse_height(None) is None
    assert parse_height("tall") is None
    assert parse_height("5000") is None
    assert parse_levels("many") is None
    assert parse_levels("3.5") == 3.5


def test_buildings_to_grid_projects_clips_and_counts():
    # two lon/lat squares near (30.68 E, 36.94 N), one far outside the UTM box
    inside = box(30.680, 36.940, 30.6802, 36.9402)
    outside = box(31.5, 37.5, 31.5002, 37.5002)
    out = buildings_to_grid([(inside, {"building:levels": "2"}), (outside, {})],
                            (288390, 4085730, 298410, 4095750))
    assert len(out) == 1
    assert out[0]["height_source"] == "osm_levels" and out[0]["height_m"] == 6.0
    assert 300 < out[0]["geometry"].area < 500  # about 18 m x 22 m
    rows = {r["height_source"]: r for r in height_source_counts(out)}
    assert rows["osm_levels"]["n_buildings"] == 1 and rows["default"]["n_buildings"] == 0


def test_ground_under_buildings_follows_slope_and_never_rises():
    # plane rising 1 m per column, a 3x3 "building" 20 m high in the middle
    dsm = np.tile(np.arange(10, dtype=np.float32), (10, 1))
    mask = np.zeros((10, 10), bool)
    mask[4:7, 4:7] = True
    dsm[mask] += 20
    ground = ground_under_buildings(dsm, mask)
    assert np.array_equal(ground[~mask], dsm[~mask])
    assert np.all(ground <= dsm)
    plane = np.tile(np.arange(10, dtype=np.float32), (10, 1))
    assert np.abs(ground[mask] - plane[mask]).max() < 1.5
    assert ground[5, 4] < ground[5, 6]  # still rises west -> east across the block


def test_ground_under_buildings_without_buildings_is_a_copy():
    dsm = np.ones((4, 4), np.float32)
    ground = ground_under_buildings(dsm, np.zeros((4, 4), bool))
    assert np.array_equal(ground, dsm) and ground is not dsm


def _small_scenes():
    res = 10.0
    transform = from_origin(1000.0, 2200.0, res, res)
    dsm = np.full((20, 20), 50.0, np.float32)
    dsm[5:10, 5:10] = 62.0  # a roof in the DSM
    buildings = [{"geometry": box(1050, 2100, 1100, 2150), "height_m": 12.0, "height_source": "osm_height"}]
    observers = [{"id": "G1", "x": 1015.0, "y": 2185.0, "eye_height_m": 10.0, "range_day_m": 300.0,
                  "range_night_m": 100.0, "fov_deg": 360.0, "heading_deg": 0.0}]
    tasks = [{"id": "T1", "start": [1005.0, 2005.0], "goal": [1195.0, 2195.0],
              "mode": "pedestrian", "time": "day"}]
    landcover = np.full((20, 20), 50, np.uint8)
    return dsm, make_real_scenes("tiny", "antalya_periurban", dsm, transform, buildings, observers, tasks,
                                 landcover=landcover)


def test_make_real_scenes_two_variants(tmp_path):
    dsm, (dem_scene, bld_scene) = _small_scenes()
    assert dem_scene.meta["name"] == "tiny_dem" and dem_scene.meta["terrain_is_surface"] is True
    assert bld_scene.meta["name"] == "tiny_dem_buildings" and bld_scene.meta["terrain_is_surface"] is False
    mask = dem_scene.obstacle_mask()
    assert mask.sum() == 25
    assert np.array_equal(dem_scene.surface(), dsm)
    surface = bld_scene.surface()
    assert np.array_equal(surface[~mask], dsm[~mask])
    assert np.allclose(bld_scene.terrain[mask], 50.0)
    assert np.allclose(surface[mask], 62.0)
    for scene in (dem_scene, bld_scene):
        scene.save(tmp_path / scene.meta["name"])
        loaded = Scene.load(tmp_path / scene.meta["name"])
        assert np.array_equal(loaded.surface(), scene.surface())
        assert np.array_equal(loaded.landcover, scene.landcover)


# ---- the built Antalya scenes (need data/, skipped in CI) ----

def _task_grid():
    """30 x 40 grid: a building block, a wall that cuts off the east, a car road and a footway."""
    allowed = np.ones((30, 40), dtype=bool)
    allowed[10:15, 5:10] = False         # building block
    allowed[:, 30] = False               # wall: columns 31-39 are a separate region
    roads = np.zeros((30, 40), dtype=np.uint8)
    roads[20, :] = 5                     # residential road along row 20
    roads[:, 2] = 7                      # footway along column 2
    return allowed, roads


MIX = [("pedestrian", "day"), ("pedestrian", "night"), ("vehicle", "day"), ("vehicle", "night")] * 3


def test_generate_tasks_same_seed_same_tasks():
    allowed, roads = _task_grid()
    a = generate_tasks(allowed, roads, MIX, seed=3, min_distance_cells=10)
    assert a == generate_tasks(allowed, roads, MIX, seed=3, min_distance_cells=10)
    assert a != generate_tasks(allowed, roads, MIX, seed=4, min_distance_cells=10)
    assert [t[0] for t in a] == [f"T{i}" for i in range(1, len(MIX) + 1)]
    assert [(t[3], t[4]) for t in a] == MIX
    assert generate_tasks(allowed, roads, MIX[:2], seed=3, min_distance_cells=10, first_id=6)[0][0] == "T6"


def test_generate_tasks_rules():
    allowed, roads = _task_grid()
    for tid, start, goal, mode, _ in generate_tasks(allowed, roads, MIX, seed=0, min_distance_cells=10):
        for rc in (start, goal):
            assert allowed[rc], (tid, rc)                       # outside buildings and walls
            if mode == "vehicle":
                assert roads[rc] in VEHICLE_ROAD_CODES, (tid, rc)  # on a car road, not the footway
        assert np.hypot(start[0] - goal[0], start[1] - goal[1]) >= 10
        assert (start[1] < 30) == (goal[1] < 30), tid          # same side of the wall


def test_generate_tasks_impossible_raises():
    allowed, roads = _task_grid()
    with pytest.raises(ValueError, match="apart"):
        generate_tasks(allowed, roads, [("vehicle", "day")], seed=0, min_distance_cells=100, max_tries=20)
    with pytest.raises(ValueError, match="no candidate"):
        generate_tasks(allowed, np.zeros_like(roads), [("vehicle", "day")], seed=0, min_distance_cells=1)
    with pytest.raises(ValueError, match="mode"):
        generate_tasks(allowed, roads, [("drone", "day")], seed=0, min_distance_cells=1)


def test_task_table_round_trip(tmp_path):
    allowed, roads = _task_grid()
    tasks = generate_tasks(allowed, roads, MIX, seed=1, min_distance_cells=10)
    path = tmp_path / "tasks.csv"
    write_task_table(path, tasks, 30.0, {t[0]: "test" for t in tasks})
    assert read_task_table(path, shape=allowed.shape) == tasks
    first = path.read_text(encoding="utf-8").splitlines()[1].split(",")
    s, g = tasks[0][1], tasks[0][2]
    assert float(first[7]) == pytest.approx(30.0 * np.hypot(g[0] - s[0], g[1] - s[1]), abs=0.05)


@pytest.mark.parametrize("edit, match", [
    (lambda rows: rows.__setitem__(1, rows[1].replace("pedestrian", "drone", 1)), "unknown mode"),
    (lambda rows: rows.__setitem__(1, rows[1].replace(",day,", ",dusk,", 1)), "unknown time"),
    (lambda rows: rows.append(rows[1]), "duplicate task id"),
    (lambda rows: rows.__setitem__(0, rows[0].replace("goal_col", "goal_c")), "missing columns"),
    (lambda rows: rows.__setitem__(1, "T1,pedestrian,day,0,0,99,0,0,x"), "outside"),
    (lambda rows: rows.__setitem__(1, "T1,pedestrian,day,a,0,1,0,0,x"), "not an integer"),
    (lambda rows: rows.__delitem__(slice(1, None)), "no tasks"),
])
def test_task_table_rejects_bad_rows(tmp_path, edit, match):
    path = tmp_path / "tasks.csv"
    write_task_table(path, [("T1", (0, 0), (5, 5), "pedestrian", "day")], 30.0, {"T1": "test"})
    rows = path.read_text(encoding="utf-8").splitlines()
    edit(rows)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        read_task_table(path, shape=(30, 40))


def test_committed_antalya_task_table():
    tasks = read_task_table(TASKS_CSV, shape=(334, 334))
    assert [t[0] for t in tasks] == [f"T{i}" for i in range(1, 21)]
    counts = {}
    for _, _, _, mode, time in tasks:
        counts[(mode, time)] = counts.get((mode, time), 0) + 1
    assert counts == {(m, d): 5 for m in ("pedestrian", "vehicle") for d in ("day", "night")}


def _load(name):
    path = SCENES / name
    if not (path / "scene.json").exists():
        pytest.skip(f"{path} not built, run scripts/build_real_scene.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return Scene.load(path)


@pytest.fixture(scope="module")
def antalya():
    return _load("antalya_dem"), _load("antalya_dem_buildings")


def test_antalya_scenes_load(antalya):
    dem_scene, bld_scene = antalya
    for s in antalya:
        assert s.meta["region"] == "antalya_periurban" and s.shape == (334, 334)
        assert s.landcover is not None and len(s.observers) == 3 and len(s.tasks) == 20
    assert dem_scene.meta["terrain_is_surface"] and not bld_scene.meta["terrain_is_surface"]


def test_antalya_building_cell_share_matches_buildings_csv(antalya):
    dem_scene, _ = antalya
    with open(REPORTS / "checks" / "buildings.csv", newline="", encoding="utf-8") as f:
        ref = next(r for r in csv.DictReader(f) if r["region"] == "antalya_periurban")
    cell_pct = 100 * dem_scene.obstacle_mask().mean()
    # buildings.csv gives the area fraction (10x10 subpixels), the scene counts cell centres
    assert abs(cell_pct - float(ref["building_area_pct"])) < 0.5


def test_antalya_surface_equals_dem_outside_buildings(antalya):
    dem_scene, bld_scene = antalya
    mask = dem_scene.obstacle_mask()
    assert np.array_equal(bld_scene.surface()[~mask], dem_scene.terrain[~mask])
    assert np.all(bld_scene.terrain <= dem_scene.terrain)


def test_antalya_points_outside_buildings(antalya):
    dem_scene, _ = antalya
    mask = dem_scene.obstacle_mask()
    for o in dem_scene.observers:
        assert not mask[dem_scene.world_to_cell(o["x"], o["y"])], o["id"]
    for t in dem_scene.tasks:
        for end in ("start", "goal"):
            assert not mask[dem_scene.world_to_cell(*t[end])], (t["id"], end)


def test_antalya_tasks_match_the_committed_table(antalya):
    """tasks.json is built from reports/checks/real_scene_antalya_tasks.csv, so it does not depend on the
    local roads.tif (vehicle points on car roads are checked when the table is generated)."""
    dem_scene, bld_scene = antalya
    assert dem_scene.tasks == bld_scene.tasks
    table = read_task_table(TASKS_CSV, shape=dem_scene.shape)
    built = [(t["id"], dem_scene.world_to_cell(*t["start"]), dem_scene.world_to_cell(*t["goal"]), t["mode"],
              t["time"]) for t in dem_scene.tasks]
    assert built == table
