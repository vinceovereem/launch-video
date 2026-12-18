# launch-video

A Python + ffmpeg engine for 60–90 second product launch films in a words-first form.

Black-and-white struggle, a hard cut to colour on one spoken word, giant word cards locked to the voice, kinetic type and UI plates, grain, and a branded end card. Picture cuts snap to the song. The song's tempo and energy decide the pace.

Photographs and clips are real: stock you have a licence for, footage you shot, or real product UI. The engine draws type, bubbles, feature cards, and the end card. It does not generate images or video.

## Layout

Anyone who clones this repo, and every project from `launch-video init`, gets three folders:

| Folder | Role |
|---|---|
| `references/` | Style notes, the song list, the script template, and `links.md` for real inspiration |
| `raw-videos/` | Real footage, real photos, product UI, voice takes, and music |
| `final-video/` | The 16:9 export, the 9:16 export, and the contact sheet |

The picture of the form is `assets/style-reference-sheet.jpg`. The working method is in `references/style-guide.md`. Agents should follow `.cursor/skills/launch-video-maker/SKILL.md`.

## Install

Python 3.10+, ffmpeg, and ffprobe on `PATH`, plus a bold sans font (Inter) and fontconfig. On a fresh Mac, see `references/setup.md` for the Homebrew commands.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Word timings from an audio file need the optional extra:

```bash
pip install -e ".[whisper]"
```

You can skip that and pass a Whisper JSON file that already has word timestamps. Pillow and numpy are required. A bold sans font is required; Inter is preferred, and DejaVu Sans or Liberation Sans are the fallbacks.

## Quick start

```bash
launch-video init my-film --name "Northwind"
```

That writes `project.json`, `shot-list.json`, `music-edit-points.json`, and the three folders. Put real files in `raw-videos/`, then:

```bash
launch-video assemble-vo my-film          # or: launch-video transcribe my-film --audio raw-videos/vo-raw.wav
launch-video mix-music my-film            # cuts, ducks, writes the beat grid
launch-video build my-film --snap-to-beats
```

`build` mixes, snaps picture cuts onto beats that fall in pauses, renders 1920×1080 and 1080×1920 into `final-video/`, and writes `final-video/contact-sheet.png`.

The Acme Desk sample is a few seconds of synthetic plates so the tests can run offline. It is not a film to publish:

```bash
python examples/sample-project/generate_demo.py
launch-video build examples/sample-project --snap-to-beats
```

## CLI

`launch-video` and `python -m launch_video` are the same program.

| Command | What it does |
|---|---|
| `init <dir> [--name] [--force]` | Scaffold the JSON and the three folders |
| `assemble-vo <dir> [--takes] [--no-cleanup]` | Cut raw regions, insert music-only gaps, write the clean voice and word timings. Cleanup is an 80 Hz high-pass. |
| `transcribe <dir> [--audio] [--whisper-json] [--model]` | Word timings via faster-whisper, or from a Whisper JSON file |
| `mix-music <dir> [--music] [--no-beats]` | Cut and crossfade the score, duck it under the voice, analyse beats on the edited bed |
| `analyze-beats <dir> [--audio]` | Onset, beat, downbeat, and energy-arc analysis. Prefer the edited bed so times match the film |
| `suggest-cuts <dir>` | Cuts from pauses in the read, pulled onto the nearest legal beat |
| `snap-shots <dir>` | Write those snapped cuts into `shot-list.json` |
| `render <dir> [--aspect 16x9\|9x16\|all] [--snap-to-beats]` | MP4s in `final-video/` |
| `contact-sheet <dir>` | Labelled 16:9 and 9:16 frames |
| `build <dir> [--snap-to-beats] [--skip-mix]` | Mix, render, contact sheet |
| `lint <dir> [--strict]` | Colour-switch, orphan-word, and off-beat warnings |
| `rights-notice` | What to say about royalties after a song is chosen |

## How a film is timed

Two clocks.

