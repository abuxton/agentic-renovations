## ADDED Requirements

### Requirement: Standard workspace layout
Each renovation project SHALL live in `projects/<kebab-name>/` with this structure: `brief.md`, `status.yaml`, `decisions.md`, `changes.md`, `inputs/plans/`, `inputs/photos/`, `inputs/notes/`, `inputs/changes/`, `plan.yaml`, `survey/`, `design/`, `estimate/`, `package/`.

#### Scenario: New project scaffolded
- **WHEN** a user runs `uv run reno new <name>`
- **THEN** the directory tree and template files are created, and re-running the command changes nothing (idempotent)

### Requirement: Structured brief
Intake SHALL produce `brief.md` capturing occupants and needs, goals, rooms in scope, budget range and contingency, timeline, style preferences, must-keep items, constraints (tenure, listed/heritage status, HOA, accessibility) and location (UK nation, local authority and region only, for regulation and cost context; never a street address).

#### Scenario: Incomplete brief
- **WHEN** budget or rooms-in-scope are missing from the brief
- **THEN** intake asks the user for them before the brief is marked complete

### Requirement: Photo naming convention
Photos SHALL be named or mapped to rooms so that every survey finding can cite its source image. A `inputs/photos/index.yaml` MUST map each file to a room id and viewpoint.

#### Scenario: Unmapped photo
- **WHEN** a photo is not in `index.yaml`
- **THEN** the survey lists it as unmapped and the user is asked which room it shows

### Requirement: Client projects stay private
Real client projects (`projects/*/`, both inputs and generated deliverables) SHALL be git-ignored by default, except for the synthetic `projects/example/`. Users opt a project in deliberately (or keep it in a separate private repository). Brief files MUST NOT record full street addresses.

#### Scenario: Accidental staging
- **WHEN** a user runs `git add -A` in a repo with a real project
- **THEN** nothing under `projects/<real>/` is staged
