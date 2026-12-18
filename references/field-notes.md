# Field notes — what users pushed back on

Real corrections from building a Portuguese launch film (a finance product, "Freedom" by Pharrell Williams as the song). Each one is now a default in the skill. Read these before the first proposal.

| Area | What we did first | What the user said | What the skill does now |
|---|---|---|---|
| Voice energy | A slow, flat read | "Way too slow and not excited" | Ask energy before the first take; default natural and warm with a smile after the turn |
| Voice energy | Jumped to a hype, trailer read | "Way too much — it has to be natural and human, and a male person" | Change energy one step at a time; ask gender up front |
| Script | A product-first script | Asked for the opening to follow the reference's story | Offer a **story opening** (second person, "there was a day you decided…") as one of the two scripts |
| References | Could not open a login-walled link | "Did you manage to get the references?" | Watch every reference end to end; ask for a file when a link needs a login |
| Song | No audio file to work with | Sent an instrumental version | Ask for the audio file in the song step; prefer an instrumental under a voice |
| Turn timing | — | Wanted the speech over the piano intro and the product when the whole band comes in | Measure the band entrance and put the turning word on it; preview the audio before the shot list |
| People | Clear, centred people in the opening and a bookend with the same actress | "Too much on the video — maybe only once" | Abstract people by default, at most one recognisable person |
| City | Generic skylines | "Find one of São Paulo" | Use the audience's city for skyline shots |
| Specific pain | Single-spreadsheet stock close-ups | "Use a lot of open Excel files/tabs" | Plan a real screen recording; stock is only a stand-in |
| Missing recordings | Waited for them | "Add placeholders" | Labelled placeholder cards so the draft renders now |
| Logo | Looked for an image file | "Get the logo from the website" | Rebuild CSS/SVG logos from computed styles and favicon paths |
| Setup | Engine could not run (Python 3.9, no ffmpeg) | "Help me install ffmpeg and Python 3.10+" | Setup check is step 0, with exact install commands |
| Fonts | Tests failed: Inter installed as `.otf`, engine looked for `.ttf` only | — | Engine now finds `.otf` and variable fonts; setup installs fontconfig |
| Legibility | Brand blue on dark footage, white text on a light card, tiny chat bubbles | (caught on the contact sheet) | Lighter accent tint for type, dark word cards, giant words for the key question, legibility check before sending |
| Subtitle boxes | A full-width grey band under the words on product screens | "the subtitles are on a huge gray block, make it just around the text" | `"plate": true` on the shot: a tight rounded box behind the spoken words only |
| Missing subtitles | Rebuilt shot list dropped `typography` on reused shots | "make sure the subtitles are across the whole video" | Set `typography` and `plate` on every spoken shot; check every line on the contact sheet |
| Voice splice | Cut the voice to add a pause, both halves played at once | "there are 2 voices overlapping" | Join pieces end to end with `concat` (silence, part A, silence, part B); transcribe the final mix before sending |
| Process | Decisions in long messages | "Ask questions and keep a to-do list" | A to-do item per step and a structured question at every gate |
