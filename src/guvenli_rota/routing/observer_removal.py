"""Optional route planning with single-observer removal (extra feature, Task 12).

In this optional mode, if a route reaches an observer's cell or any of its 8 immediate
neighbours, that observer can be removed (disabled) and its visibility is no longer
counted for the remainder of the route. While approaching the observer, its visibility
is still included in the route cost.

This module is an independent extra feature: it is disabled by default and is never
imported by core routing, visibility, scene, demo, or experiment modules.

State-space search
------------------
We run A* on a layered 8-connected grid with states ``(row, col, k)``:

- ``k = 0``: no observer has been removed; active visibility is the sum of all
  per-observer visibility layers.
- ``k = i`` (``1 <= i <= N``): the ``i``-th observer (``scene.observers[i - 1]``) has
  been removed; active visibility is the sum of all layers except observer ``i``.

Spatial moves stay within the current layer ``k`` and use the exact same slope
multiplier, impassable slope threshold, blocked obstacle mask, corner-cutting rule, and
trapezoidal edge cost as ``guvenli_rota.routing.astar``.

Layer transitions ``(r, c, 0) -> (r, c, i)`` are allowed only when ``(r, c)`` is the
cell of observer ``i`` or one of its 8 immediate neighbours, with an optional
non-negative transition penalty ``removal_cost_s`` (in A* cost units, where flat
unobstructed travel costs 1.0 unit per metre, equivalent to seconds at 1 m/s nominal
speed; default ``0.0``). At most ``max_removals = 1`` observer can be removed; the
transition logic is isolated so extending to a bitmask of removed observers for
``max_removals > 1`` is straightforward.

Admissibility and consistency of the heuristic
----------------------------------------------
Let ``min_mult`` be the minimum cell multiplier across all passable cells and all
layers ``k = 0..N``. Because ``slope >= 0``, ``visibility >= 0``, and ``w_vis >= 0``,
every cell multiplier satisfies ``mult_k(cell) >= min_mult >= 1.0``. Every spatial step
of Euclidean length ``d`` therefore costs at least ``d * min_mult``, and every layer
transition costs ``removal_cost_s >= 0`` without changing ``(r, c)``. Hence

    h(r, c) = hypot(r - gr, c - gc) * cell_size * min_mult

never overestimates the remaining cost to reach the goal in any layer (admissible) and
satisfies the triangle inequality across both spatial edges and layer transitions
(consistent). Each ``(r, c, k)`` state is therefore expanded at most once, and the first
goal state popped from the open heap is globally optimal.

Usage example::

    from guvenli_rota.routing.observer_removal import (
        combine_visibility_layers, per_observer_visibility, plan_with_removal,
    )
    from guvenli_rota.routing.scene_route import plan_task

    layers = per_observer_visibility(scene, time="day")
    total_vis = combine_visibility_layers(layers, scene.shape)
    fastest = plan_task(scene, task, w_vis=0.0, visibility=total_vis)
    res = plan_with_removal(scene, task, w_vis=5.0, visibility_layers=layers)
    # res.baseline is the no-removal unseen route (plan_task at the same w_vis)
    # after_vis = combine_visibility_layers(layers, scene.shape, exclude=res.removed_observer)
"""
from dataclasses import dataclass, field
import heapq
import math

import numpy as np

from guvenli_rota.evaluation.metrics import (
    path_to_xy,
    resample_route,
    route_length_m,
    visible_fraction,
)
from guvenli_rota.routing.astar import (
    AStarResult,
    DEFAULT_MAX_SLOPE_DEG,
    _MOVES,
    passable_mask,
    slope_multiplier,
)
from guvenli_rota.routing.scene_route import (
    DEFAULT_TARGET_HEIGHT_M,
    plan_task,
    terrain_slope_deg,
)
from guvenli_rota.visibility.observer import visibility_cost


