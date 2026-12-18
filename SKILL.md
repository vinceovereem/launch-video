---
name: launch-video-maker
description: Guided workflow for a 60–90s words-first product launch video. Use when someone wants a launch film, a product video, or to run the launch-video CLI from a website, a song, and real footage.
---

# Launch video maker

Build a 60–90 second launch film in the words-first form: black-and-white struggle, a hard cut to colour on the turning line, giant word cards locked to the voice, kinetic product beats, a branded end card. The engine is the `launch-video` CLI in this repository.

Read these before you propose anything:

- `references/style-guide.md` — the look
- `references/script-and-shots-template.md` — script shapes, including the story opening
- `references/music-catalog.md` — songs and the arc
- `references/voice-guide.md` — how to get a natural human read
- `references/footage-guide.md` — stock, people, the client's city, placeholders, logos
- `references/setup.md` — tools the engine needs and how to install them
- `references/field-notes.md` — what users pushed back on in real projects, and what to do instead

The picture of the form is `assets/style-reference-sheet.jpg`. Any logo in that sheet is an example of layout, not the brand you are making.

## How you work: a to-do list and questions at every gate

**Keep a visible to-do list for the whole project.** At the start, create one task per workflow step below (use the task or to-do tool your app provides: `TodoWrite` in Claude Code, the plan list in the Claude desktop app, your own checklist elsewhere). Mark each step in progress when you start it and done when the user has approved it. Add tasks when something new comes up (a missing recording, a re-take, a font). The user should always be able to see what is done, what is running, and what is waiting on them.

**Ask, don't assume, at every gate.** Each gate below lists the questions to ask. Use the structured question tool when you have one (`AskUserQuestion` in Claude), with 2–4 concrete options, your recommendation first and marked "(Recommended)". Otherwise ask the same question in one short message. Ask before you spend credits, download files, or render. One decision per question; group up to four related questions in one call.

Do not move past a gate until the user answers. When they push back, update the to-do list, fix it, and record the lesson in the project's `references/links.md` so the next step uses it.

## Hard rules

1. **Real images and real footage only.** Photographs and clips come from licenced real stock (Pexels, Unsplash, Pixabay, and similar), from the user's own camera, or from real screenshots and screen recordings of the product. Never generate a still or a clip with an image or video model, and never recommend one. Kinetic type, chat bubbles, feature cards, calendars, placeholder cards, and the end card are drawn by code. Those are allowed. A photo inside them must be a real file.
2. **The voice is natural and human, and keeps its cadence.** Default to a warm, conversational read at a medium pace, not a hype or trailer voice. Word cards use the word timings. Do not move a word onto a beat. Do not polish, pitch-correct, or heavily denoise the recording.
3. **The song is the backbone.** Tempo, theme, and energy decide how often you cut and how the film feels. Measure the actual song (where the piano intro ends, where the full band comes in, where it drops back) and put the turning word on the full-band entrance.
4. **Picture cuts land on beats.** Snap shot changes to beats that fall in pauses (`launch-video render --snap-to-beats` or `snap-shots`). If no beat falls in a pause, the voice wins: never cut off the first word of a line.
5. **Song choice is creative first.** Do not filter suggestions on royalties while choosing. After a song is chosen, and before anything is published, run `launch-video rights-notice` and say it to the user. A cover or instrumental version still uses the original composition. If they do not hold the rights, point them at YouTube's Audio Library (https://www.youtube.com/audiolibrary), Musopen, FreePD, Pixabay Music, and Wikimedia Commons.
6. **Every word must be readable.** Check the contact sheet for text on footage, accent colour on dark backgrounds, and white text on light cards. Fix legibility before you send a draft.
7. **Three folders.** `references/` for inspiration and links, `raw-videos/` for footage, voice, music and logos, `final-video/` for the exports. `launch-video init` creates them.

## Workflow (one to-do item per step)

### 0. Setup check

Run `launch-video --version`, `ffmpeg -version`, `python3 --version`, and `fc-match Inter:weight=bold`. If anything is missing, follow `references/setup.md`. Installers that need the user's password run in a terminal the user can see, and the user types the password; you never do.

**Ask:** nothing, unless something is missing. Then: "ffmpeg and Python 3.10+ are missing. Install them with Homebrew now? (needs your Mac password once)".

### 1. Website intake

Ask for the product URL and read the site deeply: every section, the demo, the wording. Take screenshots into `raw-videos/ui-site/`. Extract only what is actually there: name, one-line description, audience, the struggle, two to four features, colours, logo, CTA. Do not invent customers, numbers, or testimonials. If the logo is drawn in CSS or SVG rather than an image file, rebuild it from the site's own measurements and the favicon paths (see `references/footage-guide.md`).

