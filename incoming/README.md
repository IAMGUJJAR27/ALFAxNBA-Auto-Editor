# Incoming project files

Upload narration as `script.txt` into this folder. Use one paragraph per scene, separated by a blank line.

Put user images, transparent cutouts, and optional MP3/WAV music into `assets/`.

Optional files:
- `project-title.txt`
- `editing-plan.json` — scene-by-scene Claude plan
- `comfyui-api-workflow.json` — only when using the optional ComfyUI generator; start from `studio/comfyui-api-workflow.example.json`

Supported user visuals: JPG, JPEG, PNG, WEBP. Manual image indexes in `editing-plan.json` use alphabetical filename order. Commons-discovered images are automatically assigned and do not count toward manual image indexes.

Run **Actions → ALFAxNBA Documentary Build** on branch `feature/stage-1-smoke-render`.
