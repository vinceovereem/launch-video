"""Labelled contact sheet of 16:9 and 9:16 frames."""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageDraw

from launch_video.config import Project, load_shots
from launch_video.ffmpeg import require_ffmpeg, run
from launch_video.fonts import load_font


def _beats(project: Project, duration: float) -> list[tuple[str, float]]:
    custom = project.data.get("contact_sheet")
    if custom:
        return [(item.get("label") or f"{item['t']:.2f}", float(item["t"])) for item in custom]
    shots = load_shots(project)
    beats = []
    for shot in shots:
        t = (float(shot["t0"]) + float(shot["t1"])) / 2
        t = min(t, max(0.0, duration - 0.08))
        beats.append((str(shot.get("id")), t))
    return beats[:12]


def _grab(src: Path, t: float, dest: Path, w: int, h: int) -> None:
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-ss", f"{max(0.0, t):.3f}", "-i", str(src),
        "-vf", f"scale={w}:{h}", "-frames:v", "1", str(dest),
    ])


def contact_sheet(project: Project, video_16: Path | None = None, video_9: Path | None = None) -> Path:
    require_ffmpeg()
    v16 = video_16 or project.out_16
    v9 = video_9 or project.out_9
    if not v16.is_file() or not v9.is_file():
        raise FileNotFoundError(
            "Contact sheet needs both exports. Render 16x9 and 9x16 first "
            f"({v16.name}, {v9.name})."
        )
    from launch_video.ffmpeg import probe_video
    duration = probe_video(v16).get("duration") or project.duration_hint() or 1.0
    beats = _beats(project, float(duration))
    cols = 4 if len(beats) >= 4 else max(1, len(beats))
    tw16, th16 = 320, 180
    tw9, th9 = 180, 320
    pad = 10
    label_h = 28
    header_h = 72
    rows = (len(beats) + cols - 1) // cols
    cell_w = max(tw16, tw9) + pad * 2
    cell_h = th16 + th9 + label_h + pad * 3
    width = cols * cell_w + pad
    height = header_h + rows * cell_h + pad
    sheet = Image.new("RGB", (width, height), (16, 16, 16))
    draw = ImageDraw.Draw(sheet)
    font_h = load_font(22, project.brand.font, 650)
    font_l = load_font(14, project.brand.font, 500)
    draw.text((pad * 2, 16), f"{project.brand.name}  ·  16:9 on top, 9:16 below", font=font_h, fill=(235, 235, 235))
    draw.text(
        (pad * 2, 44),
        f"{float(duration):.2f}s  ·  {project.fps} fps  ·  real footage, words on the voice, cuts on the beat",
        font=font_l,
        fill=(170, 170, 170),
    )
    tmp = project.final_dir / ".work-sheet"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    try:
        for i, (label, t) in enumerate(beats):
            r, c = divmod(i, cols)
            x0 = pad + c * cell_w
            y0 = header_h + r * cell_h
            p16 = tmp / f"16_{i:02d}.jpg"
            p9 = tmp / f"9_{i:02d}.jpg"
            safe_t = min(t, max(0.0, float(duration) - 0.05))
            _grab(v16, safe_t, p16, tw16, th16)
            _grab(v9, safe_t, p9, tw9, th9)
            a = Image.open(p16)
            b = Image.open(p9)
            sheet.paste(a, (x0 + (cell_w - tw16) // 2, y0 + pad))
            sheet.paste(b, (x0 + (cell_w - tw9) // 2, y0 + pad + th16 + pad))
            draw.text(
                (x0 + pad, y0 + pad + th16 + pad + th9 + 4),
                f"{safe_t:.2f}s  {label}",
                font=font_l,
                fill=(220, 220, 220),
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    project.contact_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(project.contact_path, "PNG", optimize=True)
    return project.contact_path
