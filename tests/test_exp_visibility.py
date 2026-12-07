import csv
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from guvenli_rota.routing.scene_route import scene_visibility
from guvenli_rota.scene.synthetic import make_scene

_spec = importlib.util.spec_from_file_location(
    "exp_visibility", Path(__file__).resolve().parents[1] / "scripts" / "exp_visibility.py")
exp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(exp)

SMALL = dict(building_density=0.05, n_observers=2, n_tasks=2, size_m=600)
SEEDS = (0, 1)
RESOLUTIONS = (5, 10, 30)


@pytest.fixture(scope="module")
def rows():
    out = []
    for seed in SEEDS:
        out += exp.run_seed(seed, RESOLUTIONS, 5.0, **SMALL)
    return out


def test_one_row_per_seed_resolution_task_and_route(rows):
    assert len(rows) == len(SEEDS) * len(RESOLUTIONS) * SMALL["n_tasks"] * 2
    keys = {(r["seed"], r["resolution_m"], r["task"], r["route"]) for r in rows}
    assert len(keys) == len(rows)
    assert all(r["status"] == "ok" for r in rows)


def test_estimate_equals_reference_at_5m(rows):
    at5 = [r for r in rows if r["resolution_m"] == 5]
    assert at5
    for r in at5:
        assert r["visible_est_pct"] == r["visible_ref_pct"]
        assert r["error_pp"] == 0


def test_row_values(rows):
    for r in rows:
        assert 0 <= r["visible_est_pct"] <= 100 and 0 <= r["visible_ref_pct"] <= 100
        assert r["error_pp"] == pytest.approx(r["visible_est_pct"] - r["visible_ref_pct"], abs=0.011)
        assert r["length_m"] > 0
        assert r["w_vis"] == (0.0 if r["route"] == "fastest" else 5.0)
        if r["route"] == "fastest":
            assert r["length_increase_pct"] == 0.0


def test_scenes_share_points_and_mismatch_is_caught():
    scenes = exp.make_scenes(0, (5, 30), **SMALL)
    assert scenes[5].tasks == scenes[30].tasks and scenes[5].observers == scenes[30].observers
    scenes[30].tasks[0] = dict(scenes[30].tasks[0], start=[1.0, 1.0])
    with pytest.raises(ValueError, match="tasks differ"):
        exp.check_same_points(scenes)


def test_reference_resolution_is_required():
    with pytest.raises(ValueError, match="5 m reference"):
        exp.run_seed(0, (10, 30), **SMALL)


def test_blocked_start_is_written_as_skipped(tmp_path):
    scene = make_scene("hills", 0, 5, **SMALL)
    vis = scene_visibility(scene, "day")
    r, c = np.argwhere(scene.obstacle_mask())[0]
    task = dict(scene.tasks[0], start=list(scene.cell_to_world(r, c)))

    rows = exp.task_rows(0, scene, task, vis, 0.0, scene, vis)
    assert [row["status"] for row in rows] == ["skipped", "skipped"]
    assert all("blocked" in row["reason"] for row in rows)
    assert all(row["length_m"] is None and row["visible_ref_pct"] is None for row in rows)

    path = tmp_path / "exp.csv"
    exp.write_csv(path, rows, exp.ROW_FIELDS)
    with open(path, newline="", encoding="utf-8") as f:
        written = list(csv.DictReader(f))
    assert [w["status"] for w in written] == ["skipped", "skipped"]
    assert "blocked" in written[0]["reason"]
    assert written[0]["length_m"] == "" and written[0]["error_pp"] == ""
    assert written[0]["task"] == task["id"] and written[1]["route"] == "unseen"


def _row(task, route, ref, est, increase, status="ok"):
    row = dict.fromkeys(exp.ROW_FIELDS)
    row.update(seed=0, resolution_m=30, task=task, route=route, status=status)
    if status == "ok":
        row.update(visible_ref_pct=ref, visible_est_pct=est, error_pp=est - ref, length_increase_pct=increase)
    return row


