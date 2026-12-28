# Design

## Context

`src/reno/paths.py` finds the schema, template and data relative to the source file, and `PROJECTS_DIR` is the repo's `projects/`. A frozen executable unpacks to a temporary folder, so those paths must come from the bundle, and `projects/` cannot live there. Project folders can be symlinks, and one in the current workspace is a dangling symlink.

## Goals / Non-Goals

**Goals:**
- Read-only navigation commands that never fail because one project is broken.
- One executable built with one command, no new runtime dependency.

**Non-Goals:**
- JSON output, filtering or sorting options (add later if agents need them).
- Cross-compiling for other platforms: `make build` builds for the machine it runs on.
- Changing `reno status`, which keeps its current output.

## Decisions

- **Top-level `list`, `show` and `summary`** rather than a `projects` group. They read the same as the existing verbs (`reno status`, `reno costs`). `show` takes a name, or a path, so `reno show projects/example` also works.
- **Discovery in a new `reno/projects.py`**, which returns plain dicts, and the CLI formats them. That keeps the logic testable. It reuses `cli.PROJECT_MARKERS` by moving that tuple into the new module.
- **`--path` defaults to the folder `reno new` already uses** (`paths.PROJECTS_DIR`): the repo's `projects/` from the source tree, `./projects` from the binary. `RENO_PROJECTS` overrides it, so the binary can find the repo's projects from any folder. All commands then agree on where projects live, and `uv run --project <repo> reno …` works from any folder.
- **Bare names resolve in `main()`**, before any command runs: a single path component other than `.` or `..` that exists under `--path` becomes `<path>/<name>`. Everything else is left as a path. Existing paths therefore keep their meaning, and each command's own checks and hints stay as they are. A folder in the current directory with the same name as a project is shadowed by the project. Pass `./name` to mean the local folder.
- **PyInstaller, one-file mode**, run with `uv run --with pyinstaller` so it stays out of `pyproject.toml`. Alternatives: Nuitka (needs a C toolchain, slow builds), shiv/zipapp (still needs Python on the machine), `uv tool install` (not a compiled binary). One-file mode unpacks on each start (about half a second), which is acceptable for a CLI.
- **Frozen detection in `paths.py`**: when `sys.frozen` is set, resources come from `sys._MEIPASS` and `PROJECTS_DIR` is `./projects`. A `RUN` constant (`reno` or `uv run reno`) feeds the hints.

## Risks / Trade-offs

- [Binary falls behind the source] → `make install` depends on `build`, which rebuilds whenever `src/`, `schemas/`, `templates/` or `data/` change.
- [Rate cards or data edited after build aren't seen by the binary] → rate cards are also looked up in the project folder first. The README says to rebuild after editing `data/`.
- [macOS Gatekeeper] → the binary is built locally and not downloaded, so it isn't quarantined.
