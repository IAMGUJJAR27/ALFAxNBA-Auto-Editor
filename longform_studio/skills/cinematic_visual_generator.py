from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageOps
import math
import random


class CinematicVisualGenerator:
    """Generate non-historical environments and original graphic backplates only.

    Never use this module to depict an identifiable NBA player, a historical game,
    a real event, an authentic newspaper page or a simulated broadcast frame.
    """

    PALETTES = {
        "paper": ((37, 31, 25), (125, 88, 53), (220, 207, 178)),
        "evidence": ((10, 15, 19), (57, 58, 48), (173, 61, 49)),
        "arena": ((5, 10, 18), (71, 46, 29), (209, 145, 75)),
        "interrogation": ((6, 18, 18), (29, 82, 75), (164, 196, 173)),
        "archive": ((13, 14, 16), (71, 53, 35), (213, 172, 119)),
    }

    def make_background(self, out_path, kind="arena", width=1920, height=1080, seed=7):
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        base, glow, accent = self.PALETTES.get(kind, self.PALETTES["arena"])
        image = Image.new("RGBA", (width, height), (*base, 255))

        # Broad blurred light pools give depth without fake historical content.
        light = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        ld = ImageDraw.Draw(light)
        ld.ellipse((width*.15, height*.02, width*.9, height*1.18),
                   fill=(*glow, 145))
        ld.ellipse((width*.52, -height*.3, width*1.15, height*.6),
                   fill=(*accent, 42))
        light = light.filter(ImageFilter.GaussianBlur(max(32, int(width*.11))))
        image = Image.alpha_composite(image, light)

        draw = ImageDraw.Draw(image, "RGBA")
        if kind == "arena":
            # Architectural arena rings and light gantries; no game action.
            for factor, alpha in ((.22, 80), (.34, 58), (.48, 36)):
                box=(width*.08, height*factor, width*.92, height*(factor+1.05))
                draw.arc(box, 188, 352, fill=(226, 157, 89, alpha), width=4)
            draw.line((width*.18,height*.19,width*.82,height*.19),
                      fill=(224,188,132,45),width=3)
            for i in range(48):
                x=int(width*(.08+i*.018))
                y=int(height*(.22+(i%7)*.014))
                draw.ellipse((x,y,x+5,y+5),fill=(235,225,204,75))
            draw.rectangle((0,int(height*.82),width,height),fill=(0,0,0,85))
        elif kind == "evidence":
            # Cork/blackboard treatment with subtle grid and tack points.
            for x in range(60,width,74):
                draw.line((x,0,x,height),fill=(240,227,200,9),width=1)
            for y in range(45,height,74):
                draw.line((0,y,width,y),fill=(240,227,200,8),width=1)
            draw.rectangle((36,34,width-36,height-34),outline=(192,150,96,100),width=3)
            for x,y in ((int(width*.1),int(height*.2)),(int(width*.9),int(height*.2)),
                        (int(width*.5),int(height*.85))):
                draw.ellipse((x-8,y-8,x+8,y+8),fill=(170,55,45,210),
                             outline=(232,190,145,210),width=2)
        elif kind == "paper":
            # Dark archival table surface with a warm paper sheet in perspective.
            paper = Image.new("RGBA",(int(width*.78),int(height*.86)),(0,0,0,0))
            pd=ImageDraw.Draw(paper)
            pw,ph=paper.size
            pd.rectangle((10,10,pw-10,ph-10),fill=(226,216,195,248),
                         outline=(116,91,62,230),width=4)
            for y in range(100,ph-70,44):
                pd.line((50,y,pw-50,y),fill=(76,69,57,32),width=1)
            pd.rectangle((50,42,pw-50,74),fill=(40,34,28,255))
            # A restrained highlight tape strip, not a fabricated document excerpt.
            pd.rectangle((58,int(ph*.4),int(pw*.72),int(ph*.4)+18),
                         fill=(225,185,69,95))
            paper=paper.rotate(-1.2,resample=Image.Resampling.BICUBIC,expand=False)
            shadow=Image.new("RGBA",image.size,(0,0,0,0))
            shadow.alpha_composite(paper,(int(width*.11+20),int(height*.06+22)))
            shadow=shadow.filter(ImageFilter.GaussianBlur(26))
            image=Image.alpha_composite(image,shadow)
            image.alpha_composite(paper,(int(width*.11),int(height*.06)))
        elif kind == "interrogation":
            # Abstract teal room light; do not imply a real police interview.
            for y in range(int(height*.12),int(height*.92),int(height*.16)):
                draw.rectangle((int(width*.08),y,int(width*.92),y+6),
                               fill=(171,213,190,22))
            draw.rectangle((0,int(height*.78),width,height),fill=(0,0,0,105))
            draw.line((int(width*.5),0,int(width*.5),int(height*.74)),
                      fill=(164,197,177,25),width=3)
        elif kind == "archive":
            draw.rectangle((int(width*.055),int(height*.06),int(width*.945),int(height*.94)),
                           outline=(209,172,119,105),width=3)
            for i in range(12):
                y=int(height*(.15+i*.055))
                draw.line((int(width*.1),y,int(width*.9),y),
                          fill=(222,204,170,20),width=1)

        # Deterministic fine grain and restrained edge vignette.
        rng=random.Random(seed)
        grain=Image.new("RGBA",(width,height),(0,0,0,0))
        gd=ImageDraw.Draw(grain)
        for _ in range(max(7000,(width*height)//210)):
            x=rng.randrange(width);y=rng.randrange(height)
            value=rng.choice((185,215,240))
            gd.point((x,y),fill=(value,value,value,rng.randrange(3,13)))
        grain=grain.filter(ImageFilter.GaussianBlur(.25))
        image=Image.alpha_composite(image,grain)
        vignette=Image.new("RGBA",(width,height),(0,0,0,0))
        vd=ImageDraw.Draw(vignette)
        vd.rectangle((0,0,width,height),fill=(0,0,0,0))
        # Layered translucent borders create a subtle photographic vignette.
        for i in range(16):
            inset=int(min(width,height)*.018*i)
            alpha=min(13,2+i)
            vd.rectangle((inset,inset,width-inset,height-inset),
                         outline=(0,0,0,alpha),width=max(1,int(min(width,height)*.012)))
        vignette=vignette.filter(ImageFilter.GaussianBlur(26))
        image=Image.alpha_composite(image,vignette).convert("RGB")
        image.save(out,quality=95)
        return str(out)

    def make_crt_wall(self, photo_paths, out_path, width=1920, height=1080,
                      columns=4, rows=3):
        """Build a wall of CRT screens from distinct supplied image files.

        Every screen image must be supplied by the caller and separately pass
        the production rights/authenticity gate. No images are invented here.
        """
        paths=[Path(p) for p in photo_paths]
        count=columns*rows
        if len(paths)<count or len({str(p.resolve()) for p in paths[:count]})<count:
            raise ValueError(f"CRT wall requires {count} distinct supplied images")
        for path in paths[:count]:
            if not path.is_file():
                raise FileNotFoundError(f"CRT image is missing: {path}")
        out=Path(out_path);out.parent.mkdir(parents=True,exist_ok=True)
        wall=Image.new("RGB",(width,height),(8,10,12))
        glow=Image.new("RGBA",(width,height),(0,0,0,0))
        gd=ImageDraw.Draw(glow)
        margin_x=int(width*.035);margin_y=int(height*.08)
        gap_x=int(width*.022);gap_y=int(height*.04)
        screen_w=(width-2*margin_x-(columns-1)*gap_x)//columns
        screen_h=(height-2*margin_y-(rows-1)*gap_y)//rows
        screen_images=[]
        for path in paths[:count]:
            with Image.open(path) as source:
                screen_images.append(ImageOps.fit(source.convert("RGB"),
                    (screen_w-24,screen_h-36),method=Image.Resampling.LANCZOS))
        for index,screen in enumerate(screen_images):
            row=index//columns;col=index%columns
            x=margin_x+col*(screen_w+gap_x);y=margin_y+row*(screen_h+gap_y)
            draw=ImageDraw.Draw(wall)
            draw.rounded_rectangle((x-12,y-12,x+screen_w+12,y+screen_h+12),
                                   radius=14,fill=(36,38,39),outline=(116,103,82),width=5)
            draw.rectangle((x,y,x+screen_w,y+screen_h),fill=(0,0,0))
            wall.paste(screen,(x+12,y+18))
            # CRT phosphor and scanline treatment, not a broadcast effect.
            overlay=Image.new("RGBA",(screen_w-24,screen_h-36),(12,29,18,28))
            od=ImageDraw.Draw(overlay)
            for yy in range(0,screen_h-36,4):
                od.line((0,yy,screen_w-24,yy),fill=(0,0,0,42),width=1)
            wall.paste(overlay,(x+12,y+18),overlay)
            gd.rectangle((x-30,y-30,x+screen_w+30,y+screen_h+30),
                         fill=(203,139,73,12))
        glow=glow.filter(ImageFilter.GaussianBlur(34))
        wall=Image.alpha_composite(wall.convert("RGBA"),glow).convert("RGB")
        wall.save(out,quality=94)
        return str(out)

    @staticmethod
    def prompt_template(description):
        return ("Create a non-historical cinematic documentary background or abstract diagram. "
                "Do not depict an identifiable NBA player, actual game action, jersey, logo, scoreboard, "
                "newspaper clipping or real historical event. Scene purpose: "
                f"{description}. Widescreen 16:9, subtle film texture, charcoal/amber palette, no text.")
