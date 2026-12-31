---
name: cinematic-scene-architect
description: Design layered cinematic scenes and select the renderer's scene templates and motion.
---
# Cinematic Scene Architect

Build a clear visual hierarchy for every scene: background, primary subject, optional secondary image, foreground cutout, text, graphic element and restrained texture.

## Supported scene types
`hero`, `portrait`, `evidence`, `document`, `map`, `timeline`, `diagram`, `stats`, `quote`, `game`, `context`, `close`.

## Supported motion
`slow_push`, `pan_left`, `pan_right`, `drift`, `hold`.

## Composition
- Use `image_index` for a background or main subject, `foreground_index` for a person/object cutout, and `secondary_image_index` for a supporting photograph.
- Only select `foreground_index` when the subject is clearly separable. The build runs background removal for that image.
- Keep headline and detail copy short enough to read on a phone. Avoid placing critical text over a face.
- Alternate wide context, close portraits, evidence, diagrams and timelines for visual rhythm.
- Do not create ungrounded facts in graphic labels.
