"""Task 8, first experiment: visible share of the fastest and the unseen route, and how much the grid
resolution changes the planner's own estimate of it.

Usage: python scripts/exp_visibility.py [--seeds 0 1 2 3 4] [--resolutions 5 10 30] [--w-vis 5]
                                        [--building-density 0.1 ...] [--n-observers 3] [--n-tasks 10]
                                        [--raycast] [--raycast-step-m 1] [--raycast-mesh-res 5]
Outputs: reports/checks/exp_visibility.csv          one row per (building_density, seed, resolution_m, task,
                                                    route)
         reports/checks/exp_visibility_summary.csv  one row per (building_density, resolution_m)

Several building densities can be run in one call (e.g. --building-density 0.02 0.1); every row carries its
building_density, so the two settings stay apart in both tables.

Scenes: make_scene("hills", seed, resolution) for every seed and resolution, with make_scene's own defaults
for building density, observers and tasks unless given. Obstacles, observers and tasks are generated on the
5 m terrain, so they are the same at every resolution; check_same_points() verifies this before planning.

Routes: the day-time visibility layer of each scene is computed once (routing.scene_route.scene_visibility)
and every task is planned twice with routing.scene_route.plan_task: the fastest route (w_vis = 0) and the
unseen route (w_vis = W, default 5 as in scripts/demo_unseen_route.py). "Fastest" means least
slope-weighted cost, not least length.

Visible share (evaluation.metrics): the route's cell centres are resampled every 1 m and each sample is
looked up
- in the visibility layer of the route's own scene: visible_est_pct, what the planner believed;
- in the visibility layer of the 5 m scene of the same seed: visible_ref_pct, the reference.
error_pp = visible_est_pct - visible_ref_pct, in percentage points. At 5 m both come from the same grid, so
error_pp is 0 by definition. The reference is the 5 m grid, not ground truth.

With --raycast, every route is also measured against ray-traced ground truth (visibility.ground_truth,
Task 10): the scene of the seed at --raycast-mesh-res metres (default 5) is turned into a triangle mesh once
(terrain plus the obstacle polygons as prisms, not rasterised, so small buildings are kept exactly), the route
is resampled every --raycast-step-m metres (default 1, as for the grid estimate), and a sample counts as seen
when at least one observer has a clear 3-D ray to it: visible_gt_pct. This needs Embree (the embreex package)
to be practical: with it, one seed (60 routes, about 180 km) takes about 30 s on one desktop; without it, the
same seed did not finish in an hour, and a coarser mesh and step (e.g. --raycast-mesh-res 10
--raycast-step-m 10) are needed. On 20 routes, Embree and trimesh's own ray-triangle backend gave identical
visible shares. error_gt_pp = visible_est_pct - visible_gt_pct. Unlike error_pp,
this is not 0 at 5 m. A coarse route can cross a small building that its own grid does not block; samples
inside a prism are not seen by the ray caster, so that error shows up in error_gt_pp as well. Needs trimesh
and rtree (requirements.txt).

Summary per building density and resolution:
- H5 (does the unseen route stay out of sight more?): paired_summary of the reference visibility of the
  fastest (a) and the unseen route (b) over tasks where both were planned: medians, quartiles, sign counts,
  Wilcoxon signed-rank p and rank-biserial correlation (negative = unseen route less visible), plus the
  length increase of the unseen route.
- H4 (how far is the grid estimate from the reference?): agreement(estimate, reference) over all planned
  routes (Spearman rho, p, mean absolute difference) and the median and quartiles of error_pp.
- H4 against ground truth (only with --raycast): the same statistics for visible_est_pct vs visible_gt_pct,
  in the h4gt_* columns.

A route that cannot be planned (A* finds no route, or ValueError because the start or goal cell is blocked or
too steep) is written with status=skipped and the reason, and the run goes on.
"""
import argparse
import csv
import inspect
import math
import time

import numpy as np

