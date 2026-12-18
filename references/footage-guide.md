# Footage guide — stock, people, places, placeholders, logos

## Stock search

- Search licensed stock (Pexels, Pixabay, Unsplash) per shot, landscape, 1080p or better.
- Show a **shortlist grid**: two options per shot, the first one your pick, with creator, resolution and length. Apply the black-and-white grade to pre-turn shots in the preview so the user judges them as they will appear.
- **Ask before downloading**, with the number of clips and an estimated size. Then download the 1080p file of each clip, check it plays (duration, size, frame rate), and write `raw-videos/stock/CREDITS.md` with the clip link and creator.
- Look at frames across each clip and set `ss` (start second) to the moment that matters: the curtain opening, the sun in frame. Long timelapses change a lot; pick the second that sells the line.

## People on camera

Default to **abstract**: silhouettes, hands, backs, figures far away, no faces. Users found clear, centred people "too much on the video". Keep at most one recognisable person in the whole film unless the user asks for more. Do not build a story on one actor appearing twice unless the user wants it.

## Places

Skyline and city shots use **the audience's city** (for a Brazilian finance product: São Paulo, not a generic skyline). Check the clip's description or tags really name the city.

## Things stock does not have

Specific workplace pain often has no stock clip: "a screen full of open spreadsheet tabs", a particular ERP export, a WhatsApp from the accountant. Those need a **real screen recording** with fictional data and realistic file names (`Orcamento_2026_v5_final.xlsx`, one cell with `#REF!`). Say so early, and put a placeholder in until it exists. Single-spreadsheet close-ups from stock are a stand-in, not the answer.

## Placeholders

Never block the draft on a missing recording. For every shot that waits on the user:

- Make a 1920×1080 card that cannot pass for footage: light background, diagonal stripes, dashed border, `PLACEHOLDER · s16`, a title, what to record, and the final file name and length.
- In `shot-list.json`: `"kind": "still"`, `"src": "raw-videos/product-demo/16-dashboard.placeholder.png"`, `"final_src": "raw-videos/product-demo/16-dashboard.mp4"`, `"placeholder": true`.
- When the recording arrives, set `src` to `final_src`, set `kind` back to `screen` or `stock`, and re-render.

## Logos

Many sites draw the logo in CSS or inline SVG, so there is no logo file to download.

1. Read the logo element's computed styles in the browser (sizes, gaps, colours, opacities, font, letter-spacing).
2. Check `favicon*.svg` and inline SVGs: they often contain the real letter paths.
3. Rebuild the logo as SVG from those measurements and paths, render PNGs (a mark-only version for the end card, plus light- and dark-background lockups), and compare it with the site.
4. The end card background is dark: use a white or light mark there.

## Legibility on screen

- The brand accent that works on the website may be too dark for type on dark footage. Use a lighter tint of the brand colour for on-screen words and keep the original for the logo.
- Text is drawn white: put word cards on dark fills, never on light canvas.
- Do not lay giant words over busy UI screenshots; use a dark word card, or `low` typography over calm footage.
- The payoff word on the colour switch reads best in white over the image.
- Chat bubbles render small; for the key question of the film use a giant word card instead.
- Product UI is usually light; white words on top of it need `"plate": true` on the shot: a tight dark box around just the spoken words. Do not use a full-width `drawbox` band in `extra_vf`: people read it as a huge grey block. Check it on the contact sheet.
- Every shot that carries words needs `typography` set. A shot without it shows no subtitles, so when you rebuild a shot list, copy `typography` and `plate` onto every new or reused shot and check the contact sheet for missing words.
