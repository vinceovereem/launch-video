# Voice guide — a natural human read

The voice carries the first half of the film over a quiet intro. It has to sound like a person telling their own story, not an advert.

## Default direction

Start here unless the user asks for something else:

> Natural, sincere, conversational, like someone who has sat in that chair telling a friend their story. Medium pace, warm, not theatrical.

Change the energy only at the structure points:

| Where | Direction |
|---|---|
| The struggle (first lines) | natural, warm, medium pace |
| "But the month became routine" (the pain list) | a bit more weight |
| Before the turning question | a short pause |
| After the colour switch (product) | lighter, a little more energy, a smile in the voice |
| Close | settle back down, unhurried |

## Ask before the first take

- **Gender / voice type** (for example male, female, no preference).
- **Energy**: natural and warm (Recommended), motivational, calm.
- **Language and accent** (for example Portuguese, Brazil).

A user who sends a motivational-speaker reference usually still wants a *natural* person, just with more life than a flat read. Read the reference for energy, not for a performance to copy.

## Adjust one step at a time

What happened in a real project, and the fix:

1. First read was **too slow and not excited** → the next read went to full hype.
2. Full hype was **"way too much — it has to be natural and human"** → back to natural, conversational, with a smile in the product half.

So: when a read is too flat, raise energy **one** step (add warmth, slightly faster, a smile), not straight to motivational. When it is too much, go back to the default direction above.

## Takes

- Generate or record **two takes** of the same direction and let the user pick. Say what each costs if the tool charges credits.
- With a text-to-speech connector (for example ElevenLabs `eleven_v4`), put direction tags inline: `[natural, sincere, conversational…]`, `[a bit more weight]`, `[short pause]`, `[lighter, a little more energy, a smile in the voice]`.
- Pick the voice from the connector's voice list for the right language; never guess a voice id.
- A synthetic voice is a scratch track. Say that a real person can re-record the chosen read later.

## After the pick

1. Save the take in `raw-videos/` (keep the original file).
2. Get word timings: `launch-video transcribe` with faster-whisper, or a speech-to-text tool with word timestamps.
3. Correct words the transcriber misheard so they match the script (for example "sexta" heard as "a cesta", "AGF" heard as "A GF"). Tell the user the timestamps to listen to, in case the voice really said the wrong word.
4. Place the voice on the film timeline by adding silence in front so the turning word lands on the full-band hit. Do not move individual words.