from guvenli_rota.common import REPORTS
from guvenli_rota.evaluation.metrics import (agreement, length_increase, paired_summary, path_to_xy,
                                             resample_route, route_length_m, visible_fraction)
from guvenli_rota.routing.scene_route import plan_task, scene_visibility
from guvenli_rota.scene.synthetic import SIZE_M, make_scene

KIND = "hills"
SEEDS = (0, 1, 2, 3, 4)
RESOLUTIONS = (5, 10, 30)
REFERENCE_RES = 5
W_VIS = 5.0
STEP_M = 1.0
RAYCAST_STEP_M = STEP_M
RAYCAST_MESH_RES = REFERENCE_RES
SCENE_DEFAULTS = {name: p.default for name, p in inspect.signature(make_scene).parameters.items()
                  if p.default is not inspect.Parameter.empty}
OUT = REPORTS / "checks" / "exp_visibility.csv"
OUT_SUMMARY = REPORTS / "checks" / "exp_visibility_summary.csv"

ROW_FIELDS = ["building_density", "seed", "resolution_m", "task", "route", "w_vis", "status", "reason", "length_m",
              "length_increase_pct", "visible_est_pct", "visible_ref_pct", "error_pp", "astar_s", "visibility_s",
              "visible_gt_pct", "error_gt_pp", "raycast_s"]
SUMMARY_FIELDS = [
    "building_density", "resolution_m", "n_routes", "n_skipped", "n_pairs",
    "h5_median_fastest_pct", "h5_q1_fastest_pct", "h5_q3_fastest_pct",
    "h5_median_unseen_pct", "h5_q1_unseen_pct", "h5_q3_unseen_pct",
    "h5_median_diff_pp", "h5_q1_diff_pp", "h5_q3_diff_pp",
    "h5_n_unseen_lower", "h5_n_unseen_higher", "h5_n_equal", "h5_wilcoxon_p", "h5_rank_biserial",
    "median_length_increase_pct", "q1_length_increase_pct", "q3_length_increase_pct",
    "h4_spearman_rho", "h4_spearman_p", "h4_mean_abs_diff_pp",
    "h4_median_error_pp", "h4_q1_error_pp", "h4_q3_error_pp",
    "h4gt_n_routes", "h4gt_spearman_rho", "h4gt_spearman_p", "h4gt_mean_abs_diff_pp",
    "h4gt_median_error_pp", "h4gt_q1_error_pp", "h4gt_q3_error_pp",
    "note",
]


def make_scenes(seed, resolutions=RESOLUTIONS, building_density=SCENE_DEFAULTS["building_density"],
                n_observers=SCENE_DEFAULTS["n_observers"], n_tasks=SCENE_DEFAULTS["n_tasks"], size_m=SIZE_M):
    """{resolution_m: Scene} of one seed, checked to share obstacles, observers and tasks."""
    scenes = {res: make_scene(KIND, seed, res, building_density=building_density, n_observers=n_observers,
                              n_tasks=n_tasks, size_m=size_m)
              for res in resolutions}
    check_same_points(scenes)
    return scenes


def check_same_points(scenes):
    """Raise ValueError unless all scenes have the same obstacles, observers and tasks."""
    (res0, first), *rest = scenes.items()
    for res, scene in rest:
        for part in ("obstacles", "observers", "tasks"):
            if getattr(scene, part) != getattr(first, part):
                raise ValueError(f"{part} differ between the {res0:g} m and {res:g} m scenes")


def plan(scene, task, w_vis, visibility):
    """(AStarResult or None, reason, seconds) for one route; None when it cannot be planned."""
    t0 = time.perf_counter()
    try:
        res = plan_task(scene, task, w_vis=w_vis, visibility=visibility)
    except ValueError as e:
        return None, str(e), time.perf_counter() - t0
    seconds = time.perf_counter() - t0
    if not res.found:
        return None, "A* found no route", seconds
    return res, "", seconds


