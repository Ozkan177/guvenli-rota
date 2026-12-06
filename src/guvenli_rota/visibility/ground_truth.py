"""Ray-traced 3-D ground-truth visibility over a Scene triangle mesh (Task 10).

Converts a ``Scene`` into a 3-D ``trimesh.Trimesh`` made of:
1. Ground terrain surface from ``scene.terrain`` (two triangles per grid cell quad
   connecting cell centres).
2. Exact vector obstacle prisms extruded directly from ``scene.obstacles`` polygons
   to ``height_m`` above the terrain without rasterizing footprints (omitted when
   ``scene.meta["terrain_is_surface"]`` is ``True``, because obstacles are already
   encoded in the surface model).

Uses Embree via ``trimesh.ray.ray_pyembree`` automatically when installed, falling back
to ``trimesh.ray.ray_triangle`` (which uses ``rtree``) otherwise.

Public API:
- ``scene_to_mesh(scene)`` -> ``trimesh.Trimesh``
- ``point_visible(scene, observer, points_xy, time="day", target_height=1.7, mesh=None)``
- ``route_visibility(scene, route_xy, time="day", step_m=1.0, target_height=1.7, mesh=None)``

Measured benchmarks (``trimesh`` ``triangle`` + ``rtree`` backend without Embree; see
``tests/test_ground_truth.py``):
- 5 m synthetic ``hills`` scene (``seed=0``, 300 m x 300 m, 60x60 cells,
  ``building_density=0.05``, 1 observer, day): 98.63% agreement with ``observer_viewshed``
  on passable (non-obstacle) cells and 97.14% over all cells (2.53 s).
- 3 km x 3 km synthetic ``hills`` scene (``seed=0``, 10 m resolution,
  ``building_density=0.05``, 3 observers, 191,632 triangles) with a 10.0 km route
  (``step_m=1.0``, 10,001 samples): 0.25 s mesh build + 104.14 s ray casting
  (104.39 s total; Embree speeds this up automatically when installed).
"""
import numpy as np
import shapely
from shapely.geometry import MultiPolygon, Polygon, shape
import trimesh

from guvenli_rota.evaluation.metrics import resample_route
from guvenli_rota.visibility.observer import (
    _observer_range_fov,
    _within_fov,
    _world_to_cell,
)

DEFAULT_TARGET_HEIGHT_M = 1.7
_RAY_EPS_M = 1e-4
_PRISM_BASE_SINK_M = 0.5
_RAY_CHUNK_SIZE = 2048


def ray_backend():
    """Return the active trimesh ray-tracing backend name: ``'embree'`` or ``'triangle'``."""
    return "embree" if trimesh.ray.has_embree else "triangle"


def terrain_elevation(scene, points_xy):
    """Interpolate ground elevation on the exact same triangulation as ``scene_to_mesh``.

    For points inside the cell-centre convex hull, values lie identically on the terrain
    mesh triangles; points in the outer half-cell margin clamp to the nearest border cell
    centre. Points outside ``scene`` or on NaN terrain triangles yield ``np.nan``.

    Args:
        scene: ``Scene`` instance.
        points_xy: ``(N, 2)`` array-like of world ``(x, y)`` coordinates.

    Returns:
        ``(N,)`` float64 array of elevations in metres.
    """
    pts = np.asarray(points_xy, dtype=np.float64).reshape(-1, 2)
    if len(pts) == 0:
        return np.empty(0, dtype=np.float64)

    terrain = np.asarray(scene.terrain, dtype=np.float64)
    h, w = terrain.shape
    x0, y0 = scene.meta["origin"]
    res = scene.resolution

    x, y = pts[:, 0], pts[:, 1]
    inside = (x >= x0) & (x < x0 + w * res) & (y > y0 - h * res) & (y <= y0)

    out = np.full(len(pts), np.nan, dtype=np.float64)
    if not np.any(inside):
        return out

    fc = np.clip((x[inside] - x0) / res - 0.5, 0.0, float(w - 1))
    fr = np.clip((y0 - y[inside]) / res - 0.5, 0.0, float(h - 1))

    c0 = np.minimum(np.floor(fc).astype(np.int64), max(w - 2, 0))
    r0 = np.minimum(np.floor(fr).astype(np.int64), max(h - 2, 0))
    c1 = np.minimum(c0 + 1, w - 1)
    r1 = np.minimum(r0 + 1, h - 1)

    u = fc - c0
    v = fr - r0

    z00 = terrain[r0, c0]
    z01 = terrain[r0, c1]
    z10 = terrain[r1, c0]
    z11 = terrain[r1, c1]

    # Match the quad diagonal split in _terrain_mesh:
    # u + v <= 1 -> triangle (v00, v10, v01); u + v > 1 -> triangle (v10, v11, v01).
    upper = (u + v) <= 1.0
    z_upper = z00 + u * (z01 - z00) + v * (z10 - z00)
    z_lower = z11 + (1.0 - u) * (z10 - z11) + (1.0 - v) * (z01 - z11)
    out[inside] = np.where(upper, z_upper, z_lower)
    return out


