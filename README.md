# ALFAxNBA Auto Editor — Cinematic Documentary Skills Pack

This repository contains a script-driven vertical documentary renderer and ten Claude Code project skills. The editing system uses Playwright + Chromium for animated scene capture, FFmpeg for final MP4 assembly and audio mixing, Kokoro for narration, Wikimedia Commons for optional open-licence visual discovery, and rembg for selected portrait cutouts.

## Claude Code skills

The skills live in `.claude/skills/<skill-name>/SKILL.md`:

1. `documentary-director`
2. `script-to-visual-researcher`
3. `cinematic-scene-architect`
4. `evidence-board-designer`
5. `maps-timelines-diagrams`
6. `portrait-cutout-compositor`
7. `sound-designer`
8. `caption-voice-director`
9. `licensing-auditor`
10. `final-render-quality-controller`

Claude Code discovers project skills from `.claude/skills/` when opened in this repository. Ask Claude Code to use the relevant skills to prepare `incoming/editing-plan.json`. These are instruction files, not executables and not a way to unlock Claude Code inside the Claude Free Android app.

## Renderer features

- Layered photographic background, secondary-image and transparent foreground planes with camera movement and depth.
- Distinct hero, portrait, evidence-board, document, map, timeline, relationship-diagram, statistics, quote, basketball-play, context and closing layouts.
- Script-aware Wikimedia Commons candidate discovery with a per-asset credit/licence manifest.
- Optional ComfyUI API bridge for original illustrative image generation when the user provides an accessible server and API-format workflow.
- Optional rembg portrait/object background removal for scenes selected as foreground cutouts.
- Kokoro narration, phrase-timed captions and original procedural scene-specific sound cues.
- FFmpeg voice/music/SFX mixing, subtitle burn-in and MP4 assembly.
- Automated output checks for MP4 structure, vertical resolution, duration, audio presence/non-silence and expected render files.

## Android/GitHub workflow

See [studio/README.md](studio/README.md) for upload instructions, the editing-plan schema, ComfyUI optional configuration, licensing notes, and the Actions render steps.

## Cost and capability limits

The standard build requires no paid API and does not require ComfyUI. GitHub Actions quotas apply. Optional AI image generation uses compute from a ComfyUI server you operate; it is not free hosted GPU. Claude Free is used manually for editing-plan creation. The renderer and QA must still be tested with a real script and assets; automated checks cannot judge storytelling quality, factual accuracy or visual relevance.

## Media and factual standards

- Do not invent NBA facts, dates, scores, quotes, sources or player movements.
- Do not present AI-generated artwork as real archival evidence.
- Use user-supplied or properly licensed media; inspect every licence and attribution requirement before publishing.
- Keep credentials in GitHub Actions Secrets, never in the repository.
