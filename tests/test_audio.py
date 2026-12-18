import json
from pathlib import Path

import numpy as np

from launch_video.audio import SR, assemble_vo, load_audio, mix_music, timings_from_whisper, write_wav
from launch_video.beats import analyze_samples, snap_shots, suggest_cuts
from launch_video.cli import main
from launch_video.config import load_project
from launch_video.render import check_footage


def _sine(seconds: float, freq: float = 220.0, amp: float = 0.4) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n, dtype=np.float32) / SR
    x = amp * np.sin(2 * np.pi * freq * t)
    return np.stack([x, x], axis=1).astype(np.float32)


def _rms(audio: np.ndarray, sr: int, t0: float, t1: float) -> float:
    a, b = int(t0 * sr), int(t1 * sr)
    chunk = audio[a:b]
    if len(chunk) == 0:
        return 0.0
    return float(np.sqrt(np.mean(chunk ** 2)))


def test_mix_ducks_speech_and_does_not_open_silence_at_the_turn(tmp_path: Path):
    assert main(["init", str(tmp_path), "--name", "mix"]) == 0
    write_wav(tmp_path / "raw-videos" / "music.wav", _sine(6.0), SR)
    (tmp_path / "music-edit-points.json").write_text(json.dumps({
        "source": "raw-videos/music.wav",
        "duration": 4.0,
        "drop_dest": 2.0,
        "hit_dest": 2.4,
        "segments": [
            {"name": "open", "dest": 0.0, "src": 0.0, "until": 2.0, "xfade_in": 0.0},
            {"name": "release", "dest": 2.0, "src": 2.0, "until": 4.0, "xfade_in": 0.15},
        ],
    }), encoding="utf-8")
    (tmp_path / "raw-videos" / "vo-timings.json").write_text(json.dumps({
        "duration": 4.0,
        "drop_at": 2.0,
        "takes": [
            {"id": "line", "kind": "speech", "start": 1.0, "end": 1.8, "words": [
                {"word": "hello", "start": 1.1, "end": 1.6}
            ]},
            {"id": "gap_heavy", "kind": "gap", "start": 2.3, "end": 3.3, "words": []},
        ],
    }), encoding="utf-8")
    project = load_project(tmp_path)
    result = mix_music(project, analyze=True)
    bed = result["bed"]
    mix = result["mix"]
    drop = 2.0
    window = bed[int((drop - 0.04) * SR): int((drop + 0.04) * SR)]
    assert np.max(np.abs(window)) > 0.05
    # No run of digital silence across the join.
    quiet = np.max(np.abs(window), axis=1) < 1e-4
    assert quiet.sum() < int(0.01 * SR)
    speech = _rms(mix, SR, 1.25, 1.65)
    heavy = _rms(mix, SR, 2.55, 3.05)
    assert heavy > 0.05
    assert speech < heavy * 0.55
    points = json.loads((tmp_path / "music-edit-points.json").read_text())
    assert "beats" in points and "arc" in points
    assert points["beat_source"] == "edited-bed"
    assert (tmp_path / "raw-videos" / "mix.wav").is_file()
    assert (tmp_path / "raw-videos" / "music-bed.wav").is_file()


