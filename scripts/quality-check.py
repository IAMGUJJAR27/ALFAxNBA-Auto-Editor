#!/usr/bin/env python3
"""Fail the build if the final MP4 is missing, malformed, silent, or wrong-sized."""
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
VIDEO = OUT / "alfaxnba-documentary.mp4"
checks = []
def record(name, ok, detail):
    checks.append({"check": name, "passed": bool(ok), "detail": str(detail)})
    print(("[PASS] " if ok else "[FAIL] ") + name + ": " + str(detail))

if not VIDEO.is_file():
    record("mp4_exists", False, "Final MP4 was not created.")
    report = {"passed": False, "checks": checks}
    (OUT / "quality-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    raise SystemExit(1)

probe = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(VIDEO)], capture_output=True, text=True)
if probe.returncode != 0:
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
record("duration", duration >= 3, f"{duration:.2f} seconds")
record("file_size", VIDEO.stat().st_size > 100000, f"{VIDEO.stat().st_size} bytes")

if audio:
    vol = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(VIDEO), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    match = re.search(r"mean_volume:\s*(-?inf|-?[0-9.]+) dB", vol.stderr)
    mean = match.group(1) if match else "unknown"
    audible = mean != "-inf" and mean != "unknown"
    if audible:
        audible = float(mean) > -55
    record("audio_not_silent", audible, f"mean volume {mean} dB")
else:
    record("audio_not_silent", False, "No audio stream to inspect.")

for filename in ["narration.wav", "captions.srt", "sound-effects.wav", "render-config.json", "visual-credits.json"]:
    p = OUT / filename
    record("output_" + filename.replace(".", "_"), p.is_file() and p.stat().st_size > 0, f"{p.stat().st_size if p.exists() else 0} bytes")

passed = all(item["passed"] for item in checks)
report = {"passed": passed, "video": str(VIDEO.relative_to(ROOT)), "duration_seconds": duration, "checks": checks}
(OUT / "quality-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("QUALITY RESULT:", "PASS" if passed else "FAIL")
if not passed:
    raise SystemExit(1)
