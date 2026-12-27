"""Kitchen layouts: check the units against the plan, and count what there is to price.

`design/kitchen.yaml` lists the units on each wall, left to right as you face it, in millimetres. The room, doors
and windows come from the plan it names. Format: docs/kitchens.md. The optional 3D drawing is in kitchenbuilder.py.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

from reno.plan import load_plan, validate_plan
from reno.walls import Frame, Hole, LayoutError, frame_holes, room_frames

LAYOUT_FILE = Path("design/kitchen.yaml")

# Usual UK sizes, mm.
PLINTH, CARCASS, WORKTOP = 150, 720, 38
WORKTOP_TOP = PLINTH + CARCASS + WORKTOP
BASE_DEPTH, WORKTOP_DEPTH = 580, 620
WALL_BOTTOM, WALL_DEPTH, TALL_TOP = 1400, 320, 2150
MIN_AISLE = 1000  # reno-space-planning skill: working aisle of at least 1.0 m

BASE = {"base", "sink", "dishwasher", "washer", "oven"}  # these sit under a worktop
TALL = {"larder", "fridge"}
KINDS = BASE | TALL | {"range", "wall", "pier", "gap"}
FREESTANDING = {"fridge", "washer", "range"}  # bought as appliances, with nothing for a kitchen fitter to build
PLINTH_LENGTH = 2.6  # metres. The shortest length our price sources sell


@dataclass(frozen=True)
class Unit:
    run: str
    kind: str
    name: str
    start: float
    width: float
    depth: float
    bottom: float
    top: float
    spec: dict

    @property
    def end(self) -> float:
        return self.start + self.width


@dataclass
class Run:
    id: str
    frame: Frame
    holes: list[Hole]
    units: list[Unit]


@dataclass
class Layout:
    title: str
    level: dict
    k: float  # plan units to mm
    runs: list[Run]
    rooms: list[tuple[dict, list[Frame]]]


def place(run_id: str, specs: list[dict], wall_units: bool) -> list[Unit]:
    units, at = [], 0.0
    for n, spec in enumerate(specs, 1):
        kind, width = spec.get("kind"), spec.get("width")
        if kind not in KINDS or not isinstance(width, (int, float)) or width <= 0:
            raise LayoutError(f"{run_id} item {n}: needs a width in mm and a kind from {', '.join(sorted(KINDS))}")
        if wall_units and kind not in ("wall", "gap"):
            raise LayoutError(f"{run_id} item {n}: wall_units can only hold 'wall' and 'gap'")
        if kind != "gap":
            bottom, top, depth = PLINTH, PLINTH + CARCASS, BASE_DEPTH
            if kind in TALL:
                top = TALL_TOP
            elif kind == "wall":
                bottom, top, depth = WALL_BOTTOM, WALL_BOTTOM + CARCASS, WALL_DEPTH
            elif kind == "range":
                bottom, top, depth = 0, WORKTOP_TOP, 600
            elif kind == "pier":
                bottom, top = 0, math.inf
            units.append(Unit(run_id, kind, spec.get("name", kind.capitalize()), at, width,
                              spec.get("depth", depth), bottom, spec.get("height", top), spec))
        at += width
    return units


def _read(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise LayoutError(f"{path} is not valid YAML: {exc}") from None
    if not isinstance(data, dict):
        raise LayoutError(f"{path} should hold title, plan, rooms and runs")
    if missing := [key for key in ("plan", "rooms", "runs") if not data.get(key)]:
        raise LayoutError(f"{path}: missing {', '.join(missing)}")
    for n, run in enumerate(data["runs"], 1):
        if missing := [key for key in ("id", "wall", "units") if not run.get(key)]:
            raise LayoutError(f"{path}: run {n} is missing {', '.join(missing)}")
    return data


def load_layout(path: Path) -> Layout:
    """Read a kitchen layout and the plan it names (a path relative to the layout file)."""
    data = _read(path)
    plan_path = path.parent / data["plan"]
    if not plan_path.is_file():
        raise LayoutError(f"{path}: no plan at {plan_path}")
    plan = load_plan(plan_path)
    if errors := validate_plan(plan):
        raise LayoutError(f"{data['plan']} is not valid: {errors[0]}")
    k = 1000 if plan["units"] == "m" else 1
    level = next((lv for lv in plan["levels"] if any(r["id"] == data["rooms"][0] for r in lv["rooms"])), None)
    rooms = [next((r for r in (level or {"rooms": []})["rooms"] if r["id"] == i), None) for i in data["rooms"]]
    if None in rooms:
        raise LayoutError(f"no such room in {data['plan']}: {data['rooms'][rooms.index(None)]}")
    shapes = [(r, room_frames(r, k)) for r in rooms]
    runs = []
    for spec in data["runs"]:
        wall = next((w for w in level["walls"] if w["id"] == spec["wall"]), None)
        room, frames = next(((r, f) for r, f in shapes if r["id"] == spec.get("room", rooms[0]["id"])), (None, []))
        if wall is None or room is None:
            raise LayoutError(f"run '{spec['id']}': its wall or room is not in the plan")
        mid = [(a + b) / 2 * k for a, b in zip(wall["start"], wall["end"])]
        ends = [tuple(v * k for v in wall[e]) for e in ("start", "end")]
        near = [f for f in frames if abs(f.local(mid)[1]) <= wall["thickness"] * k / 2 + 1
                and all(abs(f.local(e)[1]) <= wall["thickness"] * k / 2 + 1 for e in ends)]
        if not near:
            raise LayoutError(f"run '{spec['id']}': wall '{wall['id']}' is not a side of room '{room['id']}'")
        frame = near[0]
        ceiling = room.get("ceiling_height", 2700 / k) * k
        runs.append(Run(spec["id"], frame, frame_holes(level, frame, k, ceiling),
                        place(spec["id"], spec["units"], False) + place(spec["id"], spec.get("wall_units", []), True)))
    return Layout(str(data.get("title", "Kitchen")), level, k, runs, shapes)


def footprint(run: Run, unit: Unit) -> tuple[float, float, float, float]:
    (x1, y1), (x2, y2) = run.frame.point(unit.start, 0), run.frame.point(unit.end, unit.depth)
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def check(runs: list[Run]) -> list[str]:
    """Problems with the layout itself. These come from our plan."""
    out = []
    for run in runs:
        for u in run.units:
            label = f"{run.id}: {u.name} ({u.start:.0f}–{u.end:.0f} mm)"
            if u.end > run.frame.length + 1:
                out.append(f"{label} runs {u.end - run.frame.length:.0f} mm past the end of the wall")
            top = u.top + (WORKTOP if u.kind in BASE else 0)
            for h in run.holes:
                if min(u.end, h.end) - max(u.start, h.start) > 1 and u.bottom < h.head and top > h.sill:
                    detail = f"by {top - h.sill:.0f} mm in height" if h.kind == "window" and u.bottom < h.sill else ""
                    out.append(f"{label} covers the {h.kind} '{h.id}' {detail}".rstrip())
    flat = [(r, u, footprint(r, u)) for r in runs for u in r.units]
    for i, (r1, u1, a) in enumerate(flat):
        for r2, u2, b in flat[i + 1:]:
            if r1 is r2 or u1.top <= u2.bottom or u2.top <= u1.bottom:
                continue
            if min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1:
                out.append(f"{r1.id}: {u1.name} and {r2.id}: {u2.name} overlap")
            elif r1.frame.inward == tuple(-v for v in r2.frame.inward):
                axis = 0 if r1.frame.inward[0] else 1
                shared = min(a[3 - axis], b[3 - axis]) - max(a[1 - axis], b[1 - axis])
                aisle = max(a[axis], b[axis]) - min(a[axis + 2], b[axis + 2])
                if shared > 1 and aisle < MIN_AISLE:
                    out.append(f"only {aisle:.0f} mm between {r1.id}: {u1.name} and {r2.id}: {u2.name}")
    return out


def worktops(run: Run) -> list[tuple[float, float]]:
    """Stretches of worktop: neighbouring units that sit under one."""
    spans: list[list[float]] = []
    for u in run.units:
        if u.kind in BASE:
            if spans and abs(spans[-1][1] - u.start) < 1:
                spans[-1][1] = u.end
            else:
                spans.append([u.start, u.end])
    return [tuple(s) for s in spans]


def fronts(unit: Unit) -> int:
    """Doors and drawer fronts on a unit, not counting an appliance's own."""
    if unit.kind not in {"base", "sink", "larder", "wall", "dishwasher"}:
        return 0
    return unit.spec.get("drawers") or (2 if unit.width >= 800 and unit.kind != "dishwasher" else 1)


