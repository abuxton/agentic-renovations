## ADDED Requirements

### Requirement: 3D export from plan.yaml
`reno model <project>` SHALL extrude `plan.yaml` (or a layout option with `--option`) into a 3D model: walls at room ceiling height with door and window openings cut, floors per room, and glazing panels in windows. Levels SHALL be stacked using `elevation` or a default storey height.

#### Scenario: Default export
- **WHEN** `uv run reno model projects/example` runs
- **THEN** `projects/example/plan.gltf` is written as a valid, self-contained glTF 2.0 file

#### Scenario: Door gap
- **WHEN** a wall has a 0.9 m door at offset 0.15 m
- **THEN** the model has no wall geometry in that span below the door head height

### Requirement: Interchange formats
The command SHALL support `--format gltf|obj|all`. OBJ output MUST include an MTL file with the same materials. No third-party libraries are required.

#### Scenario: CAD import
- **WHEN** `--format all` is used
- **THEN** `.gltf`, `.obj` and `.mtl` files are written and the OBJ face indices are all in range

### Requirement: Visual flags in the model
Walls with `load_bearing: unknown` SHALL use a distinct highlight material, and wet rooms SHALL use a distinct floor material, so open structural questions are visible in 3D.

#### Scenario: Unknown wall highlighted
- **WHEN** a wall's load-bearing status is `unknown`
- **THEN** it is exported with the `wall-unknown` material

### Requirement: Isometric preview
`--preview` SHALL write `<plan>-3d.svg`, an isometric cutaway (walls capped at 1.2 m) viewed from the front, so agents and users can check the model without a 3D viewer.

#### Scenario: Agent self-check
- **WHEN** the architect finishes digitising
- **THEN** it generates the preview and inspects it alongside the 2D render before asking the user to confirm
