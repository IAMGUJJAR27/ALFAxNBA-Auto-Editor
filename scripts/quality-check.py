#!/usr/bin/env python3
"""Two-pass MP4 quality gate: structural/timing pass, then independent playback-signal pass."""
from pathlib import Path
import argparse, json, re, subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__import__("os").environ.get("ALFAXNBA_OUTPUT_DIR", ROOT / "output")).resolve()
VIDEO = OUT / "alfaxnba-documentary.mp4"
parser = argparse.ArgumentParser()
parser.add_argument("--pass", dest="qa_pass", choices=["1", "2"], required=True)
args = parser.parse_args()
checks, warnings = [], []

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def record(name, ok, detail):
    checks.append({"check": name, "passed": bool(ok), "detail": str(detail)})
    print(("[PASS] " if ok else "[FAIL] ") + name + ": " + str(detail))

def warn(name, detail):
    warnings.append({"check": name, "detail": str(detail)})
    print("[REVIEW] " + name + ": " + str(detail))

def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2), encoding="utf-8")

OUT.mkdir(parents=True, exist_ok=True)
if not VIDEO.is_file():
    record("mp4_exists", False, "Final MP4 was not created.")
    save(f"quality-pass-{args.qa_pass}.json", {"passed": False, "checks": checks})
    raise SystemExit(1)

probe = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(VIDEO)])
if probe.returncode:
    record("ffprobe", False, probe.stderr[-1200:])
    save(f"quality-pass-{args.qa_pass}.json", {"passed": False, "checks": checks})
    raise SystemExit(1)
data = json.loads(probe.stdout)
streams = data.get("streams", [])
video = next((s for s in streams if s.get("codec_type") == "video"), None)
audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
duration = float((data.get("format") or {}).get("duration", 0) or 0)

if args.qa_pass == "1":
    record("video_stream", video is not None, (video or {}).get("codec_name", "missing"))
    record("audio_stream", audio is not None, (audio or {}).get("codec_name", "missing"))
    record("vertical_1080x1920", bool(video and video.get("width") == 1080 and video.get("height") == 1920), f"{(video or {}).get('width')}x{(video or {}).get('height')}")
    fps = (video or {}).get("avg_frame_rate", "0/1")
    try:
        n, d = fps.split("/")
        fps_value = float(n) / max(1.0, float(d))
    except Exception:
        fps_value = 0
    record("30fps", 29.5 <= fps_value <= 30.5, f"{fps_value:.3f} fps")
    record("duration", duration >= 3, f"{duration:.2f} seconds")
    record("file_size", VIDEO.stat().st_size > 100000, f"{VIDEO.stat().st_size} bytes")
    if audio:
        vol = run(["ffmpeg", "-hide_banner", "-i", str(VIDEO), "-af", "volumedetect", "-f", "null", "-"])
        match = re.search(r"mean_volume:\s*(-?inf|-?[0-9.]+) dB", vol.stderr)
        mean = match.group(1) if match else "unknown"
        record("audio_not_silent", mean not in ("-inf", "unknown") and float(mean) > -55, f"mean volume {mean} dB")
    else:
        record("audio_not_silent", False, "No audio stream.")

    config_path = OUT / "render-config.json"
    cfg = json.loads(config_path.read_text(encoding="utf-8")) if config_path.is_file() else {}
    scene_durations = cfg.get("durations", [])
    scene_total = sum(scene_durations) / 1000 if scene_durations else 0
    record("scene_timeline_matches_video", bool(scene_durations) and abs(scene_total-duration) <= 0.65,
           f"{len(scene_durations)} scenes; timeline {scene_total:.2f}s vs MP4 {duration:.2f}s")

    srt = OUT / "captions.srt"
    count, valid, last_end = 0, True, 0.0
    if srt.is_file():
        raw = srt.read_text(encoding="utf-8", errors="replace").strip()
        blocks = [b for b in re.split(r"\n\s*\n", raw) if b.strip()]
        def seconds(value):
            m = re.match(r"(\d+):(\d{2}):(\d{2}),(\d{3})", value.strip())
            if not m: raise ValueError(value)
            h, mm, ss, ms = map(int, m.groups())
            return h*3600 + mm*60 + ss + ms/1000
        for block in blocks:
            lines = block.splitlines()
            try:
                if len(lines) < 3 or "-->" not in lines[1] or not any(x.strip() for x in lines[2:]):
                    valid = False
                    continue
                start_text, end_text = [x.strip() for x in lines[1].split("-->", 1)]
                start, end = seconds(start_text), seconds(end_text)
                if start < last_end-0.05 or end <= start or end > duration+0.5: valid = False
                last_end = end
                count += 1
            except Exception:
                valid = False
        record("captions_valid", valid and count > 0, f"{count} phrase cues; monotonic and within {duration:.2f}s")
    else:
        record("captions_valid", False, "captions.srt missing")

    contact = OUT / "contact-sheet.jpg"
    sheet = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(VIDEO),
                 "-vf", "fps=1/3,scale=270:-1,tile=3x4:padding=8:margin=8",
                 "-frames:v", "1", str(contact)])
    record("contact_sheet_created", sheet.returncode == 0 and contact.is_file() and contact.stat().st_size > 1000,
           f"{contact.stat().st_size if contact.exists() else 0} bytes")
    for filename in ["narration.wav", "captions.srt", "sound-effects.wav", "render-config.json", "visual-credits.json", "visual-research-report.json", "story-research-report.json"]:
        f = OUT / filename
        record("output_" + filename.replace(".", "_"), f.is_file() and f.stat().st_size > 0,
               f"{f.stat().st_size if f.exists() else 0} bytes")
    report = {"pass": 1, "name": "Structural and synchronization checks", "passed": all(x["passed"] for x in checks),
              "duration_seconds": duration, "checks": checks, "warnings": warnings}
    save("quality-pass-1.json", report)
    if not report["passed"]: raise SystemExit(1)
    print("PASS 1 COMPLETE")