@dataclass
class RemovalResult:
    """Result of layered A* route planning with optional single-observer removal."""

    path: list = field(default_factory=list)          # [(row, col), ...] from start to goal
    removed_observer: str | None = None               # observer id removed along the route, or None
    removal_step: int | None = None                   # index in `path` where removal occurred, or None
    cost: float = math.inf                            # total cost (metres x multiplier + removal_cost_s)
    expanded: int = 0                                 # number of (row, col, k) states expanded
    visibility_cost: float = 0.0                      # edge-integrated visibility cost (not scaled by w_vis)
    visible_cells: int = 0                            # visible route cells under the active visibility layer
    visible_cells_after_removal: int | None = None    # visible cells strictly after removal_step (or None)
    length_m: float = math.inf                        # route polyline length in metres
    visible_fraction: float = math.nan                # visible share of 1 m route samples (0..1)
    baseline: AStarResult | None = None               # no-removal plan_task result at the same w_vis
    length_diff_m: float = math.nan                   # length_m - baseline_length_m
    length_diff_pct: float = math.nan                 # 100 * (length_m - baseline_length_m) / baseline_length_m
    visibility_cost_diff: float = math.nan            # visibility_cost - baseline.visibility_cost
    visible_cells_diff: int = 0                       # visible_cells - baseline.visible_cells
    visible_fraction_diff: float = math.nan           # visible_fraction - baseline_visible_fraction

    @property
    def found(self):
        return bool(self.path)

    @property
    def removal_cell(self):
        """(row, col) cell where the observer was removed, or None if no removal occurred."""
        if self.removal_step is None or not self.path:
            return None
        return self.path[self.removal_step]


def per_observer_visibility(scene, time="day", weights=None, target_height=DEFAULT_TARGET_HEIGHT_M):
    """Compute one (H, W) visibility cost layer per observer in ``scene``.

    Calls ``visibility_cost`` with a single observer at a time using ``scene.surface()``
    and ``scene.obstacle_mask()``. The element-wise sum of all returned layers matches
    ``scene_visibility(scene, time)``.

    Args:
        scene: ``Scene`` instance.
        time: ``"day"`` or ``"night"``.
        weights: Optional sequence of non-negative float weights, one per observer.
        target_height: Target height above the surface in metres (default 1.7 m).

    Returns:
        Dict mapping each observer ``id`` (in ``scene.observers`` order) to its
        ``(H, W)`` float64 visibility cost array. Empty dict if ``scene.observers`` is empty.
    """
    observers = list(scene.observers)
    ids = [obs["id"] for obs in observers]
    if len(set(ids)) != len(ids):
        raise ValueError("scene.observers must have unique 'id' values")

    if weights is None:
        obs_weights = [None] * len(observers)
    else:
        w_arr = np.asarray(weights, dtype=np.float64)
        if w_arr.ndim != 1 or len(w_arr) != len(observers):
            raise ValueError(
                f"weights length {len(w_arr)} does not match observers length {len(observers)}"
            )
        obs_weights = [[float(w)] for w in w_arr]

    surface = scene.surface()
    mask = scene.obstacle_mask()
    origin = scene.meta["origin"]
    layers = {}
    for obs, w in zip(observers, obs_weights):
        layers[obs["id"]] = visibility_cost(
            surface,
            [obs],
            scene.resolution,
            origin,
            time=time,
            weights=w,
            target_height=target_height,
            obstacle_mask=mask,
        )
    return layers


def combine_visibility_layers(visibility_layers, shape, exclude=None):
    """Sum per-observer visibility layers into one ``(H, W)`` float64 array.

    Args:
        visibility_layers: Dict ``{observer_id: array}`` (from ``per_observer_visibility``)
            or sequence of ``(H, W)`` arrays.
        shape: Expected ``(H, W)`` grid shape (used when ``visibility_layers`` is empty).
        exclude: Optional observer id (when ``visibility_layers`` is a dict) or collection
            of observer ids to omit from the sum.

    Returns:
        Non-negative ``(H, W)`` float64 array.
    """
    total = np.zeros(tuple(shape), dtype=np.float64)
    if exclude is None:
        excluded = set()
    elif isinstance(exclude, str):
        excluded = {exclude}
    else:
        excluded = set(exclude)

    if isinstance(visibility_layers, dict):
        items = visibility_layers.items()
    else:
        items = enumerate(visibility_layers)

    for key, layer in items:
        if key in excluded:
            continue
        arr = np.asarray(layer, dtype=np.float64)
        if arr.shape != tuple(shape):
            raise ValueError(f"visibility layer {key!r} has shape {arr.shape}, expected {tuple(shape)}")
        total += arr
    return np.maximum(total, 0.0)


