# ALFAxNBA Auto Editor — GitHub-only workflow

The project uses the existing Playwright + Chromium + FFmpeg + Kokoro renderer. No Cloudflare, R2, paid API or card setup is required for the standard build. Claude Free prepares an editing plan manually; GitHub Actions performs the render.

## Upload from Android

1. Open the repository and switch to `feature/stage-1-smoke-render`.
2. Open `incoming/` and tap **Add file → Upload files**.
3. Upload narration as `script.txt` into `incoming/`.
4. Upload images and optional music into `incoming/assets/`. Supported: JPG, JPEG, PNG, WEBP, MP3, WAV.
5. Keep one paragraph per scene, separated by a blank line. Optional labels: `[HOOK]`, `[EVIDENCE]`, `[CONTEXT]`, `[TURNING POINT]`, `[ENDING]`.
6. Optional: add `editing-plan.json` and/or `project-title.txt` to `incoming/`.
7. Commit to `feature/stage-1-smoke-render`.

For image indexes in an editing plan, number only the manually uploaded image files in alphabetical filename order. The automatic Commons files are excluded from those manual indexes. Use a transparent PNG directly or set `foreground_index` for an opaque subject image that should be cut out.

## Script-to-visual discovery

Before rendering, `scripts/find-visuals.py` searches Wikimedia Commons for a visual candidate for each script paragraph. It only downloads metadata-labelled public-domain or permissive licences and writes `output/visual-credits.json`. The finder may return no result or a visually unsuitable result; review every result and its file page before publishing. If an image is selected manually in the plan, it takes priority over the Commons candidate.

## Optional open-source AI image generation (ComfyUI)

The default build does not require a GPU or AI image service. For original illustrative backgrounds, you can optionally connect an accessible ComfyUI server:

1. Run ComfyUI on a GPU machine/server you control, and install a compatible checkpoint model.
2. Copy `studio/comfyui-api-workflow.example.json` to `incoming/comfyui-api-workflow.json`; replace `YOUR_CHECKPOINT.safetensors` with the exact installed checkpoint filename. Or export your own workflow using **Save (API Format)**.
3. Keep the tokens `{{POSITIVE_PROMPT}}`, `{{NEGATIVE_PROMPT}}`, `{{SEED}}` and `{{FILENAME_PREFIX}}` in the matching node inputs. The example already contains them.
4. In GitHub repository **Settings → Secrets and variables → Actions → New repository secret**, add `COMFYUI_URL` with the server's reachable base URL. Add `COMFYUI_API_KEY` if your server requires a bearer/API key.
5. In `editing-plan.json`, set `generate_visual: true` to force generation for a scene, and optionally provide a specific `visual_prompt`. Without that flag, generation is only attempted for scenes still lacking a discovered or uploaded image.

This is an optional bridge to a ComfyUI server you operate or have permission to use. It does **not** provide free hosted GPU compute. A server must be reachable by GitHub Actions. Never expose an unauthenticated ComfyUI instance to the public internet. Generated images are illustrative assets, not historical evidence, official NBA imagery, or proof of an event. The generation cap defaults to two images per build to avoid exhausting runner time. The rest of the build continues when ComfyUI is not configured.

## Scene types and editing plan

Supported types: `hero`, `portrait`, `evidence`, `document`, `map`, `timeline`, `diagram`, `stats`, `quote`, `game`, `context`, `close`.

Supported motion: `slow_push`, `pan_left`, `pan_right`, `drift`, `hold`.

Supported scene sound cues: `impact`, `whoosh`, `paper`, `click`, `riser`, `thump`, `none`.

Claude Free prompt (paste your script and the image list after this instruction):

