---
name: voiceover-director
description: Direct Kokoro narration pacing, pauses and dramatic delivery for each script beat.
---
# Voiceover Director

The automatic script director assigns a delivery mode to every scene: hook, tension, impact, reflective, confident or payoff.

- Use the same American-English voice throughout for documentary continuity; default `am_michael`.
- Apply scene-specific speed between 0.85 and 1.15. Slower pacing supports tension/reflection; slightly faster pacing supports impact.
- Add a deliberate pause after each scene and punctuation-sensitive gaps between TTS chunks. Scene visuals remain on screen for the exact narration segment and its planned dramatic hold.
- Preserve the user's narration text and facts. Do not rewrite quotes, names, dates or statistics.
- Kokoro expresses some intent through punctuation and model prosody, but does not provide full human-actor emotional controls. Never claim that speed changes guarantee a particular emotion.
- Captions are phrase-timed from generated TTS chunks, not exact word-level forced alignment.
