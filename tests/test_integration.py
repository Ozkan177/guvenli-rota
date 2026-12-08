"""End-to-end check of the main pipeline on small synthetic scenes (task 11a).

scene (make_scene) -> visibility (scene_visibility) -> fastest route (w_vis = 0) and unseen route (w_vis = 5)
(plan_task) -> save / load -> same routes. Scenes are 600 m x 600 m so the whole file runs in a few seconds.
"""
import pytest

from guvenli_rota.routing.scene_route import plan_task, scene_visibility
from guvenli_rota.scene import Scene
from guvenli_rota.scene.synthetic import make_scene

W_UNSEEN = 5.0

# (kind, seed, resolution_m, tower_fraction); towers make the observers see farther over the buildings
CASES = [("hills", 0, 10, 0.0), ("hills", 1, 10, 0.5), ("flat", 2, 10, 0.0), ("hills", 3, 30, 0.5)]


def small_scene(kind, seed, resolution_m, tower_fraction):
    return make_scene(kind, seed, resolution_m, building_density=0.05, n_observers=3, n_tasks=3, size_m=600,
                      min_spacing_m=150, tower_fraction=tower_fraction)


def route_pair(scene):
    vis = scene_visibility(scene)
    return [(plan_task(scene, t, w_vis=0, visibility=vis), plan_task(scene, t, w_vis=W_UNSEEN, visibility=vis))
            for t in scene.tasks]


def is_connected(path):
    return all(max(abs(r2 - r1), abs(c2 - c1)) == 1 for (r1, c1), (r2, c2) in zip(path, path[1:]))


@pytest.fixture(scope="module", params=CASES, ids=lambda c: f"{c[0]}-s{c[1]}-{c[2]}m-towers{c[3]}")
def planned(request):
    scene = small_scene(*request.param)
    return scene, route_pair(scene)


def test_both_routes_connect_start_and_goal(planned):
    scene, pairs = planned
    for task, (fastest, unseen) in zip(scene.tasks, pairs):
        start, goal = scene.world_to_cell(*task["start"]), scene.world_to_cell(*task["goal"])
        for route in (fastest, unseen):
            assert route.found
            assert route.path[0] == start and route.path[-1] == goal
            assert is_connected(route.path)


def test_no_route_enters_an_obstacle_cell(planned):
    scene, pairs = planned
    mask = scene.obstacle_mask()
    for fastest, unseen in pairs:
        assert not any(mask[p] for p in fastest.path + unseen.path)


def test_unseen_route_is_not_more_visible_than_the_fastest(planned):
    _, pairs = planned
    for fastest, unseen in pairs:
        assert unseen.visible_cells <= fastest.visible_cells
        assert unseen.visibility_cost <= fastest.visibility_cost + 1e-9  # guaranteed by the cost model


def test_saved_and_loaded_scene_gives_the_same_routes(planned, tmp_path):
    scene, pairs = planned
    scene.save(tmp_path / "scene")
    loaded = Scene.load(tmp_path / "scene")
    for (fastest, unseen), (fastest2, unseen2) in zip(pairs, route_pair(loaded)):
        for a, b in ((fastest, fastest2), (unseen, unseen2)):
            assert b.path == a.path
            assert b.cost == pytest.approx(a.cost)
            assert b.visible_cells == a.visible_cells
