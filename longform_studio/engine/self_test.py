from __future__ import annotations
import argparse
import json
import math
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image,ImageDraw

from engine.renderer import LongFormRenderer
from skills.cinematic_visual_generator import CinematicVisualGenerator
from skills.motion_graphics import AdvancedMotionGraphicsEngine
from skills.quality_inspector import DocumentaryQualityInspector


def write_test_audio(path,duration=12.0,rate=48000):
    """Create a low-level test tone; explicitly not production narration."""
    with wave.open(str(path),"wb") as audio:
        audio.setnchannels(2);audio.setsampwidth(2);audio.setframerate(rate)
        chunk=bytearray()
        for n in range(int(duration*rate)):
            sample=int(2500*math.sin(2*math.pi*165*n/rate))
            chunk.extend(struct.pack("<hh",sample,sample))
            if len(chunk)>=65536:
                audio.writeframes(chunk);chunk.clear()
        if chunk:
            audio.writeframes(chunk)


def build_self_test(output_dir):
    output=Path(output_dir).resolve()
    output.mkdir(parents=True,exist_ok=True)
    assets=output/"assets";assets.mkdir(exist_ok=True)
    generator=CinematicVisualGenerator()
    arena=Path(generator.make_background(assets/"arena_test.png","arena",1920,1080))
    paper=Path(generator.make_background(assets/"paper_test.png","paper",1920,1080))
    evidence=Path(generator.make_background(assets/"evidence_test.png","evidence",1920,1080))
    for path,label in ((arena,"SYNTHETIC ARENA PLATE · NOT ARCHIVAL"),
                       (paper,"PAPER ENVIRONMENT · TEST ONLY"),
                       (evidence,"ABSTRACT EVIDENCE BOARD · TEST ONLY")):
        image=Image.open(path).convert("RGB")
        draw=ImageDraw.Draw(image)
        draw.rectangle((55,55,700,125),fill=(0,0,0,170))
        draw.text((78,82),label,fill=(247,231,204))
        image.save(path)
    card=Image.new("RGBA",(640,620),(0,0,0,0))
    draw=ImageDraw.Draw(card)
    draw.rectangle((8,8,632,612),fill=(224,210,184,248),outline=(129,76,44,255),width=8)
    draw.text((55,55),"SOURCE CARD / TEST ONLY",fill=(36,29,22,255))
    draw.line((55,120,580,120),fill=(176,55,43,255),width=6)
    draw.text((55,170),"NO HISTORICAL CLAIMS",fill=(36,29,22,255))
    draw.text((55,220),"PLACEHOLDER SOURCE TEXT",fill=(36,29,22,255))
    card_path=assets/"source_card_test.png";card.save(card_path)
    foreground=Image.new("RGBA",(520,900),(0,0,0,0))
    draw=ImageDraw.Draw(foreground)
    draw.ellipse((155,25,365,235),fill=(215,178,135,255))
    draw.polygon(((145,220),(375,220),(495,895),(25,895)),fill=(25,31,41,248))
    draw.text((95,760),"ILLUSTRATION",fill=(255,255,255,255))
    foreground_path=assets/"illustrative_cutout.png";foreground.save(foreground_path)
    graphic=Path(AdvancedMotionGraphicsEngine().scorecard(
        "Synthetic comparison","106","102","Original test scorecard",
        assets/"scorecard_test.png","SOURCE: SYNTHETIC DATA ONLY"))
    voice=output/"test_tone_not_voiceover.wav";write_test_audio(voice)
    srt=output/"test_captions.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:03,000\nA layered widescreen documentary test.\n\n"
        "2\n00:00:03,000 --> 00:00:06,000\nForeground and source cards move separately.\n\n"
        "3\n00:00:06,000 --> 00:00:09,000\nDissolves and evidence layouts are being tested.\n",
        encoding="utf-8")
    scenes=[
        {"path":str(arena),"duration":3.5,"movement":"slow_push","transition":"cut",
         "secondary_path":str(card_path),"foreground_path":str(foreground_path)},
        {"path":str(paper),"duration":3.5,"movement":"pan_left","transition":"dissolve",
         "graphic_path":str(graphic)},
        {"path":str(evidence),"duration":3.5,"movement":"slow_pull","transition":"dip_to_black"}
    ]
    video=output/"ALFANBA_LONGFORM_SELF_TEST_ONLY.mp4"
    render=LongFormRenderer((1920,1080),30,.55,"ultrafast").render(
        scenes,voice,video,subtitles=srt,temp_dir=output/"render_temp")
    inspector=DocumentaryQualityInspector()
    qc=inspector.inspect_video(video,expected=(1920,1080),min_duration=9.45,max_duration=9.6)
    black=inspector.detect_black_frames(video)
    if not qc["valid"] or black:
        raise RuntimeError(f"Long-form self-test failed: {qc['issues']}; black frames={black}")
    contact=output/"longform-contact-sheet.jpg"
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(video),
                    "-vf","fps=1/2,scale=640:360,tile=3x2","-frames:v","1",str(contact)],check=True)
    report={
        "test_only":True,
        "result":"PASS",
        "warning":"This is a renderer engineering test using synthetic plates, a geometric illustration and a test tone. It is NOT an NBA documentary and contains no historical NBA evidence.",
        "file":str(video),
        "contact_sheet":str(contact),
        "render":render,
        "technical_qc":qc,
        "black_frame_events":black,
        "layers_exercised":["background","secondary source-card plane","transparent foreground illustration","full-frame original graphic"],
        "transitions_exercised":["cut","dissolve","dip_to_black"],
        "subtitle_canvas":"1920x1080 ASS"
    }
    (output/"longform-self-test-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output-dir",default="output/longform-self-test")
    args=parser.parse_args()
    result=build_self_test(args.output_dir)
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
