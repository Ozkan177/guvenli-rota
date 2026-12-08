"""Observer removal demo (extra feature, Task 12b): fastest, unseen and observer-removal route on one figure.

Usage: python scripts/demo_observer_removal.py [--task T3] [--removal-cost-s 0]
Inputs:  synthetic "hills" scene generated in memory (seed 4, 10 m, building density 0.02, 4 observers,
         make_scene defaults otherwise), task T3 as planned in Task 12 (prompt P15)
Outputs: reports/figures/demo_observer_removal.png
         reports/checks/demo_observer_removal.csv        (the three routes of the shown task)
         reports/checks/demo_observer_removal_tasks.csv  (unseen vs observer-removal route for every task)

Routes (all with day-time visibility of all observers):
- fastest (w_vis = 0): least slope-weighted cost, visibility ignored;
- unseen (w_vis = 5): no observer is removed;
- removal (w_vis = 5): the route may remove one observer when it reaches that observer's cell or one of its
  8 neighbours; after that point the removed observer's view is no longer counted. While approaching the
  observer its view still counts. Planned by routing.observer_removal.plan_with_removal.
Visible fraction = share of 1 m route samples in a cell seen by at least one observer that is still counted.
visible_all_pct measures the same route as if no observer had been removed.

This is an optional extra feature: no core module or script imports this file or observer_removal.py.
"""
import argparse
import time

from guvenli_rota.common import REPORTS
from guvenli_rota.evaluation.metrics import path_to_xy, resample_route, route_length_m, visible_fraction
from guvenli_rota.routing.observer_removal import (
    combine_visibility_layers,
    per_observer_visibility,
    plan_with_removal,
)
from guvenli_rota.routing.scene_route import plan_task
from guvenli_rota.scene.synthetic import make_scene

W_UNSEEN = 5.0
SEED = 4
RESOLUTION_M = 10
BUILDING_DENSITY = 0.02
N_OBSERVERS = 4
DEFAULT_TASK = "T3"
ROUTES = ("fastest", "unseen", "removal")


def scene_visibility(scene):
    """Per-observer day visibility layers, their sum and the run time in seconds."""
    t0 = time.perf_counter()
    layers = per_observer_visibility(scene, time="day")
    total = combine_visibility_layers(layers, scene.shape)
    return {"layers": layers, "total": total, "vis_s": time.perf_counter() - t0}


def _visible_pct(scene, path, vis):
    return 100 * visible_fraction(resample_route(path_to_xy(scene, path), 1.0), scene, vis > 0)


def plan_routes(scene, vis, task, removal_cost_s=0.0):
    """Fastest, unseen and observer-removal route for one task, or None if a route cannot be planned.

    Each route is a dict with path, xy, length_m, length_increase_pct (vs fastest), visible_pct,
    visible_all_pct, removed_observer, removal_step and astar_s. The task is planned in daylight.
    """
    task = dict(task, time="day")
    total = vis["total"]

    t0 = time.perf_counter()
    fastest = plan_task(scene, task, w_vis=0.0, visibility=total)
    fastest_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    rem = plan_with_removal(scene, task, w_vis=W_UNSEEN, visibility_layers=vis["layers"],
                            removal_cost_s=removal_cost_s)
    removal_s = time.perf_counter() - t0
    unseen = rem.baseline  # plan_task at the same w_vis, no removal
    if not (fastest.found and unseen is not None and unseen.found and rem.found):
        return None

    out = {}
    for name, path in (("fastest", fastest.path), ("unseen", unseen.path), ("removal", rem.path)):
        xy = path_to_xy(scene, path)
        all_pct = _visible_pct(scene, path, total)
        out[name] = {"path": path, "xy": xy, "length_m": route_length_m(xy), "visible_pct": all_pct,
                     "visible_all_pct": all_pct, "removed_observer": None, "removal_step": None,
                     "astar_s": fastest_s if name == "fastest" else None}
    out["removal"].update(visible_pct=100 * rem.visible_fraction, removed_observer=rem.removed_observer,
                          removal_step=rem.removal_step, astar_s=removal_s)  # includes the no-removal baseline
    for r in out.values():
        r["length_increase_pct"] = 100 * (r["length_m"] / out["fastest"]["length_m"] - 1)
    return out


def table_rows(scene, task, routes, vis, removal_cost_s):
    rows = []
    for name in ROUTES:
        r = routes[name]
        rows.append({
            "scene": scene.meta["name"], "task": task["id"], "route": name,
            "w_vis": 0.0 if name == "fastest" else W_UNSEEN,
            "removal_cost_s": removal_cost_s if name == "removal" else None,
            "removed_observer": r["removed_observer"], "removal_step": r["removal_step"],
            "length_m": round(r["length_m"], 1), "length_increase_pct": round(r["length_increase_pct"], 1),
            "visible_pct": round(r["visible_pct"], 1), "visible_all_pct": round(r["visible_all_pct"], 1),
            "astar_s": None if r["astar_s"] is None else round(r["astar_s"], 3),
            "visibility_s": round(vis["vis_s"], 3),
        })
    return rows


def task_comparison_row(scene, task, routes):
    """Unseen vs observer-removal route of one task (differences are removal minus unseen)."""
    u, r = routes["unseen"], routes["removal"]
    return {
        "scene": scene.meta["name"], "task": task["id"], "removed_observer": r["removed_observer"],
        "fastest_visible_pct": round(routes["fastest"]["visible_pct"], 1),
        "unseen_length_m": round(u["length_m"], 1), "removal_length_m": round(r["length_m"], 1),
        "length_diff_pct": round(100 * (r["length_m"] / u["length_m"] - 1), 1),
        "unseen_visible_pct": round(u["visible_pct"], 1), "removal_visible_pct": round(r["visible_pct"], 1),
        "visible_diff_pp": round(r["visible_pct"] - u["visible_pct"], 1),
    }


