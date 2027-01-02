from __future__ import annotations
import argparse
import json
import math
import random
import struct
import subprocess
import wave
from pathlib import Path

from PIL import Image,ImageDraw

from engine.renderer import LongFormRenderer
from skills.cinematic_visual_generator import CinematicVisualGenerator
from skills.motion_graphics import AdvancedMotionGraphicsEngine
from skills.quality_inspector import DocumentaryQualityInspector


def write_test_audio(path,duration=12.0,rate=48000,frequency=165):
    """Create a low-level test tone; explicitly not production narration."""
    with wave.open(str(path),"wb") as audio:
        audio.setnchannels(2);audio.setsampwidth(2);audio.setframerate(rate)
        chunk=bytearray()
        for n in range(int(duration*rate)):
            sample=int(2500*math.sin(2*math.pi*frequency*n/rate))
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
        with Image.open(path) as source:
            image=source.convert("RGB")
        draw=ImageDraw.Draw(image)
        draw.rectangle((55,55,900,135),fill=(0,0,0,185))
        draw.text((78,87),label,fill=(247,231,204))
        image.save(path)

    # Build an opening CRT wall from 12 distinct generated test tiles. Every
    # screen is marked as synthetic so no one mistakes it for archival footage.
    crt_tiles=[]
    for index in range(12):
        tile=Image.new("RGB",(480,270),(9+index*5,17+index*3,24+index*2))
        draw=ImageDraw.Draw(tile)
        draw.rectangle((14,14,466,256),outline=(198,143,75),width=3)
        draw.rectangle((14,190,466,256),fill=(0,0,0))
        draw.text((34,40),f"ALFANBA TEST SCREEN {index+1:02d}",fill=(240,220,187))
        draw.text((34,210),"SYNTHETIC ONLY · NOT ARCHIVAL",fill=(240,220,187))
        path=assets/f"crt_source_{index+1:02d}.png"
        tile.save(path);crt_tiles.append(path)
    crt_wall=Path(generator.make_crt_wall(crt_tiles,assets/"crt_wall_test.png",
                                           width=1920,height=1080,columns=4,rows=3))

    graphics=AdvancedMotionGraphicsEngine()
    paper_card=Path(graphics.create_photo_card(
        paper,assets/"paper_photo_card.png","Paper evidence environment",
        "SOURCE: ALFANBA SYNTHETIC TEST PLATE · NOT ARCHIVAL",width=620,height=440))
    scorecard=Path(graphics.scorecard(
        "Synthetic comparison","42","37","Test values only — not a historical score",
        assets/"scorecard_test.png","SOURCE: SYNTHETIC TEST DATA ONLY"))
    score_card=Path(graphics.create_photo_card(
        scorecard,assets/"score_photo_card.png","Original data graphic",
        "SOURCE: SYNTHETIC TEST DATA · NOT A HISTORICAL BOX SCORE",width=640,height=450))
    evidence_card=Path(graphics.create_photo_card(
        evidence,assets/"evidence_photo_card.png","Evidence board texture",
        "SOURCE: ALFANBA SYNTHETIC TEST PLATE · NOT ARCHIVAL",width=620,height=440))
    evidence_board=Path(graphics.evidence_board(
        "Test evidence board",
        [
            {"path":str(paper_card),"source_line":"TEST"},
            {"path":str(score_card),"source_line":"TEST"},
            {"path":str(evidence_card),"source_line":"TEST"}
        ],
        assets/"evidence_board_test.png",connective_lines=True))

    # Abstract basketball-and-hoop overlay, not a player or a recreated game.
    foreground=Image.new("RGBA",(620,820),(0,0,0,0))
    draw=ImageDraw.Draw(foreground)
    draw.rounded_rectangle((95,55,520,310),radius=18,fill=(190,200,205,95),
                           outline=(225,225,220,180),width=8)
    draw.ellipse((140,430,490,780),fill=(191,100,45,255),outline=(28,25,22,255),width=8)
    draw.arc((140,430,490,780),35,325,fill=(25,23,21,255),width=7)
    draw.arc((140,430,490,780),210,510,fill=(25,23,21,255),width=7)
    draw.line((315,438,315,772),fill=(25,23,21,255),width=7)
    draw.line((152,605,478,605),fill=(25,23,21,255),width=7)
    draw.ellipse((105,385,525,462),outline=(174,47,39,255),width=14)
    for offset in range(7):
        x=135+offset*58
        draw.line((x,455,x+22,550,x+42,455),fill=(220,218,205,205),width=4)
    draw.text((190,790),"ILLUSTRATION",fill=(255,255,255,230))
    foreground_path=assets/"basketball_illustration.png"
    foreground.save(foreground_path)

    voice=output/"test_tone_not_voiceover.wav"
    music=output/"test_music_not_for_publication.wav"
    write_test_audio(voice,frequency=165)
    write_test_audio(music,frequency=110)
    srt=output/"test_captions.srt"
    srt.write_text(
        "1\n00:00:00,000 --> 00:00:03,000\nA layered widescreen documentary test.\n\n"
        "2\n00:00:03,000 --> 00:00:06,000\nSource cards and foreground graphics move independently.\n\n"
        "3\n00:00:06,000 --> 00:00:09,000\nEvidence boards, dissolves and CRT walls are tested.\n",
        encoding="utf-8")
    scenes=[
        {"path":str(crt_wall),"duration":3.5,"movement":"slow_push","transition":"cut",
         "photo_cards":[{"path":str(paper_card),"width":460,"x":0.08,"y":0.12,
                         "rotation":-2.0,"drift":"fly_in_left"}]},
        {"path":str(arena),"duration":3.5,"movement":"pan_left","transition":"dissolve",
         "photo_cards":[{"path":str(score_card),"width":520,"x":0.56,"y":0.14,
                         "rotation":2.2,"drift":"fly_in_right"}],
         "foreground_path":str(foreground_path),"foreground_height":0.62,
         "foreground_x":"right","foreground_y":"bottom"},
        {"path":str(paper),"duration":3.5,"movement":"slow_pull","transition":"dip_to_black",
         "graphic_path":str(evidence_board)}
    ]
    video=output/"ALFANBA_LONGFORM_SELF_TEST_ONLY.mp4"
    render=LongFormRenderer((1920,1080),30,.55,"ultrafast").render(
        scenes,voice,video,music=music,subtitles=srt,temp_dir=output/"render_temp")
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
        "warning":"This engineering test uses generated CRT screens, textures, a synthetic scoreboard and a non-historical basketball illustration, plus a test tone. It is NOT an NBA documentary and contains no historical NBA evidence.",
        "file":str(video),
        "contact_sheet":str(contact),
        "render":render,
        "technical_qc":qc,
        "black_frame_events":black,
        "layers_exercised":["background","12-screen CRT wall","two separately animated source-labelled cards","transparent basketball/hoop illustration","full-frame evidence board with red connectors"],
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
