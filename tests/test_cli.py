import shutil

import pytest

from reno.cli import main

from conftest import EXAMPLE


@pytest.fixture
def project(tmp_path):
    dest = tmp_path / "house"
    shutil.copytree(EXAMPLE, dest, ignore=shutil.ignore_patterns("presentation"))
    return dest


def run(capsys, *argv):
    code = main([str(a) for a in argv])
    return code, capsys.readouterr().err


def test_subfolder_points_to_project_root(project, capsys):
    code, err = run(capsys, "present", project / "design")
    assert code == 1
    assert "folder inside a project" in err
    assert f"uv run reno present {project}" in err


def test_file_points_to_project_root(project, capsys):
    (project / "design" / "presentation.yaml").write_text("title: x\n")
    code, err = run(capsys, "present", project / "design" / "presentation.yaml")
    assert code == 1 and "is a file" in err and str(project) in err


def test_missing_folder_explains_where_it_looked(tmp_path, capsys):
    code, err = run(capsys, "validate", tmp_path / "nope")
    assert code == 1
    assert "project folder not found" in err and "looked in" in err


def test_bare_name_suggests_projects_dir(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    code, err = run(capsys, "validate", "example")
    assert code == 1 and "did you mean" in err and "projects/example" in err


def test_unknown_option_lists_available(project, capsys):
    (project / "design" / "plan-option-2.yaml").write_text((project / "plan.yaml").read_text())
    code, err = run(capsys, "render", project, "--option", "99")
    assert code == 1 and "options in this project: 2" in err


def test_missing_presentation_yaml_names_stage_and_alternatives(project, capsys):
    (project / "design" / "presentation.yaml").unlink(missing_ok=True)
    (project / "design" / "presentation-old.yaml").write_text("title: x\n")
    code, err = run(capsys, "present", project)
    assert code == 1
    assert "design/presentation.yaml does not exist" in err
    assert "presentation-old.yaml" in err and "docs/presentation.md" in err


def test_presentation_missing_plan_file(project, capsys):
    (project / "design" / "presentation.yaml").write_text("base_plan: design/nope.yaml\n")
    code, err = run(capsys, "present", project)
    assert code == 1 and "refers to a file that does not exist" in err and "nope.yaml" in err


def test_valid_project_still_works(project, capsys):
    assert main(["validate", str(project)]) == 0


def test_neighbour_project_via_dotdot_is_not_nested(project, capsys, monkeypatch):
    neighbour = project.parent / "neighbour"
    neighbour.mkdir()
    (neighbour / "plan.yaml").write_text((project / "plan.yaml").read_text())
    monkeypatch.chdir(project)
    code, err = run(capsys, "validate", f"../{neighbour.name}")
    assert code == 0, err


def test_help_names_commands_without_a_project_folder(capsys):
    with pytest.raises(SystemExit):
        main(["-h"])
    out = capsys.readouterr().out
    assert "every command except `new`, `running-costs` and `sources` takes the project folder" in out
