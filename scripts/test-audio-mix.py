#!/usr/bin/env python3
"""Smoke-test both FFmpeg audio paths without requiring a real project or paid assets."""
import subprocess

def check(args, label):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"{label} failed:\n{result.stderr[-3000:]}")
    print(f"[PASS] {label}")

common = "[0:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2:attack=15:release=250,volume=1.0[voice];[1:a]volume=0.28[sfx];"
tail = "loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.95[aout]"
music_graph = common + "[2:a]volume=0.22[rawmusic];[rawmusic][voice]sidechaincompress=threshold=0.025:ratio=8:attack=25:release=500:makeup=1[ducked];[voice][sfx][ducked]amix=inputs=3:duration=first:dropout_transition=2," + tail
plain_graph = common + "[voice][sfx]amix=inputs=2:duration=first:dropout_transition=0," + tail
base = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
        "-i", "sine=frequency=440:duration=2", "-f", "lavfi", "-i",
        "sine=frequency=1000:duration=2"]
check(base + ["-f", "lavfi", "-i", "sine=frequency=220:duration=2",
              "-filter_complex", music_graph, "-map", "[aout]", "-f", "null", "-"],
      "music ducking + loudness normalization")
check(base + ["-filter_complex", plain_graph, "-map", "[aout]", "-f", "null", "-"],
      "voice + SFX mix without music")