def task_rows(seed, scene, task, visibility, visibility_s, ref_scene, ref_visibility, w_vis=W_VIS,
              ground_truth=None):
    """Rows for the fastest and the unseen route of one task.

    visibility is the scene's own scene_visibility layer, ref_visibility the one of ref_scene (5 m).
    ground_truth, if given, maps a route polyline (N, 2) to its ray-traced visible share in [0, 1].
    """
    rows, xys = [], {}
    for route, w in (("fastest", 0.0), ("unseen", float(w_vis))):
        res, reason, astar_s = plan(scene, task, w, visibility)
        row = dict.fromkeys(ROW_FIELDS)
        row.update(seed=seed, resolution_m=int(scene.resolution), task=task["id"], route=route, w_vis=w,
                   reason=reason, astar_s=round(astar_s, 3), visibility_s=round(visibility_s, 3))
        if res is None:
            row["status"] = "skipped"
        else:
            xy = path_to_xy(scene, res.path)
            pts = resample_route(xy, STEP_M)
            est = round(100 * visible_fraction(pts, scene, visibility > 0), 2)
            ref = round(100 * visible_fraction(pts, ref_scene, ref_visibility > 0), 2)
            row.update(status="ok", length_m=round(route_length_m(xy), 1), visible_est_pct=est,
                       visible_ref_pct=ref, error_pp=round(est - ref, 2))
            if ground_truth is not None:
                t0 = time.perf_counter()
                gt = round(100 * ground_truth(xy), 2)
                row.update(visible_gt_pct=gt, error_gt_pp=round(est - gt, 2),
                           raycast_s=round(time.perf_counter() - t0, 3))
            xys[route] = xy
        rows.append(row)
    if "fastest" in xys:
        rows[0]["length_increase_pct"] = 0.0
        if "unseen" in xys and route_length_m(xys["fastest"]) > 0:
            rows[1]["length_increase_pct"] = round(length_increase(xys["unseen"], xys["fastest"]), 2)
    return rows


def ground_truth_fn(scene, step_m=RAYCAST_STEP_M):
    """Route polyline -> ray-traced visible share in [0, 1] on the mesh of scene (built once)."""
    from guvenli_rota.visibility.ground_truth import route_visibility, scene_to_mesh

    mesh = scene_to_mesh(scene)
    return lambda xy: route_visibility(scene, xy, "day", step_m=step_m, mesh=mesh)


def run_seed(seed, resolutions=RESOLUTIONS, w_vis=W_VIS, raycast_step_m=None, raycast_mesh_res=RAYCAST_MESH_RES,
             **scene_kw):
    """All rows of one seed: every resolution, every task, fastest and unseen route.

    Each row records the scene's building density, so runs with different densities can share one table.
    raycast_step_m (None = off) adds the ray-traced ground truth, sampled every raycast_step_m metres, on the
    mesh of the raycast_mesh_res scene of the same seed.
    """
    if REFERENCE_RES not in resolutions:
        raise ValueError(f"resolutions must include the {REFERENCE_RES} m reference")
    scenes = make_scenes(seed, resolutions, **scene_kw)
    layers = {}
    for res, scene in scenes.items():
        t0 = time.perf_counter()
        layers[res] = (scene_visibility(scene, "day"), time.perf_counter() - t0)
    ref_scene, ref_vis = scenes[REFERENCE_RES], layers[REFERENCE_RES][0]
    gt = None
    if raycast_step_m is not None:
        mesh_scene = scenes.get(raycast_mesh_res) or make_scenes(seed, (REFERENCE_RES, raycast_mesh_res),
                                                                 **scene_kw)[raycast_mesh_res]
        gt = ground_truth_fn(mesh_scene, raycast_step_m)
    rows = []
    for res, scene in scenes.items():
        vis, vis_s = layers[res]
        for task in scene.tasks:
            rows += task_rows(seed, scene, task, vis, vis_s, ref_scene, ref_vis, w_vis, gt)
    density = scene_kw.get("building_density", SCENE_DEFAULTS["building_density"])
    for r in rows:
        r["building_density"] = density
    return rows


