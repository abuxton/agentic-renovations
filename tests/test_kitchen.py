"""Kitchen layouts, their quantities in cost lines, and the optional 3D drawing. Nothing here uses the network."""
import shutil
import subprocess

import pytest
import yaml

from conftest import EXAMPLE
from reno import costs, external, kitchen, kitchenbuilder, walls
from reno.cli import main

LAYOUT = EXAMPLE / "design/kitchen.yaml"
RUNS = kitchen.load_layout(LAYOUT).runs


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "example"
    shutil.copytree(EXAMPLE, folder)
    return folder


def edit(path, change):
    data = yaml.safe_load(path.read_text())
    change(data)
    path.write_text(yaml.safe_dump(data))


def problems(project, change):
    path = project / "design/kitchen.yaml"
    edit(path, lambda data: change(data["runs"]))
    return kitchen.check(kitchen.load_layout(path).runs)


# ---- layout checks

def test_example_fits_its_room():
    assert kitchen.check(RUNS) == []


def test_openings_are_measured_from_the_left_as_you_face_the_wall():
    door = next(h for h in RUNS[1].holes if h.id == "utility-dr")
    assert (door.start, door.end) == pytest.approx((1200, 2000))


@pytest.mark.parametrize("change, expected", [
    (lambda r: r[0]["units"].append({"kind": "base", "width": 300}), "300 mm past the end"),
    (lambda r: r[1]["units"].__setitem__(0, {"kind": "gap", "width": 1800}), "covers the door 'utility-dr'"),
    (lambda r: r[1]["units"].append({"kind": "base", "width": 600, "depth": 2300}), "only 620 mm between"),
])
def test_problems_are_reported(project, change, expected):
    assert any(expected in p for p in problems(project, change))


@pytest.mark.parametrize("change, expected", [
    (lambda d: d.pop("runs"), "missing runs"),
    (lambda d: d["runs"][0].pop("wall"), "run 1 is missing wall"),
    (lambda d: d["runs"][0].update(wall="nope"), "not in the plan"),
    (lambda d: d["runs"][0]["units"][0].update(kind="cupboard"), "needs a width in mm and a kind"),
    (lambda d: d.update(plan="nope.yaml"), "no plan at"),
])
def test_unreadable_layouts_say_why(project, capsys, change, expected):
    edit(project / "design/kitchen.yaml", change)
    assert main(["kitchen", str(project)]) == 1
    assert expected in capsys.readouterr().err


# ---- quantities

def test_quantities():
    counts = kitchen.quantities(RUNS)
    assert counts["drawers-800"] == counts["oven-600"] == counts["fridge-600"] == 1
    assert counts["worktop-m"] == 4.9
    assert counts["units"] == 10  # the freestanding fridge isn't fitted by a kitchen fitter
    assert counts["fronts"] == 14
    assert counts["plinth-lengths"] == 3  # 5.5 m
    assert counts["cutouts"] == 2


def test_cost_lines_follow_the_layout(project):
    before = costs.load_costs(project).line("base-600").qty
    edit(project / "design/kitchen.yaml", lambda d: d["runs"][1]["units"].append({"kind": "base", "width": 600}))
    line = costs.load_costs(project).line("base-600")
    assert line.qty == before + 1
    assert line.qty_from == "base-600 in design/kitchen.yaml"


def test_units_without_a_price_are_pointed_out(project, capsys):
    edit(project / "design/kitchen.yaml", lambda d: d["runs"][1]["units"].append({"kind": "base", "width": 450}))
    assert main(["costs", str(project), "--brief"]) == 0
    assert "not priced: base-450" in capsys.readouterr().err
    assert costs.load_costs(EXAMPLE).unpriced_units == []


@pytest.mark.parametrize("qty, expected", [("kitchen.base-450", None), ("kitchen.worktops", "no quantity called"),
                                           ("kitchen.cupboard-600", "no quantity called"), ("lots", "expected a number")])
def test_quantity_names(project, qty, expected):
    edit(project / "estimate/costs.yaml", lambda d: d["works"][0].update(qty=qty))
    if expected:
        with pytest.raises(costs.CostError, match=expected):
            costs.load_costs(project)
    else:  # a unit the layout no longer has costs nothing
        assert costs.load_costs(project).lines[0].qty == 0


def test_costs_need_the_layout_they_count_from(project):
    (project / "design/kitchen.yaml").unlink()
    with pytest.raises(costs.CostError, match="does not exist"):
        costs.load_costs(project)


# ---- fetching tools, from a repository on disk

@pytest.fixture
def tool(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    repo = tmp_path / "repo"
    (repo / "engine").mkdir(parents=True)
    (repo / "engine/kitchen.py").write_text(FAKE)

    def git(*args):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    git("init", "--quiet")
    git("add", ".")
    git("-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "one")
    return external.Tool("KitchenBuilder", repo.as_uri(), git("rev-parse", "HEAD"))


FAKE = """
import numpy as np
elements = []
def add(name, etype, pos, size, **kw):
    elements.append(name)
def generate_html(path):
    open(path, 'w').write('camera.position.z > 2.65 new URLSearchParams(location.search) ' + ','.join(elements))
"""


def test_fetch_downloads_once_and_notices_changes(tool):
    folder = external.fetch(tool)
    assert (folder / "engine/kitchen.py").read_text() == FAKE
    assert external.fetch(external.Tool(tool.name, "file:///gone", tool.commit)) == folder
    (folder / "engine/kitchen.py").write_text("changed")
    with pytest.raises(external.ExternalToolError, match="not the version"):
        external.fetch(tool)


def test_failed_download_leaves_nothing_behind(tool):
    broken = external.Tool(tool.name, "file:///gone", tool.commit)
    with pytest.raises(external.ExternalToolError, match="couldn't download"):
        external.fetch(broken)
    assert list(broken.folder.parent.iterdir()) == []


def test_draw_fetches_the_tool_only_when_asked(project, tool, monkeypatch, capsys):
    monkeypatch.setattr(kitchenbuilder, "TOOL", tool)
    page = project / "design/kitchen-3d.html"
    page.unlink(missing_ok=True)
    assert main(["kitchen", str(project)]) == 0
    assert main(["kitchen", str(project), "--draw", "--dry-run"]) == 0
    assert "Would download" in capsys.readouterr().out
    assert not tool.downloaded and not page.exists()
    assert main(["kitchen", str(project), "--draw"]) == 0
    assert "Pan drawers" in page.read_text() and "Worktop" in page.read_text()
    assert "Don't publish it" in capsys.readouterr().out
    assert main(["kitchen", str(project), "--draw"]) == 0  # the first run left the download unchanged


def test_changed_viewer_is_refused(tmp_path):
    page = tmp_path / "page.html"
    page.write_text("something else")
    with pytest.raises(walls.LayoutError, match="has changed"):
        kitchenbuilder.fit_viewer(page, 300, 400)
