# Proposal

## Why

There is no way to see the projects in a workspace from the CLI. You have to know each folder name and run `reno status <folder>` one at a time. Running the CLI also needs `uv run reno` from the repo root, which is clumsy when you only want to look around.

## What Changes

- New `reno list`: the projects in a folder, with each one's state.
- New `reno show <name>`: one project in detail. It shows its stages, whether each stage's listed outputs exist, and its layout options.
- New `reno summary`: one row per project, with stage progress, what is blocked and the next stage to work on.
- Every command that takes a project now accepts the project's bare name (`reno validate example`), looked up in `--path DIR`. A path still works as before. `--path` is on every project command and on `new` (alongside `--projects-dir`), `list`, `show` and `summary`. It defaults to the same folder `reno new` uses: the repo's `projects/`, or `./projects` for the compiled binary.
- New `Makefile`: `make build` compiles `reno` into one stand-alone executable that bundles Python, the dependencies, the schema, the project template and the data files. `make install` copies it onto your `PATH` (default `~/.local/bin`). There are also `test`, `uninstall` and `clean` targets.
- When run as the compiled binary, error hints say `reno …` rather than `uv run reno …`, and `reno new` creates projects in `./projects`.

## Capabilities

### New Capabilities
- `project-navigation`: listing, showing and summarising the project workspaces in a folder.
- `standalone-cli`: building, installing and running `reno` as one executable, without `uv` or a checkout of the repo.

### Modified Capabilities

## Impact

- `src/reno/cli.py`: three new sub-commands; hints use the right command prefix.
- `src/reno/paths.py`: finds bundled resources when frozen.
- New `src/reno/projects.py` (discovery and summaries) and `src/reno/__main__.py` (entry point, also makes `python -m reno` work).
- New `Makefile`. PyInstaller is pulled in at build time with `uv run --with`, so it is not added to `pyproject.toml`.
- Docs: README CLI table and Development section, AGENTS.md command list.
