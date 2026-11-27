"""Extrude plan.yaml into a simple 3D model (glTF 2.0 and OBJ), no external dependencies.

Walls become boxes split around openings (solid below sills and above heads), rooms become
floor slabs, and windows get a translucent glazing panel. Coordinates are Y-up and in metres:
plan x → X, plan y → Z, height → Y.
"""

from __future__ import annotations

import base64
import json
import math
import struct
from collections import defaultdict

DEFAULT_WALL_HEIGHT = 2.7
DEFAULT_LEVEL_HEIGHT = 3.0
DOOR_HEIGHT = 2.0
WINDOW_HEIGHT = 1.2
WINDOW_SILL = 0.9
FLOOR_THICKNESS = 0.02

MATERIALS = {
    "wall": (0.93, 0.92, 0.89, 1.0),
    "wall-unknown": (0.80, 0.45, 0.30, 1.0),  # load-bearing status unknown: highlight for survey
    "floor": (0.78, 0.66, 0.50, 1.0),
    "floor-wet": (0.75, 0.82, 0.86, 1.0),
    "glass": (0.60, 0.80, 0.95, 0.35),
}
WET_ROOMS = {"bathroom", "wc", "utility", "kitchen"}

Vec3 = tuple[float, float, float]


class Mesh:
    """Triangle soup grouped by material name."""

    def __init__(self) -> None:
        self.groups: dict[str, list[tuple[Vec3, Vec3, Vec3]]] = defaultdict(list)

    def tri(self, mat: str, a: Vec3, b: Vec3, c: Vec3) -> None:
        self.groups[mat].append((a, b, c))

    def quad(self, mat: str, a: Vec3, b: Vec3, c: Vec3, d: Vec3) -> None:
        self.tri(mat, a, b, c)
        self.tri(mat, a, c, d)

    def box(self, mat: str, p0: tuple[float, float], p1: tuple[float, float],
            half_t: float, y0: float, y1: float) -> None:
        """Box along the 2D segment p0→p1 with half-thickness half_t, from y0 to y1."""
        if y1 - y0 <= 1e-6:
            return
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        length = math.hypot(dx, dz)
        if length <= 1e-6:
            return
        nx, nz = -dz / length * half_t, dx / length * half_t
        c = [(p0[0] + nx, p0[1] + nz), (p1[0] + nx, p1[1] + nz),
             (p1[0] - nx, p1[1] - nz), (p0[0] - nx, p0[1] - nz)]
        lo = [(x, y0, z) for x, z in c]
        hi = [(x, y1, z) for x, z in c]
        self.quad(mat, lo[0], lo[1], lo[2], lo[3])
        self.quad(mat, hi[3], hi[2], hi[1], hi[0])
        for i in range(4):
            j = (i + 1) % 4
            self.quad(mat, lo[i], hi[i], hi[j], lo[j])


def _triangulate(poly: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    """Ear clipping for simple polygons (convex or concave)."""
    pts = list(poly)
    area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))
    idx = list(range(len(pts))) if area > 0 else list(reversed(range(len(pts))))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0

    tris: list[tuple[int, int, int]] = []
    guard = 0
    while len(idx) > 3 and guard < 10_000:
        guard += 1
        for k in range(len(idx)):
            i, j, m = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i], pts[j], pts[m]
            if cross(a, b, c) <= 0:
                continue
            if any(inside(pts[o], a, b, c) for o in idx if o not in (i, j, m)):
                continue
            tris.append((i, j, m))
            idx.pop(k)
            break
        else:
            break  # degenerate polygon; fall through with what we have
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def build_mesh(plan: dict, cutaway: float | None = None) -> Mesh:
    """Build the model. `cutaway` (metres) caps wall height for dollhouse-style previews."""
    k = 1.0 if plan["units"] == "m" else 0.001
    mesh = Mesh()
    for n, level in enumerate(plan["levels"]):
        base = level.get("elevation", n * DEFAULT_LEVEL_HEIGHT / k) * k
        heights = [r["ceiling_height"] * k for r in level["rooms"] if r.get("ceiling_height")]
        wall_h = max(heights, default=DEFAULT_WALL_HEIGHT)

        for room in level["rooms"]:
            poly = [(x * k, y * k) for x, y in room["polygon"]]
            mat = "floor-wet" if room["type"] in WET_ROOMS else "floor"
            for i, j, m in _triangulate(poly):
                # Wound so the face normal points up (+Y).
                mesh.tri(mat, (poly[i][0], base + FLOOR_THICKNESS, poly[i][1]),
                         (poly[m][0], base + FLOOR_THICKNESS, poly[m][1]),
                         (poly[j][0], base + FLOOR_THICKNESS, poly[j][1]))

        openings = defaultdict(list)
        for op in level.get("openings", []):
            openings[op["wall"]].append(op)

        for wall in level.get("walls", []):
            s = (wall["start"][0] * k, wall["start"][1] * k)
            e = (wall["end"][0] * k, wall["end"][1] * k)
            length = math.dist(s, e)
            ux, uz = (e[0] - s[0]) / length, (e[1] - s[1]) / length
            half_t = wall["thickness"] * k / 2
            mat = "wall-unknown" if wall["load_bearing"] == "unknown" else "wall"
            top = base + (min(wall_h, cutaway) if cutaway else wall_h)

            def box(m: str, p0, p1, ht: float, y0: float, y1: float) -> None:
                mesh.box(m, p0, p1, ht, y0, min(y1, top))

            def at(d: float) -> tuple[float, float]:
                return (s[0] + ux * d, s[1] + uz * d)

            cursor = 0.0
            for op in sorted(openings[wall["id"]], key=lambda o: o["offset"]):
                a, b = op["offset"] * k, (op["offset"] + op["width"]) * k
                box(mat, at(cursor), at(a), half_t, base, top)
                if op["kind"] == "window":
                    sill = op.get("sill", WINDOW_SILL / k) * k
                    head = sill + op.get("height", WINDOW_HEIGHT / k) * k
                    box("glass", at(a), at(b), half_t * 0.15, base + sill, base + head)
                else:
                    sill = 0.0
                    head = op.get("height", DOOR_HEIGHT / k) * k
                    if op["kind"] == "opening" and "height" not in op:
                        head = wall_h
                box(mat, at(a), at(b), half_t, base, base + sill)
                box(mat, at(a), at(b), half_t, base + min(head, wall_h), top)
                cursor = b
            box(mat, at(cursor), at(length), half_t, base, top)
    return mesh


