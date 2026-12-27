"""Sourced costs: rates from published prices, totals, overrides, and the text and HTML breakdowns."""
import copy
import shutil
from datetime import date
from html.parser import HTMLParser

import pytest
import yaml

from conftest import EXAMPLE
from reno import costs as c
from reno.cli import main
from reno.costs_report import breakdown_text, build_cost_pages
from reno.present import build_presentation

SRC = {"name": "Guide", "url": "https://example.com/tiles", "accessed": date(2026, 12, 1), "vat": "inclusive",
       "prices": {"low": 60, "medium": 90, "high": 120}}
BASE = {
    "options": [{"id": "small", "title": "Small", "pages": [{"option": "1"}]},
                {"id": "big", "title": "Big", "pages": [{"phase": "2", "minus": "small"}]}],
    "prelims_pct": 10, "contingency_pct": 20, "vat_pct": 20,
    "works": [{"id": "tile", "trade": "Floors", "item": "Tile floor", "qty": 10, "unit": "m2", "covers": "tiles and fitting",
               "sources": [SRC]},
              {"id": "steel", "trade": "Structure", "item": "Steel", "options": ["big"], "rate": {"low": 1000, "medium": 2000, "high": 3000},
               "sources": [{"name": "Assumption"}]}],
    "fees": [{"id": "engineer", "item": "Engineer", "rate": 500, "sources": [{"url": "https://example.com/eng"}]},
             {"id": "planning", "item": "Planning fee", "rate": 575, "markups": False,
              "sources": [{"url": "https://example.com/fee", "vat": "none"}]}],
}


def project(tmp_path, data=None, **overrides):
    (tmp_path / "estimate").mkdir(exist_ok=True)
    (tmp_path / "status.yaml").write_text("project: t\n")
    (tmp_path / c.COSTS_FILE).write_text(yaml.safe_dump(data or BASE))
    if overrides:
        c.write_overrides(tmp_path, overrides)
    return tmp_path


def edited(**line):
    data = copy.deepcopy(BASE)
    data["works"][0] = {**data["works"][0], **line}
    return data


# ---- rates from sources

def test_inclusive_price_has_vat_taken_off(tmp_path):
    line = c.load_costs(project(tmp_path)).line("tile")
    assert line.sourced == pytest.approx({"low": 50, "expected": 75, "high": 100})
    assert "take VAT off" in line.sources[0].working


def test_unstated_vat_widens_the_range(tmp_path):
    line = c.load_costs(project(tmp_path, edited(sources=[{**SRC, "vat": "unstated"}]))).line("tile")
    assert line.sourced == pytest.approx({"low": 50, "expected": 82.5, "high": 120})


def test_each_figure_can_have_its_own_source(tmp_path):
    sources = [{"name": "A", "url": "https://a.example", "vat": "exclusive", "prices": {"low": 10}},
               {"name": "B", "url": "https://b.example", "vat": "exclusive", "prices": {"medium": 20, "high": 30}},
               {"name": "Second opinion", "url": "https://c.example", "figure": "£25"}]
    line = c.load_costs(project(tmp_path, edited(sources=sources))).line("tile")
    assert [[s.name for s in line.sources_for(k)] for k in c.LEVELS] == [["A"], ["B"], ["B"]]
    assert line.sources[2].levels == ()


def test_midpoint_is_marked_as_calculated(tmp_path):
    data = edited(medium="midpoint", sources=[{**SRC, "vat": "exclusive", "prices": {"low": 10, "high": 30}}])
    line = c.load_costs(project(tmp_path, data)).line("tile")
    assert line.sourced["expected"] == 20
    assert [line.backing(k) for k in c.LEVELS] == ["linked", "calculated", "linked"]


def test_rate_card_line_brings_its_source_and_working(tmp_path):
    card = {"name": "card", "rates": {"tile": {
        "national": {"low": 100, "expected": 200, "high": 300}, "se_factor": 1.1, "low": 91.67, "expected": 201.67, "high": 330,
        "vat_conversion": {"low": 0.8333, "expected": 0.9167, "high": 1.0}, "vat_basis": "unstated",
        "source": "https://example.com/card", "accessed": "2026-11-27"}}}
    data = edited(card="tile", factor={"low": 1, "medium": 1, "high": 2}, factor_why="small job") | {"rate_card": "estimate/card.yaml"}
    del data["works"][0]["sources"]
    folder = project(tmp_path, data)
    (folder / "estimate" / "card.yaml").write_text(yaml.safe_dump(card))
    line = c.load_costs(folder).line("tile")
    assert line.sourced["high"] == 660
    assert line.sources[0].url == "https://example.com/card"
    assert "1.1 region" in line.sources[0].working and "small job" in line.sources[0].working


