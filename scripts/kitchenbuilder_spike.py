"""Spike S-07: draw a kitchen from our plan in KitchenBuilder, check it, and count the units.

Usage: uv run --with numpy --with pillow python scripts/kitchenbuilder_spike.py KITCHEN.yaml \
           [--kitchenbuilder PATH/TO/KitchenBuilder] [--out FOLDER] [--dry-run]

KITCHEN.yaml lists the units on each wall, left to right as you face the wall, in millimetres
(see projects/example/design/kitchen.yaml). Room shape, doors and windows come from the plan it names.
Without --kitchenbuilder it only checks the layout and writes the unit schedule.

KitchenBuilder (github.com/gatopeich/KitchenBuilder) has no licence, so none of its code or textures
are copied here: this script loads the checkout you point it at. See docs/spikes.md.
"""

from __future__ import annotations

import argparse
import importlib.util
import math
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import yaml

from reno.plan import load_plan, validate_plan

# Usual UK sizes, mm.
PLINTH, CARCASS, WORKTOP = 150, 720, 38
WORKTOP_TOP = PLINTH + CARCASS + WORKTOP
BASE_DEPTH, WORKTOP_DEPTH = 580, 620
WALL_BOTTOM, WALL_DEPTH, TALL_TOP = 1400, 320, 2150
MIN_AISLE = 1000  # reno-space-planning skill: working aisle of at least 1.0 m

BASE = {"base", "sink", "dishwasher", "washer", "oven"}  # these sit under a worktop
TALL = {"larder", "fridge"}
KINDS = BASE | TALL | {"range", "wall", "pier", "gap"}


@dataclass(frozen=True)
class Frame:
    """A wall as you face it from inside the room. Everything in mm; plan y runs down the page."""

    origin: tuple[float, float]  # left end
    right: tuple[int, int]
    inward: tuple[int, int]
    length: float

    def point(self, along: float, out: float) -> tuple[float, float]:
        return tuple(o + r * along + n * out for o, r, n in zip(self.origin, self.right, self.inward))

    def local(self, p: tuple[float, float]) -> tuple[float, float]:
        d = [a - b for a, b in zip(p, self.origin)]
        return sum(a * b for a, b in zip(d, self.right)), sum(a * b for a, b in zip(d, self.inward))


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


@dataclass(frozen=True)
class Hole:
    id: str
    kind: str
    start: float
    end: float
    sill: float
    head: float


@dataclass
class Run:
    id: str
    frame: Frame
    holes: list[Hole]
    units: list[Unit]


class KitchenError(ValueError):
    pass


def room_frames(room: dict, k: float) -> list[Frame]:
    """One frame for each side of the room. Straight, square walls only, like KitchenBuilder."""
    pts = [(x * k, y * k) for x, y in room["polygon"]]
    pairs = list(zip(pts, pts[1:] + pts[:1]))
    signed = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)
    frames = []
    for a, b in pairs:
        length = math.dist(a, b)
        d = [(q - p) / length for p, q in zip(a, b)]
        if min(abs(v) for v in d) > 1e-6:
            raise KitchenError(f"room '{room['id']}' has an angled wall, which KitchenBuilder can't draw")
        d = [round(v) for v in d]
        inward = (-d[1], d[0]) if signed > 0 else (d[1], -d[0])
        right = (inward[1], -inward[0])
        frames.append(Frame(a if tuple(d) == right else b, right, inward, length))
    return frames


def frame_holes(level: dict, frame: Frame, k: float, ceiling: float) -> list[Hole]:
    walls = {w["id"]: w for w in level.get("walls", [])}
    holes = []
    for op in level.get("openings", []):
        wall = walls[op["wall"]]
        s, e = ((x * k, y * k) for x, y in (wall["start"], wall["end"]))
        length = math.dist(s, e)
        ends = [frame.local(tuple(p + (q - p) * d * k / length for p, q in zip(s, e)))
                for d in (op["offset"], op["offset"] + op["width"])]
        if any(abs(out) > wall["thickness"] * k / 2 + 1 for _, out in ends):
            continue
        a, b = sorted(along for along, _ in ends)
        a, b = max(a, 0), min(b, frame.length)
        if b - a < 1:
            continue
        window = op["kind"] == "window"
        sill = op.get("sill", 900 / k) * k if window else 0
        default = {"window": 1200, "door": 2000, "opening": ceiling}[op["kind"]]
        holes.append(Hole(op["id"], op["kind"], a, b, sill, sill + op.get("height", default / k) * k))
    return holes


