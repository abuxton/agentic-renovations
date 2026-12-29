---
name: reno-intake
description: Start a UK renovation project. Scaffold the workspace, classify floor plans, photos, notes and change requests, confirm markup legends, complete the brief and open the change-request register. Use when a user brings a floor plan and photos, or says "start a renovation project".
---

# Renovation intake

Owner: **project-manager**. Output: `brief.md`, `inputs/manifest.yaml`, `inputs/photos/index.yaml`, `changes.md`, `status.yaml` (intake → done).

## 1. Workspace and inputs
1. `uv run reno new <kebab-name>` (idempotent). Real projects are git-ignored; say so.
2. Ask the user to put files in:
   - `inputs/plans/`: floor plans (JPG, PNG, GIF, SVG). One image may show several floors. Marked-up copies should have `markup` or `annotated` in the name.
   - `inputs/photos/`: room photos (JPG, PNG, GIF, HEIC).
   - `inputs/notes/`: descriptions of the house (TXT, MD, DOCX).
   - `inputs/changes/`: requested changes (TXT, MD, DOCX).
   - `inputs/standards/`: the household's own design rules (MD, TXT, DOCX), if they differ from the shared ones in `sources/design-docs/`. Format: `docs/standards.md`.
   - A property listing URL (estate agent or portal): save it in `inputs/notes/listing.md`.
3. `uv run reno inputs projects/<name>`. Read the warnings, fix roles in `inputs/manifest.yaml` with the user, re-run. For unsupported files, pass on the conversion hint (PDF → the `document-conversion` skill).
4. Read every input: images directly, DOCX/SVG through `inputs/derived/`.
5. If `inputs/notes/listing.md` has a URL that hasn't been fetched yet, fetch it (WebFetch) and save the description text beside it. Use it for nation, local authority, property type/age, tenure and room descriptions, and save any listing photos to `inputs/photos/` if the user agrees. The street address never goes into the brief or any deliverable.

## 2. Marked-up plans → legend
For each `plan-markup` file, compare it with the clean plan if there is one and list every mark:

| Mark | Where (room/wall, compass or plan side) | Proposed meaning |
|---|---|---|
| purple line | along the rear of sun room to shower room | new external wall line (extension)? |

For each line, trace its full length and list **every** room or space it crosses or bounds (a wall line through a garage may also cross a corridor). State the resulting room extents ("utility = A + B + C") back to the user, not just the mark's meaning. Confirm meanings and extents with `AskUserQuestion`. Write the legend into `changes.md` and set `legend:` in the manifest (a colour → meaning mapping plus `confirmed_by_user: <date>`). Ask follow-up questions for marks the user did not explain. **Never interpret an unconfirmed mark.** If the marked-up sheet is the only full plan, digitise geometry from it and check details under the marks against any clean copy.

## 3. Change-request register
Record each request, from documents and confirmed marks, as `CR-nnn` in `changes.md`: source, the client's words, affected rooms/walls, owner, flags (structural / building control / planning / party wall / Gas Safe / electrical certification), status `proposed`.

## Design standards (optional)
`reno inputs` lists the standards that apply, from `sources/design-docs/` (every project) and `inputs/standards/` (this one). Tell the user which shared files are being applied. Read them all and list for the user anything that clashes with the brief, with another standards file, or that can't be checked as written. Agree the fix with the user. Never edit their rules without asking. If there are none and the user describes rules they always want, offer to write them up from `templates/standards.md`, and ask whether they are for every project or this one. Shared files are private: never copy their content into tracked files.

## 4. Brief
Fill `brief.md`. Use the `to-questionnaire` skill if many answers are missing, and `grilling` to stress-test goals against budget. Required before intake is done:
- UK nation and local authority (decides building control and planning regime)
- rooms in scope, goals ranked, must-keeps
- budget in £ incl. VAT, contingency (default 15%), timeline, live-in during works?
- tenure and constraints: listed, conservation area, Article 4, leasehold consent, covenants

## 5. Photo index
Map each photo to a room id and viewpoint in `inputs/photos/index.yaml`. Room ids are provisional until digitisation; reconcile afterwards.

## Done when
Brief has no blanks in required fields, every input has a role, every markup has a confirmed legend, CRs are recorded, and `status.yaml` shows intake `done`, digitise and survey `todo`.
