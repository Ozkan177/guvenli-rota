"""Unit tests for optional single-observer removal routing (routing/observer_removal.py)."""
import math

import numpy as np
import pytest

from guvenli_rota.routing.observer_removal import (
    combine_visibility_layers,
    per_observer_visibility,
    plan_with_removal,
)
from guvenli_rota.routing.scene_route import plan_task, scene_visibility
from guvenli_rota.scene import Scene
from guvenli_rota.scene.synthetic import make_scene


def _box(x1, y1, x2, y2):
    return {"type": "Polygon", "coordinates": [[[x1, y1], [x2, y1], [x2, y2], [x1, y2], [x1, y1]]]}


def _building(x1, y1, x2, y2, height_m=10.0):
    return {
        "type": "Feature",
        "geometry": _box(x1, y1, x2, y2),
        "properties": {"kind": "building", "height_m": height_m, "height_source": "synthetic"},
    }


def _make_grid_scene(rows, cols, cell_size=10.0, terrain=None, obstacles=None, observers=None, tasks=None):
    if terrain is None:
        terrain = np.zeros((rows, cols), dtype=np.float32)
    origin_y = rows * cell_size
    if tasks is None:
        tasks = [{
            "id": "T1",
            "start": [0.5 * cell_size, origin_y - 2.5 * cell_size],
            "goal": [(cols - 0.5) * cell_size, origin_y - 2.5 * cell_size],
            "mode": "pedestrian",
            "time": "day",
        }]
    return Scene(
        meta={
            "format_version": "0.1",
            "name": f"grid_{rows}x{cols}",
            "source": "synthetic",
            "seed": 0,
            "crs": "EPSG:32636",
            "resolution_m": cell_size,
            "width": cols,
            "height": rows,
            "origin": [0.0, origin_y],
            "terrain_is_surface": False,
            "notes": "unit test",
        },
        terrain=terrain,
        obstacles=obstacles or [],
        observers=observers if observers is not None else [],
        tasks=tasks,
    )


def _corridor_scene():
    """Flat 15x30 grid (10 m cells) with a thick wall separating a visible north corridor from a
    hidden south detour.

    Wall covers rows 5..10, cols 3..26 (height 10 m).
    Observer G1 sits at cell (2, 3) -> (x=35, y=125) and sees the entire north corridor (rows 0..4),
    while rows 11..14 south of the wall are hidden.
    Task T1 goes from (2, 0) to (2, 29):
      - Fastest route (w_vis = 0): straight along row 2, 290 m.
      - Unseen route (w_vis = 5, no removal): detours south behind the wall (much longer than 290 m).
      - Removal route (w_vis = 5, removal_cost_s = 0): walks (2, 0) -> (2, 1) -> (2, 2) under G1's
        view (cost = 2 * 10 * 6 = 120), removes G1 at its west neighbour (2, 2), then continues
        straight to (2, 29) unseen (cost = 27 * 10 * 1 = 270; total cost = 390, length = 290 m).
    """
    return _make_grid_scene(
        rows=15,
        cols=30,
        cell_size=10.0,
        obstacles=[_building(30.0, 40.0, 270.0, 100.0, height_m=10.0)],
        observers=[{
            "id": "G1",
            "x": 35.0,
            "y": 125.0,
            "eye_height_m": 1.7,
            "range_day_m": 1000.0,
            "range_night_m": 300.0,
            "fov_deg": 360.0,
            "heading_deg": 0.0,
        }],
    )


def test_per_observer_visibility_sums_to_scene_visibility():
    scene = _make_grid_scene(
        rows=15,
        cols=25,
        obstacles=[_building(100.0, 60.0, 150.0, 90.0, height_m=10.0)],
        observers=[
            {"id": "G1", "x": 35.0, "y": 125.0, "eye_height_m": 1.7, "range_day_m": 500.0,
             "range_night_m": 100.0, "fov_deg": 360.0, "heading_deg": 0.0},
            {"id": "G2", "x": 215.0, "y": 25.0, "eye_height_m": 1.7, "range_day_m": 500.0,
             "range_night_m": 100.0, "fov_deg": 360.0, "heading_deg": 0.0},
        ],
    )
    layers = per_observer_visibility(scene, time="day")
    assert list(layers.keys()) == ["G1", "G2"]

    mask = scene.obstacle_mask()
    for layer in layers.values():
        assert layer.shape == scene.shape
        assert (layer[mask] == 0.0).all()

    total = combine_visibility_layers(layers, scene.shape)
    np.testing.assert_allclose(total, scene_visibility(scene, time="day"))
    np.testing.assert_allclose(combine_visibility_layers(layers, scene.shape, exclude="G1"), layers["G2"])


