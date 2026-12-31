from pathlib import Path
import json, subprocess, sys
import numpy as np
import soundfile as sf
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "projects" / "nba" / "story.json"
OUT = ROOT / "output"
OUT.mkdir(parents=True, exist_ok=True)

def srt_time(seconds):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

story = json.loads(STORY.read_text(encoding="utf-8"))
segments = story.get("segments", [])
if not segments:
    raise SystemExit("story.json must contain at least one narration segment")
pipeline = KPipeline(lang_code="a")
audio_parts, durations, captions = [], [], []
cursor = 0.0
voice = story.get("voice", "am_michael")

for index, segment in enumerate(segments, 1):
    text = segment.get("text", "").strip()
    if not text:
        continue
    chunks = []
    for _, _, audio in pipeline(text, voice=voice, speed=1.0):
        chunks.append(np.asarray(audio, dtype=np.float32))
    if not chunks:
        raise RuntimeError(f"Kokoro returned no audio for segment {index}")
    audio = np.concatenate(chunks)
    duration = len(audio) / 24000
    audio_parts.append(audio)
    durations.append(duration)
    captions.append((cursor, cursor + duration, text))
    cursor += duration
    if index < len(segments):
        cursor += 0.18

if not audio_parts:
    raise RuntimeError("No narration audio was generated")

# A short pause between paragraphs makes the narration easier to follow.
silence = np.zeros(int(24000 * 0.18), dtype=np.float32)
joined = []
for i, part in enumerate(audio_parts):
    joined.append(part)
    if i < len(audio_parts) - 1:
        joined.append(silence)
sf.write(OUT / "narration.wav", np.concatenate(joined), 24000)

# Original, locally synthesized transition sound design (no external audio assets).
total_samples = len(np.concatenate(joined))
sfx = np.zeros(total_samples, dtype=np.float32)
rng = np.random.default_rng(2026)
for scene_index, (start, end, caption_text) in enumerate(captions):
    offset = int(start * 24000)
    length = min(int(0.42 * 24000), max(0, total_samples - offset))
    if length <= 0:
        continue
    t = np.arange(length, dtype=np.float32) / 24000
    envelope = np.exp(-t * 8.0)
    noise = rng.normal(0, 1, length).astype(np.float32)
    sweep = np.sin(2 * np.pi * (95 - 48 * t) * t).astype(np.float32)
    impact = (noise * 0.035 + sweep * 0.11) * envelope
    sfx[offset:offset + length] += impact
sf.write(OUT / "sound-effects.wav", np.clip(sfx, -0.9, 0.9), 24000)

with (OUT / "captions.srt").open("w", encoding="utf-8") as f:
    for i, (start, end, text) in enumerate(captions, 1):
        f.write(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n\n")

assets = story.get("assets", {})
hero = ROOT / assets.get("hero_image", "")
music = ROOT / assets.get("music_bed", "")
config = {
    "eyebrow": story.get("eyebrow", "ALFAxNBA · DOCUMENTARY"),
    "segments": [
        {**segment, "imageUri": ((ROOT / segment.get("image", "")).resolve().as_uri() if (ROOT / segment.get("image", "")).is_file() else ""), "foregroundUri": ((ROOT / segment.get("foreground_image", "")).resolve().as_uri() if (ROOT / segment.get("foreground_image", "")).is_file() else "")}
        for segment in segments
    ],
    "durations": [max(3000, int((d + (0.18 if i < len(durations)-1 else 0)) * 1000)) for i, d in enumerate(durations)],
    "heroImage": hero.resolve().as_uri() if hero.is_file() else "",
    "musicBed": str(music.resolve()) if music.is_file() else ""
}
# Keep visual timing proportional to each spoken paragraph, with a 3-second minimum.
config["durations"] = [max(3000, int((d + (0.18 if i < len(durations)-1 else 0)) * 1000)) for i, d in enumerate(durations)]
(OUT / "render-config.json").write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
print(f"Generated narration: {cursor:.2f}s, {len(captions)} caption segments")
print("Optional hero image:", "found" if config["heroImage"] else "not supplied")
print("Optional music bed:", "found" if music.is_file() else "not supplied")
