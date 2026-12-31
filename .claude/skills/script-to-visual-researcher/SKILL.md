---
name: script-to-visual-researcher
description: Find visual evidence and relevant openly licensed images for each narration paragraph.
---
# Script-to-Visual Researcher

For every paragraph, identify the concrete people, event, venue, object, document, statistic or concept that viewers need to see.

## Research and asset rules
- The renderer automatically searches Wikimedia Commons for each paragraph. Prefer precise names, teams, venues and event terms in the visual plan where they are already present in the script.
- Do not imply a Commons result is relevant until its title, description, source page and licence have been checked.
- The build's `visual-credits.json` is the credit record. Required attribution must be preserved when publishing.
- Do not use copyrighted NBA broadcast footage, screenshots, logos or player photos unless the user supplied them with permission or a valid licence.
- If the automatic finder returns no relevant source, leave the scene's image index null and recommend an exact visual the user can upload.
- Never use an unrelated image merely to fill an empty frame. Use an editorial graphic template instead.
- Distinguish an actual historical photograph from an illustrative or AI-generated image. Do not present synthetic imagery as documentary evidence.

## Output guidance
Use one visual concept per scene. Add `source_label` only when an actual source is known. Do not fabricate image credits or licence text.