**Ask (one call):**
- Language of the film (for example Portuguese (Brazil), English).
- Which city or place the audience lives in, for skyline and city shots (default: the company's home city).
- How present people should be on camera: abstract (silhouettes, hands, no faces), one person, or several (Recommended: abstract, at most one person).
- Reference videos they love (links or files).

### 2. References

Watch every reference the user sends, all the way to the end. Note structure, pace, type, colour switch, voice energy. If a link needs a login (LinkedIn, private Instagram), say so and ask for the file or a screen recording; do not approve sign-in prompts for the user.

**Ask:** "Which reference is closest to what you want, and what should we take from it?" with each reference as an option.

### 3. Song

Read `references/music-catalog.md`. Offer 3–5 tracks, or use the user's choice. **Ask the user for the audio file.** Prefer an instrumental version when the lyrics would clash with the voice. Save it in `raw-videos/`.

Measure the song before you write the shot list: tempo, bar length, where the quiet intro ends, where the full band hits, where it drops back. `launch-video analyze-beats` gives a grid; cross-check the tempo against the section boundaries (two section changes four or eight bars apart give the exact bar length).

**Ask:** "The full band comes in at mm:ss. Put the turning word exactly there?" (Recommended) and, after the choice, give the rights notice.

### 4. Two scripts, then approval

Draft two scripts with `references/script-and-shots-template.md`. One should be the **story opening**: second person, about the viewer's own decision ("There was a day you decided…"), then what they wanted, then how the routine took over, then the pain list, the struck-through answer, the question, the turn. For each script give a shot table: time, line, real picture, grade, typography, beat. Mark the colour-switch word. Write it in the film's language from the start.

**Ask:** "Which script?" with both options and "Rewrite in the story style" as a third option.

### 5. Voice

Read `references/voice-guide.md`. Before the first take, **ask** the voice's gender and energy: natural and warm (Recommended), motivational, or calm. Then generate two takes with clear direction (or record a real person). Save the chosen take in `raw-videos/`.

**Ask:** "Which take?" with each take as an option, plus "Neither — adjust the read". If the user says it is too slow, raise energy one step, not three; if it is too much, go back to natural and conversational.

Get word timings with `launch-video transcribe` (faster-whisper) or a speech-to-text tool that returns word timestamps. Correct words the transcriber misheard so they match the script, and tell the user to listen to those spots.

### 6. Music edit and audio preview

Place the voice so the turning word lands on the full-band hit (offset the voice, do not move words). Start the song on a bar line. If the chorus drops back in the middle of a line, repeat or trim whole bars so the drop lands in a pause before the closing line. Write `music-edit-points.json`, then make a rough mix and send it.

**Ask:** "Does the turning word on the band hit feel right?" before building the shot list.

### 7. Footage shortlist

Read `references/footage-guide.md`. Search licensed stock for every real shot. Show a shortlist grid with two options per shot and the black-and-white grade applied before the turn. Use the client's city for skyline shots. Keep people abstract unless the user asked otherwise. Things stock does not have (for example "a screen full of open spreadsheets") need a real screen recording: say so.

**Ask:** "Download these N clips (about X MB) into raw-videos/stock/?" Never download before a yes. Write `raw-videos/stock/CREDITS.md` after.

### 8. Missing assets become placeholders

For every recording the user still has to make, put a clearly labelled placeholder card (striped, "PLACEHOLDER · shot id", what to record, the final file name) in the shot list so the film can render now. Keep the final file name in the shot as `final_src`.

**Ask:** "Who makes the product screen recordings: you, or should I record them on this machine with demo data?"

### 9. Shot list, lint, draft

Write `shot-list.json` with one voice take per shot (group the timings to match the shots), cuts on beats in pauses, `bw` before the turn and colour after. Run `launch-video lint`, then `launch-video build <project> --snap-to-beats`.

Look at `final-video/contact-sheet.png` before you send anything. Check legibility (rule 6), the colour switch, the turning word, the end card. Fix and re-render. Then send both MP4s and the contact sheet.

**Ask:** "What should change in this draft?" with options like "Pictures", "Timing", "Words on screen", "Looks good — wait for the recordings".

### 10. Final

Swap placeholders for real recordings as they arrive (`src` ← `final_src`), re-render, and deliver: both MP4s, the contact sheet, the stock credits, the song credit and rights note, and a one-line reminder of where the colour switch and the tempo came from.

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