def _normalize_visibility_layers(scene, visibility_layers, time):
    """Return ordered list of ``(observer_id, (H, W) array)`` pairs matching ``scene.observers``."""
    observers = list(scene.observers)
    expected_shape = tuple(scene.shape)

    if visibility_layers is None:
        visibility_layers = per_observer_visibility(scene, time=time)

    ordered = []
    if isinstance(visibility_layers, dict):
        for obs in observers:
            obs_id = obs["id"]
            if obs_id not in visibility_layers:
                raise ValueError(f"visibility_layers is missing observer {obs_id!r}")
            arr = np.asarray(visibility_layers[obs_id], dtype=np.float64)
            if arr.shape != expected_shape:
                raise ValueError(
                    f"visibility layer for {obs_id!r} has shape {arr.shape}, expected {expected_shape}"
                )
            ordered.append((obs_id, arr))
    else:
        layers_list = list(visibility_layers)
        if len(layers_list) != len(observers):
            raise ValueError(
                f"visibility_layers length {len(layers_list)} does not match "
                f"scene.observers length {len(observers)}"
            )
        for obs, layer in zip(observers, layers_list):
            arr = np.asarray(layer, dtype=np.float64)
            if arr.shape != expected_shape:
                raise ValueError(
                    f"visibility layer for {obs['id']!r} has shape {arr.shape}, expected {expected_shape}"
                )
            ordered.append((obs["id"], arr))
    return ordered


def _build_trigger_map(observer_cells, ok, max_removals):
    """Map each passable trigger cell ``(r, c)`` to 1-based observer indices removable there."""
    if max_removals <= 0 or not observer_cells:
        return {}
    rows, cols = ok.shape
    trigger_map = {}
    for idx, (orow, ocol) in enumerate(observer_cells, start=1):
        r0, r1 = max(orow - 1, 0), min(orow + 2, rows)
        c0, c1 = max(ocol - 1, 0), min(ocol + 2, cols)
        for r in range(r0, r1):
            for c in range(c0, c1):
                if ok[r, c]:
                    trigger_map.setdefault((r, c), []).append(idx)
    return trigger_map


def _transition_targets(r, c, k, trigger_map, max_removals, active_observer_indices):
    """Return layer indices reachable from ``(r, c, k)`` by removing an observer at ``(r, c)``.

    Isolated as a helper so supporting ``max_removals > 1`` only requires replacing the
    integer layer ``k`` with a bitmask of removed observer indices.
    """
    if max_removals <= 0 or k != 0:
        return ()
    candidates = trigger_map.get((r, c))
    if not candidates:
        return ()
    return tuple(i for i in candidates if i in active_observer_indices)


