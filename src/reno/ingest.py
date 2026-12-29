"""Classify project inputs and prepare agent-readable derivatives.

Claude reads JPG/PNG/GIF natively. DOCX, HEIC and the visual content of SVG need converting;
this module does that with the standard library plus optional system tools, warning (never
failing) when a converter is missing.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

import yaml

PLAN_EXT = {".jpg", ".jpeg", ".png", ".gif", ".svg"}
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".gif", ".heic"}
TEXT_EXT = {".txt", ".md", ".docx"}
FOLDER_ROLE = {"plans": "plan", "photos": "photo", "notes": "description", "changes": "change-request",
               "standards": "design-standards"}
STANDARDS_RE = re.compile(r"\bstandards\b", re.I)
MARKUP_RE = re.compile(r"markup|marked|annotat|changes?|proposal|sketch-over", re.I)
CHANGE_RE = re.compile(r"change|update|amend|proposal|wish|idea|brief-change", re.I)
SKIP = {"manifest.yaml", "index.yaml", ".gitkeep", ".DS_Store"}
HINTS = {
    ".pdf": "export the page as PNG, or use the document-conversion skill",
    ".heif": "export as JPEG",
    ".webp": "convert to PNG or JPEG",
    ".dwg": "export a PNG/SVG from your CAD tool",
    ".dxf": "export a PNG/SVG from your CAD tool",
    ".doc": "save as .docx",
    ".pages": "export as .docx or .txt",
    ".rtf": "save as .docx or .txt",
}
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass
class IngestResult:
    entries: list[dict] = field(default_factory=list)
    unsupported: list[tuple[str, str]] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    derived: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def classify(rel: Path) -> str | None:
    """Infer a role from folder, extension and filename; None if unsupported."""
    ext = rel.suffix.lower()
    folder = rel.parts[0] if len(rel.parts) > 1 else ""
    role = FOLDER_ROLE.get(folder)
    if role == "plan":
        if ext not in PLAN_EXT:
            return None
        return "plan-markup" if MARKUP_RE.search(rel.stem) else "plan"
    if role == "photo":
        return "photo" if ext in PHOTO_EXT else None
    if role in ("description", "change-request", "design-standards"):
        return role if ext in TEXT_EXT else None
    # Loose files: fall back to extension and name.
    if ext in TEXT_EXT:
        if STANDARDS_RE.search(rel.stem):
            return "design-standards"
        return "change-request" if CHANGE_RE.search(rel.stem) else "description"
    if ext in PLAN_EXT | PHOTO_EXT:
        if re.search(r"plan|floor|layout", rel.stem, re.I):
            return "plan-markup" if MARKUP_RE.search(rel.stem) else "plan"
        return "photo"
    return None


def docx_to_markdown(path: Path) -> str:
    """Extract headings and paragraphs from a .docx using only the standard library."""
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    lines: list[str] = []
    for para in root.iter(f"{W}p"):
        text = "".join(t.text or "" for t in para.iter(f"{W}t")).strip()
        if not text:
            continue
        style = para.find(f"{W}pPr/{W}pStyle")
        val = style.get(f"{W}val", "") if style is not None else ""
        level = re.match(r"(?i)heading\s*(\d)", val)
        if level:
            lines.append(f"{'#' * int(level.group(1))} {text}")
        elif val.lower() == "title":
            lines.append(f"# {text}")
        elif para.find(f"{W}pPr/{W}numPr") is not None or val.lower().startswith("list"):
            lines.append(f"- {text}")
        else:
            lines.append(text)
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def svg_labels(path: Path) -> list[str]:
    root = ET.parse(path).getroot()
    labels = []
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] == "text":
            text = " ".join("".join(el.itertext()).split())
            if text:
                labels.append(text)
    return labels


def _run(cmd: list[str], timeout: int = 30) -> bool:
    try:
        return subprocess.run(cmd, capture_output=True, timeout=timeout).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def rasterise_svg(src: Path, dest: Path) -> bool:
    if shutil.which("rsvg-convert"):
        return _run(["rsvg-convert", "-w", "2000", "-o", str(dest), str(src)])
    if shutil.which("qlmanage"):
        if _run(["qlmanage", "-t", "-s", "2000", "-o", str(dest.parent), str(src)]):
            produced = dest.parent / f"{src.name}.png"
            if produced.exists():
                produced.replace(dest)
                return True
    return False


def heic_to_jpeg(src: Path, dest: Path) -> bool:
    return bool(shutil.which("sips")) and _run(
        ["sips", "-s", "format", "jpeg", str(src), "--out", str(dest)]
    )


def shared_standards(folder: Path) -> list[Path]:
    """Standards for every project, from sources/design-docs/. The README there is ours, not a standard."""
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in (".md", ".txt") and p.stem.lower() != "readme")


def ingest(project: Path, dry_run: bool = False, shared: Path | None = None) -> IngestResult:
    """Classify the project's inputs. `shared` is the folder of standards that apply to every project."""
    inputs = project / "inputs"
    derived_dir = inputs / "derived"
    manifest_path = inputs / "manifest.yaml"
    previous = {}
    if manifest_path.exists():
        data = yaml.safe_load(manifest_path.read_text()) or {}
        previous = {e["file"]: e for e in data.get("files", [])}

    result = IngestResult()
    seen = set()
    for path in sorted(p for p in inputs.rglob("*") if p.is_file()):
        rel = path.relative_to(inputs)
        if rel.parts[0] == "derived" or path.name in SKIP:
            continue
        key = rel.as_posix()
        seen.add(key)
        role = classify(rel)
        if role is None:
            hint = HINTS.get(path.suffix.lower(), "see docs/inputs.md for supported formats")
            result.unsupported.append((key, hint))
            continue
        entry = {"file": key, "role": role, "derived": []}
        if key in previous:  # keep user-edited fields
            entry.update({k: v for k, v in previous[key].items() if k not in ("derived", "status")})
        entry["status"] = "present"

        ext = path.suffix.lower()
        stem = derived_dir / rel.with_suffix("").as_posix().replace("/", "__")
        if ext == ".docx":
            out = stem.with_suffix(".md")
            if not dry_run:
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(docx_to_markdown(path))
            entry["derived"].append(out.relative_to(inputs).as_posix())
        elif ext == ".svg":
            labels = stem.with_name(stem.name + ".labels.txt")
            png = stem.with_suffix(".png")
            if not dry_run:
                labels.parent.mkdir(parents=True, exist_ok=True)
                labels.write_text("\n".join(svg_labels(path)) + "\n")
            entry["derived"].append(labels.relative_to(inputs).as_posix())
            if dry_run or rasterise_svg(path, png):
                entry["derived"].append(png.relative_to(inputs).as_posix())
            else:
                result.warnings.append(f"{key}: no SVG rasteriser (install librsvg); PNG skipped")
        elif ext == ".heic":
            jpg = stem.with_suffix(".jpg")
            if not dry_run:
                jpg.parent.mkdir(parents=True, exist_ok=True)
            if dry_run or heic_to_jpeg(path, jpg):
                entry["derived"].append(jpg.relative_to(inputs).as_posix())
            else:
                result.warnings.append(f"{key}: no HEIC converter (macOS sips); export as JPEG")
        if role == "plan-markup" and "legend" not in entry:
            entry["legend"] = "UNCONFIRMED — ask the user what each colour/symbol means"
        result.entries.append(entry)
        result.derived += entry["derived"]

    for path in shared_standards(shared) if shared else []:
        key = f"{shared.parent.name}/{shared.name}/{path.name}"  # relative to the repository, not to inputs/
        seen.add(key)
        entry = {"file": key, "role": "design-standards", "shared": True, "derived": []}
        entry.update({k: v for k, v in previous.get(key, {}).items() if k not in ("derived", "status")})
        result.entries.append({**entry, "status": "present"})

    for key, old in previous.items():
        if key not in seen and old.get("shared"):
            continue  # removed from the shared folder: nothing is missing from this project
        if key not in seen:
            result.missing.append(key)
            result.entries.append({**old, "status": "missing"})

    if not dry_run:
        manifest_path.write_text(
            "# Generated by `reno inputs`. Edit roles/legend freely; re-running keeps your edits.\n"
            + yaml.safe_dump({"files": result.entries}, sort_keys=False, allow_unicode=True)
        )
    return result
