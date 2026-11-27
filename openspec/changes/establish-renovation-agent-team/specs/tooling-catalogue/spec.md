## ADDED Requirements

### Requirement: Documented tool selection
The repository SHALL include `docs/tooling.md` listing selected agent skills, CLI tools and external open-source projects. Each entry MUST state which pipeline stage uses it, whether it is required or optional, and its adoption status (`adopted`, `evaluate`, `rejected`) with a reason.

#### Scenario: Reviewer checks a tool
- **WHEN** a reader looks up a floor-plan recognition project
- **THEN** the catalogue states its stage, status and why

### Requirement: Core pipeline needs only the minimum stack
The core pipeline (intake through package) SHALL run with only Claude Code, git, Python 3.12 and uv. Every optional tool MUST have a documented fallback.

#### Scenario: No CAD tools installed
- **WHEN** ezdxf, Blender and Sweet Home 3D are absent
- **THEN** the pipeline still produces `plan.yaml`, SVG renders and the full Markdown package

### Requirement: Evaluation via spikes
Any external project marked `evaluate` SHALL have a follow-up spike task describing the question to answer and the acceptance criteria for adoption.

#### Scenario: Spike tracked
- **WHEN** a project is marked `evaluate`
- **THEN** `docs/tooling.md` links to a spike entry in `docs/spikes.md`
