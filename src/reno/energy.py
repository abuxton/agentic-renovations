"""Compare yearly heating running costs from heat demand, efficiency and dated energy prices."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from reno.paths import ENERGY_PRICES_PATH


@dataclass(frozen=True)
class RunningCost:
    name: str
    fuel: str
    pence: float
    low: float  # £ a year at the best efficiency
    typical: float
    high: float  # £ a year at the worst efficiency


def load_prices(path: Path = ENERGY_PRICES_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def boiler_efficiency(prices: dict) -> float:
    return next(s for s in prices["systems"] if s["id"] == "gas-boiler")["efficiency"]["typical"]


def running_costs(heat_kwh: float, prices: dict, gas: float | None = None,
                  electricity: float | None = None) -> list[RunningCost]:
    """Yearly fuel cost of `heat_kwh` of useful heat per system. Rates in pence per kWh override the file."""
    override = {"gas": gas, "electricity": electricity}
    rows = []
    for s in prices["systems"]:
        rate = override[s["fuel"]]
        pence = prices[s["fuel"]]["unit_pence"] if rate is None else rate
        cost = {k: heat_kwh / eff * pence / 100 for k, eff in s["efficiency"].items()}
        rows.append(RunningCost(s["name"], s["fuel"], pence, cost["high"], cost["typical"], cost["low"]))
    return rows


def breakeven_efficiency(prices: dict, gas: float | None = None, electricity: float | None = None) -> float:
    """Heat pump efficiency at which it costs the same to run as a typical gas boiler."""
    g = prices["gas"]["unit_pence"] if gas is None else gas
    e = prices["electricity"]["unit_pence"] if electricity is None else electricity
    return e / g * boiler_efficiency(prices)
