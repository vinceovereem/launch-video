"""Render 16:9 and 9:16 films from a shot list."""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

from launch_video.beats import snap_shots
from launch_video.config import ASPECTS, Project, hex_ffmpeg, load_shots, load_timings, save_json, words_of
from launch_video.ffmpeg import FFmpegError, probe_video, require_ffmpeg, run
from launch_video.fonts import load_font
from launch_video.graphics import (
    glyph_from_word,
    render_detection_box,
    render_end_card,
    render_phrase_stable,
    type_layout,
)
from launch_video.templates import render_calendar_frame, render_chat_frame, render_features_frame

REAL_KINDS = {"stock", "clip", "still", "sunrise"}
TEMPLATES = {"solid", "wordcard", "chat", "features", "calendar", "endcard"}

_AI_HINTS = ("midjourney", "runway", "stable-diffusion", "dall-e", "sora", "kling", "luma-ai", "ai-gen", "generated-video")


def grade_filter(project: Project, grade: str) -> str:
    style = project.data.get("style") or {}
    grain = style.get("grain") or "noise=alls=5:allf=t"
    vignette = style.get("vignette") or "vignette=PI/3.6"
    if grade == "bw":
        return f"hue=s=0,eq=contrast=1.10:brightness=0.015,{grain},{vignette}"
    if grade == "sunrise":
        return "eq=contrast=1.07:brightness=0.018:saturation=1.08,noise=alls=4:allf=t,vignette=PI/4"
    if grade == "clean":
        return "noise=alls=3:allf=t"
    if grade == "none":
        return "null"
    return f"eq=contrast=1.05:saturation=1.06:brightness=0.01,{grain},{vignette}"


def _even(n: int) -> int:
    n = int(n)
    return n if n % 2 == 0 else n + 1


def cover_vf(w: int, h: int, zoom: float, dur: float, bias: str) -> str:
    zoom = max(1.0, float(zoom))
    zw, zh = _even(w * zoom), _even(h * zoom)
    if bias == "r":
        x = f"(in_w-{w})*(0.72+0.28*t/{dur:.4f})"
    else:
        x = f"(in_w-{w})*(0.5+0.5*t/{dur:.4f})*0.35"
    y = f"(in_h-{h})*(0.5*t/{dur:.4f})"
    return (
        f"scale={zw}:{zh}:force_original_aspect_ratio=increase,crop={zw}:{zh},"
        f"crop={w}:{h}:x='{x}':y='{y}',setsar=1"
    )


def _plate(value):
    """Shot field `plate`: true for a dark box behind the words, or "#RRGGBBAA"."""
    if not value:
        return None
    if value is True:
        return (10, 12, 16, 184)
    s = str(value).lstrip("#")
    rgba = [int(s[i:i + 2], 16) for i in range(0, len(s), 2)]
    return tuple(rgba + [184] * (4 - len(rgba)))


def check_footage(project: Project, shot: dict) -> None:
    """Real photographs and footage only, unless this is the synthetic test fixture."""
    kind = shot.get("kind") or "stock"
    if kind == "template":
        name = shot.get("template") or "solid"
        if name not in TEMPLATES:
            raise ValueError(f"Unknown template {name!r} on shot {shot.get('id')}")
        return
    if kind not in REAL_KINDS:
        raise ValueError(f"Unknown shot kind {kind!r} on {shot.get('id')}")
    src = str(shot.get("src") or "")
    low = src.lower()
    if shot.get("ai_generated") or any(hint in low for hint in _AI_HINTS):
        raise ValueError(
            f"Shot {shot.get('id')} looks AI-generated ({src}). "
            "Use a real photograph, a real clip, or a code-drawn template."
        )
    if project.footage_policy != "synthetic-test":
        if low.startswith("lavfi:") or shot.get("synthetic"):
            raise ValueError(
                f"Shot {shot.get('id')} is not real footage. "
                "Put a real photo or video in raw-videos/ and point src at it."
            )
        if not src or not Path(src).is_file():
            raise FileNotFoundError(
                f"Shot {shot.get('id')} is missing its footage ({shot.get('src')}). "
                "Add a real file under raw-videos/."
            )


def _encode_settings(project: Project, final: bool = False) -> tuple[str, str]:
    preset = project.encode.get("preset") or ("veryfast" if final else "ultrafast")
    crf = str(project.encode.get("crf") or (20 if final else 18))
    return preset, crf


