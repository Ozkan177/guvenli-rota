"""Unit tests for ray-traced 3-D ground-truth visibility (visibility/ground_truth.py)."""
import numpy as np
import pytest

trimesh = pytest.importorskip("trimesh")
if not trimesh.ray.has_embree:
    pytest.importorskip("rtree")

from guvenli_rota.scene import Scene  # noqa: E402
from guvenli_rota.scene.synthetic import make_scene  # noqa: E402
from guvenli_rota.visibility.ground_truth import (  # noqa: E402
    point_visible,
    route_visibility,
    scene_to_mesh,
    terrain_elevation,
)
from guvenli_rota.visibility.observer import observer_viewshed  # noqa: E402


def _box(x1, y1, x2, y2):
    return {"type": "Polygon", "coordinates": [[[x1, y1], [x2, y1], [x2, y2], [x1, y2], [x1, y1]]]}


def _building(x1, y1, x2, y2, height_m=10.0):
    return {
        "type": "Feature",
        "geometry": _box(x1, y1, x2, y2),
        "properties": {"kind": "building", "height_m": height_m, "height_source": "synthetic"},
    }


def _make_scene(rows=20, cols=30, cell_size=10.0, terrain=None, obstacles=None, observers=None,
                terrain_is_surface=False):
    if terrain is None:
        terrain = np.zeros((rows, cols), dtype=np.float32)
    origin_y = rows * cell_size
    return Scene(
        meta={
            "format_version": "0.1",
            "name": f"gt_test_{rows}x{cols}",
            "source": "synthetic",
            "seed": 0,
            "crs": "EPSG:32636",
            "resolution_m": cell_size,
            "width": cols,
            "height": rows,
            "origin": [0.0, origin_y],
            "terrain_is_surface": terrain_is_surface,
            "notes": "unit test",
        },
        terrain=terrain,
        obstacles=obstacles or [],
        observers=observers if observers is not None else [],
        tasks=[{
            "id": "T1",
            "start": [0.5 * cell_size, origin_y - 0.5 * cell_size],
            "goal": [(cols - 0.5) * cell_size, 0.5 * cell_size],
            "mode": "pedestrian",
            "time": "day",
        }],
    )


def test_flat_ground_and_single_wall_visibility():
    # Flat 20x30 grid (10 m cells, x in [0, 300], y in [0, 200]).
    # Wall across y in [90, 110], x in [40, 260], height 10 m.
    # Observer G1 at (155, 185) with day range 125 m and night range 50 m.
    obs = {
        "id": "G1",
        "x": 155.0,
        "y": 185.0,
        "eye_height_m": 1.7,
        "range_day_m": 125.0,
        "range_night_m": 50.0,
        "fov_deg": 360.0,
        "heading_deg": 0.0,
    }
    scene = _make_scene(
        obstacles=[_building(40.0, 90.0, 260.0, 110.0, height_m=10.0)],
        observers=[obs],
    )
    mesh = scene_to_mesh(scene)

    pts = np.array([
        [155.0, 185.0],  # observer's own location -> visible
        [155.0, 145.0],  # 40 m south, in front of wall -> visible (day & night)
        [155.0, 115.0],  # 70 m south, in front of wall -> visible (day), out of range (night)
        [155.0, 80.0],   # 105 m south, directly behind wall -> occluded
        [155.0, 65.0],   # 120 m south, directly behind wall -> occluded
        [20.0, 185.0],   # 135 m west, unobstructed but beyond day range (125 m) -> invisible
        [290.0, 185.0],  # 135 m east, unobstructed but beyond day range (125 m) -> invisible
    ])

    vis_day = point_visible(scene, obs, pts, time="day", mesh=mesh)
    np.testing.assert_array_equal(vis_day, [True, True, True, False, False, False, False])

    vis_night = point_visible(scene, obs, pts, time="night", mesh=mesh)
    np.testing.assert_array_equal(vis_night, [True, True, False, False, False, False, False])


def test_fov_and_heading_filtering():
    obs_north = {
        "id": "G1",
        "x": 150.0,
        "y": 100.0,
        "eye_height_m": 1.7,
        "range_day_m": 200.0,
        "range_night_m": 50.0,
        "fov_deg": 90.0,
        "heading_deg": 0.0,
    }
    scene = _make_scene(observers=[obs_north])
    mesh = scene_to_mesh(scene)
    pts = np.array([
        [150.0, 150.0],  # due north -> inside 90 deg FOV around heading 0
        [150.0, 50.0],   # due south -> outside FOV
        [200.0, 100.0],  # due east -> outside FOV
        [100.0, 100.0],  # due west -> outside FOV
    ])
    np.testing.assert_array_equal(point_visible(scene, obs_north, pts, mesh=mesh), [True, False, False, False])

    obs_east = dict(obs_north, heading_deg=90.0)
    np.testing.assert_array_equal(point_visible(scene, obs_east, pts, mesh=mesh), [False, False, True, False])


def test_unrasterized_thin_wall_blocks_rays():
    # A 1 m wide building polygon on a 30 m grid falls between cell centres, so scene.obstacle_mask()
    # (all_touched=False) misses it completely, while the vector prism mesh still blocks rays.
    obs = {
        "id": "G1",
        "x": 60.0,
        "y": 150.0,
        "eye_height_m": 1.7,
        "range_day_m": 300.0,
        "range_night_m": 100.0,
        "fov_deg": 360.0,
        "heading_deg": 0.0,
    }
    scene = _make_scene(
        rows=10,
        cols=10,
        cell_size=30.0,
        obstacles=[_building(149.5, 30.0, 150.5, 270.0, height_m=10.0)],
        observers=[obs],
    )
    assert scene.obstacle_mask().sum() == 0

    pts = np.array([
        [120.0, 150.0],  # west of thin wall -> visible
        [180.0, 150.0],  # east of thin wall -> blocked by unrasterized polygon prism
    ])
    np.testing.assert_array_equal(point_visible(scene, obs, pts), [True, False])


