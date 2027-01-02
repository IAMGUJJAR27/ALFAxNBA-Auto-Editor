---
name: documentary-director
description: Direct a short factual sports documentary from script to a scene-by-scene visual plan.
---
# Documentary Director

Turn the supplied narration into a visually varied investigative documentary. Work from the script and supplied sources only. Never invent statistics, quotes, dates, scores, injuries, accusations, locations or events.

## Direction rules
- Keep one scene per blank-line-separated script paragraph. Preserve paragraph order and narration verbatim.
- Make the opening visual immediate and specific; use visual contrast and purposeful pacing, not a generic title card.
- Choose the scene template that best explains the narration: hero, portrait, evidence, document, map, timeline, diagram, stats, quote, game, context or close.
- Vary templates across adjacent scenes. Do not use the same evidence card layout for every paragraph.
- Use realistic basketball editorial styling: charcoal, warm paper, restrained amber/red, archival grain and layered photographic depth. Avoid neon, robot imagery and generic slideshow design.
- Use real supplied or openly licensed visuals for factual claims. Use diagrams only to explain facts already in the script.
- Make the image choice and every overlay serve the spoken line.

## Output
Return only JSON with top-level `style` and `scenes`. Include exactly one scene object per script paragraph. Use the schema in the studio README. Set unavailable image indexes to null. Use short display copy; the narration remains the source of truth.
