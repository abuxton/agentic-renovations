## ADDED Requirements

### Requirement: Layout options
The architect SHALL produce two or three layout options in `design/layouts.md`, each as a `plan-option-<n>.yaml` derived from `plan.yaml`, with a rendered SVG, a summary of changes, pros and cons against the brief, and structural flags.

#### Scenario: Options compared
- **WHEN** layout options are ready
- **THEN** each is rendered and compared in a table against the brief's goals

### Requirement: Interior concept
The interior designer SHALL produce `design/concept.md` with the style direction, a colour palette (named colours with hex values and their roles), a materials palette, lighting strategy (ambient, task, accent) and per-room design notes, referencing the brief's style preferences.

#### Scenario: Palette informed by retained elements
- **WHEN** the survey retains existing oak flooring
- **THEN** the palette is chosen to work with it and the concept states so

### Requirement: Finish and FF&E schedule
The interior designer SHALL produce `design/schedule.yaml` listing finishes, fixtures, furniture and equipment per room with item, specification, quantity (derived from plan areas where possible), and a budget band (low/mid/high). Product links are optional and MUST be marked as unverified examples.

#### Scenario: Quantities from plan
- **WHEN** a room's floor finish is scheduled
- **THEN** its quantity uses the room's computed area plus a stated wastage allowance

### Requirement: Cost estimate
The renovation specialist SHALL produce `estimate/estimate.md` and `estimate/estimate.yaml` with line items grouped by trade, quantities, unit rates from a user-supplied or default rate card (with the rate card's region and date shown), contingency, professional fees allowance and VAT/tax setting, and a low/expected/high total. Estimates MUST be labelled as indicative.

#### Scenario: Over budget
- **WHEN** the expected total exceeds the brief's budget
- **THEN** the estimate lists value-engineering options with their savings

### Requirement: Phasing plan
The renovation specialist SHALL produce `estimate/phasing.md` ordering work by trade dependency (strip-out, structural, first-fix services, plastering, second-fix, finishes, furnishing), with durations, the rooms affected, and whether the home is habitable in each phase, including a Mermaid Gantt chart.

#### Scenario: Living in during works
- **WHEN** the brief says the occupants will live in during works
- **THEN** phasing keeps one bathroom and a kitchen facility usable in every phase or explicitly flags the gap

### Requirement: Assembled client package
The project manager SHALL assemble `package/README.md` linking the brief, plan, survey summary, selected layout, concept, schedule, estimate, phasing, decisions and the professional-referrals list, with a one-page executive summary.

#### Scenario: Package complete
- **WHEN** all stages are done
- **THEN** `package/README.md` exists, every link in it resolves, and `status.yaml` marks the project `package-ready`
