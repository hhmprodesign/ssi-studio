"""Search Wikimedia Commons for freely licensed photos and save candidates + licence info (index.json).
The chat workspace cannot reach Wikimedia, so this runs on a GitHub runner from a temporary branch
that carries a one-off workflow (never merged). Edit QUERIES, then: python studio/fetch_commons.py OUT_DIR"""
import json, os, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "SmartStudyIndia-studio/1.0 (https://github.com/hhmprodesign/ca-agent)"}
API = "https://commons.wikimedia.org/w/api.php"
OK = re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?([ -][0-9.]+)?( [a-z]+)?)", re.I)
BAD = re.compile(r"\b(nc|nd)\b", re.I)

QUERIES = {
  "dhr_loop": ["Batasia Loop toy train", "Darjeeling Himalayan Railway Batasia", "Darjeeling toy train loop"],
  "dhr_train": ["Darjeeling Himalayan Railway steam locomotive", "Darjeeling toy train Ghum", "DHR B class locomotive"],
  "ghum": ["Ghum railway station", "Ghoom station Darjeeling"],
  "nmr_loco": ["Nilgiri Mountain Railway X class", "Nilgiri Mountain Railway steam", "Ooty toy train steam"],
  "nmr_rack": ["Nilgiri Mountain Railway rack", "Abt rack Nilgiri", "Nilgiri Mountain Railway bridge"],
  "ksr_bridge": ["Kalka Shimla Railway arch bridge", "Kanoh bridge Kalka Shimla", "Kalka Shimla Railway viaduct"],
  "ksr_train": ["Kalka Shimla toy train", "Kalka Shimla Railway train tunnel", "Shimla toy train"],
  "barog": ["Barog tunnel", "Barog railway station"],
}

def get(params):
    q = urllib.parse.urlencode({**params, "format": "json"})
    with urllib.request.urlopen(urllib.request.Request(API + "?" + q, headers=UA), timeout=60) as r:
        return json.load(r)

def clean(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
index = []
for key, qs in QUERIES.items():
    seen, n = set(), 0
    for q in qs:
        d = get({"action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {q}",
                 "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo",
                 "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600})
        pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        for p in pages:
            if n >= 8: break
            ii = (p.get("imageinfo") or [{}])[0]; m = ii.get("extmetadata", {})
            lic = clean(m.get("LicenseShortName", {}).get("value"))
            if p["title"] in seen or not OK.match(lic) or BAD.search(lic): continue
            if ii.get("mime") not in ("image/jpeg", "image/png") or min(ii.get("width", 0), ii.get("height", 0)) < 900: continue
            seen.add(p["title"]); n += 1
            fn = f"{key}_{n:02d}.jpg"
            req = urllib.request.Request(ii.get("thumburl") or ii["url"], headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r, open(os.path.join(out, fn), "wb") as f:
                f.write(r.read())
            index.append({"file": fn, "animal": key, "title": p["title"], "license": lic,
                          "artist": clean(m.get("Artist", {}).get("value")),
                          "date": clean(m.get("DateTimeOriginal", {}).get("value")),
                          "desc": clean(m.get("ImageDescription", {}).get("value"))[:300],
                          "size": [ii.get("width"), ii.get("height")], "page": ii.get("descriptionurl")})
            time.sleep(1)
        time.sleep(1)
json.dump(index, open(os.path.join(out, "index.json"), "w"), indent=1, ensure_ascii=False)
print(len(index), "photos")
