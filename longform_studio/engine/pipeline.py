from __future__ import annotations
import argparse
import csv
import gzip
import json
import re
from pathlib import Path

from skills.scriptwriter import DocumentaryScriptwriter
from skills.visual_researcher import NBAVisualResearcher
from skills.quality_inspector import DocumentaryQualityInspector
from engine.renderer import LongFormRenderer

ROOT=Path(__file__).resolve().parents[1]
HISTORICAL={"game_footage","event_photo","archival_document","player_historical_photo"}
FACT_ONLY={"factual_source","discovery_source","reference_only"}
CLEARED=NBAVisualResearcher.CLEARED


def load_json_file(path):
    path=Path(path)
    if path.suffix==".gz":
        with gzip.open(path,"rt",encoding="utf-8") as handle:
            return json.load(handle)
    return json.loads(path.read_text(encoding="utf-8"))


def resolve(base,value):
    if not value:
        return None
    path=Path(value)
    return path.resolve() if path.is_absolute() else (base/path).resolve()


def read_csv(path):
    with Path(path).open(newline="",encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def normalise_asset_ids(values):
    """Flatten comma-separated IDs retained by the supplied 118-shot plan."""
    result=[]
    for value in values or []:
        for item in re.split(r"[,;]",str(value)):
            item=item.strip()
            if item and item not in result:
                result.append(item)
    return result


def project_gate(project_path):
    path=Path(project_path)
    if not path.is_absolute():
        path=(ROOT/path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Project config not found: {path}")
    config=json.loads(path.read_text(encoding="utf-8"))
    base=path.parent
    issues=[]
    resolution=config.get("resolution",[1920,1080])
    if resolution!=[1920,1080]:
        issues.append("Long-form output must be 1920x1080 (16:9).")
    if int(config.get("fps",0))!=30:
        issues.append("Long-form output must be 30 fps.")
    if config.get("format")!="long_form_documentary":
        issues.append("Project format must be long_form_documentary.")
    script_path=resolve(base,config.get("script",""))
    if not script_path or not script_path.is_file():
        issues.append("Narration script file is missing.")
        script_text=""
    else:
        script_lines=[]
        for line in script_path.read_text(encoding="utf-8").splitlines():
            stripped=line.strip()
            # Markdown headings and production metadata are not spoken narration.
            if not stripped or stripped.startswith("#") or stripped.startswith("**Format:**"):
                continue
            script_lines.append(line)
        script_text="\n".join(script_lines)
    script=DocumentaryScriptwriter().validate(
        script_text,
        int(config.get("script_word_min",1800)),
        int(config.get("script_word_max",2200)),
        config.get("source_ids"))
    issues.extend(script["issues"])

    manifest_path=resolve(base,config.get("asset_manifest",""))
    if not manifest_path or not manifest_path.is_file():
        issues.append("Asset manifest CSV is missing.")
        records=[]
    else:
        records=read_csv(manifest_path)
    by_id={row.get("asset_id",""):row for row in records if row.get("asset_id")}
    scene_path=resolve(base,config.get("scene_media_file",""))
    if not scene_path or not scene_path.is_file():
        issues.append("Scene media manifest is missing.")
        scenes=[]
    else:
        scenes=load_json_file(scene_path).get("scenes",[])
    if not scenes:
        issues.append("Scene media manifest contains no scenes.")

    used_asset_ids=set()
    for index,scene in enumerate(scenes,1):
        scene_id=scene.get("shot_id",f"scene {index}")
        media_path=resolve(base,scene.get("path",""))
        if not media_path or not media_path.is_file():
            issues.append(f"{scene_id}: scene background/media file is not staged.")
        for key in ("secondary_path","foreground_path","graphic_path"):
            layer=scene.get(key)
            if layer and not resolve(base,layer).is_file():
                issues.append(f"{scene_id}: {key} file is missing.")
        for card_index,card in enumerate(scene.get("photo_cards",[]),1):
            card_path=resolve(base,card.get("path",""))
            if not card_path or not card_path.is_file():
                issues.append(f"{scene_id}: photo card {card_index} file is missing.")
            if not card.get("source_line"):
                issues.append(f"{scene_id}: photo card {card_index} has no visible provenance line.")
            if not card.get("source_asset_id"):
                issues.append(f"{scene_id}: photo card {card_index} is not linked to an asset manifest record.")
            elif card.get("source_asset_id") not in normalise_asset_ids(scene.get("source_asset_ids",[])):
                issues.append(f"{scene_id}: photo card {card_index} source asset is not listed in the scene source_asset_ids.")
        if scene.get("requires_archival_asset") and not scene.get("source_asset_ids"):
            issues.append(f"{scene_id}: an archival visual is required but no source asset is assigned.")
        scene_asset_ids=normalise_asset_ids(scene.get("source_asset_ids",[]))
        for asset_id in scene_asset_ids:
            used_asset_ids.add(asset_id)
            record=by_id.get(asset_id)
            if not record:
                issues.append(f"{scene_id}: referenced asset {asset_id} is absent from asset_manifest.csv.")
                continue
            asset_type=record.get("asset_type","").strip()
            status=record.get("status","").strip()
            if asset_type in HISTORICAL:
                if status not in CLEARED:
                    issues.append(f"{scene_id}: {asset_id} is historical media without documented rights clearance ({status or 'missing'}).")
                asset_file=resolve(base,record.get("local_path",""))
                if not asset_file or not asset_file.is_file():
                    issues.append(f"{scene_id}: {asset_id} licensed media file is not staged.")
            elif asset_type in FACT_ONLY and status not in {"FACTUAL_SOURCE_ONLY","REFERENCE_ONLY"}:
                issues.append(f"{scene_id}: {asset_id} fact-source status is inconsistent.")
    for asset_id in config.get("source_ids",[]):
        if asset_id not in by_id:
            # Source IDs may live in the separate source register, not the media manifest.
            source_register=resolve(base,config.get("source_register",""))
            register_ids=set()
            if source_register and source_register.is_file():
                register_ids={row.get("source_id","") for row in read_csv(source_register)}
            if asset_id not in register_ids:
                issues.append(f"Source register does not contain required source ID {asset_id}.")

    source_register=resolve(base,config.get("source_register",""))
    if not source_register or not source_register.is_file():
        issues.append("Source register is missing.")

    for label,section,key in (
        ("Final production voiceover","voiceover","file"),
        ("Licensed/original music bed","music","file"),
        ("Final synchronised subtitles","subtitles","file"),
    ):
        value=config.get(section,{}).get(key,"")
        file_path=resolve(base,value)
        if not file_path or not file_path.is_file():
            issues.append(f"{label} file is not supplied or not staged.")
    sfx=config.get("sfx",{}).get("files",[])
    if not sfx:
        issues.append("Scene-specific sound effects are not supplied.")
    for i,cue in enumerate(sfx,1):
        file_path=resolve(base,cue.get("file",""))
        if not file_path or not file_path.is_file():
            issues.append(f"SFX cue {i} file is missing.")

    return {
        "valid":not issues,
        "project":config,
        "project_dir":str(base),
        "word_count":script["word_count"],
        "scene_count":len(scenes),
        "manifest_assets":len(records),
        "referenced_assets":sorted(used_asset_ids),
        "issues":issues,
    }


def render_production(gate,output_override=None):
    config=gate["project"]
    base=Path(gate["project_dir"])
    scene_doc=load_json_file(resolve(base,config["scene_media_file"]))
    scenes=[]
    for raw in scene_doc["scenes"]:
        scene=dict(raw)
        for key in ("path","secondary_path","foreground_path","graphic_path"):
            if scene.get(key):
                scene[key]=str(resolve(base,scene[key]))
        for card in scene.get("photo_cards",[]):
            if card.get("path"):
                card["path"]=str(resolve(base,card["path"]))
        scenes.append(scene)
    voice=resolve(base,config["voiceover"]["file"])
    music=resolve(base,config["music"]["file"])
    subtitles=resolve(base,config["subtitles"]["file"])
    sfx=[{"path":str(resolve(base,item["file"])),"start":float(item.get("start",0)),
          "gain":float(item.get("gain",0.45))} for item in config["sfx"]["files"]]
    output=Path(output_override) if output_override else resolve(base,config.get("output_file","final/ALFANBA_documentary.mp4"))
    result=LongFormRenderer(tuple(config.get("resolution",[1920,1080])),int(config.get("fps",30))).render(
        scenes,voice,output,music=music,sfx=sfx,subtitles=subtitles,temp_dir=output.parent/"render_temp")
    inspector=DocumentaryQualityInspector()
    qc=inspector.inspect_video(output,expected=(1920,1080),
        min_duration=float(config.get("duration_min",720)),max_duration=float(config.get("duration_max",900)))
    black=inspector.detect_black_frames(output)
    audio=inspector.inspect_audio(output)
    failures=list(qc["issues"])
    if black:
        failures.append(f"Black-frame detector reported {len(black)} event(s).")
    if audio["returncode"]!=0:
        failures.append("Audio signal analysis failed.")
    report={
        "test_only":False,"output":str(output),"render":result,
        "technical_qc":qc,"black_frame_events":black,"audio_qc":audio,
        "human_review_required":True,"human_review_status":"NOT_PERFORMED",
        "result":"TECHNICAL_PASS_HUMAN_REVIEW_REQUIRED" if not failures else "FAIL",
        "issues":failures,
    }
    report_dir=ROOT/"reports"
    report_dir.mkdir(parents=True,exist_ok=True)
    (report_dir/"final_render_qc.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    if failures:
        raise RuntimeError("Rendered file failed technical QC: "+"; ".join(failures))
    return report


def main():
    parser=argparse.ArgumentParser(description="ALFANBA 16:9 long-form documentary pipeline")
    parser.add_argument("--project",default="production/project.json")
    parser.add_argument("--output")
    parser.add_argument("--check-only",action="store_true")
    args=parser.parse_args()
    gate=project_gate(args.project)
    report_dir=ROOT/"reports"
    report_dir.mkdir(parents=True,exist_ok=True)
    (report_dir/"render_gate.json").write_text(json.dumps(gate,indent=2),encoding="utf-8")
    if not gate["valid"]:
        print("RENDER BLOCKED: production prerequisites are incomplete.")
        for issue in gate["issues"]:
            print(" - "+issue)
        print("Report: reports/render_gate.json")
        return 2
    if args.check_only:
        print("Production render gate passed. Run again without --check-only to render.")
        return 0
    try:
        result=render_production(gate,args.output)
        print(json.dumps(result,indent=2))
        return 0
    except Exception as error:
        print(f"PRODUCTION RENDER FAILED: {error}")
        return 5


if __name__=="__main__":
    raise SystemExit(main())
