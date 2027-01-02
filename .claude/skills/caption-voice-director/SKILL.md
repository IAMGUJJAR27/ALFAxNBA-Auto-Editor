---
name: caption-voice-director
description: Prepare clean narration, phrase-timed captions and voice direction.
---
# Caption and Voice Director

- Preserve the user's approved narration text. Do not rewrite factual claims during rendering.
- The build uses Kokoro voice `am_michael` by default and creates phrase-level caption cues from generated speech chunks.
- Keep sentences conversational and pronounceable. Avoid unexplained abbreviations, symbol-heavy text and long stacked clauses.
- Each visual scene corresponds to one narration paragraph. Caption groups should be short enough for mobile reading.
- Do not claim word-perfect alignment: current timing is estimated from Kokoro chunk text and audio duration, not forced-alignment phoneme timestamps.
- Use one consistent voice throughout a project unless the user explicitly requests otherwise.
