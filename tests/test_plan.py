import pytest

from reno.plan import polygon_area, polygon_perimeter, room_metrics, validate_plan


def test_example_plan_is_valid(example_plan):
    assert validate_plan(example_plan) == []


def test_shoelace_area_and_perimeter():
    square = [[0, 0], [2, 0], [2, 3], [0, 3]]
    assert polygon_area(square) == pytest.approx(6.0)
    assert polygon_perimeter(square) == pytest.approx(10.0)


def test_l_shaped_room_area():
    l_shape = [[0, 0], [4, 0], [4, 2], [2, 2], [2, 4], [0, 4]]
    assert polygon_area(l_shape) == pytest.approx(12.0)


def test_example_total_area(example_plan):
    total = sum(r.area for r in room_metrics(example_plan))
    assert total == pytest.approx(45.0)  # 5.0 m × 9.0 m footprint, fully tiled by rooms


def test_missing_wall_reference_is_reported(example_plan):
    example_plan["levels"][0]["openings"][0]["wall"] = "no-such-wall"
    errors = validate_plan(example_plan)
    assert any("front-door" in e and "no-such-wall" in e for e in errors)


def test_opening_past_wall_end_is_reported(example_plan):
    example_plan["levels"][0]["openings"][0]["offset"] = 4.8
    assert any("extends past end" in e for e in validate_plan(example_plan))


def test_duplicate_ids_are_reported(example_plan):
    example_plan["levels"][0]["rooms"][1]["id"] = "hall"
    assert any("duplicate id 'hall'" in e for e in validate_plan(example_plan))


def test_schema_rejects_bad_load_bearing_value(example_plan):
    example_plan["levels"][0]["walls"][0]["load_bearing"] = "maybe"
    assert validate_plan(example_plan)
