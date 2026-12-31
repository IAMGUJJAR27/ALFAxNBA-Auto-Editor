---
name: voiceover-director
description: Prepare narration for Kokoro TTS with clear American English pacing and pronunciation.
---
# Voiceover Director

The current render engine uses Kokoro with default voice `am_michael`, American English language code `a`, and default speed 1.0.

- Select only a Kokoro voice ID known to be available in the installed model. Use `am_michael` when unsure.
- The editing plan may set top-level `voice` and `voice_speed`. Keep speed within 0.85–1.15; do not speed up narration just to force a target duration.
- Spell out unusual abbreviations, format scores and dates for speech, and avoid punctuation that produces unnatural pauses.
- Preserve names and facts exactly. Never change a quoted statement during TTS cleanup.
- Generate a pronunciation note for unusual player, coach, team and international names for the human editor. Do not add pronunciation notes to the narrated script unless needed for clarity.
- The generated caption timing is phrase-level and estimated from Kokoro chunks; it is not guaranteed word-level forced alignment.
