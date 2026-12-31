# ALFAxNBA Auto Editor — Script-Only Run

The normal workflow needs **only one input: your narration script**. It runs on GitHub Actions with the existing Playwright + Chromium + FFmpeg + Kokoro renderer. No Cloudflare account, payment details, R2 bucket, paid API or Claude editing plan is required.

## Android steps

1. Open the [feature branch](https://github.com/IAMGUJJAR27/ALFAxNBA-Auto-Editor/tree/feature/stage-1-smoke-render).
2. Open [GitHub Actions](https://github.com/IAMGUJJAR27/ALFAxNBA-Auto-Editor/actions).
3. Select **ALFAxNBA Documentary Build** → **Run workflow**.
4. Paste the full script into **narration_script**. Blank lines separate scenes/story beats. Leave the title blank if you do not need an override.
5. Run the workflow.
6. Wait for **Quality pass 1** and **Quality pass 2** to succeed.
7. Download **alfaxnba-documentary-build**.

You do not need to upload photos or create `editing-plan.json`. The system searches for per-scene visual candidates automatically and uses editorial graphics when it cannot find a suitable image.

## What happens automatically

- Directs the script into a sequence of documentary scenes.
- Chooses layouts, camera movement, graphics, scene sound cues and a delivery mode.
- Searches Wikimedia Commons for each scene and records visual source/licence metadata.
- Generates Kokoro American-English narration with scene-specific pacing and timed pauses.
- Times every visual scene to its narration segment.
- Renders vertical 1080×1920 / 30fps MP4, captions, sound effects and music mix.
- Runs two separate automated QA passes and exports both reports plus a contact sheet.

## Voice delivery

The director uses a single consistent American-English voice. It adjusts speaking speed by story beat and inserts pauses after sentences and scenes. This adds rhythm and tension, but Kokoro does not expose full human-actor emotional controls; listen to the result before publishing.

## Visual research and factual safety

Wikipedia research leads and Wikimedia Commons visual candidates are collected per scene. Commons candidates are filtered by licence metadata and matched against each script paragraph. A candidate is not proof of identity or event accuracy. When no good candidate is found, the system does not reuse an unrelated photo; it relies on the scene's designed graphic treatment. Check `visual-credits.json`, `visual-research-report.json` and the contact sheet.

Optional AI illustration generation still requires a ComfyUI server and GPU that you control. No free hosted GPU is included. Never present AI artwork as real archival evidence.

## Two quality passes

- **Pass 1:** MP4 streams, vertical resolution, frame rate, duration, audio presence, scene timeline, caption timing and expected outputs.
- **Pass 2:** encoded playback scan for long black gaps, audio peak/clipping risk, scene timing consistency and review-sheet availability.

The checks can reject technical defects, but cannot verify the historical truth of a photo, judge whether narration sounds emotionally convincing, or replace watching the full MP4. GitHub Actions quotas apply.
