## ADDED Requirements

### Requirement: Standards are an input
The team SHALL read a household's design rules from `sources/design-docs/` for every project and `inputs/standards/` for one, with the file name giving the room, and `reno` SHALL NOT contain rules of its own.

#### Scenario: Room and house standards
- **WHEN** `house.md` and a room's file disagree
- **THEN** the room's file is followed and the clash is reported to the user

#### Scenario: Shared and project standards
- **WHEN** a project rule has the same ID as a shared one, or clashes with it
- **THEN** the project's rule is followed

#### Scenario: Private by default
- **WHEN** a file is added to `sources/design-docs/`
- **THEN** git ignores it

#### Scenario: No standards
- **WHEN** the folder is empty or missing
- **THEN** every stage works as before

### Requirement: Designs are checked against every rule
The project manager SHALL record a result and evidence for every rule in `design/standards-check.md` after the space-plan and concept stages.

#### Scenario: A "must" is broken
- **WHEN** a design breaks a "must" rule
- **THEN** it is changed, or the user approves the exception in `decisions.md`

#### Scenario: A rule can't be judged yet
- **WHEN** the design doesn't show enough to decide
- **THEN** the rule is listed as "can't tell yet", not left out
