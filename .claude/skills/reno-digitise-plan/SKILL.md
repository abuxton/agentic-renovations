---
name: reno-digitise-plan
description: Convert a floor-plan image (JPG/PNG/GIF/SVG, including estate-agent sheets with several floors) into a validated metric plan.yaml, then check it with 2D and 3D renders and confirm with the user. Use for the digitise stage or when plan.yaml needs correcting.
---

# Digitise a floor plan

Owner: **architect**. Output: `plan.yaml`, `plan.svg`, `plan.gltf`, `plan-3d.svg`. Schema: `schemas/plan.schema.json`.

## 1. Read the source
- Open each `plan` image (SVG: use `inputs/derived/*.png` and `*.labels.txt`). Note every floor on the sheet, room labels, printed dimensions, stated floor areas, door swings, windows, stairs, chimney breasts and the entrance ("IN" arrow).
- **Metric only.** Ignore feet/inches. Printed room dimensions are usually `width x depth` of the largest rectangle; `max` means a bounding size for an irregular room.
- Ignore watermarks and agent branding.

## 2. Establish scale
Use one printed dimension (`scale.source: printed-dimension`, `reference:` says which). If there is none, ask the user to tape-measure one wall (`user-measurement`). If they can't, use `estimated` and set `estimated: true` on every room.

## 3. Build geometry
- One `levels[]` entry per floor; set `elevation` (default storey 2.6–2.8 m for UK houses if unknown).
- Origin at the top-left of each floor's outline. x to the right, y down the page. Coordinates in metres to 2 decimal places.
- Rooms: polygons following internal faces. Snap shared edges so neighbouring rooms meet exactly.
- Walls: centre lines. External ~0.30 m (cavity) or ~0.23 m (solid brick, pre-1930s), internal 0.10 m (stud) or 0.10–0.15 m (block). Party walls are `type: party`.
- `load_bearing`: `yes` only for external and party walls, or where the plan or user gives evidence (spine walls carrying joists). Otherwise `unknown`.
- Openings: `offset` from the wall's start point. Doors 0.76–0.84 m internal and ~0.9 m external unless drawn otherwise. Windows take sill/height where known.

## 4. Verify (mandatory loop)
```bash
uv run reno validate projects/<p>
uv run reno areas projects/<p>      # compare totals with areas printed on the sheet (allow ±5%)
uv run reno render projects/<p>
uv run reno model projects/<p> --preview --format all
uv run reno model projects/<p> --level <id> --preview   # per-floor view; stacked floors hide the ground floor
```
Look at `plan.svg` and `plan-3d.svg` beside the source. Fix overlaps, gaps, misplaced openings and room sizes that don't match the printed dimensions. Repeat until clean.

## 5. Confirm
Run `uv run reno review projects/<p>` and point the user to `plan-review.html` (open it with `open` on macOS): source sheet, per-floor plan and 3D cutaway, and room width × depth for checking against printed sizes. Show the user the render(s), the area table, the list of assumptions (estimated rooms, wall thicknesses, unknown walls) and any rooms whose computed size differs from the printed dimension by more than 0.05 m. Apply corrections, re-run step 4, and mark the stage `done` only after confirmation.
