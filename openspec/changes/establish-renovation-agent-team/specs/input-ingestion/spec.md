## ADDED Requirements

### Requirement: Accepted input formats
The pipeline SHALL accept floor plans as `.jpg`, `.jpeg`, `.png`, `.gif` or `.svg`; room photos as `.jpg`, `.jpeg`, `.png`, `.gif` or `.heic`; and descriptive notes and change requests as `.txt`, `.md` or `.docx`. Other formats MUST be reported as unsupported with a conversion hint, not silently ignored.

#### Scenario: Unsupported file
- **WHEN** `inputs/plans/` contains `plan.pdf`
- **THEN** `reno inputs` lists it as unsupported and suggests exporting it as PNG or using the `document-conversion` skill

### Requirement: Input manifest
`reno inputs <project>` SHALL write `inputs/manifest.yaml` classifying each input file with a role (`plan`, `plan-markup`, `photo`, `description`, `change-request`) inferred from its folder, extension and filename. Re-running MUST keep roles the user has edited, add new files and flag files that have disappeared.

#### Scenario: Classification by folder
- **WHEN** a `.md` file is in `inputs/changes/`
- **THEN** its role is `change-request`

#### Scenario: User override preserved
- **WHEN** the user changes a file's role in the manifest and re-runs `reno inputs`
- **THEN** the edited role is kept

### Requirement: Agent-readable derivatives
`reno inputs` SHALL create derivatives in `inputs/derived/` that agents can read: DOCX → Markdown (headings and paragraphs, standard library only), SVG → PNG when a rasteriser is available plus the SVG's text labels as a `.labels.txt` file, and HEIC → JPEG when a converter is available. A missing converter MUST produce a warning, never a failure.

#### Scenario: Word document description
- **WHEN** `inputs/notes/description.docx` exists
- **THEN** `inputs/derived/description.md` contains its text with headings preserved

#### Scenario: No SVG rasteriser
- **WHEN** neither `rsvg-convert` nor `qlmanage` is available
- **THEN** the labels file is still written and a warning says the PNG was skipped

### Requirement: Multi-level plan sheets
A single plan image MAY contain several floors. Digitisation SHALL create one `levels[]` entry per floor shown and record the source file and region for each.

#### Scenario: Estate-agent sheet
- **WHEN** one PNG shows ground, first and second floors
- **THEN** `plan.yaml` has three levels, each citing that PNG

### Requirement: Marked-up plans need a legend
A plan image classified as `plan-markup` SHALL NOT be interpreted until the user has confirmed a legend (what each colour or symbol means). The legend and the agent's reading of each mark MUST be recorded in `changes.md` for the user to confirm.

#### Scenario: Coloured strokes
- **WHEN** a marked-up plan has purple, red and green strokes and no legend
- **THEN** the project manager describes each mark's location, proposes a meaning, and asks the user to confirm before any change request is created

### Requirement: Change-request register
Every requested change, whether from a document or a plan markup, SHALL be recorded in `changes.md` as `CR-<nnn>` with source file, description, affected rooms/walls, owning role, structural or regulatory flags and status (`proposed`, `accepted`, `rejected`, `done`). Layout options MUST reference the CRs they implement.

#### Scenario: Change from a text note
- **WHEN** `inputs/changes/ideas.txt` says "open kitchen into living room"
- **THEN** `changes.md` gains a CR naming the kitchen/living wall, owned by the architect and flagged "structural engineer required" if the wall's load-bearing status is not `no`
