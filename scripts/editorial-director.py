#!/usr/bin/env python3
"""Turn a pasted narration into a beat-by-beat visual and voice direction plan."""
from pathlib import Path
import json, os, re

ROOT=Path(__file__).resolve().parents[1]
INCOMING=Path(os.environ.get("ALFAXNBA_INCOMING_DIR", ROOT/"incoming")).resolve()
SCRIPT=INCOMING/"script.txt"
PLAN=INCOMING/"editing-plan.json"
if not SCRIPT.is_file(): raise SystemExit("Missing incoming/script.txt")

def split_scenes(raw):
    scenes=[]
    for paragraph in [p.strip() for p in re.split(r"\n\s*\n",raw) if p.strip()]:
        sentences=[x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'])",paragraph) if x.strip()]
        if not sentences: sentences=[paragraph]
        group=[]; words=0
        for sentence in sentences:
            count=len(sentence.split())
            if group and (len(group)>=2 or words+count>34):
                scenes.append(" ".join(group)); group=[]; words=0
            group.append(sentence); words+=count
        if group: scenes.append(" ".join(group))
    return scenes

paragraphs=split_scenes(SCRIPT.read_text(encoding="utf-8"))
if not paragraphs: raise SystemExit("The narration script is empty.")

def named_entities(text):
    skip={"The","This","That","When","What","Why","But","And","After","Before","Then","His","Her","Their","Because","Imagine"}
    words=re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b",text)
    out=[]
    for x in words:
        if x not in skip and x not in out: out.append(x)
    return out[:5]

def extract_stats(text):
    pattern=re.compile(r"\b\d+(?:\.\d+)?(?:%|\s*(?:points|rebounds|assists|years|games|seasons|million|billion))?\b",re.I)
    found=[]
    for match in pattern.finditer(text):
        before=" ".join(text[:match.start()].split()[-3:])
        after=" ".join(text[match.end():].split()[:2])
        label=(before+" "+after).strip().upper() or "SCRIPT NUMBER"
        found.append({"value":match.group(0).strip(),"label":label[:38],"note":"Extracted from narration"})
        if len(found)>=4: break
    return found

def extract_events(text):
    dates=re.findall(r"\b(?:19|20)\d{2}\b|\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:,\s*\d{4})?\b",text,re.I)
    if not dates:return []
    entities=named_entities(text)
    return [{"date":d,"title":(entities[i] if i<len(entities) else "DOCUMENTED MOMENT"),"detail":text[:85]} for i,d in enumerate(dates[:4])]

def classify(text,i,total):
    t=text.lower()
    if i==0:return "hero"
    if i==total-1:return "close"
    if re.search(r'["“][^"”]{8,}["”]',text):return "quote"
    if extract_events(text):return "timeline"
    if extract_stats(text):return "stats"
    if re.search(r"\b(?:map|moved from|travelled to|traveled to|based in|in chicago|in detroit|in los angeles|in boston|in new york)\b",t):return "map"
    if re.search(r"\b(?:connected|connection|relationship|network|influenced|linked|family|brother|father|son|studied|mentor|inspired)\b",t):return "diagram"
    if re.search(r"\b(?:court|possession|shot clock|three.pointer|three pointer|defense|offense|pick.and.roll|playbook|dunk|shot)\b",t):return "game"
    if re.search(r"\b(?:report|document|letter|filing|investigation|lawsuit|transcript|newspaper|headline|memo)\b",t):return "document"
    if len(named_entities(text))>=2:return "evidence"
    return "portrait" if named_entities(text) else "context"

def delivery(text,i,total):
    t=text.lower()
    if re.search(r"\b(?:imagine|suddenly|but then|until|shocking|never|impossible|revealed|secret|threat|pressure|danger|hated|betrayed|refused|silence|nobody knew)\b",t):
        return {"mode":"tension","speed":0.90,"pause":0.62,"sfx":"riser"}
    if re.search(r"\b(?:exploded|dominated|destroyed|crushed|dunk|slam|unbelievable|historic|record.breaking|incredible|scored)\b",t):
        return {"mode":"impact","speed":1.06,"pause":0.34,"sfx":"impact"}
    if re.search(r"\b(?:because|therefore|meanwhile|however|history|career|legacy|years later|remember)\b",t):
        return {"mode":"reflective","speed":0.93,"pause":0.38,"sfx":"paper"}
    if i==0:return {"mode":"hook","speed":0.97,"pause":0.55,"sfx":"impact"}
    if i==total-1:return {"mode":"payoff","speed":0.92,"pause":0.72,"sfx":"riser"}
    return {"mode":"confident","speed":1.0,"pause":0.25,"sfx":"whoosh"}

def headline(text):
    stop={"what","happened","when","why","did","how","the","and","in","on","at","to","for","a","an","of","so","much","their","his","her","they","both","this","that","then","but","with","from","after","before","later","closely"}
    words=[w for w in re.findall(r"[A-Za-z0-9'’-]+",text) if w.lower() not in stop]
    return " ".join(words[:5]).upper()[:42] or "THE STORY"

scenes=[]
for i,paragraph in enumerate(paragraphs):
    kind=classify(paragraph,i,len(paragraphs)); mood=delivery(paragraph,i,len(paragraphs))
    names=named_entities(paragraph); stats=extract_stats(paragraph); events=extract_events(paragraph)
    scene={
      "type":kind,"kicker":mood["mode"].upper()+" / ALFAXNBA","visual":headline(paragraph),
      "detail":" / ".join(names[:3]) if names else "DOCUMENTARY SEQUENCE",
      "panel_tag":kind.upper()+" / CASE FILE","panel_title":headline(paragraph),
      "panel_note":paragraph[:115],"motion":["slow_push","parallax","pan_left","reveal","drift","zoom_out","pan_right","tilt"][i%8],
      "sfx":mood["sfx"],"delivery":mood["mode"],"voice_speed":mood["speed"],"pause_after":mood["pause"],
      "visual_prompt":("Original cinematic editorial illustration inspired by this exact story beat: "+paragraph[:280]+
       ". Use archival-paper texture, authentic basketball arena or historical context when appropriate, charcoal and warm amber with restrained red, realistic photojournalistic lighting, layered documentary composition, no text, no logos, no fabricated historical evidence."),
      "generate_visual":False
    }
    if stats: scene["stats"]=stats
    if events: scene["events"]=events
    if kind=="quote":
        q=re.search(r'["“]([^"”]{8,})["”]',paragraph)
        if q: scene["quote"]=q.group(1); scene["attribution"]="ATTRIBUTION NOT PROVIDED IN SCRIPT"
    if kind=="diagram" and len(names)>=2:
        scene["nodes"]=[{"label":n} for n in names[:4]]
        scene["edges"]=[{"from":j,"to":j+1} for j in range(min(3,len(names)-1))]
    if kind=="document":
        scene["document_text"]=paragraph[:350]
        scene["document_title"]="ARCHIVAL RECORD / EDITORIAL RECONSTRUCTION"
        scene["stamp"]="CASE FILE"
    if kind=="evidence":
        scene["stats"]=[{"title":n.upper(),"value":"PHOTO / SOURCE","note":"Scene research candidate"} for n in names[:4]] or stats
    if kind=="map":
        scene["map_label"]="LOCATION SEQUENCE / VERIFY SOURCE"
    scenes.append(scene)

PLAN.write_text(json.dumps({"voice":"am_michael","voice_speed":1.0,"scenes":scenes,
 "director":"script-beat-director-v2","notes":"One scene per beat. Facts, dates and numeric overlays are extracted only from supplied narration; never invent missing details."},ensure_ascii=False,indent=2),encoding="utf-8")
print(f"Directed {len(scenes)} separate scenes | "+", ".join(x["type"]+":"+x["delivery"] for x in scenes))
