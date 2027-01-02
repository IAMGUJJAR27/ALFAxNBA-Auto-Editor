#!/usr/bin/env python3
"""Build two distinct end-to-end sample MP4s to test script-led visuals and timing."""
from pathlib import Path
import json, math, os, shutil, struct, subprocess, tempfile, wave

ROOT=Path(__file__).resolve().parents[1]
SAMPLES=[
("jordan-kobe", """What happened when Michael Jordan and Kobe Bryant went head-to-head? Their connection started long before their famous matchups.

In 1998, Kobe watched Jordan closely and studied the footwork that made him almost impossible to guard. The two shared a competitive bond.

Kobe later scored 81 points in one game, then scored 62 points in another. Jordan's influence was visible in the details.

On the court, both players used the fadeaway jumper, footwork and mid-range game to create space. Their styles looked connected, but their personalities were different.

Imagine facing the player whose moves helped shape your own game. That is what made this matchup special.

Their story was more than a comparison. It was a connection across generations."""),
("bad-boys-pistons", """Why did Michael Jordan struggle so much against the Detroit Pistons? This was not an ordinary rivalry.

In 1988, Detroit's defense became a major obstacle for Chicago. The Pistons built a physical team identity around pressure and discipline.

Isiah Thomas and the Detroit defense challenged Jordan's path to the championship. Every possession became a test.

The Pistons used aggressive help defense, traps and physical contact to disrupt Chicago's attack. Jordan had to change how he prepared.

For years, Chicago could not get past Detroit in the Eastern Conference playoffs. The frustration became part of the story.

Then the breakthrough arrived. Jordan and the Bulls finally moved beyond the obstacle and changed the balance of power.""")
]

def run(cmd,env=None):
    result=subprocess.run(cmd,cwd=ROOT,env=env,text=True,capture_output=True)
    if result.returncode:
        raise RuntimeError("Command failed: "+" ".join(map(str,cmd))+"\n"+result.stdout[-2000:]+"\n"+result.stderr[-4000:])
    if result.stdout: print(result.stdout[-1800:])
    if result.stderr: print(result.stderr[-800:])

def srt_time(sec):
    ms=round(sec*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def add_phrase_captions(target,start,duration,text):
    words=text.split()
    groups=[]; current=[]
    for word in words:
        candidate=current+[word]
        if current and (len(candidate)>5 or len(" ".join(candidate))>34):
            groups.append(current); current=[word]
        else:
            current=candidate
    if current: groups.append(current)
    weights=[max(1,sum(len(w)+0.5 for w in group)) for group in groups]
    total=sum(weights); cursor=start
    for i,(group,weight) in enumerate(zip(groups,weights)):
        end=start+duration if i==len(groups)-1 else cursor+duration*weight/total
        target.append((cursor,end," ".join(group)))
        cursor=end

def make_sfx(path,frames,rate,cues):
    data=[]
    for i in range(frames):
        value=0.0
        for start in cues:
            t=(i-start)/rate
            if 0<=t<0.22:
                value+=0.20*math.sin(2*math.pi*(115-240*t)*t)*math.exp(-t*18)
        data.append(max(-32767,min(32767,int(value*32767))))
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack("<"+"h"*len(data),*data))