def _ensure_frames(path: Path, nframes: int, fps: int) -> None:
    info = probe_video(path)
    got = info.get("packets")
    if got == nframes:
        return
    tmp = path.with_suffix(".fix.mp4")
    if got is not None and got < nframes:
        pad = (nframes - got) / fps
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(path),
            "-vf", f"tpad=stop_mode=clone:stop_duration={pad:.4f}",
            "-frames:v", str(nframes),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(tmp),
        ])
    else:
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(path),
            "-frames:v", str(nframes),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(tmp),
        ])
    tmp.replace(path)


def _write_png_clip(frames: list[Image.Image], dest: Path, fps: int, grade: str, project: Project) -> None:
    folder = dest.with_suffix("")
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    try:
        for i, frame in enumerate(frames, start=1):
            frame.convert("RGB").save(folder / f"f{i:04d}.png")
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(fps), "-i", str(folder / "f%04d.png"),
            "-vf", f"{grade},fps={fps},format=yuv420p",
            "-frames:v", str(len(frames)),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(dest),
        ])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _render_template(project: Project, shot: dict, w: int, h: int, nframes: int, dest: Path) -> None:
    name = shot.get("template") or "solid"
    fps = project.fps
    dur = nframes / fps
    grade = grade_filter(project, shot.get("grade") or ("clean" if name != "solid" else "clean"))
    if name in ("solid", "wordcard"):
        fill = shot.get("fill") or hex_ffmpeg(project.brand.background)
        if not str(fill).startswith("0x") and not str(fill).startswith("#"):
            color = fill
        else:
            color = hex_ffmpeg(fill) if str(fill).startswith("#") else fill
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c={color}:s={w}x{h}:r={fps}:d={dur + 0.05:.3f}",
            "-vf", f"{grade},fps={fps},format=yuv420p",
            "-frames:v", str(nframes),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(dest),
        ])
        _ensure_frames(dest, nframes, fps)
        return
    if name == "endcard":
        card = render_end_card((w, h), project.brand, project.brand.font)
        still = dest.with_suffix(".png")
        card.convert("RGB").save(still)
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-loop", "1", "-framerate", str(fps), "-i", str(still),
            "-vf", f"{grade},fps={fps},format=yuv420p",
            "-frames:v", str(nframes),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", str(dest),
        ])
        still.unlink(missing_ok=True)
        _ensure_frames(dest, nframes, fps)
        return
    frames = []
    for i in range(nframes):
        t = i / fps
        if name == "chat":
            messages = []
            for msg in shot.get("messages") or []:
                item = dict(msg)
                if item.get("photo"):
                    item["photo"] = str(project.resolve(item["photo"]))
                messages.append(item)
            frames.append(render_chat_frame((w, h), messages, t, project.brand, project.brand.font))
        elif name == "features":
            cards = []
            for card in shot.get("cards") or []:
                item = dict(card)
                if item.get("photo"):
                    item["photo"] = str(project.resolve(item["photo"]))
                cards.append(item)
            frames.append(render_features_frame((w, h), cards, t, project.brand, project.brand.font))
        elif name == "calendar":
            frames.append(render_calendar_frame(
                (w, h), t, project.brand, project.brand.font, shot.get("title") or "due this week",
            ))
        else:
            raise ValueError(name)
    _write_png_clip(frames, dest, fps, grade, project)
    _ensure_frames(dest, nframes, fps)


def _render_media(project: Project, shot: dict, aspect: str, w: int, h: int, nframes: int, dest: Path) -> None:
    fps = project.fps
    dur = nframes / fps
    src = shot.get("src9") if aspect == "9x16" and shot.get("src9") else shot["src"]
    grade = grade_filter(project, shot.get("grade") or "color")
    zoom = shot.get("zoom")
    if zoom is None:
        zoom = 1.10 if aspect == "9x16" else 1.08
    extra = shot.get("extra_vf") or ""
    if extra and not extra.endswith(","):
        extra += ","
    geom = cover_vf(w, h, float(zoom), dur, shot.get("bias") or "c")
    # A plate that was already designed for this aspect just needs a scale.
    designed = aspect == "9x16" and shot.get("src9")
    if designed or shot.get("kind") == "still" or str(src).lower().endswith((".png", ".jpg", ".jpeg")):
        if designed:
            geom = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"
        vf = f"{extra}{geom},{grade},fps={fps},format=yuv420p"
    else:
        vf = f"{extra}{geom},{grade},fps={fps},format=yuv420p"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    if shot.get("kind") == "still" or str(src).lower().endswith((".png", ".jpg", ".jpeg")):
        cmd += ["-loop", "1", "-framerate", str(fps), "-i", str(src)]
    else:
        if shot.get("loop", True):
            cmd += ["-stream_loop", "-1"]
        ss = float(shot.get("ss") or 0)
        if ss:
            cmd += ["-ss", f"{ss:.3f}"]
        cmd += ["-i", str(src)]
    cmd += [
        "-t", f"{dur + 0.08:.3f}",
        "-vf", vf,
        "-frames:v", str(nframes),
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-an", str(dest),
    ]
    run(cmd)
    _ensure_frames(dest, nframes, fps)


