## 1. Repository foundation

- [ ] 1.1 Add README.md describing purpose, pipeline, quick start and professional-boundary disclaimer
- [ ] 1.2 Add AGENTS.md (project-local overrides) and CLAUDE.md pointing agents to roles, skills and workspace conventions
- [ ] 1.3 Add pyproject.toml (uv, Python 3.12, pyyaml, jsonschema, pytest) with a `reno` console script

## 2. Plan data model and CLI

- [ ] 2.1 Write `schemas/plan.schema.json` covering units, scale, levels, rooms, walls, openings
- [ ] 2.2 Implement `reno validate` (schema + semantic reference checks)
- [ ] 2.3 Implement `reno areas` (room area/perimeter via shoelace formula, total)
- [ ] 2.4 Implement `reno render` (plan.yaml → SVG with rooms, labels, walls, openings)
- [ ] 2.5 Implement `reno new <name>` (idempotent workspace scaffold, `--dry-run`)
- [ ] 2.6 Implement `reno status <project>` (print stage table from status.yaml)
- [ ] 2.7 Add pytest coverage for validation, areas, render and scaffolding

- [ ] 2.8 Implement `reno model` (glTF + OBJ/MTL, openings cut, unknown walls highlighted, `--preview` isometric SVG)
- [ ] 2.9 Add tests for 3D mesh, glTF buffer consistency, OBJ indices and cutaway preview

## 2a. Input ingestion

- [ ] 2a.1 Extend workspace template with `inputs/notes/`, `inputs/changes/` and `changes.md`
- [ ] 2a.2 Implement `reno inputs` manifest (folder/extension/keyword classification, preserve user edits, flag missing, report unsupported)
- [ ] 2a.3 DOCX → Markdown derivative (standard library only)
- [ ] 2a.4 SVG → PNG (rsvg-convert, then qlmanage) and SVG text-label extraction; HEIC → JPEG via sips; warn when converters are absent
- [ ] 2a.5 Tests for classification, preservation, DOCX extraction and SVG labels
- [ ] 2a.6 Tighten `.gitignore` so `projects/*/` is ignored except `projects/example/`

## 3. Agent team

- [ ] 3.1 Create `.claude/agents/project-manager.md`
- [ ] 3.2 Create `.claude/agents/architect.md`
- [ ] 3.3 Create `.claude/agents/renovation-specialist.md`
- [ ] 3.4 Create `.claude/agents/interior-designer.md`

## 4. Domain skills

- [ ] 4.1 `reno-intake` (brief questionnaire, photo index, `reno inputs`, markup legend, change-request register)
- [ ] 4.2 `reno-digitise-plan` (vision extraction incl. multi-level sheets, scale calibration, 2D + 3D verify loop)
- [ ] 4.3 `reno-site-survey` (per-room condition report, red flags, retain/refurbish/replace)
- [ ] 4.4 `reno-space-planning` (layout options, clearances, structural flags)
- [ ] 4.5 `reno-interior-concept` (style, palette, materials, lighting, FF&E schedule)
- [ ] 4.6 `reno-cost-estimate` (rate card, quantities, contingency, value engineering)
- [ ] 4.7 `reno-phasing` (trade sequence, habitability, Mermaid Gantt)
- [ ] 4.8 `reno-design-package` (assembly, executive summary, link check, rubric)

## 5. Templates, data and catalogue

- [ ] 5.1 Add workspace templates (`templates/project/`) used by `reno new`
- [ ] 5.2 Add sample rate card `data/rate-cards/uk-sample-2026.yaml` labelled as illustrative
- [ ] 5.3 Write `docs/tooling.md` (skills, tools, external projects with stage/status/reason)
- [ ] 5.4 Write `docs/spikes.md` with a spike entry per `evaluate` item
- [ ] 5.5 Write `docs/workflow.md` with a Mermaid diagram of stages, owners and hand-offs

## 6. Example project and verification

- [ ] 6.1 Create `projects/example/` with synthetic brief, plan.yaml, photo index and status
- [ ] 6.2 Validate, compute areas and render the example plan; commit the SVG
- [ ] 6.3 Run the test suite and `openspec validate`
