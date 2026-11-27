import copy
from pathlib import Path

import pytest

from reno.plan import load_plan

EXAMPLE = Path(__file__).resolve().parents[1] / "projects" / "example"


@pytest.fixture
def example_plan() -> dict:
    return copy.deepcopy(load_plan(EXAMPLE / "plan.yaml"))