def test_terrain_ridge_occludes_far_side():
    terrain = np.zeros((20, 30), dtype=np.float32)
    # 40 m ridge across columns 14..15
    terrain[:, 14:16] = 40.0
    obs = {
        "id": "G1",
        "x": 55.0,
        "y": 105.0,
        "eye_height_m": 1.7,
        "range_day_m": 500.0,
        "range_night_m": 100.0,
        "fov_deg": 360.0,
        "heading_deg": 0.0,
    }
    scene = _make_scene(terrain=terrain, observers=[obs])
    pts = np.array([
        [105.0, 105.0],  # near side of ridge -> visible
        [205.0, 105.0],  # far side of ridge -> occluded by terrain mesh
    ])
    np.testing.assert_array_equal(point_visible(scene, obs, pts), [True, False])


def test_route_visibility_single_and_multiple_observers():
    # Vertical wall at x in [145, 155], y in [20, 180].
    # Route runs horizontally from x = 50 to x = 250 at y = 100 (length 200 m).
    # G1 on the west side sees the west half (~50%); adding G2 on the east side raises visibility to ~100%.
    g1 = {
        "id": "G1", "x": 50.0, "y": 150.0, "eye_height_m": 1.7,
        "range_day_m": 500.0, "range_night_m": 100.0, "fov_deg": 360.0, "heading_deg": 0.0,
    }
    g2 = {
        "id": "G2", "x": 250.0, "y": 150.0, "eye_height_m": 1.7,
        "range_day_m": 500.0, "range_night_m": 100.0, "fov_deg": 360.0, "heading_deg": 0.0,
    }
    wall = [_building(145.0, 20.0, 155.0, 180.0, height_m=10.0)]
    route_xy = np.array([[50.0, 100.0], [140.0, 100.0], [140.0, 10.0], [160.0, 10.0], [160.0, 100.0], [250.0, 100.0]])

    scene_none = _make_scene(obstacles=wall, observers=[])
    assert route_visibility(scene_none, route_xy, time="day", step_m=2.0) == 0.0

    scene_one = _make_scene(obstacles=wall, observers=[g1])
    frac_one = route_visibility(scene_one, route_xy, time="day", step_m=2.0)
    assert 0.35 < frac_one < 0.75

    scene_two = _make_scene(obstacles=wall, observers=[g1, g2])
    frac_two = route_visibility(scene_two, route_xy, time="day", step_m=2.0)
    assert frac_two > frac_one
    assert frac_two == pytest.approx(1.0)


def test_small_5m_synthetic_scene_agreement_with_observer_viewshed():
    """Compare ray-traced point_visible against grid-based observer_viewshed on a 5 m hills scene.

    Measured on synthetic hills (seed=0, 300 m x 300 m, 5 m resolution = 60x60 cells,
    building_density=0.05, 1 observer, day): 98.63% agreement on passable (non-obstacle) cells
    and 97.14% across all cells (differences on obstacle footprints arise because observer_viewshed
    evaluates building roofs before visibility_cost masks obstacles).
    """
    scene = make_scene("hills", seed=0, resolution_m=5, size_m=300, building_density=0.05,
                       n_observers=1, n_tasks=1)
    obs = scene.observers[0]
    h, w = scene.shape
    x0, y0 = scene.meta["origin"]
    xs = x0 + (np.arange(w) + 0.5) * scene.resolution
    ys = y0 - (np.arange(h) + 0.5) * scene.resolution
    xx, yy = np.meshgrid(xs, ys)
    pts = np.column_stack((xx.ravel(), yy.ravel()))

    gt = point_visible(scene, obs, pts, time="day").reshape(h, w)
    grid = observer_viewshed(scene.surface(), obs, scene.resolution, scene.meta["origin"], time="day")
    non_obs = ~scene.obstacle_mask()

    agree_non_obs = float((gt[non_obs] == grid[non_obs]).mean())
    agree_all = float((gt == grid).mean())
    assert agree_non_obs >= 0.95
    assert agree_all >= 0.90


def test_terrain_is_surface_skips_obstacle_extrusion_and_input_validation():
    obs = {
        "id": "G1", "x": 55.0, "y": 105.0, "eye_height_m": 1.7,
        "range_day_m": 300.0, "range_night_m": 100.0, "fov_deg": 360.0, "heading_deg": 0.0,
    }
    scene_dsm = _make_scene(
        obstacles=[_building(140.0, 20.0, 160.0, 180.0, height_m=20.0)],
        observers=[obs],
        terrain_is_surface=True,
    )
    # With terrain_is_surface=True and flat terrain, obstacles are not extruded a second time.
    assert point_visible(scene_dsm, obs, np.array([[205.0, 105.0]])).tolist() == [True]

    # Empty points, outside points, and invalid inputs.
    assert point_visible(scene_dsm, obs, np.empty((0, 2))).shape == (0,)
    assert point_visible(scene_dsm, obs, np.array([[-10.0, 50.0]])).tolist() == [False]
    assert np.isnan(terrain_elevation(scene_dsm, np.array([[-10.0, 50.0]]))[0])

    with pytest.raises(ValueError):
        point_visible(scene_dsm, obs, np.array([[100.0, 100.0]]), time="noon")
    bad_obs = dict(obs, x=-50.0)
    with pytest.raises(ValueError):
        point_visible(scene_dsm, bad_obs, np.array([[100.0, 100.0]]))
