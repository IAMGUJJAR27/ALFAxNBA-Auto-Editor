import json
import re
import subprocess
from pathlib import Path

class DocumentaryQualityInspector:
    def probe(self,path):
        result=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],
                              capture_output=True,text=True,check=True)
        return json.loads(result.stdout)

    def inspect_video(self,path,expected=(1920,1080),min_duration=720,max_duration=900):
        metadata=self.probe(path)
        streams=metadata.get("streams",[])
        video=next((x for x in streams if x.get("codec_type")=="video"),None)
        audio=next((x for x in streams if x.get("codec_type")=="audio"),None)
        duration=float((metadata.get("format") or {}).get("duration",0) or 0)
        issues=[]
        if not video:
            issues.append("No video stream")
        else:
            if (video.get("width"),video.get("height"))!=tuple(expected):
                issues.append(f"Wrong dimensions: {video.get('width')}x{video.get('height')}")
            fps=video.get("avg_frame_rate","0/1")
            if fps not in {"30/1","30000/1001"}:
                issues.append(f"Unexpected frame rate {fps}")
        audio_duration=0.0
        if not audio:
            issues.append("Missing audio stream")
        else:
            if str(audio.get("sample_rate",""))!="48000" or int(audio.get("channels",0) or 0)!=2:
                issues.append("Audio must be 48 kHz stereo")
            try:
                audio_duration=float(audio.get("duration",0) or 0)
            except (TypeError,ValueError):
                audio_duration=0.0
            if not audio_duration:
                try:
                    time_base=audio.get("time_base","0/1").split("/")
                    audio_duration=float(audio.get("duration_ts",0))*float(time_base[0])/float(time_base[1])
                except (TypeError,ValueError,ZeroDivisionError,IndexError):
                    audio_duration=0.0
            if audio_duration<=0:
                issues.append("Audio stream duration is missing or invalid")
            elif abs(audio_duration-duration)>0.5:
                issues.append(f"Audio/video duration mismatch: audio {audio_duration:.3f}s vs video {duration:.3f}s")
        if not min_duration<=duration<=max_duration:
            issues.append(f"Duration {duration:.2f}s outside {min_duration}–{max_duration}s")
        return {"valid":not issues,"duration":duration,"audio_duration":audio_duration,
                "duration_delta":round(abs(audio_duration-duration),3) if audio_duration>0 else None,
                "issues":issues,"video":video,"audio":audio}

    def detect_black_frames(self,path):
        result=subprocess.run(["ffmpeg","-hide_banner","-i",str(path),"-vf","blackdetect=d=0.5:pix_th=0.10","-an","-f","null","-"],
                              capture_output=True,text=True)
        return [line.strip() for line in (result.stderr or "").splitlines() if "black_start" in line]

    def inspect_audio(self,path):
        result=subprocess.run(["ffmpeg","-hide_banner","-i",str(path),"-af","astats=metadata=1:reset=0","-f","null","-"],
                              capture_output=True,text=True)
        lines=[line.strip() for line in (result.stderr or "").splitlines() if "Peak level dB" in line or "RMS level dB" in line]
        return {"stats":lines,"returncode":result.returncode}