def _layered_astar(
    slope_deg,
    start,
    goal,
    cell_size,
    vis_layers,
    observer_cells,
    w_vis=5.0,
    blocked=None,
    removal_cost_s=0.0,
    max_removals=1,
    max_slope_deg=DEFAULT_MAX_SLOPE_DEG,
):
    """Layered 8-connected A* over states ``(row, col, k)`` with optional observer removal.

    ``vis_layers[0]`` is the total visibility with all observers active; ``vis_layers[i]``
    (``1 <= i <= N``) is the visibility with observer ``i`` removed.
    Returns ``(path, removed_idx, removal_step, cost, expanded, vis_cost, vis_cells, vis_after)``.
    ``removed_idx`` is 1-based into ``vis_layers`` (or ``None`` if no observer was removed).
    """
    slope = np.asarray(slope_deg, dtype=np.float64)
    if slope.ndim != 2:
        raise ValueError("slope_deg must be a 2D array")
    rows, cols = slope.shape
    ok = passable_mask(slope, max_slope_deg)
    if blocked is not None:
        blocked = np.asarray(blocked, dtype=bool)
        if blocked.shape != slope.shape:
            raise ValueError(f"blocked has shape {blocked.shape}, slope_deg has {slope.shape}")
        ok &= ~blocked

    w_vis = float(w_vis)
    if not math.isfinite(w_vis) or w_vis < 0.0:
        raise ValueError("w_vis must be finite and >= 0")

    removal_cost_s = float(removal_cost_s)
    if not math.isfinite(removal_cost_s) or removal_cost_s < 0.0:
        raise ValueError("removal_cost_s must be finite and >= 0")

    if max_removals < 0:
        raise ValueError("max_removals must be >= 0")
    if max_removals > 1:
        raise NotImplementedError("max_removals > 1 is not yet implemented; currently limited to 1")

    for name, (r, c) in (("start", start), ("goal", goal)):
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"{name} {(r, c)} is outside the {rows}x{cols} grid")
        if blocked is not None and blocked[r, c]:
            raise ValueError(f"{name} {(r, c)} is impassable (blocked cell)")
        if not ok[r, c]:
            raise ValueError(f"{name} {(r, c)} is impassable (slope {slope[r, c]:.1f} deg)")

    start = (int(start[0]), int(start[1]))
    goal = (int(goal[0]), int(goal[1]))

    clean_vis = []
    for k, layer in enumerate(vis_layers):
        arr = np.asarray(layer, dtype=np.float64)
        if arr.shape != slope.shape:
            raise ValueError(f"visibility layer {k} has shape {arr.shape}, slope_deg has {slope.shape}")
        arr = np.where(ok, arr, 0.0)
        if not np.all(np.isfinite(arr)) or arr.min() < 0.0:
            raise ValueError(f"visibility layer {k} must be finite and >= 0 on passable cells")
        clean_vis.append(arr)

    base_mult = np.where(ok, slope_multiplier(np.where(ok, slope, 0.0)), np.inf)
    if w_vis > 0.0:
        mult_layers = [base_mult + w_vis * arr for arr in clean_vis]
    else:
        mult_layers = [base_mult] * len(clean_vis)

    # Admissible & consistent heuristic: smallest multiplier over all passable cells and all layers.
    min_mult = min(float(m[ok].min()) for m in mult_layers)
    gr, gc = goal

    def h(r, c):
        return math.hypot(r - gr, c - gc) * cell_size * min_mult

    # Only allow transitions to observers whose removal actually reduces visibility on passable cells
    # when w_vis > 0 (when w_vis == 0, all layers have identical cost so removal can never help).
    active_observer_indices = set()
    if w_vis > 0.0 and max_removals >= 1:
        vis0 = clean_vis[0]
        for idx in range(1, len(clean_vis)):
            if np.any(vis0[ok] > clean_vis[idx][ok]):
                active_observer_indices.add(idx)

    trigger_map = _build_trigger_map(observer_cells, ok, max_removals) if active_observer_indices else {}

    start_state = (start[0], start[1], 0)
    g = {start_state: 0.0}
    parent = {start_state: None}
    closed = set()
    tie = 0
    # Secondary key (0 for k == 0 else 1) breaks exact f-ties in favour of not removing an observer.
    open_heap = [(h(*start), 0, tie, start_state)]
    expanded = 0

    while open_heap:
        _, _, _, node = heapq.heappop(open_heap)
        if node in closed:
            continue
        r, c, k = node
        if (r, c) == goal:
            states = []
            cur = node
            while cur is not None:
                states.append(cur)
                cur = parent[cur]
            states.reverse()

            path = []
            removed_idx = None
            removal_step = None
            for idx_s, (sr, sc, sk) in enumerate(states):
                if idx_s > 0 and states[idx_s - 1][0] == sr and states[idx_s - 1][1] == sc:
                    # Layer transition at the same cell: do not duplicate the cell in `path`.
                    removed_idx = sk
                    removal_step = len(path) - 1
                else:
                    path.append((sr, sc))

            vis_cost, vis_cells, vis_after = _evaluate_layered_visibility(
                path, clean_vis, removed_idx, removal_step, cell_size
            )
            return path, removed_idx, removal_step, g[node], expanded, vis_cost, vis_cells, vis_after

        closed.add(node)
        expanded += 1
        cur_g = g[node]
        mult_k = mult_layers[k]

        # 1) Spatial 8-connected moves within layer k
        layer_pref = 0 if k == 0 else 1
        for dr, dc, length in _MOVES:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols) or not ok[nr, nc]:
                continue
            if dr and dc and not (ok[r + dr, c] and ok[r, c + dc]):
                continue  # no corner cutting
            nxt = (nr, nc, k)
            if nxt in closed:
                continue
            new_g = cur_g + length * cell_size * (mult_k[r, c] + mult_k[nr, nc]) / 2.0
            if new_g < g.get(nxt, math.inf):
                g[nxt] = new_g
                parent[nxt] = node
                tie += 1
                heapq.heappush(open_heap, (new_g + h(nr, nc), layer_pref, tie, nxt))

        # 2) Optional layer transition (r, c, 0) -> (r, c, i) at observer i's cell or 8 neighbours
        for target_k in _transition_targets(r, c, k, trigger_map, max_removals, active_observer_indices):
            nxt = (r, c, target_k)
            if nxt in closed:
                continue
            new_g = cur_g + removal_cost_s
            if new_g < g.get(nxt, math.inf):
                g[nxt] = new_g
                parent[nxt] = node
                tie += 1
                heapq.heappush(open_heap, (new_g + h(r, c), 1, tie, nxt))

    return [], None, None, math.inf, expanded, 0.0, 0, None


