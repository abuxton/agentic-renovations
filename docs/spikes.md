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
