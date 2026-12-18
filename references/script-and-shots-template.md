# Script and shot suggestions — template

Use this after the website intake, the song choice, and the style confirmation. Propose **two scripts** (for example one emotional, one direct), each with a shot list, and get approval before recording or rendering.

The song that was chosen is the backbone. Pace the lines and the cuts to its tempo and to the arc `mix-music` measured (`quiet_open`, `build`, `climax`, `lift`, `landing`). Do not impose a generic trailer rhythm on a slow piece, or a slow hold on a fast one.

Pictures are real footage, real photography, real product UI, or code-drawn type and templates. Do not propose AI-generated images or AI-generated video.

## 1. Intake summary (fill from the website)

| Field | Value |
|---|---|
| Website | |
| Company / product name | |
| What it does (one sentence) | |
| Audience | |
| Main problem it solves ("the struggle") | |
| Key features (2–4) | |
| Brand colours (background, dark text, accent, canvas) | |
| Logo file | |
| Tone of voice | |
| CTA (exact wording from the site, or agreed with the user) | |
| Languages worth a second line (optional) | |

Save inspiration links in the project's `references/links.md`. Put footage, UI captures, the voice, and the music in `raw-videos/`.

## 2. Script structure (60–90 s)

Keep lines short and spoken. Mark key words in **bold**; they get the accent on screen. Mark a rejected phrase you want struck through.

```
[MUSIC ONLY — intro, in the song's tempo, often ~1 s. Music is already playing.]

ACT 1 — BEFORE / STRUGGLE (black and white)
1. The past        "<how it used to be, simply>."
2. The maze        "<now, for [audience], it's a maze.>"
                   "<pain point>. <pain point>. <pain point>."
                   "<it got too complicated>."

[MUSIC ONLY — heaviest section of THIS song. Cut on beats. Length follows the music, often ~4 s.]

ACT 2 — THE TURN (black and white until the payoff)
3. What changed    "<something new arrived>."
4. Turning line    "<and what if [problem] was just…>"
                   "<the simple promise>?"          <- COLOUR SWITCHES ON HERE
                                                      music is already in its next section
                                                      no silence

ACT 3 — PRODUCT AND CLOSE (colour)
5. Product         "<how you use it>."
                   "<what it does, 1>."
                   "<what it does, 2>."

[MUSIC ONLY — release, length follows the song]

6. Close           "<today we're launching [brand]>," or "<meet [brand]>,"
                   "<one-line promise>."
                   "<CTA>."
[END CARD — logo, promise, website / CTA. Hold while the music lands, often 4–6 s.]
```

Writing rules:

- Only claims the website supports. No invented customers, numbers, or testimonials.
- Use the CTA the user approves.
- Keep the turning line as a two-part question so the colour switch has a landing word. That word's start time is `drop_at`.
- Leave the pauses the reader will actually take. The word cards follow those pauses. The picture cuts move to the nearest beat inside them.
- Aim for about 130–160 spoken words for 60–75 s, more for 90 s. If the song is slow, fewer words. If it is fast, shorter phrases, not a rushed paragraph.
- A struck-through phrase (the thing the product refuses to be) is marked `"strike": true` in the timings.

## 2b. Story opening (second person) — offer this as one of the two scripts

Users responded best to a script that opens on the viewer's own story, the way motivational reels do. Second person, short spoken lines, no product name until the turn.

```
[PIANO / QUIET INTRO — voice starts about 1 s in]

ACT 1 — THE DECISION (black and white)
"There was a day you decided to take care of a whole company's money."
"You wanted <what they hoped for: clarity, control, a calm month-end>."

ACT 2 — THE ROUTINE TOOK OVER (black and white, a bit more weight)
"But the month became routine."
"<pain>. <pain>. <pain>."               <- one picture per pain, cut on beats
"And the answer is always… one more spreadsheet."   <- strike "one more spreadsheet"

THE QUESTION (short pause before it)
"What if your <job / team> could be…"
"<free>?"                                <- turning word ON the full-band hit, colour switches here

ACT 3 — PRODUCT (colour, lighter voice, a smile)
"<feature as an outcome>." x 3–5, one screen recording each
"<the everyday question>? <the instant answer>."    <- e.g. "Can we pay on Friday? Yes."

CLOSE (music drops back — land the line in the pause)
"Because the final word is still yours."
[END CARD — logo, promise, CTA, URL]
```

Write it in the film's language from the start (for example Brazilian Portuguese); do not translate an English draft at the end. Keep each line to what a person can say in one breath.