def _shot_words(shot: dict, timings: dict | None) -> list[dict]:
    if not timings or shot.get("typography") in (None, "none") or not shot.get("take"):
        return []
    take = next((t for t in timings.get("takes") or [] if t.get("id") == shot["take"]), None)
    if not take:
        return []
    t0, t1 = float(shot["t0"]), float(shot["t1"])
    words = []
    for word in take.get("words") or []:
        start = float(word["start"])
        if t0 - 0.04 <= start < t1:
            words.append(word)
    return words


def _typography_states(project, shot, aspect, words, folder: Path) -> list[tuple[Path, float]]:
    if not words:
        return []
    w, h = ASPECTS[aspect]
    strike = {s.lower() for s in (shot.get("strike") or [])}
    glyphs = [glyph_from_word(word, strike) for word in words]
    size, y_frac, pad = type_layout(aspect, shot.get("typography") or "normal", len(glyphs))
    font = load_font(size, project.brand.font, 700)
    states = []

    def dump(count: int, rel: float):
        image = render_phrase_stable(
            (w, h), glyphs, [i < count for i in range(len(glyphs))],
            font, project.brand, y_frac=y_frac, pad=pad,
            plate=_plate(shot.get("plate")),
        )
        path = folder / f"{aspect}_{shot['id']}_{rel:.3f}.png"
        image.save(path)
        states.append((path, rel))

    t0 = float(shot["t0"])
    rels = [max(0.0, float(word["start"]) - t0) for word in words]
    shown = sum(1 for rel in rels if rel <= 0.02)
    dump(shown, 0.0)
    for i, rel in enumerate(rels):
        if rel > 0.02:
            dump(i + 1, rel)
    return states


def _composite(bed: Path, states, cv_png: Path | None, dest: Path, nframes: int, dur: float) -> None:
    if not states and cv_png is None:
        shutil.copy(bed, dest)
        return
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(bed)]
    filters = []
    last = "0:v"
    index = 1
    if cv_png is not None:
        cmd += ["-loop", "1", "-t", f"{dur:.4f}", "-i", str(cv_png)]
        filters.append(f"[{last}][{index}:v]overlay=0:0:format=auto[cv]")
        last = "cv"
        index += 1
    for i, (png, rel) in enumerate(states):
        cmd += ["-loop", "1", "-t", f"{dur:.4f}", "-i", str(png)]
        tag = f"o{index}"
        if i + 1 < len(states):
            nxt = states[i + 1][1]
            enable = f"gte(t,{rel:.3f})*lt(t,{nxt:.3f})"
        else:
            enable = f"gte(t,{rel:.3f})"
        filters.append(f"[{last}][{index}:v]overlay=0:0:format=auto:enable='{enable}'[{tag}]")
        last = tag
        index += 1
    cmd += [
        "-filter_complex", ";".join(filters),
        "-map", f"[{last}]",
        "-frames:v", str(nframes), "-an",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18",
        "-pix_fmt", "yuv420p", str(dest),
    ]
    run(cmd)


def _concat_mux(project: Project, files: list[Path], mix: Path | None, dest: Path, nframes: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    lst = dest.with_suffix(".txt")
    lst.write_text("".join(f"file '{p}'\n" for p in files), encoding="utf-8")
    silent = dest.with_suffix(".silent.mp4")
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(lst),
        "-c", "copy", str(silent),
    ])
    preset, crf = _encode_settings(project, final=True)
    duration = nframes / project.fps
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(silent),
    ]
    if mix is not None and mix.is_file():
        cmd += ["-i", str(mix)]
        cmd += ["-map", "0:v:0", "-map", "1:a:0"]
    else:
        cmd += ["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate=48000"]
        cmd += ["-map", "0:v:0", "-map", "1:a:0"]
    cmd += [
        "-c:v", "libx264", "-preset", preset, "-crf", crf,
        "-pix_fmt", "yuv420p", "-r", str(project.fps),
        "-maxrate", "4.2M", "-bufsize", "8M",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-t", f"{duration:.3f}",
        "-movflags", "+faststart",
        str(dest),
    ]
    run(cmd)
    silent.unlink(missing_ok=True)
    lst.unlink(missing_ok=True)


