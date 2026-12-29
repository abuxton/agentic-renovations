## Why

Households have rules they want in every design, such as a raised oven or no gloss doors. The brief records one project's goals, so these rules were repeated in chat or lost. They belong to the household, so they shouldn't be built into `reno`.

## What Changes

- Accept standards documents: `house.md` for every room, or one named after each room. `sources/design-docs/` covers every project, and a project's `inputs/standards/` overrides it. `reno inputs` gives them the role `design-standards`.
- Keep the shared folder out of git, because the repository is public.
- Add a blank `templates/standards.md` and a guide, `docs/standards.md`.
- The architect and interior designer follow the rules. The project manager checks each design against every rule in `design/standards-check.md`.
- Try it on the example kitchen, with a second layout that follows the standards.

## Approaches considered

- **Build kitchen standards into `reno`.** Rejected: they are one household's taste, and would apply to everyone.
- **Add them to the brief.** Rejected: the brief is about one house, and standards should carry over to the next.
- **A structured file that `reno` checks.** Left for later: most rules need judgement, and Markdown is easier to write. A few size rules could be checked by code once the format has settled.

## Capabilities

### New Capabilities

- `design-standards`: Household design rules as an input, and a check of each design against them.

## Impact

- Optional. Projects without standards work as before.
- No new dependencies or commands.
