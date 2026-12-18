import json
from pathlib import Path

from launch_video.cli import main


def test_init_scaffolds_json_and_three_folders(tmp_path: Path):
    project = tmp_path / "film"
    assert main(["init", str(project), "--name", "Northwind"]) == 0
    for name in ("project.json", "shot-list.json", "music-edit-points.json"):
        assert (project / name).is_file()
    for folder in ("references", "raw-videos", "final-video"):
        assert (project / folder).is_dir()
        assert (project / folder / "README.md").is_file()
    assert (project / "references" / "links.md").is_file()
    data = json.loads((project / "project.json").read_text())
    assert data["project"]["name"] == "northwind"
    assert data["project"]["fps"] == 24
    assert data["paths"]["raw"] == "raw-videos"
    assert data["paths"]["final"] == "final-video"
    assert data["footage_policy"] == "real-only"
    assert data["outputs"]["16x9"].startswith("final-video/")
    shots = json.loads((project / "shot-list.json").read_text())
    assert any(s["kind"] == "template" and s["template"] == "chat" for s in shots)
    points = json.loads((project / "music-edit-points.json").read_text())
    assert points["segments"][0]["dest"] == 0.0
    assert "beats" in points
    # Second init refuses to clobber.
    assert main(["init", str(project)]) == 1


def test_rights_notice_is_after_the_choice_and_names_free_libraries(capsys):
    assert main(["rights-notice"]) == 0
    text = capsys.readouterr().out
    assert "YouTube" in text and "Audio Library" in text
    assert "Content ID" in text
    assert "FreePD" in text
    assert "Pixabay" in text
    assert "creative fit first" in text.lower() or "Creative fit" in text
