import importlib.util
from pathlib import Path

import pytest

from guvenli_rota.scene.synthetic import make_scene

_spec = importlib.util.spec_from_file_location(
    "demo_observer_removal", Path(__file__).resolve().parents[1] / "scripts" / "demo_observer_removal.py")
demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo)


@pytest.fixture(scope="module")
def small_scene():
    scene = make_scene("hills", 0, 10, building_density=0.02, n_observers=2, n_tasks=3, size_m=600)
    vis = demo.scene_visibility(scene)
    routes = {t["id"]: demo.plan_routes(scene, vis, t) for t in scene.tasks}
    return scene, vis, routes


def test_three_routes_connect_task_and_avoid_buildings(small_scene):
    scene, _, routes = small_scene
    mask = scene.obstacle_mask()
    for task in scene.tasks:
        r = routes[task["id"]]
        assert r is not None and set(r) == set(demo.ROUTES)
        for route in r.values():
            assert route["path"][0] == scene.world_to_cell(*task["start"])
            assert route["path"][-1] == scene.world_to_cell(*task["goal"])
            assert not any(mask[p] for p in route["path"])
            assert 0.0 <= route["visible_pct"] <= route["visible_all_pct"] + 1e-9 <= 100.0 + 1e-9
        assert r["fastest"]["length_increase_pct"] == 0.0


def test_removal_happens_next_to_the_removed_observer(small_scene):
    scene, _, routes = small_scene
    cells = {o["id"]: scene.world_to_cell(o["x"], o["y"]) for o in scene.observers}
    for r in routes.values():
        rem = r["removal"]
        if rem["removed_observer"] is None:
            assert rem["removal_step"] is None
            assert rem["visible_pct"] == pytest.approx(rem["visible_all_pct"])
            continue
        (pr, pc), (orow, ocol) = rem["path"][rem["removal_step"]], cells[rem["removed_observer"]]
        assert max(abs(pr - orow), abs(pc - ocol)) <= 1


def test_huge_removal_cost_gives_the_unseen_route(small_scene):
    scene, vis, _ = small_scene
    task = scene.tasks[0]
    r = demo.plan_routes(scene, vis, task, removal_cost_s=1e12)
    assert r["removal"]["removed_observer"] is None
    assert r["removal"]["length_m"] == pytest.approx(r["unseen"]["length_m"])
    assert r["removal"]["visible_pct"] == pytest.approx(r["unseen"]["visible_pct"])


def test_table_rows_and_task_comparison(small_scene):
    scene, vis, routes = small_scene
    task = scene.tasks[0]
    r = routes[task["id"]]
    rows = demo.table_rows(scene, task, r, vis, 0.0)
    assert [row["route"] for row in rows] == list(demo.ROUTES)
    assert [row["w_vis"] for row in rows] == [0.0, demo.W_UNSEEN, demo.W_UNSEEN]
    cmp = demo.task_comparison_row(scene, task, r)
    assert cmp["visible_diff_pp"] == pytest.approx(
        round(r["removal"]["visible_pct"] - r["unseen"]["visible_pct"], 1), abs=0.11)
    assert cmp["removed_observer"] == r["removal"]["removed_observer"]
