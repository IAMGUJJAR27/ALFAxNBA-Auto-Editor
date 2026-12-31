#!/usr/bin/env python3
"""Optional ComfyUI image generation for scenes with no Commons or uploaded visual.

Requires COMFYUI_URL and incoming/comfyui-api-workflow.json exported in API format.
Insert {{POSITIVE_PROMPT}}, {{NEGATIVE_PROMPT}}, {{SEED}} and optionally
{{FILENAME_PREFIX}} in the relevant workflow node inputs before exporting.
"""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
import copy
import json
import os
import re
import time

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "incoming"
ASSETS = INCOMING / "assets"
STORY = ROOT / "projects" / "nba" / "story.json"
WORKFLOW = INCOMING / "comfyui-api-workflow.json"
BASE_URL = os.environ.get("COMFYUI_URL", "").strip().rstrip("/")
API_KEY = os.environ.get("COMFYUI_API_KEY", "").strip()
NEGATIVE = "text, watermark, logo, fake document, fake statistics, fake quote, distorted anatomy, extra fingers, low quality, blurry, oversaturated, neon cyberpunk"
if not BASE_URL or not WORKFLOW.is_file():
    print("[INFO] ComfyUI generation skipped. Set COMFYUI_URL and add incoming/comfyui-api-workflow.json to enable it.")
    raise SystemExit(0)
if not STORY.is_file():
    print("[INFO] Story has not been loaded yet; ComfyUI generation skipped.")
    raise SystemExit(0)

story = json.loads(STORY.read_text(encoding="utf-8"))
ASSETS.mkdir(parents=True, exist_ok=True)
template = json.loads(WORKFLOW.read_text(encoding="utf-8"))
headers = {"Content-Type": "application/json", "User-Agent": "ALFAxNBA-Auto-Editor/1.0"}
if API_KEY:
    headers["Authorization"] = "Bearer " + API_KEY
    headers["X-API-Key"] = API_KEY

def replace_tokens(value, positive, seed, prefix):
    if isinstance(value, dict):
        return {k: replace_tokens(v, positive, seed, prefix) for k, v in value.items()}
    if isinstance(value, list):
        return [replace_tokens(v, positive, seed, prefix) for v in value]
    if isinstance(value, str):
        return (value.replace("{{POSITIVE_PROMPT}}", positive)
                     .replace("{{NEGATIVE_PROMPT}}", NEGATIVE)
                     .replace("{{SEED}}", str(seed))
                     .replace("{{FILENAME_PREFIX}}", prefix))
    return value

def request_json(url, payload=None, timeout=45):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))

def download_image(image_info, target):
    params = {"filename": image_info["filename"], "subfolder": image_info.get("subfolder", ""), "type": image_info.get("type", "output")}
    req = Request(BASE_URL + "/view?" + urlencode(params), headers=headers)
    with urlopen(req, timeout=90) as response:
        payload = response.read()
    if len(payload) < 4000:
        raise RuntimeError("ComfyUI returned an unexpectedly small image.")
    target.write_bytes(payload)

def has_auto_image(index):
    return any(ASSETS.glob(f"auto_visual_scene_{index:03d}.*"))

def prompt_for(scene):
    specific = str(scene.get("visual_prompt") or "").strip()
    if specific:
        base = specific
    else:
        base = str(scene.get("visual") or scene.get("text") or "basketball documentary atmosphere")
    return (
        "Create an original illustrative background asset for a vertical 9:16 investigative sports documentary. "
        + base
        + ". Editorial photography-inspired composition, cinematic lighting, realistic materials, restrained charcoal and warm amber palette, "
        "strong negative space for titles, subtle archival texture. This is an illustration, not documentary evidence. "
        "Do not depict a real named athlete, real match moment, official logo, readable text, statistic, quote, newspaper, or fake source."
    )

max_scenes = max(1, int(os.environ.get("COMFYUI_MAX_SCENES", "2")))
generated_count = 0
for index, scene in enumerate(story.get("segments", []), 1):
    forced = scene.get("generate_visual") is True
    if generated_count >= max_scenes:
        print(f"[INFO] ComfyUI generation cap reached ({max_scenes}); remaining scenes use discovered or uploaded visuals.")
        break
    target = ASSETS / f"auto_visual_scene_{index:03d}.png"
    if target.is_file() and forced:
        scene["image"] = str(target.relative_to(ROOT))
        continue
    if not forced and (scene.get("image") or has_auto_image(index)):
        continue
    positive = prompt_for(scene)
    prefix = f"alfaxnba_scene_{index:03d}"
    payload = replace_tokens(copy.deepcopy(template), positive, 10000 + index, prefix)
    serialized = json.dumps(payload)
    if "{{POSITIVE_PROMPT}}" in serialized:
        print("[WARN] Workflow has no replaced positive-prompt placeholder; check exported API workflow.")
        raise SystemExit(2)
    try:
        submitted = request_json(BASE_URL + "/prompt", {"prompt": payload, "client_id": "alfaxnba-auto-editor"})
        prompt_id = submitted.get("prompt_id")
        if not prompt_id:
            raise RuntimeError("ComfyUI did not return prompt_id: " + str(submitted)[:500])
        print(f"[INFO] Queued scene {index}: {prompt_id}")
        result = None
        for _ in range(300):
            history = request_json(BASE_URL + "/history/" + str(prompt_id))
            result = history.get(str(prompt_id))
            if result and result.get("outputs"):
                break
            time.sleep(3)
        if not result or not result.get("outputs"):
            raise TimeoutError("ComfyUI generation did not finish within 15 minutes.")
        images = []
        for node_output in result["outputs"].values():
            images.extend(node_output.get("images", []))
        if not images:
            raise RuntimeError("Completed ComfyUI prompt did not return an image output.")
        download_image(images[0], target)
        scene["image"] = str(target.relative_to(ROOT))
        generated_count += 1
        print(f"[OK] Generated illustrative scene {index}: {target.name}")
    except (HTTPError, URLError, TimeoutError, RuntimeError, ValueError) as exc:
        print(f"[WARN] ComfyUI scene {index} skipped: {exc}")
        # The rest of the free Commons/upload workflow continues.

STORY.write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
