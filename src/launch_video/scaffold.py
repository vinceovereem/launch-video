"""New-project scaffold: three folders and the JSON the engine reads."""

from __future__ import annotations

import json
from pathlib import Path

from launch_video.config import save_json

REFERENCES_README = """\
# References

Put real reference videos, stills, and links here. This folder is for looking,
not for generated pictures.

- `links.md` — pages and clips you want the cut to learn from
- The method itself (style, script shape, song list) ships with the
  `launch-video` repository under its own `references/` directory
"""

LINKS_MD = """\
# Reference links

Add what you actually want the film to feel like. Real pages and real videos
only — no AI-generated images or clips.

## Visual

- Style sheet that ships with the tool: `assets/style-reference-sheet.jpg`
  in the launch-video repository (black-and-white struggle, hard colour
  switch, giant word cards, kinetic product beats, end card).
- 

## Songs under consideration

Pick for creative fit first. Royalties are a separate conversation after you
choose — run `launch-video rights-notice`.

- 

## Footage to chase

Real stock, real product UI, or footage you shot. Note the licence.

- 
"""

RAW_README = """\
# Raw videos

Everything the film is made from lives here:

- real video clips and photographs (stock you have a licence for, or footage you shot)
- real product screenshots and screen recordings
- voiceover takes (`vo-raw.wav`) and the cleaned read (`vo-clean.wav`)
- the music file, the edited bed (`music-bed.wav`), and the ducked mix (`mix.wav`)

Do not put AI-generated images or AI-generated video here. Kinetic type,
chat bubbles, feature cards, and the end card are drawn by the engine.
"""

FINAL_README = """\
# Final video

`launch-video render` and `launch-video build` write the exports here:

- `*-16x9.mp4` — 1920×1080
- `*-9x16.mp4` — 1080×1920
- `contact-sheet.png` — labelled frames of both aspects

Render work files stay in `.work/` and can be deleted.
"""


def _project_json(name: str) -> dict:
    slug = name.strip().lower().replace(" ", "-") or "launch"
    return {
        "project": {
            "name": slug,
            "website": "https://example.com",
            "duration_s": 75.0,
            "fps": 24,
            "exports": ["16x9", "9x16"],
        },
        "paths": {
            "raw": "raw-videos",
            "references": "references",
            "final": "final-video",
        },
        "footage_policy": "real-only",
        "brand": {
            "name": "Your Product",
            "colors": {
                "accent": "#3D7A6A",
                "text": "#EBEBEB",
                "dark": "#1B1B1B",
                "background": "#0A0C0C",
                "canvas": "#F3F1EC",
            },
            "logo": "raw-videos/logo.png",
            "font": "Inter",
            "tagline": "one line, in the brand voice.",
            "cta": "Try it",
            "url_on_end_card": "example.com",
        },
        "voiceover": {
            "file": "raw-videos/vo-clean.wav",
            "timings": "raw-videos/vo-timings.json",
            "takes": "raw-videos/vo-takes.json",
            "natural_unpolished": True,
            "turning_word": "simple",
        },
        "music": {
            "title": "",
            "artist": "",
            "file": "raw-videos/music.wav",
            "edit_points": "music-edit-points.json",
            "bed": "raw-videos/music-bed.wav",
            "mix": "raw-videos/mix.wav",
        },
        "style": {
            "bw_until_turning_line": True,
            "hard_colour_switch": True,
            "grain": "noise=alls=5:allf=t",
            "vignette": "vignette=PI/3.6",
            "word_case": "lower",
        },
        "encode": {"preset": "veryfast", "crf": 20},
        "script": [
            {"id": "past", "act": 1, "text": "how it used to be.", "keys": ["used"]},
            {"id": "gap_heavy", "kind": "gap", "duration": 4.0},
            {"id": "turn", "act": 2, "text": "what if the hard part was just simple?", "keys": ["simple"]},
        ],
        "shots": "shot-list.json",
        "contact_sheet": [],
        "outputs": {
            "16x9": f"final-video/{slug}-16x9.mp4",
            "9x16": f"final-video/{slug}-9x16.mp4",
            "contact_sheet": "final-video/contact-sheet.png",
        },
    }


