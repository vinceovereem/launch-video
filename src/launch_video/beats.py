"""Beat, onset, and energy-envelope analysis on an edited music bed.

Uses a numpy FFT spectral-flux onset detector plus a short-time energy
envelope. scipy is not required. Times are seconds on the file that was
analysed — pass the edited film bed so they line up with the shot list.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from launch_video.ffmpeg import decode_pcm


def moving_average(values: np.ndarray, width: int) -> np.ndarray:
    width = max(1, int(width))
    if width % 2 == 0:
        width += 1
    pad = width // 2
    padded = np.pad(values.astype(np.float64), (pad, pad), mode="edge")
    kernel = np.ones(width, dtype=np.float64) / width
    return np.convolve(padded, kernel, mode="valid")


def _mono(samples: np.ndarray) -> np.ndarray:
    if samples.ndim == 1:
        return samples.astype(np.float32)
    return samples.mean(axis=1).astype(np.float32)


def onset_envelope(mono: np.ndarray, sr: int, hop: int = 512, win: int = 2048):
    """Return frame times, spectral flux, and RMS energy."""
    if len(mono) < win:
        mono = np.pad(mono, (0, win - len(mono)))
    window = np.hanning(win).astype(np.float32)
    n_frames = 1 + (len(mono) - win) // hop
    flux = np.zeros(n_frames, dtype=np.float64)
    energy = np.zeros(n_frames, dtype=np.float64)
    prev = None
    for i in range(n_frames):
        start = i * hop
        frame = mono[start : start + win]
        energy[i] = float(np.sqrt(np.mean(frame * frame) + 1e-12))
        mag = np.abs(np.fft.rfft(frame * window))
        if prev is not None:
            flux[i] = float(np.maximum(0.0, mag - prev).sum())
        prev = mag
    times = (np.arange(n_frames) * hop + win / 2) / sr
    return times, flux, energy


def pick_onsets(times: np.ndarray, flux: np.ndarray, min_gap: float = 0.18) -> list[float]:
    if len(flux) < 3:
        return []
    baseline = moving_average(flux, 17)
    scale = np.median(flux) + 1e-9
    threshold = baseline * 1.25 + 0.35 * scale
    peaks: list[float] = []
    last = -1e9
    for i in range(1, len(flux) - 1):
        if flux[i] >= flux[i - 1] and flux[i] > flux[i + 1] and flux[i] > threshold[i]:
            t = float(times[i])
            if t - last >= min_gap:
                peaks.append(round(t, 3))
                last = t
            elif flux[i] > flux[int(np.argmin(np.abs(times - last)))]:
                peaks[-1] = round(t, 3)
                last = t
    return peaks


def estimate_tempo(onsets: list[float]) -> float | None:
    if len(onsets) < 3:
        return None
    ioi = np.diff(np.asarray(onsets, dtype=np.float64))
    # Keep intervals that could be a beat or a beat skipped once (50–200 BPM).
    kept = ioi[(ioi >= 0.28) & (ioi <= 1.2)]
    if len(kept) < 2:
        return None
    bpm = 60.0 / kept
    # Fold double-time readings back into a musical range when they dominate.
    median = float(np.median(bpm))
    if median > 180:
        median /= 2.0
    if median < 60:
        median *= 2.0
    return round(median, 2)


def track_beats(onsets: list[float], bpm: float | None, duration: float) -> list[float]:
    if bpm is None or bpm <= 0:
        return list(onsets)
    period = 60.0 / bpm
    if not onsets:
        return []
    start = onsets[0]
    # Step back so the grid covers the quiet open before the first onset.
    while start - period > 0.05:
        start -= period
    arr = np.asarray(onsets, dtype=np.float64)
    beats: list[float] = []
    t = start
    guard = 0
    while t < duration - 0.02 and guard < 10000:
        guard += 1
        snap_window = max(0.05, period * 0.18)
        j = int(np.argmin(np.abs(arr - t)))
        if abs(float(arr[j]) - t) <= snap_window:
            t = float(arr[j])
        beats.append(round(t, 3))
        t = t + period
    # Unique, increasing.
    out: list[float] = []
    for beat in beats:
        if not out or beat - out[-1] > period * 0.45:
            out.append(beat)
    return out


def _energy_at(times: np.ndarray, energy: np.ndarray, t: float) -> float:
    if len(times) == 0:
        return 0.0
    j = int(np.argmin(np.abs(times - t)))
    return float(energy[j])


def choose_downbeats(beats: list[float], times: np.ndarray, energy: np.ndarray) -> list[float]:
    if len(beats) < 4:
        return list(beats[:1])
    scores = [_energy_at(times, energy, b) for b in beats[:4]]
    offset = int(np.argmax(scores))
    return beats[offset::4]


def energy_arc(times: np.ndarray, energy: np.ndarray, duration: float) -> list[dict]:
    """Quiet open, build, climax, lift, landing — from the real envelope."""
    names = ["quiet_open", "build", "climax", "lift", "landing"]
    if duration <= 0:
        return []
    if len(energy) < 4:
        edges = [0.0, 0.12, 0.38, 0.55, 0.78, 1.0]
        return [
            {"name": name, "start": round(duration * edges[i], 3), "end": round(duration * edges[i + 1], 3), "dynamic": False}
            for i, name in enumerate(names)
        ]
    smooth = moving_average(energy, max(3, len(energy) // 20))
    peak = float(np.max(smooth))
    floor = float(np.min(smooth))
    dynamic = peak > floor * 1.18 + 1e-4
    if not dynamic:
        edges = [0.0, 0.12, 0.38, 0.55, 0.78, 1.0]
        return [
            {"name": name, "start": round(duration * edges[i], 3), "end": round(duration * edges[i + 1], 3), "dynamic": False}
            for i, name in enumerate(names)
        ]
    peak_i = int(np.argmax(smooth))
    qthr = floor + (peak - floor) * 0.35
    open_i = 0
    for i in range(peak_i):
        if smooth[i] > qthr:
            open_i = i
            break
    land_i = len(smooth) - 1
    lthr = floor + (peak - floor) * 0.55
    for i in range(len(smooth) - 1, peak_i, -1):
        if smooth[i] >= lthr:
            land_i = min(len(smooth) - 1, i + 1)
            break

    def t_of(i: int) -> float:
        i = min(max(i, 0), len(times) - 1)
        return float(times[i])

    t_open = t_of(open_i)
    t_peak = t_of(peak_i)
    t_land = t_of(land_i)
    build_end = t_open + (t_peak - t_open) * 0.72
    # Keep the sections ordered even when the envelope is oddly shaped.
    cuts = [0.0, t_open, build_end, t_peak, max(t_peak, t_land), duration]
    for i in range(1, len(cuts)):
        if cuts[i] < cuts[i - 1]:
            cuts[i] = cuts[i - 1]
    if cuts[-1] < duration:
        cuts[-1] = duration
    return [
        {"name": name, "start": round(cuts[i], 3), "end": round(cuts[i + 1], 3), "dynamic": True}
        for i, name in enumerate(names)
    ]


def analyze_samples(samples: np.ndarray, sr: int) -> dict:
    mono = _mono(samples)
    duration = len(mono) / sr if sr else 0.0
    times, flux, energy = onset_envelope(mono, sr)
    onsets = pick_onsets(times, flux)
    tempo = estimate_tempo(onsets)
    beats = track_beats(onsets, tempo, duration)
    downs = choose_downbeats(beats, times, energy)
    arc = energy_arc(times, energy, duration)
    # Downsample the envelope so the JSON stays small.
    step = max(1, int(round(0.25 * sr / 512)))
    envelope = [
        {"t": round(float(times[i]), 3), "rms": round(float(energy[i]), 5)}
        for i in range(0, len(times), step)
    ]
    return {
        "duration": round(duration, 3),
        "tempo_bpm": tempo,
        "onsets": onsets,
        "beats": beats,
        "downbeats": downs,
        "arc": arc,
        "energy": envelope,
    }


def analyze_file(path: str | Path, sr: int = 22050) -> dict:
    import numpy as np

    raw = decode_pcm(Path(path), sr=sr, channels=1)
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    report = analyze_samples(samples, sr)
    report["source"] = str(path)
    return report


def snap_tolerance(tempo_bpm: float | None) -> float:
    """How far a cut may move to land on a beat. At most half a beat, capped."""
    if not tempo_bpm or tempo_bpm <= 0:
        return 0.14
    half = 30.0 / float(tempo_bpm)
    return float(min(0.22, max(0.08, half)))


def _in_word(t: float, words: list[dict], pad: float = 0.03) -> bool:
    for word in words:
        if float(word["start"]) - pad <= t <= float(word["end"]) + pad:
            return True
    return False


def nearest_beat(t: float, beats: list[float], tolerance: float, words: list[dict]) -> float | None:
    """Nearest beat within tolerance that does not land inside a spoken word."""
    if not beats:
        return None
    ranked = sorted(beats, key=lambda b: abs(b - t))
    for beat in ranked:
        if abs(beat - t) > tolerance:
            return None
        if not _in_word(beat, words):
            return beat
    return None


def snap_shots(
    shots: list[dict],
    beats: list[float],
    words: list[dict] | None = None,
    tolerance: float | None = None,
    tempo_bpm: float | None = None,
    min_len: float = 0.32,
) -> list[dict]:
    """Move interior cuts onto beats that sit in pauses.

    Word-card contents stay tied to the voice: a cut will not jump onto a
    word, and a shot cannot shrink below `min_len`. The first frame stays at
    the timeline start and the last frame stays at the end.
    """
    if len(shots) < 2 or not beats:
        return shots
    words = words or []
    if tolerance is None:
        tolerance = snap_tolerance(tempo_bpm)
    ordered = sorted(shots, key=lambda s: float(s["t0"]))
    cuts = [float(ordered[0]["t0"])] + [float(s["t1"]) for s in ordered]
    for i in range(1, len(cuts) - 1):
        target = nearest_beat(cuts[i], beats, tolerance, words)
        if target is None:
            continue
        if target - cuts[i - 1] < min_len:
            continue
        if cuts[i + 1] - target < min_len:
            continue
        cuts[i] = target
    snapped = []
    for i, shot in enumerate(ordered):
        item = dict(shot)
        item.setdefault("t0_raw", round(float(shot["t0"]), 3))
        item.setdefault("t1_raw", round(float(shot["t1"]), 3))
        item["t0"] = round(cuts[i], 3)
        item["t1"] = round(cuts[i + 1], 3)
        item["beat_snap"] = abs(item["t0"] - item["t0_raw"]) > 0.001 or abs(item["t1"] - item["t1_raw"]) > 0.001
        item["cut_beat"] = item["t0"]
        snapped.append(item)
    return snapped


def suggest_cuts(timings: dict, beats: list[float], duration: float, tempo_bpm: float | None = None) -> list[dict]:
    """Cuts that follow pauses in the read, then sit on the nearest beat.

    Music-only gaps are subdivided on downbeats when the gap is tagged heavy,
    and on every other beat otherwise, so the struggle passage can cut faster
    than the quiet open.
    """
    tolerance = snap_tolerance(tempo_bpm)
    words: list[dict] = []
    pauses: list[tuple[float, str]] = []
    takes = timings.get("takes") or []
    for take in takes:
        if take.get("kind") == "gap":
            start, end = float(take["start"]), float(take["end"])
            heavy = "heavy" in str(take.get("id", "")).lower() or "chaos" in str(take.get("id", "")).lower()
            grid = beats
            if not heavy:
                grid = beats[::2] or beats
            for beat in grid:
                if start + 0.12 < beat < end - 0.12:
                    pauses.append((beat, f"gap:{take.get('id')}"))
            pauses.append((start, f"gap-start:{take.get('id')}"))
            continue
        take_words = list(take.get("words") or [])
        words.extend(take_words)
        if take_words:
            pauses.append((float(take_words[0]["start"]), f"line:{take.get('id')}"))
        for prev, nxt in zip(take_words, take_words[1:]):
            gap = float(nxt["start"]) - float(prev["end"])
            if gap >= 0.16:
                pauses.append(((float(prev["end"]) + float(nxt["start"])) / 2, f"pause:{take.get('id')}"))
        if take.get("end") is not None:
            pauses.append((float(take["end"]), f"end:{take.get('id')}"))
    cuts = [{"t": 0.0, "reason": "start", "beat": 0.0}]
    seen = {0.0}
    for t, reason in pauses:
        beat = nearest_beat(t, beats, tolerance, words)
        chosen = beat if beat is not None else round(t, 3)
        key = round(chosen, 2)
        if key in seen or chosen <= 0.05 or chosen >= duration - 0.05:
            continue
        seen.add(key)
        cuts.append({"t": round(chosen, 3), "reason": reason, "on_beat": beat is not None})
    cuts.append({"t": round(duration, 3), "reason": "end"})
    cuts.sort(key=lambda c: c["t"])
    return cuts