def _terrain_mesh(scene):
    """Build ``(vertices, faces)`` for ``scene.terrain`` with two triangles per cell quad."""
    terrain = np.asarray(scene.terrain, dtype=np.float64)
    h, w = terrain.shape
    if h < 2 or w < 2:
        return np.empty((0, 3), dtype=np.float64), np.empty((0, 3), dtype=np.int64)

    x0, y0 = scene.meta["origin"]
    res = scene.resolution
    xs = x0 + (np.arange(w, dtype=np.float64) + 0.5) * res
    ys = y0 - (np.arange(h, dtype=np.float64) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    vertices = np.column_stack((xx.ravel(), yy.ravel(), terrain.ravel()))

    idx = np.arange(h * w, dtype=np.int64).reshape(h, w)
    v00 = idx[:-1, :-1].ravel()
    v01 = idx[:-1, 1:].ravel()
    v10 = idx[1:, :-1].ravel()
    v11 = idx[1:, 1:].ravel()

    # Upward (+z) normals: (v00, v10, v01) and (v10, v11, v01).
    tri1 = np.column_stack((v00, v10, v01))
    tri2 = np.column_stack((v10, v11, v01))
    faces = np.vstack((tri1, tri2))

    finite_z = np.isfinite(vertices[:, 2])
    valid_faces = finite_z[faces].all(axis=1)
    return vertices, faces[valid_faces]


def _ring_wall_mesh(ring_xy, scene, height_m):
    """Return ``(vertices, faces)`` for vertical side walls of one closed 2-D ring."""
    n = len(ring_xy)
    if n < 3:
        return None
    z_g = terrain_elevation(scene, ring_xy)
    finite = np.isfinite(z_g)
    if not np.any(finite):
        return None
    if not np.all(finite):
        z_g = np.where(finite, z_g, float(np.nanmean(z_g)))

    bot = np.column_stack((ring_xy, z_g - _PRISM_BASE_SINK_M))
    top = np.column_stack((ring_xy, z_g + height_m))
    verts = np.vstack((bot, top))

    i = np.arange(n, dtype=np.int64)
    j = (i + 1) % n
    f1 = np.column_stack((i, j, n + j))
    f2 = np.column_stack((i, n + j, n + i))
    return verts, np.vstack((f1, f2))


def _polygon_roof_mesh(poly, scene, height_m):
    """Return ``(vertices, faces)`` for the triangulated roof cap of a Shapely Polygon."""
    ext = np.asarray(poly.exterior.coords[:-1], dtype=np.float64)[:, :2]
    if len(ext) < 3:
        return None

    # Fast path for simple convex quadrilaterals (most synthetic buildings) without holes.
    if (
        len(poly.interiors) == 0
        and len(ext) == 4
        and poly.is_valid
        and abs(poly.area - poly.convex_hull.area) <= 1e-6 * max(poly.area, 1.0)
    ):
        z_g = terrain_elevation(scene, ext)
        finite = np.isfinite(z_g)
        if not np.any(finite):
            return None
        if not np.all(finite):
            z_g = np.where(finite, z_g, float(np.nanmean(z_g)))
        verts = np.column_stack((ext, z_g + height_m))
        faces = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int64)
        return verts, faces

    tri_collection = shapely.constrained_delaunay_triangles(poly)
    tris = []
    for geom in getattr(tri_collection, "geoms", ()):
        if isinstance(geom, Polygon) and not geom.is_empty:
            coords = np.asarray(geom.exterior.coords[:-1], dtype=np.float64)[:, :2]
            if len(coords) == 3:
                tris.append(coords)
    if not tris:
        return None

    tri_xy = np.vstack(tris)
    z_g = terrain_elevation(scene, tri_xy)
    finite = np.isfinite(z_g)
    if not np.any(finite):
        return None
    if not np.all(finite):
        z_g = np.where(finite, z_g, float(np.nanmean(z_g)))

    verts = np.column_stack((tri_xy, z_g + height_m))
    faces = np.arange(len(verts), dtype=np.int64).reshape(-1, 3)
    return verts, faces


