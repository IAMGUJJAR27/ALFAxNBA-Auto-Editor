# Production package status

The package preserves the uploaded 2002 Kings–Lakers Game 6 source project and its 118-shot scene plan. The complete per-shot media requirements are retained in `scene_media.json.gz`; decompress it before manual editing, then update `project.json` if you change the file extension.

## Current source and media findings

- The imported `asset_manifest.csv` contains 25 records: 9 original generated graphics/backgrounds, 3 factual sources, 2 reference/discovery sources, and 11 historical/media candidates.
- Game 6 and Game 7 broadcast footage, Getty/Bridgeman event photos, and roster portraits are rights-pending. They are not downloaded or staged.
- The Chris Webber 2003 Wikimedia portrait is marked CC_LICENSE_VERIFIED in the submitted manifest, but its local file is not staged and it is not a Game 6 image.
- The Shaquille O’Neal White House image remains VERIFY_LICENSE and is not staged.
- The source register contains 18 records. Duplicate Webber/Shaq references are identified as duplicates; they must not be counted as independent corroboration.
- The 118 scene records currently have empty local media paths. The final narration recording, licensed/original music, SFX files and finished subtitle track are also not staged.

## What is required before a production render

1. Decompress `scene_media.json.gz` and populate every shot's `path` with an actual local 16:9 background or source image. The 118 shots have distinct durations, camera directions, transitions and scene-specific visual instructions.
2. For every historical photo/clip, stage the exact file and update its manifest record with verified player/event/date identity, original source, licence/permission basis and local path. Public availability is not a reuse licence.
3. For photo cards, add `photo_cards` items with `path`, `source_asset_id`, `source_line`, `x`, `y`, `width`, `rotation` and optional drift. The source asset ID must also appear in the scene's `source_asset_ids`.
4. Use real archival player photos only as contextual stills; never synthesize historical game action. Generated environments, diagrams and graphic plates must be clearly illustrative and must not be presented as source documents.
5. Stage final voiceover, licensed/original music, each required SFX cue and final time-synchronised subtitles.
6. Run the production gate. It is expected to fail until these inputs exist. Do not bypass it to force a video.

## Exact render commands

~~~bash
# Inspect missing inputs and licence/identity blockers:
PYTHONPATH=longform_studio python -m engine.pipeline --project production/project.json --check-only

# Only after every production gate item passes:
PYTHONPATH=longform_studio python -m engine.pipeline --project production/project.json
~~~

The automated self-test is deliberately synthetic. It validates the 1920×1080 renderer, separate layers, photo-card motion, cuts/dissolves/dip-to-black, ASS caption scaling, audio mix and technical QC. It does not verify archive identity, story truth, media rights or creative match. A human watch-through is still required.
