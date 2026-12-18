# Style guide — signature launch-video look

Visual reference: `assets/style-reference-sheet.jpg` (in the launch-video repository).
The frames are an example of the form. Any logo or product name in that sheet is incidental. Every new project uses its own brand, its own words, and its own real footage.

## Format

| Item | Spec |
|---|---|
| Frame rate | 24 fps by default. `project.json` can set another integer fps. |
| Exports | 1920×1080 (16:9) and 1080×1920 (9:16), each framed natively. Never pad a vertical clip into 16:9. |
| Length | 60–90 s for a launch film. Tests and previews may be shorter. |
| Video codec | H.264, yuv420p, CRF ~20, maxrate ~4.2M, `+faststart` |
| Audio | AAC 192k, 48 kHz stereo |
| Safe areas (9:16) | Keep key text out of the top ~14% and the bottom ~20%, where platform UI sits. The engine places 9:16 type inside that band. |

## Project folders

| Folder | What goes in it |
|---|---|
| `references/` | Real reference videos, stills, and `links.md`. Looking only. |
| `raw-videos/` | Real footage, real photos, product UI captures, voice takes, and music. |
| `final-video/` | The 16:9 export, the 9:16 export, and the contact sheet. |

`launch-video init` creates all three. The engine reads media from `raw-videos/` and writes exports to `final-video/`.

## Real footage only

Every photograph and every video clip in the film is real:

- free real stock the project has a licence for (Pexels, Unsplash, Pixabay, and the like)
- footage or photography the user shot or supplied
- real product screenshots and real screen recordings of the product

Do not use AI-generated images or AI-generated video, and do not suggest tools that make them. Kinetic type, chat bubbles, feature cards, calendars, detection brackets, and the end card are drawn in code. Those are motion graphics, not fake photography. A photo inside a bubble or card must be a real file the user supplied.

The sample project under `examples/sample-project/` is a pytest fixture made of colour plates and a test tone. It is marked `footage_policy: synthetic-test`. A real project stays on `real-only`, and the renderer refuses missing files, `lavfi:` sources, and paths that look model-generated.

## Story arc in pictures

The song's actual shape is the backbone. Listen to it before locking shots. The usual arc:

1. **Black-and-white past / struggle.** Desaturated (`hue=s=0,eq=contrast=1.10:brightness=0.015`). Simple, human, "before" imagery. Longer shots if the opening of the song is quiet.
2. **The maze / chaos.** Faster cuts on the heaviest music. Often a music-only passage of a few seconds. Cut on beats. No captions if the pictures are doing the work.
3. **The turn.** Still black and white through the first half of the turning question. The words follow the voice, including its pause.
4. **Colour turning point.** On the payoff words, the picture switches **hard to colour**. No fades. No silence: the music is already in its next section.
5. **Product in colour.** Kinetic UI: chat bubbles, feature cards, lists. Real product UI when the user has it, code-drawn templates when they don't.
6. **Soft close + end card.** Logo, one-line promise, CTA, website. Hold the end card ~4–6 s while the music resolves.

## Voice cadence and the beat

Two clocks, on purpose.

- **Words follow the voice.** Word cards use `vo-timings.json`. A word appears at its spoken start and stays where the full line will sit, so the line does not jump. Pauses in the read stay pauses on screen. Do not quantise words onto the beat grid.
- **Pictures follow the song.** Shot changes snap to beats and downbeats that fall in a pause or a music-only gap. `launch-video mix-music` (or `analyze-beats`) writes `tempo_bpm`, `beats`, `downbeats`, `energy`, and `arc` into `music-edit-points.json` from the edited bed. `render --snap-to-beats` and `snap-shots` move interior cuts onto that grid without landing on a word and without shrinking a shot below about a third of a second. Each snapped shot records `cut_beat`, and `t0_raw` / `t1_raw` keep the pre-snap times.
- **Energy follows the recording, not a template.** If the analysis marks the opening as quiet, hold shots. If the climax is dense, cut on downbeats. If the landing falls away, let the end card sit. `suggest-cuts` proposes boundaries from pauses in the read, then pulls them onto the nearest legal beat.

Match the song you actually have. A slow hymn does not get trailer cutting. A driving track does not get eight-second holds through the peak.

## Texture

- Film grain on photographed shots: `noise=alls=5:allf=t`.
- Subtle vignette: `vignette=PI/3.6`.
- Colour grade: `eq=contrast=1.05:saturation=1.06:brightness=0.01` plus grain and vignette.
- Sunrise / beauty plates: `eq=contrast=1.07:brightness=0.018:saturation=1.08`, lighter grain, `vignette=PI/4`.
- Designed plates (UI, end card): light grain only, `noise=alls=3:allf=t`.
- Gentle Ken Burns push, zoom ~1.08 (16:9) / ~1.10 (9:16), unless a shot overrides `zoom`.
- Hard cuts. No crossfades between shots.

## Typography

