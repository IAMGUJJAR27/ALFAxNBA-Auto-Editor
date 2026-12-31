#!/usr/bin/env python3
"""Create a script-only documentary edit plan: scene direction, delivery and visual prompts."""
from pathlib import Path
import json, re

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "incoming"
SCRIPT = INCOMING / "script.txt"
PLAN = INCOMING / "editing-plan.json"
if not SCRIPT.is_file():
    raise SystemExit("Missing incoming/script.txt")
paragraphs = [p.strip() for p in re.split(r"\n\s*\n", SCRIPT.read_text(encoding="utf-8")) if p.strip()]
if not paragraphs:
    raise SystemExit("The narration script is empty.")

def classify(text, i, total):
    t = text.lower()
    if i == 0: return "hero"
    if i == total - 1: return "close"
    if re.search(r'["“][^"”]{8,}["”]', text): return "quote"
    if re.search(r"\b(?:19|20)\d{2}\b|\b(?:season|finals|championship|draft|trade deadline)\b", t): return "timeline"
    if re.search(r"\b(?:points|rebounds|assists|steals|blocks|percent|record|average|scored|score|stats|million|billion)\b", t): return "stats"
    if re.search(r"\b(?:court|possession|shot clock|three.pointer|pick.and.roll|defense|offense|play)\b", t): return "game"
    if re.search(r"\b(?:report|document|letter|filing|investigation|lawsuit|transcript|evidence)\b", t): return "evidence"
    if re.search(r"\b(?:connected|connection|relationship|network|influenced|linked|rivalry|against)\b", t): return "diagram"
    if re.search(r"\b(?:he|his|player|coach|career|legacy|person)\b", t): return "portrait"
    return "context"

def delivery(text, i, total):
    t = text.lower()
    if re.search(r"\b(?:imagine|suddenly|but then|until|shocking|never|impossible|revealed|secret|threat|pressure|danger|hated|betrayed|refused|silence)\b", t):
        return {"mode":"tension", "speed":0.92, "pause":0.48, "sfx":"riser"}
    if re.search(r"\b(?:exploded|dominated|destroyed|crushed|dunk|slam|爆|unbelievable|historic|record.breaking|incredible)\b", t):
        return {"mode":"impact", "speed":1.04, "pause":0.28, "sfx":"impact"}
    if re.search(r"\b(?:because|therefore|meanwhile|however|history|career|legacy|years later|remember)\b", t):
        return {"mode":"reflective", "speed":0.94, "pause":0.24, "sfx":"paper"}
    if i == 0: return {"mode":"hook", "speed":0.98, "pause":0.42, "sfx":"impact"}
    if i == total - 1: return {"mode":"payoff", "speed":0.94, "pause":0.58, "sfx":"riser"}
    return {"mode":"confident", "speed":1.0, "pause":0.20, "sfx":"whoosh"}

def display_head(text):
    words = re.findall(r"[A-Za-z0-9'’-]+", text)
    return " ".join(words[:8]).upper()[:58] or "THE STORY"

scenes = []
for i, paragraph in enumerate(paragraphs):
    kind = classify(paragraph, i, len(paragraphs))
    emotion = delivery(paragraph, i, len(paragraphs))
    # Keep prompts illustrative. Historical facts must use a verified real source image.
    prompt = ("Cinematic editorial illustration for an NBA investigative documentary: " +
              paragraph[:260] +
              ". Layered archival-paper texture, charcoal shadows, restrained warm amber and muted red, "
              "realistic arena atmosphere, dramatic directional lighting; no text, no logos, no fake archival evidence.")
    scenes.append({
        "type": kind,
        "kicker": emotion["mode"].upper() + " / ALFAXNBA",
        "visual": display_head(paragraph),
        "detail": "DOCUMENTARY SEQUENCE",
        "panel_tag": kind.upper() + " / FIELD NOTES",
        "panel_title": display_head(paragraph),
        "panel_note": paragraph[:110],
        "motion": ["slow_push","parallax","pan_left","reveal","drift","zoom_out","pan_right","tilt"][i % 8],
        "sfx": emotion["sfx"],
        "visual_prompt": prompt,
        "generate_visual": False,
        "delivery": emotion["mode"],
        "voice_speed": emotion["speed"],
        "pause_after": emotion["pause"]
    })

plan = {"voice":"am_michael", "voice_speed":1.0, "scenes":scenes,
        "director":"automatic-script-director-v1",
        "notes":"Scene timing follows the generated narration audio. Historical visual candidates require source/licence review."}
PLAN.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Automatic edit plan created: {len(scenes)} scenes | delivery modes: " +
      ", ".join(x["delivery"] for x in scenes))
