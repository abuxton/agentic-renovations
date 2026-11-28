import copy
import xml.etree.ElementTree as ET

import yaml

from reno.present import bars_svg, build_presentation, range_svg, timeline_svg, waterfall_svg
from reno.render import plan_changes, render_svg


def _option(example_plan):
    opt = copy.deepcopy(example_plan)
    lvl = opt["levels"][0]
    lvl["walls"] = [w for w in lvl["walls"] if w["id"] != "kitchen-side"]  # remove a wall
    lvl["openings"] = [o for o in lvl["openings"] if o["wall"] != "kitchen-side"]
    lvl["walls"].append({"id": "new-wall", "start": [3, 4.5], "end": [3, 9], "thickness": 0.1,
                         "type": "internal", "load_bearing": "no"})
    return opt


def test_plan_changes_by_geometry(example_plan):
    ch = plan_changes(_option(example_plan), example_plan)["ground"]
    assert ch["walls_added"] == ["new-wall"]
    assert ch["walls_removed"] == ["kitchen-side"]
    assert ch["openings_removed"] == ["utility-dr"]


def test_diff_render_marks_changes(example_plan):
    svg = render_svg(_option(example_plan), example_plan)
    ET.fromstring(svg)
    assert "REMOVED wall kitchen-side" in svg and "#0ca30c" in svg


def test_charts_are_valid_svg():
    phases = [{"id": "0", "name": "Prep", "start": "2026-12-07", "end": "2027-03-15"},
              {"id": "B", "name": "Later", "start": "2028-07-03", "end": "2029-01-01", "funded": False}]
    for svg in (timeline_svg(phases),
                range_svg([{"label": "A", "cost": {"low": 1, "expected": 2, "high": 3}, "budget": True}],
                          {"low": 1, "high": 2}),
                bars_svg([{"label": f"t{i}", "amount": i + 1} for i in range(14)]),
                waterfall_svg([{"label": "Works", "amount": 100}, {"label": "VAT", "amount": 20}])):
        ET.fromstring(svg)
    assert "Other" in bars_svg([{"label": f"t{i}", "amount": i + 1} for i in range(14)])


def test_build_presentation_pages(example_plan, tmp_path):
    (tmp_path / "plan.yaml").write_text(yaml.safe_dump(example_plan))
    (tmp_path / "opt.yaml").write_text(yaml.safe_dump(_option(example_plan)))
    data = {
        "title": "Test", "budget": {"low": 100, "high": 200},
        "budget_check": {"label": "Now", "cost": {"low": 90, "expected": 150, "high": 300}},
        "options": [{"id": "1", "title": "Open", "plan": "opt.yaml", "status": "selected"}],
        "phases": [{"id": "A", "name": "Build", "start": "2027-01-01", "end": "2027-03-01", "plan": "opt.yaml",
                    "option": "1", "cost": {"low": 90, "expected": 150, "high": 300},
                    "buildup": [{"label": "Works", "amount": 100}, {"label": "VAT", "amount": 50}],
                    "breakdown": [{"label": "Kitchen", "amount": 60}]}],
    }
    pages = build_presentation(tmp_path, data)
    assert set(pages) == {"index.html", "option-1.html", "phase-A.html"}
    assert "phase-A.html" in pages["index.html"] and "Selected" in pages["index.html"]
    assert "Changes made in this phase" in pages["phase-A.html"]


def test_costed_options_compare_and_running_total(example_plan, tmp_path):
    (tmp_path / "plan.yaml").write_text(yaml.safe_dump(example_plan))
    (tmp_path / "opt.yaml").write_text(yaml.safe_dump(_option(example_plan)))
    cost = {"low": 90, "expected": 150, "high": 300}
    data = {
        "title": "Test", "budget": {"low": 100, "high": 200}, "options_heading": "Rear room",
        "options": [{"id": "7a", "title": "Glass", "plan": "opt.yaml", "cost": cost,
                     "facts": [{"label": "Weeks on site", "value": "1-2"}]},
                    {"id": "7b", "title": "Orangery", "plan": "opt.yaml", "cost": {**cost, "expected": 200},
                     "facts": [{"label": "Approvals", "value": "Building regs"}]}],
        "phases": [{"id": "7", "name": "Rear room", "plan": "opt.yaml", "variants": ["7a", "7b"], "cost": cost}],
        "running_total": [{"label": "After 0", "cost": cost}],
        "savings": {"intro": "Ways to save", "items": [{"option": "Smaller drive", "saving": 7300, "cost_to_brief": "Narrower"}]},
    }
    pages = build_presentation(tmp_path, data)
    idx = pages["index.html"]
    assert "Rear room" in idx and "Running total against budget" in idx and "Smaller drive" in idx
    assert "Weeks on site" in idx and "Approvals" in idx and "option-7b.html" in idx
    assert "Ways to build it" in pages["phase-7.html"] and "Weeks on site" in pages["option-7a.html"]
    for page in pages.values():
        assert page.count("<table>") == page.count("</table>")
