---
name: reno-site-survey
description: Assess existing condition from room photos and notes. Produces per-room UK condition reports with photo citations, suspected hazards, retain/refurbish/replace calls and a summary of items needing professional inspection. Use for the survey stage.
---

# Site survey from photos

Owner: **renovation-specialist**. Output: `survey/<room-id>.md` per room in scope, `survey/summary.md`.

## Per room (`survey/<room-id>.md`)
```markdown
# <Room> — condition survey
Photos: living-01.jpg, living-02.jpg

| Element | Observation | Condition | Call | Photo |
|---|---|---|---|---|
| Floor | Original pine boards, gaps at skirting | fair | refurbish | living-01.jpg |
| Walls | ... | | | |
| Ceiling | ... | | | |
| Windows / doors | ... | | | |
| Heating | ... | | | |
| Electrics (visible) | ... | | | |
| Plumbing (visible) | ... | | | |
| Features | ... | | | |

## Issues
| Issue | Severity (high/med/low) | Next step | Who |
|---|---|---|---|

## Natural light and orientation
## Requires qualified professional
```

## What to look for (UK housing stock)
- **Electrics:** old consumer unit or fuse box, no RCDs, rubber/fabric cable, round-pin sockets, surface-mounted conduit. → EICR by a registered electrician.
- **Gas/heating:** boiler age and type, open flue, back boiler, no visible CO alarm. → Gas Safe engineer.
- **Damp/structure:** tide marks, blown plaster, mould, stepped or diagonal cracks over openings, bowed lintels, sloping floors. → damp/timber surveyor, structural engineer.
- **Hazardous materials (suspected only):** textured ceiling coatings, 9-inch vinyl tiles, cement-sheet panels, pipe lagging in pre-2000 buildings → asbestos refurbishment & demolition survey before disturbing. Lead pipework (pre-1970) → plumber.
- **Features worth keeping:** fireplaces, cornicing, encaustic tiles, panelled doors, sash windows.

## Rules
- Every observation cites a photo. Unmapped photos go in the summary as "unmapped".
- Don't diagnose what you can't see. "Suspected — confirm by inspection."
- Must-keep items from the brief are `retain`.

## Summary (`survey/summary.md`)
High → low severity issue table (room, photo), retain/refurbish/replace counts, and a list of professional inspections to commission before design is fixed.