def unit_key(unit: Unit) -> str:
    return f"{'drawers' if unit.spec.get('drawers') else unit.kind}-{unit.width:g}"


def quantities(runs: list[Run]) -> dict[str, float]:
    """What there is to price, by the names cost lines use: `qty: kitchen.base-600`."""
    units = [u for r in runs for u in r.units if u.kind != "pier"]
    out: dict[str, float] = dict(sorted(Counter(unit_key(u) for u in units).items()))
    plinth = sum(u.width for u in units if u.kind in BASE | TALL and u.kind not in FREESTANDING) / 1000
    out |= {"units": sum(u.kind not in FREESTANDING for u in units),
            "fronts": sum(fronts(u) for u in units),
            "worktop-m": round(sum(b - a for r in runs for a, b in worktops(r)) / 1000, 2),
            "plinth-lengths": math.ceil(plinth / PLINTH_LENGTH),
            "cutouts": sum(u.kind == "sink" for u in units) + sum(bool(u.spec.get("hob")) for u in units)}
    return out


TOTALS = {"units": ("Units to fit", ""), "fronts": ("Doors and drawer fronts", ""), "worktop-m": ("Worktop", " m"),
          "plinth-lengths": (f"Plinth, {PLINTH_LENGTH:g} m lengths", ""), "cutouts": ("Sink and hob cut-outs", "")}
UNIT_KEY = re.compile(rf"({'|'.join(sorted((KINDS | {'drawers'}) - {'pier', 'gap'}))})-\d+(\.\d+)?")


def quantity(counts: dict[str, float], key: str) -> float:
    """One count, or 0 for a unit the layout doesn't have. Anything else is a mistake in the name."""
    if key in counts or UNIT_KEY.fullmatch(key):
        return counts.get(key, 0)
    raise LayoutError(f"no quantity called 'kitchen.{key}'; use a unit such as kitchen.base-600, "
                       f"or {', '.join('kitchen.' + name for name in TOTALS)}")


def unpriced(counts: dict[str, float], used: set[str]) -> list[str]:
    """Units in the layout that no cost line counts. Freestanding appliances are priced as appliances."""
    return [key for key in counts if key not in TOTALS and key not in used and key.split("-")[0] not in FREESTANDING]


def schedule(layout: Layout) -> str:
    counts = quantities(layout.runs)
    rows = [f"  {'kitchen.' + key:<26}{n:>6g}" for key, n in counts.items() if key not in TOTALS]
    rows += [""] + [f"  {'kitchen.' + key:<26}{counts[key]:>6g}{unit:<3} {label}" for key, (label, unit) in TOTALS.items()]
    return "\n".join([layout.title, "", *rows])
