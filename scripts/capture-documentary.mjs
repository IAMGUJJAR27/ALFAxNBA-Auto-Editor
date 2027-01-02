import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { readFile, mkdir, copyFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const out = path.resolve(process.env.ALFAXNBA_OUTPUT_DIR || path.join(root, "output"));
await mkdir(out, { recursive: true });
const cfg = JSON.parse(await readFile(path.join(out, "render-config.json"), "utf8"));
const durationMs = cfg.durations.reduce((a,b)=>a+b,0);
const scene = path.join(root, "render", "documentary.html");
const webm = path.join(out, "documentary-capture.webm");
const mp4 = path.join(out, "alfaxnba-documentary.mp4");
const srt = path.join(out, "captions.srt");
const narration = path.join(out, "narration.wav");
const soundEffects = path.join(out, "sound-effects.wav");

function run(command,args){
  return new Promise((resolve,reject)=>{
    const p=spawn(command,args,{stdio:"inherit"});
    p.on("error",reject);
    p.on("close",code=>code===0?resolve():reject(new Error(command+" exited "+code)));
  });
}

const browser=await chromium.launch({headless:true,args:["--disable-dev-shm-usage","--allow-file-access-from-files"]});
try{
  const context=await browser.newContext({
    viewport:{width:1080,height:1920},
    deviceScaleFactor:1,
    recordVideo:{dir:out,size:{width:1080,height:1920}}
  });
  const page=await context.newPage();
  await page.addInitScript(config=>{window.ALFAXNBA_CONFIG=config},cfg);
  await page.goto(pathToFileURL(scene).href,{waitUntil:"load"});
  await page.waitForFunction(()=>typeof window.showAt==="function" && Number.isFinite(window.DURATION_MS));
  let elapsed=0;
  for(let i=0;i<cfg.durations.length;i++){
    await page.evaluate(ms=>window.showAt(ms),elapsed);
    if(cfg.segments?.[i]?.imageUri){
      await page.waitForFunction(()=>{
        const img=document.getElementById("photo");
        return Boolean(img && img.complete && img.naturalWidth>0);
      },null,{timeout:10000});
    }
    await page.waitForTimeout(cfg.durations[i]);
    elapsed+=cfg.durations[i];
  }
  const video=page.video();
  await context.close();
  await copyFile(await video.path(),webm);
}finally{
  await browser.close();
}

const srtInfo=await stat(srt);
if(srtInfo.size===0) throw new Error("Captions file is empty.");
// SRT auto-conversion defaults to ASS PlayRes 384x288, scaling captions up on vertical video.
const assPath=path.join(out,"captions.ass");
await run("python",["scripts/srt-to-ass.py",srt,assPath,"--width","1080","--height","1920","--font-size","36","--margin-v","125"]);
const escapedAss=assPath.replaceAll(":","\\:");
const vf="scale=1080:1920:flags=lanczos,ass='"+escapedAss+"',format=yuv420p";
const args=["-y","-i",webm,"-i",narration,"-i",soundEffects];
if(cfg.musicBed){
  args.push("-stream_loop","-1","-i",cfg.musicBed);
  args.push("-filter_complex","[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2:attack=15:release=250,volume=1.0[voice];[2:a]volume=0.28[sfx];[3:a]volume=0.22[rawmusic];[rawmusic][voice]sidechaincompress=threshold=0.025:ratio=8:attack=25:release=500:makeup=1[ducked];[voice][sfx][ducked]amix=inputs=3:duration=first:dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.95[aout]");
}else{
  args.push("-filter_complex","[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2:attack=15:release=250,volume=1.0[voice];[2:a]volume=0.28[sfx];[voice][sfx]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.95[aout]");
}
args.push("-map","0:v:0","-map","[aout]");
args.push("-t",(durationMs/1000).toFixed(3),"-vf",vf,"-r","30","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",mp4);
await run("ffmpeg",args);
await run("ffprobe",["-v","error","-show_entries","format=duration:stream=codec_name,width,height,r_frame_rate","-of","default=noprint_wrappers=1",mp4]);
console.log("Final MP4:",mp4);
