import shutil

from reno import projects
from reno.cli import main

from conftest import EXAMPLE


def make_folder(tmp_path):
    folder = tmp_path / "projects"
    shutil.copytree(EXAMPLE, folder / "house", ignore=shutil.ignore_patterns("presentation"))
    (folder / "bare").mkdir()
    (folder / "bare" / "plan.yaml").write_text("{}\n")
    (folder / "not-a-project").mkdir()
    (folder / "gone").symlink_to(tmp_path / "missing")
    return folder


def test_discover_finds_projects_and_flags_broken_links(tmp_path):
    found = {p["name"]: p for p in projects.discover(make_folder(tmp_path))}
    assert sorted(found) == ["bare", "gone", "house"]
    assert found["gone"]["error"].startswith("unreadable: symlink to")
    assert found["bare"]["status"] is None
    assert found["house"]["status"]["state"] == "survey"


def test_summarise_counts_stages():
    status = {"state": "x", "stages": [{"id": "a", "status": "done"}, {"id": "b", "status": "blocked"},
                                       {"id": "c", "status": "in-progress"}]}
    s = projects.summarise(status)
    assert (s["done"], s["total"], s["blocked"], s["in_progress"], s["next"]) == (1, 3, ["b"], ["c"], "b")
    assert projects.summarise({"stages": [{"id": "a", "status": "done"}]})["next"] == "complete"
    assert projects.summarise(None)["state"] == "no status.yaml"


def test_list_and_summary(tmp_path, capsys):
    folder = make_folder(tmp_path)
    assert main(["list", "--path", str(folder)]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in out] == ["bare", "gone", "house"]
    assert "survey" in out[2] and "no status.yaml" in out[0]
    assert main(["summary", "--path", str(folder)]) == 0
    out = capsys.readouterr().out
    assert "2/8" in out and "unreadable" in out


def test_show_checks_outputs(tmp_path, capsys):
    folder = make_folder(tmp_path)
    assert main(["show", "house", "--path", str(folder)]) == 0
    out = capsys.readouterr().out
    assert "✓ plan.yaml" in out and "survey/summary.md  (missing)" in out
    assert "next: survey" in out


def test_show_accepts_a_path(tmp_path, capsys):
    folder = make_folder(tmp_path)
    assert main(["show", str(folder / "house"), "--path", str(tmp_path / "elsewhere")]) == 0


def test_show_unknown_lists_projects(tmp_path, capsys):
    folder = make_folder(tmp_path)
    assert main(["show", "nope", "--path", str(folder)]) == 1
    err = capsys.readouterr().err
    assert "no project 'nope'" in err and "bare, house" in err


def test_missing_folder(tmp_path, capsys):
    assert main(["list", "--path", str(tmp_path / "nope")]) == 1
    assert "--path" in capsys.readouterr().err


def test_default_path_is_the_projects_dir(tmp_path, capsys, monkeypatch):
    import reno.cli
    monkeypatch.setattr(reno.cli, "PROJECTS_DIR", make_folder(tmp_path))
    assert main(["list"]) == 0
    assert "house" in capsys.readouterr().out
