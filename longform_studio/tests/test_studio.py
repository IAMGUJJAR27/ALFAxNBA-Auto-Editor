import csv
import json
import math
import sys
import tempfile
import unittest
import wave
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from engine.renderer import LongFormRenderer
from engine.pipeline import project_gate, normalise_asset_ids
from skills.cinematic_editor import CinematicDocumentaryEditor
from skills.cinematic_visual_generator import CinematicVisualGenerator
from skills.motion_graphics import AdvancedMotionGraphicsEngine
from skills.quality_inspector import DocumentaryQualityInspector
from skills.scriptwriter import DocumentaryScriptwriter
from skills.sound_design import SoundDesignDirector
from skills.visual_researcher import NBAVisualResearcher
from skills.voiceover_director import DocumentaryVoiceoverDirector


class TestLongFormSkills(unittest.TestCase):
    def test_cinematic_editor_supports_dissolve(self):
        plan=CinematicDocumentaryEditor.plan(4,"slow_push","dissolve",1.8)
        self.assertTrue(plan.validate())
        self.assertIn("zoompan",CinematicDocumentaryEditor.ffmpeg_motion_filter(plan))

    def test_visual_generator_creates_non_historical_background(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(CinematicVisualGenerator().make_background(Path(directory)/"paper.png","paper",640,360))
            self.assertTrue(output.is_file())
            with Image.open(output) as image:
                self.assertEqual(image.size,(640,360))

    def test_crt_wall_requires_twelve_distinct_supplied_media_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            paths=[]
            for index in range(12):
                path=root/f"source_{index:02d}.png"
                Image.new("RGB",(160,90),(index*15,20,35)).save(path)
                paths.append(path)
            output=CinematicVisualGenerator().make_crt_wall(
                paths,root/"crt-wall.png",width=640,height=360,columns=4,rows=3)
            with Image.open(output) as image:
                self.assertEqual(image.size,(640,360))
            with self.assertRaises(ValueError):
                CinematicVisualGenerator().make_crt_wall(
                    paths[:3],root/"incomplete.png",width=640,height=360,columns=4,rows=3)

    def test_photo_card_requires_visible_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);photo=root/"photo.png"
            Image.new("RGB",(500,300),(50,60,70)).save(photo)
            designer=AdvancedMotionGraphicsEngine()
            with self.assertRaises(ValueError):
                designer.create_photo_card(photo,root/"card.png","Test photo","")
            result=designer.create_photo_card(
                photo,root/"card.png","Synthetic photo","SOURCE: TEST PLATE · NOT ARCHIVAL")
            self.assertTrue(Path(result).is_file())

    def test_motion_graphics_requires_matching_data(self):
        with tempfile.TemporaryDirectory() as directory:
            output=AdvancedMotionGraphicsEngine().scorecard(
                "Comparison","106","102","Original score graphic",
                Path(directory)/"score.png","SOURCE: SAMPLE SOURCE")
            self.assertTrue(Path(output).is_file())
            with self.assertRaises(ValueError):
                AdvancedMotionGraphicsEngine().split_stat("Bad",["A"],[1,2],Path(directory)/"bad.png")

    def test_voiceover_profile(self):
        director=DocumentaryVoiceoverDirector()
        self.assertGreater(director.estimate_duration_seconds("one two three"),0)
        self.assertTrue(director.validate_rate(145))

    def test_scriptwriter_counts_words(self):
        self.assertEqual(DocumentaryScriptwriter.word_count("One two three"),3)

    def test_sound_design_has_ducking_and_loudness_target(self):
        filters,label=SoundDesignDirector().build_mix_graph(1,2,[{"input_index":3,"start":2,"gain":0.3}],duration=10)
        chain=";".join(filters)
        self.assertIn("sidechaincompress",chain)
        self.assertIn("loudnorm=I=-16:TP=-1.5",chain)
        self.assertEqual(label,"[aout]")

    def test_researcher_rejects_unlicensed_historical_asset(self):
        result=NBAVisualResearcher().validate_manifest([{
            "asset_id":"TEST","source_url":"https://example.com/photo",
            "authenticity":"candidate only","license_status":"PENDING_LICENSE",
            "asset_type":"event_photo","local_path":""
        }],require_all=False)
        self.assertFalse(result["valid"])
        self.assertTrue(any("not rights-cleared" in issue for issue in result["issues"]))


