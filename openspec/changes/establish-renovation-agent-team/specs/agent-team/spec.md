## ADDED Requirements

### Requirement: Four role subagents
The repository SHALL define four Claude Code subagents in `.claude/agents/`: `project-manager`, `architect`, `renovation-specialist` and `interior-designer`. Each definition MUST state the role's purpose, the deliverables it owns, the skills it uses and the tools it is allowed.

#### Scenario: Agents discoverable
- **WHEN** a user lists `.claude/agents/`
- **THEN** exactly the four role files are present, each with valid frontmatter (`name`, `description`, `tools`)

### Requirement: Project manager orchestrates the pipeline
The `project-manager` agent SHALL run the pipeline stages in order (intake → digitise → survey → space plan → concept → estimate → phasing → package), delegate each stage to the owning role, and record stage status in `projects/<name>/status.yaml`.

#### Scenario: Stage delegation
- **WHEN** intake is complete and `plan.yaml` does not yet exist
- **THEN** the project manager delegates digitisation to the `architect` and marks the stage `in-progress`

#### Scenario: Blocked stage
- **WHEN** a stage's required inputs are missing
- **THEN** the project manager marks it `blocked`, names the missing input, and asks the user rather than guessing

### Requirement: Single owner per deliverable
Every deliverable file in a project workspace SHALL have exactly one owning role. Non-owning roles MAY comment via the decision log but MUST NOT overwrite another role's deliverable.

#### Scenario: Cross-role feedback
- **WHEN** the interior designer disagrees with a layout from the architect
- **THEN** it appends an entry to `decisions.md` and the architect revises the layout

### Requirement: Professional boundaries
All agents SHALL label output as design guidance, not professional certification. Any work touching load-bearing structure, gas, electrical, plumbing stacks, asbestos or other hazardous materials, fire safety, or building permits MUST be listed under "Requires qualified professional" in the relevant deliverable.

#### Scenario: Wall removal proposed
- **WHEN** a layout option removes or opens a wall whose load-bearing status is unknown
- **THEN** the option is flagged "structural engineer required" and the cost estimate includes an engineering allowance

### Requirement: Irreversible decisions are checkpointed
Decisions that are expensive to reverse (structural changes, relocating wet rooms, selecting the layout option) SHALL be recorded in `decisions.md` with options considered, rationale and user approval before downstream stages proceed.

#### Scenario: Layout selection
- **WHEN** the architect presents layout options
- **THEN** no concept or estimate work starts until the user's choice is recorded in `decisions.md`