@pytest.mark.parametrize("line, message", [
    ({"sources": [{**SRC, "prices": {"low": 60, "high": 120}}]}, "no price for medium"),
    ({"sources": [SRC, SRC]}, "already has a source"),
    ({"sources": [{**SRC, "prices": {"low": 90, "medium": 60, "high": 120}}]}, "go up in order"),
    ({"sources": [{**SRC, "url": "javascript:alert(1)"}]}, "must start with http"),
    ({"sources": [{**SRC, "vat": "dunno"}]}, "vat must be one of"),
    ({"sources": [{**SRC, "factor": 1.1}]}, "factor_why"),
    ({"qty": -1}, "0 or more"),
    ({"options": ["nope"]}, "unknown option"),
    ({"id": "engineer"}, "used twice"),
])
def test_bad_lines_are_explained(tmp_path, line, message):
    with pytest.raises(c.CostError, match=message):
        c.load_costs(project(tmp_path, edited(**line)))


# ---- totals

def test_totals_add_up_through_every_step(tmp_path):
    costs = c.load_costs(project(tmp_path))
    t = {k: v["expected"] for k, v in c.totals(costs, "small").items()}
    assert t == pytest.approx({"works": 750, "prelims": 75, "fees": 500, "contingency": 265, "vat": 318,
                               "statutory": 575, "total": 2483})
    assert c.totals(costs, "big")["works"]["expected"] == pytest.approx(2750)
    assert sum(c.coverage(costs, "big").values()) == pytest.approx(1)


# ---- overrides

@pytest.mark.parametrize("vat, rate", [("inclusive", 50), ("exclusive", 60), ("none", 50)])
def test_override_replaces_rate_and_keeps_the_sourced_one(tmp_path, vat, rate):
    line = c.load_costs(project(tmp_path, tile={"vendor": "V", "price": 60, "vat": vat})).line("tile")
    assert line.rate == pytest.approx(dict.fromkeys(c.LEVELS, rate))
    assert line.sourced["expected"] == pytest.approx(75)
    assert line.backing("low") == "vendor"


def test_vat_free_vendor_costs_what_they_charge(tmp_path):
    data = {**BASE, "prelims_pct": 0, "contingency_pct": 0, "fees": []}
    costs = c.load_costs(project(tmp_path, data, tile={"vendor": "V", "price": 60, "vat": "none"}))
    assert c.totals(costs, "small")["total"]["expected"] == pytest.approx(600)


def test_override_on_a_line_without_vat_is_the_price_paid(tmp_path):
    costs = c.load_costs(project(tmp_path, planning={"vendor": "V", "price": 600, "vat": "inclusive"}))
    assert c.totals(costs, "small")["statutory"]["expected"] == 600


def test_override_for_a_missing_line_is_reported(tmp_path):
    assert c.load_costs(project(tmp_path, gone={"vendor": "V", "price": 1, "vat": "none"})).unused_overrides == ["gone"]


def run_override(folder, *args):
    return main(["override", str(folder), *args])


def test_override_command_round_trip(tmp_path, capsys):
    folder = project(tmp_path)
    before = (folder / c.COSTS_FILE).read_text()
    args = ["tile", "--vendor", "Cheap Tiles", "--price", "24", "--vat", "inclusive", "--url", "https://cheap.example"]
    assert run_override(folder, *args, "--dry-run") == 0
    assert not (folder / c.OVERRIDES_FILE).exists()
    assert run_override(folder, *args) == 0
    assert "tiles and fitting" in capsys.readouterr().err  # warns that the line also covers fitting
    assert c.load_costs(folder).line("tile").rate["high"] == pytest.approx(20)
    assert run_override(folder, *args) == 2  # needs --replace
    assert run_override(folder, *args, "--extra", "36", "--extra-note", "fitting", "--replace") == 0
    assert c.load_costs(folder).line("tile").rate["high"] == pytest.approx(50)
    assert run_override(folder, "tile", "--remove") == 0
    assert c.load_costs(folder).line("tile").override is None
    assert (folder / c.COSTS_FILE).read_text() == before


def test_override_by_total_with_a_range(tmp_path):
    folder = project(tmp_path)
    assert run_override(folder, "tile", "--vendor", "V", "--total", "500", "--high", "800", "--vat", "exclusive") == 0
    assert c.load_costs(folder).line("tile").rate == pytest.approx({"low": 50, "expected": 50, "high": 80})


