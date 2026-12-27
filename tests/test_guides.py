"""Guides and delivery templates: scaffolded, and every relative link and heading anchor resolves."""
import re
from pathlib import Path

import pytest

from reno.workspace import scaffold

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / "templates" / "project" / "delivery"
DOCS = sorted((ROOT / "docs" / "guides").glob("*.md")) + sorted(DELIVERY.glob("*.md"))
DOCS += [ROOT / "README.md", ROOT / "docs" / "workflow.md", ROOT / "docs" / "costs.md"]
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")


def anchors(path: Path) -> set[str]:
    """GitHub-style heading slugs."""
    heads = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_links_and_anchors_resolve(doc):
    broken = []
    for target in LINK.findall(doc.read_text(encoding="utf-8")):
        if re.match(r"[a-z]+:", target):
            continue
        path, _, anchor = target.partition("#")
        dest = (doc.parent / path) if path else doc
        if not dest.exists() or (anchor and anchor not in anchors(dest)):
            broken.append(target)
    assert not broken


def test_scaffold_adds_delivery_to_existing_project(tmp_path):
    scaffold("p", tmp_path)
    delivery = tmp_path / "p" / "delivery"
    assert {f.name for f in delivery.iterdir()} == {f.name for f in DELIVERY.iterdir()}
    assert "{{project}}" not in "".join(f.read_text(encoding="utf-8") for f in delivery.iterdir())
    (delivery / "02-approvals.md").unlink()
    (delivery / "10-snag-list.md").write_text("mine")
    scaffold("p", tmp_path)
    assert (delivery / "02-approvals.md").exists()
    assert (delivery / "10-snag-list.md").read_text() == "mine"
