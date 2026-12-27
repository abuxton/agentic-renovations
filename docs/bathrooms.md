# Bathroom layouts (`reno bathroom`)

`design/bathroom.yaml` lists the fittings on each wall. `reno bathroom` checks that they fit the plan. It can also open the bathroom in a 3D planner. [projects/example/design/bathroom.yaml](../projects/example/design/bathroom.yaml) is a complete example.

| Command | Does |
|---|---|
| `uv run reno bathroom projects/<p>` | Checks the layout |
| `... --layout design/ensuite.yaml` | The same for another room or layout |
| `... --draw` | Also writes `design/bathroom-floorcery.json` and starts the planner to open it in |
| `... --save` | Writes the file only |

This is design guidance. Drainage, waterproofing and electrics need a qualified professional.

## `design/bathroom.yaml`

```yaml
title: Family bathroom
plan: ../plan.yaml              # relative to this file. Use the selected option's plan
room: bathroom                  # one room from the plan
runs:
  - id: bath-wall
    wall: bathroom-left         # a wall in the plan
    fittings:                   # left to right as you face the wall, sizes in mm
      - { kind: gap, width: 800 }
      - { kind: bath, screen: right }
  - id: basin-wall
    wall: bathroom-right
    fittings:
      - { kind: basin, width: 500 }
      - { kind: gap, width: 250 }
      - { kind: wc }
```

| Kind | Usual width × depth (mm) |
|---|---|
| `bath` | 1700 × 700 |
| `shower` (enclosure) | 900 × 900 |
| `tray` (walk-in) | 1200 × 800 |
| `wc` | 400 × 700 |
| `basin` | 600 × 450 |
| `radiator` | 600 × 100 |
| `gap` | give a width |

- **Optional:** `name`, `width`, `depth`, `height`, and `screen: left` or `right` on a bath or tray, for the end the glass starts at.
- The room needs square corners. The plan's room size is taken as wall face to wall face.

**Checks:** fittings past the end of a wall, across a door or below a window, or overlapping, and a WC centre less than 0.4 m from a side wall. It doesn't check door swings, drainage or electrics.

## The 3D planner

`--draw` uses [Floorcery](https://github.com/kafk3d/floorcery), a separate project with an MIT licence. It is optional: nothing is downloaded until you first ask for it, and it needs [Node](https://nodejs.org) 22.18 or newer. `reno` fetches the version we checked, installs its packages without running their install scripts, and keeps both in `~/.cache/reno/`. It runs on your computer only.

1. Open the address the command prints.
2. Choose **File > Import plan** and pick the file it names. This replaces the plan that is open, so export that first if you want it.
3. Press **T** for 3D, then click the room's name on the left to zoom in.
4. Press **Ctrl+C** in the terminal to stop.

The light bulb button lists its suggestions, such as a cramped WC or a room with no window or extractor. They are general advice, not building control approval.

Limits:

- Fittings are plain, generic shapes, and there are no prices.
- Its wall tile area runs to 2.1 m high, includes the wall behind the bath, and treats doors as 2.1 m high.
- Changes made there don't come back to `bathroom.yaml`. Copy across any you want to keep.
