# ALFAxNBA Auto Editor — GitHub-only workflow

No Cloudflare, R2, Worker, card, or paid API setup is required. GitHub Actions runs the renderer. Claude Free is used manually to prepare the optional editing plan.

## Upload from Android

1. Open this repository and switch to branch `feature/stage-1-smoke-render`.
2. Open the `incoming` folder.
3. Tap **Add file → Upload files**.
4. Upload your narration as **`script.txt`** into `incoming/`.
5. Upload your images/audio into **`incoming/assets/`**. Accepted: JPG, JPEG, PNG, WEBP, MP3, WAV. Use only media you own or are licensed to use. A transparent PNG can be used as a foreground cutout.
6. Optional: upload `editing-plan.json` into `incoming/` (Claude Free can create it using the prompt below), and/or edit `project-title.txt`.
7. Commit the upload to **`feature/stage-1-smoke-render`**.

Keep one script paragraph per scene, separated by a blank line. Optional paragraph labels: `[HOOK]`, `[EVIDENCE]`, `[CONTEXT]`, `[TURNING POINT]`, `[ENDING]`.

## Generate the video

1. Open the repository **Actions** tab.
2. Select **ALFAxNBA Documentary Build**.
3. Tap **Run workflow**, select branch `feature/stage-1-smoke-render`, then run it.
4. When the run is green, open it and download artifact **`alfaxnba-documentary-build`**. The MP4 is inside the ZIP.

## Optional Claude Free editing plan

Paste your script and asset filenames into Claude Free with this instruction:

```text
Act as a premium investigative NBA documentary editor. Create a scene-by-scene editing plan for a vertical 9:16, 1080x1920, 30fps short. Use realistic sports photography, layered depth, restrained charcoal/warm-amber editorial design, evidence boards, court diagrams, timelines, strong typography, purposeful camera movement and concise captions. Avoid neon, robots, generic slideshows, fabricated facts and invented sources. Use only the uploaded asset filenames listed below. Return ONLY valid JSON with exactly one scene per script paragraph:
{"style":"cinematic-investigative","scenes":[{"type":"hero|evidence|context|close","kicker":"short uppercase label","visual":"short headline","detail":"supporting line","panel_tag":"label","panel_title":"short title","panel_note":"metadata","stamp":"short stamp","image_index":1,"foreground_index":2,"motion":"slow_push|pan_left|pan_right|hold","sfx":"impact|whoosh|paper|none"}]}
Set image_index and foreground_index to null if not applicable. foreground_index should only refer to a transparent PNG. Do not add facts.
SCRIPT:
[PASTE SCRIPT]
ASSET FILENAMES (images numbered in the order listed):
[PASTE IMAGE FILENAMES]
```

Save Claude's JSON response as `incoming/editing-plan.json`. The plan is optional; without it, the renderer creates a basic scene plan.

## Current capabilities and limits

- GitHub Actions: Playwright + Chromium + FFmpeg render; Kokoro generates narration; captions and locally synthesized transition SFX are included; optional music bed is mixed.
- Target output: 1080×1920, 30fps MP4.
- Upload is through GitHub's own repository UI, not a separate upload website. This avoids exposing a GitHub token in a public page.
- This is not unlimited compute: GitHub Free usage quotas and run limits apply. No Claude API automation is included.
- The renderer is an evolving template. It must be visually checked against the supplied reference after a real project render; identical quality is not guaranteed yet.
- Do not upload copyrighted NBA broadcast footage or images unless you have permission or a valid licence.
