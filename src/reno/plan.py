"""Load, validate and measure plan.yaml files."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from reno.paths import SCHEMA_PATH


@dataclass
class RoomMetrics:
    level: str
    id: str
    name: str
    area: float
    perimeter: float


def load_plan(path: Path) -> dict:
    with path.open() as fh:
        return yaml.safe_load(fh)


def polygon_area(points: list[list[float]]) -> float:
    """Shoelace formula; returns absolute area."""
    total = 0.0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


def polygon_perimeter(points: list[list[float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:] + points[:1]))


def validate_plan(plan: dict) -> list[str]:
    """Return a list of human-readable errors; empty means valid."""
    schema = json.loads(SCHEMA_PATH.read_text())
    errors = [
        f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
        for e in Draft202012Validator(schema).iter_errors(plan)
    ]
    if errors:
        return errors

    for level in plan["levels"]:
        lid = level["id"]
        seen: set[str] = set()
        for kind in ("rooms", "walls", "openings"):
            for item in level.get(kind, []):
                if item["id"] in seen:
                    errors.append(f"level {lid}: duplicate id '{item['id']}'")
                seen.add(item["id"])

        for room in level["rooms"]:
            if polygon_area(room["polygon"]) <= 0:
                errors.append(f"level {lid}: room '{room['id']}' has zero area")

        walls = {w["id"]: w for w in level.get("walls", [])}
        for wall in walls.values():
            if math.dist(wall["start"], wall["end"]) == 0:
                errors.append(f"level {lid}: wall '{wall['id']}' has zero length")
        for op in level.get("openings", []):
            wall = walls.get(op["wall"])
            if wall is None:
                errors.append(
                    f"level {lid}: opening '{op['id']}' references missing wall '{op['wall']}'"
                )
                continue
            length = math.dist(wall["start"], wall["end"])
            if op["offset"] + op["width"] > length + 1e-9:
                errors.append(
                    f"level {lid}: opening '{op['id']}' extends past end of wall '{wall['id']}' "
                    f"(offset {op['offset']} + width {op['width']} > length {length:.3f})"
                )
    return errors


def room_metrics(plan: dict) -> list[RoomMetrics]:
    return [
        RoomMetrics(
            level=level["id"],
            id=room["id"],
            name=room["name"],
            area=polygon_area(room["polygon"]),
            perimeter=polygon_perimeter(room["polygon"]),
        )
        for level in plan["levels"]
        for room in level["rooms"]
    ]


def area_unit(units: str) -> str:
    return "m²" if units == "m" else "mm²"