def make_art(path,label,seed,foreground=False):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import random
    rng=random.Random(seed)
    if foreground:
        im=Image.new("RGBA",(650,1050),(0,0,0,0)); d=ImageDraw.Draw(im)
        # Test-only abstract player silhouette; not a real athlete or archival claim.
        d.ellipse((215,55,430,270),fill=(222,190,147,255))
        d.polygon([(205,245),(445,245),(560,1030),(90,1030)],fill=(32+rng.randrange(30),42,52,245))
        d.line((210,330,60,700),fill=(222,190,147,255),width=58)
        d.line((435,330,600,680),fill=(222,190,147,255),width=58)
        im.save(path); return
    im=Image.new("RGB",(720,1280),(22,22,21)); d=ImageDraw.Draw(im)
    for y in range(1280):
        shade=int(16+20*y/1280+rng.randrange(0,8))
        d.line((0,y,720,y),fill=(shade+8,shade+3,shade))
    # Distinct visual motifs, selected from the scene type.
    if "timeline" in label.lower():
        d.line((70,650,650,650),fill=(198,142,83),width=8)
        for x in (120,350,590): d.ellipse((x-18,632,x+18,668),fill=(230,183,121))
    elif "stats" in label.lower():
        d.rectangle((65,430,655,920),outline=(202,157,98),width=5)
        for x,h in zip((130,280,430,570),(190,330,250,410)):
            d.rectangle((x,850-h,x+48,850),fill=(185,128,73))
    elif "diagram" in label.lower() or "evidence" in label.lower():
        pts=[(150,500),(520,400),(330,850)]
        d.line([pts[0],pts[1],pts[2],pts[0]],fill=(177,54,43),width=8)
        for x,y in pts:d.rectangle((x-70,y-80,x+70,y+80),outline=(223,195,156),width=6)
    elif "game" in label.lower():
        d.rectangle((65,330,655,950),outline=(194,147,88),width=7)
        d.line((360,330,360,950),fill=(194,147,88),width=5)
        d.ellipse((270,540,450,720),outline=(194,147,88),width=5)
    else:
        for _ in range(26):
            x=rng.randrange(0,720);y=rng.randrange(0,1280)
            d.line((x,y,x+rng.randrange(-100,100),y+rng.randrange(20,180)),fill=(70,61,50),width=2)
    try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",38)
    except Exception: font=ImageFont.load_default()
    d.text((54,100),label[:32].upper(),font=font,fill=(235,205,165))
    d.text((54,1160),"SAMPLE TEST ART / NOT ARCHIVAL",fill=(164,143,116))
    im.save(path,quality=88)