def place(run_id: str, specs: list[dict], wall_units: bool) -> list[Unit]:
    units, at = [], 0.0
    for n, spec in enumerate(specs, 1):
        kind, width = spec.get("kind"), spec.get("width")
        if kind not in KINDS or not isinstance(width, (int, float)) or width <= 0:
            raise KitchenError(f"{run_id} item {n}: needs a width in mm and a kind from {', '.join(sorted(KINDS))}")
        if wall_units and kind not in ("wall", "gap"):
            raise KitchenError(f"{run_id} item {n}: wall_units can only hold 'wall' and 'gap'")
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


def load_kitchen(path: Path) -> tuple[dict, dict, list[Run], list[tuple[dict, list[Frame]]]]:
    data = yaml.safe_load(path.read_text())
    plan = load_plan(path.parent / data["plan"])
    if errors := validate_plan(plan):
        raise KitchenError(f"{data['plan']} is not valid: {errors[0]}")
    k = 1000 if plan["units"] == "m" else 1
    level = next((lv for lv in plan["levels"] if any(r["id"] == data["rooms"][0] for r in lv["rooms"])), None)
    rooms = [next((r for r in (level or {"rooms": []})["rooms"] if r["id"] == i), None) for i in data["rooms"]]
    if None in rooms:
        raise KitchenError(f"no such room in {data['plan']}: {data['rooms'][rooms.index(None)]}")
    shapes = [(r, room_frames(r, k)) for r in rooms]
    runs = []
    for spec in data["runs"]:
        wall = next((w for w in level["walls"] if w["id"] == spec["wall"]), None)
        room, frames = next(((r, f) for r, f in shapes if r["id"] == spec.get("room", rooms[0]["id"])), (None, []))
        if wall is None or room is None:
            raise KitchenError(f"run '{spec['id']}': its wall or room is not in the plan")
        mid = [(a + b) / 2 * k for a, b in zip(wall["start"], wall["end"])]
        ends = [tuple(v * k for v in wall[e]) for e in ("start", "end")]
        near = [f for f in frames if abs(f.local(mid)[1]) <= wall["thickness"] * k / 2 + 1
                and all(abs(f.local(e)[1]) <= wall["thickness"] * k / 2 + 1 for e in ends)]
        if not near:
            raise KitchenError(f"run '{spec['id']}': wall '{wall['id']}' is not a side of room '{room['id']}'")
        frame = near[0]
        ceiling = room.get("ceiling_height", 2700 / k) * k
        runs.append(Run(spec["id"], frame, frame_holes(level, frame, k, ceiling),
                        place(spec["id"], spec["units"], False) + place(spec["id"], spec.get("wall_units", []), True)))
    return data, {"level": level, "k": k}, runs, shapes


def footprint(run: Run, unit: Unit) -> tuple[float, float, float, float]:
    (x1, y1), (x2, y2) = run.frame.point(unit.start, 0), run.frame.point(unit.end, unit.depth)
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def check(runs: list[Run]) -> list[str]:
    """Problems with the layout itself. These come from our plan; KitchenBuilder does not look for them."""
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


def schedule(title: str, runs: list[Run], problems: list[str]) -> str:
    """Quantities to price: units by size, worktop, plinth and doors."""
    counts = Counter((u.kind, u.width) for r in runs for u in r.units if u.kind != "pier")
    top = sum(b - a for r in runs for a, b in worktops(r)) / 1000
    plinth = sum(u.width for r in runs for u in r.units if u.kind in BASE | TALL) / 1000
    fronts = sum(u.spec.get("drawers") or (2 if u.width >= 800 else 1)
                 for r in runs for u in r.units if u.kind in {"base", "sink", "larder", "wall"})
    rows = [f"| {kind} | {width:.0f} | {n} |" for (kind, width), n in sorted(counts.items())]
    issues = [f"- {p}" for p in problems] or ["- None found."]
    return "\n".join([f"# {title}: unit schedule", "", "Counted from the layout. Not a supplier's order.", "",
                      "| Unit | Width (mm) | Number |", "|---|---:|---:|", *rows, "",
                      f"- Worktop: {top:.2f} m", f"- Plinth: {plinth:.2f} m",
                      f"- Door and drawer fronts (not appliances): {fronts}", "", "## Layout checks", "", *issues, ""])