- **Words follow the voice.** Each word appears at its `start` in `vo-timings.json`. Positions are computed for the whole line, so the line does not jump as words arrive. A strikethrough (`"strike": true`, or the shot's `strike` list) is the accent colour through the word. `"key": true` uses the accent as the fill. `"lead": true` sits smaller above the line.
- **Pictures follow the song.** `mix-music` measures a beat grid and an energy arc (`quiet_open`, `build`, `climax`, `lift`, `landing`) on the edited music bed and stores them in `music-edit-points.json`. `--snap-to-beats` moves a cut onto a beat only when that beat is inside a pause, within about half a beat, and the shot stays long enough to read. Word cards are not quantised onto the grid.
- **No silence at the colour switch.** Music segments crossfade. They do not open a gap at `drop_dest`. Ducking is about 0.55 before the voice, 0.26 under speech, 1.00 in a `gap_heavy` passage, 0.70 in a calm gap, 0.85 in other gaps, and 0.60 on the end card, smoothed over about 80 ms.

Set the shot list so the grade is `bw` until `drop_at` (the payoff word) and colour after it. That cut should already sit on a beat.

## Song choice

Pick the song for theme, tempo, and the shape of the arc. Do not throw a better song out during that conversation because of royalties.

After a song is chosen, and before anyone publishes, run `launch-video rights-notice`. It covers YouTube Content ID, muted social posts, and paid ads, and it points at free replacements: [YouTube's Audio Library](https://www.youtube.com/audiolibrary), [Musopen](https://musopen.org), [FreePD](https://freepd.com), [Pixabay Music](https://pixabay.com/music/), and [Wikimedia Commons](https://commons.wikimedia.org). The longer list of pieces to listen to is `references/music-catalog.md`.

## `project.json`

Paths are relative to the project directory. `init` writes a template with these fields:

```json
{
  "project": {"name": "example-launch", "fps": 24, "exports": ["16x9", "9x16"], "duration_s": 75},
  "paths": {"raw": "raw-videos", "references": "references", "final": "final-video"},
  "footage_policy": "real-only",
  "brand": {
    "name": "Example",
    "colors": {
      "accent": "#3D7A6A",
      "text": "#EBEBEB",
      "dark": "#1B1B1B",
      "background": "#0A0C0C",
      "canvas": "#F3F1EC"
    },
    "logo": "raw-videos/logo.png",
    "font": "Inter",
    "tagline": "one line.",
    "cta": "Try it",
    "url_on_end_card": "example.com"
  },
  "voiceover": {
    "file": "raw-videos/vo-clean.wav",
    "timings": "raw-videos/vo-timings.json",
    "takes": "raw-videos/vo-takes.json",
    "turning_word": "simple"
  },
  "music": {
    "file": "raw-videos/music.wav",
    "edit_points": "music-edit-points.json",
    "bed": "raw-videos/music-bed.wav",
    "mix": "raw-videos/mix.wav"
  },
  "style": {"grain": "noise=alls=5:allf=t", "vignette": "vignette=PI/3.6"},
  "encode": {"preset": "veryfast", "crf": 20},
  "shots": "shot-list.json",
  "outputs": {
    "16x9": "final-video/example-launch-16x9.mp4",
    "9x16": "final-video/example-launch-9x16.mp4",
    "contact_sheet": "final-video/contact-sheet.png"
  }
}
```

`footage_policy` must stay `real-only` for a launch film. `synthetic-test` exists only so the automated sample can render colour plates.

Shot list, music edit points, and voice timings are specified in `references/style-guide.md` and `references/script-and-shots-template.md`. Templates you can put on a shot: `solid`, `wordcard`, `chat`, `features`, `calendar`, `endcard`. Grades: `bw`, `color`, `sunrise`, `clean`.

## Agents

The skill is `SKILL.md` at the root of this repository. The same file is linked at `.claude/skills/launch-video-maker/SKILL.md` (Claude Code, Claude desktop) and `.cursor/skills/launch-video-maker/SKILL.md` (Cursor).

To use it in Claude on any project, install the whole repository as a personal skill:

```bash
git clone https://github.com/vinceovereem/launch-video ~/.claude/skills/launch-video-maker
```

The agent keeps a to-do list with one item per step (setup, website, references, song, scripts, voice, music edit, footage, placeholders, draft, final) and asks a structured question at every gate before it spends credits, downloads, or renders. Read `references/field-notes.md` for what users pushed back on and the defaults that came out of it. Do not generate visuals.

## Tests

```bash
pytest
```

The suite covers `init`, word cards (including a strikethrough), chat and feature-card frames, music ducking and the join at the colour switch, beat tracking on a click track, snap-to-beats, and a short 16:9 + 9:16 render with a contact sheet. ffmpeg and Pillow do the pixels. Nothing is downloaded.

## Licence notes for music you did not write

This repository does not ship music. Tracks named in `references/music-catalog.md` stay on their own sites. Confirm the recording's licence before you publish, and put any required credit in the description.