def _evaluate_layered_visibility(path, clean_vis, removed_idx, removal_step, cell_size):
    """Compute edge visibility cost, visible cell count, and post-removal visible cells."""
    vis0 = clean_vis[0]
    if removed_idx is None:
        vis_cost = float(
            sum(
                math.hypot(r2 - r1, c2 - c1) * cell_size * (vis0[r1, c1] + vis0[r2, c2]) / 2.0
                for (r1, c1), (r2, c2) in zip(path, path[1:])
            )
        )
        vis_cells = int(sum(vis0[p] > 0.0 for p in path))
        return vis_cost, vis_cells, None

    vis_after = clean_vis[removed_idx]
    vis_cost = 0.0
    for step_idx, ((r1, c1), (r2, c2)) in enumerate(zip(path, path[1:])):
        layer = vis0 if step_idx < removal_step else vis_after
        vis_cost += math.hypot(r2 - r1, c2 - c1) * cell_size * (layer[r1, c1] + layer[r2, c2]) / 2.0

    before_cells = int(sum(vis0[p] > 0.0 for p in path[: removal_step + 1]))
    after_cells = int(sum(vis_after[p] > 0.0 for p in path[removal_step + 1 :]))
    return float(vis_cost), before_cells + after_cells, after_cells


def _route_visible_fraction(scene, path, vis_before, vis_after=None, removal_step=None, step_m=1.0):
    """Share of 1 m resampled route points visible under the active visibility map."""
    xy = path_to_xy(scene, path)
    if removal_step is None or vis_after is None:
        pts = resample_route(xy, step_m=step_m)
        return visible_fraction(pts, scene, vis_before > 0.0)

    pts_before = resample_route(xy[: removal_step + 1], step_m=step_m)
    n_before = len(pts_before)
    frac_before = visible_fraction(pts_before, scene, vis_before > 0.0)

    pts_after_full = resample_route(xy[removal_step:], step_m=step_m)
    pts_after = pts_after_full[1:]  # avoid double-counting the removal junction point
    n_after = len(pts_after)
    if n_after == 0:
        return frac_before
    frac_after = visible_fraction(pts_after, scene, vis_after > 0.0)
    return float((frac_before * n_before + frac_after * n_after) / (n_before + n_after))


