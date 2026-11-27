## ADDED Requirements

### Requirement: Plan data model
The floor plan SHALL be stored as `plan.yaml` conforming to `schemas/plan.schema.json`. It MUST record units (metric only: `m` or `mm`), scale source, levels, rooms (id, name, type, polygon in plan coordinates, ceiling height), walls (id, start, end, thickness, type, load-bearing status of `yes`/`no`/`unknown`) and openings (door/window, wall id, offset, width, height).

#### Scenario: Valid plan
- **WHEN** `uv run reno validate projects/example` runs
- **THEN** the plan validates against the schema and the command exits 0

#### Scenario: Invalid plan
- **WHEN** an opening references a wall id that does not exist
- **THEN** validation fails with a message naming the opening and the missing wall

### Requirement: Scale calibration
Digitisation SHALL establish scale from at least one known dimension (a printed dimension, a scale bar, or a user measurement) and record the source in `plan.yaml`. If no dimension is available, all measurements MUST be marked `estimated` and the user asked for one tape measurement.

#### Scenario: Unscaled sketch
- **WHEN** the input plan has no dimensions or scale bar
- **THEN** the architect asks the user to measure one wall and records `scale.source: user-measurement`

### Requirement: Derived metrics
The tooling SHALL compute each room's floor area and perimeter and the total floor area from `plan.yaml`.

#### Scenario: Area report
- **WHEN** `uv run reno areas projects/example` runs
- **THEN** it prints each room's area and perimeter in the plan's units and a total

### Requirement: SVG render
The tooling SHALL render `plan.yaml` to an SVG showing rooms with labels and areas, walls with thickness, and openings, so the user can check digitisation against the original.

#### Scenario: Render for review
- **WHEN** `uv run reno render projects/example` runs
- **THEN** `projects/example/plan.svg` is written and opens in a browser

### Requirement: Human verification of digitisation
The architect SHALL present the rendered plan beside the source and list any assumptions; the plan stage MUST NOT be marked done until the user confirms it.

#### Scenario: User corrects a dimension
- **WHEN** the user reports a room is 3.6 m wide, not 3.2 m
- **THEN** `plan.yaml` is updated, re-validated and re-rendered
