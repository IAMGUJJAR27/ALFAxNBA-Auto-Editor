from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

class CinematicVisualGenerator:
    """Procedural non-historical environments and abstract graphic backplates only."""
    def make_background(self, out_path, kind="arena", width=1920, height=1080, seed=7):
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        im = Image.new("RGB", (width, height))
        px = im.load()
        palette = {
            "paper": ((49, 43, 34), (115, 92, 58)),
            "evidence": ((13, 18, 22), (43, 65, 66)),
            "arena": ((8, 14, 25), (61, 43, 31)),
            "interrogation": ((9, 23, 22), (28, 76, 68)),
        }
        base, glow = palette.get(kind, palette["arena"])
        for y in range(height):
            for x in range(width):
                vignette = max(0, 1 - (((x-width/2)/(width*.78))**2 + ((y-height/2)/(height*.78))**2))
                a = min(1, max(0, vignette*.75))
                px[x, y] = tuple(int(base[k]*(1-a)+glow[k]*a) for k in range(3))
        draw = ImageDraw.Draw(im, "RGBA")
        if kind == "arena":
            for yy in (height*.25, height*.4, height*.58):
                draw.arc((width*.08, yy, width*.92, yy+height*.75), 180, 360, fill=(230,132,55,75), width=5)
            for i in range(36):
                x = int(width*(.08+i*.024)); y = int(height*(.23+(i%5)*.018))
                draw.ellipse((x, y, x+7, y+7), fill=(230,230,218,100))
        elif kind == "evidence":
            for x, y, w, h in ((.1,.18,.33,.43),(.55,.16,.3,.5),(.25,.68,.42,.2)):
                x0, y0 = int(width*x), int(height*y)
                draw.rectangle((x0,y0,x0+int(width*w),y0+int(height*h)),
                               fill=(218,207,176,13), outline=(211,178,112,100), width=3)
        elif kind == "paper":
            for i in range(18):
                y = int(height*(.14+i*.045))
                draw.line((int(width*.14),y,int(width*.86),y),fill=(238,220,183,30),width=2)
        im = im.filter(ImageFilter.GaussianBlur(.3))
        im.save(out, quality=95)
        return str(out)

    @staticmethod
    def prompt_template(description):
        return ("Create a non-historical cinematic documentary background or abstract diagram. "
                "Do not depict an identifiable NBA player, actual game action, jersey, logo, scoreboard, "
                "newspaper clipping or real historical event. Scene purpose: "
                f"{description}. Widescreen 16:9, subtle film texture, charcoal/amber palette, no text.")
