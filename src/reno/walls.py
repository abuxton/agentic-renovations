"""Walls of a room as you face them from inside, with their doors and windows. Used by kitchen and bathroom layouts."""

from __future__ import annotations

import math
from dataclasses import dataclass


class LayoutError(ValueError):
    """A layout that can't be read or drawn; the message says which entry and why."""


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
class Hole:
    id: str
    kind: str
    start: float
    end: float
    sill: float
    head: float


def room_frames(room: dict, k: float) -> list[Frame]:
    """One frame for each side of the room. Square corners only."""
    pts = [(x * k, y * k) for x, y in room["polygon"]]
    pairs = list(zip(pts, pts[1:] + pts[:1]))
    signed = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs)
    frames = []
    for a, b in pairs:
        length = math.dist(a, b)
        d = [(q - p) / length for p, q in zip(a, b)]
        if min(abs(v) for v in d) > 1e-6:
            raise LayoutError(f"room '{room['id']}' has an angled wall, which layouts can't use")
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
