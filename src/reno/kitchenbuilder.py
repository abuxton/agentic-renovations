"""Optional 3D kitchen drawings with KitchenBuilder (github.com/gatopeich/KitchenBuilder).

KitchenBuilder has no licence, so none of its code or textures are in this repo. `reno kitchen --draw` downloads it
from its own repository the first time, at the commit reviewed below, and keeps it in the user's cache folder.
Pages it makes contain its viewer and textures, so they are for private use. See docs/kitchens.md.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import types
from collections import Counter
from pathlib import Path

from reno.external import Tool
from reno.kitchen import (BASE, CARCASS, PLINTH, TALL, WORKTOP_DEPTH, WORKTOP_TOP, Layout, Run, worktops)
from reno.walls import Frame, LayoutError, frame_holes

# Read before use on 2026-12-27: it only writes the page it is asked for. Read the new code before changing this.
TOOL = Tool("KitchenBuilder", "https://github.com/gatopeich/KitchenBuilder", "a5dcefa3eca064aefd1d0beaf7222b93b6d77a49")


class _NoNumpy(types.ModuleType):
    """KitchenBuilder imports numpy without using it, so don't make people install it."""

    def __getattr__(self, name: str):
        if name.startswith("__"):
            raise AttributeError(name)
        raise LayoutError("this version of KitchenBuilder needs numpy: use `uv run --with numpy reno kitchen ...`")


def load(checkout: Path):
    source = checkout / "engine" / "kitchen.py"
    if not source.is_file():
        raise LayoutError(f"no KitchenBuilder at {checkout}: expected {source}")
    spec = importlib.util.spec_from_file_location("kitchenbuilder_engine", source)
    module = importlib.util.module_from_spec(spec)
    stub = importlib.util.find_spec("numpy") is None
    if stub:
        sys.modules["numpy"] = _NoNumpy("numpy")
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # leave the checkout as downloaded
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = keep
        if stub:
            del sys.modules["numpy"]
    return module


def write_page(layout: Layout, checkout: Path, out: Path) -> None:
    kb = load(checkout)
    k = layout.k
    pts = [layout.runs[0].frame.local((x * k, y * k)) for r, _ in layout.rooms for x, y in r["polygon"]]
    kb.PROJECT_NAME = layout.title
    kb.ROOM_WIDTH = max(x for x, _ in pts) / 10
    kb.ROOM_DEPTH = max(z for _, z in pts) / 10
    out.parent.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):  # it reports each texture it loads
        draw(kb, layout.runs, layout.rooms, layout.level, k)
        kb.generate_html(str(out))
    fit_viewer(out, kb.ROOM_WIDTH, kb.ROOM_DEPTH)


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


def fit_viewer(page: Path, width_cm: float, depth_cm: float) -> None:
    """Correct what the viewer fixes to its author's room, and open on a lit view of the whole kitchen.

    It hides everything over 1 m from the first wall once the camera is 2.65 m away. Walls are already
    invisible from behind, so that is not needed to see in.
    """
    w, d = width_cm / 100, depth_cm / 100
    view = f"?ambient=2&ceil=1&pos={w / 2:.2f},{2.2 + d / 3:.2f},{d + 1.6:.2f}&tgt={w / 2:.2f},0.7,{d / 3:.2f}"
    html = page.read_text(encoding="utf-8")
    for old, new in (("camera.position.z > 2.65", "false"),
                     ("new URLSearchParams(location.search)", f"new URLSearchParams(location.search || '{view}')")):
        if html.count(old) != 1:
            raise LayoutError(f"KitchenBuilder has changed: expected {old!r} once in its viewer")
        html = html.replace(old, new)
    page.write_text(html, encoding="utf-8")
