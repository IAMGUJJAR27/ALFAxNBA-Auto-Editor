# ALFAxNBA Auto Editor — Script-Only Documentary Build

Paste one narration script into **Actions → ALFAxNBA Documentary Build → Run workflow → narration_script**. The system creates the scene plan automatically; no editing-plan JSON, manual image list, Claude prompt or uploaded assets are required for a normal build.

## Automatic pipeline

1. **Script director:** splits the narration into scenes and selects documentary layouts, camera motion, graphic direction, sound cues and delivery style.
2. **Story research:** searches Wikipedia for per-scene research leads and short extracts; these are not automatic fact approvals. **Visual research:** searches Wikimedia Commons separately for every scene and downloads up to two distinct, permissively licensed candidates per beat: a background and a foreground/cutout candidate. A file is assigned to at most one scene in a build. It records source pages, credits and confidence. Unmatched scenes use designed editorial graphics rather than an unrelated repeated photo.
3. **Narration direction:** Kokoro generates the American-English voiceover. Scene-level pacing varies by narrative intent, punctuation adds sentence pauses, and reveal/impact/document keywords trigger small SFX accents at the spoken phrase—not only at the start of a scene.
4. **Synchronized edit:** each scene duration is derived from its spoken narration segment. Its own background, optional transparent foreground cutout, graphics, motion and sound cues run on that scene's timeline.
5. **Render:** Playwright/Chromium and FFmpeg produce a 1080×1920, 30fps MP4 with phrase captions, original procedural sound effects and music ducking.
6. **Two quality passes:** pass 1 checks file integrity, audio/video streams, resolution, frame rate, scene timing, captions and expected outputs. Pass 2 scans the encoded MP4 for long black gaps, audio clipping and scene-timeline integrity. Both reports are included in the artifact.

## Run it from Android

1. Open [the feature branch](https://github.com/IAMGUJJAR27/ALFAxNBA-Auto-Editor/tree/feature/stage-1-smoke-render).
2. Open [Actions](https://github.com/IAMGUJJAR27/ALFAxNBA-Auto-Editor/actions).
3. Select **ALFAxNBA Documentary Build** → **Run workflow**.
4. Paste the complete script into **narration_script**. Leave other inputs blank unless you want a title.
5. Tap **Run workflow** and wait for both quality passes to finish.
6. Download **alfaxnba-documentary-build** from the completed run.

Use blank lines to separate story beats/scenes. Keep each paragraph focused on one beat for the closest visual/narration alignment.

## Included project skills

Thirteen Claude Code skills remain under `.claude/skills/` for deeper manual creative work. They are not required for the script-only workflow and do not execute automatically in Claude Free on Android.

## Sample video regression tests

Every push to the feature branch starts **ALFAxNBA Two-Script Sample Video Test**. It creates separate Jordan–Kobe and Bad Boys Pistons sample MP4s using deterministic, explicitly labelled synthetic test plates (`NOT ARCHIVAL`). This isolates renderer regression checks from Wikimedia availability/rate limits. These plates are never used by the production build. The test checks scene variety, per-scene asset uniqueness, narration sync, encoded MP4 integrity and both QA passes. It does **not** prove historical photo identity, archive rights or source research quality; those are checked separately by the source-aware production researcher and fail-closed asset gate.

## Important limits — no false promises

- The voice engine is Kokoro TTS. The director varies speed and inserts timed pauses; it does not provide a controllable human actor's full emotional performance. Natural emphasis still depends on script punctuation and model prosody.
- Wikimedia Commons research is automated candidate discovery, not proof that an image shows the exact player, game or moment. Check the included source/credit report and watch the MP4 before publishing.
- If a scene has no sufficiently relevant licensed photo, the editor uses its documentary graphic layout rather than inserting a misleading image.
- AI image generation is optional through a ComfyUI server and GPU you control. GitHub Actions does not provide unlimited free hosted image generation. The standard script-only build uses researched image candidates and designed graphics.
- Two automated QA passes do not replace a human watch-through for factual accuracy, emotional quality or editorial taste.
- Captions are phrase-timed, not exact word-level forced alignment.
- GitHub Actions usage limits apply. Unlimited cloud renders cannot be promised.
- Do not present generated illustrations as real NBA archival photographs or broadcast footage. Use media you own or are licensed to use.


## Additional ALFANBA documentary skills

The following 15 skill instruction files were added from the supplied Documentary Studio and Production Kit archives under `.claude/skills/`:

- Studio: cinematic editor, cinematic visual generator, motion graphics, quality inspector, scriptwriter, sound design, visual researcher and voiceover director.
- Production Kit: documentary editor, quality inspector, visual generator, sound designer, voiceover director, motion graphics, documentary scriptwriter and NBA visual researcher.

These are Claude skill instructions for planning and reviewing work. They do not automatically run Python code or replace the existing GitHub Actions renderer. The source ZIPs also contain standalone Python skill modules and a separate long-form rendering engine; those executable modules have not been merged into the current Shorts pipeline, because their project schema and renderer are separate and need an integration pass before they can safely run here.
