from pathlib import Path
from rembg import remove
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "projects" / "nba" / "assets"
source = ASSETS / "player-source.png"
target = ASSETS / "hero.png"

if not source.exists():
    print("No player-source.png supplied; skipping automatic cutout.")
    raise SystemExit(0)

image = Image.open(source).convert("RGBA")
cutout = remove(image)
cutout.save(target, format="PNG")
print(f"Transparent player cutout saved: {target}")
