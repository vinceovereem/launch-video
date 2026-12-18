from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_guides_require_real_footage_beats_and_the_three_folders():
    readme = _text("README.md")
    skill = _text("SKILL.md")
    style = _text("references/style-guide.md")
    script = _text("references/script-and-shots-template.md")
    music = _text("references/music-catalog.md")
    for doc in (readme, skill, style):
        assert "raw-videos" in doc
        assert "final-video" in doc
        assert "snap-to-beats" in doc or "snap" in doc
    assert "YouTube" in readme and "Audio Library" in readme
    assert "YouTube" in skill and "audiolibrary" in skill
    assert "FreePD" in music and "Pixabay" in music
    assert "YouTube Audio Library" in music or "youtube.com/audiolibrary" in music
    assert "real" in style.lower() and "footage" in style.lower()
    assert "AI-generated" in style or "AI-generated" in skill
    for doc in (readme, skill, style, script, music):
        low = doc.lower()
        assert "runway" not in low
        assert "midjourney" not in low
        assert "vcents" not in low
        assert "paid generation" not in low
    assert (ROOT / "assets" / "style-reference-sheet.jpg").is_file()
    assert (ROOT / "raw-videos" / "README.md").is_file()
    assert (ROOT / "final-video" / "README.md").is_file()
    assert (ROOT / "references" / "links.md").is_file()


def test_skill_is_linked_for_claude_and_cursor_and_asks_with_a_todo_list():
    skill = _text("SKILL.md")
    for rel in (".claude/skills/launch-video-maker/SKILL.md", ".cursor/skills/launch-video-maker/SKILL.md"):
        assert _text(rel) == skill
    assert "to-do list" in skill.lower()
    assert "AskUserQuestion" in skill
    for guide in ("voice-guide", "footage-guide", "setup", "field-notes"):
        assert f"references/{guide}.md" in skill
        assert (ROOT / "references" / f"{guide}.md").is_file()
