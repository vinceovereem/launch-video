"""Small ffmpeg / ffprobe helpers."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


def require_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise FFmpegError("ffmpeg and ffprobe must be on PATH.")


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace")[-2500:]
        head = " ".join(str(c) for c in cmd[:8])
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}): {head}\n{err}")


def decode_pcm(path: Path, sr: int = 48000, channels: int = 2) -> bytes:
    require_ffmpeg()
    proc = subprocess.run(
        [
            "ffmpeg", "-v", "error", "-i", str(path),
            "-ac", str(channels), "-ar", str(sr),
            "-f", "s16le", "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace")[-1500:]
        raise FFmpegError(f"could not decode {path}:\n{err}")
    return proc.stdout


def probe_video(path: Path) -> dict:
    """Return width, height, duration, and packet count for the first video stream."""
    require_ffmpeg()
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-count_packets",
            "-show_entries", "stream=width,height,nb_read_packets,r_frame_rate,codec_name",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0:
        raise FFmpegError(proc.stderr[-1500:])
    import json
    data = json.loads(proc.stdout or "{}")
    stream = (data.get("streams") or [{}])[0]
    fmt = data.get("format") or {}
    packets = stream.get("nb_read_packets")
    return {
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
        "packets": int(packets) if packets not in (None, "N/A") else None,
        "codec": stream.get("codec_name"),
        "duration": float(fmt["duration"]) if fmt.get("duration") not in (None, "N/A") else None,
    }


def probe_audio_duration(path: Path) -> float:
    require_ffmpeg()
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=nokey=1:noprint_wrappers=1",
            str(path),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    try:
        return float(proc.stdout.strip())
    except ValueError as exc:
        raise FFmpegError(f"no duration for {path}") from exc
