"""Build a single HTML page for a human to check a digitised plan against its source."""

from __future__ import annotations

from html import escape
from pathlib import Path

import yaml

from reno.model3d import build_mesh, to_isometric_svg
from reno.plan import area_unit, polygon_area, polygon_perimeter
from reno.render import render_svg

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".svg"}

CSS = """
body{font-family:system-ui,sans-serif;margin:24px;color:#222;max-width:1600px}
h1{margin:0 0 4px}h2{margin-top:32px;border-bottom:1px solid #ddd;padding-bottom:4px}
.sub{color:#666;margin-bottom:16px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
.card{border:1px solid #ddd;border-radius:6px;padding:8px;background:#fafafa}.card h3{margin:0 0 6px;font-size:14px}
.card img,.card svg{width:100%;height:auto;background:#fff}
table{border-collapse:collapse;font-size:13px;margin:8px 0}th,td{border:1px solid #ddd;padding:4px 8px;text-align:left}
th{background:#f2f2f2}td.num{text-align:right;font-variant-numeric:tabular-nums}.est{color:#b7410e;font-weight:600}
ol li{margin:4px 0}.note{color:#555;font-size:12px}
"""


def _source_images(project: Path) -> list[Path]:
    """Plans to show: from the manifest when present (role plan, then plan-markup; other roles such
    as `superseded` are skipped), otherwise every image in inputs/plans/."""
    inputs = project / "inputs"
    manifest = inputs / "manifest.yaml"
    if manifest.exists():
        files = (yaml.safe_load(manifest.read_text()) or {}).get("files", [])
        order = {"plan": 0, "plan-markup": 1}
        chosen = sorted(
            (e for e in files if e.get("role") in order and e.get("status") != "missing"),
            key=lambda e: (order[e["role"]], e["file"]),
        )
        paths = [inputs / e["file"] for e in chosen]
        return [p for p in paths if p.exists() and p.suffix.lower() in IMAGE_EXT]
    plans = inputs / "plans"
    if not plans.is_dir():
        return []
    return sorted(p for p in plans.iterdir() if p.suffix.lower() in IMAGE_EXT)


def build_review(project: Path, plan: dict, plan_name: str = "plan.yaml") -> str:
    unit = plan["units"]
    a_unit = area_unit(unit)
    sources = _source_images(project)
    src_html = "".join(
        f'<div class="card"><h3>Source: {escape(p.name)}</h3>'
        f'<a href="{escape(p.relative_to(project).as_posix())}" target="_blank">'
        f'<img src="{escape(p.relative_to(project).as_posix())}" alt="{escape(p.name)}"></a></div>'
        for p in sources
    ) or '<p class="note">No images in inputs/plans/.</p>'

    parts = [
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Plan review — {escape(project.name)}</title>"
        f"<style>{CSS}</style></head><body>",
        f"<h1>Plan review — {escape(project.name)}</h1>",
        f"<div class='sub'>{escape(plan_name)} · units {unit} · scale: {escape(plan['scale']['source'])}"
        f"{' — ' + escape(plan['scale'].get('reference', '')) if plan['scale'].get('reference') else ''}</div>",
        "<h2>How to check</h2><ol>"
        "<li>Compare each floor's digitised plan with the source sheet (click a source image to open it full size).</li>"
        "<li>In the room tables, compare <b>width × depth</b> with the dimensions printed on the sheet.</li>"
        "<li>Rooms in <span class='est'>orange</span> have no printed dimension and were scaled from the drawing.</li>"
        "<li>Check that doors and windows sit on the right walls (brown = door, blue = window).</li>"
        "<li>Walls in rust have <b>unknown</b> load-bearing status: they need a structural engineer before removal.</li>"
        "<li>Reply with corrections (room, what's wrong) or confirm the plan.</li></ol>",
        f"<h2>Source</h2><div class='grid'>{src_html}</div>",
    ]

    total = 0.0
    for level in plan["levels"]:
        single = {**plan, "levels": [level]}
        plan_svg = render_svg(single)
        iso_svg = to_isometric_svg(build_mesh(single, cutaway=1.2))
        rows = []
        for room in level["rooms"]:
            xs = [p[0] for p in room["polygon"]]
            ys = [p[1] for p in room["polygon"]]
            area = polygon_area(room["polygon"])
            total += area
            cls = " class='est'" if room.get("estimated") else ""
            rows.append(
                f"<tr><td{cls}>{escape(room['name'])}</td><td>{escape(room['id'])}</td>"
                f"<td class='num'>{max(xs) - min(xs):.2f} × {max(ys) - min(ys):.2f}</td>"
                f"<td class='num'>{area:.2f}</td><td class='num'>{polygon_perimeter(room['polygon']):.2f}</td>"
                f"<td class='note'>{escape(room.get('notes', ''))}</td></tr>"
            )
        level_area = sum(polygon_area(r["polygon"]) for r in level["rooms"])
        walls = [w for w in level.get("walls", []) if w["load_bearing"] == "unknown"]
        wall_rows = "".join(
            f"<tr><td>{escape(w['id'])}</td><td class='num'>{w['thickness']:.2f}</td>"
            f"<td>{escape(w['type'])}</td><td class='note'>{escape(w.get('notes', ''))}</td></tr>"
            for w in walls
        )
        parts += [
            f"<h2>{escape(level['name'])} — {level_area:.1f} {a_unit}</h2>",
            f"<div class='grid'><div class='card'><h3>Digitised plan</h3>{plan_svg}</div>"
            f"<div class='card'><h3>3D cutaway (walls capped at 1.2 m)</h3>{iso_svg}</div></div>",
            "<table><tr><th>Room</th><th>id</th>"
            f"<th>width × depth ({unit}, bounding box)</th><th>area ({a_unit})</th>"
            f"<th>perimeter ({unit})</th><th>notes</th></tr>{''.join(rows)}</table>",
        ]
        if walls:
            parts.append(
                "<details><summary>Walls with unknown load-bearing status "
                f"({len(walls)})</summary><table><tr><th>wall</th><th>thickness</th><th>type</th>"
                f"<th>notes</th></tr>{wall_rows}</table></details>"
            )
    parts.append(f"<h2>Total internal floor area: {total:.1f} {a_unit}</h2></body></html>\n")
    return "".join(parts)
