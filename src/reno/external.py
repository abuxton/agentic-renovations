"""Optional tools that live in their own repositories and are downloaded only when a command needs them.

Each tool is pinned to a commit someone has read, and kept in the user's cache folder, so nothing of it is in this
repo and nothing is downloaded until it is asked for. To add one, make a `Tool` and call `fetch` where it is used.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


class ExternalToolError(RuntimeError):
    """A tool that couldn't be downloaded or isn't the version we checked; the message says what to do."""


@dataclass(frozen=True)
class Tool:
    name: str
    repo: str  # https address of the git repository
    commit: str  # full hash of the version that was read and tested

    @property
    def folder(self) -> Path:
        base = os.environ.get("XDG_CACHE_HOME")
        return (Path(base) if base else Path.home() / ".cache") / "reno" / f"{self.name.lower()}-{self.commit[:7]}"

    @property
    def downloaded(self) -> bool:
        return self.folder.is_dir()


def _git(tool: Tool, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], capture_output=True, text=True, timeout=300,
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except FileNotFoundError:
        raise ExternalToolError(f"{tool.name} is downloaded with git, which isn't installed") from None
    except subprocess.TimeoutExpired:
        raise ExternalToolError(f"downloading {tool.name} from {tool.repo} took too long") from None
    if done.returncode:
        reason = (done.stderr.strip().splitlines() or ["git gave no reason"])[-1]
        raise ExternalToolError(f"couldn't download {tool.name} from {tool.repo}: {reason}")
    return done.stdout.strip()


def fetch(tool: Tool) -> Path:
    """The folder holding the checked version of a tool, downloaded on first use."""
    if tool.downloaded:
        at = ("-C", str(tool.folder))
        if _git(tool, *at, "rev-parse", "HEAD") != tool.commit or _git(tool, *at, "status", "--porcelain"):
            raise ExternalToolError(f"{tool.folder} is not the version of {tool.name} we checked. "
                                    "Delete that folder and try again")
        return tool.folder
    tool.folder.parent.mkdir(parents=True, exist_ok=True)
    # Download elsewhere first, so a broken download is never mistaken for a good one.
    with tempfile.TemporaryDirectory(dir=tool.folder.parent) as tmp:
        new = Path(tmp) / "checkout"
        _git(tool, "init", "--quiet", str(new))
        _git(tool, "-C", str(new), "fetch", "--quiet", "--depth", "1", tool.repo, tool.commit)
        _git(tool, "-C", str(new), "checkout", "--quiet", "--detach", tool.commit)
        new.rename(tool.folder)
    return tool.folder
