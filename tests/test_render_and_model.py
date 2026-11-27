import base64
import json
import struct
import xml.etree.ElementTree as ET

from reno.model3d import _triangulate, build_mesh, to_gltf, to_obj
from reno.render import render_svg


def test_render_is_well_formed_svg(example_plan):
    svg = render_svg(example_plan)
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "Kitchen" in svg and "15.8 m²" in svg


def test_triangulate_concave_polygon():
    l_shape = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]
    assert len(_triangulate(l_shape)) == 4


def test_mesh_has_expected_materials(example_plan):
    mesh = build_mesh(example_plan)
    assert {"wall", "wall-unknown", "floor", "floor-wet", "glass"} <= set(mesh.groups)


def test_floor_triangles_cover_room_area(example_plan):
    mesh = build_mesh(example_plan)
    area = 0.0
    for mat in ("floor", "floor-wet"):
        for a, b, c in mesh.groups[mat]:
            area += abs((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])) / 2
    assert abs(area - 45.0) < 1e-6


def test_door_leaves_a_gap_in_the_wall(example_plan):
    # Nothing solid may occupy the front doorway (x 0.15–1.05 on the front wall) below 2.0 m.
    mesh = build_mesh(example_plan)
    for a, b, c in mesh.groups["wall"]:
        for x, y, z in (a, b, c):
            if abs(z) < 0.2 and 0.2 < x < 1.0:
                assert y >= 2.0 - 1e-9


def test_gltf_is_valid_json_with_consistent_buffer(example_plan):
    doc = json.loads(to_gltf(build_mesh(example_plan)))
    assert doc["asset"]["version"] == "2.0"
    raw = base64.b64decode(doc["buffers"][0]["uri"].split(",", 1)[1])
    assert len(raw) == doc["buffers"][0]["byteLength"]
    for acc in doc["accessors"]:
        view = doc["bufferViews"][acc["bufferView"]]
        assert view["byteLength"] == acc["count"] * 12
        assert acc["count"] % 3 == 0
        x, y, z = struct.unpack_from("<3f", raw, view["byteOffset"])
        assert all(lo - 1e-4 <= v <= hi + 1e-4 for v, lo, hi in zip((x, y, z), acc["min"], acc["max"]))


def test_obj_face_indices_are_in_range(example_plan):
    obj, mtl = to_obj(build_mesh(example_plan), "plan.mtl")
    n_verts = sum(1 for line in obj.splitlines() if line.startswith("v "))
    faces = [line for line in obj.splitlines() if line.startswith("f ")]
    assert faces and all(max(map(int, f.split()[1:])) <= n_verts for f in faces)
    assert "newmtl glass" in mtl


def test_cutaway_caps_wall_height(example_plan):
    from reno.model3d import to_isometric_svg

    mesh = build_mesh(example_plan, cutaway=1.2)
    assert max(v[1] for t in mesh.groups["wall"] for v in t) <= 1.2 + 1e-9
    assert ET.fromstring(to_isometric_svg(mesh)).tag.endswith("svg")


def test_review_page_has_each_level_and_rooms(example_plan, tmp_path):
    from reno.review import build_review

    html = build_review(tmp_path, example_plan)
    assert "Ground floor" in html and "Kitchen" in html
    assert "3.50 × 4.50" in html  # kitchen bounding box
    assert "class='est'" in html  # utility is estimated


def test_review_uses_manifest_roles(example_plan, tmp_path):
    import yaml

    from reno.review import build_review

    plans = tmp_path / "inputs" / "plans"
    plans.mkdir(parents=True)
    for name in ("listing.jpg", "old.png", "markup.png"):
        (plans / name).write_bytes(b"x")
    (tmp_path / "inputs" / "manifest.yaml").write_text(yaml.safe_dump({"files": [
        {"file": "plans/markup.png", "role": "plan-markup"},
        {"file": "plans/old.png", "role": "superseded"},
        {"file": "plans/listing.jpg", "role": "plan"},
    ]}))
    html = build_review(tmp_path, example_plan)
    assert "old.png" not in html
    assert html.index("listing.jpg") < html.index("markup.png")