class TestLongFormRenderer(unittest.TestCase):
    def _wav(self,path,duration=6.0):
        rate=48000
        with wave.open(str(path),"wb") as audio:
            audio.setnchannels(2);audio.setsampwidth(2);audio.setframerate(rate)
            chunk=bytearray()
            for n in range(int(rate*duration)):
                sample=int(4500*math.sin(2*math.pi*220*n/rate))
                chunk.extend(struct.pack("<hh",sample,sample))
                if len(chunk)>=65536:
                    audio.writeframes(chunk);chunk.clear()
            if chunk:
                audio.writeframes(chunk)

    def test_16x9_layered_dissolve_render_and_ass_captions(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            assets=root/"assets";assets.mkdir()
            backgrounds=[]
            for index,color in enumerate(((34,47,60),(53,36,31))):
                image=Image.new("RGB",(1920,1080),color)
                draw=ImageDraw.Draw(image)
                draw.rectangle((55,55,1865,1025),outline=(211,158,96),width=5)
                draw.text((100,100),f"SYNTHETIC TEST BACKGROUND {index+1} / NOT ARCHIVAL",fill="white")
                path=assets/f"background_{index}.jpg";image.save(path,quality=92);backgrounds.append(path)
            card=Image.new("RGBA",(620,620),(0,0,0,0))
            draw=ImageDraw.Draw(card)
            draw.rectangle((8,8,612,612),fill=(221,207,180,245),outline=(128,76,42,255),width=8)
            draw.text((55,65),"SOURCE CARD\nTEST ONLY",fill=(29,25,20,255))
            card_path=AdvancedMotionGraphicsEngine().create_photo_card(
                backgrounds[0],assets/"source_card_framed.png",
                "Synthetic test image","SOURCE: SYNTHETIC TEST PLATE · NOT ARCHIVAL",
                width=620,height=430)
            cutout=Image.new("RGBA",(500,900),(0,0,0,0))
            draw=ImageDraw.Draw(cutout)
            draw.ellipse((150,35,350,235),fill=(205,170,130,255))
            draw.polygon(((140,220),(360,220),(470,890),(30,890)),fill=(24,28,36,245))
            draw.text((75,755),"ILLUSTRATION",fill=(255,255,255,255))
            cutout_path=assets/"illustration_cutout.png";cutout.save(cutout_path)
            voice=root/"voice.wav";self._wav(voice)
            srt=root/"captions.srt"
            srt.write_text(
                "1\n00:00:00,000 --> 00:00:02,200\nA short documentary test caption.\n\n"
                "2\n00:00:02,200 --> 00:00:05,500\nThe layers move independently across the frame.\n",
                encoding="utf-8")
            scenes=[
                {"path":str(backgrounds[0]),"duration":2.75,"movement":"slow_push","transition":"cut",
                 "photo_cards":[{"path":str(card_path),"width":540,"x":0.58,"y":0.12,
                                 "rotation":-2.5,"drift":"fly_in_right",
                                 "source_line":"SOURCE: SYNTHETIC TEST PLATE · NOT ARCHIVAL",
                                 "source_asset_id":"SYNTHETIC_TEST_ASSET"}],
                 "foreground_path":str(cutout_path)},
                {"path":str(backgrounds[1]),"duration":2.75,"movement":"pan_left","transition":"dissolve"}
            ]
            output=root/"render.mp4"
            render=LongFormRenderer((1920,1080),30,0.45,"ultrafast").render(
                scenes,voice,output,subtitles=srt,temp_dir=root/"render_temp")
            self.assertTrue(output.is_file())
            self.assertEqual(render["resolution"],[1920,1080])
            self.assertEqual(render["fps"],30)
            self.assertEqual(render["scene_count"],2)
            self.assertEqual(render["transitions"][0]["type"],"dissolve")
            ass=(root/"render_temp"/"captions.ass").read_text(encoding="utf-8")
            self.assertIn("PlayResX: 1920",ass)
            self.assertIn("PlayResY: 1080",ass)
            self.assertIn("Style: Default,Liberation Sans,32",ass)
            report=DocumentaryQualityInspector().inspect_video(output,expected=(1920,1080),min_duration=4.9,max_duration=5.1)
            self.assertTrue(report["valid"],report["issues"])
            self.assertEqual(report["audio"]["sample_rate"],"48000")
            self.assertEqual(int(report["audio"]["channels"]),2)
            self.assertGreater(report["audio_duration"],0)
            self.assertAlmostEqual(report["audio_duration"],report["duration"],delta=0.05)
            self.assertLessEqual(report["duration_delta"],0.5)


class TestProductionRightsGate(unittest.TestCase):
    def test_comma_separated_scene_asset_ids_are_split(self):
        self.assertEqual(
            normalise_asset_ids(["A006,G105,G109"," G101 ; A006 "]),
            ["A006","G105","G109","G101"]
        )

    def test_gate_rejects_pending_historical_asset_even_when_file_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/"assets").mkdir()
            photo=root/"assets"/"photo.jpg"
            Image.new("RGB",(640,360),(40,45,50)).save(photo)
            script=root/"script.md"
            script.write_text("The report reviewed the evidence and allegation.",encoding="utf-8")
            source_register=root/"source_register.csv"
            source_register.write_text("source_id,title,url\nS01,Example report,https://example.org/report\n",encoding="utf-8")
            asset_manifest=root/"asset_manifest.csv"
            asset_manifest.write_text(
                "asset_id,asset_name,identification,source_owner,original_publication_or_archive,source_url,date_or_description,authenticity_and_rights_status,status,download_access_status,intended_scene,license_or_limitations,asset_type,local_path\n"
                "A001,Game photo,Test event,Archive,Test,https://example.org/photo,Test date,Authenticity not reviewed,PENDING_LICENSE,Not cleared,Scene 1,Permission required,event_photo,assets/photo.jpg\n",
                encoding="utf-8")
            scene_media=root/"scene_media.json"
            scene_media.write_text(json.dumps({"scenes":[{"shot_id":"SH001","path":"assets/photo.jpg","duration":5,
                "source_asset_ids":["A001"]}]}),encoding="utf-8")
            voice=root/"voice.wav";self._wav_for_gate(voice)
            music=root/"music.wav";self._wav_for_gate(music)
            sfx=root/"sfx.wav";self._wav_for_gate(sfx)
            subtitles=root/"subtitles.srt"
            subtitles.write_text("1\n00:00:00,000 --> 00:00:01,000\nTest caption.\n",encoding="utf-8")
            project={
                "title":"Gate test","format":"long_form_documentary","resolution":[1920,1080],"fps":30,
                "duration_min":720,"duration_max":900,"script":"script.md",
                "script_word_min":1,"script_word_max":100,"source_ids":["S01"],
                "asset_manifest":"asset_manifest.csv","source_register":"source_register.csv",
                "scene_media_file":"scene_media.json",
                "voiceover":{"file":"voice.wav"},"music":{"file":"music.wav"},
                "subtitles":{"file":"subtitles.srt"},"sfx":{"files":[{"file":"sfx.wav","start":0}]}
            }
            project_path=root/"project.json";project_path.write_text(json.dumps(project),encoding="utf-8")
            gate=project_gate(project_path)
            self.assertFalse(gate["valid"])
            self.assertTrue(any("without documented rights clearance" in issue for issue in gate["issues"]),gate["issues"])

    @staticmethod
    def _wav_for_gate(path):
        with wave.open(str(path),"wb") as audio:
            audio.setnchannels(2);audio.setsampwidth(2);audio.setframerate(48000)
            audio.writeframes(struct.pack("<hh",0,0)*100)


if __name__=="__main__":
    unittest.main()