def _quartiles(values):
    q1, med, q3 = np.percentile(np.asarray(values, dtype=float), [25, 50, 75])
    return float(q1), float(med), float(q3)


def _note(res, raycast=False):
    ref = "h4_* reference = 5 m grid of the same seed"
    ref += "; h4gt_* reference = ray-traced ground truth" if raycast else ", not ground truth (run with --raycast)"
    if res == REFERENCE_RES:
        return "h4_* is perfect by definition: estimate and reference are the same 5 m grid; " + ref
    return ref


def summarize(rows):
    """One summary dict per (building_density, resolution_m) (see the module docstring)."""
    out = []
    groups = {(r["building_density"], r["resolution_m"]) for r in rows}
    for density, res in sorted(groups, key=lambda g: (-1 if g[0] is None else g[0], g[1])):
        at = [r for r in rows if (r["building_density"], r["resolution_m"]) == (density, res)]
        ok = [r for r in at if r["status"] == "ok"]
        by_route = {route: {(r["seed"], r["task"]): r for r in ok if r["route"] == route}
                    for route in ("fastest", "unseen")}
        pairs = sorted(by_route["fastest"].keys() & by_route["unseen"].keys())
        s = dict.fromkeys(SUMMARY_FIELDS)
        gt_ok = [r for r in ok if r.get("visible_gt_pct") is not None]
        s.update(building_density=density, resolution_m=res, n_routes=len(at), n_skipped=len(at) - len(ok), n_pairs=len(pairs),
                 note=_note(res, raycast=bool(gt_ok)))
        if pairs:
            h5 = paired_summary([by_route["fastest"][k]["visible_ref_pct"] for k in pairs],
                                [by_route["unseen"][k]["visible_ref_pct"] for k in pairs])
            for ours, theirs in (("fastest", "a"), ("unseen", "b")):
                for q in ("median", "q1", "q3"):
                    s[f"h5_{q}_{ours}_pct"] = h5[f"{q}_{theirs}"]
            for q in ("median", "q1", "q3"):
                s[f"h5_{q}_diff_pp"] = h5[f"{q}_diff"]
            s.update(h5_n_unseen_lower=h5["n_negative"], h5_n_unseen_higher=h5["n_positive"],
                     h5_n_equal=h5["n_zero"], h5_wilcoxon_p=h5["p_value"], h5_rank_biserial=h5["rank_biserial"])
            (s["q1_length_increase_pct"], s["median_length_increase_pct"],
             s["q3_length_increase_pct"]) = _quartiles([by_route["unseen"][k]["length_increase_pct"]
                                                         for k in pairs])
        if len(ok) >= 2:
            h4 = agreement([r["visible_est_pct"] for r in ok], [r["visible_ref_pct"] for r in ok])
            s.update(h4_spearman_rho=h4["spearman_rho"], h4_spearman_p=h4["p_value"],
                     h4_mean_abs_diff_pp=h4["mean_abs_diff"])
            s["h4_q1_error_pp"], s["h4_median_error_pp"], s["h4_q3_error_pp"] = _quartiles(
                [r["error_pp"] for r in ok])
        if gt_ok:
            s["h4gt_n_routes"] = len(gt_ok)
            s["h4gt_q1_error_pp"], s["h4gt_median_error_pp"], s["h4gt_q3_error_pp"] = _quartiles(
                [r["error_gt_pp"] for r in gt_ok])
        if len(gt_ok) >= 2:
            h4gt = agreement([r["visible_est_pct"] for r in gt_ok], [r["visible_gt_pct"] for r in gt_ok])
            s.update(h4gt_spearman_rho=h4gt["spearman_rho"], h4gt_spearman_p=h4gt["p_value"],
                     h4gt_mean_abs_diff_pp=h4gt["mean_abs_diff"])
        out.append(s)
    return out