def lint_project(project: Project, shots: list[dict], timings: dict | None, beats: list[float] | None = None) -> list[str]:
    """Warnings about cadence, the colour switch, and the song's energy."""
    notes = []
    for i in range(len(shots) - 1):
        gap = float(shots[i + 1]["t0"]) - float(shots[i]["t1"])
        if abs(gap) > 1.0 / project.fps:
            notes.append(f"Timeline gap of {gap:.3f}s before shot {shots[i + 1].get('id')}.")
    drop = project.drop_at
    if drop is not None:
        for shot in shots:
            grade = shot.get("grade")
            if grade == "color" and float(shot["t1"]) <= drop + 0.05 and shot.get("kind") in REAL_KINDS:
                notes.append(f"Shot {shot.get('id')} is in colour before the turning word at {drop:.2f}s.")
            if grade == "bw" and float(shot["t0"]) >= drop - 0.02:
                notes.append(f"Shot {shot.get('id')} stays black and white after the colour switch at {drop:.2f}s.")
    if beats and len(beats) >= 4:
        tol = 0.18
        for shot in shots[1:]:
            t = float(shot["t0"])
            nearest = min(beats, key=lambda b: abs(b - t))
            if abs(nearest - t) > tol:
                notes.append(
                    f"Cut {shot.get('id')} at {t:.2f}s is {abs(nearest - t):.2f}s off the nearest beat. "
                    "Re-render with --snap-to-beats."
                )
    if timings:
        # A spoken word should belong to a shot. Orphan words mean the read and the cuts diverged.
        covered = []
        for word in words_of(timings):
            start = float(word["start"])
            if not any(float(s["t0"]) - 0.05 <= start < float(s["t1"]) + 0.02 for s in shots):
                covered.append(word.get("word"))
        if covered:
            notes.append("Spoken words fall outside every shot: " + ", ".join(covered[:8]))
    return notes


def render_project(project: Project, aspects: list[str] | None = None, snap: bool = False) -> dict[str, Path]:
    require_ffmpeg()
    shots = load_shots(project)
    for shot in shots:
        check_footage(project, shot)
    timings = load_timings(project)
    if snap:
        points = {}
        if project.edit_points_path.is_file():
            import json
            points = json.loads(project.edit_points_path.read_text(encoding="utf-8"))
        beats = [float(b) for b in points.get("beats") or []]
        if not beats:
            raise FFmpegError(
                "No beat grid yet. Run launch-video mix-music or analyze-beats on the edited bed first."
            )
        shots = snap_shots(
            shots, beats, words_of(timings),
            tempo_bpm=points.get("tempo_bpm"),
        )
        save_json(project.shots_path, shots)
    aspects = aspects or list(project.exports)
    work = project.final_dir / ".work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    outputs = {}
    beat_times = None
    if project.edit_points_path.is_file():
        import json
        beat_times = json.loads(project.edit_points_path.read_text(encoding="utf-8")).get("beats") or None
    notes = lint_project(project, shots, timings, beats=beat_times)
    for note in notes:
        print("lint:", note)
    total_frames = sum(max(1, int(round((s["t1"] - s["t0"]) * project.fps))) for s in shots)
    for aspect in aspects:
        if aspect not in ASPECTS:
            raise ValueError(aspect)
        w, h = ASPECTS[aspect]
        files = []
        print(f"render {aspect}  {len(shots)} shots  {w}x{h}")
        for shot in shots:
            nframes = max(1, int(round((shot["t1"] - shot["t0"]) * project.fps)))
            bed = work / f"{aspect}_{shot['id']}_bed.mp4"
            if shot.get("kind") == "template":
                _render_template(project, shot, w, h, nframes, bed)
            else:
                _render_media(project, shot, aspect, w, h, nframes, bed)
            folder = work / f"ov_{aspect}_{shot['id']}"
            folder.mkdir(parents=True, exist_ok=True)
            states = _typography_states(project, shot, aspect, _shot_words(shot, timings), folder)
            cv_png = None
            if shot.get("cv"):
                label, x, y, bw, bh, style = shot["cv"]
                cv_png = folder / "cv.png"
                render_detection_box((w, h), str(label), (x, y, bw, bh), project.brand, project.brand.font, style).save(cv_png)
            dest = work / f"{aspect}_{shot['id']}.mp4"
            _composite(bed, states, cv_png, dest, nframes, nframes / project.fps)
            _ensure_frames(dest, nframes, project.fps)
            files.append(dest)
            print(f"  {shot['t0']:6.2f}-{shot['t1']:6.2f}  {shot['id']}  {shot.get('grade') or ''}  {nframes}f")
        out = project.out_16 if aspect == "16x9" else project.out_9
        mix = project.mix_path if project.mix_path.is_file() else (project.vo_path if project.vo_path.is_file() else None)
        _concat_mux(project, files, mix, out, total_frames)
        print("wrote", out)
        outputs[aspect] = out
    return outputs
