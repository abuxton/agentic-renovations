"""Heating cost comparison and dated-fact checks."""
import re
from datetime import date, timedelta

import pytest

from reno.cli import main
from reno.energy import breakeven_efficiency, load_prices, running_costs
from reno.facts import check_facts, load_facts
from reno.paths import REPO_ROOT

PRICES = {
    "gas": {"unit_pence": 10}, "electricity": {"unit_pence": 30},
    "systems": [
        {"id": "gas-boiler", "name": "boiler", "fuel": "gas", "efficiency": {"low": 0.5, "typical": 0.8, "high": 1.0}},
        {"id": "heat-pump", "name": "pump", "fuel": "electricity", "efficiency": {"low": 2, "typical": 3, "high": 4}},
    ],
}


def test_running_costs():
    boiler, pump = running_costs(8000, PRICES)
    assert (boiler.low, boiler.typical, boiler.high) == (800, 1000, 1600)
    assert (pump.low, pump.typical, pump.high) == (600, 800, 1200)
    assert running_costs(8000, PRICES, electricity=15)[1].typical == 400


def test_breakeven_gives_equal_cost():
    cop = breakeven_efficiency(PRICES)
    assert 8000 / cop * 0.30 == pytest.approx(running_costs(8000, PRICES)[0].typical)


def test_price_file_is_complete():
    prices = load_prices()
    assert prices["valid_from"] < prices["valid_to"]
    for s in prices["systems"]:
        e = s["efficiency"]
        assert e["low"] <= e["typical"] <= e["high"] and s["basis"]


def test_running_costs_cli_converts_gas_and_warns_outside_period(capsys):
    assert main(["running-costs", "--gas-used", "10000", "--today", "2027-02-01"]) == 0
    out = capsys.readouterr()
    assert "Heat needed: 8,500 kWh" in out.out and not out.err
    main(["running-costs", "--heat", "8500", "--today", "2027-04-01"])
    assert "have ended" in capsys.readouterr().err
    main(["running-costs", "--heat", "8500", "--today", "2026-12-31"])
    assert "start on 2027-01-01" in capsys.readouterr().err


@pytest.mark.parametrize("bad", ["0", "-5", "nan", "inf"])
def test_running_costs_rejects_bad_demand(bad):
    with pytest.raises(SystemExit):
        main(["running-costs", "--heat", bad])


def test_fact_states_and_order():
    today = date(2027, 1, 1)
    fact = lambda id_, **kw: {"id": id_, "checked": today, **kw}
    data = {"review_after_days": 30, "facts": [
        fact("ok"), fact("last-day", expires=today), fact("gone", expires=today - timedelta(1)),
        fact("old", checked=today - timedelta(31)), fact("later", expires=today + timedelta(11))]}
    got = [(r.fact["id"], r.state) for r in check_facts(data, today, within=10)]
    assert got == [("gone", "expired"), ("last-day", "expiring"), ("old", "stale"), ("later", "ok"), ("ok", "ok")]


def test_sources_cli_strict(capsys):
    checked = max(f["checked"] for f in load_facts()["facts"]).isoformat()
    assert main(["sources", "--strict", "--today", checked]) == 0
    assert main(["sources", "--strict", "--today", "2040-01-01"]) == 1
    assert "expired" in capsys.readouterr().out


def test_facts_match_the_guides():
    known = (REPO_ROOT / "docs" / "guides" / "sources.md").read_text(encoding="utf-8")
    for f in load_facts()["facts"]:
        assert re.match(r"https://", f["source"])
        for path in f["used_in"]:
            assert (REPO_ROOT / path).exists(), f"{f['id']}: {path}"
        if f.get("expires"):
            last, after = f["expires"], f["expires"] + timedelta(1)
            assert any(f"{d.day} {d:%B %Y}" in known for d in (last, after)), f"{f['id']} not in Known dates"
    prices = load_prices()
    cap = next(f for f in load_facts()["facts"] if f["id"] == "energy-price-cap")
    assert (cap["expires"], cap["source"]) == (prices["valid_to"], prices["source"])
