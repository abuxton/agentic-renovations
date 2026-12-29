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


def test_bare_name_found_in_projects_dir_from_anywhere(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    code, err = run(capsys, "validate", "example")
    assert code == 0, err


def test_bare_name_found_in_path(project, capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    code, err = run(capsys, "validate", "house", "--path", project.parent)
    assert code == 0, err


def test_dot_is_still_the_current_folder(project, capsys, monkeypatch):
    monkeypatch.chdir(project)
    code, err = run(capsys, "validate", ".")
    assert code == 0, err


def test_unknown_name_points_to_list(capsys, tmp_path):
    code, err = run(capsys, "validate", "nope", "--path", tmp_path)
    assert code == 1 and "no project 'nope'" in err and "reno list" in err and "RENO_PROJECTS" in err


def test_reno_projects_env_sets_default(tmp_path, monkeypatch):
    import importlib
    import reno.paths
    monkeypatch.setenv("RENO_PROJECTS", str(tmp_path))
    assert importlib.reload(reno.paths).PROJECTS_DIR == tmp_path
    monkeypatch.delenv("RENO_PROJECTS")
    importlib.reload(reno.paths)


def test_new_takes_path(capsys, tmp_path):
    assert main(["new", "my-house", "--path", str(tmp_path)]) == 0
    assert (tmp_path / "my-house" / "status.yaml").is_file()
    code, err = run(capsys, "status", "my-house", "--path", tmp_path)
    assert code == 0, err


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
    assert "except `running-costs` and `sources` takes --path DIR" in out
    assert "never a sub-folder or a file" in out


def test_help_lists_every_command_in_order(capsys):
    from reno.cli import build_parser
    sub = next(a for a in build_parser()._actions if a.dest == "command")
    names = list(sub.choices)
    with pytest.raises(SystemExit):
        main(["-h"])
    out = capsys.readouterr().out
    listed = [line.split()[0] for line in out.split("positional arguments:")[1].split("options:")[0].splitlines()
              if line.startswith("    ") and not line.startswith("     ")]
    assert listed == sorted(names)
    examples = [line.split()[3] for line in out.split("examples")[1].splitlines() if line.startswith("  uv run reno ")]
    assert set(examples) == set(names) and examples == sorted(examples)


def test_stand_alone_build_reads_standards_beside_the_projects_folder(tmp_path, monkeypatch):
    import importlib
    import sys

    import reno.paths

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "bundle"), raising=False)
    monkeypatch.setenv("RENO_PROJECTS", str(tmp_path / "repo" / "projects"))
    try:
        assert importlib.reload(reno.paths).SHARED_STANDARDS_DIR == tmp_path / "repo" / "sources" / "design-docs"
    finally:
        monkeypatch.undo()
        importlib.reload(reno.paths)
