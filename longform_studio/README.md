# ALFANBA Long-Form Studio (16:9)

This is a separate 16:9 documentary path. It does not replace or change the existing vertical Shorts workflow. The original 118-shot scene plan, source register and rights manifest are now included under `production/`.

## Output target

- 1920×1080, 30 fps, progressive H.264
- 12–15 minutes (720–900 seconds)
- 48 kHz stereo AAC
- Narration-led mix at -16 LUFS integrated, -1.5 dBTP target
- Layered backgrounds, separate secondary cards, transparent foreground cutouts and original motion graphics
- Per-scene cuts, dissolves and dip-to-black transitions
- Scene-timed subtitles, music ducking and timecoded SFX

## Engineering checks

Run locally from the repository root:

~~~bash
sudo apt-get install ffmpeg
python -m pip install pillow
PYTHONPATH=longform_studio python -m unittest discover -s longform_studio/tests -v
PYTHONPATH=longform_studio python -m engine.self_test --output-dir output/longform-studio-self-test
~~~

The self-test uses generated environments, a geometric illustration and a test tone. It proves only that the rendering pipeline composites layers, transitions, subtitles and audio. It is deliberately not archival media or a finished documentary.

## Production gate

The production renderer is intentionally fail-closed. It will not produce a publishable documentary unless the project contains:
- A source register and scene-by-scene asset manifest.
- Local source files for the actual scenes.
- Authenticity checks and documented rights clearance for all historical NBA footage/photos/documents.
- Final narration, licensed/original music, scene-specific SFX and final synchronised subtitles.

A Commons or NBA search result is a lead, not a reuse licence. A factual source URL is not a media asset. A generated background is not an archival photograph. Do not bypass these checks to force an MP4.

The production command is:

~~~bash
PYTHONPATH=longform_studio python -m engine.pipeline --project longform_studio/production/project.json --check-only
~~~

The current uploaded Studio package reports 118 planned shots but no staged scene media. Its original gate report lists NBA/Game 6 media as rights-pending. Therefore the current production gate is expected to block. That is correct behaviour, not a failed renderer regression test.