def plot(scene, task, routes, vis, out):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import LightSource

    h, w = scene.shape
    x0, y0 = scene.meta["origin"]
    extent = (x0, x0 + w * scene.resolution, y0 - h * scene.resolution, y0)
    rem = routes["removal"]
    removed = rem["removed_observer"]

    fig, ax = plt.subplots(figsize=(8, 8))
    shade = LightSource(azdeg=315, altdeg=45).hillshade(scene.terrain, dx=scene.resolution, dy=scene.resolution)
    ax.imshow(shade, cmap="gray", extent=extent, vmin=0, vmax=1)

    total = vis["total"]
    after = combine_visibility_layers(vis["layers"], scene.shape, exclude=removed) if removed else total
    seen = np.zeros((h, w, 4))
    seen[total > 0] = (0.95, 0.65, 0.1, 0.45)   # seen only by the removed observer: counted before removal only
    seen[after > 0] = (0.85, 0.1, 0.1, 0.35)    # seen by an observer that stays: counted along the whole route
    ax.imshow(seen, extent=extent)
    blocks = np.zeros((h, w, 4))
    blocks[scene.obstacle_mask()] = (0, 0, 0, 1)
    ax.imshow(blocks, extent=extent)

    styles = {"fastest": ("tab:orange", "-"), "unseen": ("tab:blue", "-"), "removal": ("tab:green", "--")}
    for name in ROUTES:
        r = routes[name]
        color, ls = styles[name]
        w_vis = 0 if name == "fastest" else W_UNSEEN
        extra = f", removes {removed}" if name == "removal" and removed else ""
        label = f"{name} (w_vis={w_vis:g}{extra}): {r['length_m']:.0f} m, {r['visible_pct']:.0f}% visible"
        ax.plot(r["xy"][:, 0], r["xy"][:, 1], color=color, ls=ls, lw=2.2, label=label)

    ax.plot(*task["start"], "o", color="white", mec="black", ms=9, label="start")
    ax.plot(*task["goal"], "s", color="white", mec="black", ms=9, label="goal")
    kept = [o for o in scene.observers if o["id"] != removed]
    ax.plot([o["x"] for o in kept], [o["y"] for o in kept], "^", color="red", mec="black", ms=11,
            label="observers")
    for o in scene.observers:
        ax.annotate(o["id"], (o["x"], o["y"]), xytext=(6, 6), textcoords="offset points", fontsize=8)
    if removed:
        o = next(o for o in scene.observers if o["id"] == removed)
        ax.plot(o["x"], o["y"], "^", color="white", mec="red", mew=2, ms=12, label=f"removed observer ({removed})")
        px, py = rem["xy"][rem["removal_step"]]
        ax.plot(px, py, "*", color="yellow", mec="black", ms=16, label="removal point")
        ax.plot([], [], "s", color=(0.95, 0.65, 0.1, 0.45), ms=10,
                label=f"seen only by {removed} (not counted after removal)")
    ax.plot([], [], "s", color=(0.85, 0.1, 0.1, 0.35), ms=10, label="seen by a remaining observer (day)")
    ax.plot([], [], "s", color="black", ms=10, label="buildings")

    ax.set_title(f"{scene.meta['name']}, task {task['id']}: observer removal (extra feature)")
    ax.set_xlabel("Easting (m, EPSG:32636)")
    ax.set_ylabel("Northing (m)")
    ax.ticklabel_format(useOffset=False, style="plain")
    ax.legend(loc="upper left", fontsize=7, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def main():
    import pandas as pd

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--task", default=DEFAULT_TASK, help="task shown in the figure (default T3)")
    ap.add_argument("--removal-cost-s", type=float, default=0.0, help="cost of removing an observer (default 0)")
    args = ap.parse_args()

    t_start = time.perf_counter()
    scene = make_scene("hills", SEED, RESOLUTION_M, building_density=BUILDING_DENSITY, n_observers=N_OBSERVERS)
    vis = scene_visibility(scene)

    shown, comparison = None, []
    for task in scene.tasks:
        routes = plan_routes(scene, vis, task, args.removal_cost_s)
        if routes is None:
            print(f"{task['id']}: no route, skipped")
            continue
        comparison.append(task_comparison_row(scene, task, routes))
        if task["id"] == args.task:
            shown = (task, routes)
    if shown is None:
        raise SystemExit(f"task {args.task} not found or not routable in {scene.meta['name']}")

    (REPORTS / "figures").mkdir(parents=True, exist_ok=True)
    (REPORTS / "checks").mkdir(parents=True, exist_ok=True)
    task, routes = shown
    plot(scene, task, routes, vis, REPORTS / "figures" / "demo_observer_removal.png")
    df = pd.DataFrame(table_rows(scene, task, routes, vis, args.removal_cost_s))
    df["removal_step"] = df["removal_step"].astype("Int64")
    df.to_csv(REPORTS / "checks" / "demo_observer_removal.csv", index=False, lineterminator="\n")
    cmp_df = pd.DataFrame(comparison)
    cmp_df.to_csv(REPORTS / "checks" / "demo_observer_removal_tasks.csv", index=False, lineterminator="\n")

    print(df.to_string(index=False))
    print()
    print(cmp_df.to_string(index=False))
    n_removed = int(cmp_df["removed_observer"].notna().sum())
    print(f"\nobserver removed in {n_removed} of {len(cmp_df)} tasks; total {time.perf_counter() - t_start:.1f} s")


if __name__ == "__main__":
    main()