def _shots() -> list[dict]:
    return [
        {
            "id": "past",
            "t0": 0.0,
            "t1": 8.0,
            "kind": "stock",
            "grade": "bw",
            "src": "raw-videos/opening.mp4",
            "src9": None,
            "take": "past",
            "ss": 0.0,
            "bias": "c",
            "loop": True,
            "zoom": 1.08,
            "typography": "normal",
            "cv": None,
        },
        {
            "id": "chaos",
            "t0": 8.0,
            "t1": 12.0,
            "kind": "stock",
            "grade": "bw",
            "src": "raw-videos/chaos.mp4",
            "take": None,
            "ss": 0.0,
            "bias": "c",
            "loop": True,
            "typography": "none",
        },
        {
            "id": "turn",
            "t0": 12.0,
            "t1": 18.0,
            "kind": "template",
            "template": "solid",
            "fill": "#0A0C0C",
            "grade": "clean",
            "take": "turn",
            "typography": "card",
            "strike": [],
        },
        {
            "id": "product",
            "t0": 18.0,
            "t1": 28.0,
            "kind": "template",
            "template": "chat",
            "grade": "clean",
            "typography": "top",
            "take": "product",
            "messages": [
                {"side": "in", "text": "what if this was one message?", "appear": 0.15},
                {"side": "out", "text": "it is.", "appear": 0.7},
            ],
        },
        {
            "id": "features",
            "t0": 28.0,
            "t1": 36.0,
            "kind": "template",
            "template": "features",
            "grade": "clean",
            "typography": "none",
            "cards": [
                {"title": "type it.", "kind": "text", "body": "one line", "appear": 0.1},
                {"title": "snap it.", "kind": "photo", "appear": 0.35},
                {"title": "say it.", "kind": "voice", "appear": 0.6},
            ],
        },
        {
            "id": "endcard",
            "t0": 36.0,
            "t1": 42.0,
            "kind": "template",
            "template": "endcard",
            "grade": "clean",
            "typography": "none",
        },
    ]


def _edit_points() -> dict:
    return {
        "source": "raw-videos/music.wav",
        "licence": "",
        "duration": 75.0,
        "hit_src": 0.0,
        "hit_dest": 8.0,
        "drop_dest": 18.0,
        "segments": [
            {"name": "quiet_open", "dest": 0.0, "src": 0.0, "until": 18.0, "xfade_in": 0.0},
            {"name": "lift", "dest": 18.0, "src": 18.0, "until": 75.0, "xfade_in": 0.9},
        ],
        "gaps": {
            "intro": [0.0, 1.0],
            "heavy": [8.0, 12.0],
            "endcard": [69.0, 75.0],
        },
        "tempo_bpm": None,
        "beats": [],
        "downbeats": [],
        "arc": [],
    }


def write_folders(root: Path) -> None:
    refs = root / "references"
    raw = root / "raw-videos"
    final = root / "final-video"
    for folder in (refs, raw, final):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".gitkeep").touch()
    if not (refs / "README.md").exists():
        (refs / "README.md").write_text(REFERENCES_README, encoding="utf-8")
    if not (refs / "links.md").exists():
        (refs / "links.md").write_text(LINKS_MD, encoding="utf-8")
    if not (raw / "README.md").exists():
        (raw / "README.md").write_text(RAW_README, encoding="utf-8")
    if not (final / "README.md").exists():
        (final / "README.md").write_text(FINAL_README, encoding="utf-8")


def init_project(directory: str | Path, name: str | None = None, force: bool = False) -> Path:
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    write_folders(root)
    project_path = root / "project.json"
    if project_path.exists() and not force:
        raise FileExistsError(f"{project_path} already exists. Pass --force to replace the JSON templates.")
    label = name or root.name or "launch"
    save_json(project_path, _project_json(label))
    save_json(root / "shot-list.json", _shots())
    save_json(root / "music-edit-points.json", _edit_points())
    return root


def dump_placeholder_takes(root: Path) -> None:
    """Optional takes file. Not written by init; assemble-vo documents the shape."""
    payload = {
        "raw": "raw-videos/vo-raw.wav",
        "pad": 0.4,
        "turning_word": "simple",
        "takes": [
            {
                "id": "past",
                "kind": "speech",
                "text": "how it used to be.",
                "raw": [0.5, 2.0],
                "breath": 0.35,
                "keys": ["used"],
            },
            {"id": "gap_heavy", "kind": "gap", "duration": 4.0, "label": "MUSIC ONLY — heaviest"},
            {
                "id": "turn",
                "kind": "speech",
                "text": "what if the hard part was just simple?",
                "raw": [8.0, 11.0],
                "breath": 0.3,
                "keys": ["simple"],
            },
        ],
    }
    (root / "raw-videos").mkdir(parents=True, exist_ok=True)
    (root / "raw-videos" / "vo-takes.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