def _iter_polygons(geom):
    """Yield non-empty Shapely Polygons from a Polygon or MultiPolygon."""
    if isinstance(geom, Polygon):
        if not geom.is_empty:
            yield geom
    elif isinstance(geom, MultiPolygon):
        for part in geom.geoms:
            if not part.is_empty:
                yield part


def _obstacles_mesh(scene):
    """Build ``(vertices, faces)`` for all vector obstacle prisms in ``scene.obstacles``."""
    if scene.meta.get("terrain_is_surface", False) or not scene.obstacles:
        return np.empty((0, 3), dtype=np.float64), np.empty((0, 3), dtype=np.int64)

    vert_chunks = []
    face_chunks = []
    offset = 0

    for feat in scene.obstacles:
        height_m = float(feat["properties"]["height_m"])
        if height_m <= 0.0:
            continue
        geom = shape(feat["geometry"])
        for poly in _iter_polygons(geom):
            rings = [np.asarray(poly.exterior.coords[:-1], dtype=np.float64)[:, :2]]
            rings.extend(
                np.asarray(hole.coords[:-1], dtype=np.float64)[:, :2] for hole in poly.interiors
            )
            for ring_xy in rings:
                wall = _ring_wall_mesh(ring_xy, scene, height_m)
                if wall is not None:
                    v, f = wall
                    vert_chunks.append(v)
                    face_chunks.append(f + offset)
                    offset += len(v)

            roof = _polygon_roof_mesh(poly, scene, height_m)
            if roof is not None:
                v, f = roof
                vert_chunks.append(v)
                face_chunks.append(f + offset)
                offset += len(v)

    if not vert_chunks:
        return np.empty((0, 3), dtype=np.float64), np.empty((0, 3), dtype=np.int64)
    return np.vstack(vert_chunks), np.vstack(face_chunks)


def scene_to_mesh(scene):
    """Convert ``scene`` into a 3-D ``trimesh.Trimesh`` (terrain + unrasterized obstacle prisms).

    Does not rasterize obstacle footprints; polygons from ``scene.obstacles`` are extruded
    directly as 3-D prisms of height ``height_m`` when ``terrain_is_surface`` is ``False``.
    """
    t_verts, t_faces = _terrain_mesh(scene)
    o_verts, o_faces = _obstacles_mesh(scene)

    if len(o_verts) == 0:
        verts, faces = t_verts, t_faces
    elif len(t_verts) == 0:
        verts, faces = o_verts, o_faces
    else:
        verts = np.vstack((t_verts, o_verts))
        faces = np.vstack((t_faces, o_faces + len(t_verts)))

    return trimesh.Trimesh(vertices=verts, faces=faces, process=False)


