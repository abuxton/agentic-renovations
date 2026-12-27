"""The layout checks in the S-07 spike. KitchenBuilder itself is not needed."""
import importlib.util
import sys

import pytest
import yaml

from reno.paths import REPO_ROOT

spec = importlib.util.spec_from_file_location("kitchen_spike", REPO_ROOT / "scripts/kitchenbuilder_spike.py")
spike = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = spike
spec.loader.exec_module(spike)

EXAMPLE = REPO_ROOT / "projects/example/design/kitchen.yaml"


def problems(tmp_path, edit):
    data = yaml.safe_load(EXAMPLE.read_text())
    data["plan"] = str(REPO_ROOT / "projects/example/plan.yaml")
    edit(data["runs"])
    path = tmp_path / "kitchen.yaml"
    path.write_text(yaml.safe_dump(data))
    return spike.check(spike.load_kitchen(path)[2])


def test_example_fits_its_room(tmp_path):
    assert problems(tmp_path, lambda runs: None) == []


def test_openings_are_measured_from_the_left_as_you_face_the_wall():
    side = spike.load_kitchen(EXAMPLE)[2][1]
    door = next(h for h in side.holes if h.id == "utility-dr")
    assert (door.start, door.end) == pytest.approx((1200, 2000))


@pytest.mark.parametrize("edit, expected", [
    (lambda r: r[0]["units"].append({"kind": "base", "width": 300}), "300 mm past the end"),
    (lambda r: r[1]["units"].__setitem__(0, {"kind": "gap", "width": 1800}), "covers the door 'utility-dr'"),
    (lambda r: r[1]["units"].append({"kind": "base", "width": 600, "depth": 2300}), "only 620 mm between"),
])
def test_problems_are_reported(tmp_path, edit, expected):
    assert any(expected in p for p in problems(tmp_path, edit))


def test_schedule_counts_units_and_worktop():
    data, _, runs, _ = spike.load_kitchen(EXAMPLE)
    text = spike.schedule(data["title"], runs, [])
    assert "Worktop: 4.90 m" in text
    assert "| oven | 600 | 1 |" in text
