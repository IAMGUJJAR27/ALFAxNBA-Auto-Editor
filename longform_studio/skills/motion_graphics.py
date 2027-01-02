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

    def create_photo_card(self, photo_path, output_path, title, source_line,
                         width=720, height=520, accent="amber"):
        """Frame a real supplied photograph with a readable title and provenance.

        This does not discover, authenticate or license the photo. The caller
        must pass the locally staged, rights-cleared asset and its source line.
        """
        photo_file=Path(photo_path)
        if not photo_file.is_file():
            raise FileNotFoundError(f"Photo card source is missing: {photo_file}")
        if not source_line or not str(source_line).strip():
            raise ValueError("Photo card requires a visible source/provenance line")
        if width<420 or height<320:
            raise ValueError("Photo card dimensions are too small")
        image=Image.new("RGBA",(width+48,height+48),(0,0,0,0))
        shadow=Image.new("RGBA",image.size,(0,0,0,0))
        shadow_draw=ImageDraw.Draw(shadow)
        shadow_draw.rounded_rectangle((20,20,width+25,height+25),radius=8,fill=(0,0,0,145))
        from PIL import ImageFilter, ImageOps
        shadow=shadow.filter(ImageFilter.GaussianBlur(14))
        image.alpha_composite(shadow)
        card=Image.new("RGBA",(width,height),(229,219,199,255))
        draw=ImageDraw.Draw(card)
        draw.rectangle((0,0,width,58),fill=(31,30,27,255))
        accent_color=(198,143,75,255) if accent=="amber" else (173,61,50,255)
        draw.rectangle((0,0,9,height),fill=accent_color)
        title_font=ImageFont.load_default(size=30)
        small_font=ImageFont.load_default(size=18)
        draw.text((30,16),str(title)[:72].upper(),font=title_font,fill=(244,236,221,255))
        with Image.open(photo_file) as original:
            photo=ImageOps.exif_transpose(original).convert("RGB")
            photo=ImageOps.fit(photo,(width-52,height-156),method=Image.Resampling.LANCZOS,centering=(.5,.42))
        card.alpha_composite(photo.convert("RGBA"),(26,78))
        draw=ImageDraw.Draw(card)
        draw.line((26,height-64,width-24,height-64),fill=(91,76,56,190),width=2)
        source=str(source_line).strip()
        max_chars=max(24,int((width-60)/10))
        if len(source)>max_chars:
            source=source[:max_chars-1].rstrip()+"…"
        draw.text((28,height-48),source,font=small_font,fill=(65,56,44,255))
        image.alpha_composite(card,(24,24))
        output=Path(output_path)
        output.parent.mkdir(parents=True,exist_ok=True)
        image.save(output)
        return str(output)

    def evidence_board(self, title, cards, path, connective_lines=True):
        """Compose supplied source cards into a pin-board layout.

        Every item must reference an already designed/photo-card PNG and carry
        a source line. Connector lines are decorative relationships, not proof.
        """
        if not cards:
            raise ValueError("Evidence board needs at least one real card asset")
        for item in cards:
            if not item.get("path") or not Path(item["path"]).is_file():
                raise FileNotFoundError(f"Evidence card asset missing: {item.get('path')}")
            if not item.get("source_line"):
                raise ValueError("Every evidence-board card needs a source line")
        image=Image.new("RGBA",self.size,(12,14,17,255))
        draw=ImageDraw.Draw(image)
        draw.rectangle((0,0,self.size[0],16),fill=(185,61,48,255))
        draw.text((100,58),str(title).upper(),font=ImageFont.load_default(size=50),fill=(232,205,164,255))
        draw.line((100,136,1820,136),fill=(183,135,82,180),width=2)
        if connective_lines and len(cards)>1:
            for index in range(len(cards)-1):
                x1=300+(index%3)*650
                x2=760+((index+1)%3)*420
                y1=300+(index//3)*360
                y2=520+((index+1)//3)*260
                draw.line((x1,y1,x2,y2),fill=(161,58,49,165),width=5)
        positions=[(100,185),(760,185),(1320,185),(300,610),(1040,610)]
        for index,item in enumerate(cards[:5]):
            with Image.open(item["path"]) as card:
                card=card.convert("RGBA")
                card.thumbnail((500,360),Image.Resampling.LANCZOS)
            x,y=positions[index]
            image.alpha_composite(card,(x,y))
        draw=ImageDraw.Draw(image)
        draw.text((100,1010),"SOURCE RECORDS SHOWN ON EACH CARD · CONNECTORS ARE EDITORIAL GUIDES",
                  font=ImageFont.load_default(size=20),fill=(190,179,158,255))
        output=Path(path);output.parent.mkdir(parents=True,exist_ok=True);image.save(output)
        return str(output)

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