def test_summary_on_a_hand_computed_table():
    fastest = [10.0, 20.0, 30.0, 40.0, 50.0]
    unseen = [9.0, 18.0, 27.0, 36.0, 45.0]      # differences -1..-5: all lower, no ties
    increase = [10.0, 20.0, 30.0, 40.0, 50.0]
    rows = []
    for i in range(5):
        rows.append(_row(f"T{i + 1}", "fastest", fastest[i], fastest[i] + 2, 0.0))
        rows.append(_row(f"T{i + 1}", "unseen", unseen[i], unseen[i] + 2, increase[i]))
    rows += [_row("T6", "fastest", None, None, None, "skipped"), _row("T6", "unseen", None, None, None, "skipped")]

    (s,) = exp.summarize(rows)
    assert (s["resolution_m"], s["n_routes"], s["n_skipped"], s["n_pairs"]) == (30, 12, 2, 5)
    assert (s["h5_q1_fastest_pct"], s["h5_median_fastest_pct"], s["h5_q3_fastest_pct"]) == (20, 30, 40)
    assert s["h5_median_unseen_pct"] == 27 and s["h5_median_diff_pp"] == -3
    assert (s["h5_n_unseen_lower"], s["h5_n_unseen_higher"], s["h5_n_equal"]) == (5, 0, 0)
    # exact two-sided Wilcoxon signed-rank test, n = 5, all differences negative: p = 2 / 2**5
    assert s["h5_wilcoxon_p"] == pytest.approx(0.0625)
    assert s["h5_rank_biserial"] == -1.0
    assert s["median_length_increase_pct"] == 30
    # the estimate is the reference + 2 pp on every route
    assert s["h4_spearman_rho"] == pytest.approx(1.0)
    assert s["h4_mean_abs_diff_pp"] == pytest.approx(2.0)
    assert s["h4_median_error_pp"] == pytest.approx(2.0)
    assert "not ground truth" in s["note"]


def test_summary_notes_that_h4_is_trivial_at_5m(rows):
    by_res = {s["resolution_m"]: s for s in exp.summarize(rows)}
    assert set(by_res) == set(RESOLUTIONS)
    assert "perfect by definition" in by_res[5]["note"]
    assert by_res[5]["h4_mean_abs_diff_pp"] == 0.0
    assert "perfect by definition" not in by_res[30]["note"]


def test_rows_record_the_building_density(rows):
    assert {r["building_density"] for r in rows} == {SMALL["building_density"]}


def test_summary_keeps_building_densities_apart():
    rows = []
    for density, offset in ((0.02, 0.0), (0.10, 1.0)):
        for i in range(3):
            for route, ref in (("fastest", 10.0 * (i + 1) + offset), ("unseen", float(i) + offset)):
                row = _row(f"T{i + 1}", route, ref, ref, 0.0 if route == "fastest" else 5.0)
                row["building_density"] = density
                rows.append(row)

    summary = exp.summarize(rows)
    assert [(s["building_density"], s["resolution_m"]) for s in summary] == [(0.02, 30), (0.10, 30)]
    assert [s["n_pairs"] for s in summary] == [3, 3]
    assert [s["h5_median_fastest_pct"] for s in summary] == [20.0, 21.0]


def test_without_raycast_the_ground_truth_columns_stay_empty(rows):
    assert all(r["visible_gt_pct"] is None and r["error_gt_pp"] is None for r in rows)
    for s in exp.summarize(rows):
        assert s["h4gt_n_routes"] is None and s["h4gt_mean_abs_diff_pp"] is None
        assert "run with --raycast" in s["note"]


def test_raycast_adds_ground_truth_to_every_planned_route():
    pytest.importorskip("trimesh")
    pytest.importorskip("rtree")
    rows = exp.run_seed(0, RESOLUTIONS, 5.0, raycast_step_m=5.0, **SMALL)
    ok = [r for r in rows if r["status"] == "ok"]
    assert ok
    for r in ok:
        assert 0.0 <= r["visible_gt_pct"] <= 100.0
        assert r["error_gt_pp"] == pytest.approx(r["visible_est_pct"] - r["visible_gt_pct"], abs=0.011)
        assert r["raycast_s"] >= 0.0
    by_res = {s["resolution_m"]: s for s in exp.summarize(rows)}
    assert by_res[5]["h4gt_n_routes"] == len([r for r in ok if r["resolution_m"] == 5])
    assert "ray-traced ground truth" in by_res[30]["note"]


def test_ground_truth_function_on_a_hand_made_scene():
    pytest.importorskip("trimesh")
    pytest.importorskip("rtree")
    scene = make_scene("flat", 0, 5, building_density=0.0, n_observers=1, n_tasks=1, size_m=600)
    gt = exp.ground_truth_fn(scene, step_m=5.0)
    obs = scene.observers[0]
    near = np.array([[obs["x"] + 5.0, obs["y"]], [obs["x"] + 50.0, obs["y"]]])
    assert gt(near) == 1.0   # flat ground, no obstacles, inside the day range: every sample is seen


def test_summary_h4_against_ground_truth_on_a_hand_computed_table():
    rows = []
    for i, gt in enumerate([10.0, 20.0, 30.0, 40.0]):
        for route in ("fastest", "unseen"):
            row = _row(f"T{i + 1}", route, gt, gt + 3.0, 0.0)
            row.update(visible_gt_pct=gt, error_gt_pp=3.0)
            rows.append(row)
    (s,) = exp.summarize(rows)
    assert s["h4gt_n_routes"] == 8
    assert s["h4gt_spearman_rho"] == pytest.approx(1.0)
    assert s["h4gt_mean_abs_diff_pp"] == pytest.approx(3.0)
    assert s["h4gt_median_error_pp"] == pytest.approx(3.0)
    assert "ray-traced ground truth" in s["note"]
