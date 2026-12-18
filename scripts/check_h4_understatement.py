"""Diagnostic check for section 8.6: why 5 m and 10 m grids slightly understate visibility vs ground truth.

Replays the 5 m and 10 m routes of the Task 8 experiment (hills, seeds 0-4, building densities 0.02 and 0.10,
4 observers, 10 tasks, w_vis = 5) and isolates four candidate mechanisms:
1. Obstacle-cell zeroing in visibility_cost: share of 1 m route samples falling inside scene.obstacle_mask().
2. Cell-centre target lookup vs exact 1 m sample coordinates: est - gt evaluated at each sample's cell centre.
3. Bilinear interpolation across rasterised building walls in line_of_sight: replacing _bilinear(surface) with
   _bilinear(terrain) + nearest(obstacle_heights) on the exact same route cells.
4. Terrain-only difference: est - gt on the same routes with all obstacles removed.

Usage: python scripts/check_h4_understatement.py
Output: reports/checks/h4_understatement.csv
"""
import argparse
import csv
import time

import numpy as np

from guvenli_rota.common import REPORTS
from guvenli_rota.connectivity.line_of_sight import CHUNK_CELLS, _bilinear
from guvenli_rota.evaluation.metrics import path_to_xy, resample_route, visible_fraction
from guvenli_rota.routing.scene_route import plan_task, scene_visibility
from guvenli_rota.scene import Scene
from guvenli_rota.scene.synthetic import make_scene
from guvenli_rota.visibility.ground_truth import point_visible, scene_to_mesh
from guvenli_rota.visibility.observer import _observer_range_fov, _within_fov, _world_to_cell

OUT = REPORTS / "checks" / "h4_understatement.csv"
SEEDS = (0, 1, 2, 3, 4)
DENSITIES = (0.02, 0.10)
RESOLUTIONS = (5, 10)
N_OBSERVERS = 4
N_TASKS = 10
W_VIS = 5.0
STEP_M = 1.0
TARGET_HEIGHT_M = 1.7

FIELDS = [
    "building_density", "resolution_m", "n_routes",
    "mean_error_gt_pp", "n_over", "n_under", "n_equal",
    "max_samples_in_obstacle_mask_pct",
    "mean_error_gt_cell_centre_pp", "n_over_cc", "n_under_cc",
    "mean_error_nearest_obs_pp", "n_over_nobs", "n_under_nobs",
    "mean_error_terrain_only_pp",
]


