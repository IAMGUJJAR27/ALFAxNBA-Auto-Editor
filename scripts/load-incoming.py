from pathlib import Path
import json, os, re, shutil

ROOT = Path(__file__).resolve().parents[1]
INCOMING = Path(os.environ.get("ALFAXNBA_INCOMING_DIR", ROOT / "incoming")).resolve()
ASSETS = INCOMING / "assets"
PROJECT = Path(os.environ.get("ALFAXNBA_PROJECT_DIR", ROOT / "projects" / "nba")).resolve()
DEST = PROJECT / "assets" / "uploaded"
PROJECT.mkdir(parents=True, exist_ok=True)
DEST.mkdir(parents=True, exist_ok=True)

script_path = INCOMING / "script.txt"
if not script_path.is_file():
    raise SystemExit("Missing incoming/script.txt. Upload your narration script to the incoming folder, then run this workflow again.")

raw = script_path.read_text(encoding="utf-8").strip()
def split_scenes(raw_text):
    scenes = []
    for paragraph in [p.strip() for p in re.split(r"\n\s*\n", raw_text) if p.strip()]:
        sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'])", paragraph) if x.strip()]
        if not sentences:
            sentences = [paragraph]
        group, words = [], 0
        for sentence in sentences:
            count = len(sentence.split())
            if group and (len(group) >= 2 or words + count > 34):
                scenes.append(" ".join(group))
                group, words = [], 0
            group.append(sentence)
            words += count
        if group:
            scenes.append(" ".join(group))
    return scenes
paragraphs = split_scenes(raw)
if not paragraphs:
    raise SystemExit("incoming/script.txt is empty.")

title = os.environ.get("PROJECT_TITLE", "").strip()
if not title and (INCOMING / "project-title.txt").is_file():
    title = (INCOMING / "project-title.txt").read_text(encoding="utf-8").strip()
title = title or "ALFAxNBA Documentary"

plan = {}
plan_path = INCOMING / "editing-plan.json"
if plan_path.is_file():
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"editing-plan.json is invalid JSON: {exc}")
planned = plan.get("scenes", []) if isinstance(plan, dict) else []
if planned and len(planned) != len(paragraphs):
    raise SystemExit(f"Editing plan has {len(planned)} scenes but script has {len(paragraphs)} paragraphs. Keep exactly one scene per paragraph.")

marker_types = {"HOOK": "hero", "EVIDENCE": "evidence", "CONTEXT": "context", "TURNING POINT": "evidence", "ENDING": "close"}

def infer_scene_type(text, fallback):
    """Choose a graphic layout from explicit narrative cues without adding facts."""
    lower = text.lower()
    if re.search(r'["“][^"”]{8,}["”]', text):
        return "quote"
    if re.search(r"\b(?:19|20)\d{2}\b|\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2}\b", lower):
        return "timeline"
    if re.search(r"\b(?:score|scored|record|average|percent|percentage|points|rebounds|assists|steals|blocks|salary|contract|million|billion|statistic|stats)\b", lower):
        return "stats"
    if re.search(r"\b(?:possession|shot clock|three.point|three pointer|defense|offense|pick.and.roll|court|playbook|basketball play)\b", lower):
        return "game"
    if re.search(r"\b(?:court filing|official report|memo|document|letter|investigation|evidence|lawsuit|complaint|transcript|recorded call)\b", lower):
        return "document" if re.search(r"\b(?:memo|document|letter|filing|transcript)\b", lower) else "evidence"
    if re.search(r"\b(?:connected|connection|relationship|network|influenced|influence|through intermediaries|linked to)\b", lower):
        return "diagram"
    return fallback
clean, markers = [], []
for paragraph in paragraphs:
    match = re.match(r"^\[(HOOK|EVIDENCE|CONTEXT|TURNING POINT|ENDING)\]\s*", paragraph, re.I)
    markers.append(marker_types.get(match.group(1).upper()) if match else None)
    clean.append(re.sub(r"^\[(HOOK|EVIDENCE|CONTEXT|TURNING POINT|ENDING)\]\s*", "", paragraph, flags=re.I).strip())

if ASSETS.exists():
    shutil.rmtree(DEST)
DEST.mkdir(parents=True, exist_ok=True)
images, auto_images, auto_foregrounds, music = [], {}, {}, ""
for file in sorted(ASSETS.iterdir()) if ASSETS.exists() else []:
    if not file.is_file():
        continue
    suffix = file.suffix.lower()
    if suffix not in [".jpg", ".jpeg", ".png", ".webp", ".mp3", ".wav"]:
        continue
    target = DEST / file.name
    shutil.copy2(file, target)
    rel = str(target.relative_to(ROOT))
    if suffix in [".jpg", ".jpeg", ".png", ".webp"]:
        auto_match = re.match(r"auto_visual_scene_(\d+)_(bg|fg)", file.stem)
        if auto_match:
            (auto_images if auto_match.group(2) == "bg" else auto_foregrounds)[int(auto_match.group(1))] = rel
        else:
            images.append(rel)
    elif not music:
        music = rel

