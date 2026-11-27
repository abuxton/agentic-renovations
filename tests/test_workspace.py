from reno.cli import main
from reno.workspace import scaffold


def test_scaffold_is_idempotent(tmp_path):
    first = scaffold("kitchen-reno", tmp_path)
    assert (tmp_path / "kitchen-reno" / "brief.md").exists()
    assert "kitchen-reno" in (tmp_path / "kitchen-reno" / "status.yaml").read_text()
    assert first
    assert scaffold("kitchen-reno", tmp_path) == []


def test_scaffold_never_overwrites(tmp_path):
    scaffold("p", tmp_path)
    brief = tmp_path / "p" / "brief.md"
    brief.write_text("edited")
    scaffold("p", tmp_path)
    assert brief.read_text() == "edited"


def test_dry_run_writes_nothing(tmp_path):
    assert scaffold("p", tmp_path, dry_run=True)
    assert not (tmp_path / "p").exists()


def test_cli_rejects_bad_name(tmp_path):
    assert main(["new", "Bad Name", "--projects-dir", str(tmp_path)]) == 2


def test_cli_model_writes_all_formats(tmp_path, example_plan):
    import shutil
    from pathlib import Path

    project = tmp_path / "example"
    shutil.copytree(Path(__file__).resolve().parents[1] / "projects" / "example", project)
    assert main(["model", str(project), "--format", "all"]) == 0
    for ext in (".gltf", ".obj", ".mtl"):
        assert (project / f"plan{ext}").exists()


def test_cli_model_single_level(tmp_path):
    import shutil
    from pathlib import Path

    project = tmp_path / "example"
    shutil.copytree(Path(__file__).resolve().parents[1] / "projects" / "example", project)
    assert main(["model", str(project), "--level", "ground", "--preview"]) == 0
    assert (project / "plan-ground.gltf").exists() and (project / "plan-ground-3d.svg").exists()
    assert main(["model", str(project), "--level", "attic"]) == 2
