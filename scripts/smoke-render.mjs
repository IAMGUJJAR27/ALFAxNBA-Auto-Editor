import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { mkdir, rm } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const outputDir = path.join(root, "output");
const webmPath = path.join(outputDir, "smoke.webm");
const mp4Path = path.join(outputDir, "alfaxnba-smoke.mp4");
const scenePath = path.join(root, "render", "smoke.html");

function run(command, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, { stdio: "inherit" });
    child.on("error", reject);
    child.on("close", code => code === 0 ? resolve() : reject(new Error(`${command} exited with code ${code}`)));
  });
}

await mkdir(outputDir, { recursive: true });
await rm(webmPath, { force: true });
await rm(mp4Path, { force: true });

const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({
    viewport: { width: 1080, height: 1920 },
    recordVideo: { dir: outputDir, size: { width: 1080, height: 1920 } }
  });
  const page = await context.newPage();
  await page.goto(new URL(`file://${scenePath}`).href);
  await page.waitForTimeout(3200);
  const video = page.video();
  await context.close();
  const recordedPath = await video.path();
  const { copyFile } = await import("node:fs/promises");
  await copyFile(recordedPath, webmPath);
} finally {
  await browser.close();
}

await run("ffmpeg", [
  "-y", "-i", webmPath,
  "-vf", "scale=1080:1920:flags=lanczos,format=yuv420p",
  "-r", "30", "-t", "3",
  "-an", "-c:v", "libx264", "-preset", "ultrafast", "-movflags", "+faststart",
  mp4Path
]);
await run("ffprobe", [
  "-v", "error", "-show_entries", "format=duration:stream=codec_name,width,height,r_frame_rate",
  "-of", "default=noprint_wrappers=1", mp4Path
]);
console.log(`Smoke render created: ${mp4Path}`);
