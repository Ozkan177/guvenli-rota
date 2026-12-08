import numpy as np
import pytest

from guvenli_rota.scene import Scene
from guvenli_rota.scene.synthetic import (
    CLEAR_CELL_M, block_mean, building_density, make_obstacles, make_observers, make_scene, make_tasks,
    make_terrain, rect_bounds,
)

SIZE = 600  # small scenes keep the tests fast; the full 3000 m scenes are built by the script


def parts(kind, seed, density=0.10, size=SIZE):
    terrain = make_terrain(kind, seed, size)
    obstacles = make_obstacles(terrain, seed, density)
    return terrain, obstacles, make_observers(terrain, obstacles, seed), make_tasks(terrain, obstacles, seed)


def points(observers, tasks):
    return [(o["x"], o["y"]) for o in observers] + [tuple(t[end]) for t in tasks for end in ("start", "goal")]


@pytest.mark.parametrize("kind", ["flat", "hills"])
def test_same_seed_gives_same_scene(kind):
    a, b = parts(kind, 3), parts(kind, 3)
    np.testing.assert_array_equal(a[0], b[0])
    assert a[1:] == b[1:]


@pytest.mark.parametrize("kind", ["flat", "hills"])
def test_different_seed_gives_different_scene(kind):
    a, b = parts(kind, 3), parts(kind, 4)
    assert not np.array_equal(a[0], b[0])
    for part_a, part_b in zip(a[1:], b[1:]):
        assert part_a != part_b


def test_terrain_relief_by_kind():
    for seed in range(5):
        flat = make_terrain("flat", seed, SIZE)
        hills = make_terrain("hills", seed, SIZE)
        assert 1.0 <= np.ptp(flat) <= 4.0 + 1e-3
        assert 50.0 - 1e-3 <= np.ptp(hills) <= 150.0 + 1e-3
        assert flat.dtype == hills.dtype == np.float32


