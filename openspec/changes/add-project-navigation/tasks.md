# Tasks

## 1. Project navigation

- [x] 1.1 Add `src/reno/projects.py` to discover projects in a folder (including dangling symlinks), summarise stages and check outputs; verify with new unit tests in `tests/test_projects.py`
- [x] 1.2 Add `reno list`, `reno show` and `reno summary` with `--path` (default `projects`); verify with CLI tests and by running them against `projects/`

- [x] 1.3 Accept a bare project name on every project command, with `--path` on all of them and on `new`; verify with CLI tests for name, `--path`, `.` and unknown names

## 2. Stand-alone executable

- [x] 2.1 Make `paths.py` find bundled resources when frozen and add the `RUN` prefix for hints; verify `uv run pytest` still passes
- [x] 2.2 Add `src/reno/__main__.py` and a `Makefile` with `help`, `test`, `build`, `install`, `uninstall`, `clean`; verify `make build` produces `dist/reno`
- [x] 2.3 Check the binary from a folder outside the repo: `reno --help`, `reno validate`, `reno new --dry-run`, `reno summary --path`

## 3. Docs

- [x] 3.1 Update README (CLI table, Development) and AGENTS.md command list; verify `uv run python scripts/check_links.py` passes
