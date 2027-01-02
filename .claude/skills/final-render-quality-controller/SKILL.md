---
name: final-render-quality-controller
description: Run two independent technical/playback QA passes on the finished documentary MP4.
---
# Final Render Quality Controller

The workflow runs two required checks after the MP4 is encoded.

## Pass 1 — structure and synchronization
- Confirm MP4/audio streams, 1080×1920 dimensions, 30fps and duration.
- Confirm the scene timeline matches the encoded video.
- Validate caption timing and required narration, SFX, research and visual-credit reports.
- Create a contact sheet for visual review.

## Pass 2 — encoded playback integrity
- Scan for long black gaps.
- Check audio peak/clipping risk.
- Confirm every scene has a valid timing entry.
- Confirm the contact sheet and pass-1 report exist.
- Combine both results into `quality-report.json`.

## Human review still required
Watch the full MP4. Automated checks cannot prove that a historical photo shows the correct player/event, judge whether the voice sounds emotionally convincing, validate factual claims, or replace editorial judgement. Review research leads, source credits and licence terms before publishing.
