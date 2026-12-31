#!/usr/bin/env python3
"""Research scene-specific Wikimedia Commons visuals and record confidence/licensing.

This is a retrieval-and-ranking aid, not a fact checker or image-understanding model.
Low-confidence matches are reported for human review and are never auto-assigned.
"""
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import html
import json
import re
import time

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "incoming"
ASSETS = INCOMING / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
SCRIPT = INCOMING / "script.txt"
if not SCRIPT.exists():
    raise SystemExit("Missing incoming/script.txt")

paragraphs = [p.strip() for p in re.split(r"\n\s*\n", SCRIPT.read_text(encoding="utf-8")) if p.strip()]
STOP = set("""
a an the and or but for nor so yet as at by in of on to up via with from into about
after before during between through over under this that these those it its they them
their there then than when where what who why how your you are was were is be been
being have has had do does did can will would could should may might must not no yes
we our us i me my he she his her their which while also only very more most some any
all each every other another such than then just like said says say told made make
one two three four five first second third new old against across after
""".split())

def tokens(value):
    return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9'-]{2,}", value)
            if w.lower() not in STOP}

def scene_queries(text):
    clean = re.sub(r"^\[(HOOK|EVIDENCE|CONTEXT|TURNING POINT|ENDING)\]\s*", "", text, flags=re.I)
    # Preserve named entities and quoted phrases; add a compact subject query.
    quoted = re.findall(r'["“](.{3,70}?)[”"]', clean)
    proper = re.findall(r"\b(?:[A-Z][a-z]+|NBA|NFL|NBA Finals|NCAA)(?:\s+(?:[A-Z][a-z]+|NBA|NFL)){0,2}\b", clean)
    years = re.findall(r"\b(?:19|20)\d{2}\b", clean)
    words = re.findall(r"[A-Za-z][A-Za-z0-9'-]{2,}", clean)
    compact, seen = [], set()
    for word in words:
        low = word.lower()
        if low not in STOP and low not in seen:
            compact.append(word)
            seen.add(low)
    candidates = []
    for phrase in quoted + proper:
        phrase = phrase.strip()
        if len(tokens(phrase)) >= 1 and phrase.lower() not in [x.lower() for x in candidates]:
            candidates.append(phrase)
    if years and compact:
        candidates.append(" ".join(compact[:5] + years[:1]))
    if compact:
        candidates.append(" ".join(compact[:7]))
    # Search a small number of genuinely different queries.
    out = []
    for q in candidates:
        q = re.sub(r"\s+", " ", q).strip()
        if q and q.lower() not in [x.lower() for x in out]:
            out.append(q)
        if len(out) == 3:
            break
    return out or ["basketball"]

def get_json(url):
    req = Request(url, headers={"User-Agent": "ALFAxNBA-AutoEditor/2.0 (documentary visual research)"})
    with urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def field(meta, key):
    return html.unescape(str((meta.get(key) or {}).get("value", ""))).strip()

def allowed_license(meta):
    raw = " ".join(str(meta.get(k, "")) for k in ("LicenseShortName", "UsageTerms")).lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", raw)
    forbidden = ("noncommercial", "non-commercial", "by-nc", "by-nd",
                 "no-derivatives", "no derivatives", "fair-use",
                 "all-rights-reserved", "unknown", "copyright")
    if any(term in normalized or term in raw for term in forbidden):
        return False
    allowed = ("cc0", "public-domain", "public domain", "cc-by", "cc by", "gfdl")
    return any(term in normalized or term in raw for term in allowed)

def relevance(scene_text, page, meta, query):
    scene_terms = tokens(scene_text)
    title = page.get("title", "").replace("File:", "")
    description = " ".join([field(meta, "ImageDescription"), field(meta, "ObjectName")])
    title_terms, desc_terms, query_terms = tokens(title), tokens(description), tokens(query)
    if not scene_terms:
        return 0.0, []
    matched = sorted(scene_terms & (title_terms | desc_terms | query_terms))
    # Titles are stronger evidence of relevance than long descriptions.
    score = (2.0 * len(scene_terms & title_terms) +
             0.8 * len(scene_terms & desc_terms) +
             0.5 * len(scene_terms & query_terms)) / max(4.0, 2.0 * min(5, len(scene_terms)))
    return min(1.0, score), matched