def point_visible(scene, observer, points_xy, time="day", target_height=DEFAULT_TARGET_HEIGHT_M, mesh=None):
    """Ray-traced boolean visibility from ``observer`` to each 2-D point in ``points_xy``.

    Casts a 3-D ray from the observer eye (terrain elevation + ``eye_height_m``) to each
    target point (terrain elevation + ``target_height``). A point is invisible if it lies
    outside the scene, beyond the observer's active day/night range, outside ``fov_deg``
    around ``heading_deg``, or if any triangle of the scene mesh intersects the segment
    strictly between the observer eye and the target.

    Args:
        scene: ``Scene`` instance.
        observer: Observer mapping matching ``observers.json``.
        points_xy: ``(N, 2)`` array-like of world ``(x, y)`` coordinates.
        time: ``"day"`` or ``"night"``.
        target_height: Target height above ground terrain in metres (default 1.7 m).
        mesh: Optional precomputed ``scene_to_mesh(scene)`` to reuse across calls.

    Returns:
        1-D bool NumPy array of length ``N``.
    """
    pts = np.asarray(points_xy, dtype=np.float64).reshape(-1, 2)
    n = len(pts)
    if n == 0:
        return np.empty(0, dtype=bool)

    ox, oy = float(observer["x"]), float(observer["y"])
    # Validate observer position inside scene using observer.py's coordinate check.
    _world_to_cell(ox, oy, scene.meta["origin"], scene.resolution, scene.shape)
    max_range, fov_deg, heading_deg = _observer_range_fov(observer, time)

    oz_ground = float(terrain_elevation(scene, np.array([[ox, oy]]))[0])
    if not np.isfinite(oz_ground):
        return np.zeros(n, dtype=bool)
    eye = np.array([ox, oy, oz_ground + float(observer["eye_height_m"])], dtype=np.float64)

    pz_ground = terrain_elevation(scene, pts)
    dx = pts[:, 0] - ox
    dy = pts[:, 1] - oy
    dist_2d = np.hypot(dx, dy)

    candidate = np.isfinite(pz_ground) & (dist_2d <= max_range + 1e-9)
    if fov_deg < 360.0:
        candidate &= _within_fov(dx, dy, fov_deg, heading_deg)

    visible = np.zeros(n, dtype=bool)
    cand_idx = np.flatnonzero(candidate)
    if len(cand_idx) == 0:
        return visible

    targets = np.column_stack((pts[cand_idx], pz_ground[cand_idx] + float(target_height)))
    vecs = targets - eye
    dists = np.linalg.norm(vecs, axis=1)

    coincident = dists <= _RAY_EPS_M
    visible[cand_idx[coincident]] = True

    ray_mask = ~coincident
    if not np.any(ray_mask):
        return visible

    ray_cand_idx = cand_idx[ray_mask]
    ray_dists = dists[ray_mask]
    ray_dirs = vecs[ray_mask] / ray_dists[:, None]

    if mesh is None:
        mesh = scene_to_mesh(scene)

    if len(mesh.faces) == 0:
        visible[ray_cand_idx] = True
        return visible

    intersector = mesh.ray
    visible[ray_cand_idx] = True

    for start in range(0, len(ray_cand_idx), _RAY_CHUNK_SIZE):
        end = min(start + _RAY_CHUNK_SIZE, len(ray_cand_idx))
        dirs_chunk = ray_dirs[start:end]
        dists_chunk = ray_dists[start:end]
        origins_chunk = np.broadcast_to(eye, dirs_chunk.shape).copy()

        locations, index_ray, _ = intersector.intersects_location(
            ray_origins=origins_chunk,
            ray_directions=dirs_chunk,
            multiple_hits=False,
        )
        if len(index_ray) == 0:
            continue
        hit_dists = np.linalg.norm(locations - eye, axis=1)
        blocked = (hit_dists > _RAY_EPS_M) & (hit_dists < dists_chunk[index_ray] - _RAY_EPS_M)
        if np.any(blocked):
            visible[ray_cand_idx[start + index_ray[blocked]]] = False

    return visible


def route_visibility(scene, route_xy, time="day", step_m=1.0, target_height=DEFAULT_TARGET_HEIGHT_M, mesh=None):
    """Fraction of resampled route points visible to at least one observer via 3-D ray casting.

    Resamples ``route_xy`` every ``step_m`` metres using ``evaluation.metrics.resample_route``
    and builds the scene mesh once for all observers.

    Args:
        scene: ``Scene`` instance.
        route_xy: ``(M, 2)`` array-like of world ``(x, y)`` polyline vertices.
        time: ``"day"`` or ``"night"``.
        step_m: Resampling interval in metres (default 1.0 m).
        target_height: Target height above ground terrain in metres (default 1.7 m).
        mesh: Optional precomputed ``scene_to_mesh(scene)``.

    Returns:
        Float in ``[0.0, 1.0]``: share of sampled points seen by at least one observer.
    """
    pts = resample_route(route_xy, step_m=step_m)
    if len(pts) == 0 or not scene.observers:
        return 0.0

    if mesh is None:
        mesh = scene_to_mesh(scene)

    seen = np.zeros(len(pts), dtype=bool)
    for observer in scene.observers:
        remaining = np.flatnonzero(~seen)
        if len(remaining) == 0:
            break
        seen[remaining] = point_visible(
            scene,
            observer,
            pts[remaining],
            time=time,
            target_height=target_height,
            mesh=mesh,
        )
    return float(seen.mean())