def test_no_observers_matches_plan_task():
    scene = _make_grid_scene(
        rows=12,
        cols=20,
        obstacles=[_building(80.0, 50.0, 120.0, 110.0, height_m=10.0)],
        observers=[],
    )
    layers = per_observer_visibility(scene, time="day")
    assert layers == {}

    task = scene.tasks[0]
    expected = plan_task(scene, task, w_vis=5.0)
    res = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers)

    assert res.found
    assert res.removed_observer is None
    assert res.removal_step is None
    assert res.removal_cell is None
    assert res.visible_cells_after_removal is None
    assert res.path == expected.path
    assert res.cost == pytest.approx(expected.cost)
    assert res.visibility_cost == pytest.approx(expected.visibility_cost)
    assert res.visible_cells == expected.visible_cells
    assert res.length_diff_m == pytest.approx(0.0)
    assert res.length_diff_pct == pytest.approx(0.0)
    assert res.visibility_cost_diff == pytest.approx(0.0)
    assert res.visible_cells_diff == 0
    assert res.visible_fraction_diff == pytest.approx(0.0)


def test_large_removal_cost_matches_plan_task():
    scene = _corridor_scene()
    layers = per_observer_visibility(scene, time="day")
    total_vis = combine_visibility_layers(layers, scene.shape)
    task = scene.tasks[0]

    expected = plan_task(scene, task, w_vis=5.0, visibility=total_vis)
    res = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers, removal_cost_s=1e6)

    assert res.found
    assert res.removed_observer is None
    assert res.removal_step is None
    assert res.removal_cell is None
    assert res.path == expected.path
    assert res.cost == pytest.approx(expected.cost)
    assert res.visibility_cost == pytest.approx(expected.visibility_cost)
    assert res.visible_cells == expected.visible_cells
    assert res.length_diff_m == pytest.approx(0.0)
    assert res.visible_fraction_diff == pytest.approx(0.0)


def test_corridor_single_observer_removal_is_shorter_and_zero_visible_after():
    scene = _corridor_scene()
    layers = per_observer_visibility(scene, time="day")
    task = scene.tasks[0]

    res = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers, removal_cost_s=0.0)

    assert res.found
    assert res.removed_observer == "G1"
    assert res.removal_step == 2
    assert res.removal_cell == (2, 2)
    assert res.path == [(2, c) for c in range(30)]
    # Approach (2, 0) -> (2, 1) -> (2, 2) pays G1's visibility: 2 * 10 * (1 + 5) = 120.
    # Remaining 27 steps after removal have zero visibility: 27 * 10 * 1 = 270.
    assert res.cost == pytest.approx(390.0)
    assert res.visibility_cost == pytest.approx(20.0)
    assert res.visible_cells == 3
    assert res.visible_cells_after_removal == 0

    # Baseline unseen route detours south behind the wall, so removal route is strictly shorter.
    assert res.baseline.found
    assert max(r for r, _ in res.baseline.path) >= 11
    assert res.length_m == pytest.approx(290.0)
    assert res.length_diff_m < 0.0
    assert res.length_diff_pct < 0.0
    assert res.cost < res.baseline.cost

    # Adding a moderate penalty increases total cost by exactly removal_cost_s while still removing G1.
    res_pen = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers, removal_cost_s=25.0)
    assert res_pen.removed_observer == "G1"
    assert res_pen.cost == pytest.approx(390.0 + 25.0)


def test_removal_only_at_observer_cell_or_eight_neighbours():
    # Observer G1 sits off the direct row (at cell (5, 4) -> x=45, y=95) on an open flat grid,
    # watching the entire 15x30 grid. To disable G1 the route must step down to row 4 (neighbour of
    # (5, 4)) before heading east unseen.
    scene = _make_grid_scene(
        rows=15,
        cols=30,
        observers=[{
            "id": "G1",
            "x": 45.0,
            "y": 95.0,
            "eye_height_m": 1.7,
            "range_day_m": 1000.0,
            "range_night_m": 300.0,
            "fov_deg": 360.0,
            "heading_deg": 0.0,
        }],
    )
    layers = per_observer_visibility(scene, time="day")
    res = plan_with_removal(scene, scene.tasks[0], w_vis=5.0, visibility_layers=layers)

    assert res.found
    assert res.removed_observer == "G1"
    assert res.removal_step is not None
    orow, ocol = scene.world_to_cell(45.0, 95.0)
    r_rem, c_rem = res.removal_cell
    assert max(abs(r_rem - orow), abs(c_rem - ocol)) <= 1
    assert res.visible_cells_after_removal == 0


