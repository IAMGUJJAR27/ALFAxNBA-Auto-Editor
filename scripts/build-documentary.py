from pathlib import Path
import json
import re
import numpy as np
import soundfile as sf
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "projects" / "nba" / "story.json"
OUT = ROOT / "output"
OUT.mkdir(parents=True, exist_ok=True)
SAMPLE_RATE = 24000

def srt_time(seconds):
    ms = max(0, round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def add_phrase_captions(target, start, duration, text):
    words = re.findall(r"\S+", text.strip())
    if not words or duration <= 0:
        return
    groups, current = [], []
    for word in words:
        candidate = current + [word]
        if current and (len(candidate) > 5 or len(" ".join(candidate)) > 34):
            groups.append(current)
            current = [word]
        else:
            current = candidate
    if current:
        groups.append(current)
    weights = [max(1, sum(len(w) + 0.5 for w in group)) for group in groups]
    total = sum(weights)
    cursor = start
    for group, weight in zip(groups, weights):
        end = start + duration if group is groups[-1] else cursor + duration * weight / total
        target.append((cursor, end, " ".join(group)))
        cursor = end

def add_sfx(buffer, start_seconds, kind, rng):
    if kind in ("", None, "none", "off"):
        return
    presets = {
        "impact": (0.48, 0.18, 72, 38, "impact"),
        "whoosh": (0.62, 0.12, 900, 120, "noise"),
        "paper": (0.34, 0.13, 1900, 600, "paper"),
        "click": (0.12, 0.12, 1450, 950, "tone"),
        "riser": (0.72, 0.10, 120, 780, "tone"),
        "thump": (0.30, 0.20, 58, 42, "impact")
    }
    if kind not in presets:
        kind = "whoosh"
    seconds, amplitude, f0, f1, shape = presets[kind]
    offset = int(max(0, start_seconds) * SAMPLE_RATE)
    length = min(int(seconds * SAMPLE_RATE), len(buffer) - offset)
    if length <= 0:
        return
    t = np.arange(length, dtype=np.float32) / SAMPLE_RATE
    progress = t / max(seconds, 0.001)
    if shape == "noise":
        noise = rng.normal(0, 1, length).astype(np.float32)
        envelope = np.sin(np.pi * np.clip(progress, 0, 1)) ** 1.5
        wave = noise * envelope
    elif shape == "paper":
        noise = rng.normal(0, 1, length).astype(np.float32)
        envelope = np.exp(-t * 13) * (0.45 + 0.55 * np.sin(2 * np.pi * 17 * t) ** 2)
        wave = noise * envelope
    elif shape == "impact":
        noise = rng.normal(0, 1, length).astype(np.float32)
        freq = f0 + (f1 - f0) * progress
        tone = np.sin(2 * np.pi * freq * t)
        envelope = np.exp(-t * 11)
        wave = (0.72 * tone + 0.28 * noise) * envelope
    else:
        freq = f0 + (f1 - f0) * progress
        envelope = np.exp(-t * (5 if kind == "riser" else 18))
        wave = np.sin(2 * np.pi * freq * t) * envelope
    buffer[offset:offset + length] += (wave * amplitude).astype(np.float32)

story = json.loads(STORY.read_text(encoding="utf-8"))
segments = story.get("segments", [])
if not segments:
    raise SystemExit("story.json must contain at least one narration segment")

pipeline = KPipeline(lang_code=story.get("language", "a"))
voice = story.get("voice", "am_michael")
speed = float(story.get("voice_speed", 1.0))
audio_parts, durations, captions, scene_starts = [], [], [], []
cursor = 0.0

for index, segment in enumerate(segments, 1):
    text = str(segment.get("text", "")).strip()
    if not text:
        raise SystemExit(f"Scene {index} has no narration text.")
    chunks, local_captions = [], []
    local_cursor = 0.0
    for graphemes, phonemes, audio in pipeline(text, voice=voice, speed=speed):
        chunk = np.asarray(audio, dtype=np.float32).reshape(-1)
        if not len(chunk):
            continue
        chunks.append(chunk)
        chunk_text = str(graphemes or "").strip() or text
        chunk_duration = len(chunk) / SAMPLE_RATE
        add_phrase_captions(local_captions, local_cursor, chunk_duration, chunk_text)
        local_cursor += chunk_duration
    if not chunks:
        raise RuntimeError(f"Kokoro returned no audio for scene {index}")
    scene_audio = np.concatenate(chunks)
    duration = len(scene_audio) / SAMPLE_RATE
    # Clamp any caption timing drift to the actual spoken scene duration.
    for start, end, phrase in local_captions:
        captions.append((cursor + min(start, duration), cursor + min(end, duration), phrase))
    audio_parts.append(scene_audio)
    durations.append(duration)
    scene_starts.append(cursor)
    cursor += duration + (0.18 if index < len(segments) else 0.0)

silence = np.zeros(int(SAMPLE_RATE * 0.18), dtype=np.float32)
joined = []
for i, part in enumerate(audio_parts):
    joined.append(part)
    if i < len(audio_parts) - 1:
        joined.append(silence)
narration = np.concatenate(joined)
sf.write(OUT / "narration.wav", narration, SAMPLE_RATE)

# Procedural, original scene-specific sound design. No stock SFX or paid library.
sfx = np.zeros(len(narration), dtype=np.float32)
rng = np.random.default_rng(20261231)
defaults = {
    "hero": "impact", "evidence": "paper", "context": "whoosh",
    "close": "riser", "portrait": "whoosh", "document": "paper",
    "map": "whoosh", "timeline": "click", "diagram": "click",
    "stats": "impact", "quote": "paper", "game": "impact"
}
for i, (segment, start) in enumerate(zip(segments, scene_starts)):
    add_sfx(sfx, start, segment.get("sfx", defaults.get(segment.get("type"), "whoosh")), rng)
peak = float(np.max(np.abs(sfx))) if len(sfx) else 0
if peak > 0.92:
    sfx *= 0.92 / peak
sf.write(OUT / "sound-effects.wav", sfx, SAMPLE_RATE)

with (OUT / "captions.srt").open("w", encoding="utf-8") as f:
    for i, (start, end, phrase) in enumerate(captions, 1):
        if end > start:
            f.write(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{phrase}\n\n")

def asset_uri(value):
    if not value:
        return ""
    path = (ROOT / value).resolve()
    return path.as_uri() if path.is_file() else ""

assets = story.get("assets", {})
music = (ROOT / assets.get("music_bed", "")).resolve() if assets.get("music_bed") else None
config_segments = []
for segment in segments:
    row = dict(segment)
    row["imageUri"] = asset_uri(segment.get("image"))
    row["foregroundUri"] = asset_uri(segment.get("foreground_image"))
    row["secondaryUri"] = asset_uri(segment.get("secondary_image"))
    config_segments.append(row)

config = {
    "title": story.get("title", "ALFAxNBA Documentary"),
    "eyebrow": story.get("eyebrow", "ALFAxNBA · DOCUMENTARY"),
    "segments": config_segments,
    "durations": [max(3000, int((d + (0.18 if i < len(durations)-1 else 0)) * 1000)) for i, d in enumerate(durations)],
    "heroImage": asset_uri(assets.get("hero_image")),
    "musicBed": str(music) if music and music.is_file() else "",
    "format": {"width": 1080, "height": 1920, "fps": 30}
}
(OUT / "render-config.json").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
print(f"Generated {cursor:.2f}s narration | {len(segments)} scenes | {len(captions)} timed caption cues")
print("Voice:", voice, "| music bed:", "found" if config["musicBed"] else "not supplied")
