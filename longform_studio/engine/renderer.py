from __future__ import annotations
from pathlib import Path
import re
import subprocess
import tempfile


class LongFormRenderer:
    """16:9 documentary renderer with separate motion planes and xfade transitions."""

    def __init__(self, resolution=(1920,1080), fps=30, transition_seconds=0.55, preset="medium"):
        self.width,self.height=map(int,resolution)
        self.fps=int(fps)
        self.transition_seconds=float(transition_seconds)
        self.preset=preset

    def _run(self, command):
        result=subprocess.run(command,capture_output=True,text=True)
        if result.returncode:
            raise RuntimeError(f"FFmpeg failed ({result.returncode}): {(result.stderr or '')[-4000:]}")
        return result

    @staticmethod
    def _ass_time(value):
        match=re.fullmatch(r"(\d+):(\d{2}):(\d{2}),(\d{3})",value.strip())
        if not match:
            raise ValueError(f"Invalid SRT timestamp: {value!r}")
        hours,minutes,seconds,milliseconds=map(int,match.groups())
        centiseconds=round(milliseconds/10)
        if centiseconds==100:
            seconds+=1
            centiseconds=0
        return f"{hours}:{minutes:02d}:{seconds:02d}.{centiseconds:02d}"

    def _write_ass(self,srt_path,ass_path,font_size=32,margin_v=52):
        raw=Path(srt_path).read_text(encoding="utf-8-sig")
        events=[]
        for block in re.split(r"\n\s*\n",raw.strip()):
            lines=block.replace("\r","").split("\n")
            index=next((i for i,line in enumerate(lines) if "-->" in line),None)
            if index is None:
                continue
            start,end=[part.strip() for part in lines[index].split("-->",1)]
            text="\n".join(line.strip() for line in lines[index+1:] if line.strip())
            text=text.replace("\\","\\\\").replace("{","\\{").replace("}","\\}").replace("\n",r"\N")
            if text:
                events.append(f"Dialogue: 0,{self._ass_time(start)},{self._ass_time(end)},Default,,0,0,0,,{text}")
        if not events:
            raise ValueError("Subtitle file contains no valid SRT cues")
        header=[
            "[Script Info]","ScriptType: v4.00+",
            f"PlayResX: {self.width}",f"PlayResY: {self.height}",
            "ScaledBorderAndShadow: yes","WrapStyle: 0","",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            f"Style: Default,Liberation Sans,{font_size},&H00F4F1E8,&H000000FF,&HCC080808,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,2,80,80,{margin_v},1","",
            "[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
            *events,""
        ]
        Path(ass_path).write_text("\n".join(header),encoding="utf-8")
        return len(events)

    def _scene_clip(self,scene,destination):
        source=Path(scene.get("path",""))
        if not source.is_file():
            raise FileNotFoundError(f"Scene background missing: {source}")
        duration=float(scene.get("duration",0))
        if duration<=0:
            raise ValueError("Scene duration must be positive")
        media_type=scene.get("media_type","image")
        if media_type not in {"image","video"}:
            raise ValueError("media_type must be image or video")
        inputs=[]
        if media_type=="image":
            inputs += ["-loop","1","-framerate",str(self.fps),"-t",str(duration),"-i",str(source)]
        else:
            inputs += ["-stream_loop","-1","-i",str(source)]
        layers=[]
        for key in ("secondary_path",):
            value=scene.get(key)
            if value:
                path=Path(value)
                if not path.is_file():
                    raise FileNotFoundError(f"{key} missing: {path}")
                inputs += ["-loop","1","-framerate",str(self.fps),"-t",str(duration),"-i",str(path)]
                layers.append((key,len(layers)+1,{}))
        photo_cards=scene.get("photo_cards",[])
        for card in photo_cards:
            card=card if isinstance(card,dict) else {"path":card}
            path=Path(card.get("path",""))
            if not path.is_file():
                raise FileNotFoundError(f"Photo card is missing: {path}")
            inputs += ["-loop","1","-framerate",str(self.fps),"-t",str(duration),"-i",str(path)]
            layers.append(("photo_card",len(layers)+1,card))
        for key in ("foreground_path","graphic_path"):
            value=scene.get(key)
            if value:
                path=Path(value)
                if not path.is_file():
                    raise FileNotFoundError(f"{key} missing: {path}")
                inputs += ["-loop","1","-framerate",str(self.fps),"-t",str(duration),"-i",str(path)]
                layers.append((key,len(layers)+1,scene if key=="foreground_path" else {}))
        movement=scene.get("movement","slow_push")
        if media_type=="image":
            zoom="1.0" if movement=="static" else "min(zoom+0.00018,1.025)" if movement in {"slow_push","parallax"} else "max(zoom-0.00018,1.0)"
            x="iw/2-(iw/zoom/2)"
            if movement=="pan_left":
                x="iw/2-(iw/zoom/2)+on*0.035"
            elif movement=="pan_right":
                x="iw/2-(iw/zoom/2)-on*0.035"
            background=(f"scale={self.width}:{self.height}:force_original_aspect_ratio=increase,"
                        f"crop={self.width}:{self.height},zoompan=z='{zoom}':x='{x}':"
                        f"y='ih/2-(ih/zoom/2)':d=1:s={self.width}x{self.height}:fps={self.fps},setsar=1")
        else:
            background=(f"scale={self.width}:{self.height}:force_original_aspect_ratio=increase,"
                        f"crop={self.width}:{self.height},fps={self.fps},trim=duration={duration},"
                        "setpts=PTS-STARTPTS,setsar=1")
        filters=[f"[0:v]{background},format=yuv420p[bg]"]
        current="[bg]"
        for layer_no,(key,index,options) in enumerate(layers,1):
            if key=="secondary_path":
                filters.append(f"[{index}:v]scale=620:620:force_original_aspect_ratio=decrease,"
                               "pad=640:640:(ow-iw)/2:(oh-ih)/2:color=black@0,format=rgba,"
                               "colorchannelmixer=aa=0.97[secondary]")
                filters.append(f"{current}[secondary]overlay=x='W-w-72+10*sin(t/3)':"
                               "y='56+8*sin(t/2)':eval=frame:shortest=1[comp%d]"%layer_no)
            elif key=="photo_card":
                target_width=max(320,min(int(options.get("width",560)),1100))
                angle=max(-14.0,min(float(options.get("rotation",0.0)),14.0))
                opacity=max(0.1,min(float(options.get("opacity",1.0)),1.0))
                x_value=options.get("x",0.58)
                y_value=options.get("y",0.08)
                x_expr=f"W*{float(x_value):.4f}" if isinstance(x_value,float) and 0<=x_value<=1 else str(int(x_value))
                y_expr=f"H*{float(y_value):.4f}" if isinstance(y_value,float) and 0<=y_value<=1 else str(int(y_value))
                drift=str(options.get("drift","float"))
                if drift=="fly_in_left":
                    x_expr=f"({x_expr})+180*(1-min(t/0.65,1))+8*sin(t/2)"
                elif drift=="fly_in_right":
                    x_expr=f"({x_expr})-180*(1-min(t/0.65,1))+8*sin(t/2)"
                elif drift=="float":
                    x_expr=f"({x_expr})+8*sin(t/2)"
                else:
                    x_expr=f"({x_expr})"
                y_expr=f"({y_expr})+7*sin(t/2.4)"
                filters.append(f"[{index}:v]scale={target_width}:-1,format=rgba,"
                               f"rotate={angle:.3f}*PI/180:ow=rotw(iw):oh=roth(ih):c=none,"
                               f"fade=t=in:st=0:d=0.3:alpha=1,colorchannelmixer=aa={opacity:.3f}[card{layer_no}]")
                filters.append(f"{current}[card{layer_no}]overlay=x='{x_expr}':y='{y_expr}':"
                               f"eval=frame:shortest=1[comp{layer_no}]")
            elif key=="foreground_path":
                target_ratio=max(.28,min(float(options.get("foreground_height",.92)),.96))
                target_height=int(self.height*target_ratio)
                x_option=options.get("foreground_x","right")
                y_option=options.get("foreground_y","bottom")
                if x_option=="right":
                    x_expr="W-w-24"
                elif x_option=="left":
                    x_expr="24"
                elif isinstance(x_option,(int,float)):
                    x_expr=f"W*{max(0.0,min(float(x_option),1.0)):.4f}"
                else:
                    raise ValueError("foreground_x must be right, left, or a 0..1 fraction")
                if y_option=="bottom":
                    y_expr="H-h"
                elif y_option=="top":
                    y_expr="24"
                elif isinstance(y_option,(int,float)):
                    y_expr=f"H*{max(0.0,min(float(y_option),1.0)):.4f}"
                else:
                    raise ValueError("foreground_y must be top, bottom, or a 0..1 fraction")
                if options.get("foreground_drift","float")=="float":
                    x_expr=f"({x_expr})+5*sin(t/2)"
                    y_expr=f"({y_expr})+6*sin(t/3)"
                filters.append(f"[{index}:v]scale=-1:{target_height},format=rgba,"
                               "fade=t=in:st=0:d=0.35:alpha=1[foreground]")
                filters.append(f"{current}[foreground]overlay=x='{x_expr}':"
                               f"y='{y_expr}':eval=frame:shortest=1[comp{layer_no}]")
            else:
                filters.append(f"[{index}:v]scale={self.width}:{self.height}:force_original_aspect_ratio=decrease,"
                               f"pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2:color=black@0,format=rgba[graphic]")
                filters.append(f"{current}[graphic]overlay=0:0:shortest=1[comp%d]"%layer_no)
            current=f"[comp{layer_no}]"
        filters.append(f"{current}trim=duration={duration},setpts=PTS-STARTPTS,fps={self.fps},"
                       f"format=yuv420p[vout]")
        self._run(["ffmpeg","-y","-hide_banner","-loglevel","error",*inputs,
                   "-filter_complex",";".join(filters),"-map","[vout]","-an","-t",str(duration),
                   "-r",str(self.fps),"-c:v","libx264","-preset",self.preset,
                   "-crf","19","-pix_fmt","yuv420p",str(destination)])
        return destination

    def render(self,scenes,voiceover,output_path,music=None,sfx=None,subtitles=None,temp_dir=None):
        if not scenes:
            raise ValueError("No scenes supplied")
        voice=Path(voiceover)
        if not voice.is_file():
            raise FileNotFoundError(f"Narration track missing: {voice}")
        if music and not Path(music).is_file():
            raise FileNotFoundError(f"Music file missing: {music}")
        sfx=sfx or []
        for item in sfx:
            if not Path(item["path"]).is_file():
                raise FileNotFoundError(f"SFX file missing: {item['path']}")
        output=Path(output_path)
        output.parent.mkdir(parents=True,exist_ok=True)
        temp=Path(temp_dir) if temp_dir else Path(tempfile.mkdtemp(prefix="alfanba_longform_"))
        temp.mkdir(parents=True,exist_ok=True)
        clips=[]
        for index,scene in enumerate(scenes,1):
            clip=temp/f"scene_{index:03d}.mp4"
            self._scene_clip(scene,clip)
            clips.append(clip)
        inputs=[]
        for clip in clips:
            inputs += ["-i",str(clip)]
        graph=["[0:v]null[v0]"]
        elapsed=float(scenes[0]["duration"])
        previous="[v0]"
        transition_log=[]
        for index in range(1,len(scenes)):
            transition=str(scenes[index].get("transition","cut")).lower()
            if transition=="dissolve":
                duration=min(self.transition_seconds,float(scenes[index-1]["duration"])*.45,float(scenes[index]["duration"])*.45)
                kind="fade"
            elif transition=="dip_to_black":
                duration=min(.45,float(scenes[index-1]["duration"])*.35,float(scenes[index]["duration"])*.35)
                kind="fadeblack"
            else:
                duration=1/self.fps
                kind="fade"
            offset=max(0.0,elapsed-duration)
            label=f"[v{index}]"
            graph.append(f"[{index}:v]null[{index}in];{previous}[{index}in]"
                         f"xfade=transition={kind}:duration={duration:.6f}:offset={offset:.6f}{label}")
            elapsed += float(scenes[index]["duration"])-duration
            previous=label
            transition_log.append({"scene":index+1,"type":transition,"seconds":round(duration,3)})
        inputs += ["-i",str(voice)]
        voice_index=len(clips)
        next_index=voice_index+1
        graph.append(f"[{voice_index}:a]highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:"
                     "attack=15:release=180,aresample=48000[vo]")
        mix_labels=["[vo]"]
        if music:
            inputs += ["-stream_loop","-1","-i",str(music)]
            graph.append(f"[{next_index}:a]volume=0.20,aresample=48000,afade=t=in:st=0:d=2[musicraw]")
            graph.append(f"[musicraw][{voice_index}:a]sidechaincompress=threshold=0.025:ratio=5:"
                         "attack=25:release=650[musicduck]")
            music_fade_start=max(0.0,elapsed-8.0)
            music_fade_duration=min(8.0,elapsed)
            graph.append(f"[musicduck]afade=t=out:st={music_fade_start:.3f}:"
                         f"d={music_fade_duration:.3f}[musicfinal]")
            mix_labels.append("[musicfinal]")
            next_index+=1
        for n,item in enumerate(sfx):
            inputs += ["-i",str(item["path"])]
            delay=max(0,int(float(item.get("start",0))*1000))
            gain=float(item.get("gain",.45))
            graph.append(f"[{next_index}:a]volume={gain},aresample=48000,adelay={delay}|{delay}[sfx{n}]")
            mix_labels.append(f"[sfx{n}]")
            next_index+=1
        graph.append("".join(mix_labels)+f"amix=inputs={len(mix_labels)}:duration=first:"
                     "dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.94[aout]")
        if subtitles:
            ass=temp/"captions.ass"
            self._write_ass(subtitles,ass,font_size=32,margin_v=52)
            escaped=str(ass.resolve()).replace(":","\\:").replace("'","\\'")
            graph.append(f"{previous}ass='{escaped}'[vsub]")
        else:
            graph.append(f"{previous}null[vsub]")
        graph.append("[aout]anull[aout_final]")
        final_duration=elapsed
        self._run(["ffmpeg","-y","-hide_banner","-loglevel","error",*inputs,
                   "-filter_complex",";".join(graph),"-map","[vsub]","-map","[aout_final]",
                   "-t",f"{final_duration:.3f}","-r",str(self.fps),"-c:v","libx264",
                   "-preset",self.preset,"-crf","19","-pix_fmt","yuv420p","-c:a","aac",
                   "-b:a","256k","-ar","48000","-ac","2","-movflags","+faststart",str(output)])
        return {"output":str(output),"duration_seconds":round(final_duration,3),
                "scene_count":len(scenes),"resolution":[self.width,self.height],
                "fps":self.fps,"transitions":transition_log}