def test_click_track_tempo_and_snap():
    sr = 22050
    seconds = 4.0
    bpm = 120.0
    n = int(seconds * sr)
    audio = np.zeros(n, dtype=np.float32)
    period = 60.0 / bpm
    click_n = int(0.02 * sr)
    env = np.linspace(1, 0, click_n, dtype=np.float32)
    carrier = np.sin(2 * np.pi * 1000 * np.arange(click_n) / sr).astype(np.float32)
    t = 0.0
    i = 0
    while t < seconds - 0.05:
        start = int(t * sr)
        gain = 0.95 if i % 4 == 0 else 0.55
        stop = min(n, start + click_n)
        audio[start:stop] += gain * carrier[: stop - start] * env[: stop - start]
        t += period
        i += 1
    report = analyze_samples(audio, sr)
    assert report["tempo_bpm"] is not None
    assert abs(report["tempo_bpm"] - 120) < 6
    assert any(abs(b - 1.0) < 0.08 for b in report["beats"])
    assert len(report["downbeats"]) >= 1
    shots = [
        {"id": "a", "t0": 0.0, "t1": 1.07},
        {"id": "b", "t0": 1.07, "t1": 2.4},
    ]
    words = [{"word": "later", "start": 1.4, "end": 1.7}]
    snapped = snap_shots(shots, report["beats"], words, tempo_bpm=report["tempo_bpm"])
    assert abs(snapped[1]["t0"] - 1.0) < 0.08
    # A beat that sits inside a word is not a legal cut.
    forced = snap_shots(
        [{"id": "a", "t0": 0.0, "t1": 1.1}, {"id": "b", "t0": 1.1, "t1": 2.0}],
        beats=[1.1],
        words=[{"word": "now", "start": 1.0, "end": 1.3}],
        tolerance=0.2,
        tempo_bpm=120,
    )
    assert forced[1]["t0"] == 1.1
    cuts = suggest_cuts(
        {"takes": [
            {"id": "line", "kind": "speech", "start": 0.2, "end": 1.6, "words": [
                {"word": "one", "start": 0.2, "end": 0.4},
                {"word": "two", "start": 1.35, "end": 1.6},
            ]},
        ]},
        beats=[1.0],
        duration=2.0,
        tempo_bpm=120,
    )
    assert any(abs(c["t"] - 1.0) < 0.05 for c in cuts)


def test_assemble_vo_and_whisper_ingest(tmp_path: Path):
    assert main(["init", str(tmp_path), "--name", "voice"]) == 0
    raw = np.zeros(int(2.0 * SR), dtype=np.float32)
    raw[int(0.2 * SR): int(0.8 * SR)] = 0.2
    raw[int(1.2 * SR): int(1.7 * SR)] = 0.2
    write_wav(tmp_path / "raw-videos" / "vo-raw.wav", raw, SR)
    takes = {
        "raw": "raw-videos/vo-raw.wav",
        "pad": 0.1,
        "turning_word": "list",
        "takes": [
            {
                "id": "past",
                "text": "notes piled up.",
                "raw": [0.2, 0.8],
                "breath": 0.1,
                "keys": ["notes"],
                "words": [
                    {"word": "notes", "raw_start": 0.2, "raw_end": 0.4, "key": True},
                    {"word": "piled", "raw_start": 0.4, "raw_end": 0.6},
                    {"word": "up.", "raw_start": 0.6, "raw_end": 0.8},
                ],
            },
            {"id": "gap_heavy", "kind": "gap", "duration": 0.3, "label": "MUSIC ONLY"},
            {"id": "turn", "text": "one list.", "raw": [1.2, 1.7], "breath": 0.0, "keys": ["list"]},
        ],
    }
    (tmp_path / "raw-videos" / "vo-takes.json").write_text(json.dumps(takes), encoding="utf-8")
    project = load_project(tmp_path)
    payload = assemble_vo(project, cleanup=True)
    assert payload["takes"][0]["words"][0]["word"] == "notes"
    assert payload["takes"][0]["words"][0]["key"] is True
    assert abs(payload["takes"][0]["words"][0]["start"] - 0.1) < 0.05
    assert payload["takes"][1]["kind"] == "gap"
    assert payload.get("drop_at") is not None
    audio = load_audio(project.vo_path, SR)
    assert len(audio) > SR
    ingested = timings_from_whisper({
        "duration": 3.0,
        "segments": [
            {"words": [
                {"word": " hello", "start": 0.1, "end": 0.4},
                {"word": " there", "start": 0.4, "end": 0.7},
            ]},
            {"words": [
                {"word": " again", "start": 1.6, "end": 2.0},
            ]},
        ],
    }, keys=["there"])
    assert len(ingested["takes"]) == 2
    assert ingested["takes"][0]["words"][1]["key"] is True


def test_real_footage_policy_rejects_synthetic_and_missing(tmp_path: Path):
    assert main(["init", str(tmp_path)]) == 0
    project = load_project(tmp_path)
    shot = {"id": "a", "kind": "stock", "src": str(tmp_path / "raw-videos" / "nope.mp4"), "synthetic": True}
    try:
        check_footage(project, shot)
        raised = False
    except ValueError:
        raised = True
    assert raised
    missing = {"id": "b", "kind": "stock", "src": str(tmp_path / "raw-videos" / "missing.mp4")}
    try:
        check_footage(project, missing)
        raised = False
    except FileNotFoundError:
        raised = True
    assert raised
