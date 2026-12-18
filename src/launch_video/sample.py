"""Synthetic Acme Desk fixture for tests.

The pictures are ffmpeg colour plates and Pillow drawings, not photographs
and not model-generated images. A real project must set footage_policy to
real-only and use real footage. This builder exists so pytest can run without
downloads.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from launch_video.audio import write_wav
from launch_video.config import save_json
from launch_video.ffmpeg import require_ffmpeg, run
from launch_video.scaffold import write_folders

DURATION = 3.2
FPS = 24
SR = 48000


def _tone(seconds: float, freq: float, amp: float, bpm: float | None = 120.0) -> np.ndarray:
    n = int(round(seconds * SR))
    t = np.arange(n, dtype=np.float32) / SR
    audio = (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    if bpm:
        period = 60.0 / bpm
        click_n = int(0.018 * SR)
        env = np.linspace(1.0, 0.0, click_n, dtype=np.float32)
        carrier = np.sin(2 * np.pi * 1500 * np.arange(click_n) / SR).astype(np.float32)
        i = 0
        tt = 0.0
        while tt < seconds - 0.01:
            start = int(tt * SR)
            if start >= n:
                break
            gain = 0.9 if i % 4 == 0 else 0.5
            chunk = gain * carrier * env
            stop = min(n, start + click_n)
            audio[start:stop] += chunk[: stop - start]
            tt += period
            i += 1
    return np.clip(audio, -0.98, 0.98)


def _color_clip(path: Path, color: str, seconds: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c={color}:s=640x360:r={FPS}:d={seconds:.2f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-an", str(path),
    ])


def _logo(path: Path) -> None:
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([16, 16, 240, 240], radius=48, fill=(61, 122, 106, 255))
    d.rectangle([78, 72, 178, 96], fill=(243, 241, 236, 255))
    d.rectangle([78, 116, 150, 136], fill=(243, 241, 236, 255))
    d.rectangle([78, 156, 130, 176], fill=(243, 241, 236, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def build_sample(dest: str | Path) -> Path:
    """Write the Acme Desk sample project, including tiny synthetic media."""
    require_ffmpeg()
    root = Path(dest).resolve()
    root.mkdir(parents=True, exist_ok=True)
    write_folders(root)
    (root / "references" / "links.md").write_text(
        "# Acme Desk references\n\n"
        "Test fixture. Replace these notes with real reference links.\n"
        "Visual form: black-and-white struggle, hard colour switch, word cards, kinetic UI, end card.\n",
        encoding="utf-8",
    )
    raw = root / "raw-videos"
    _color_clip(raw / "desk.mp4", "0x8A8680", 1.2)
    _logo(raw / "logo.png")
    tone = _tone(6.0, 196.0, 0.28, bpm=120.0)
    write_wav(raw / "music.wav", np.stack([tone, tone], axis=1), SR)
    # Bursts where the words sit, so the mix has a voice track. Not a performance.
    voice = np.zeros(int(DURATION * SR), dtype=np.float32)
    # Short bursts where the words sit, so the voice is visible on a meter.
    bursts = [(0.12, 0.52), (1.10, 2.02), (2.12, 2.42)]
    rng = np.random.default_rng(3)
    for a, b in bursts:
        sa, sb = int(a * SR), int(b * SR)
        voice[sa:sb] += rng.normal(0, 0.08, sb - sa).astype(np.float32)
    write_wav(raw / "vo-clean.wav", voice, SR)

    save_json(root / "project.json", {
        "project": {
            "name": "acme-desk",
            "website": "https://acmedesk.example",
            "duration_s": DURATION,
            "fps": FPS,
            "exports": ["16x9", "9x16"],
        },
        "paths": {"raw": "raw-videos", "references": "references", "final": "final-video"},
        "footage_policy": "synthetic-test",
        "brand": {
            "name": "Acme Desk",
            "colors": {
                "accent": "#3D7A6A",
                "text": "#EBEBEB",
                "dark": "#1C2422",
                "background": "#101211",
                "canvas": "#F3F1EC",
            },
            "logo": "raw-videos/logo.png",
            "font": "Inter",
            "tagline": "a calmer desk.",
            "cta": "Start free",
            "url_on_end_card": "acmedesk.example",
        },
        "voiceover": {
            "file": "raw-videos/vo-clean.wav",
            "timings": "raw-videos/vo-timings.json",
            "takes": "raw-videos/vo-takes.json",
            "natural_unpolished": True,
            "turning_word": "not",
            "drop_at": 1.55,
        },
        "music": {
            "title": "synthetic tone",
            "artist": "test fixture",
            "file": "raw-videos/music.wav",
            "edit_points": "music-edit-points.json",
            "bed": "raw-videos/music-bed.wav",
            "mix": "raw-videos/mix.wav",
            "licence": "generated for tests",
        },
        "style": {
            "bw_until_turning_line": True,
            "hard_colour_switch": True,
            "word_case": "lower",
        },
        "encode": {"preset": "ultrafast", "crf": 30},
        "script": [
            {"id": "past", "act": 1, "text": "notes piled up.", "keys": ["notes"]},
            {"id": "gap_heavy", "kind": "gap", "duration": 0.5},
            {"id": "turn", "act": 2, "text": "what if work was not one more app?", "keys": ["not", "app"]},
            {"id": "product", "act": 3, "text": "type it.", "keys": ["type"]},
        ],
        "shots": "shot-list.json",
        "contact_sheet": [
            {"label": "struggle", "t": 0.3},
            {"label": "word card", "t": 1.3},
            {"label": "colour switch", "t": 1.75},
            {"label": "chat", "t": 2.3},
            {"label": "end card", "t": 3.05},
        ],
        "outputs": {
            "16x9": "final-video/acme-desk-16x9.mp4",
            "9x16": "final-video/acme-desk-9x16.mp4",
            "contact_sheet": "final-video/contact-sheet.png",
        },
    })
    save_json(root / "shot-list.json", [
        {
            "id": "past", "t0": 0.0, "t1": 0.55, "kind": "stock", "grade": "bw",
            "src": "raw-videos/desk.mp4", "take": "past", "ss": 0.0, "bias": "c",
            "loop": True, "zoom": 1.04, "typography": "normal", "synthetic": True,
        },
        {
            "id": "chaos", "t0": 0.55, "t1": 1.05, "kind": "template", "template": "calendar",
            "grade": "bw", "typography": "none", "title": "due this week",
        },
        {
            "id": "question", "t0": 1.05, "t1": 1.55, "kind": "template", "template": "solid",
            "fill": "#101211", "grade": "clean", "take": "turn", "typography": "card",
        },
        {
            "id": "payoff", "t0": 1.55, "t1": 2.05, "kind": "template", "template": "solid",
            "fill": "#101211", "grade": "clean", "take": "turn", "typography": "card",
            "strike": ["one", "more", "app"],
        },
        {
            "id": "chat", "t0": 2.05, "t1": 2.55, "kind": "template", "template": "chat",
            "grade": "clean", "typography": "none", "take": "product",
            "messages": [
                {"side": "in", "text": "what if the pile was one list?", "appear": 0.05},
                {"side": "out", "text": "on it.", "appear": 0.28, "voice": True},
            ],
        },
        {
            "id": "features", "t0": 2.55, "t1": 2.90, "kind": "template", "template": "features",
            "grade": "clean", "typography": "none",
            "cards": [
                {"title": "type it.", "kind": "text", "body": "one line", "appear": 0.02},
                {"title": "snap it.", "kind": "photo", "appear": 0.12},
                {"title": "say it.", "kind": "voice", "appear": 0.22},
            ],
        },
        {
            "id": "endcard", "t0": 2.90, "t1": 3.20, "kind": "template", "template": "endcard",
            "grade": "clean", "typography": "none",
        },
    ])
    save_json(root / "music-edit-points.json", {
        "source": "raw-videos/music.wav",
        "licence": "synthetic test tone",
        "duration": DURATION,
        "hit_src": 0.5,
        "hit_dest": 0.7,
        "drop_dest": 1.55,
        "segments": [
            {"name": "open", "dest": 0.0, "src": 0.0, "until": 1.55, "xfade_in": 0.0},
            {"name": "release", "dest": 1.55, "src": 1.55, "until": DURATION, "xfade_in": 0.12},
        ],
        "gaps": {
            "intro": [0.0, 0.12],
            "heavy": [0.55, 1.05],
            "endcard": [2.90, 3.20],
        },
    })
    save_json(raw / "vo-timings.json", {
        "duration": DURATION,
        "drop_at": 1.55,
        "takes": [
            {
                "id": "past", "kind": "speech", "text": "notes piled up.",
                "start": 0.12, "end": 0.52,
                "words": [
                    {"word": "notes", "start": 0.12, "end": 0.28, "key": True},
                    {"word": "piled", "start": 0.28, "end": 0.42, "key": False},
                    {"word": "up.", "start": 0.42, "end": 0.52, "key": False},
                ],
            },
            {"id": "gap_heavy", "kind": "gap", "start": 0.55, "end": 1.05, "text": ""},
            {
                "id": "turn", "kind": "speech", "text": "what if work was not one more app?",
                "start": 1.10, "end": 2.02, "drop_at": 1.55,
                "words": [
                    {"word": "what", "start": 1.10, "end": 1.22},
                    {"word": "if", "start": 1.22, "end": 1.32},
                    {"word": "work", "start": 1.34, "end": 1.46},
                    {"word": "was", "start": 1.46, "end": 1.54},
                    {"word": "not", "start": 1.55, "end": 1.66, "key": True},
                    {"word": "one", "start": 1.68, "end": 1.78, "strike": True, "key": True},
                    {"word": "more", "start": 1.78, "end": 1.90, "strike": True, "key": True},
                    {"word": "app?", "start": 1.90, "end": 2.02, "strike": True, "key": True},
                ],
            },
            {
                "id": "product", "kind": "speech", "text": "type it.",
                "start": 2.12, "end": 2.42,
                "words": [
                    {"word": "type", "start": 2.12, "end": 2.28, "key": True},
                    {"word": "it.", "start": 2.30, "end": 2.42},
                ],
            },
            {"id": "gap_endcard", "kind": "gap", "start": 2.90, "end": 3.20, "text": ""},
        ],
    })
    return root
