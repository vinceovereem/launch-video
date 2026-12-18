"""Command line for the words-first launch-video engine."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from launch_video import __version__
from launch_video.audio import assemble_vo, attach_beats_file, mix_music, transcribe
from launch_video.beats import snap_shots, suggest_cuts
from launch_video.config import load_project, load_shots, load_timings, save_json, words_of
from launch_video.contact import contact_sheet
from launch_video.ffmpeg import FFmpegError
from launch_video.render import lint_project, render_project
from launch_video.scaffold import init_project

RIGHTS_NOTICE = """
Song rights — read this after a song is chosen, before anything is published
=============================================================================

Choose the song for creative fit first: vibe, theme, tempo, and the arc
quiet open → build → climax → lift → landing. Do not throw out a better song
during that conversation because of royalties.

Once a song is chosen, do not publish until this is settled.

What can go wrong
- YouTube Content ID can claim the video, mute it, or monetise it for someone else.
- Instagram, TikTok, and other hosts can mute the clip or block it.
- A paid ad almost always needs a licence the platform's "free library" does not grant.

What to do
- If you do not hold a sync licence, do not ship that recording.
- Swap in a track you can actually use. Free places to look:
  - YouTube Audio Library (YouTube Studio's own free music library):
    https://www.youtube.com/audiolibrary
  - Musopen public-domain recordings: https://musopen.org
  - FreePD (public domain): https://freepd.com
  - Pixabay Music: https://pixabay.com/music/
  - Wikimedia Commons (check the licence on the file itself):
    https://commons.wikimedia.org
- Prefer CC0 / public-domain recordings when you can. CC BY needs the credit
  line in the description (title, artist, licence, link, and "edited for length"
  if you cut it).
- Confirm the recording, not just the composition. A famous piece can be
  public domain and the performance still restricted.

The curated list in references/music-catalog.md is there to help you hear
the right kind of arc. It is not permission to use a track.
""".strip()


def _project(directory: str):
    return load_project(directory)


def _cmd_init(args) -> int:
    path = init_project(args.directory, name=args.name, force=args.force)
    print(f"Initialised {path}")
    print("  project.json  shot-list.json  music-edit-points.json")
    print("  references/   raw-videos/   final-video/")
    print("Put real footage, the voice, and the music in raw-videos/.")
    return 0


def _cmd_transcribe(args) -> int:
    project = _project(args.directory)
    audio = Path(args.audio) if args.audio else None
    whisper = Path(args.whisper_json) if args.whisper_json else None
    timings = transcribe(project, audio=audio, whisper_json=whisper, model=args.model)
    print(f"Wrote {project.timings_path}  takes={len(timings.get('takes') or [])}")
    return 0


def _cmd_assemble(args) -> int:
    project = _project(args.directory)
    takes = Path(args.takes) if args.takes else None
    payload = assemble_vo(project, cleanup=not args.no_cleanup, takes_path=takes)
    print(f"Wrote {project.vo_path}  {payload['duration']:.2f}s")
    print(f"Wrote {project.timings_path}")
    return 0


def _cmd_mix(args) -> int:
    project = _project(args.directory)
    if args.music:
        project.music_path = Path(args.music)
    result = mix_music(project, analyze=not args.no_beats)
    points = result["points"]
    tempo = points.get("tempo_bpm")
    print(f"Wrote {project.bed_path}")
    print(f"Wrote {project.mix_path}")
    print(f"Beats: {len(points.get('beats') or [])}  tempo: {tempo} BPM  arc sections: {len(points.get('arc') or [])}")
    return 0


def _cmd_beats(args) -> int:
    project = _project(args.directory)
    audio = Path(args.audio) if args.audio else None
    points = attach_beats_file(project, audio=audio)
    print(f"Tempo {points.get('tempo_bpm')} BPM")
    print(f"Beats {len(points.get('beats') or [])}  downbeats {len(points.get('downbeats') or [])}")
    if points.get("beat_warning"):
        print(points["beat_warning"])
    for section in points.get("arc") or []:
        print(f"  {section['name']:12s} {section['start']:.2f}-{section['end']:.2f}")
    print(f"Updated {project.edit_points_path}")
    return 0


def _load_beat_meta(project):
    if not project.edit_points_path.is_file():
        raise FileNotFoundError("Missing music-edit-points.json. Run mix-music first.")
    points = json.loads(project.edit_points_path.read_text(encoding="utf-8"))
    beats = [float(b) for b in points.get("beats") or []]
    if not beats:
        raise FileNotFoundError("No beats in music-edit-points.json. Run mix-music or analyze-beats on the edited bed.")
    return points, beats


def _cmd_snap(args) -> int:
    project = _project(args.directory)
    points, beats = _load_beat_meta(project)
    timings = load_timings(project)
    shots = snap_shots(load_shots(project), beats, words_of(timings), tempo_bpm=points.get("tempo_bpm"))
    save_json(project.shots_path, shots)
    moved = sum(1 for s in shots if s.get("beat_snap"))
    print(f"Snapped {moved} shot boundary change(s) onto the beat grid → {project.shots_path}")
    return 0


def _cmd_suggest(args) -> int:
    project = _project(args.directory)
    points, beats = _load_beat_meta(project)
    timings = load_timings(project)
    if not timings:
        raise FileNotFoundError(f"Missing voice timings at {project.timings_path}")
    duration = float(points.get("duration") or timings.get("duration") or project.duration_hint() or 0)
    cuts = suggest_cuts(timings, beats, duration, tempo_bpm=points.get("tempo_bpm"))
    out = project.raw_dir / "suggested-cuts.json"
    save_json(out, {"tempo_bpm": points.get("tempo_bpm"), "cuts": cuts})
    for cut in cuts:
        print(f"  {cut['t']:7.2f}  {cut.get('reason')}")
    print(f"Wrote {out}")
    return 0


def _aspects(arg: str, project) -> list[str]:
    if arg in (None, "all"):
        return list(project.exports)
    return [arg]


def _cmd_render(args) -> int:
    project = _project(args.directory)
    outputs = render_project(project, aspects=_aspects(args.aspect, project), snap=args.snap_to_beats)
    for aspect, path in outputs.items():
        print(f"{aspect}  {path}")
    return 0


def _cmd_sheet(args) -> int:
    project = _project(args.directory)
    path = contact_sheet(project)
    print(f"Wrote {path}")
    return 0


def _cmd_build(args) -> int:
    project = _project(args.directory)
    if not args.skip_mix:
        mix_music(project, analyze=True)
    render_project(project, aspects=_aspects(args.aspect, project), snap=args.snap_to_beats)
    if set(project.exports) <= set(_aspects(args.aspect, project)) or args.aspect in (None, "all"):
        if project.out_16.is_file() and project.out_9.is_file():
            contact_sheet(project)
            print(f"Wrote {project.contact_path}")
    return 0


def _cmd_lint(args) -> int:
    project = _project(args.directory)
    shots = load_shots(project)
    timings = load_timings(project)
    beats = None
    if project.edit_points_path.is_file():
        beats = json.loads(project.edit_points_path.read_text(encoding="utf-8")).get("beats")
    notes = lint_project(project, shots, timings, beats=beats)
    if not notes:
        print("No alignment warnings.")
        return 0
    for note in notes:
        print("lint:", note)
    return 1 if args.strict else 0


def _cmd_rights(_args) -> int:
    print(RIGHTS_NOTICE)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="launch-video",
        description=(
            "Words-first product launch videos. Real footage only, kinetic type "
            "locked to the voice, picture cuts snapped to the song."
        ),
    )
    parser.add_argument("--version", action="version", version=f"launch-video {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Scaffold project.json, the shot list, music edit points, and the three folders")
    init.add_argument("directory")
    init.add_argument("--name", help="Project name written into project.json")
    init.add_argument("--force", action="store_true", help="Replace existing JSON templates")
    init.set_defaults(func=_cmd_init)

    tr = sub.add_parser("transcribe", help="Word timings from faster-whisper, or from a Whisper JSON file")
    tr.add_argument("directory")
    tr.add_argument("--audio", help="Recording to transcribe (default: the project's clean VO)")
    tr.add_argument("--whisper-json", help="Existing Whisper verbose JSON with word timestamps")
    tr.add_argument("--model", default="small", help="faster-whisper model size (default: small)")
    tr.set_defaults(func=_cmd_transcribe)

    av = sub.add_parser("assemble-vo", help="Cut raw takes, insert music-only gaps, write vo-timings.json")
    av.add_argument("directory")
    av.add_argument("--takes", help="Takes JSON (default: raw-videos/vo-takes.json)")
    av.add_argument("--no-cleanup", action="store_true", help="Skip the light 80 Hz high-pass")
    av.set_defaults(func=_cmd_assemble)

    mx = sub.add_parser("mix-music", help="Cut, crossfade, and duck the score. Writes the beat grid.")
    mx.add_argument("directory")
    mx.add_argument("--music", help="Source recording (default: project music file)")
    mx.add_argument("--no-beats", action="store_true", help="Skip onset / beat analysis")
    mx.set_defaults(func=_cmd_mix)

    beats = sub.add_parser("analyze-beats", help="Beat grid, downbeats, and energy arc for an audio file")
    beats.add_argument("directory")
    beats.add_argument("--audio", help="File to analyse (default: edited bed, else the music source)")
    beats.set_defaults(func=_cmd_beats)

    snap = sub.add_parser("snap-shots", help="Move shot cuts onto beats that fall in pauses")
    snap.add_argument("directory")
    snap.set_defaults(func=_cmd_snap)

    sug = sub.add_parser("suggest-cuts", help="Propose cuts from the voice pauses, snapped to beats")
    sug.add_argument("directory")
    sug.set_defaults(func=_cmd_suggest)

    rd = sub.add_parser("render", help="Render 16:9 and/or 9:16 MP4s into final-video/")
    rd.add_argument("directory")
    rd.add_argument("--aspect", choices=["16x9", "9x16", "all"], default="all")
    rd.add_argument("--snap-to-beats", action="store_true", help="Snap shot cuts to the beat grid before rendering")
    rd.set_defaults(func=_cmd_render)

    sheet = sub.add_parser("contact-sheet", help="Labelled 16:9 and 9:16 review sheet")
    sheet.add_argument("directory")
    sheet.set_defaults(func=_cmd_sheet)

    build = sub.add_parser("build", help="mix-music, render, and contact sheet")
    build.add_argument("directory")
    build.add_argument("--aspect", choices=["16x9", "9x16", "all"], default="all")
    build.add_argument("--snap-to-beats", action="store_true")
    build.add_argument("--skip-mix", action="store_true")
    build.set_defaults(func=_cmd_build)

    lint = sub.add_parser("lint", help="Warn about footage, the colour switch, and off-beat cuts")
    lint.add_argument("directory")
    lint.add_argument("--strict", action="store_true", help="Exit 1 when there is a warning")
    lint.set_defaults(func=_cmd_lint)

    rights = sub.add_parser("rights-notice", help="Royalty alert and free-music alternatives (after a song is chosen)")
    rights.set_defaults(func=_cmd_rights)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except (FileNotFoundError, FileExistsError, ValueError, FFmpegError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
