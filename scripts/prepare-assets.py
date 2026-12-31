#!/usr/bin/env python3
"""Create transparent foreground layers for scenes explicitly marked by the edit plan."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "projects" / "nba" / "story.json"
if not STORY.is_file():
    raise SystemExit("Missing projects/nba/story.json")
story = json.loads(STORY.read_text(encoding="utf-8"))
out_dir = ROOT / "projects" / "nba" / "assets" / "cutouts"
out_dir.mkdir(parents=True, exist_ok=True)
scenes = story.get("segments", [])
selected = [(index, scene) for index, scene in enumerate(scenes, 1) if scene.get("foreground_image")]
if not selected:
    print("No foreground cutouts requested; skipping rembg installation/runtime.")
    raise SystemExit(0)
try:
    from PIL import Image
    from rembg import new_session, remove
except Exception as exc:
    raise SystemExit("Foreground cutout requested, but Pillow/rembg is unavailable. Install requirements-visual.txt. " + str(exc))

session = None
cache = {}
created = 0
for index, scene in selected:
    rel = scene.get("foreground_image")
    if not rel:
        continue
    source = (ROOT / rel).resolve()
    if not source.is_file():
        print(f"[WARN] Scene {index}: foreground file missing: {rel}")
        scene.pop("foreground_image", None)
        continue
    target = out_dir / (source.stem + "-transparent.png")
    key = str(source)
    if key not in cache:
        with Image.open(source) as im:
            image = im.convert("RGBA")
            alpha = image.getchannel("A")
            extrema = alpha.getextrema()
            if extrema[0] < 255:
                cutout = image
                print(f"[INFO] Scene {index}: existing alpha channel preserved.")
            else:
                if session is None:
                    session = new_session("u2netp")
                cutout = remove(image, session=session).convert("RGBA")
            cutout.save(target, format="PNG", optimize=True)
        cache[key] = str(target.relative_to(ROOT))
        created += 1
    scene["foreground_image"] = cache[key]

STORY.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Foreground preparation complete: {created} cutout(s) processed.")
