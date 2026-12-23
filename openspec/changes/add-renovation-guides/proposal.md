## Why

The pipeline stops at a design package. The household then has to get approvals, price the work, appoint a builder, run the site, snag and close out, and the repo has nothing to help with that.

## What Changes

- Add `docs/guides/`: UK guides by stage, project type and room, plus approvals, costs, hiring, site management and a dated source register.
- Add `templates/project/delivery/`: eleven fill-in documents from discovery to handover, scaffolded by `reno new`.
- Give the project manager ownership of `delivery/`, and the renovation specialist ownership of the specification.
- Include guides and templates in the claude.ai Project export.

## Capabilities

### New Capabilities

- `renovation-guides`: Homeowner guides and delivery templates for the stages after the design package.

### Modified Capabilities

- `project-workspace`: Workspaces gain a `delivery/` folder.

## Impact

- No CLI or schema changes. Existing projects gain `delivery/` when `reno new <name>` is run again.
- Fees, VAT, grants and regulations in the guides go out of date and need periodic review against `docs/guides/sources.md`.