def draw(kb, runs: list[Run], shapes, level: dict, k: float) -> None:
    """Fill KitchenBuilder's element list. It works in cm, with the first run's wall at z = 0."""
    main = runs[0].frame
    kb.elements.clear()
    used = Counter()

    def unique(name: str) -> str:
        """KitchenBuilder looks sizes up by name, so repeated names would show the wrong size on hover."""
        used[name] += 1
        return name if used[name] == 1 else f"{name} {used[name]}"

    def box(frame: Frame, name: str, etype: str, along, up, out, **kw) -> None:
        pts = [main.local(frame.point(a, o)) for a, o in zip(along, out)]
        (x1, x2), (z1, z2) = (sorted(v) for v in zip(*pts))
        kb.add(unique(name), etype, (x1 / 10, up[0] / 10, z1 / 10),
               ((x2 - x1) / 10, (up[1] - up[0]) / 10, (z2 - z1) / 10), **kw)

    for room, frames in shapes:
        ceiling = room.get("ceiling_height", 2700 / k) * k
        for n, f in enumerate(frames):
            nx = main.right[0] * f.inward[0] + main.right[1] * f.inward[1]
            nz = main.inward[0] * f.inward[0] + main.inward[1] * f.inward[1]
            outside = {"axis": "x", "dir": -nx} if nx else {"axis": "z", "dir": -nz}
            name = f"{room['name']} wall {n + 1}"

            def panel(a, b, lo, hi):
                if b - a > 1 and hi - lo > 1:
                    box(f, name, "wall", (a, b), (lo, hi), (-20, 0), material="pladur",
                        geometry="plane", wall_outside=outside, group="room/walls")

            at = 0.0
            for h in sorted(frame_holes(level, f, k, ceiling), key=lambda h: h.start):
                panel(at, h.start, 0, ceiling)
                panel(h.start, h.end, 0, h.sill)
                panel(h.start, h.end, h.head, ceiling)
                if h.kind == "window":
                    if nz == 1:  # KitchenBuilder's own window only faces one way
                        box(f, h.id, "light", (h.start, h.end), (h.sill, h.head), (0, 0),
                            geometry="window", lightswitch="mode", group="windows")
                    else:
                        box(f, h.id, "part", (h.start, h.end), (h.sill, h.head), (-15, -5),
                            material="fridge_shelf", lightswitch="mode", group="windows")
                at = h.end
            panel(at, f.length, 0, ceiling)
        # One floor slab per room: L-shaped rooms get their bounding box.
        pts = [main.local((x * k, y * k)) for x, y in room["polygon"]]
        (x1, x2), (z1, z2) = ((min(v), max(v)) for v in zip(*pts))
        kb.add(f"{room['name']} floor", "wall", (x1 / 10, -2, z1 / 10), ((x2 - x1) / 10, 2, (z2 - z1) / 10),
               material="floor", geometry="box", group="room")

    for run in runs:
        f = run.frame
        facing = main.inward[0] * f.inward[0] + main.inward[1] * f.inward[1]
        side = {1: "norte", -1: "sur"}.get(facing)  # KitchenBuilder can only open fronts on these two walls
        for u in run.units:
            span, up, out = (u.start, u.end), (u.bottom, u.top), (0, u.depth)
            fronts = u.spec.get("drawers", 0)
            if u.kind == "pier":
                ceiling = max(r.get("ceiling_height", 2700 / k) * k for r, _ in shapes)
                box(f, u.name, "part", span, (0, min(u.top, ceiling)), out, material="pladur", group="room/piers")
            elif side and u.kind not in ("range", "oven"):
                kw = {"material": "white"} if u.kind in ("dishwasher", "washer", "fridge") else {}
                mat = "white" if u.kind in ("washer", "fridge") else "agave"
                etype = "appl" if kw else "cabinet"
                grip = "bottom" if u.kind == "wall" else "side" if u.kind in TALL else "top"
                if fronts:
                    kw["drawers"] = fronts
                elif u.kind == "dishwasher":
                    kw["door"] = {"hinge": "bottom", "mat": mat}
                else:
                    kw["door"] = {"hinge": "double" if u.width >= 800 else u.spec.get("hinge", "left"), "mat": mat,
                                  "grip": "top" if u.width >= 800 and grip == "side" else grip}
                if etype == "cabinet":
                    kw["shelves"] = 5 if u.kind in TALL else None if fronts or u.kind == "sink" else 2
                    kw["no_top"] = u.kind == "sink" or None
                box(f, u.name, etype, span, up, out, group=f"{side}/{'upper' if u.kind == 'wall' else 'base'}/{u.name}", **kw)
            elif side:
                box(f, u.name, "appl", span, (max(u.bottom, 0), u.top), out, material="oven",
                    door={"hinge": "bottom", "mat": "oven", "grip": None}, group=f"{side}/base/{u.name}")
            else:  # closed fronts: right size and place, but they don't open
                appliance = u.kind in ("range", "oven", "dishwasher", "washer", "fridge")
                box(f, f"{u.name} (body)", "part", span, up, (0, u.depth - 20), group="side/bodies",
                    material="white" if appliance else "velazquez")
                n = fronts or (2 if u.width >= 800 and not appliance else 1)
                for i in range(n):
                    a, b, lo, hi = u.start, u.end, u.bottom, u.top
                    if fronts:
                        lo, hi = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
                    else:
                        a, b = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                    box(f, u.name, "part", (a + 2, b - 2), (lo + 2, hi - 2), (u.depth - 20, u.depth), group="side/fronts",
                        material="white" if u.kind in ("range", "washer", "fridge") else "agave")
            if u.kind in ("range",) or u.spec.get("hob"):
                y = WORKTOP_TOP
                box(f, f"{u.name} hob", "appl", (u.start + 30, u.end - 30), (y, y + 10), (45, 555),
                    material="induction_top", geometry="induction", group="hob")
            if u.kind in BASE | TALL:
                box(f, "Plinth", "part", span, (0, PLINTH), (0, u.depth - 50), group="plinth")
        for a, b in worktops(run):
            def slab(p, q, near, far):
                box(f, "Worktop", "counter", (p, q), (PLINTH + CARCASS, WORKTOP_TOP), (near, far),
                    material="lincoln", group="counter")
            at = a
            for u in (u for u in run.units if u.kind == "sink" and a <= u.start < b):
                bowl = min(500, u.width - 100)
                left, right = u.start + (u.width - bowl) / 2, u.start + (u.width + bowl) / 2
                slab(at, left, 0, WORKTOP_DEPTH)
                slab(left, right, 0, 110)
                slab(left, right, 510, WORKTOP_DEPTH)
                box(f, "Sink", "sink", (left, right), (WORKTOP_TOP - 190, WORKTOP_TOP - 5), (110, 510),
                    material="sink", geometry="sink", group="sink")
                box(f, "Tap", "appl", (u.start + u.width / 2 - 20, u.start + u.width / 2 + 20),
                    (WORKTOP_TOP, WORKTOP_TOP + 200), (45, 85), geometry="faucet", group="sink")
                at = right
            slab(at, b, 0, WORKTOP_DEPTH)