def build(slug,script,index):
    (ROOT/"output").mkdir(exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix="alfaxnba-"+slug+"-",dir=ROOT/"output"))
    incoming=temp/"incoming"; assets=incoming/"assets"; project=temp/"project"; out=temp/"output"
    incoming.mkdir();assets.mkdir();project.mkdir();out.mkdir()
    (incoming/"script.txt").write_text(script,encoding="utf-8")
    env=os.environ.copy()
    env["ALFAXNBA_INCOMING_DIR"]=str(incoming);env["ALFAXNBA_PROJECT_DIR"]=str(project);env["ALFAXNBA_OUTPUT_DIR"]=str(out)
    run(["python","scripts/editorial-director.py"],env)
    # Deterministic renderer fixtures: synthetic and labelled NOT ARCHIVAL.
    # This regression test validates editing/rendering, not internet access or
    # historical identity. Production uses source-aware research plus hard gates.
    plan=json.loads((incoming/"editing-plan.json").read_text(encoding="utf-8"))
    for fixture_index,scene_plan in enumerate(plan.get("scenes",[]),1):
        fixture=assets/f"auto_visual_scene_{fixture_index:02d}_bg.jpg"
        make_art(fixture,f"TEST {scene_plan.get('type','scene')} {scene_plan.get('visual','')}",index*100+fixture_index)
    run(["python","scripts/load-incoming.py"],env)
    story=json.loads((project/"story.json").read_text(encoding="utf-8"))
    segments=story["segments"]
    kinds=[s["type"] for s in segments]
    if len(segments)<5 or len(set(kinds))<4:
        raise AssertionError(f"{slug}: insufficient distinct scene direction: {kinds}")
    if len({s["visual_prompt"] for s in segments})!=len(segments):
        raise AssertionError(f"{slug}: repeated visual prompts")
    (project/"assets").mkdir(parents=True,exist_ok=True)
    rate=22050; audio_parts=[]; durations=[]; cues=[]; captions=[]; cursor=0.0; sample_assets=set(); fixture_scene_assets=0
    for j,scene in enumerate(segments,1):
        fallback_bg=project/"assets"/f"{slug}-scene-{j:02d}-background.jpg"
        bg=(ROOT/scene["image"]).resolve() if scene.get("image") else fallback_bg
        fg=(ROOT/scene["foreground_image"]).resolve() if scene.get("foreground_image") else None
        if not bg.is_file(): bg=None
        if bg and bg in sample_assets or (fg and fg in sample_assets): raise AssertionError("Repeated sample asset")
        if bg:
            sample_assets.add(bg)
            fixture_scene_assets += 1
        if fg and fg.is_file(): sample_assets.add(fg)
        else: fg=None
        scene["imageUri"]=bg.as_uri() if bg else "";scene["foregroundUri"]=fg.as_uri() if fg else "";scene["secondaryUri"]=""
        wav=out/f"voice-{j:02d}.wav"
        run(["espeak-ng","-v","en-us","-s","158","-w",str(wav),scene["text"]],env)
        with wave.open(str(wav),"rb") as w:
            frames=w.readframes(w.getnframes()); count=w.getnframes(); sr=w.getframerate()
        if sr!=rate: raise AssertionError(f"Unexpected eSpeak sample rate {sr}")
        audio_parts.append(frames); spoken=count/rate; pause=0.36
        durations.append(int((spoken+pause)*1000));add_phrase_captions(captions,cursor,spoken,scene["text"])
        cues.append(int(cursor*rate));cursor+=spoken+pause
    if fixture_scene_assets != len(segments):
        raise AssertionError(f"{slug}: expected one synthetic test fixture per scene; found {fixture_scene_assets}/{len(segments)}.")
    narration=out/"narration.wav"
    with wave.open(str(narration),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate)
        silence=b"\x00\x00"*int(rate*.36)
        for part in audio_parts:w.writeframes(part);w.writeframes(silence)
    with (out/"captions.srt").open("w",encoding="utf-8") as f:
        for i,(start,end,text) in enumerate(captions,1):
            f.write(f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{text}\n\n")
    total_frames=sum(len(x)//2 for x in audio_parts)+len(segments)*int(rate*.36)
    make_sfx(out/"sound-effects.wav",total_frames,rate,cues)
    cfg={"title":slug,"eyebrow":"ALFAXNBA / SAMPLE REGRESSION","segments":segments,"durations":durations,
         "heroImage":"","musicBed":"","format":{"width":1080,"height":1920,"fps":30}}
    (out/"render-config.json").write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding="utf-8")
    if not (out/"visual-credits.json").is_file(): (out/"visual-credits.json").write_text("[]",encoding="utf-8")
    if not (out/"visual-research-report.json").is_file(): (out/"visual-research-report.json").write_text(json.dumps({"sample":"visual search returned no candidates; synthetic fixtures used"}),encoding="utf-8")
    (out/"story-research-report.json").write_text(json.dumps({"sample":"two-script regression test; not factual research"}),encoding="utf-8")
    run(["node","scripts/capture-documentary.mjs"],env)
    run(["python","scripts/quality-check.py","--pass","1"],env)
    run(["python","scripts/quality-check.py","--pass","2"],env)
    sample=ROOT/"output"/"sample-regression";sample.mkdir(parents=True,exist_ok=True)
    shutil.copy2(out/"alfaxnba-documentary.mp4",sample/f"{slug}-sample.mp4")
    shutil.copy2(out/"contact-sheet.jpg",sample/f"{slug}-contact-sheet.jpg")
    shutil.copy2(out/"quality-report.json",sample/f"{slug}-quality-report.json")
    shutil.copy2(out/"visual-credits.json",sample/f"{slug}-visual-credits.json")
    shutil.copy2(out/"visual-research-report.json",sample/f"{slug}-visual-research-report.json")
    print(f"[PASS] {slug}: {len(segments)} scenes, {len(set(kinds))} layout types, {fixture_scene_assets} deterministic synthetic fixtures (NOT ARCHIVAL), {len(sample_assets)} unique test assets, two QA passes.")

for i,(slug,script) in enumerate(SAMPLES,1): build(slug,script,i)
print("BOTH SCRIPT-SPECIFIC SAMPLE VIDEOS PASSED.")
