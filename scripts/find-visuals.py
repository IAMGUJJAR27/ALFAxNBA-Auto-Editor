#!/usr/bin/env python3
"""Find one openly licensed Wikimedia Commons visual per script paragraph.

Only downloads files whose metadata identifies a public-domain or permissive
free licence. Writes a credit manifest for every downloaded asset.
"""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import html
import json
import re
import time

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "incoming"
ASSETS = INCOMING / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
SCRIPT = INCOMING / "script.txt"
if not SCRIPT.exists():
    raise SystemExit("Missing incoming/script.txt")
paragraphs = [p.strip() for p in re.split(r"\n\s*\n", SCRIPT.read_text(encoding="utf-8")) if p.strip()]
stop = set("the and for that with from this they them their there then than into about after before when where what who why how your you are was were have has had his her its our out not but all can will would could should".split())

def query_for(text):
    text = re.sub(r"^\[(HOOK|EVIDENCE|CONTEXT|TURNING POINT|ENDING)\]\s*", "", text, flags=re.I)
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]{2,}", text)
    chosen = []
    for word in words:
        if word.lower() not in stop and word.lower() not in {x.lower() for x in chosen}:
            chosen.append(word)
        if len(chosen) >= 7:
            break
    return " ".join(chosen) or "basketball"

def get_json(url):
    req = Request(url, headers={"User-Agent": "ALFAxNBA-AutoEditor/1.0 (documentary visual discovery)"})
    with urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def allowed_license(meta):
    raw = " ".join(str(meta.get(k, "")) for k in ("LicenseShortName", "UsageTerms")).lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", raw)
    # Reject non-commercial and no-derivatives variants: the editor crops,
    # layers and modifies visuals, and the channel may be monetized.
    forbidden = ("noncommercial", "non-commercial", "by-nc", "by-nd",
                 "no-derivatives", "no derivatives", "fair-use",
                 "all-rights-reserved", "unknown")
    if any(term in normalized or term in raw for term in forbidden):
        return False
    allowed = ("cc0", "public-domain", "public domain", "cc-by", "cc by",
               "cc-by-sa", "cc by-sa", "gfdl")
    return any(term in normalized or term in raw for term in allowed)

manifest = []
for index, paragraph in enumerate(paragraphs, 1):
    query = query_for(paragraph)
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": 8,
        "prop": "imageinfo", "iiprop": "url|extmetadata",
        "iiurlwidth": 1800
    }
    try:
        data = get_json("https://commons.wikimedia.org/w/api.php?" + urlencode(params))
        pages = list(data.get("query", {}).get("pages", {}).values())
    except Exception as exc:
        print(f"[WARN] Commons search failed for scene {index}: {exc}")
        continue
    selected = None
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        if not allowed_license(meta):
            continue
        mime = info.get("mime", "")
        if not mime.startswith("image/") or mime == "image/svg+xml":
            continue
        url = info.get("thumburl") or info.get("url")
        if url:
            selected = (page, info, meta, url)
            break
    if not selected:
        print(f"[INFO] No clearly permissive Commons image found for scene {index}: {query}")
        continue
    page, info, meta, image_url = selected
    suffix = ".jpg" if "jpeg" in info.get("mime", "") else ".png" if "png" in info.get("mime", "") else ".webp"
    target = ASSETS / f"auto_visual_scene_{index:03d}{suffix}"
    try:
        req = Request(image_url, headers={"User-Agent": "ALFAxNBA-AutoEditor/1.0"})
        with urlopen(req, timeout=40) as response:
            content = response.read()
        if len(content) < 4000:
            continue
        target.write_bytes(content)
        def val(key):
            return html.unescape(str((meta.get(key) or {}).get("value", ""))).strip()
        manifest.append({
            "scene": index, "query": query, "file": target.name,
            "title": page.get("title", ""),
            "source_page": "https://commons.wikimedia.org/wiki/" + page.get("title", "").replace(" ", "_"),
            "author": val("Artist"), "credit": val("Credit"),
            "license": val("LicenseShortName"), "license_url": val("LicenseUrl"),
            "description": val("ImageDescription")
        })
        print(f"[OK] Scene {index}: downloaded {target.name} ({val('LicenseShortName')})")
        time.sleep(0.15)
    except Exception as exc:
        print(f"[WARN] Download failed for scene {index}: {exc}")

(ROOT / "output").mkdir(exist_ok=True)
(ROOT / "output" / "visual-credits.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Visual discovery complete: {len(manifest)}/{len(paragraphs)} scenes matched.")
