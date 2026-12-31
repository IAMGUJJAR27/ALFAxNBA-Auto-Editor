# ALFAxNBA Auto Editor — Cinematic Documentary Skills Pack

A script-driven vertical documentary renderer using Playwright + Chromium, FFmpeg and Kokoro, with source-aware visual discovery, cutouts, multiple motion-graphic templates and automated output checks.

## Claude Code skills

Thirteen project skills live under `.claude/skills/<skill-name>/SKILL.md`:

1. `documentary-director`
2. `script-writer`
3. `source-fact-checker`
4. `script-to-visual-researcher`
5. `cinematic-scene-architect`
6. `evidence-board-designer`
7. `maps-timelines-diagrams`
8. `portrait-cutout-compositor`
9. `voiceover-director`
10. `caption-voice-director`
11. `sound-designer`
12. `licensing-auditor`
13. `final-render-quality-controller`

Claude Code discovers them when opened in this repository. Claude Free on Android does not execute local Claude Code project skills; use the studio prompt builder to manually generate `incoming/editing-plan.json`.

## Renderer features

- Layered background, secondary image and transparent foreground layers with independent camera movement; nine camera presets include push, pan, drift, zoom-out, tilt, parallax and reveal.
- Twelve layouts: hero, portrait, evidence board, archival-style document, conceptual map, timeline, relationship/process diagram, statistics, quote, basketball-play diagram, context and close. Basic scene-type inference and varied motion are applied when no editing plan is supplied.
- Wikimedia Commons visual search with a per-file credits/licence manifest; user-uploaded imagery remains supported.
- Optional ComfyUI API bridge for illustrative generation when a user-controlled server and GPU are supplied.
- Optional rembg subject cutouts for scenes selected as foreground.
- Kokoro American English narration by default, configurable voice ID/speed, phrase-timed captions and original procedural scene-specific sound effects.
- FFmpeg audio mix with narration-driven music ducking, loudness normalization and subtitle burn-in; 1080×1920/30fps MP4 assembly. QA checks streams, frame rate, audio, SRT timing and long black frames, and exports a contact sheet plus JSON report.
- Python, JavaScript and JSON validation on pushes, plus a Playwright browser test of every scene template during the video build.

## Android/GitHub workflow

See [studio/README.md](studio/README.md) for Android steps and the Claude plan schema. In Actions → ALFAxNBA Documentary Build → Run workflow, paste the script into `narration_script` or upload `incoming/script.txt`; upload visuals/audio to `incoming/assets/` first.

## Cost and limitations

The standard build does not require a paid API or ComfyUI. GitHub Actions quotas apply. Optional ComfyUI generation uses compute from a server you operate; it is not free hosted GPU. Claude Free is used manually for plan creation. Phrase captions are estimated rather than phoneme-level forced alignment. Wikimedia results are candidates and must be checked for relevance and licence terms. Automated QA cannot judge factual accuracy, visual relevance or editorial quality; inspect `contact-sheet.jpg` and source credits manually. The Commons researcher uses keyword/metadata ranking, not a vision model. A downloaded image is only a candidate, not proof of the event or identity.

## Media and factual standards

- Do not invent NBA facts, dates, scores, quotes, sources or player movements.
- Do not present AI-generated art as a real photograph, broadcast clip or archival document.
- Use user-supplied or properly licensed media and follow attribution requirements.
- Keep credentials in GitHub Actions Secrets; never put them in source files.
