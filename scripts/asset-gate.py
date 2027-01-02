#!/usr/bin/env python3
"""Hard pre-render gate: every narration scene must have a unique, downloaded, licensed and story-matched real image."""
from pathlib import Path
import json, os, re, sys

ROOT=Path(__file__).resolve().parents[1]
INCOMING=Path(os.environ.get("ALFAXNBA_INCOMING_DIR", ROOT/"incoming")).resolve()
OUT=Path(os.environ.get("ALFAXNBA_OUTPUT_DIR", ROOT/"output")).resolve()
SCRIPT=INCOMING/"script.txt"; PLAN=INCOMING/"editing-plan.json"
MANIFEST=OUT/"visual-credits.json"; RESEARCH=OUT/"visual-research-report.json"; GATE=OUT/"asset-gate-report.json"
OUT.mkdir(parents=True,exist_ok=True)

def split_scenes(raw):
    result=[]
    for p in [x.strip() for x in re.split(r"\n\s*\n",raw) if x.strip()]:
        sentences=[x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"'])",p) if x.strip()] or [p]
        group=[]; words=0
        for s in sentences:
            n=len(s.split())
            if group and (len(group)>=2 or words+n>34):
                result.append(" ".join(group)); group=[]; words=0
            group.append(s); words+=n
        if group: result.append(" ".join(group))
    return result

def norm(s): return " ".join(re.findall(r"[a-z0-9]+",str(s).lower()))
errors=[]; checked=[]
if not SCRIPT.is_file() or not PLAN.is_file() or not MANIFEST.is_file() or not RESEARCH.is_file():
    errors.append("Missing script, editing plan, or visual-credits manifest. Visual research did not complete.")
    scenes=[]
else:
    scenes=split_scenes(SCRIPT.read_text(encoding="utf-8"))
    plan=json.loads(PLAN.read_text(encoding="utf-8"))
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    research=json.loads(RESEARCH.read_text(encoding="utf-8"))
    research_by_scene={int(x.get("scene",0)):x for x in research.get("scenes",[])}
    planned=plan.get("scenes",[])
    if len(planned)!=len(scenes):
        errors.append(f"Scene-plan mismatch: narration has {len(scenes)} beats; plan has {len(planned)}.")
    by_scene={}
    for item in manifest: by_scene.setdefault(int(item.get("scene",0)),[]).append(item)
    used=set()
    for i,narration in enumerate(scenes,1):
        candidates=by_scene.get(i,[]); valid=[]
        for item in candidates:
            path=INCOMING/"assets"/str(item.get("file",""))
            license_name=norm(item.get("license",""))
            source=str(item.get("source_page",""))
            confidence=float(item.get("confidence",0) or 0)
            if not path.is_file() or path.stat().st_size<4000: continue
            if not source.startswith("https://commons.wikimedia.org/wiki/File:"): continue
            if not any(x in license_name for x in ("public domain","cc0","cc by","gfdl")): continue
            if confidence<0.42 or item.get("file") in used: continue
            valid.append(item)
        scene_plan=planned[i-1] if i<=len(planned) else {}
        detail=str(scene_plan.get("detail",""))
        names=[x.strip() for x in detail.split("/") if x.strip() and x.strip()!="DOCUMENTARY SEQUENCE"]
        identity=[]
        if names:
            matched=[]
            for item in valid:
                metadata=norm(item.get("title","")+" "+item.get("description","")).split()
                people=[name for name in names if all(t in metadata for t in norm(name).split())]
                if people: matched.append((item,people))
            valid=[x[0] for x in matched]
            identity=[x[1] for x in matched]
        research_scene=research_by_scene.get(i,{})
        footage=research_scene.get("required_assets",{})
        scene_errors=[]
        if not valid:
            scene_errors.append("No unique downloaded licensed image matched this scene and its named subject.")
        if footage.get("historical_game_footage") and footage.get("footage_status")!="rights_cleared_downloaded":
            scene_errors.append("Historical game footage is required but no rights-cleared local footage has been acquired.")
        if scene_errors:
            errors.append({"scene":i,"reason":scene_errors,"narration":narration[:180],"required_names":names,
                           "photo_candidates_found":len(candidates),"footage_required":bool(footage.get("historical_game_footage")),
                           "footage_status":footage.get("footage_status","not_recorded"),
                           "footage_queries":footage.get("footage_queries",[])})
            checked.append({"scene":i,"status":"BLOCKED","assets_accepted":0,"required_names":names,
                            "photo_candidates_found":len(candidates),"footage_required":bool(footage.get("historical_game_footage"))})
            continue
        chosen=valid[0]; used.add(chosen.get("file"))
        checked.append({"scene":i,"status":"PASS","assets_accepted":1,"file":chosen.get("file"),"title":chosen.get("title"),"matched_names":identity[0] if identity else []})
result={"passed":not errors,"policy":"one unique real licensed Commons image per narration beat; named subjects must appear in asset title/description; historical action footage is mandatory when flagged; no placeholder or graphic-only fallback","scene_count":len(scenes),"passed_scenes":sum(x["status"]=="PASS" for x in checked),"blocked_scenes":[x for x in checked if x["status"]!="PASS"],"checks":checked,"errors":errors,"identity_limit":"Metadata matching is automated screening, not definitive visual identity verification. Human review remains mandatory."}
GATE.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(result,ensure_ascii=False,indent=2))
if errors:
    print("\nASSET GATE FAILED — rendering is blocked. Resolve the listed scenes and rerun.")
    sys.exit(1)
print("\nASSET GATE PASSED — every scene has at least one unique qualifying real image.")
