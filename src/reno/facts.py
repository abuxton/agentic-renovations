"""Flag guide facts that have expired, expire soon, or haven't been checked for a while."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from reno.paths import DATED_FACTS_PATH

STATES = ("expired", "expiring", "stale", "ok")


@dataclass(frozen=True)
class FactStatus:
    state: str
    detail: str
    fact: dict


def load_facts(path: Path = DATED_FACTS_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def check_facts(data: dict, today: date, within: int = 90) -> list[FactStatus]:
    """Status of every fact, most urgent first."""
    results = []
    for f in data["facts"]:
        expires = f.get("expires")
        age = (today - f["checked"]).days
        if expires and expires < today:
            state, detail = "expired", f"ended {expires}"
        elif expires and (expires - today).days <= within:
            state, detail = "expiring", f"ends {expires}"
        elif age > data["review_after_days"]:
            state, detail = "stale", f"last checked {f['checked']}"
        else:
            state, detail = "ok", f"checked {f['checked']}"
        results.append(FactStatus(state, detail, f))
    return sorted(results, key=lambda r: (STATES.index(r.state), r.fact.get("expires") or date.max))
