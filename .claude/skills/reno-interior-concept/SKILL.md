---
name: reno-interior-concept
description: Create the interior design concept for the selected layout. Style direction, palette with hex values, materials, three-layer lighting, per-room notes, and a finishes/FF&E schedule with quantities from plan areas. Use for the concept stage.
---

# Interior concept and schedule

Owner: **interior-designer**. Inputs: brief (style, dislikes, must-keep), survey retain items, the selected option from `decisions.md`, and any design standards for the rooms in scope (`design-standards` in `inputs/manifest.yaml`, shared or the project's own; rules: `docs/standards.md`). Where there are standards, cite the rule ID beside each choice that follows one. Output: `design/concept.md`, `design/schedule.yaml`.

## concept.md
1. **Direction:** 2–3 sentences plus 5 keywords. Explain how it answers the brief and works with retained features.
2. **Palette:**

| Role | Name | Hex | Where |
|---|---|---|---|
| Main wall | Warm lime white | #EEE8DC | living, hall |

Consider orientation. North-facing rooms suit warmer tones; south-facing light can take cooler ones.
3. **Materials:** floor, worktops, joinery, tiles, metal finish. Each needs a durability note (dog, child, wet zones).
4. **Lighting:** for each room, ambient, task and accent layers, switching and dimming intent, and IP ratings in bathrooms (zones 0/1/2).
5. **Per-room notes:** layout of furniture, storage and the moment that makes the room.
6. **Constraints and CRs raised** (e.g. "island hob needs downdraft extraction — CR-007").

## schedule.yaml
```yaml
currency: GBP
rooms:
  kitchen:
    - item: Floor — engineered oak, 14 mm, brushed matt lacquer
      category: finish
      quantity: 17.3      # 15.75 m² from reno areas + 10% wastage
      unit: m2
      band: mid           # low | mid | high
      notes: continuous through to dining
      example_link: null  # optional; mark "unverified example"
```
Quantities come from `uv run reno areas` for the selected option. State wastage: 10% straight plank or tile, 15% herringbone or diagonal, 5% sheet goods.
