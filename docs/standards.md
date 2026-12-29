# Design standards

A standards document holds your own rules for a design: what a room must always include, the components you always want, and how it should look. It is an input, like your photos and notes. `reno` has no standards of its own.

## Write one

```bash
cp templates/standards.md sources/design-docs/kitchen.md
```

**Where it goes** decides which projects it covers:

| Folder | Covers |
|---|---|
| `sources/design-docs/` | every project |
| `projects/<name>/inputs/standards/` | that project only |

**The file name** decides which room it covers, in either folder:

| File | Covers |
|---|---|
| `house.md` | every room |
| `<room>.md`, such as `kitchen.md` or `bathroom.md` | rooms with that `type` or `id` in `plan.yaml` |

Run `uv run reno inputs projects/<name>` after adding one. It lists the standards that apply in `inputs/manifest.yaml`. Start with one file and split it when it gets long.

**Private by default:** git ignores everything in `sources/design-docs/` except its README, so your standards stay on your computer. Back them up yourself.

## Change a default for one project

Both sets of standards apply, so the project's file only needs the differences:

- **Change a rule:** use the same ID. The project's version replaces the shared one.
- **Drop a rule:** use the same ID and write "Not used here".
- **Add a rule:** use a new ID, such as K-50, so it doesn't replace one by accident.
- **Ignore a whole shared file:** set `role: superseded` on it in the project's `inputs/manifest.yaml`.

Example: [the example project's kitchen standards](../projects/example/inputs/standards/kitchen.md).

## Rules that work

- **Say how firm it is.** *Must* means a design that breaks it comes back to you. *Prefer* means the designer can trade it off, and tells you.
- **Make it checkable.** "At least 400 mm of worktop on each side of the hob" can be checked. "Plenty of worktop" can't.
- **Give each rule an ID**, such as K-01, so a design can point to it. Don't reuse an ID after you delete a rule.
- **Say why** when you name a product or material, so a near match can be judged.
- **Keep facts about this house in the brief.** Standards are what you'd want in any house.
- **List what you haven't decided**, so the designer asks and doesn't guess.

## When rules clash

1. Safety, building regulations and the manufacturer's instructions always win.
2. The brief comes next. It is about this house, including what must stay and what you can spend.
3. The project's own standards beat the shared ones.
4. A room's file beats `house.md`.
5. *Must* beats *prefer*.

A clash is reported to you, not settled quietly.

## How the team uses it

| When | Who | Does |
|---|---|---|
| Intake | project-manager | Reads the rules and raises clashes or rules that can't be checked |
| Layouts | architect | Follows the rules about what to include and where |
| Concept | interior-designer | Follows the components and look, and cites the rule beside each choice |
| After layouts, and again after the concept | project-manager | Checks every rule in `design/standards-check.md` |

A broken *must* needs your yes in `decisions.md`.

## `design/standards-check.md`

One row for each rule, including the ones that can't be judged yet. The evidence is a size, a place or a line in a file, never just "yes".

```markdown
| ID | Rule, in short | Result | Evidence |
|---|---|---|---|
| K-01 | Raised oven | ✗ | Oven is under the worktop |
| K-05 | 400 mm of worktop each side of the hob | ✓ | 1,100 mm and 600 mm |
```

✓ met · ✗ broken · ? can't tell yet

Example: [the example kitchen before and after its standards](../projects/example/design/standards-check.md).

## Limits

- An agent does the check by reading. `reno kitchen` checks that units fit, not your standards.
- `kitchen.yaml` has no kind for a raised oven or a bin unit, so those are told apart by `name`. Colours and materials are in `concept.md`, not the layout.
- Look and feel is a judgement, so confirm those rows yourself.
- The stand-alone `reno` from `make install` looks for `sources/design-docs/` beside your projects folder: `$RENO_PROJECTS` if set, or `./projects`. Run it from the repo root, or set `RENO_PROJECTS` to the repo's `projects/`.
