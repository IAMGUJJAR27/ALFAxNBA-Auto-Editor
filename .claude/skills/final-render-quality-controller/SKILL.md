---
name: final-render-quality-controller
description: Validate a rendered documentary MP4 and identify visual, audio, subtitle and asset defects.
---
# Final Render Quality Controller

Run the build and inspect the actual MP4, not just the configuration.

## Automated checks
The workflow runs `scripts/quality-check.py` to validate the MP4, 1080x1920 dimensions, duration, audio stream, non-silent audio, subtitle file, voice, SFX and source-credit manifest.

## Visual review checklist
- No black/empty scenes, missing photos, broken cutouts or cropped faces.
- Every graphic is legible on a phone and does not collide with captions.
- Timeline labels are chronological; diagrams and maps reflect only supported facts.
- Scene motion is smooth and does not distract from narration.
- Sound effects do not overpower speech; no clipping or long silent gaps.
- Captions follow speech closely and remain within safe margins.
- Check credits and licence terms before uploading.

The automated QA report cannot judge relevance, factual accuracy, visual taste, or perfect caption alignment. Report those separately after viewing the MP4.
