import zipfile
from pathlib import Path

import yaml

from reno.ingest import classify, docx_to_markdown, ingest, svg_labels

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def make_docx(path: Path) -> None:
    body = (
        f'<w:document {W}><w:body>'
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Proposed changes</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>Open the kitchen </w:t></w:r><w:r><w:t>into the living room.</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:numPr/></w:pPr><w:r><w:t>Move the boiler</w:t></w:r></w:p>'
        '</w:body></w:document>'
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", body)


def test_classify_by_folder_extension_and_name():
    assert classify(Path("plans/ground.png")) == "plan"
    assert classify(Path("plans/ground-markup.png")) == "plan-markup"
    assert classify(Path("plans/ground.svg")) == "plan"
    assert classify(Path("plans/ground.pdf")) is None
    assert classify(Path("photos/IMG_1.heic")) == "photo"
    assert classify(Path("notes/desc.docx")) == "description"
    assert classify(Path("changes/wishlist.md")) == "change-request"
    assert classify(Path("suggested-changes.txt")) == "change-request"
    assert classify(Path("floorplan.gif")) == "plan"


def test_classify_design_standards():
    assert classify(Path("standards/kitchen.md")) == "design-standards"
    assert classify(Path("standards/house.docx")) == "design-standards"
    assert classify(Path("standards/moodboard.png")) is None
    assert classify(Path("kitchen-standards.md")) == "design-standards"
    assert classify(Path("notes/standards.md")) == "description"  # the folder wins


def test_docx_to_markdown(tmp_path):
    doc = tmp_path / "d.docx"
    make_docx(doc)
    md = docx_to_markdown(doc)
    assert "# Proposed changes" in md
    assert "Open the kitchen into the living room." in md
    assert "- Move the boiler" in md


def test_svg_labels(tmp_path):
    svg = tmp_path / "p.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Kitchen</text>'
                   '<text><tspan>2.98m x</tspan> <tspan>3.57m</tspan></text></svg>')
    assert svg_labels(svg) == ["Kitchen", "2.98m x 3.57m"]


def _project(tmp_path: Path) -> Path:
    inputs = tmp_path / "p" / "inputs"
    for d in ("plans", "photos", "notes", "changes"):
        (inputs / d).mkdir(parents=True)
    (inputs / "plans" / "ground.png").write_bytes(b"\x89PNG")
    (inputs / "plans" / "ground-annotated.png").write_bytes(b"\x89PNG")
    (inputs / "plans" / "old.pdf").write_bytes(b"%PDF")
    make_docx(inputs / "notes" / "description.docx")
    (inputs / "changes" / "ideas.txt").write_text("open up kitchen")
    return tmp_path / "p"


def test_ingest_writes_manifest_and_derivatives(tmp_path):
    project = _project(tmp_path)
    result = ingest(project)
    roles = {e["file"]: e["role"] for e in result.entries}
    assert roles == {
        "changes/ideas.txt": "change-request",
        "notes/description.docx": "description",
        "plans/ground-annotated.png": "plan-markup",
        "plans/ground.png": "plan",
    }
    assert ("plans/old.pdf", "export the page as PNG, or use the document-conversion skill") in result.unsupported
    assert (project / "inputs" / "derived" / "notes__description.md").exists()
    manifest = yaml.safe_load((project / "inputs" / "manifest.yaml").read_text())
    markup = next(e for e in manifest["files"] if e["role"] == "plan-markup")
    assert markup["legend"].startswith("UNCONFIRMED")


def test_ingest_preserves_user_edits_and_flags_missing(tmp_path):
    project = _project(tmp_path)
    ingest(project)
    path = project / "inputs" / "manifest.yaml"
    manifest = yaml.safe_load(path.read_text())
    for e in manifest["files"]:
        if e["file"] == "plans/ground.png":
            e["role"] = "plan-markup"
            e["legend"] = "red = remove wall"
    path.write_text(yaml.safe_dump(manifest))
    (project / "inputs" / "changes" / "ideas.txt").unlink()

    result = ingest(project)
    edited = next(e for e in result.entries if e["file"] == "plans/ground.png")
    assert edited["role"] == "plan-markup" and edited["legend"] == "red = remove wall"
    assert result.missing == ["changes/ideas.txt"]


def test_dry_run_writes_nothing(tmp_path):
    project = _project(tmp_path)
    ingest(project, dry_run=True)
    assert not (project / "inputs" / "manifest.yaml").exists()
    assert not (project / "inputs" / "derived").exists()


def test_shared_standards_apply_to_every_project(tmp_path):
    project, shared = _project(tmp_path), tmp_path / "sources" / "design-docs"
    shared.mkdir(parents=True)
    for name in ("README.md", "kitchen.md", "house.md", "moodboard.png"):
        (shared / name).write_text("x")
    path = project / "inputs" / "manifest.yaml"

    def listed():
        files = yaml.safe_load(path.read_text())["files"]
        return {e["file"]: e["role"] for e in files if e.get("shared")}

    ingest(project, shared=shared)
    assert listed() == {"sources/design-docs/house.md": "design-standards",
                        "sources/design-docs/kitchen.md": "design-standards"}

    # One project can opt out, and a shared file that is removed isn't reported as missing.
    path.write_text(path.read_text().replace("house.md\n  role: design-standards", "house.md\n  role: superseded"))
    (shared / "kitchen.md").unlink()
    result = ingest(project, shared=shared)
    assert listed() == {"sources/design-docs/house.md": "superseded"}
    assert result.missing == []
