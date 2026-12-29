# Project inputs

All projects are UK-based and metric. Put files under `projects/<name>/inputs/`, then run `uv run reno inputs projects/<name>`.

| Folder | What | Formats | Role in manifest |
|---|---|---|---|
| `plans/` | Floor plans. One image may show several floors | JPG, PNG, GIF, SVG | `plan` |
| `plans/` | Plans with hand-drawn changes (`*markup*`, `*annotated*` in the name) | JPG, PNG, GIF, SVG | `plan-markup` |
| `photos/` | Room photos, mapped in `photos/index.yaml` | JPG, PNG, GIF, HEIC | `photo` |
| `notes/` | Descriptions of the house | TXT, MD, DOCX | `description` |
| `changes/` | Requested changes and wish lists | TXT, MD, DOCX | `change-request` |
| `standards/` | Your rules for every design: `house.md`, or one file per room such as `kitchen.md` ([guide](standards.md)) | MD, TXT, DOCX | `design-standards` |
| `sources/design-docs/`, at the top of the repo | The same, for every project | MD, TXT | `design-standards`, with `shared: true` |
| `notes/listing.md` | Property listing URL (estate agent/portal), fetched at intake | MD | `description` |

`reno inputs` writes `inputs/manifest.yaml` (edit roles freely; re-runs keep your edits; set `role: superseded` to keep a file but have agents and `reno review` ignore it) and agent-readable derivatives in `inputs/derived/`:

- DOCX → Markdown (standard library)
- SVG → PNG (`rsvg-convert` from librsvg, or macOS `qlmanage`) plus `*.labels.txt` with the SVG's text
- HEIC → JPEG (macOS `sips`)

Missing converters produce warnings, not failures. Unsupported formats are listed with a hint. For PDF plans, export the page as PNG or use the `document-conversion` skill.

## Marked-up plans

Colour strokes on a plan are change requests, but their meaning is ambiguous. The project manager lists every mark by location, proposes a meaning and asks you to confirm a legend before anything is designed or costed. The legend and resulting `CR-nnn` entries live in `changes.md`.

## Privacy

Everything under `projects/` except `projects/example/` is git-ignored. Briefs record the UK nation and local authority, never a street address.