def to_gltf(mesh: Mesh) -> str:
    """Serialise as a self-contained .gltf (JSON with an embedded base64 buffer)."""
    blob = bytearray()
    accessors, views, primitives, materials = [], [], [], []
    for mat_name, tris in mesh.groups.items():
        verts = [v for t in tris for v in t]
        offset = len(blob)
        for v in verts:
            blob += struct.pack("<3f", *v)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(verts) * 12,
                      "target": 34962})
        xs, ys, zs = zip(*verts)
        accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                          "count": len(verts), "type": "VEC3",
                          "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]})
        rgba = MATERIALS[mat_name]
        material = {"name": mat_name, "doubleSided": True,
                    "pbrMetallicRoughness": {"baseColorFactor": list(rgba),
                                             "metallicFactor": 0.0, "roughnessFactor": 0.9}}
        if rgba[3] < 1:
            material["alphaMode"] = "BLEND"
        materials.append(material)
        primitives.append({"attributes": {"POSITION": len(accessors) - 1},
                           "material": len(materials) - 1, "mode": 4})
    doc = {
        "asset": {"version": "2.0", "generator": "agentic-renovations reno model"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "plan"}],
        "meshes": [{"name": "plan", "primitives": primitives}],
        "materials": materials,
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(blob),
                     "uri": "data:application/octet-stream;base64," + base64.b64encode(blob).decode()}],
    }
    return json.dumps(doc)


def to_obj(mesh: Mesh, mtl_name: str) -> tuple[str, str]:
    """Return (obj_text, mtl_text)."""
    obj = [f"# agentic-renovations reno model", f"mtllib {mtl_name}"]
    mtl = []
    n = 1
    for mat_name, tris in mesh.groups.items():
        r, g, b, a = MATERIALS[mat_name]
        mtl += [f"newmtl {mat_name}", f"Kd {r} {g} {b}", f"d {a}", ""]
        obj += [f"g {mat_name}", f"usemtl {mat_name}"]
        for tri in tris:
            obj += [f"v {x:.4f} {y:.4f} {z:.4f}" for x, y, z in tri]
            obj.append(f"f {n} {n + 1} {n + 2}")
            n += 3
    return "\n".join(obj) + "\n", "\n".join(mtl)


def to_isometric_svg(mesh: Mesh, scale: float = 60.0, light: Vec3 = (-0.4, 0.8, -0.45)) -> str:
    """Flat-shaded isometric preview (painter's algorithm) so the model can be checked without a 3D viewer."""
    cos30, sin30 = math.cos(math.pi / 6), 0.5
    ln = math.sqrt(sum(c * c for c in light))
    light = tuple(c / ln for c in light)

    # Camera at front-right (+x, -z) looking towards the rear-left; plan front (z = 0) is nearest.
    def project(v: Vec3) -> tuple[float, float]:
        x, y, z = v
        return -(x + z) * cos30 * scale, ((x - z) * sin30 - y) * scale

    polys = []
    for mat, tris in mesh.groups.items():
        r, g, b, a = MATERIALS[mat]
        for t in tris:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            ux, uy, uz = bx - ax, by - ay, bz - az
            vx, vy, vz = cx - ax, cy - ay, cz - az
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            shade = 0.55 + 0.45 * abs((nx * light[0] + ny * light[1] + nz * light[2]) / nl)
            # Floors first, then walls/glass far-to-near by their nearest point.
            depth = (0 if mat.startswith("floor") else 1, max(v[0] - v[2] for v in t), max(v[1] for v in t))
            fill = "#{:02x}{:02x}{:02x}".format(*(int(min(1, c * shade) * 255) for c in (r, g, b)))
            polys.append((depth, [project(v) for v in t], fill, a))

    polys.sort(key=lambda p: p[0])
    xs = [x for _, pts, _, _ in polys for x, _ in pts]
    ys = [y for _, pts, _, _ in polys for _, y in pts]
    pad = 20
    ox, oy = -min(xs) + pad, -min(ys) + pad
    w, h = max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad
    body = "".join(
        f'<polygon points="{" ".join(f"{x + ox:.1f},{y + oy:.1f}" for x, y in pts)}" '
        f'fill="{fill}" stroke="{fill}" stroke-width="0.4"'
        + (f' fill-opacity="{a}"' if a < 1 else "") + "/>"
        for _, pts, fill, a in polys
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
        f'viewBox="0 0 {w:.0f} {h:.0f}"><rect width="100%" height="100%" fill="#fff"/>{body}</svg>\n'
    )
