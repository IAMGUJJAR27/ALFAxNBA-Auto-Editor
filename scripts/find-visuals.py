#!/usr/bin/env python3
"""Find unique, scene-specific Commons photo candidates with permissive licence metadata."""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import html, json, os, re, time

ROOT=Path(__file__).resolve().parents[1]
INCOMING=Path(os.environ.get("ALFAXNBA_INCOMING_DIR", ROOT/"incoming")).resolve(); ASSETS=INCOMING/"assets"; OUT=Path(os.environ.get("ALFAXNBA_OUTPUT_DIR", ROOT/"output")).resolve()
ASSETS.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
SCRIPT=INCOMING/"script.txt"
if not SCRIPT.is_file(): raise SystemExit("Missing incoming/script.txt")
def split_scenes(raw_text):
 scenes=[]
 for paragraph in [p.strip() for p in re.split(r"\x0a\s*\x0a", raw_text) if p.strip()]:
  sentences=[x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'])",paragraph) if x.strip()] or [paragraph]
  group=[]; words=0
  for sentence in sentences:
   count=len(sentence.split())
   if group and (len(group)>=2 or words+count>34):
    scenes.append(" ".join(group)); group=[]; words=0
   group.append(sentence); words+=count
  if group: scenes.append(" ".join(group))
 return scenes
paragraphs=split_scenes(SCRIPT.read_text(encoding="utf-8"))
STOP=set("a an the and or but for nor so yet as at by in of on to up via with from into about after before during between through over under this that these those it its they them their there then than when where what who why how your you are was were is be been being have has had do does did can will would could should may might must not no yes we our us i me my he she his her which while also only very more most some any all each every other another such just like said says say told made make one two three four five first second third new old against across".split())

def tokens(v):
 # Split CamelCase Commons filenames such as MichaelJordan.jpg before matching.
 v=re.sub(r"(?<=[a-z])(?=[A-Z])"," ",v)
 return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9'-]{2,}",v) if w.lower() not in STOP}
def queries(text):
 clean=re.sub(r"^\[(HOOK|EVIDENCE|CONTEXT|TURNING POINT|ENDING)\]\s*","",text,flags=re.I)
 quoted=re.findall(r'["“](.{3,70}?)[”"]',clean)
 proper=re.findall(r"\b(?:[A-Z][a-z]+|NBA|NFL|NBA Finals|NCAA)(?:\s+(?:[A-Z][a-z]+|NBA|NFL)){0,2}\b",clean)
 proper=[name for name in proper if name.lower() not in {"the","this","that","in","on","after","before","then","their","his","her","but","and","what","why","how","imagine"}]
 names=[name+" basketball" for name in proper] if re.search(r"\b(?:nba|basketball|player|court|team)\b",clean,re.I) else proper
 words=[w for w in re.findall(r"[A-Za-z][A-Za-z0-9'-]{2,}",clean) if w.lower() not in STOP]
 phrases=quoted+names+proper+[" ".join(words[:7])]
 result=[]; seen=set()
 for q in phrases:
  q=re.sub(r"\s+"," ",q).strip()
  if q and q.lower() not in seen: seen.add(q.lower()); result.append(q)
  if len(result)==6: break
 return result or ["basketball"]
def api(params):
 req=Request("https://commons.wikimedia.org/w/api.php?"+urlencode(params),headers={"User-Agent":"ALFAxNBA-Documentary/3.0 (scene-specific image research)"})
 with urlopen(req,timeout=25) as r:return json.loads(r.read().decode("utf-8"))
def field(meta,key): return html.unescape(str((meta.get(key) or {}).get("value",""))).strip()
def licensed(meta):
 raw=" ".join(str(meta.get(k,"")) for k in ("LicenseShortName","UsageTerms")).lower()
 if any(x in raw for x in ("noncommercial","non-commercial","by-nc","by-nd","no derivatives","fair use","all rights reserved","unknown","copyright")): return False
 return any(x in raw for x in ("cc0","public domain","public-domain","cc-by","cc by","gfdl"))
def score_for(text,page,meta):
 st=tokens(text); title=tokens(page.get("title","").replace("File:",""))
 desc=tokens(field(meta,"ImageDescription")+" "+field(meta,"ObjectName"))
 matches=sorted(st&(title|desc))
 return min(1.0,(2.5*len(st&title)+0.7*len(st&desc))/max(5.0,2.0*min(5,len(st)))),matches

used=set(); manifest=[]; reports=[]
build_salt=int(os.environ.get("GITHUB_RUN_ID","0") or 0)
for idx,paragraph in enumerate(paragraphs,1):
 qs=queries(paragraph); candidates={}
 for q in qs:
  try:
   data=api({"action":"query","format":"json","generator":"search","gsrsearch":q,"gsrnamespace":6,"gsrlimit":15,"prop":"imageinfo","iiprop":"url|mime|extmetadata","iiurlwidth":1800})
   pages=(data.get("query") or {}).get("pages",{}).values()
  except Exception as e:
   print(f"[WARN] scene {idx} search {q}: {e}"); continue
  for page in pages:
   title=page.get("title","")
   if not title or title in used: continue
   if any(term in title.lower() for term in ("logo","poster","screenshot","collage","banner","cover","graphic","infographic","icon","emblem","wallpaper")): continue
   info=(page.get("imageinfo") or [{}])[0]; meta=info.get("extmetadata") or {}; mime=info.get("mime","")
   if not licensed(meta) or not mime.startswith("image/") or mime=="image/svg+xml": continue
   if int(info.get("width",0) or 0)<500 or int(info.get("height",0) or 0)<350: continue
   score,matches=score_for(paragraph,page,meta)
   prev=candidates.get(title)
   if prev is None or score>prev["score"]:
    candidates[title]={"page":page,"info":info,"meta":meta,"score":score,"matches":matches,"query":q}
  time.sleep(.12)
 ranked=sorted(candidates.values(),key=lambda x:x["score"],reverse=True)
 pool=[x for x in ranked[:8] if x["score"]>=0.42]
 # Rotate among relevant candidates using the build ID so reruns can discover fresh alternatives.
 if pool:
  offset=(build_salt+idx*3)%len(pool)
  pool=pool[offset:]+pool[:offset]
 selected=[]
 # Two different images per beat: one cinematic background, one foreground/cutout candidate.
 for role,candidate in zip(("background","foreground"),pool[:2]):
  page,info,meta=candidate["page"],candidate["info"],candidate["meta"]
  image_url=info.get("thumburl") or info.get("url")
  suffix=".jpg" if "jpeg" in info.get("mime","") else ".png" if "png" in info.get("mime","") else ".webp"
  target=ASSETS/f"auto_visual_scene_{idx:03d}_{'bg' if role=='background' else 'fg'}{suffix}"
  try:
   req=Request(image_url,headers={"User-Agent":"ALFAxNBA-Documentary/3.0"})
   with urlopen(req,timeout=40) as response: data=response.read()
   if len(data)<4000: raise ValueError("Image too small")
   target.write_bytes(data); used.add(page.get("title",""))
   entry={"scene":idx,"role":role,"status":"candidate_downloaded","confidence":round(candidate["score"],3),
          "matched_terms":candidate["matches"],"query":candidate["query"],"file":target.name,
          "title":page.get("title",""),"source_page":"https://commons.wikimedia.org/wiki/"+page.get("title","").replace(" ","_"),
          "author":field(meta,"Artist"),"credit":field(meta,"Credit"),"license":field(meta,"LicenseShortName"),
          "license_url":field(meta,"LicenseUrl"),"description":field(meta,"ImageDescription")}
   manifest.append(entry); selected.append({k:entry[k] for k in ("role","file","title","confidence","source_page","license")})
   print(f"[OK] Scene {idx} {role}: {target.name} confidence={candidate['score']:.2f}")
  except Exception as e: print(f"[WARN] scene {idx} {role} download failed: {e}")
 status="two_unique_visuals" if len(selected)==2 else "one_unique_visual" if selected else "graphic_only_no_safe_match"
 reports.append({"scene":idx,"status":status,"queries":qs,"visuals":selected,
                 "note":"Each Commons file is assigned to at most one scene in this build. Verify person/event identity manually."})
 if not selected: print(f"[GRAPHIC] Scene {idx}: no sufficiently relevant licensed image; use designed graphics.")
(OUT/"visual-credits.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"visual-research-report.json").write_text(json.dumps({"researcher":"commons-unique-per-scene-v3",
 "rules":["Never reuse the same Commons file across scenes in one build.","Use up to two distinct scene-specific images: background and foreground candidate.",
 "Low-confidence or missing results remain graphic-only.","Licence metadata is not legal advice and identity is not verified."],
 "scenes":reports},ensure_ascii=False,indent=2),encoding="utf-8")
print(f"Visual research complete: {len(manifest)} unique image(s) for {len(paragraphs)} scenes; {sum(not x['visuals'] for x in reports)} graphic-only scenes.")
