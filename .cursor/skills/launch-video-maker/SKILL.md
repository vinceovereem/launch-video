---
name: launch-video-maker
description: Guided workflow for a 60–90s words-first product launch video. Use when someone wants a launch film, a product video, or to run the launch-video CLI from a website, a song, and real footage.
---

# Launch video maker

Build a 60–90 second launch film in the words-first form: black-and-white struggle, a hard cut to colour on the turning line, giant word cards locked to the voice, kinetic product beats, a branded end card. The engine is the `launch-video` CLI in this repository. Read `references/style-guide.md`, `references/script-and-shots-template.md`, and `references/music-catalog.md` before you propose a script. The picture of the form is `assets/style-reference-sheet.jpg`. Any logo in that sheet is an example of layout, not the brand you are making.

## Hard rules

1. **Real images and real footage only.** Photographs and clips come from licenced real stock (Pexels, Unsplash, Pixabay, and similar), from the user's own camera, or from real screenshots and screen recordings of the product. Never generate a still or a clip with an image or video model, and never recommend one. Kinetic type, chat bubbles, feature cards, calendars, and the end card are drawn by the CLI. Those are allowed. A photo inside them must be a real file.
2. **The voice keeps its cadence.** Word cards use the word timings. Do not move a word onto a beat. Do not polish, pitch-correct, or heavily denoise the recording.
3. **The song is the backbone.** Tempo, theme, and energy decide how often you cut and how the film feels: quiet open, build, climax, lift, landing. Measure that on the edited bed. Do not paste a generic trailer rhythm over a song that does not move that way.
4. **Picture cuts land on beats.** After the voice exists, snap shot changes to beats that fall in pauses (`launch-video render --snap-to-beats` or `snap-shots`). No silence at the colour switch.
5. **Song choice is creative first.** Do not filter suggestions on royalties while you are still choosing. After a song is chosen, and before anything is published, run `launch-video rights-notice` and say it to the user. Point them at YouTube's Audio Library, Musopen, FreePD, Pixabay Music, and Wikimedia Commons if they do not hold the rights.
6. **Three folders.** `references/` for inspiration and links, `raw-videos/` for footage, voice, and music, `final-video/` for the exports. `launch-video init` creates them. Do not scatter media anywhere else.

## Workflow

### 1. Website intake

Ask for the product URL. From the site, extract only what is actually there:

- product name and one-sentence description
- audience
- the struggle (the mess before the product)
- two to four features
- background, text, and accent colours, plus a light canvas colour if the UI is light
- logo file
- the CTA in the site's words, or a line the user approves

Write the intake into `project.json` (see the schema in `references/script-and-shots-template.md`). Put reference links in `references/links.md`. Do not invent customers, numbers, or testimonials.

### 2. Song — creative fit, then the rights conversation

Read `references/music-catalog.md`. Offer 3–5 tracks from different moods that match the arc **quiet open → build → heaviest struggle → lift at the turning line → soft landing**. Include one default. The user may supply their own file.

Choose on theme, tempo, and feel. Do not reject a song in this step because of Content ID, ads, or a missing licence.

When they have chosen:

1. Run `launch-video rights-notice`.
2. Tell them, in plain language, about YouTube Content ID, muted social posts, and paid-ad licensing.
3. If they do not have the rights, help them pick a replacement from YouTube's Audio Library (https://www.youtube.com/audiolibrary), Musopen, FreePD, Pixabay Music, or Wikimedia Commons — still matching the arc.
4. Put the file in `raw-videos/` and point `music.file` at it.

### 3. Confirm the look

Show `assets/style-reference-sheet.jpg` and anything they added under `references/`. Confirm:

- black and white until the payoff word, then a hard cut to colour
- giant lowercase word cards, accent on the key words, strikethrough on the idea being refused
- grain and a light vignette on real footage
- kinetic bubbles or feature cards for the product
- end card with logo, promise, CTA, URL

If they share extra references, they must be real videos or real stills. Do not restyle the film by generating new frames.

### 4. Two scripts, then approval

Draft two scripts with the template in `references/script-and-shots-template.md`. For each, give a shot table: time, line, real picture, grade, typography, and which beat the cut wants. Mark the colour-switch word.

Wait for approval before recording or rendering.

### 5. Voice and music

- Record or receive a natural human read. Save it in `raw-videos/`.
- `launch-video assemble-vo <project>` if you have a takes file (`raw` regions, breaths, music-only gaps, key words). This writes `raw-videos/vo-clean.wav` and `raw-videos/vo-timings.json`. Cleanup is a high-pass at 80 Hz. Pass `--no-cleanup` to skip even that.
- Or `launch-video transcribe <project> --audio raw-videos/vo-raw.wav`. That needs the optional `faster-whisper` extra. `transcribe --whisper-json file.json` accepts word timestamps you already have.
- Set `turning_word` to the payoff word so `drop_at` lands on it. Split the shot list at that time: `grade: bw` before, colour after.
- Cut the score in `music-edit-points.json` (`dest` on the film, `src` in the recording, crossfades, no hole at `drop_dest`).
- `launch-video mix-music <project>` writes the ducked mix, the unducked bed, and the beat grid (`tempo_bpm`, `beats`, `downbeats`, `arc`) into `music-edit-points.json`.
- `launch-video suggest-cuts <project>` proposes cuts from pauses in the read, snapped to beats. Edit `shot-list.json` so the pictures agree with both clocks.
- `launch-video lint <project>` flags colour on the wrong side of the switch, words outside every shot, and cuts far from a beat.

Duck levels are fixed by the engine: intro ~0.55, speech ~0.26, heavy gap 1.00, calm ~0.70, other gaps ~0.85, end card ~0.60.

### 6. Render

```bash
launch-video build <project> --snap-to-beats
```

That mixes, snaps cuts onto beats that do not land on a word, renders 16:9 and 9:16 into `final-video/`, and writes `final-video/contact-sheet.png`.

Equivalents, if you need a single step:

```bash
launch-video render <project> --aspect all --snap-to-beats
launch-video contact-sheet <project>
```

Watch the contact sheet. Check the colour switch, the word that lands with the voice, the beat the cut sits on, and the end card. Fix the shot list or the timings and render again. Do not ship a frame that is a generated photograph.

## CLI map

| Command | Role |
|---|---|
| `init <dir>` | `project.json`, `shot-list.json`, `music-edit-points.json`, `references/`, `raw-videos/`, `final-video/` |
| `assemble-vo <dir>` | Clean voice + word timings from raw regions |
| `transcribe <dir>` | Whisper words, or `--whisper-json` |
| `mix-music <dir>` | Cut, crossfade, duck, analyse beats |
| `analyze-beats <dir>` | Beat grid for an existing bed or file |
| `suggest-cuts <dir>` | Pause-and-beat cut proposal |
| `snap-shots <dir>` | Write snapped cuts into `shot-list.json` |
| `render <dir> --snap-to-beats` | 16:9 and/or 9:16 |
| `contact-sheet <dir>` | Review sheet |
| `build <dir> --snap-to-beats` | Mix, snap, render, sheet |
| `lint <dir>` | Alignment warnings |
| `rights-notice` | Royalty alert and free alternatives |

`python -m launch_video` is the same CLI.

## What you show the user at the end

- Both MP4s and the contact sheet in `final-video/`
- The song credit, if the licence needs one
- A one-line reminder of where the colour switch and the tempo came from (the payoff word, the measured BPM)