- Words-first: spoken words appear as kinetic type, one word at a time, synced to the voiceover timings.
- Font: a bold grotesque (Inter Bold, weight 700), with DejaVu Sans Bold or Liberation Sans Bold if Inter is not installed. Set `brand.font` to a family name or a `.ttf` path.
- Tracking about -0.04 em. Soft drop shadow.
- Case: lowercase by default. Short acronyms such as "AI" stay in caps. Trailing punctuation stays.
- Colours: off-white `#EBEBEB` for ordinary words. The brand accent for key words and for strikethroughs. The reference sheet uses a green strikethrough on the idea being rejected ("one more app"); set `"strike": true` on those words, or list them on the shot as `"strike": ["one", "more", "app"]`. A word with `"lead": true` sits smaller above the line.
- Giant word cards for list beats. Centred.
- Sizes (16:9): normal 140 px for ≤3 words, 88 px for ≤6, 72 px otherwise. Cards 150 px for ≤2 words, else 110 px. Top placement 64–72 px at y≈0.13. Low placement 64 px at y≈0.78.
- Sizes (9:16): normal 96 / 68 / 58 px at y≈0.58. Cards 110 / 84 px at y≈0.48. Top 54–60 px at y≈0.22. Low 56 px at y≈0.70.
- Only the words that belong to the current shot are shown.

## Product beats and detection boxes

- Chat template: incoming and outgoing bubbles on a light canvas. Outgoing bubbles use a tint of the accent. Optional voice bars and a real photo. No third-party app chrome and no logos you do not own.
- Feature-card template: a row (or a 9:16 grid) of cards — a line of type, a photo, a small calendar, or a voice form. Cards pop on their `appear` time, which should sit on the voice or on a beat inside the shot.
- Optional detection brackets: thin corner ticks and a short label that states what the product did ("invoice ready"). Use them only when the product is acting on something. Never box a face or a hand. Never print a confidence score. Never use them as decoration. `cv` is `[label, x, y, w, h, style]` with fractional coordinates. `style` is `bw` or anything else for the accent.
- End card: logo if `brand.logo` exists, otherwise a monogram. Name, tagline, CTA, URL.

## Content rules

- No third-party logos or brand marks unless the user owns them or has permission.
- No identifiable real people unless the user supplies the footage and approves it.
- Never invent customers, traction, testimonials, or numbers. Figures inside a UI mock must be obviously illustrative or supplied by the user.
- No AI-generated visuals. See above.

## Audio

- Voiceover: a natural recorded human voice. Do not pitch-correct it or run a heavy denoise. `assemble-vo` applies an optional 80 Hz high-pass and nothing else.
- Music starts before the voice. The opening is clearly audible.
- Ducking on the music bed (then smoothed over ~80 ms): ~0.55 in the music-only intro, ~0.26 under speech, 1.00 in a gap whose id contains "heavy", ~0.70 in a "calm" gap, ~0.85 in other music-only gaps, ~0.60 on an end-card gap.
- Music-only gaps: a short intro, a heavy chaos passage, an optional breath after the turning line, a release, the end card.
- Zero silence anywhere, including across the colour switch. Segments crossfade; they do not open a hole.
- The music fades out over the last stretch of the film (about 2 s on a full-length cut, shorter on a short timeline).

## Shot-list fields

`shot-list.json` is an ordered array. Shots tile the timeline: each `t1` meets the next `t0`.

| Field | Meaning |
|---|---|
| `id` | Unique shot id |
| `t0`, `t1` | Start and end, seconds, on the film |
| `t0_raw`, `t1_raw` | Times before a beat snap. Written by `--snap-to-beats`. |
| `cut_beat` | Beat the cut landed on, when snapped |
| `beat_snap` | True when this cut moved |
| `src`, `src9` | Real footage, relative to the project. `src9` is an optional 9:16 plate. |
| `kind` | `stock`, `clip`, `still`, `sunrise`, or `template` |
| `template` | For `kind: template`: `solid`, `wordcard`, `chat`, `features`, `calendar`, `endcard` |
| `grade` | `bw`, `color`, `sunrise`, `clean`, `none` |
| `take` | Voiceover take id whose words are shown |
| `typography` | `normal`, `card`, `top`, `low`, `none` |
| `plate` | `true` for a tight dark rounded box behind the words being spoken (or `"#RRGGBBAA"`). Use it on every shot with spoken words over light or busy footage; never a full-width band. |
| `strike` | Words to strike through, in addition to flags on the timings |
| `ss`, `bias`, `loop`, `zoom`, `extra_vf` | In-point, crop bias (`c` or `r`), loop, Ken Burns zoom, extra ffmpeg filters (end them with a comma) |
| `fill` | Hex colour for a solid word-card plate |
| `messages` | Chat bubbles: `{side, text, appear, voice, photo}` |
| `cards` | Feature cards: `{title, kind, body, appear, photo}` |
| `cv` | `[label, x, y, w, h, style]` or null |
| `title` | Calendar plate caption |

`messages[].photo` and `cards[].photo` must be real image files.

## Voiceover timings

```json
{
  "duration": 75.0,
  "drop_at": 41.2,
  "takes": [
    {"id": "past", "kind": "speech", "text": "line", "start": 1.0, "end": 2.4,
     "words": [{"word": "line", "start": 1.0, "end": 1.4, "key": true, "strike": false, "lead": false}]},
    {"id": "gap_heavy", "kind": "gap", "start": 14.0, "end": 18.0}
  ]
}
```

`drop_at` is the colour switch. It should be the start of the payoff word. `assemble-vo` sets it from `turning_word` when that word is in a take.

Full script shape: `references/script-and-shots-template.md`.
