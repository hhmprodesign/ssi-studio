"""Search Wikimedia Commons for freely licensed photos and save candidates + licence info (index.json).
The chat workspace cannot reach Wikimedia, so this runs on a GitHub runner from a temporary branch
that carries a one-off workflow (never merged). Edit QUERIES, then: python studio/fetch_commons.py OUT_DIR"""
import json, os, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "SmartStudyIndia-studio/1.0 (https://github.com/hhmprodesign/ca-agent)"}
API = "https://commons.wikimedia.org/w/api.php"
OK = re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?([ -][0-9.]+)?( [a-z]+)?)", re.I)
BAD = re.compile(r"\b(nc|nd)\b", re.I)

QUERIES = {
  'gate': ['Lahori Gate Red Fort Delhi', 'Red Fort Delhi facade flag'],
  'qr': ['QRSAM', 'DRDO missile launch'],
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
        for _ in range(12):
            if "error" not in d: break
            time.sleep(20); d = get({"action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {q}", "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 1600})
        print(key, q, list(d)[:4], len(d.get("query", {}).get("pages", {})), str(d.get("error", ""))[:200], flush=True)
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


# official release pictures
for prid in ("2160257",):
    try:
        h = urllib.request.urlopen(urllib.request.Request(f"https://www.pib.gov.in/PressReleasePage.aspx?PRID={prid}&reg=3&lang=1", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf8", "ignore")
        im = list(dict.fromkeys(re.findall(r"https://static\.pib\.gov\.in/[^\"' )]+?\.(?:jpg|jpeg|png|JPG)", h))); print(prid, re.findall(r"<title>(.*?)</title>", h, re.S)[:1], im[:8], flush=True)
        for i, u in enumerate(im[:6]): open(os.path.join(out, f"pib_{prid}_{i}.jpg"), "wb").write(urllib.request.urlopen(urllib.request.Request(u.replace(" ", "%20"), headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
    except Exception as e: print(prid, "failed", e, flush=True)