def plan_with_removal(
    scene,
    task,
    w_vis=5.0,
    visibility_layers=None,
    removal_cost_s=0.0,
    max_removals=1,
    max_slope_deg=DEFAULT_MAX_SLOPE_DEG,
):
    """Plan a route for ``task`` with optional single-observer removal and compare to ``plan_task``.

    Args:
        scene: ``Scene`` instance.
        task: Task mapping from ``scene.tasks`` (uses ``start``, ``goal``, and ``time``).
        w_vis: Visibility weight (>= 0; ``w_vis = 0`` gives the fastest slope-weighted route).
        visibility_layers: Optional precomputed per-observer visibility layers from
            ``per_observer_visibility(scene, time)`` (dict ``{observer_id: array}`` or sequence
            matching ``scene.observers``). Computed automatically if ``None``.
        removal_cost_s: Optional non-negative penalty for removing an observer (default ``0.0``).
        max_removals: Maximum number of observers that may be removed (0 or 1; default ``1``).
        max_slope_deg: Maximum passable terrain slope in degrees.

    Returns:
        ``RemovalResult`` containing the route, removed observer id (or ``None``), removal
        step index (or ``None``), total cost, and length/visibility differences relative to
        the no-removal unseen route (``plan_task`` at the same ``w_vis``).
    """
    time = task.get("time", "day")
    ordered_layers = _normalize_visibility_layers(scene, visibility_layers, time)

    total_vis = np.zeros(scene.shape, dtype=np.float64)
    for _, arr in ordered_layers:
        total_vis += arr
    total_vis = np.maximum(total_vis, 0.0)

    vis_layers = [total_vis]
    for _, arr in ordered_layers:
        vis_layers.append(np.maximum(total_vis - arr, 0.0))

    observer_cells = [scene.world_to_cell(obs["x"], obs["y"]) for obs in scene.observers]
    start_cell = scene.world_to_cell(*task["start"])
    goal_cell = scene.world_to_cell(*task["goal"])
    slope = terrain_slope_deg(scene)
    blocked = scene.obstacle_mask()

    (
        path,
        removed_idx,
        removal_step,
        cost,
        expanded,
        vis_cost,
        vis_cells,
        vis_after_cells,
    ) = _layered_astar(
        slope,
        start_cell,
        goal_cell,
        cell_size=scene.resolution,
        vis_layers=vis_layers,
        observer_cells=observer_cells,
        w_vis=w_vis,
        blocked=blocked,
        removal_cost_s=removal_cost_s,
        max_removals=max_removals,
        max_slope_deg=max_slope_deg,
    )

    baseline = plan_task(scene, task, w_vis=w_vis, visibility=total_vis, max_slope_deg=max_slope_deg)
    removed_id = ordered_layers[removed_idx - 1][0] if removed_idx is not None else None

    if not path:
        return RemovalResult(
            path=[],
            removed_observer=None,
            removal_step=None,
            cost=math.inf,
            expanded=expanded,
            visibility_cost=0.0,
            visible_cells=0,
            visible_cells_after_removal=None,
            length_m=math.inf,
            visible_fraction=math.nan,
            baseline=baseline,
            length_diff_m=math.nan,
            length_diff_pct=math.nan,
            visibility_cost_diff=math.nan,
            visible_cells_diff=0,
            visible_fraction_diff=math.nan,
        )

    length_m = route_length_m(path_to_xy(scene, path))
    vis_after_layer = vis_layers[removed_idx] if removed_idx is not None else None
    vis_frac = _route_visible_fraction(
        scene, path, total_vis, vis_after=vis_after_layer, removal_step=removal_step
    )

    if baseline.found:
        base_length_m = route_length_m(path_to_xy(scene, baseline.path))
        base_vis_frac = _route_visible_fraction(scene, baseline.path, total_vis)
        length_diff_m = length_m - base_length_m
        length_diff_pct = (100.0 * length_diff_m / base_length_m) if base_length_m > 0.0 else 0.0
        vis_cost_diff = vis_cost - baseline.visibility_cost
        vis_cells_diff = vis_cells - baseline.visible_cells
        vis_frac_diff = vis_frac - base_vis_frac
    else:
        length_diff_m = math.nan
        length_diff_pct = math.nan
        vis_cost_diff = math.nan
        vis_cells_diff = 0
        vis_frac_diff = math.nan

    return RemovalResult(
        path=path,
        removed_observer=removed_id,
        removal_step=removal_step,
        cost=cost,
        expanded=expanded,
        visibility_cost=vis_cost,
        visible_cells=vis_cells,
        visible_cells_after_removal=vis_after_cells,
        length_m=length_m,
        visible_fraction=vis_frac,
        baseline=baseline,
        length_diff_m=length_diff_m,
        length_diff_pct=length_diff_pct,
        visibility_cost_diff=vis_cost_diff,
        visible_cells_diff=vis_cells_diff,
        visible_fraction_diff=vis_frac_diff,
    )