def _los_at_targets(terrain, obs_heights, antenna, target_rc, cell_size, antenna_height, receiver_height,
                    max_range, nearest_obstacles=False):
    """Evaluate line_of_sight only at the given (M, 2) target cell indices."""
    rows, cols = terrain.shape
    ar, ac = antenna
    surface = terrain + obs_heights
    z_antenna = surface[ar, ac] + antenna_height

    tr = target_rc[:, 0]
    tc = target_rc[:, 1]
    dr = tr - ar
    dc = tc - ac
    dist = np.hypot(dr, dc) * cell_size

    out = np.zeros(len(target_rc), dtype=bool)
    out[(dr == 0) & (dc == 0)] = True

    idx = np.flatnonzero((dist <= max_range) & ((dr != 0) | (dc != 0)))
    if len(idx) == 0:
        return out
    idx = idx[np.argsort(dist[idx], kind="stable")]
    n_steps = np.maximum(np.ceil(dist[idx] / cell_size).astype(int), 1)
    z_target_all = surface[tr[idx], tc[idx]] + receiver_height

    start = 0
    while start < len(idx):
        stop = min(len(idx), start + max(CHUNK_CELLS // int(n_steps[start]), 1))
        while stop - start > 1 and (stop - start) * int(n_steps[stop - 1]) > CHUNK_CELLS:
            stop = start + max(CHUNK_CELLS // int(n_steps[stop - 1]), 1)
        sel = slice(start, stop)
        n = n_steps[sel][:, None]
        k = np.arange(1, int(n_steps[stop - 1]))[None, :]
        frac = k / n
        valid = k < n

        r = ar + dr[idx[sel]][:, None] * frac
        c = ac + dc[idx[sel]][:, None] * frac
        if nearest_obstacles:
            ri = np.clip(np.rint(r).astype(int), 0, rows - 1)
            ci = np.clip(np.rint(c).astype(int), 0, cols - 1)
            prof = _bilinear(terrain, r, c) + obs_heights[ri, ci]
        else:
            prof = _bilinear(surface, r, c)

        z_target = z_target_all[sel][:, None]
        line = z_antenna + (z_target - z_antenna) * frac
        with np.errstate(invalid="ignore"):
            blocked = (valid & (prof > line)).any(axis=1)
        out[idx[sel]] = ~blocked & ~np.isnan(z_target[:, 0])
        start = stop
    return out


def _visible_mask_at_cells(scene, target_rc, time="day", nearest_obstacles=False):
    """Bool per target cell in target_rc: visible to at least one observer (obstacle cells zeroed)."""
    terrain = np.asarray(scene.terrain, dtype="float64")
    obs_h = np.zeros_like(terrain) if scene.meta["terrain_is_surface"] else scene.obstacle_heights().astype("float64")
    surface = terrain + obs_h
    h, w = surface.shape
    obs_mask = scene.obstacle_mask()

    seen = np.zeros(len(target_rc), dtype=bool)
    tr, tc = target_rc[:, 0], target_rc[:, 1]
    for obs in scene.observers:
        ar, ac = _world_to_cell(float(obs["x"]), float(obs["y"]), scene.meta["origin"], scene.resolution, (h, w))
        max_range, fov_deg, heading = _observer_range_fov(obs, time)
        vis = _los_at_targets(
            terrain, obs_h, (ar, ac), target_rc, scene.resolution,
            float(obs["eye_height_m"]), TARGET_HEIGHT_M, max_range,
            nearest_obstacles=nearest_obstacles,
        )
        if fov_deg < 360.0:
            vis &= _within_fov(tc - ac, ar - tr, fov_deg, heading)
        near = (np.abs(tr - ar) <= 1) & (np.abs(tc - ac) <= 1)
        vis[near] = ~np.isnan(surface[tr[near], tc[near]])
        seen |= vis

    seen[obs_mask[tr, tc]] = False
    return seen


def _gt_visible(scene_5m, mesh, pts):
    seen = np.zeros(len(pts), dtype=bool)
    for obs in scene_5m.observers:
        rem = np.flatnonzero(~seen)
        if len(rem) == 0:
            break
        seen[rem] = point_visible(scene_5m, obs, pts[rem], time="day", target_height=TARGET_HEIGHT_M, mesh=mesh)
    return seen


def _sign_counts(diffs):
    arr = np.asarray(diffs, dtype=float)
    return int((arr > 0).sum()), int((arr < 0).sum()), int((arr == 0).sum())


def run_check(seeds=SEEDS, densities=DENSITIES, resolutions=RESOLUTIONS):
    summary = []
    for density in densities:
        per_res = {res: {
            "err_gt": [], "err_cc": [], "err_nobs": [], "err_bare": [], "obs_pct": []
        } for res in resolutions}

        for seed in seeds:
            t_seed = time.perf_counter()
            s5 = make_scene("hills", seed, 5, building_density=density, n_observers=N_OBSERVERS, n_tasks=N_TASKS)
            mesh = scene_to_mesh(s5)
            s5_bare = Scene(meta=dict(s5.meta), terrain=s5.terrain, obstacles=[],
                            observers=s5.observers, tasks=s5.tasks)
            mesh_bare = scene_to_mesh(s5_bare)

            for res in resolutions:
                scene = s5 if res == 5 else make_scene(
                    "hills", seed, res, building_density=density, n_observers=N_OBSERVERS, n_tasks=N_TASKS)
                vis_grid = scene_visibility(scene, "day")
                obs_mask = scene.obstacle_mask()
                s_bare = s5_bare if res == 5 else Scene(
                    meta=dict(scene.meta), terrain=scene.terrain, obstacles=[],
                    observers=scene.observers, tasks=scene.tasks)

                route_pts = []
                route_cells = []
                for task in scene.tasks:
                    for w in (0.0, W_VIS):
                        r = plan_task(scene, task, w_vis=w, visibility=vis_grid)
                        xy = path_to_xy(scene, r.path)
                        pts = resample_route(xy, STEP_M)
                        cells = np.array([scene.world_to_cell(x, y) for x, y in pts], dtype=np.int64)
                        route_pts.append(pts)
                        route_cells.append(cells)

                all_cells = np.vstack(route_cells)
                uniq_cells, inv = np.unique(all_cells, axis=0, return_inverse=True)
                nobs_uniq = _visible_mask_at_cells(scene, uniq_cells, time="day", nearest_obstacles=True)
                bare_uniq = _visible_mask_at_cells(s_bare, uniq_cells, time="day", nearest_obstacles=False)

                cc_world_uniq = np.array([scene.cell_to_world(int(r), int(c)) for r, c in uniq_cells])
                gt_cc_uniq = _gt_visible(s5, mesh, cc_world_uniq)

                offset = 0
                for pts, cells in zip(route_pts, route_cells):
                    m = len(pts)
                    idx_u = inv[offset:offset + m]
                    offset += m

                    est = round(100.0 * visible_fraction(pts, scene, vis_grid > 0), 2)
                    gt = round(100.0 * float(_gt_visible(s5, mesh, pts).mean()), 2)
                    gt_cc = round(100.0 * float(gt_cc_uniq[idx_u].mean()), 2)
                    est_nobs = round(100.0 * float(nobs_uniq[idx_u].mean()), 2)

                    est_bare = round(100.0 * float(bare_uniq[idx_u].mean()), 2)
                    gt_bare = round(100.0 * float(_gt_visible(s5_bare, mesh_bare, pts).mean()), 2)

                    in_obs = 100.0 * float(obs_mask[cells[:, 0], cells[:, 1]].mean())

                    bag = per_res[res]
                    bag["err_gt"].append(round(est - gt, 2))
                    bag["err_cc"].append(round(est - gt_cc, 2))
                    bag["err_nobs"].append(round(est_nobs - gt, 2))
                    bag["err_bare"].append(round(est_bare - gt_bare, 2))
                    bag["obs_pct"].append(in_obs)

            print(f"density {density:g}, seed {seed}: {time.perf_counter() - t_seed:.1f} s", flush=True)

        for res in resolutions:
            bag = per_res[res]
            over, under, eq = _sign_counts(bag["err_gt"])
            over_cc, under_cc, _ = _sign_counts(bag["err_cc"])
            over_no, under_no, _ = _sign_counts(bag["err_nobs"])
            summary.append({
                "building_density": density,
                "resolution_m": res,
                "n_routes": len(bag["err_gt"]),
                "mean_error_gt_pp": round(float(np.mean(bag["err_gt"])), 2),
                "n_over": over,
                "n_under": under,
                "n_equal": eq,
                "max_samples_in_obstacle_mask_pct": round(float(np.max(bag["obs_pct"])), 4),
                "mean_error_gt_cell_centre_pp": round(float(np.mean(bag["err_cc"])), 2),
                "n_over_cc": over_cc,
                "n_under_cc": under_cc,
                "mean_error_nearest_obs_pp": round(float(np.mean(bag["err_nobs"])), 2),
                "n_over_nobs": over_no,
                "n_under_nobs": under_no,
                "mean_error_terrain_only_pp": round(float(np.mean(bag["err_bare"])), 2),
            })
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--building-density", type=float, nargs="+", default=list(DENSITIES))
    parser.add_argument("--resolutions", type=int, nargs="+", default=list(RESOLUTIONS))
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    rows = run_check(args.seeds, args.building_density, args.resolutions)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nWrote {OUT} in {time.perf_counter() - t0:.1f} s:")
    for r in rows:
        print(
            f"  density={r['building_density']:<4g} res={r['resolution_m']:>2}m "
            f"orig={r['mean_error_gt_pp']:+.2f}pp ({r['n_over']}/{r['n_under']}/{r['n_equal']}) | "
            f"in_obs={r['max_samples_in_obstacle_mask_pct']:.2f}% | "
            f"vs_gt_cc={r['mean_error_gt_cell_centre_pp']:+.2f}pp ({r['n_over_cc']}/{r['n_under_cc']}) | "
            f"nearest_obs={r['mean_error_nearest_obs_pp']:+.2f}pp ({r['n_over_nobs']}/{r['n_under_nobs']}) | "
            f"terrain_only={r['mean_error_terrain_only_pp']:+.2f}pp"
        )


if __name__ == "__main__":
    main()