def test_unreachable_observer_cannot_be_removed_remotely():
    # Observer G1 at (7, 15) is surrounded by a closed 3x3 ring of buildings on its 8 neighbours
    # (cols 14..16, rows 6..8 except center), with high enough eye_height to see over them.
    # Actually place a closed 5x5 wall ring around (7, 15) so none of its 9 cells can be reached
    # from start (2, 0).
    obstacles = [
        _building(130.0, 90.0, 180.0, 100.0, height_m=1.0),   # north wall of ring (row 5)
        _building(130.0, 50.0, 180.0, 60.0, height_m=1.0),    # south wall of ring (row 9)
        _building(130.0, 60.0, 140.0, 90.0, height_m=1.0),    # west wall of ring (col 13)
        _building(170.0, 60.0, 180.0, 90.0, height_m=1.0),    # east wall of ring (col 17)
    ]
    scene = _make_grid_scene(
        rows=15,
        cols=30,
        obstacles=obstacles,
        observers=[{
            "id": "G1",
            "x": 155.0,
            "y": 75.0,
            "eye_height_m": 10.0,
            "range_day_m": 1000.0,
            "range_night_m": 300.0,
            "fov_deg": 360.0,
            "heading_deg": 0.0,
        }],
    )
    layers = per_observer_visibility(scene, time="day")
    res = plan_with_removal(scene, scene.tasks[0], w_vis=5.0, visibility_layers=layers)

    assert res.found
    assert res.removed_observer is None
    assert res.removal_step is None
    assert res.cost == pytest.approx(res.baseline.cost)
    assert res.path == res.baseline.path


def test_cost_never_exceeds_baseline_across_weights_and_penalties():
    scene = _corridor_scene()
    layers = per_observer_visibility(scene, time="day")
    task = scene.tasks[0]

    for w_vis in (0.0, 0.5, 2.0, 5.0, 10.0):
        for removal_cost_s in (0.0, 50.0, 200.0, 5000.0):
            res = plan_with_removal(
                scene, task, w_vis=w_vis, visibility_layers=layers, removal_cost_s=removal_cost_s
            )
            assert res.found
            assert res.cost <= res.baseline.cost + 1e-9
            assert not any(scene.obstacle_mask()[p] for p in res.path)
            if w_vis == 0.0:
                # Fastest route (w_vis = 0) never gains from removal.
                assert res.removed_observer is None
                assert res.path == res.baseline.path
                assert res.cost == pytest.approx(res.baseline.cost)


def test_two_observers_removes_at_most_one_and_retains_other_visibility():
    # Open flat 10x30 grid with two short-range observers on the route:
    # G1 at (5, 4) watches the west half, G2 at (5, 22) watches the east half.
    scene = _make_grid_scene(
        rows=10,
        cols=30,
        observers=[
            {"id": "G1", "x": 45.0, "y": 45.0, "eye_height_m": 1.7, "range_day_m": 140.0,
             "range_night_m": 50.0, "fov_deg": 360.0, "heading_deg": 0.0},
            {"id": "G2", "x": 225.0, "y": 45.0, "eye_height_m": 1.7, "range_day_m": 140.0,
             "range_night_m": 50.0, "fov_deg": 360.0, "heading_deg": 0.0},
        ],
        tasks=[{
            "id": "T1",
            "start": [5.0, 45.0],
            "goal": [295.0, 45.0],
            "mode": "pedestrian",
            "time": "day",
        }],
    )
    layers = per_observer_visibility(scene, time="day")
    res = plan_with_removal(scene, scene.tasks[0], w_vis=5.0, visibility_layers=layers)

    assert res.found
    assert res.removed_observer in {"G1", "G2"}
    assert res.cost <= res.baseline.cost + 1e-9
    # Verify removal occurred within 8-neighbourhood of the removed observer.
    obs = next(o for o in scene.observers if o["id"] == res.removed_observer)
    orow, ocol = scene.world_to_cell(obs["x"], obs["y"])
    assert max(abs(res.removal_cell[0] - orow), abs(res.removal_cell[1] - ocol)) <= 1
    # After removing one observer, the remaining observer's visibility layer is still non-zero.
    remaining_vis = combine_visibility_layers(layers, scene.shape, exclude=res.removed_observer)
    expected_after = int(sum(remaining_vis[p] > 0.0 for p in res.path[res.removal_step + 1 :]))
    assert res.visible_cells_after_removal == expected_after


