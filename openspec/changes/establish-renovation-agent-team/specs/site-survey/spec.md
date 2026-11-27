## ADDED Requirements

### Requirement: Per-room condition report
The renovation specialist SHALL produce `survey/<room-id>.md` for each room in scope, recording existing finishes (floor, walls, ceiling), fixtures, services visible (sockets, switches, radiators, plumbing), natural light, and condition ratings (good / fair / poor) with photo citations.

#### Scenario: Room surveyed
- **WHEN** a room has at least one mapped photo
- **THEN** its survey file lists each observation with the photo filename it came from

### Requirement: Issues and red flags
The survey SHALL list issues (damp, cracking, rot, out-of-level floors, dated wiring, suspected hazardous materials) with severity and a recommended next step. Suspected hazards MUST be stated as "suspected — confirm by inspection", never as confirmed.

#### Scenario: Possible asbestos
- **WHEN** a photo shows textured ceiling coating in a pre-2000 property
- **THEN** the survey flags "suspected asbestos-containing material — test before disturbing"

### Requirement: Retain / refurbish / replace calls
Each element in scope SHALL be tagged `retain`, `refurbish` or `replace`, with a reason, and the brief's must-keep items MUST be tagged `retain`.

#### Scenario: Must-keep honoured
- **WHEN** the brief lists the original fireplace as must-keep
- **THEN** the survey tags it `retain` and notes any refurbishment needed

### Requirement: Survey summary
The survey SHALL include `survey/summary.md` aggregating issues by severity and listing items needing professional inspection.

#### Scenario: Summary generated
- **WHEN** all room surveys are complete
- **THEN** the summary lists every high-severity issue with its room and photo