else:
    first_path = OUT / "quality-pass-1.json"
    if not first_path.is_file():
        record("pass_1_report_exists", False, "Run quality-check.py --pass 1 first.")
        save("quality-pass-2.json", {"passed": False, "checks": checks})
        raise SystemExit(1)
    first = json.loads(first_path.read_text(encoding="utf-8"))
    record("pass_1_passed", first.get("passed") is True, "Independent structural/timing pass must pass first.")
    # Second pass scans the actual encoded video and audio signals for defects.
    black = run(["ffmpeg", "-hide_banner", "-i", str(VIDEO), "-vf", "blackdetect=d=1.2:pix_th=0.10", "-an", "-f", "null", "-"])
    spans = re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+) black_duration:([0-9.]+)", black.stderr)
    long_spans = [x for x in spans if float(x[2]) >= 1.5]
    record("no_long_black_gaps", not long_spans, f"{len(long_spans)} black span(s) >=1.5s")
    if spans and not long_spans:
        warn("brief_black_transitions", f"{len(spans)} short black transition(s); inspect contact sheet")
    vol = run(["ffmpeg", "-hide_banner", "-i", str(VIDEO), "-af", "volumedetect", "-f", "null", "-"])
    peak_match = re.search(r"max_volume:\s*(-?inf|-?[0-9.]+) dB", vol.stderr)
    peak = peak_match.group(1) if peak_match else "unknown"
    peak_ok = peak not in ("unknown", "-inf") and float(peak) <= 0.0
    record("audio_peak_not_clipped", peak_ok, f"maximum sample peak {peak} dB")
    # Scene-boundary count is derived from the exact render timeline and checked against the config.
    cfg = json.loads((OUT / "render-config.json").read_text(encoding="utf-8"))
    expected = len(cfg.get("segments", []))
    durations = cfg.get("durations", [])
    record("every_scene_has_timing", expected > 0 and expected == len(durations) and all(int(x) >= 500 for x in durations),
           f"{expected} scene(s), {len(durations)} duration entries")
    contact = OUT / "contact-sheet.jpg"
    record("review_sheet_available", contact.is_file() and contact.stat().st_size > 1000,
           "Inspect contact-sheet.jpg for visual match, crop, text and cutout defects.")
    credits = OUT / "visual-credits.json"
    if credits.is_file():
        rows = json.loads(credits.read_text(encoding="utf-8"))
        warn("source_and_identity_review", f"{len(rows)} candidate visual(s): human/source review is still required; keyword matches are not identity verification.")
    warn("editorial_review", "Automated checks cannot judge whether a historical photo depicts the exact event/person or whether narration emotion sounds natural. Inspect the full MP4.")
    report = {"pass": 2, "name": "Encoded playback and scene-integrity checks", "passed": all(x["passed"] for x in checks),
              "duration_seconds": duration, "checks": checks, "warnings": warnings}
    save("quality-pass-2.json", report)
    combined = {"passed": bool(first.get("passed")) and report["passed"],
                "duration_seconds": duration, "pass_1": first, "pass_2": report,
                "manual_review_required": ["Watch the full MP4 for factual visual matching and emotional delivery.",
                                           "Check visual credits and licence conditions before publishing."]}
    save("quality-report.json", combined)
    if not combined["passed"]: raise SystemExit(1)
    print("PASS 2 COMPLETE — BOTH QUALITY PASSES PASSED")
