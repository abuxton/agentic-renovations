## ADDED Requirements

### Requirement: Bathroom layout from the plan
`reno bathroom` SHALL read fittings from `design/bathroom.yaml` and take the room's shape, doors and windows from the plan.

#### Scenario: Room size is preserved
- **WHEN** a bathroom is exported
- **THEN** the room's floor area and perimeter in the exported file equal those from `reno areas`

#### Scenario: A fitting does not fit
- **WHEN** a fitting runs past the end of its wall, crosses a doorway or overlaps another fitting
- **THEN** the command names the fitting and the distance

### Requirement: Optional external planner
`reno` SHALL fetch Floorcery only when the user asks to view a bathroom, at a pinned commit, outside this repository.

#### Scenario: Planner not installed
- **WHEN** the user checks or exports a bathroom without Floorcery
- **THEN** the command succeeds and makes no network requests

#### Scenario: Dry run
- **WHEN** the user asks to view a bathroom with `--dry-run`
- **THEN** the command says what it would fetch and start, and changes nothing
