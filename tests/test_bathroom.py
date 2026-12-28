"""Bathroom layouts and the file written for the optional planner. Nothing here uses the network."""
import json
import shutil
import subprocess
from types import SimpleNamespace

import pytest
import yaml

from conftest import EXAMPLE
from reno import bathroom, external, floorcery
from reno.cli import main
from reno.plan import load_plan, polygon_area, room_metrics
from reno.walls import LayoutError


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "example"
    shutil.copytree(EXAMPLE, folder)
    return folder


def load(project, change=lambda data: None):
    path = project / "design/bathroom.yaml"
    data = yaml.safe_load(path.read_text())
    change(data)
    path.write_text(yaml.safe_dump(data))
    return bathroom.load_layout(path)


def test_example_fits_its_room(project):
    assert bathroom.check(load(project)) == []


@pytest.mark.parametrize("change, expected", [
    (lambda r: r[0]["fittings"][0].update(width=1200), "100 mm past the end"),
    (lambda r: r[0]["fittings"][0].update(width=100), "centre is 300 mm from the side wall"),
    (lambda r: r[1].update(fittings=[{"kind": "gap", "width": 850}, {"kind": "basin", "depth": 800}]), "WC and Basin overlap"),
    (lambda r: r.append({"id": "door-wall", "wall": "spine", "fittings": [{"kind": "radiator", "width": 1500}]}),
     "covers the door 'hall-wc-dr'"),
])
def test_problems_are_reported(project, change, expected):
    assert any(expected in p for p in bathroom.check(load(project, lambda d: change(d["runs"]))))


@pytest.mark.parametrize("change, expected", [
    (lambda d: d.pop("room"), "missing room"),
    (lambda d: d.update(room="nope"), "no such room"),
    (lambda d: d.update(plan="nope.yaml"), "no plan at"),
    (lambda d: d["runs"][0].update(wall="ext-front"), "not a side of room"),
    (lambda d: d["runs"][0]["fittings"][0].update(kind="jacuzzi"), "kind should be"),
    (lambda d: d["runs"][0]["fittings"][0].pop("width"), "a gap needs a width"),
    (lambda d: d["runs"][0]["fittings"][1].update(screen="left"), "on a bath or tray"),
])
def test_mistakes_say_what_is_wrong(project, change, expected):
    with pytest.raises(LayoutError, match=expected):
        load(project, change)


def test_exported_room_keeps_its_size(project):
    drawn = bathroom.to_floorcery(load(project))["architecture"]
    wc = next(r for r in room_metrics(load_plan(project / "plan.yaml")) if r.name == "WC")
    assert polygon_area(drawn["rooms"][0]["poly"]) / 1e6 == pytest.approx(wc.area)


def test_exported_walls_join_at_their_centre_lines_and_have_an_outline(project):
    """Without the joins the planner gets the room size wrong; without the outline it draws no walls in 3D."""
    drawn = bathroom.to_floorcery(load(project))["architecture"]
    ends = [(w[e]["x"], w[e]["y"]) for w in drawn["wallSegments"] for e in ("start", "end")]
    assert all(ends.count(p) == 2 for p in ends)
    assert len(drawn["walls"]) == 4
    for (x1, y1, x2, y2, _), wall in zip(drawn["walls"], drawn["wallSegments"]):
        assert min(x2 - x1, y2 - y1) == wall["thickness"]


def test_exported_fittings_back_onto_their_walls(project):
    drawn = bathroom.to_floorcery(load(project))
    items = {i["id"]: i for i in drawn["furniture"]}
    left, top = drawn["architecture"]["rooms"][0]["poly"][0]
    wc, basin, door = items["back-wall-2"], items["basin-wall-2"], items["hall-wc-dr"]
    # Facing the back wall from inside, left is the kitchen side.
    assert (wc["cx"] - left, wc["cy"] - top, wc["rot"]) == (600, 1150, 180)
    assert (basin["cx"] - left, basin["cy"] - top, basin["rot"]) == (1340, 375, 90)
    assert door["cx"] - left == 550 and door["wallId"] in {w["id"] for w in drawn["architecture"]["wallSegments"]}


def test_bath_screen_sits_on_the_open_edge(project):
    layout = load(project, lambda d: d["runs"][0].update(fittings=[{"kind": "bath", "width": 1200, "screen": "left"}]))
    items = {i["id"]: i for i in bathroom.to_floorcery(layout)["furniture"]}
    assert (items["back-wall-1-screen"]["w"], items["back-wall-1-screen"]["d"]) == (1000, 25)
    assert items["back-wall-1-screen"]["cy"] < items["back-wall-1"]["cy"]


# ---- command

@pytest.fixture
def no_planner(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))

    def refuse(*args, **kwargs):
        raise AssertionError("nothing should be run or downloaded")
    monkeypatch.setattr(subprocess, "run", refuse)


def test_checking_and_saving_need_no_planner(project, no_planner):
    out = project / "design/bathroom-floorcery.json"
    assert main(["bathroom", str(project)]) == 0 and not out.exists()
    assert main(["bathroom", str(project), "--save"]) == 0
    assert json.loads(out.read_text())["rooms"]["wc"]["name"] == "WC"


def test_dry_run_changes_nothing(project, no_planner, capsys):
    assert main(["bathroom", str(project), "--draw", "--dry-run"]) == 0
    assert "Would download" in capsys.readouterr().out
    assert not (project / "design/bathroom-floorcery.json").exists()


def test_missing_layout_is_explained(project, capsys):
    (project / "design/bathroom.yaml").unlink()
    assert main(["bathroom", str(project)]) == 1
    assert "docs/bathrooms.md" in capsys.readouterr().err


@pytest.mark.parametrize("version, ok", [("v22.18.0\n", True), ("v24.1.0\n", True), ("v22.17.9\n", False), ("", False)])
def test_old_node_is_refused(monkeypatch, version, ok):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=version))
    monkeypatch.setattr(shutil, "which", lambda name: f"/bin/{name}")
    if ok:
        floorcery.check_node()
    else:
        with pytest.raises(external.ExternalToolError, match="22.18"):
            floorcery.check_node()


def test_failed_install_leaves_nothing_behind(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    source = floorcery.TOOL.folder
    source.mkdir(parents=True)
    monkeypatch.setattr(floorcery, "fetch", lambda tool: source)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1, stderr="no network"))
    with pytest.raises(external.ExternalToolError, match="no network"):
        floorcery.install()
    assert not floorcery.app_folder().exists()
