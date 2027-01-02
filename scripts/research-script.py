#!/usr/bin/env python3
"""Find per-scene research leads from Wikipedia; this is source discovery, not automatic fact approval."""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import json, re, time

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "incoming" / "script.txt"
OUT = ROOT / "output"
OUT.mkdir(parents=True, exist_ok=True)
if not SCRIPT.is_file():
    raise SystemExit("Missing incoming/script.txt")

STOP = set("the and for with that this from into about after before when where what which who why how were was are is has had have his her their they them then than but not you your".split())

def query_for(text):
    quoted = re.findall(r'["“]([^"”]{3,70})["”]', text)
    names = re.findall(r"\b(?:[A-Z][a-z]+|NBA|NBA Finals|NBA\s+Finals)(?:\s+(?:[A-Z][a-z]+|NBA|NBA Finals)){0,2}\b", text)
    terms = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", text) if w.lower() not in STOP]
    candidates = quoted + names + [" ".join(terms[:7])]
    seen, result = set(), []
    for q in candidates:
        q = re.sub(r"\s+", " ", q).strip()
        if q and q.lower() not in seen:
            seen.add(q.lower())
            result.append(q)
        if len(result) >= 3: break
    return result

def get_json(params):
    url = "https://en.wikipedia.org/w/api.php?" + urlencode(params)
    req = Request(url, headers={"User-Agent":"ALFAxNBA-DocumentaryResearch/1.0 (source lead discovery)"})
    with urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def split_scenes(raw):
    scenes = []
    for paragraph in [p.strip() for p in re.split(r"\\x0a\\s*\\x0a", raw) if p.strip()]:
        sentences = [x.strip() for x in re.split(r"(?<=[.!?])\\s+(?=[A-Z0-9“\\\"'])", paragraph) if x.strip()] or [paragraph]
        group, words = [], 0
        for sentence in sentences:
            count = len(sentence.split())
            if group and (len(group) >= 2 or words + count > 34):
                scenes.append(" ".join(group)); group, words = [], 0
            group.append(sentence); words += count
        if group: scenes.append(" ".join(group))
    return scenes
paragraphs = split_scenes(SCRIPT.read_text(encoding="utf-8"))
report = []
for index, paragraph in enumerate(paragraphs, 1):
    queries = query_for(paragraph)
    found, seen = [], set()
    for query in queries:
        try:
            data = get_json({"action":"query","format":"json","list":"search","srsearch":query,"srlimit":5,"utf8":1})
            for hit in data.get("query", {}).get("search", []):
                pageid = hit.get("pageid")
                if not pageid or pageid in seen: continue
                seen.add(pageid)
                found.append({"title":hit.get("title",""), "pageid":pageid,
                              "snippet":re.sub(r"<[^>]+>","",hit.get("snippet","")),
                              "url":"https://en.wikipedia.org/?curid="+str(pageid),
                              "query":query})
                if len(found) >= 5: break
        except Exception as exc:
            print(f"[WARN] Research search failed for scene {index}: {exc}")
        if len(found) >= 5: break
        time.sleep(0.1)
    if found:
        try:
            ids = "|".join(str(item["pageid"]) for item in found[:3])
            pages = get_json({"action":"query","format":"json","pageids":ids,"prop":"extracts","exintro":1,"explaintext":1})
            for page in pages.get("query", {}).get("pages", {}).values():
                for item in found:
                    if item["pageid"] == page.get("pageid"):
                        item["research_extract"] = (page.get("extract") or "")[:1800]
                        break
        except Exception as exc:
            print(f"[WARN] Could not fetch research extracts for scene {index}: {exc}")
    report.append({"scene":index,"script_excerpt":paragraph[:240],"queries":queries,
                   "status":"research_leads_found" if found else "no_research_leads",
                   "sources":found})
    print(f"[{'OK' if found else 'REVIEW'}] Scene {index}: {len(found)} source lead(s)")

(OUT / "story-research-report.json").write_text(json.dumps({
    "researcher":"wikipedia-source-lead-discovery-v1",
    "warning":"These are research leads, not fact checks. Verify claims against primary/official sources before publication.",
    "scenes":report
}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Research leads saved for {len(paragraphs)} scenes.")