def test_accepts_list_and_auto_computed_visibility_layers():
    scene = _corridor_scene()
    layers_dict = per_observer_visibility(scene, time="day")
    layers_list = [layers_dict[obs["id"]] for obs in scene.observers]
    task = scene.tasks[0]

    res_dict = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers_dict)
    res_list = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers_list)
    res_auto = plan_with_removal(scene, task, w_vis=5.0)

    assert res_list.path == res_dict.path and res_list.cost == pytest.approx(res_dict.cost)
    assert res_auto.path == res_dict.path and res_auto.cost == pytest.approx(res_dict.cost)
    assert res_auto.removed_observer == res_dict.removed_observer


def test_unreachable_goal_and_parameter_validation():
    # Vertical wall completely cuts the grid in two.
    scene = _make_grid_scene(
        rows=10,
        cols=15,
        obstacles=[_building(70.0, 0.0, 80.0, 100.0, height_m=10.0)],
        observers=[{
            "id": "G1",
            "x": 25.0,
            "y": 75.0,
            "eye_height_m": 1.7,
            "range_day_m": 200.0,
            "range_night_m": 50.0,
            "fov_deg": 360.0,
            "heading_deg": 0.0,
        }],
    )
    layers = per_observer_visibility(scene, time="day")
    res = plan_with_removal(scene, scene.tasks[0], w_vis=5.0, visibility_layers=layers)
    assert not res.found
    assert res.path == []
    assert res.cost == math.inf
    assert res.removed_observer is None
    assert res.removal_step is None

    # max_removals = 0 behaves like plan_task on a reachable scene.
    open_scene = _corridor_scene()
    open_layers = per_observer_visibility(open_scene, time="day")
    res_zero = plan_with_removal(open_scene, open_scene.tasks[0], w_vis=5.0, visibility_layers=open_layers,
                                 max_removals=0)
    assert res_zero.removed_observer is None
    assert res_zero.path == res_zero.baseline.path
    assert res_zero.cost == pytest.approx(res_zero.baseline.cost)

    with pytest.raises(NotImplementedError):
        plan_with_removal(open_scene, open_scene.tasks[0], w_vis=5.0, visibility_layers=open_layers,
                          max_removals=2)
    with pytest.raises(ValueError):
        plan_with_removal(open_scene, open_scene.tasks[0], w_vis=-1.0, visibility_layers=open_layers)
    with pytest.raises(ValueError):
        plan_with_removal(open_scene, open_scene.tasks[0], w_vis=5.0, visibility_layers=open_layers,
                          removal_cost_s=-5.0)
    with pytest.raises(ValueError):
        plan_with_removal(open_scene, open_scene.tasks[0], w_vis=5.0, visibility_layers=open_layers,
                          max_removals=-1)


def test_synthetic_scene_smoke_and_cost_bound():
    # Single observer in an 1800 m scene at 30 m (60x60) stays fast and compatible with spacing limits.
    scene = make_scene("hills", seed=0, resolution_m=30, size_m=1800, building_density=0.05,
                       n_observers=1, n_tasks=2)
    layers = per_observer_visibility(scene, time="day")
    np.testing.assert_allclose(
        combine_visibility_layers(layers, scene.shape),
        scene_visibility(scene, time="day"),
    )
    mask = scene.obstacle_mask()
    for task in scene.tasks:
        res = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers)
        assert res.found
        assert res.cost <= res.baseline.cost + 1e-9
        assert not any(mask[p] for p in res.path)
        if res.removed_observer is not None:
            obs = next(o for o in scene.observers if o["id"] == res.removed_observer)
            orow, ocol = scene.world_to_cell(obs["x"], obs["y"])
            assert max(abs(res.removal_cell[0] - orow), abs(res.removal_cell[1] - ocol)) <= 1
