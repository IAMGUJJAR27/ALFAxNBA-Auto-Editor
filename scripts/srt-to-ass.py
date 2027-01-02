#!/usr/bin/env python3
"""Convert SRT captions to an explicitly sized ASS canvas.

FFmpeg's implicit SRT->ASS conversion defaults to PlayRes 384x288. When those
styles are scaled to portrait 1080x1920 video, captions become oversized and
can appear clipped. This converter writes the target resolution and safe-area
margins directly into the ASS script.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path

TIMESTAMP = re.compile(r"^(\d+):(\d{2}):(\d{2}),(\d{3})$")


def ass_time(value: str) -> str:
    match = TIMESTAMP.match(value.strip())
    if not match:
        raise ValueError(f"Invalid SRT timestamp: {value!r}")
    hours, minutes, seconds, milliseconds = map(int, match.groups())
    centiseconds = round(milliseconds / 10)
    if centiseconds == 100:
        seconds += 1
        centiseconds = 0
    return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"


def escape_ass(text: str) -> str:
    # Dialogue text is the final ASS field, so commas remain literal.
    return (text.replace("\\", "\\\\")
                .replace("{", "\\{")
                .replace("}", "\\}")
                .replace("\r", "")
                .replace("\n", r"\N"))


def convert_srt_to_ass(source: Path, destination: Path, width: int = 1080,
                       height: int = 1920, font_size: int = 36,
                       margin_v: int = 125) -> int:
    if width < 640 or height < 360:
        raise ValueError("Subtitle canvas dimensions are implausibly small")
    if not 18 <= font_size <= 64:
        raise ValueError("Font size must be between 18 and 64")
    if not 0 <= margin_v < height // 3:
        raise ValueError("Vertical safe margin is out of range")

    raw = source.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", raw.strip())
    events = []
    for block in blocks:
        lines = block.replace("\r", "").split("\n")
        time_line = next((line for line in lines if "-->" in line), None)
        if not time_line:
            continue
        start_text, end_text = [part.strip() for part in time_line.split("-->", 1)]
        start, end = ass_time(start_text), ass_time(end_text)
        text_index = lines.index(time_line) + 1
        caption = "\n".join(line.strip() for line in lines[text_index:] if line.strip())
        if not caption:
            continue
        events.append(
            f"Dialogue: 0,{start},{end},Default,,0,0,0,,{escape_ass(caption)}"
        )

    if not events:
        raise ValueError("No valid caption cues found in SRT")

    header = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "ScaledBorderAndShadow: yes",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,Liberation Sans,{font_size},&H00EAEFF1,&H000000FF,&HCC0A0A0A,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,2,80,80,{margin_v},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        *events,
        "",
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(header), encoding="utf-8")
    return len(events)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--font-size", type=int, default=36)
    parser.add_argument("--margin-v", type=int, default=125)
    args = parser.parse_args()
    count = convert_srt_to_ass(args.source, args.destination, args.width,
                               args.height, args.font_size, args.margin_v)
    print(f"Converted {count} cues to {args.width}x{args.height} ASS subtitles.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
