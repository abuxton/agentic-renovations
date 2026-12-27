"""Bathroom layouts: check the fittings against the plan, and write them for the optional Floorcery planner.

`design/bathroom.yaml` lists the fittings on each wall, left to right as you face it, in millimetres. The room, doors
and windows come from the plan it names. Format: docs/bathrooms.md. Downloading and starting Floorcery is in floorcery.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from reno.plan import load_plan, validate_plan
from reno.walls import Frame, Hole, LayoutError, frame_holes, room_frames

LAYOUT_FILE = Path("design/bathroom.yaml")
WC_SIDE = 400  # reno-space-planning skill: WC centre at least 0.4 m from a side wall
SCREEN = (25, 2000)  # thickness, height
MARGIN = 1000  # keeps the drawing clear of the planner's top left corner
DEFAULT_WALL = 100  # for a side of the room with no wall in the plan
WALL_TYPES = {"external": ("exterior", "e"), "party": ("structural", "b")}  # Floorcery's names, long and short


@dataclass(frozen=True)
class Kind:
    drawn_as: str  # Floorcery's name for it
    label: str
    width: float
    depth: float
    height: float
    colour: str = "#ffffff"


# Usual sizes, mm. Any fitting can give its own width, depth and height.
KINDS = {
    "bath": Kind("bathtub", "Bath", 1700, 700, 550),
    "shower": Kind("shower", "Shower enclosure", 900, 900, 2000, "#bae6fd"),
    "tray": Kind("showertray", "Shower tray", 1200, 800, 60, "#f3f1ec"),
    "wc": Kind("toilet", "WC", 400, 700, 780),
    "basin": Kind("vanity", "Basin", 600, 450, 850),
    "radiator": Kind("radiator", "Radiator", 600, 100, 700, "#f4f4f2"),
}


@dataclass(frozen=True)
class Fitting:
    id: str
    kind: str
    name: str
    frame: Frame
    start: float
    width: float
    depth: float
    height: float
    screen: str | None  # end of a bath or tray where its glass screen starts

    @property
    def end(self) -> float:
        return self.start + self.width

    @property
    def footprint(self) -> tuple[float, float, float, float]:
        (x1, y1), (x2, y2) = self.frame.point(self.start, 0), self.frame.point(self.end, self.depth)
        return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


@dataclass(frozen=True)
class Side:
    """One side of the room, with what the plan says about the wall there."""

    frame: Frame
    thickness: float
    type: tuple[str, str]
    holes: list[Hole]


@dataclass(frozen=True)
class Layout:
    title: str
    room: dict
    ceiling: float
    polygon: list[tuple[float, float]]
    sides: list[Side]  # side n runs from polygon point n to the next
    fittings: list[Fitting]


def _on_side(frame: Frame, wall: dict, k: float) -> bool:
    return all(abs(frame.local((wall[end][0] * k, wall[end][1] * k))[1]) <= wall["thickness"] * k / 2 + 1
               for end in ("start", "end"))


def _corners(polygon: list) -> list:
    """The polygon without points part-way along a straight side."""
    around = zip(polygon[-1:] + polygon[:-1], polygon, polygon[1:] + polygon[:1])
    return [b for a, b, c in around if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9]


def _place(run: dict, frame: Frame) -> list[Fitting]:
    out, at = [], 0.0
    for n, spec in enumerate(run["fittings"], 1):
        where, kind = f"{run['id']} item {n}", spec.get("kind")
        if kind != "gap" and kind not in KINDS:
            raise LayoutError(f"{where}: kind should be gap or one of {', '.join(KINDS)}")
        usual = KINDS.get(kind)
        size = {key: spec.get(key, getattr(usual, key, 0)) for key in ("width", "depth", "height")}
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 for v in size.values()) or not size["width"]:
            raise LayoutError(f"{where}: sizes should be numbers in mm, and a gap needs a width")
        screen = spec.get("screen")
        if screen is not None and (screen not in ("left", "right") or kind not in ("bath", "tray")):
            raise LayoutError(f"{where}: screen should be left or right, on a bath or tray")
        if usual:
            out.append(Fitting(f"{run['id']}-{n}", kind, str(spec.get("name", usual.label)), frame, at, **size, screen=screen))
        at += size["width"]
    return out


def load_layout(path: Path) -> Layout:
    """Read a bathroom layout and the plan it names (a path relative to the layout file)."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise LayoutError(f"{path} is not valid YAML: {exc}") from None
    if not isinstance(data, dict) or (missing := [key for key in ("plan", "room", "runs") if not data.get(key)]):
        raise LayoutError(f"{path}: missing {', '.join(missing) if isinstance(data, dict) else 'plan, room, runs'}")
    plan_path = path.parent / data["plan"]
    if not plan_path.is_file():
        raise LayoutError(f"{path}: no plan at {plan_path}")
    plan = load_plan(plan_path)
    if errors := validate_plan(plan):
        raise LayoutError(f"{data['plan']} is not valid: {errors[0]}")
    k = 1000 if plan["units"] == "m" else 1
    level, room = next(((lv, r) for lv in plan["levels"] for r in lv["rooms"] if r["id"] == data["room"]), (None, None))
    if room is None:
        raise LayoutError(f"no such room in {data['plan']}: {data['room']}")
    room = {**room, "polygon": _corners(room["polygon"])}
    ceiling = room.get("ceiling_height", 2400 / k) * k
    sides, by_wall = [], {}
    for frame in room_frames(room, k):
        walls = [w for w in level.get("walls", []) if _on_side(frame, w, k)]
        by_wall |= {w["id"]: frame for w in walls}
        sides.append(Side(frame, max((w["thickness"] * k for w in walls), default=DEFAULT_WALL),
                          WALL_TYPES.get(walls[0]["type"] if walls else "", ("partition", "n")),
                          frame_holes(level, frame, k, ceiling)))
    fittings = []
    for n, run in enumerate(data["runs"], 1):
        if missing := [key for key in ("id", "wall", "fittings") if not run.get(key)]:
            raise LayoutError(f"{path}: run {n} is missing {', '.join(missing)}")
        if run["wall"] not in by_wall:
            raise LayoutError(f"run '{run['id']}': wall '{run['wall']}' is not a side of room '{room['id']}'")
        fittings += _place(run, by_wall[run["wall"]])
    return Layout(str(data.get("title", room["name"])), room, ceiling, [(x * k, y * k) for x, y in room["polygon"]],
                  sides, fittings)


