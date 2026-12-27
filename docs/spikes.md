# Spikes

Time-boxed questions for each `evaluate` item in [tooling.md](tooling.md). Use the `create-technical-spike` skill to run one. Adopting a tool needs an OpenSpec change.

## S-01: Blender renders
**Question:** Can we script Blender (headless, or via an MCP bridge) to import `plan.gltf`, apply materials from `design/schedule.yaml`, and render 2–3 interior views in under 5 minutes on a laptop?
**Adopt if:** the renders are recognisably the selected option with the scheduled finishes, the script is idempotent, and setup is one documented command. **Time-box:** 1 day.

## S-02: Sweet Home 3D
**Question:** Does `plan.obj` import into Sweet Home 3D with correct scale and openings, so a homeowner can furnish it?
**Adopt if:** walls and openings are within 10 mm and the steps fit on one page. **Time-box:** ½ day.

## S-03: DXF and IFC export
**Question:** Can `reno` export DXF (ezdxf) with layers for walls, openings and room labels, and is IFC (IfcOpenShell) worth the weight?
**Adopt if:** the DXF opens cleanly in a free CAD viewer at 1:1 metres; IFC only if a professional asks for it. **Time-box:** 1 day.

## S-04: Floor-plan recognition
**Question:** On 10 UK estate-agent plans, does CubiCasa5k pre-segmentation followed by Claude produce more accurate `plan.yaml` (room dimensions vs printed, ±0.05 m) than Claude vision alone?
**Adopt if:** room-dimension error falls by ≥ 30% with no extra user steps. **Time-box:** 2 days.

## S-05: Photo restyling
**Question:** Can ControlNet (MLSD/depth) restyle a room photo to match `design/concept.md` while preserving its geometry?
**Adopt if:** 4 of 5 outputs keep windows and doors in place and match the palette; cost and privacy of any hosted API are acceptable. **Time-box:** 2 days.

## S-06: Photo measurement
**Question:** How accurate are monocular-depth room estimates against known plan dimensions?
**Adopt if:** median error ≤ 10%. Even then, use only as a cross-check flag. **Time-box:** 1 day.

## S-07: KitchenBuilder
**Question:** Can [KitchenBuilder](https://github.com/gatopeich/KitchenBuilder) turn a kitchen laid out on our `plan.yaml` into a 3D view a homeowner can explore, and is it worth adopting?
**Adopt if:** rooms, openings and units land where the plan puts them, UK layouts (straight, L and galley) work, and its licence lets us use it. **Time-box:** ½ day.

**Run on 27 December 2026, KitchenBuilder commit `a5dcefa`. Result: useful as an optional viewer, not as a base to build on.** Two kitchens were drawn: the example (two facing runs) and a private one (an L-shape with a third run in the next room).

```bash
git clone https://github.com/gatopeich/KitchenBuilder ~/src/KitchenBuilder
uv run --with numpy --with pillow python scripts/kitchenbuilder_spike.py \
  projects/example/design/kitchen.yaml --kitchenbuilder ~/src/KitchenBuilder
open tmp/kitchenbuilder/kitchen.html
```

| Works | Doesn't |
|---|---|
| Room, doors, windows and units from our plan, in one HTML file | **No licence.** The code and product textures stay its author's, so we can't copy them into this repo or publish pages made with them |
| Doors, drawers, oven and lighting respond to clicks, and hovering shows sizes | Fronts open only on the first wall and the one facing it. On side walls the script draws them closed |
| No network use apart from three.js, from a public CDN | Assumes its author's room: half the kitchen is hidden from over 2.65 m away, and some lights are at fixed positions. The script corrects the first |
| | Its starter kitchen has doors facing the wall and a worktop covering the sink. The script avoids both |
| | Labels are partly in Spanish. Finishes are a short fixed list |
| | Wiring and elevation drawings are written for the author's kitchen and fail on any other |
| | No costs, unit list or layout checks |

The layout checks and the unit schedule are ours and work without KitchenBuilder. The schedule gives the quantities that would let `reno costs` price a kitchen unit by unit instead of as one job.

**Before adopting:** ask the author to add a licence, then write an OpenSpec change. `kitchen.yaml` and its checks don't have to wait for that.