@pytest.mark.parametrize("kind", ["flat", "hills"])
@pytest.mark.parametrize("resolution", [10, 30])
def test_coarse_terrain_is_block_mean_of_5m(kind, resolution):
    fine = make_terrain(kind, 1, SIZE, 5)
    coarse = make_terrain(kind, 1, SIZE, resolution)
    assert coarse.shape == (SIZE // resolution, SIZE // resolution)
    np.testing.assert_array_equal(coarse, block_mean(fine, resolution // 5).astype(np.float32))


@pytest.mark.parametrize("density", [0.05, 0.10, 0.20])
def test_building_density_within_3_percent(density):
    terrain = make_terrain("hills", 2, SIZE)
    got = building_density(make_obstacles(terrain, 2, density), SIZE)
    assert got == pytest.approx(density, rel=0.03)


def test_obstacles_do_not_overlap_and_follow_the_spec():
    _, obstacles, _, _ = parts("hills", 5)
    occ = np.zeros((SIZE, SIZE), dtype=np.uint8)
    for f in obstacles:
        x1, y1, x2, y2 = rect_bounds(f)
        p = f["properties"]
        if p["kind"] == "building":
            assert 3 <= p["height_m"] <= 30
        else:
            assert p["kind"] == "vehicle" and p["height_m"] == 1.5
            assert sorted((x2 - x1, y2 - y1)) == [2, 5]
        assert 0 <= x1 < x2 <= SIZE and 0 <= y1 < y2 <= SIZE
        occ[int(SIZE - y2):int(SIZE - y1), int(x1):int(x2)] += 1
    assert occ.max() == 1


@pytest.mark.parametrize("kind", ["flat", "hills"])
def test_points_are_outside_obstacles_with_a_free_30m_cell(kind):
    _, obstacles, observers, tasks = parts(kind, 6)
    rects = [rect_bounds(f) for f in obstacles]
    for x, y in points(observers, tasks):
        cx1, cy1 = x // CLEAR_CELL_M * CLEAR_CELL_M, y // CLEAR_CELL_M * CLEAR_CELL_M
        for x1, y1, x2, y2 in rects:
            assert not (x1 <= x <= x2 and y1 <= y <= y2)
            # the 30 m cell around the point does not overlap the obstacle
            assert x2 <= cx1 or x1 >= cx1 + CLEAR_CELL_M or y2 <= cy1 or y1 >= cy1 + CLEAR_CELL_M


def test_tasks_run_between_opposite_edges():
    _, _, _, tasks = parts("hills", 7)
    near, far = 0.12 * SIZE, 0.88 * SIZE
    for t in tasks:
        (sx, sy), (gx, gy) = t["start"], t["goal"]
        west_east = (sx <= near and gx >= far) or (sx >= far and gx <= near)
        south_north = (sy <= near and gy >= far) or (sy >= far and gy <= near)
        assert west_east or south_north


def test_invalid_arguments():
    with pytest.raises(ValueError, match="kind"):
        make_terrain("mountains", 0, SIZE)
    with pytest.raises(ValueError, match="resolution"):
        make_terrain("flat", 0, SIZE, 7)
    with pytest.raises(ValueError, match="seed"):
        make_terrain("flat", -1, SIZE)


@pytest.fixture(scope="module")
def scenes():
    return {res: make_scene("hills", 0, res, size_m=SIZE, n_tasks=4) for res in (5, 10, 30)}


def test_make_scene_is_the_same_world_at_every_resolution(scenes):
    fine = scenes[5]
    for res, scene in scenes.items():
        assert isinstance(scene, Scene)
        assert scene.meta["name"] == f"synthetic_hills_s0_{res}m"
        assert scene.shape == (SIZE // res, SIZE // res)
        assert scene.obstacles == fine.obstacles
        assert scene.observers == fine.observers
        assert scene.tasks == fine.tasks
        np.testing.assert_array_equal(scene.terrain, block_mean(fine.terrain, res // 5).astype(np.float32))


def test_points_are_not_in_obstacle_cells_at_any_resolution(scenes):
    for scene in scenes.values():
        mask = scene.obstacle_mask()
        assert mask.any()
        for x, y in points(scene.observers, scene.tasks):
            assert not mask[scene.world_to_cell(x, y)]


def test_scene_save_load_round_trip(scenes, tmp_path):
    scene = scenes[30]
    scene.save(tmp_path / "s")
    loaded = Scene.load(tmp_path / "s")
    assert loaded.meta == scene.meta
    np.testing.assert_array_equal(loaded.terrain, scene.terrain)
    assert loaded.obstacles == scene.obstacles
    assert loaded.observers == scene.observers
    assert loaded.tasks == scene.tasks



# --- Scenario settings (task 11a): minimum distance between observers and tower observers ---
# New tests only; the tests above are unchanged and still use the default spacing.

import itertools
import math

from guvenli_rota.scene.synthetic import (
    PERSON_EYE_HEIGHT_M, TOWER_EYE_HEIGHT_M, default_min_spacing_m,
)


def min_distance(observers):
    return min(math.hypot(a["x"] - b["x"], a["y"] - b["y"]) for a, b in itertools.combinations(observers, 2))


def observers_of(kind, seed, size=SIZE, n=3, **kwargs):
    terrain = make_terrain(kind, seed, size)
    return make_observers(terrain, make_obstacles(terrain, seed, 0.10), seed, n, **kwargs)


# min_spacing_m = None (default): min(1000 m, scene side / 3)

def test_none_is_1000_m_in_a_3_km_scene_and_a_third_of_the_side_in_smaller_scenes():
    assert default_min_spacing_m(3000) == 1000
    assert default_min_spacing_m(6000) == 1000
    assert default_min_spacing_m(600) == pytest.approx(200)


@pytest.mark.parametrize("kind", ["flat", "hills"])
def test_none_keeps_observers_200_m_apart_in_a_600_m_scene(kind):
    for seed in range(4):
        assert min_distance(observers_of(kind, seed, n=3)) >= 200


def test_none_keeps_observers_1000_m_apart_in_a_3_km_scene():
    scene = make_scene("hills", 0, 30, n_observers=4, n_tasks=1)  # full 3 km scene
    assert min_distance(scene.observers) >= 1000


# min_spacing_m = a number: used exactly as given

@pytest.mark.parametrize("spacing", [250, 350])
def test_given_spacing_above_the_default_is_kept(spacing):
    for seed in range(3):  # 250 and 350 m are both above the 200 m default of a 600 m scene
        assert min_distance(observers_of("hills", seed, n=3, min_spacing_m=spacing)) >= spacing


def test_given_spacing_below_the_default_is_not_raised_to_it():
    # with 100 m, two observers of this seed end up 120 m apart: closer than the 200 m default
    assert 100 <= min_distance(observers_of("flat", 4, n=3, min_spacing_m=100)) < 200


def test_given_spacing_equal_to_the_default_gives_the_same_observers_as_none():
    assert observers_of("hills", 2, n=3, min_spacing_m=200) == observers_of("hills", 2, n=3)


# min_spacing_m = 0: no spacing rule

def test_zero_turns_the_rule_off():
    for seed in (0, 2):  # observers of these seeds come closer than 200 m when the rule is off
        assert min_distance(observers_of("hills", seed, n=3, min_spacing_m=0)) < 200
        assert min_distance(observers_of("hills", seed, n=3)) >= 200
    assert len(observers_of("hills", 1, n=6, min_spacing_m=0)) == 6


# a spacing that does not fit: ValueError naming the observer

def test_error_names_the_observer_that_does_not_fit():
    # observers stay 30 m inside the 600 m scene, so no two can be 800 m apart: G2 is the first that fails
    with pytest.raises(ValueError, match=r"observer G2: no free point at least 800 m from G1 after"):
        observers_of("flat", 0, n=3, min_spacing_m=800)
    # with 500 m two observers fit, the third does not
    with pytest.raises(ValueError, match=r"observer G3: no free point at least 500 m from G1-G2 after"):
        observers_of("flat", 0, n=3, min_spacing_m=500)
    with pytest.raises(ValueError, match=r"observer G2"):
        make_scene("flat", 0, 30, size_m=SIZE, n_observers=2, n_tasks=1, min_spacing_m=800)


def test_spacing_only_moves_observers():
    a = make_scene("hills", 2, 30, size_m=SIZE, n_tasks=4, min_spacing_m=0)
    b = make_scene("hills", 2, 30, size_m=SIZE, n_tasks=4, min_spacing_m=300)
    np.testing.assert_array_equal(a.terrain, b.terrain)
    assert a.obstacles == b.obstacles
    assert a.tasks == b.tasks
    assert a.observers != b.observers
    assert min_distance(b.observers) >= 300


# tower_fraction

@pytest.mark.parametrize("fraction, n_towers", [(0.0, 0), (0.5, 2), (0.25, 1), (1.0, 4)])
def test_tower_fraction_sets_that_share_of_observers_to_10_m(fraction, n_towers):
    scene = make_scene("hills", 0, 30, size_m=SIZE, n_observers=4, n_tasks=1, tower_fraction=fraction)
    heights = sorted(o["eye_height_m"] for o in scene.observers)
    assert heights == [PERSON_EYE_HEIGHT_M] * (4 - n_towers) + [TOWER_EYE_HEIGHT_M] * n_towers
    assert TOWER_EYE_HEIGHT_M == 10.0 and PERSON_EYE_HEIGHT_M == 1.7


def test_towers_come_from_the_seed_and_do_not_move_observers():
    ground = observers_of("flat", 5, n=4, tower_fraction=0.0)
    towers = observers_of("flat", 5, n=4, tower_fraction=0.5)
    assert towers == observers_of("flat", 5, n=4, tower_fraction=0.5)
    strip = [{k: v for k, v in o.items() if k != "eye_height_m"} for o in towers]
    assert strip == [{k: v for k, v in o.items() if k != "eye_height_m"} for o in ground]
    picked = [o["id"] for o in towers if o["eye_height_m"] == TOWER_EYE_HEIGHT_M]
    others = {tuple(o["id"] for o in observers_of("flat", s, n=4, tower_fraction=0.5)
                    if o["eye_height_m"] == TOWER_EYE_HEIGHT_M) for s in range(6)}
    assert len(picked) == 2 and len(others) > 1  # which observers are towers depends on the seed


# both settings together

def test_same_seed_gives_same_observers_with_settings():
    kwargs = dict(n=4, min_spacing_m=150, tower_fraction=0.5)
    assert observers_of("hills", 3, **kwargs) == observers_of("hills", 3, **kwargs)
    assert observers_of("hills", 3, **kwargs) != observers_of("hills", 4, **kwargs)


def test_same_settings_give_the_same_scene_at_every_resolution():
    scenes = [make_scene("hills", 1, res, size_m=SIZE, n_observers=4, n_tasks=2, min_spacing_m=150,
                         tower_fraction=0.5) for res in (5, 10, 30)]
    for scene in scenes[1:]:
        assert scene.observers == scenes[0].observers
        assert scene.obstacles == scenes[0].obstacles
        assert scene.tasks == scenes[0].tasks


@pytest.mark.parametrize("kwargs, match", [
    ({"min_spacing_m": -1}, "min_spacing_m"),
    ({"tower_fraction": 1.5}, "tower_fraction"),
    ({"tower_fraction": -0.1}, "tower_fraction"),
])
def test_invalid_settings(kwargs, match):
    with pytest.raises(ValueError, match=match):
        observers_of("flat", 0, **kwargs)