def check(layout: Layout) -> list[str]:
    """Fittings that don't fit the room. These come from our plan and need no planner."""
    out = []
    holes = {side.frame: side.holes for side in layout.sides}
    for f in layout.fittings:
        label = f"{f.name} ({f.start:.0f}–{f.end:.0f} mm)"
        if f.end > f.frame.length + 1:
            out.append(f"{label} runs {f.end - f.frame.length:.0f} mm past the end of the wall")
        for h in holes[f.frame]:
            if min(f.end, h.end) - max(f.start, h.start) > 1 and f.height > h.sill:
                out.append(f"{label} covers the {h.kind} '{h.id}'")
        centre = (f.start + f.end) / 2
        side = min(centre, f.frame.length - centre)
        if f.kind == "wc" and side < WC_SIDE:
            out.append(f"{label}: its centre is {side:.0f} mm from the side wall; allow at least {WC_SIDE} mm")
    for i, a in enumerate(layout.fittings):
        for b in layout.fittings[i + 1:]:
            p, q = a.footprint, b.footprint
            if min(p[2], q[2]) - max(p[0], q[0]) > 1 and min(p[3], q[3]) - max(p[1], q[1]) > 1:
                out.append(f"{a.name} and {b.name} overlap")
    return out


def _outer_corners(layout: Layout) -> list[tuple[float, float]]:
    """Where the centre lines of neighbouring walls meet. The planner needs them to join, or it gets room sizes wrong."""
    corners = []
    for n, (x, y) in enumerate(layout.polygon):
        for side in (layout.sides[n - 1], layout.sides[n]):
            x -= side.frame.inward[0] * side.thickness / 2
            y -= side.frame.inward[1] * side.thickness / 2
        corners.append((x, y))
    return corners


def to_floorcery(layout: Layout) -> dict:
    """The room and its fittings as a Floorcery project: mm, x right, y down, positions at centres."""
    dx, dy = (MARGIN - min(p[i] for p in layout.polygon) for i in (0, 1))

    def at(x: float, y: float) -> dict:
        return {"x": round(x + dx), "y": round(y + dy)}

    def item(id_: str, type_: str, name: str, frame: Frame, along: float, out: float, w: float, d: float, **more) -> dict:
        centre = at(*frame.point(along, out))
        # Turned so its back is to the wall. Clockwise degrees; 0 faces down the page.
        rot = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): 270}[frame.inward]
        return {"id": id_, "type": type_, "name": name, "cx": centre["x"], "cy": centre["y"], "w": round(w),
                "d": round(d), "rot": rot, **more}

    corners = _outer_corners(layout)
    walls, items = [], []
    for n, side in enumerate(layout.sides):
        wall = f"wall-{n + 1}"
        start, end = sorted((corners[n], corners[(n + 1) % len(corners)]))
        half = [side.thickness / 2 * abs(v) for v in side.frame.inward]
        near, far = at(start[0] - half[0], start[1] - half[1]), at(end[0] + half[0], end[1] + half[1])
        # The 3D view draws the outline, and the measurements use the centre line, so it needs both.
        walls.append({"id": wall, "start": at(*start), "end": at(*end), "thickness": round(side.thickness),
                      "height": round(layout.ceiling), "type": side.type[0], "legacyKind": side.type[1],
                      "legacyRect": [near["x"], near["y"], far["x"], far["y"], side.type[1]]})
        for h in side.holes:
            glass = {"sillHeight": round(h.sill), "windowHeight": round(h.head - h.sill), "sections": 1}
            items.append(item(h.id, "windowbuilt" if h.kind == "window" else "door", h.kind.capitalize(), side.frame,
                              (h.start + h.end) / 2, -side.thickness / 2, h.end - h.start, side.thickness, wallId=wall,
                              color="#bae6fd" if h.kind == "window" else "#c8ab8d",
                              **(glass if h.kind == "window" else {})))
    for f in layout.fittings:
        kind = KINDS[f.kind]
        items.append(item(f.id, kind.drawn_as, f.name, f.frame, (f.start + f.end) / 2, f.depth / 2, f.width, f.depth,
                          h=round(f.height), color=kind.colour))
        if f.screen:
            thick, high = SCREEN
            long = min(1000, f.width)
            middle = f.start + long / 2 if f.screen == "left" else f.end - long / 2
            items.append(item(f"{f.id}-screen", "bathscreen", "Glass screen", f.frame, middle, f.depth - thick / 2,
                              long, thick, h=high, color="#bdd5d4"))
    room = layout.room
    polygon = [[p["x"], p["y"]] for p in (at(*q) for q in layout.polygon)]
    return {"layoutType": "empty", "furniture": items, "rooms": {room["id"]: {"name": room["name"], "mat": "tile600"}},
            "architecture": {"version": 2, "ceilingHeight": round(layout.ceiling), "walls": [w["legacyRect"] for w in walls], "wallSegments": walls,
                             "windows": [], "doors": [], "slides": [],
                             "rooms": [{"id": room["id"], "name": room["name"], "poly": polygon, "mat": "tile600"}]}}
