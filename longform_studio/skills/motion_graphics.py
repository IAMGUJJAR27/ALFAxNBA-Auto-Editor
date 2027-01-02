from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import subprocess
import tempfile

class AdvancedMotionGraphicsEngine:
    """Original source-labelled data graphics; never fabricate source material."""
    def __init__(self, size=(1920,1080)):
        self.size = size

    def _base(self, title):
        image = Image.new("RGBA", self.size, (7,13,23,255))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0,0,self.size[0],14), fill=(190,111,54,255))
        draw.text((100,82),str(title).upper(),fill=(241,235,221,255),font=ImageFont.load_default(size=52))
        return image, draw

    def scorecard(self, title, left, right, subtitle, path, source_line="SOURCE: NOT PROVIDED"):
        image, draw = self._base(title)
        draw.text((140,380),str(left),fill=(243,243,239,255),font=ImageFont.load_default(size=100))
        draw.text((900,390),"VS",fill=(205,139,82,255),font=ImageFont.load_default(size=66))
        draw.text((1160,380),str(right),fill=(243,243,239,255),font=ImageFont.load_default(size=100))
        draw.text((100,760),str(subtitle),fill=(194,193,184,255),font=ImageFont.load_default(size=40))
        draw.line((100,930,1820,930),fill=(200,153,91,180),width=2)
        draw.text((100,954),str(source_line),fill=(190,177,153,255),font=ImageFont.load_default(size=24))
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        image.save(path)
        return str(path)

    def split_stat(self, title, labels, values, path, source_line="SOURCE: NOT PROVIDED"):
        if not labels or len(labels) != len(values):
            raise ValueError("labels and values must be equal, non-empty arrays")
        if any(float(v) < 0 for v in values):
            raise ValueError("Stat values must be non-negative")
        image, draw = self._base(title)
        maximum = max(map(float,values)) or 1
        y = 300
        for label, value in zip(labels,values):
            draw.text((100,y),str(label),fill=(230,227,218,255),font=ImageFont.load_default(size=38))
            x=650; width=int(950*float(value)/maximum)
            draw.rectangle((x,y,x+width,y+50),fill=(200,125,65,210))
            draw.text((x+width+25,y),str(value),fill="white",font=ImageFont.load_default(size=36))
            y += min(150,600/max(1,len(labels)))
        draw.text((100,960),str(source_line),fill=(190,177,153,255),font=ImageFont.load_default(size=24))
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        image.save(path)
        return str(path)

    def timeline(self, events, path, source_line="SOURCE: NOT PROVIDED"):
        if not events:
            raise ValueError("Timeline requires at least one event")
        image, draw = self._base("Timeline")
        y=530; draw.line((120,y,1800,y),fill=(207,139,76,255),width=6)
        count=len(events)
        for i,event in enumerate(events):
            date,label=event
            x=150+i*(1600/max(1,count-1))
            draw.ellipse((x-13,y-13,x+13,y+13),fill=(245,230,204,255))
            draw.text((x-35,y+35),str(date),fill="white",font=ImageFont.load_default(size=26))
            draw.text((x-35,y-105),str(label),fill=(227,217,197,255),font=ImageFont.load_default(size=25))
        draw.text((100,960),str(source_line),fill=(190,177,153,255),font=ImageFont.load_default(size=24))
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        image.save(path)
        return str(path)

    def animated_split_stat(self, title, labels, values, path, duration=6.0, fps=30,
                             footnote="ORIGINAL GRAPHIC · VERIFY SOURCE"):
        if not labels or len(labels)!=len(values):
            raise ValueError("labels and values must be equal, non-empty arrays")
        if any(float(v)<0 for v in values):
            raise ValueError("stat values must be non-negative")
        total=max(1,round(float(duration)*int(fps)))
        maximum=max(float(v) for v in values) or 1
        with tempfile.TemporaryDirectory(prefix="alfanba_stat_frames_") as td:
            for frame in range(total):
                progress=frame/max(1,total-1)
                eased=1-(1-progress)**3
                image,draw=self._base(title)
                draw.text((100,955),str(footnote),fill=(178,181,190,255),font=ImageFont.load_default(size=24))
                y=280
                gap=min(175,620/max(1,len(labels)))
                for label,value in zip(labels,values):
                    draw.text((110,y),str(label),fill=(230,227,218,255),font=ImageFont.load_default(size=38))
                    bar_y=y+65
                    draw.rounded_rectangle((110,bar_y,1760,bar_y+48),radius=12,fill=(38,48,61,255))
                    width=int(1550*float(value)/maximum*eased)
                    if width:
                        draw.rounded_rectangle((110,bar_y,110+width,bar_y+48),radius=12,fill=(200,125,65,255))
                    draw.text((1120,bar_y+58),str(int(round(float(value)*eased))),fill=(245,235,220,255),font=ImageFont.load_default(size=32))
                    y+=gap
                image.convert("RGB").save(Path(td)/f"frame_{frame:05d}.png")
            output=Path(path);output.parent.mkdir(parents=True,exist_ok=True)
            subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-framerate",str(fps),
                            "-i",str(Path(td)/"frame_%05d.png"),"-c:v","libx264","-preset","veryfast",
                            "-crf","19","-pix_fmt","yuv420p","-r",str(fps),"-movflags","+faststart",
                            str(output)],check=True)
        return str(path)
