#!/usr/bin/env python3
"""Technical render QA plus review assets; does not claim semantic/factual visual verification."""
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
VIDEO = OUT / "alfaxnba-documentary.mp4"
checks, warnings = [], []

def record(name, ok, detail):
    checks.append({"check": name, "passed": bool(ok), "detail": str(detail)})
    print(("[PASS] " if ok else "[FAIL] ") + name + ": " + str(detail))

def warn(name, detail):
    warnings.append({"check": name, "detail": str(detail)})
    print("[REVIEW] " + name + ": " + str(detail))

def run(args):
    return subprocess.run(args, capture_output=True, text=True)

OUT.mkdir(parents=True, exist_ok=True)
if not VIDEO.is_file():
    record("mp4_exists", False, "Final MP4 was not created.")
    (OUT / "quality-report.json").write_text(json.dumps({"passed": False, "checks": checks, "warnings": warnings}, indent=2), encoding="utf-8")
    raise SystemExit(1)

probe = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(VIDEO)])
if probe.returncode:
    record("ffprobe", False, probe.stderr[-1200:])
    raise SystemExit(1)
data = json.loads(probe.stdout)
streams = data.get("streams", [])
video = next((s for s in streams if s.get("codec_type") == "video"), None)
audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
duration = float((data.get("format") or {}).get("duration", 0) or 0)
record("video_stream", video is not None, (video or {}).get("codec_name", "missing"))
record("audio_stream", audio is not None, (audio or {}).get("codec_name", "missing"))
record("vertical_resolution", bool(video and video.get("width") == 1080 and video.get("height") == 1920), f"{(video or {}).get('width')}x{(video or {}).get('height')}")
fps = (video or {}).get("avg_frame_rate", "0/1")
try:
    n, d = fps.split("/")
    fps_value = float(n) / max(1.0, float(d))
except Exception:
    fps_value = 0
record("frame_rate", 29.5 <= fps_value <= 30.5, f"{fps_value:.3f} fps")
record("duration", duration >= 3, f"{duration:.2f} seconds")
record("file_size", VIDEO.stat().st_size > 100000, f"{VIDEO.stat().st_size} bytes")

if audio:
    vol = run(["ffmpeg", "-hide_banner", "-i", str(VIDEO), "-af", "volumedetect", "-f", "null", "-"])
    match = re.search(r"mean_volume:\\s*(-?inf|-?[0-9.]+) dB", vol.stderr)
    mean = match.group(1) if match else "unknown"
    audible = mean != "-inf" and mean != "unknown" and float(mean) > -55 if mean not in ("-inf", "unknown") else False
    record("audio_not_silent", audible, f"mean volume {mean} dB")
else:
    record("audio_not_silent", False, "No audio stream to inspect.")

# Validate SRT structure, monotonic timing, and bounds against the rendered duration.
srt = OUT / "captions.srt"
caption_count = 0
if srt.is_file():
    raw = srt.read_text(encoding="utf-8", errors="replace").strip()
    blocks = [b for b in re.split(r"\\n\\s*\\n", raw) if b.strip()]
    last_end = 0.0
    valid = bool(blocks)
    for block in blocks:
        lines = block.splitlines()
        if len(lines) < 3 or "-->" not in lines[1] or not any(x.strip() for x in lines[2:]):
            valid = False
            continue
        def seconds(value):
            m = re.match(r"(\\d+):(\\d{2}):(\\d{2}),(\\d{3})", value.strip())
            if not m:
                raise ValueError(value)
            h, mm, ss, ms = map(int, m.groups())
            return h*3600 + mm*60 + ss + ms/1000
        try:
            start_text, end_text = [x.strip() for x in lines[1].split("-->", 1)]
            start, end = seconds(start_text), seconds(end_text)
            if start < last_end - 0.05 or end <= start or end > duration + 0.5:
                valid = False
            last_end = end
            caption_count += 1
        except Exception:
            valid = False
    record("captions_valid", valid and caption_count > 0, f"{caption_count} phrase-level cues; timing checked against {duration:.2f}s")
else:
    record("captions_valid", False, "captions.srt is missing")

# Generate a compact visual contact sheet for a human to inspect. This is not AI scene understanding.
contact = OUT / "contact-sheet.jpg"
sheet = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(VIDEO),
             "-vf", "fps=1/4,scale=270:-1,tile=3x4:padding=8:margin=8",
             "-frames:v", "1", str(contact)])
record("contact_sheet", sheet.returncode == 0 and contact.is_file() and contact.stat().st_size > 1000,
       f"{contact.stat().st_size if contact.exists() else 0} bytes; review for relevance, layout and visual defects")

# Detect suspicious fully-black spans. They are warnings because intentional black transitions may be used.
black = run(["ffmpeg", "-hide_banner", "-i", str(VIDEO), "-vf", "blackdetect=d=1.2:pix_th=0.10", "-an", "-f", "null", "-"])
black_spans = re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+) black_duration:([0-9.]+)", black.stderr)
if black_spans:
    warn("black_frames", f"{len(black_spans)} black span(s) >=1.2s; confirm intentional transitions")
else:
    print("[PASS] black_frames: no long full-black spans detected")

# Source credits and visual research report are mandatory outputs; low-confidence matches remain manual-review items.
for filename in ["narration.wav", "captions.srt", "sound-effects.wav", "render-config.json", "visual-credits.json", "visual-research-report.json"]:
    p = OUT / filename
    record("output_" + filename.replace(".", "_"), p.is_file() and p.stat().st_size > 0, f"{p.stat().st_size if p.exists() else 0} bytes")
credits = OUT / "visual-credits.json"
if credits.is_file():
    try:
        rows = json.loads(credits.read_text(encoding="utf-8"))
        warn("visual_credits_review", f"{len(rows)} downloaded candidate(s); verify image identity, relevance, attribution and licence before publishing")
    except Exception as exc:
        record("visual_credits_json", False, exc)

passed = all(item["passed"] for item in checks)
report = {"passed": passed, "video": str(VIDEO.relative_to(ROOT)), "duration_seconds": duration,
          "resolution": f"{(video or {}).get('width')}x{(video or {}).get('height')}",
          "fps": round(fps_value, 3), "checks": checks, "warnings": warnings,
          "manual_review_required": ["Inspect contact-sheet.jpg for visual relevance, cutout edges, composition and scene variety.",
                                     "Verify names, dates, quotes, statistics and sources against primary references.",
                                     "Review visual-credits.json and each asset's licence/attribution.",
                                     "Captions are phrase-timed, not word-level forced alignment."]}
(OUT / "quality-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("QUALITY RESULT:", "PASS" if passed else "FAIL")
print("Review contact sheet and quality-report.json before publication.")
if not passed:
    raise SystemExit(1)