def load_kitchenbuilder(checkout: Path):
    source = checkout / "engine" / "kitchen.py"
    if not source.is_file():
        raise KitchenError(f"no KitchenBuilder at {checkout}: expected {source}")
    spec = importlib.util.spec_from_file_location("kitchenbuilder_engine", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fit_viewer(page: Path, width_cm: float, depth_cm: float) -> None:
    """Correct what the viewer fixes to its author's room, and open on a lit view of the whole kitchen.

    It hides everything over 1 m from the first wall once the camera is 2.65 m away. Walls are already
    invisible from behind, so that is not needed to see in.
    """
    w, d = width_cm / 100, depth_cm / 100
    view = f"?ambient=2&ceil=1&pos={w / 2:.2f},{2.2 + d / 3:.2f},{d + 1.6:.2f}&tgt={w / 2:.2f},0.7,{d / 3:.2f}"
    html = page.read_text()
    for old, new in (("camera.position.z > 2.65", "false"),
                     ("new URLSearchParams(location.search)", f"new URLSearchParams(location.search || '{view}')")):
        if html.count(old) != 1:
            raise KitchenError(f"KitchenBuilder has changed: expected {old!r} once in its viewer")
        html = html.replace(old, new)
    page.write_text(html)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("kitchen", type=Path)
    p.add_argument("--kitchenbuilder", type=Path, help="your own checkout of KitchenBuilder")
    p.add_argument("--out", type=Path, default=Path("tmp/kitchenbuilder"))
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    try:
        data, ctx, runs, shapes = load_kitchen(args.kitchen)
        problems = check(runs)
        text = schedule(data["title"], runs, problems)
        print(text)
        if args.dry_run:
            print(f"[DRY-RUN] Would write to {args.out}/")
            return 0
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "unit-schedule.md").write_text(text)
        if args.kitchenbuilder:
            kb = load_kitchenbuilder(args.kitchenbuilder)
            kb.PROJECT_NAME = data["title"]
            pts = [runs[0].frame.local((x * ctx["k"], y * ctx["k"])) for r, _ in shapes for x, y in r["polygon"]]
            kb.ROOM_WIDTH = max(x for x, _ in pts) / 10
            kb.ROOM_DEPTH = max(z for _, z in pts) / 10
            draw(kb, runs, shapes, ctx["level"], ctx["k"])
            kb.generate_html(str(args.out / "kitchen.html"))
            fit_viewer(args.out / "kitchen.html", kb.ROOM_WIDTH, kb.ROOM_DEPTH)
            print(f"✓ open {args.out / 'kitchen.html'} (needs the internet the first time)")
    except (KitchenError, KeyError, OSError) as exc:
        print(f"✗ {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