segments = []
for i, paragraph in enumerate(clean):
    scene = planned[i] if planned else {}
    fallback = markers[i] or ("hero" if i == 0 else ("close" if i == len(clean)-1 else ("evidence" if i % 2 else "context")))
    kind = scene.get("type") or infer_scene_type(paragraph, fallback)
    if kind not in ["hero", "evidence", "context", "close", "portrait", "document", "map", "timeline", "diagram", "stats", "quote", "game"]:
        kind = fallback
    motion_presets = ["slow_push", "pan_left", "drift", "zoom_out", "parallax", "reveal", "tilt", "pan_right"]
    row = {"type": kind, "motion": str(scene.get("motion") or motion_presets[i % len(motion_presets)]), "text": paragraph, "visual": str(scene.get("visual") or paragraph[:58].upper()), "detail": str(scene.get("detail") or "ALFAxNBA · DOCUMENTARY")}
    for key in ["kicker", "panel_tag", "panel_title", "panel_note", "stamp", "motion", "sfx", "source_label", "document_date", "document_title", "quote", "attribution", "map_label", "metric_label", "visual_prompt", "delivery"]:
        if scene.get(key) is not None:
            row[key] = str(scene[key])
    for key in ["events", "stats", "nodes", "edges", "route_points", "court_points", "highlight_terms", "redactions"]:
        if isinstance(scene.get(key), list):
            row[key] = scene[key]
    if isinstance(scene.get("document_text"), str):
        row["document_text"] = scene["document_text"]
    if scene.get("generate_visual") is True:
        row["generate_visual"] = True
    try:
        row["voice_speed"] = max(0.85, min(1.15, float(scene.get("voice_speed", 1.0))))
    except (TypeError, ValueError):
        row["voice_speed"] = 1.0
    try:
        row["pause_after"] = max(0.08, min(1.5, float(scene.get("pause_after", 0.2))))
    except (TypeError, ValueError):
        row["pause_after"] = 0.2
    # Prefer an explicitly selected image, then the matching discovered visual.
    auto_match = auto_images.get(i + 1)
    idx = scene.get("image_index")
    if isinstance(idx, int) and 1 <= idx <= len(images):
        row["image"] = images[idx - 1]
    elif auto_match:
        row["image"] = auto_match
    foreground_match = auto_foregrounds.get(i + 1)
    if foreground_match:
        row["foreground_image"] = foreground_match
    idx = scene.get("foreground_index")
    if isinstance(idx, int) and 1 <= idx <= len(images):
        row["foreground_image"] = images[idx - 1]
    idx = scene.get("secondary_image_index")
    if isinstance(idx, int) and 1 <= idx <= len(images):
        row["secondary_image"] = images[idx - 1]
    segments.append(row)

# Fail closed: the renderer must never receive a narration beat without a real local image.
missing_assets = []
for scene_index, segment in enumerate(segments, 1):
    image_value = segment.get("image")
    image_path = (ROOT / image_value).resolve() if image_value else None
    if not image_path or not image_path.is_file() or image_path.stat().st_size < 4000:
        missing_assets.append({"scene": scene_index, "text": segment.get("text", "")[:160],
                               "expected_asset": image_value or "none"})
if missing_assets:
    report_dir = Path(os.environ.get("ALFAXNBA_OUTPUT_DIR", ROOT / "output")).resolve()
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "asset-gate-report.json"
    report = {"passed": False, "stage": "load-incoming fail-closed check",
              "missing_assets": missing_assets,
              "message": "Rendering blocked: every scene requires a downloaded real image. No placeholder fallback is allowed."}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit("ASSET VALIDATION FAILED — missing scene assets; rendering stopped.")

voice = str(plan.get("voice") or "am_michael")
if not re.fullmatch(r"[A-Za-z0-9_]+", voice):
    voice = "am_michael"
try:
    voice_speed = max(0.85, min(1.15, float(plan.get("voice_speed", 1.0))))
except (TypeError, ValueError):
    voice_speed = 1.0

story = {
    "title": title,
    "eyebrow": "ALFAxNBA · DOCUMENTARY",
    "voice": voice,
    "voice_speed": voice_speed,
    "language": "a",
    "segments": segments,
    "assets": {"hero_image": images[0] if images else (auto_images.get(1) or ""), "music_bed": music}
}
(PROJECT / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Loaded project: {title} | scenes: {len(segments)} | uploaded images: {len(images)} | discovered backgrounds: {len(auto_images)} | foregrounds: {len(auto_foregrounds)} | music: {'yes' if music else 'no'}")