manifest, report = [], []
for index, paragraph in enumerate(paragraphs, 1):
    queries = scene_queries(paragraph)
    candidates = {}
    for query in queries:
        params = {
            "action": "query", "format": "json", "generator": "search",
            "gsrsearch": query, "gsrnamespace": 6, "gsrlimit": 10,
            "prop": "imageinfo", "iiprop": "url|mime|extmetadata",
            "iiurlwidth": 1800
        }
        try:
            data = get_json("https://commons.wikimedia.org/w/api.php?" + urlencode(params))
            pages = list(data.get("query", {}).get("pages", {}).values())
        except Exception as exc:
            print(f"[WARN] Commons search failed for scene {index} ({query}): {exc}")
            continue
        for page in pages:
            info = (page.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata") or {}
            mime = info.get("mime", "")
            if not allowed_license(meta) or not mime.startswith("image/") or mime == "image/svg+xml":
                continue
            score, matched = relevance(paragraph, page, meta, query)
            key = page.get("title", "")
            candidate = {"page": page, "info": info, "meta": meta, "score": score,
                         "matched": matched, "query": query}
            if key not in candidates or score > candidates[key]["score"]:
                candidates[key] = candidate
        time.sleep(0.15)

    ranked = sorted(candidates.values(), key=lambda c: c["score"], reverse=True)
    best = ranked[0] if ranked else None
    if not best or best["score"] < 0.22:
        row = {"scene": index, "status": "needs_manual_visual",
               "queries": queries, "best_score": round(best["score"], 3) if best else 0,
               "reason": "No sufficiently relevant permissively licensed match; do not auto-assign."}
        report.append(row)
        print(f"[REVIEW] Scene {index}: no reliable match; queries={queries}")
        continue

    page, info, meta = best["page"], best["info"], best["meta"]
    image_url = info.get("thumburl") or info.get("url")
    suffix = ".jpg" if "jpeg" in info.get("mime", "") else ".png" if "png" in info.get("mime", "") else ".webp"
    target = ASSETS / f"auto_visual_scene_{index:03d}{suffix}"
    try:
        req = Request(image_url, headers={"User-Agent": "ALFAxNBA-AutoEditor/2.0"})
        with urlopen(req, timeout=40) as response:
            content = response.read()
        if len(content) < 4000:
            raise ValueError("Downloaded image was unexpectedly small")
        target.write_bytes(content)
        entry = {
            "scene": index, "status": "candidate_downloaded",
            "confidence": round(best["score"], 3), "matched_terms": best["matched"],
            "query": best["query"], "queries_tried": queries, "file": target.name,
            "title": page.get("title", ""),
            "source_page": "https://commons.wikimedia.org/wiki/" + page.get("title", "").replace(" ", "_"),
            "author": field(meta, "Artist"), "credit": field(meta, "Credit"),
            "license": field(meta, "LicenseShortName"), "license_url": field(meta, "LicenseUrl"),
            "description": field(meta, "ImageDescription")
        }
        manifest.append(entry)
        report.append({k: entry[k] for k in ("scene", "status", "confidence", "matched_terms", "query", "file", "source_page", "license")})
        print(f"[OK] Scene {index}: {target.name} | confidence={best['score']:.2f} | {entry['license']}")
    except Exception as exc:
        report.append({"scene": index, "status": "download_failed", "query": best["query"], "error": str(exc)})
        print(f"[WARN] Scene {index}: download failed: {exc}")

( ROOT / "output").mkdir(exist_ok=True)
( ROOT / "output" / "visual-credits.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
( ROOT / "output" / "visual-research-report.json").write_text(json.dumps({
    "researcher": "commons-keyword-retrieval-v2",
    "limitations": [
        "Keyword retrieval and metadata ranking only; no visual semantic model is run.",
        "A downloaded candidate is not proof that the image depicts the narration accurately.",
        "Verify person identity, event, date, context, source and licence before publication."
    ],
    "scenes": report
}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Visual research complete: {len(manifest)}/{len(paragraphs)} candidate downloads; "
      f"{sum(1 for x in report if x['status'] == 'needs_manual_visual')} scenes need manual visuals.")
