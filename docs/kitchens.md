# Kitchen layouts (`reno kitchen`)

`design/kitchen.yaml` lists the units on each wall. `reno kitchen` checks that they fit the plan and counts what there is to price. It can also draw the kitchen in 3D. [projects/example/design/kitchen.yaml](../projects/example/design/kitchen.yaml) is a complete example.

| Command | Does |
|---|---|
| `uv run reno kitchen projects/<p>` | Checks the layout and counts units, worktop and plinth |
| `... --layout design/kitchen-b.yaml` | The same for another layout |
| `... --draw` | Also writes `design/kitchen-3d.html`, a 3D page to look around and open doors in |

This is design guidance. The kitchen supplier's survey sets the final sizes.

## `design/kitchen.yaml`

```yaml
title: My kitchen
plan: ../plan.yaml              # relative to this file. Use the selected option's plan
rooms: [kitchen]                # one or more rooms from the plan
runs:                           # the first run faces you when the 3D page opens
  - id: sink-wall
    wall: kitchen-rear          # a wall in the plan
    units:                      # left to right as you face the wall, widths in mm
      - { kind: larder, width: 600 }
      - { kind: base, width: 800, name: Pan drawers, drawers: 3 }
      - { kind: sink, width: 800 }
      - { kind: gap, width: 900 }
    wall_units:                 # also from the left end of the wall
      - { kind: gap, width: 600 }
      - { kind: wall, width: 800 }
```

- **Kinds:** `base`, `sink`, `dishwasher`, `washer`, `oven` (built under the worktop), `larder`, `fridge` and `range` (both freestanding), `wall`, `pier` (a chimney breast or boxing) and `gap`.
- **Optional:** `name`, `drawers`, `hob: true`, `depth`, `height`, and `room` on a run when there are several rooms.
- Rooms need square corners.

**Checks:** units past the end of a wall, units across a door or window, units that overlap, and less than 1.0 m between facing runs. It doesn't check services, extraction, hob clearances or appliance instructions.

## Pricing from the layout

A line in `estimate/costs.yaml` can count from the layout, so changing the kitchen changes the cost:

```yaml
  - id: base-600
    trade: Kitchen
    item: Base unit, 600 wide
    qty: kitchen.base-600
    unit: nr
    sources: [...]
```

`reno kitchen` prints every name you can use. `kitchen.units`, `kitchen.fronts`, `kitchen.worktop-m`, `kitchen.plinth-lengths` and `kitchen.cutouts` are totals. `reno costs` warns about units in the layout that no line prices. Add `kitchen: design/kitchen-b.yaml` at the top of `costs.yaml` to count from another layout.

End panels aren't counted, because whether an end shows depends on what is next to it.

## The 3D drawing

`--draw` uses [KitchenBuilder](https://github.com/gatopeich/KitchenBuilder), a separate project. It is optional: nothing is downloaded until you first ask for a drawing, and everything else here works without it. `reno` fetches the version we checked from its own repository and keeps it in `~/.cache/reno/`. To use your own copy, pass `--kitchenbuilder FOLDER`.

**Keep the pages private.** KitchenBuilder has no licence, so its author keeps all rights, and every page contains its code and textures. Don't publish or commit them until the author adds a licence. `*-3d.html` is git-ignored.

Limits of the drawing:

- Fronts open only on the first wall and the one facing it. On side walls they are drawn closed.
- Colours are fixed, and some labels are in Spanish.
- L-shaped rooms get a rectangular floor.
- The page needs the internet, because it loads three.js from a public CDN.

## Adding another tool

`src/reno/external.py` downloads any pinned git repository the same way. Read the version you pin before adding it, and check its licence.