def _cell(field, value):
    """CSV text: empty for missing values, 3 significant digits for p values, 3 decimals for other floats."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, float):
        return f"{value:.3g}" if field.endswith("_p") else f"{round(value, 3):g}"
    return value


def write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: _cell(k, r[k]) for k in fields})


def main(argv=None):
    parser = argparse.ArgumentParser(description="Task 8: visibility of fastest vs unseen routes.")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--resolutions", type=int, nargs="+", default=list(RESOLUTIONS))
    parser.add_argument("--w-vis", type=float, default=W_VIS)
    parser.add_argument("--building-density", type=float, nargs="+", default=[SCENE_DEFAULTS["building_density"]],
                        help="one or more densities; each is run over all seeds and resolutions")
    parser.add_argument("--n-observers", type=int, default=SCENE_DEFAULTS["n_observers"])
    parser.add_argument("--n-tasks", type=int, default=SCENE_DEFAULTS["n_tasks"])
    parser.add_argument("--raycast", action="store_true",
                        help="also measure every route against ray-traced ground truth (needs trimesh, rtree)")
    parser.add_argument("--raycast-step-m", type=float, default=RAYCAST_STEP_M,
                        help="sample spacing along the route for ray tracing, in metres")
    parser.add_argument("--raycast-mesh-res", type=int, default=RAYCAST_MESH_RES,
                        help="resolution of the terrain used for the ray-tracing mesh, in metres")
    args = parser.parse_args(argv)
    raycast_step_m = args.raycast_step_m if args.raycast else None
    if args.raycast:
        import trimesh

        if not trimesh.ray.has_embree:
            print("warning: Embree (embreex) is not installed; ray tracing will be very slow. "
                  "Install embreex or use e.g. --raycast-mesh-res 10 --raycast-step-m 10")
    print(f"{KIND}, seeds {args.seeds}, resolutions {args.resolutions} m, w_vis {args.w_vis:g}, "
          f"building density {args.building_density}, {args.n_observers} observers, {args.n_tasks} tasks, "
          f"ray tracing {f'every {raycast_step_m:g} m on a {args.raycast_mesh_res} m mesh' if args.raycast else 'off'}")

    t0 = time.perf_counter()
    rows = []
    for density in args.building_density:
        for seed in args.seeds:
            t_seed = time.perf_counter()
            rows += run_seed(seed, args.resolutions, args.w_vis, raycast_step_m, args.raycast_mesh_res,
                             building_density=density, n_observers=args.n_observers, n_tasks=args.n_tasks)
            print(f"building density {density:g}, seed {seed}: {time.perf_counter() - t_seed:.0f} s", flush=True)
    summary = summarize(rows)
    write_csv(OUT, rows, ROW_FIELDS)
    write_csv(OUT_SUMMARY, summary, SUMMARY_FIELDS)

    skipped = [r for r in rows if r["status"] == "skipped"]
    print(f"{len(rows)} routes, {len(skipped)} skipped")
    for r in skipped:
        print(f"  skipped: density {r['building_density']:g}, seed {r['seed']}, {r['resolution_m']} m, {r['task']}, {r['route']}: {r['reason']}")
    cols = ["building_density", "resolution_m", "n_pairs", "h5_median_fastest_pct", "h5_median_unseen_pct", "h5_wilcoxon_p",
            "h5_rank_biserial", "median_length_increase_pct", "h4_spearman_rho", "h4_mean_abs_diff_pp",
            "h4_median_error_pp"]
    if args.raycast:
        cols += ["h4gt_spearman_rho", "h4gt_mean_abs_diff_pp", "h4gt_median_error_pp"]
    print("  ".join(cols))
    for s in summary:
        print("  ".join(str(_cell(c, s[c])) for c in cols))
    total = time.perf_counter() - t0
    print(f"total {total:.0f} s ({total / 60:.1f} min); wrote {OUT.name} and {OUT_SUMMARY.name}")
    if total > 600 and not args.raycast:
        print("over 10 min: run fewer tasks per scene with --n-tasks")


if __name__ == "__main__":
    main()