@pytest.mark.parametrize("args", [
    ["nope", "--vendor", "V", "--price", "1", "--vat", "none"],
    ["tile", "--price", "1", "--vat", "none"],
    ["tile", "--vendor", "V", "--price", "1"],
    ["tile", "--vendor", "V", "--price", "1", "--total", "2", "--vat", "none"],
    ["tile", "--vendor", "V", "--price", "10", "--low", "20", "--vat", "none"],
    ["tile", "--vendor", "V", "--price", "10", "--vat", "none", "--url", "ftp://x"],
])
def test_bad_overrides_save_nothing(tmp_path, args):
    folder = project(tmp_path)
    assert run_override(folder, *args) == 2
    assert not (folder / c.OVERRIDES_FILE).exists()


# ---- output

class Balanced(HTMLParser):
    VOID = {"meta", "br", "circle", "rect", "line", "path"}

    def __init__(self, html):
        super().__init__()
        self.stack = []
        self.feed(html)
        assert self.stack == []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag not in self.VOID:
            assert self.stack.pop() == tag


def test_pages_show_links_overrides_and_escape_text(tmp_path):
    data = edited(item="<script>x</script>")
    costs = c.load_costs(project(tmp_path, data, tile={"vendor": "Cheap & Co", "price": 24, "vat": "inclusive", "url": "https://cheap.example/?a=1&b=2"}))
    pages = build_cost_pages(costs, date(2028, 1, 1))
    assert set(pages) == {"costs.html", "costs-small.html", "costs-big.html"}
    for html in pages.values():
        Balanced(html)
        assert "<script>" not in html
    page = pages["costs-big.html"]
    assert "Cheap &amp; Co" in page and "https://cheap.example/?a=1&amp;b=2" in page
    assert "https://example.com/tiles" in page and "over a year old" in page and "assumption" in page
    assert "Cheap &amp; Co" in pages["costs.html"]


def test_text_breakdown_names_sources_for_each_figure(tmp_path):
    text = breakdown_text(c.load_costs(project(tmp_path)), "big")
    assert "low/medium/high: Guide" in text and "https://example.com/tiles" in text and "£3," in text


def test_presentation_uses_live_costs(example_plan, tmp_path):
    folder = project(tmp_path, tile={"vendor": "V", "price": 24, "vat": "inclusive"})
    (folder / "plan.yaml").write_text(yaml.safe_dump(example_plan))
    typed = {"low": 1, "expected": 2, "high": 3}
    data = {"title": "T", "kpis": [{"estimate": "small", "label": "live"}, {"value": "£9k", "label": "typed"}],
            "options": [{"id": "1", "title": "O", "plan": "plan.yaml", "cost": typed}],
            "phases": [{"id": "2", "name": "P", "cost": typed}]}
    costs = c.load_costs(folder)
    applied = c.apply_to_presentation(data, costs)
    small, big = (c.totals(costs, o)["total"]["expected"] for o in ("small", "big"))
    assert applied["options"][0]["cost"]["expected"] == pytest.approx(small)
    assert applied["phases"][0]["cost"]["expected"] == pytest.approx(big - small)
    assert sum(s["amount"] for s in applied["phases"][0]["buildup"]) == pytest.approx(big - small)
    assert data["options"][0]["cost"] == typed  # input left alone
    pages = build_presentation(folder, data, costs)
    assert "costs-small.html" in pages["option-1.html"]
    assert f"£{small:,.0f}" in pages["index.html"] and "headline figures" in pages["index.html"]


def test_example_project_is_fully_sourced(tmp_path):
    costs = c.load_costs(EXAMPLE)
    for line in costs.lines:
        assert all(line.backing(k) in ("linked", "calculated") for k in c.LEVELS), line.id
    folder = tmp_path / "example"
    shutil.copytree(EXAMPLE, folder)
    assert main(["costs", str(folder), "--html"]) == 0
    assert (folder / "presentation" / "costs-kitchen-hall.html").exists()


def test_costs_command_explains_problems(tmp_path, capsys):
    folder = project(tmp_path)
    assert main(["costs", str(folder), "--option", "nope"]) == 2
    assert main(["costs", str(folder), "--line", "nope"]) == 2
    assert main(["costs", str(folder), "--line", "steel"]) == 0
    assert "Assumption" in capsys.readouterr().out
    (folder / c.COSTS_FILE).unlink()
    assert main(["costs", str(folder)]) == 1
    assert "docs/costs.md" in capsys.readouterr().err


def test_a_phase_priced_on_top_of_another_says_so(tmp_path):
    costs = c.load_costs(project(tmp_path))
    out = c.apply_to_presentation({"options": [{"id": "1"}], "phases": [{"id": "2"}]}, costs)
    assert out["phases"][0]["breakdown_note"].startswith("Extra cost on top of Small.")
    assert "Extra cost" not in out["options"][0]["breakdown_note"]
