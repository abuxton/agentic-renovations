"""Find project workspaces in a folder and summarise their stages."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

# Files or folders whose presence marks a directory as a project workspace.
PROJECT_MARKERS = ("status.yaml", "brief.md", "plan.yaml", "inputs", "design")

MARKS = {"done": "[x]", "in-progress": "[-]", "blocked": "[!]"}


def is_project(path: Path) -> bool:
    return path.is_dir() and any((path / m).exists() for m in PROJECT_MARKERS)


def discover(folder: Path) -> list[dict]:
    """Every project directly inside `folder`, sorted by name.

    Each entry has `name` and `path`, and either `error` (an unreadable entry, such as a
    dangling symlink) or the project's `status` (None when it has no status.yaml).
    """
    found = []
    for entry in sorted(folder.iterdir(), key=lambda p: p.name):
        if entry.name.startswith("."):
            continue
        item = {"name": entry.name, "path": entry}
        if entry.is_symlink() and not entry.exists():
            item["error"] = f"unreadable: symlink to {os.readlink(entry)}"
        elif not is_project(entry):
            continue
        else:
            try:
                item["status"] = load_status(entry)
            except (OSError, yaml.YAMLError) as exc:
                item["error"] = f"unreadable status.yaml: {exc.__class__.__name__}"
        found.append(item)
    return found


def load_status(project: Path) -> dict | None:
    path = project / "status.yaml"
    if not path.is_file():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def summarise(status: dict | None) -> dict:
    """Stage counts and the next stage to work on."""
    stages = (status or {}).get("stages") or []
    by = lambda s: [st["id"] for st in stages if st.get("status") == s]  # noqa: E731
    pending = [st["id"] for st in stages if st.get("status") != "done"]
    return {
        "state": (status or {}).get("state", "no status.yaml" if status is None else "unknown"),
        "done": len(by("done")),
        "total": len(stages),
        "in_progress": by("in-progress"),
        "blocked": by("blocked"),
        "next": pending[0] if pending else ("complete" if stages else "-"),
    }


def outputs(project: Path, stage: dict) -> list[tuple[str, bool]]:
    """Each output a stage lists, and whether it exists in the project."""
    return [(o, (project / o).exists()) for o in stage.get("outputs") or []]


def layout_options(project: Path) -> list[str]:
    return sorted(p.stem.removeprefix("plan-option-")
                  for p in (project / "design").glob("plan-option-*.yaml"))