## 3. Shot suggestion table

| # | Time | VO line | Picture | Source | Grade | Type | Beat |
|---|---|---|---|---|---|---|---|
| 1 | 0:00–… | (music) / line 1 | Opening "before" image | real stock or user footage | bw | normal | on a beat after the downbeat, music already audible |
| 2 | … | list words | One real image per fragment, or a word card | real still / template solid | bw | card | cut in the pause, on a beat |
| … | turning payoff | payoff words | Hard cut to colour. No fade. | real footage or solid + type | color | card | the cut is the beat at `drop_at` |
| … | product | product lines | Real product UI, or the chat / feature templates | user UI or template | color | top / none | pops on the spoken word or the beat |
| … | (none) | End card | Logo, promise, CTA, URL | template endcard | clean | none | hold through the landing |

Source types:

- `stock` — a real free-licence clip or photo. Write the licence next to the file in `raw-videos/`.
- `user footage` — something the user shot or supplied.
- `user UI` — a real screenshot or screen recording of the product.
- `template` — type, bubbles, cards, calendar, end card, drawn by `launch-video`.

Do not list a generated still or a generated clip as a source.

After the voice is recorded, run `assemble-vo` or `transcribe`, then `mix-music`, then `suggest-cuts`. Adjust the table so each cut sits on a pause and on a beat. Render with `--snap-to-beats`.

## 4. Example `project.json`

Paths assume the three folders from `launch-video init`.

```json
{
  "project": {
    "name": "example-launch",
    "website": "https://example.com",
    "duration_s": 75.0,
    "fps": 24,
    "exports": ["16x9", "9x16"]
  },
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
    "tagline": "one line, in the brand voice.",
    "cta": "<approved CTA>",
    "url_on_end_card": "example.com"
  },
  "voiceover": {
    "file": "raw-videos/vo-clean.wav",
    "timings": "raw-videos/vo-timings.json",
    "takes": "raw-videos/vo-takes.json",
    "natural_unpolished": true,
    "turning_word": "<first word of the payoff>"
  },
  "music": {
    "title": "<chosen track>",
    "artist": "<artist>",
    "file": "raw-videos/music.wav",
    "edit_points": "music-edit-points.json",
    "bed": "raw-videos/music-bed.wav",
    "mix": "raw-videos/mix.wav"
  },
  "style": {
    "bw_until_turning_line": true,
    "hard_colour_switch": true,
    "grain": "noise=alls=5:allf=t",
    "vignette": "vignette=PI/3.6",
    "word_case": "lower"
  },
  "encode": {"preset": "veryfast", "crf": 20},
  "shots": "shot-list.json",
  "outputs": {
    "16x9": "final-video/example-launch-16x9.mp4",
    "9x16": "final-video/example-launch-9x16.mp4",
    "contact_sheet": "final-video/contact-sheet.png"
  }
}
```

## 5. `music-edit-points.json`

```json
{
  "source": "raw-videos/music.wav",
  "licence": "<fill in after the song is chosen>",
  "duration": 75.0,
  "hit_src": 0.0,
  "hit_dest": 0.0,
  "drop_dest": 0.0,
  "segments": [
    {"name": "quiet_open", "dest": 0.0, "src": 0.0, "until": 40.0, "xfade_in": 0.0},
    {"name": "release", "dest": 40.0, "src": 40.0, "until": 75.0, "xfade_in": 0.9}
  ],
  "gaps": {"intro": [0.0, 1.0], "heavy": [12.0, 16.0], "endcard": [69.0, 75.0]},
  "tempo_bpm": 92.0,
  "beats": [0.4, 1.05],
  "downbeats": [0.4],
  "arc": [{"name": "quiet_open", "start": 0.0, "end": 8.0, "dynamic": true}]
}
```

- `dest` is where a segment starts on the film. `src` is where it starts in the recording. `until` is where the next segment takes over.
- `hit_dest` is where the heaviest hit should land. `drop_dest` is the colour switch. The bed must be continuous across `drop_dest`.
- `beats` and `arc` are written by `mix-music` from the edited bed. Do not hand-invent a tempo and then ignore the file.

## 6. Voice timings

Word timings drive the type. Get them with `launch-video transcribe` (faster-whisper, optional) or `launch-video transcribe --whisper-json`, or with `assemble-vo` from a takes file. Correct anything that does not match the ear. The read stays natural: no pitch correction, no heavy noise reduction.
