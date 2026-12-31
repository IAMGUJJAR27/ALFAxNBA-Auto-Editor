import { chromium } from "playwright";
import { pathToFileURL, fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const html = path.join(root, "render", "documentary.html");
const kinds = ["hero","portrait","evidence","document","map","timeline","diagram","stats","quote","game","context","close"];
const motions = ["slow_push","pan_left","pan_right","drift","zoom_out","tilt","parallax","reveal","hold"];\nconst segments = kinds.map((type, index) => ({\n  motion: motions[index % motions.length],
  type,
  kicker: "AUTOMATED TEMPLATE TEST",
  visual: "TEST SCENE",
  detail: "Renderer layout validation",
  panel_tag: "TEST / VERIFIED INPUT",
  panel_title: "TEST TITLE",
  panel_note: "No factual claim",
  document_text: type === "document" ? "Sample text supplied for layout testing." : undefined,
  quote: type === "quote" ? "Sample quotation for layout testing." : undefined,
  attribution: type === "quote" ? "Test fixture, not a real source" : undefined,
  events: type === "timeline" ? [{date:"T1",title:"First",detail:"Test"},{date:"T2",title:"Second"}] : [],
  stats: type === "stats" || type === "evidence" ? [{title:"TEST",value:"01",note:"Fixture"}] : [],
  nodes: type === "diagram" ? [{label:"A"},{label:"B"}] : [],
  edges: type === "diagram" ? [{from:0,to:1}] : [],
  route_points: type === "map" ? [{x:20,y:70,label:"A"},{x:80,y:30,label:"B"}] : [],
  court_points: type === "game" ? [{x:20,y:65},{x:80,y:35}] : []
}));
const errors = [];
const browser = await chromium.launch({headless:true,args:["--disable-dev-shm-usage"]});
try {
  const page = await browser.newPage({viewport:{width:1080,height:1920}});
  page.on("pageerror", error => errors.push(String(error)));
  await page.addInitScript(config => { window.ALFAXNBA_CONFIG = config; }, {
    eyebrow:"AUTOMATED TEST",
    segments,
    durations:kinds.map(()=>800),
    heroImage:"",
    musicBed:""
  });
  await page.goto(pathToFileURL(html).href,{waitUntil:"load"});
  await page.waitForFunction(()=>typeof window.showAt === "function");
  const results = [];
  for(let i=0;i<kinds.length;i++){
    await page.evaluate(index=>window.showAt(index*800),i);
    const result=await page.evaluate(()=>({
      type:document.getElementById("stage").className,
      graphic:document.getElementById("graphic").innerHTML,
      headline:document.getElementById("headline").textContent
    }));
    if(!result.graphic || !result.headline) throw new Error("Empty layout for scene "+kinds[i]);\n    if(!result.type.includes("motion-"+segments[i].motion)) throw new Error("Motion preset not applied for "+kinds[i]);
    results.push(kinds[i]);
  }
  if(errors.length) throw new Error("Browser runtime errors: "+errors.join(" | "));
  console.log("Renderer templates passed:",results.join(", "));
} finally {
  await browser.close();
}
