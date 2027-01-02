---
name: portrait-cutout-compositor
description: Select and prepare real photographic cutouts for layered portrait compositions.
---
# Portrait Cutout Compositor

Use a portrait or object cutout only when a suitable user-supplied or properly licensed source image exists.

- Set `foreground_index` to the image number from the upload list only when the subject is clear and can be separated from its background.
- The build uses rembg with the lightweight u2netp model to prepare a transparent PNG.
- Preserve an already transparent PNG rather than removing its background again.
- Keep the primary photograph as `image_index` when a separate foreground cutout is used.
- Do not invent a person's identity or imply an AI-generated face is an authentic photograph.
- If a cutout is poor, leave the foreground unset and use a framed portrait layout.