```text
Act as a senior investigative NBA documentary director and motion-graphics editor. Return ONLY valid JSON with top-level style, voice, voice_speed and scenes. Use voice `am_michael` and voice_speed `1.0` unless you know another voice ID available in the installed Kokoro model. Allowed speed range is 0.85–1.15. Create exactly one scene per blank-line-separated script paragraph and keep narration unchanged. Select from: hero, portrait, evidence, document, map, timeline, diagram, stats, quote, game, context, close. Use restrained charcoal, archival paper, warm amber and muted red; realistic photo layers; depth, purposeful camera motion and varied layouts. Avoid neon, robots, repeated cards, generic slideshows and text-heavy screens.

Never invent facts, dates, locations, statistics, quotes, sources, player movement or relationships. Use quote only for exact sourced wording. Use document text only from an actual supplied source. Use timeline events, stats, map points, diagram nodes/edges or court points only when the script or provided sources support them. Do not represent AI art as real documentary evidence.

Return this scene-object structure (omit unused optional properties):
{
  "type": "hero|portrait|evidence|document|map|timeline|diagram|stats|quote|game|context|close",
  "kicker": "short uppercase label",
  "visual": "short headline",
  "detail": "short supporting line",
  "panel_tag": "graphic heading",
  "panel_title": "graphic title",
  "panel_note": "metadata",
  "stamp": "short stamp",
  "source_label": "verified source label only",
  "document_title": "real document title",
  "document_date": "verified date",
  "document_text": "short source excerpt",
  "quote": "exact sourced quote",
  "attribution": "verified speaker/source",
  "image_index": 1,
  "foreground_index": null,
  "secondary_image_index": null,
  "motion": "slow_push|pan_left|pan_right|drift|hold",
  "sfx": "impact|whoosh|paper|click|riser|thump|none",
  "visual_prompt": "illustrative background prompt only",
  "generate_visual": false,
  "events": [{"date":"verified date","title":"event","detail":"short note"}],
  "stats": [{"title":"card heading","value":"verified fact or metric","note":"context"}],
  "nodes": [{"label":"supported node"}],
  "edges": [{"from":0,"to":1}],
  "route_points": [{"x":18,"y":60,"label":"point"}],
  "court_points": [{"x":20,"y":68}]
}
Image indexes refer to the manually uploaded images in alphabetical filename order. Set unused indexes to null. Use foreground_index only for a clear subject that can be separated. Set generate_visual true only when an illustrative background should replace the discovered/uploaded visual. Use no generated faces, logos, fake documents, fake quotes or fake source material.

SCRIPT:
[PASTE SCRIPT]

MANUALLY UPLOADED IMAGE FILENAMES IN ALPHABETICAL ORDER:
[PASTE FILENAMES]
```

Save the JSON as `incoming/editing-plan.json`.

## Render

1. Open **Actions → ALFAxNBA Documentary Build**.
2. Tap **Run workflow**, select `feature/stage-1-smoke-render`, then run.
3. Download artifact `alfaxnba-documentary-build` after the run succeeds.

The artifact includes the MP4, narration WAV, phrase-timed SRT captions, original procedural SFX, visual-credit manifest and quality report.

## Included Claude Code skills

The repository contains thirteen skills under `.claude/skills/`: documentary direction, script writing, source fact-checking, visual research, scene architecture, evidence/document design, maps/timelines/diagrams, portrait cutouts, voiceover direction, caption direction, sound design, licensing audit and final quality control. These are project instructions for Claude Code, not executable features and not an API entitlement in Claude Free.

## Honest limitations

- ComfyUI image generation requires your own reachable server and compute. It is not included as free hosted GPU.
- Commons discovery is a candidate finder, not a guarantee that each result is relevant or cleared for every use. Inspect credits and licence conditions.
- Phrase captions are estimated from Kokoro text chunks and audio duration; they are not yet phoneme-level forced alignment.
- Automatic QA checks output integrity, dimensions, audio presence/non-silence and expected artifacts. It cannot judge factual truth, visual relevance, cutout quality or editorial taste.
- GitHub Free has Actions usage and storage limits. Unlimited cloud rendering is not possible.
- Claude Free does not automatically run as a backend. You use it manually to create `editing-plan.json`.

Use only media you own or are licensed to use. Do not upload copyrighted NBA broadcast footage or player photos unless you have permission or a valid licence.
