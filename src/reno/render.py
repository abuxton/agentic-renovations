"""Render plan.yaml to a self-contained SVG for visual checking."""

from __future__ import annotations

import math
from html import escape

from reno.plan import area_unit, polygon_area

PX_PER_M = 80
MARGIN = 40
LEVEL_GAP = 60
TITLE_H = 44

ROOM_FILL = {
    "kitchen": "#fdf1d6", "bathroom": "#dceefb", "wc": "#dceefb", "utility": "#e7eef0",
    "bedroom": "#ece4f6", "living": "#e5f3e1", "dining": "#f3ebe1", "hall": "#f2f2f2",
    "landing": "#f2f2f2", "stairs": "#e6e6e6", "study": "#f6e9ef",
}
OPENING_COLOUR = {"door": "#8a5a2b", "window": "#2b6cb0", "opening": "#888888"}


def _bounds(level: dict) -> tuple[float, float, float, float]:
    pts = [p for r in level["rooms"] for p in r["polygon"]]
    pts += [p for w in level.get("walls", []) for p in (w["start"], w["end"])]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def render_svg(plan: dict) -> str:
    k = PX_PER_M if plan["units"] == "m" else PX_PER_M / 1000
    unit = area_unit(plan["units"])
    body: list[str] = []
    y_cursor = MARGIN
    width = 0.0

    for level in plan["levels"]:
        x0, y0, x1, y1 = _bounds(level)
        ox, oy = MARGIN - x0 * k, y_cursor + TITLE_H - y0 * k

        def tx(p: list[float]) -> tuple[float, float]:
            return ox + p[0] * k, oy + p[1] * k

        body.append(
            f'<text x="{MARGIN}" y="{y_cursor + 18}" class="title">{escape(level["name"])}</text>'
        )
        labels: list[str] = []
        for room in level["rooms"]:
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in map(tx, room["polygon"]))
            fill = ROOM_FILL.get(room["type"], "#f7f7f7")
            dash = ' stroke-dasharray="4 3"' if room.get("estimated") else ""
            body.append(f'<polygon points="{pts}" fill="{fill}" stroke="#bbb"{dash}/>')
            cx = sum(p[0] for p in room["polygon"]) / len(room["polygon"])
            cy = sum(p[1] for p in room["polygon"]) / len(room["polygon"])
            lx, ly = tx([cx, cy])
            area = polygon_area(room["polygon"])
            # Shrink labels to fit narrow rooms (approx. 0.6 em per character).
            width_px = (max(p[0] for p in room["polygon"]) - min(p[0] for p in room["polygon"])) * k
            size = max(6.0, min(12.0, (width_px - 6) / (0.6 * max(len(room["name"]), 1))))
            labels.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" class="room" font-size="{size:.1f}">'
                f'{escape(room["name"])}</text>'
                f'<text x="{lx:.1f}" y="{ly + size + 2:.1f}" class="area" '
                f'font-size="{min(10.0, size):.1f}">{area:.1f} {unit}</text>'
            )

        walls = {w["id"]: w for w in level.get("walls", [])}
        for wall in walls.values():
            (ax, ay), (bx, by) = tx(wall["start"]), tx(wall["end"])
            colour = {"yes": "#222", "no": "#666", "unknown": "#b7410e"}[wall["load_bearing"]]
            body.append(
                f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" '
                f'stroke="{colour}" stroke-width="{max(wall["thickness"] * k, 1.5):.1f}" '
                f'stroke-linecap="square"><title>{escape(wall["id"])} '
                f'(load-bearing: {wall["load_bearing"]})</title></line>'
            )

        for op in level.get("openings", []):
            wall = walls[op["wall"]]
            (sx, sy), (ex, ey) = wall["start"], wall["end"]
            length = math.dist(wall["start"], wall["end"])
            ux, uy = (ex - sx) / length, (ey - sy) / length
            a = tx([sx + ux * op["offset"], sy + uy * op["offset"]])
            b = tx([sx + ux * (op["offset"] + op["width"]), sy + uy * (op["offset"] + op["width"])])
            sw = max(wall["thickness"] * k, 1.5)
            body.append(
                f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
                f'stroke="#fff" stroke-width="{sw + 1:.1f}"/>'
                f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
                f'stroke="{OPENING_COLOUR[op["kind"]]}" stroke-width="3">'
                f'<title>{escape(op["id"])} ({op["kind"]}, {op["width"]})</title></line>'
            )
        body.extend(labels)  # labels last so neighbouring rooms, walls and openings never cover them

        width = max(width, (x1 - x0) * k + 2 * MARGIN)
        y_cursor += TITLE_H + (y1 - y0) * k + LEVEL_GAP

    height = y_cursor - LEVEL_GAP + MARGIN
    legend_y = height - 12
    legend = (
        f'<text x="{MARGIN}" y="{legend_y}" class="legend">Walls: black = load-bearing, '
        f'grey = non-structural, rust = UNKNOWN (survey needed). '
        f'Openings: brown = door, blue = window. Dashed room = estimated dimensions. '
        f'Scale source: {escape(plan["scale"]["source"])}</text>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height + 10:.0f}" '
        f'viewBox="0 0 {width:.0f} {height + 10:.0f}" font-family="system-ui, sans-serif">'
        "<style>.title{font-size:16px;font-weight:600}.room{text-anchor:middle}"
        ".area{fill:#555;text-anchor:middle}.legend{font-size:10px;fill:#555}</style>"
        f'<rect width="100%" height="100%" fill="#fff"/>{"".join(body)}{legend}</svg>\n'
    )
