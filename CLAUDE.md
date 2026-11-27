# CLAUDE.md

@AGENTS.md

## Claude Code specifics
- To run a project, act as (or delegate to) the `project-manager` agent: "Start a renovation project from the files in projects/<name>/inputs".
- Read plan images and photos directly with Read. Read DOCX/SVG through `inputs/derived/` after `uv run reno inputs`.
- After any change to a `plan*.yaml`, run `reno validate`, `render` and `model --preview`, and look at the SVGs before reporting.
- Use `AskUserQuestion` for markup legends, layout selection and any decision that is expensive to reverse.
