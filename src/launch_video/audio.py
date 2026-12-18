"""Voiceover assembly, Whisper timing ingestion, and music editing."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np

from launch_video.beats import analyze_samples
from launch_video.config import DUCK, Project, load_timings, save_json
from launch_video.ffmpeg import FFmpegError, decode_pcm, require_ffmpeg, run

SR = 48000


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path)) as handle:
        sr = handle.getframerate()
        ch = handle.getnchannels()
        frames = handle.readframes(handle.getnframes())
        width = handle.getsampwidth()
    if width != 2:
        raise ValueError(f"{path} must be 16-bit PCM")
    samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    if ch == 1:
        samples = np.stack([samples, samples], axis=1)
    else:
        samples = samples.reshape(-1, ch)[:, :2]
        if samples.shape[1] == 1:
            samples = np.repeat(samples, 2, axis=1)
    return samples, sr


def write_wav(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    audio = np.asarray(samples, dtype=np.float32)
    if audio.ndim == 1:
        audio = np.stack([audio, audio], axis=1)
    pcm = (np.clip(audio, -0.999, 0.999) * 32767.0).astype(np.int16)
    with wave.open(str(path), "w") as handle:
        handle.setnchannels(pcm.shape[1])
        handle.setsampwidth(2)
        handle.setframerate(sr)
        handle.writeframes(pcm.tobytes())


def load_audio(path: Path, sr: int = SR) -> np.ndarray:
    """Decode any ffmpeg-readable file to stereo float32 at `sr`."""
    if path.suffix.lower() == ".wav":
        try:
            audio, file_sr = read_wav(path)
            if file_sr == sr:
                return audio
        except (wave.Error, ValueError):
            pass
    raw = decode_pcm(path, sr=sr, channels=2)
    audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if len(audio) % 2:
        audio = audio[:-1]
    return audio.reshape(-1, 2)


def _slice_loop(src: np.ndarray, sr: int, start_s: float, end_s: float) -> np.ndarray:
    n = int(round((end_s - start_s) * sr))
    if n <= 0:
        return np.zeros((0, 2), dtype=np.float32)
    if len(src) == 0:
        return np.zeros((n, 2), dtype=np.float32)
    start = int(round(start_s * sr))
    idx = (np.arange(n) + start) % len(src)
    return src[idx].copy()


def _equal_power(n: int) -> np.ndarray:
    if n <= 1:
        return np.ones(max(n, 0), dtype=np.float32)
    t = np.linspace(0, 1, n, endpoint=True, dtype=np.float32)
    return np.sin(t * np.pi / 2.0)


def _gap_gain(take_id: str) -> float:
    name = take_id.lower()
    if "heavy" in name or "chaos" in name:
        return DUCK["heavy"]
    if "end" in name:
        return DUCK["endcard"]
    if "calm" in name or "breath" in name:
        return DUCK["calm"]
    return DUCK["other_gap"]


def build_music_bed(src: np.ndarray, sr: int, segments: list[dict], duration: float) -> tuple[np.ndarray, list[dict]]:
    """Lay segments on the film timeline with equal-power crossfades.

    Segments abut or overlap. They do not open a silent hole, including at
    the colour-switch downbeat (`drop_dest`).
    """
    n = int(round(duration * sr))
    bed = np.zeros((n, 2), dtype=np.float32)
    written = []
    for i, seg in enumerate(segments):
        dest = float(seg["dest"])
        until = float(seg["until"])
        xf = float(seg.get("xfade_in") or 0.0)
        write_start = 0.0 if i == 0 else max(0.0, dest - xf)
        src_start = float(seg["src"]) - (dest - write_start)
        length = until - write_start
        clip = _slice_loop(src, sr, src_start, src_start + length)
        d0 = int(round(write_start * sr))
        d1 = min(n, d0 + len(clip))
        clip = clip[: max(0, d1 - d0)]
        if len(clip) == 0:
            continue
        if i == 0 or xf <= 0 or d0 >= n:
            bed[d0:d1] = clip
        else:
            nxf = min(int(round(xf * sr)), len(clip))
            fade_in = _equal_power(nxf).reshape(-1, 1)
            fade_out = np.cos(np.linspace(0, np.pi / 2, nxf, endpoint=True, dtype=np.float32)).reshape(-1, 1)
            bed[d0 : d0 + nxf] = bed[d0 : d0 + nxf] * fade_out + clip[:nxf] * fade_in
            bed[d0 + nxf : d1] = clip[nxf:]
        record = dict(seg)
        record["write_start"] = round(write_start, 3)
        record["src_start_used"] = round(src_start, 3)
        record["src_end_used"] = round(src_start + length, 3)
        written.append(record)
    fin = min(n // 4, int(0.35 * sr))
    fout = min(n // 3, int(round(min(2.2, max(0.2, duration * 0.08)) * sr)))
    if fin > 1:
        bed[:fin] *= np.linspace(0, 1, fin, dtype=np.float32).reshape(-1, 1)
    if fout > 1:
        bed[-fout:] *= np.linspace(1, 0, fout, dtype=np.float32).reshape(-1, 1)
    return bed, written


def duck_bed(bed: np.ndarray, sr: int, timings: dict | None) -> np.ndarray:
    n = len(bed)
    gain = np.full(n, DUCK["speech"], dtype=np.float32)
    if not timings or not timings.get("takes"):
        gain[:] = DUCK["intro"]
    else:
        takes = timings["takes"]
        speech = [t for t in takes if t.get("kind", "speech") != "gap"]
        first = min((float(t["start"]) for t in speech), default=0.0)
        gain[: int(first * sr)] = DUCK["intro"]
        for take in takes:
            a = max(0, int(float(take["start"]) * sr))
            b = min(n, int(float(take["end"]) * sr))
            if take.get("kind") == "gap":
                gain[a:b] = _gap_gain(str(take.get("id") or ""))
            else:
                pre = int(0.06 * sr)
                gain[max(0, a - pre) : b] = DUCK["speech"]
        if not any(str(t.get("id", "")).lower().find("end") >= 0 and t.get("kind") == "gap" for t in takes):
            if speech:
                last = int(max(float(t["end"]) for t in speech) * sr)
                gain[last:] = DUCK["endcard"]
    win = int(0.08 * sr)
    if win % 2 == 0:
        win += 1
    if win > 3 and win < n:
        kernel = np.hanning(win)
        kernel /= kernel.sum()
        pad = win // 2
        padded = np.pad(gain, (pad, pad), mode="edge")
        gain = np.convolve(padded, kernel, mode="valid")[:n].astype(np.float32)
    return bed * gain.reshape(-1, 1)


def mix_voice(bed: np.ndarray, voice: np.ndarray | None) -> np.ndarray:
    n = len(bed)
    if voice is None:
        return np.clip(bed, -0.98, 0.98)
    if voice.ndim == 1:
        voice = np.stack([voice, voice], axis=1)
    if len(voice) < n:
        voice = np.vstack([voice, np.zeros((n - len(voice), 2), dtype=np.float32)])
    else:
        voice = voice[:n]
    return np.clip(voice + bed, -0.98, 0.98)


def _beat_block(bed: np.ndarray, sr: int) -> dict:
    # Analyse a lighter copy so a long film does not need a second full FFT rate.
    analysis_sr = 22050
    if sr == analysis_sr:
        mono = bed.mean(axis=1)
    else:
        step = sr / analysis_sr
        idx = (np.arange(int(len(bed) / step)) * step).astype(np.int64)
        idx = np.clip(idx, 0, len(bed) - 1)
        mono = bed[idx].mean(axis=1)
    report = analyze_samples(mono.astype(np.float32), analysis_sr)
    report.pop("source", None)
    return report


def mix_music(project: Project, analyze: bool = True) -> dict:
    """Cut, crossfade, and duck the score. Optionally store the beat grid."""
    require_ffmpeg()
    if not project.edit_points_path.is_file():
        raise FileNotFoundError(f"Missing {project.edit_points_path}")
    points = json.loads(project.edit_points_path.read_text(encoding="utf-8"))
    source = project.music_path
    if points.get("source"):
        candidate = project.resolve(points["source"])
        if candidate.is_file():
            source = candidate
    if not source.is_file():
        raise FileNotFoundError(
            f"Missing music file {source}. Put a real recording in raw-videos/."
        )
    segments = list(points.get("segments") or [])
    if not segments:
        raise ValueError("music-edit-points.json has no segments")
    duration = float(points.get("duration") or project.duration_hint() or segments[-1]["until"])
    src = load_audio(source, SR)
    bed, written = build_music_bed(src, SR, segments, duration)
    beats = _beat_block(bed, SR) if analyze else None
    timings = load_timings(project)
    ducked = duck_bed(bed, SR, timings)
    voice = load_audio(project.vo_path, SR) if project.vo_path.is_file() else None
    mix = mix_voice(ducked, voice)
    write_wav(project.bed_path, bed, SR)
    write_wav(project.mix_path, mix, SR)
    points["segments"] = written
    points["duration"] = round(duration, 3)
    points["outputs"] = {
        "music_bed": str(project.bed_path.relative_to(project.root)),
        "mix": str(project.mix_path.relative_to(project.root)),
    }
    if beats:
        points["tempo_bpm"] = beats["tempo_bpm"]
        points["beats"] = beats["beats"]
        points["downbeats"] = beats["downbeats"]
        points["onsets"] = beats["onsets"]
        points["arc"] = beats["arc"]
        points["energy"] = beats["energy"]
        points["beat_source"] = "edited-bed"
    save_json(project.edit_points_path, points)
    return {"bed": bed, "mix": mix, "sr": SR, "points": points}


def _room(n: int, rng: np.random.Generator) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float32)
    # Very quiet noise keeps the edit from being digital silence between lines.
    return rng.normal(0, 0.002, n).astype(np.float32)


def _fade(x: np.ndarray, sr: int, fade_in: float = 0.006, fade_out: float = 0.008) -> np.ndarray:
    y = x.copy()
    n_in = min(len(y) // 2, int(fade_in * sr))
    n_out = min(len(y) // 2, int(fade_out * sr))
    if n_in > 0:
        y[:n_in] *= np.linspace(0, 1, n_in, endpoint=False)
    if n_out > 0:
        y[-n_out:] *= np.linspace(1, 0, n_out, endpoint=True)
    return y


def _words_for_span(text: str, start: float, end: float, keys: list[str], supplied: list[dict] | None):
    keys_l = {k.lower().strip(".,?…!;:") for k in keys}
    if supplied:
        out = []
        for word in supplied:
            raw_s = float(word.get("raw_start", word.get("start")))
            raw_e = float(word.get("raw_end", word.get("end", raw_s + 0.05)))
            out.append((word.get("word") or "", raw_s, raw_e, word))
        return out
    tokens = [t for t in text.split() if t]
    if not tokens or end <= start:
        return []
    span = end - start
    out = []
    for i, token in enumerate(tokens):
        a = start + span * i / len(tokens)
        b = start + span * (i + 1) / len(tokens)
        out.append((token, a, b, {}))
    return out


def assemble_vo(project: Project, cleanup: bool = True, takes_path: Path | None = None) -> dict:
    """Assemble a clean voiceover from raw regions and music-only gaps.

    Word times are shifted onto the new timeline. A natural recorded voice
    should stay lightly touched: optional high-pass only, no heavy polish.
    """
    path = takes_path or project.takes_path
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing {path}. Describe raw regions and gaps there, then re-run assemble-vo."
        )
    spec = json.loads(path.read_text(encoding="utf-8"))
    raw_rel = spec.get("raw") or spec.get("source")
    if not raw_rel:
        raise ValueError("vo takes need a 'raw' audio path")
    raw_path = project.resolve(raw_rel)
    if not raw_path.is_file():
        raise FileNotFoundError(f"Missing raw voiceover {raw_path}")
    audio = load_audio(raw_path, SR).mean(axis=1)
    rng = np.random.default_rng(int(spec.get("seed") or 7))
    pad = float(spec.get("pad") or 0.25)
    pieces = [_room(int(pad * SR), rng)]
    t = pad
    events = []
    turning = (spec.get("turning_word") or (project.data.get("voiceover") or {}).get("turning_word") or "").lower()
    for take in spec.get("takes") or []:
        kind = take.get("kind") or "speech"
        if kind == "gap":
            dur = float(take["duration"])
            pieces.append(_room(int(round(dur * SR)), rng))
            events.append({
                "id": take["id"],
                "kind": "gap",
                "label": take.get("label") or "",
                "text": "",
                "start": round(t, 3),
                "end": round(t + dur, 3),
                "words": [],
            })
            t += dur
            continue
        spans = take.get("parts") or [take.get("raw")]
        if not spans or spans[0] is None:
            raise ValueError(f"speech take {take.get('id')} needs a raw [start, end] span")
        chunks = []
        ranges = []
        for span in spans:
            a, b = float(span[0]), float(span[1])
            ranges.append((a, b))
            sa, sb = int(round(a * SR)), int(round(b * SR))
            sa = max(0, min(sa, len(audio)))
            sb = max(sa, min(sb, len(audio)))
            chunks.append(_fade(audio[sa:sb], SR))
        clip = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
        take_start = t
        pieces.append(clip)
        take_end = t + len(clip) / SR

        def raw_to_clean(rt: float) -> float | None:
            offset = take_start
            for a, b in ranges:
                if a - 0.08 <= rt <= b + 0.08:
                    return offset + (rt - a)
                offset += b - a
            return None

        keys = list(take.get("keys") or [])
        supplied = take.get("words")
        mapped = []
        for token, ws, we, extra in _words_for_span(take.get("text") or "", ranges[0][0], ranges[-1][1], keys, supplied):
            cs = raw_to_clean(ws)
            ce = raw_to_clean(we)
            if cs is None or ce is None:
                continue
            ce = max(cs + 0.04, ce)
            bare = str(token).strip(".,?…!;:").lower()
            mapped.append({
                "word": token,
                "start": round(cs, 3),
                "end": round(min(take_end, ce), 3),
                "key": bool(extra.get("key")) or bare in {k.lower() for k in keys},
                "strike": bool(extra.get("strike")),
                "lead": bool(extra.get("lead")),
            })
        event = {
            "id": take["id"],
            "kind": "speech",
            "text": take.get("text") or "",
            "start": round(take_start, 3),
            "end": round(take_end, 3),
            "keys": keys,
            "words": mapped,
        }
        if turning:
            for word in mapped:
                if str(word["word"]).strip(".,?…!;:").lower() == turning.strip(".,?…!;:"):
                    event["drop_at"] = word["start"]
                    break
        events.append(event)
        t = take_end
        breath = float(take.get("breath") or 0.0)
        if breath > 0:
            pieces.append(_room(int(round(breath * SR)), rng))
            t += breath
    dry = np.concatenate(pieces) if pieces else np.zeros(0, dtype=np.float32)
    target = spec.get("target_duration")
    if target:
        need = int(round(float(target) * SR))
        if len(dry) < need:
            dry = np.concatenate([dry, _room(need - len(dry), rng)])
        elif len(dry) > need:
            raise ValueError(
                f"assembled voice is {len(dry) / SR:.2f}s, longer than target {target}s. "
                "Shorten a breath or a gap."
            )
        if events:
            events[-1]["end"] = round(float(target), 3)
    tmp = project.raw_dir / "_vo-dry.wav"
    write_wav(tmp, dry, SR)
    project.vo_path.parent.mkdir(parents=True, exist_ok=True)
    if cleanup:
        require_ffmpeg()
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(tmp),
            "-af", "highpass=f=80",
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            str(project.vo_path),
        ])
        tmp.unlink(missing_ok=True)
    else:
        tmp.replace(project.vo_path)
    duration = len(dry) / SR
    drop = None
    for event in events:
        if event.get("drop_at") is not None:
            drop = event["drop_at"]
    payload = {
        "source": str(Path(raw_rel)),
        "clean": str(project.vo_path.relative_to(project.root)) if project.vo_path.is_relative_to(project.root) else str(project.vo_path),
        "sample_rate": SR,
        "duration": round(duration, 3),
        "drop_at": drop,
        "takes": events,
        "cleanup": "highpass-80" if cleanup else "none",
        "note": "Light high-pass only. Do not pitch-correct or heavily denoise a human read.",
    }
    save_json(project.timings_path, payload)
    return payload


def timings_from_whisper(payload: dict, keys: list[str] | None = None, gap_split: float = 0.45) -> dict:
    """Normalise a Whisper verbose JSON (segments + words) into vo-timings."""
    keys_l = {k.lower().strip(".,?…!;:") for k in (keys or [])}
    words = []
    segments = payload.get("segments") or []
    if segments:
        for seg in segments:
            for word in seg.get("words") or []:
                text = (word.get("word") or word.get("text") or "").strip()
                if not text or "start" not in word:
                    continue
                words.append({
                    "word": text,
                    "start": round(float(word["start"]), 3),
                    "end": round(float(word.get("end", word["start"])), 3),
                    "prob": word.get("probability", word.get("prob")),
                })
    elif payload.get("words"):
        for word in payload["words"]:
            text = (word.get("word") or "").strip()
            if text:
                words.append({
                    "word": text,
                    "start": round(float(word["start"]), 3),
                    "end": round(float(word.get("end", word["start"])), 3),
                })
    words.sort(key=lambda w: w["start"])
    takes = []
    bucket: list[dict] = []

    def flush():
        if not bucket:
            return
        for word in bucket:
            bare = word["word"].strip(".,?…!;:").lower()
            word["key"] = bare in keys_l
        takes.append({
            "id": f"line_{len(takes) + 1}",
            "kind": "speech",
            "text": " ".join(w["word"].strip() for w in bucket),
            "start": bucket[0]["start"],
            "end": bucket[-1]["end"],
            "words": bucket.copy(),
        })
        bucket.clear()

    for word in words:
        if bucket and word["start"] - bucket[-1]["end"] >= gap_split:
            flush()
        bucket.append(word)
    flush()
    duration = float(payload.get("duration") or (words[-1]["end"] if words else 0.0))
    return {
        "model": payload.get("model") or "whisper",
        "duration": round(duration, 3),
        "drop_at": None,
        "takes": takes,
        "words": words,
    }


def transcribe(project: Project, audio: Path | None = None, whisper_json: Path | None = None, model: str = "small") -> dict:
    source = audio or project.vo_path
    if whisper_json is not None:
        payload = json.loads(whisper_json.read_text(encoding="utf-8"))
    else:
        if not source.is_file():
            raise FileNotFoundError(f"Missing audio to transcribe: {source}")
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise SystemExit(
                "faster-whisper is not installed. Install it with:\n"
                '  pip install "launch-video[whisper]"\n'
                "Or pass --whisper-json with word timestamps."
            ) from exc
        whisper = WhisperModel(model, device="cpu", compute_type="int8")
        segments, _info = whisper.transcribe(str(source), word_timestamps=True)
        segs = []
        for seg in segments:
            segs.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "words": [
                    {"word": w.word, "start": w.start, "end": w.end, "probability": w.probability}
                    for w in (seg.words or [])
                ],
            })
        payload = {"model": f"faster-whisper-{model}", "segments": segs}
    keys = []
    for line in project.data.get("script") or []:
        keys.extend(line.get("keys") or [])
    timings = timings_from_whisper(payload, keys=keys)
    if source.is_file() and source != project.vo_path and whisper_json is None:
        # Keep the recording as the clean file when the user transcribed it directly.
        project.vo_path.parent.mkdir(parents=True, exist_ok=True)
        if source.resolve() != project.vo_path.resolve():
            audio_in = load_audio(source, SR)
            write_wav(project.vo_path, audio_in.mean(axis=1), SR)
    save_json(project.timings_path, timings)
    return timings


def attach_beats_file(project: Project, audio: Path | None = None) -> dict:
    """Write beat metadata into music-edit-points.json for an existing bed or source."""
    target = audio
    source_note = "file"
    if target is None:
        if project.bed_path.is_file():
            target = project.bed_path
            source_note = "edited-bed"
        elif project.music_path.is_file():
            target = project.music_path
            source_note = "music-source"
        else:
            raise FileNotFoundError("No music bed or source to analyse. Run mix-music or pass --audio.")
    raw = decode_pcm(target, sr=22050, channels=1)
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    report = analyze_samples(samples, 22050)
    points = {}
    if project.edit_points_path.is_file():
        points = json.loads(project.edit_points_path.read_text(encoding="utf-8"))
    points["tempo_bpm"] = report["tempo_bpm"]
    points["beats"] = report["beats"]
    points["downbeats"] = report["downbeats"]
    points["onsets"] = report["onsets"]
    points["arc"] = report["arc"]
    points["energy"] = report["energy"]
    points["beat_source"] = source_note
    if source_note == "music-source":
        points["beat_warning"] = (
            "These times are on the source recording, not the film timeline. "
            "Run mix-music to analyse the edited bed before snapping shots."
        )
    save_json(project.edit_points_path, points)
    return points
