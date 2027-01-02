#!/usr/bin/env python3
"""Source-aware NBA visual researcher. Produces reviewable, provenance-rich scene manifests."""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import csv, datetime, html, json, os, re, time

ROOT=Path(__file__).resolve().parents[1]
INCOMING=Path(os.environ.get("ALFAXNBA_INCOMING_DIR",ROOT/"incoming")).resolve()
ASSETS=INCOMING/"assets"
OUT=Path(os.environ.get("ALFAXNBA_OUTPUT_DIR",ROOT/"output")).resolve()
ASSETS.mkdir(parents=True,exist_ok=True); OUT.mkdir(parents=True,exist_ok=True)
SCRIPT=INCOMING/"script.txt"; PLAN=INCOMING/"editing-plan.json"
if not SCRIPT.is_file() or not PLAN.is_file(): raise SystemExit("Missing script or editing plan.")
plan=json.loads(PLAN.read_text(encoding="utf-8"))
scene_plans=plan.get("scenes",[])
raw=SCRIPT.read_text(encoding="utf-8")

def split_scenes(value):
    result=[]
    for p in [x.strip() for x in re.split(r"\n\s*\n",value) if x.strip()]:
        sentences=[x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'])",p) if x.strip()] or [p]
        group=[]; count=0
        for s in sentences:
            n=len(s.split())
            if group and (len(group)>=2 or count+n>34):
                result.append(" ".join(group)); group=[]; count=0
            group.append(s); count+=n
        if group: result.append(" ".join(group))
    return result

def clean(s): return html.unescape(re.sub(r"<[^>]+>"," ",str(s or ""))).strip()
def words(s): return set(re.findall(r"[a-z0-9]+",str(s).lower()))
STOP=set("the and for with that this from into about after before when where what which who why how were was are is has had have his her their they them then than but not you your they their it its a an to of in on at by as or be been have had do did can will would could should may might must".split())
def api(params,host="commons.wikimedia.org"):
    url="https://"+host+"/w/api.php?"+urlencode(params)
    req=Request(url,headers={"User-Agent":"ALFANBA-SourceAwareResearch/1.0 (documentary asset research; contact via GitHub repository)"})
    with urlopen(req,timeout=30) as r:return json.loads(r.read().decode("utf-8"))
def ext(meta,key): return clean((meta.get(key) or {}).get("value",""))
def entities(text):
    # Preserve explicit player/team names from narration; heuristic only, surfaced for human confirmation.
    skip={"The","This","That","When","What","Why","How","But","And","After","Before","Then","His","Her","Their","Because","Imagine","However","Meanwhile","Nobody","One"}
    found=[]
    for x in re.findall(r"\b(?:[A-Z][a-z]+(?:[-'][A-Za-z]+)?|NBA|WNBA)(?:\s+(?:[A-Z][a-z]+(?:[-'][A-Za-z]+)?|NBA|WNBA)){0,2}\b",text):
        if x.split()[0] not in skip and x not in found: found.append(x)
    return found[:8]
def dates(text):
    return re.findall(r"\b(?:19|20)\d{2}\b|\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:,\s*\d{4})?\b",text,re.I)
def is_action(text,kind):
    return kind=="game" or bool(re.search(r"\b(?:scored|dunked|shot|blocked|stole|fouled|fought|hit|tackled|game-winning|buzzer-beater|playoff game|finals game|on the court|during the game|game footage|highlights)\b",text,re.I))
def license_info(meta):
    short=ext(meta,"LicenseShortName"); terms=ext(meta,"UsageTerms"); url=ext(meta,"LicenseUrl")
    raw=(short+" "+terms).lower()
    ok=not any(x in raw for x in ("noncommercial","non-commercial","by-nc","by-nd","no derivatives","fair use","all rights reserved","unknown","copyright")) and any(x in raw for x in ("cc0","public domain","public-domain","cc-by","cc by","gfdl"))
    return ok,short,url,terms
def query_list(text,sp,names,years):
    event=clean(sp.get("panel_title","")+" "+sp.get("visual",""))
    kind=sp.get("type","")
    qs=[]
    if names: qs += [n+" basketball" for n in names[:4]]
    if event and event!="THE STORY": qs += [event+" NBA"]
    if years: qs += [" ".join(years[:2])+" "+ " ".join(names[:2])+" NBA"]
    qs += [ " ".join(re.findall(r"[A-Za-z][A-Za-z'-]{2,}",text)[:8])+" NBA"]
    out=[]; seen=set()
    for q in qs:
        q=re.sub(r"\s+"," ",q).strip()
        if q and q.lower() not in seen: seen.add(q.lower()); out.append(q)
    return out[:7]
def relevance(text,names,years,title,desc,event):
    required=set()
    for n in names: required |= words(n)-STOP
    story=(words(text)|words(event))-STOP
    meta=words(title+" "+desc)
    entity_hits=required&meta; story_hits=story&meta
    entity_score=len(entity_hits)/max(1,len(required))
    story_score=len(story_hits)/max(5,min(12,len(story)))
    year_hits=[y for y in years if y in meta]
    score=min(1,0.68*entity_score+0.24*story_score+0.08*bool(year_hits))
    return round(score,3),sorted(entity_hits),year_hits

scenes=split_scenes(raw)
if len(scenes)!=len(scene_plans):
    raise SystemExit(f"Scene-plan mismatch: script has {len(scenes)} beats; director has {len(scene_plans)}.")
manifest=[]; reports=[]; globally_used=set()
for i,(narration,sp) in enumerate(zip(scenes,scene_plans),1):
    names=entities(narration)
    # Prefer director names, but keep source evidence and ambiguity visible.
    planned=[x.strip() for x in str(sp.get("detail","")).split("/") if x.strip()!="DOCUMENTARY SEQUENCE"]
    for n in planned:
        if n not in names: names.append(n)
    years=dates(narration)
    event=clean(sp.get("panel_title","")+" "+sp.get("visual",""))
    kind=sp.get("type","context")
    need_footage=is_action(narration,kind)
    queries=query_list(narration,sp,names,years)
    candidates={}
    source_leads=[]
    # Wikipedia is used only to identify source leads, not as an asset licence or fact approval.
    for q in queries[:3]:
        try:
            data=api({"action":"query","format":"json","list":"search","srsearch":q,"srlimit":4,"utf8":1},"en.wikipedia.org")
            for hit in data.get("query",{}).get("search",[]):
                title=hit.get("title","")
                source_leads.append({"source_type":"encyclopedia_research_lead","title":title,
                  "url":"https://en.wikipedia.org/wiki/"+title.replace(" ","_"),
                  "snippet":clean(hit.get("snippet","")),"query":q,
                  "verification_status":"unverified_lead_only"})
        except Exception as e: print(f"[WARN] Wikipedia lead scene {i}: {e}")
        time.sleep(.08)
    # Search Commons for photographs. Candidate scoring explicitly weights subject names and dates.
    for q in queries:
        try:
            data=api({"action":"query","format":"json","generator":"search","gsrsearch":q,
              "gsrnamespace":6,"gsrlimit":20,"prop":"imageinfo","iiprop":"url|mime|size|extmetadata","iiurlwidth":1800})
            pages=(data.get("query") or {}).get("pages",{}).values()
        except Exception as e:
            print(f"[WARN] Commons search scene {i}: {e}"); continue
        for page in pages:
            title=page.get("title","")
            if not title or title in globally_used: continue
            if any(x in title.lower() for x in ("logo","poster","screenshot","collage","banner","cover","graphic","infographic","icon","emblem","wallpaper")): continue
            info=(page.get("imageinfo") or [{}])[0]; meta=info.get("extmetadata") or {}
            mime=info.get("mime","")
            if not mime.startswith("image/") or mime=="image/svg+xml": continue
            if int(info.get("width",0) or 0)<500 or int(info.get("height",0) or 0)<350: continue
            ok,lic,licurl,terms=license_info(meta)
            if not ok: continue
            desc=ext(meta,"ImageDescription")+" "+ext(meta,"ObjectName")
            score,entity_hits,year_hits=relevance(narration,names,years,title,desc,event)
            if not entity_hits and names: continue
            prev=candidates.get(title)
            if prev is None or score>prev["score"]:
                candidates[title]={"page":page,"info":info,"meta":meta,"score":score,
                  "entity_hits":entity_hits,"year_hits":year_hits,"query":q,"license":lic,"license_url":licurl,"terms":terms}
        time.sleep(.1)
    ranked=sorted(candidates.values(),key=lambda x:x["score"],reverse=True)
    selected=[]
    for candidate in [x for x in ranked if x["score"]>=0.48][:4]:
        page,info,meta=candidate["page"],candidate["info"],candidate["meta"]
        image_url=info.get("thumburl") or info.get("url")
        extn=".jpg" if "jpeg" in info.get("mime","") else ".png" if "png" in info.get("mime","") else ".webp"
        filename=f"research_scene_{i:03d}_{len(selected)+1:02d}{extn}"
        target=ASSETS/filename
        try:
            req=Request(image_url,headers={"User-Agent":"ALFANBA-SourceAwareResearch/1.0"})
            with urlopen(req,timeout=45) as r: blob=r.read()
            if len(blob)<4000: raise ValueError("download too small")
            target.write_bytes(blob); globally_used.add(page["title"])
            item={"scene":i,"role":"photo_candidate","status":"downloaded_candidate_requires_human_identity_review",
              "confidence":candidate["score"],"matched_entity_terms":candidate["entity_hits"],
              "matched_years":candidate["year_hits"],"search_query":candidate["query"],"file":filename,
              "title":page["title"],"source_page":"https://commons.wikimedia.org/wiki/"+page["title"].replace(" ","_"),
              "direct_file_url":info.get("url"),"author":ext(meta,"Artist"),"credit":ext(meta,"Credit"),
              "license":candidate["license"],"license_url":candidate["license_url"],
              "license_terms":candidate["terms"],"description":ext(meta,"ImageDescription"),
              "mime":info.get("mime"),"source_host":"Wikimedia Commons","verified_identity":False}
            manifest.append(item); selected.append(item)
        except Exception as e: print(f"[WARN] Download scene {i} {page.get('title')}: {e}")
    footage_queries=[]
    if need_footage:
        footage_queries=[x+" game footage" for x in queries[:3]]
        footage_queries += [x+" NBA highlights archive" for x in queries[:2]]
    report={
      "scene":i,"scene_type":kind,"narration":narration,"entities_extracted":names,
      "entity_extraction_status":"heuristic_candidates_require_human_confirmation",
      "event_or_visual_label":event,"dates_extracted":years,
      "date_status":"explicit_in_narration" if years else "not_stated_in_narration",
      "required_assets":{"minimum_unique_photos":1,"historical_game_footage":need_footage,
        "footage_queries":footage_queries,"footage_status":"not_acquired_requires_rights_cleared_source" if need_footage else "not_required_by_scene_classifier"},
      "photo_queries":queries,"photo_candidates":selected,
      "research_leads":source_leads[:8],
      "status":"photo_candidates_found" if selected else "missing_photo_asset",
      "human_review_required":True,
      "review_checklist":["Confirm the pictured person is the named player.","Confirm the image depicts the stated event/season/date if claimed.",
        "Open the source page and verify author, exact licence and attribution requirements.",
        "Do not use footage unless rights/permission and usage scope are confirmed."]
    }
    reports.append(report)
    print(f"[{'CANDIDATE' if selected else 'MISSING'}] scene {i}: {len(selected)} photo(s), footage_required={need_footage}")
(OUT/"visual-credits.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
(OUT/"visual-research-report.json").write_text(json.dumps({
 "researcher":"alfanba-source-aware-asset-researcher-v1",
 "generated_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "scope":"Candidate discovery and provenance capture only; not legal clearance or historical identity verification.",
 "scenes":reports},ensure_ascii=False,indent=2),encoding="utf-8")
with (OUT/"visual-asset-manifest.csv").open("w",newline="",encoding="utf-8") as stream:
    fields=["scene","role","status","file","title","confidence","matched_entity_terms","matched_years","source_page","direct_file_url","author","credit","license","license_url","license_terms","description","verified_identity"]
    writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader()
    for item in manifest: writer.writerow({k:item.get(k,"") for k in fields})
print("Wrote human-review CSV manifest.")
