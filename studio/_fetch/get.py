import json,os,re,sys,time,subprocess,urllib.parse,urllib.request
UA={"User-Agent":"SmartStudyIndia-studio/1.0 (https://github.com/hhmprodesign/ssi-studio)"}; API="https://commons.wikimedia.org/w/api.php"
OK=re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?([ -][0-9.]+)?( [a-z]+)?$|godl|government open data)",re.I); BAD=re.compile(r"\b(nc|nd)\b",re.I)
P={"fl":["flamingos Thane Creek","flamingos Navi Mumbai","flamingos Sewri Mumbai","lesser flamingo Mumbai","flamingo flock India water","flamingos Airoli","greater flamingo standing water side"],
"tr":["Shinkansen E5 side view","E5 Series Shinkansen Hayabusa side","Shinkansen E5 nose profile","N700S Shinkansen side view","Shinkansen passing station high speed blur","E5 Shinkansen isolated"],
"tun":["Shinkansen tunnel","high speed rail tunnel interior","railway tunnel interior segments lining","undersea tunnel Seikan interior"],
"tbm":["tunnel boring machine cutterhead","Herrenknecht Mixshield","TBM cutterhead lowering shaft","tunnel boring machine Mumbai","tunnel boring machine breakthrough"],
"mah":["Mumbai Ahmedabad high speed rail construction","NHSRCL viaduct","bullet train construction Gujarat"],
"kol":["Kolkata Metro Howrah Maidan","Kolkata Metro underwater tunnel","Kolkata metro Hooghly river tunnel","Howrah Bridge Hooghly river"],
"man":["Thane Creek mangroves","mangrove Mumbai aerial","mangrove sapling planting India","Bombay High Court building"]}
V=["flamingos","flamingo Mumbai","lesser flamingo","greater flamingo","Shinkansen passing","E5 Shinkansen","Shinkansen high speed","Shinkansen tunnel","tunnel boring machine","mangrove drone","Kolkata metro"]
def get(p):
    for i in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(API+"?"+urllib.parse.urlencode({**p,"format":"json"}),headers=UA),timeout=60))
        except Exception as e: print("ERR",e,flush=True); time.sleep(20*(i+1))
    return {}
cl=lambda h: re.sub(r"<[^>]+>","",h or "").strip()
def find(q,ft):
    d=get({"action":"query","generator":"search","gsrsearch":f"filetype:{ft} {q}","gsrnamespace":6,"gsrlimit":30,"prop":"imageinfo","iiprop":"url|size|extmetadata|mime","iiurlwidth":2400})
    for p in sorted(d.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",99)):
        ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{}); lic=cl(m.get("LicenseShortName",{}).get("value"))
        if OK.match(lic) and not BAD.search(lic): yield p["title"],ii,{"title":p["title"],"license":lic,"artist":cl(m.get("Artist",{}).get("value"))[:120],"desc":cl(m.get("ImageDescription",{}).get("value"))[:200],"size":[ii.get("width"),ii.get("height")],"page":ii.get("descriptionurl")}
def dl(u,f):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=240) as r, open(f,"wb") as o: o.write(r.read()); return True
        except Exception as e: print(e,u,flush=True); time.sleep(12*(i+1))
k=sys.argv[1]; out=f"studio/_fetch/{k}"; os.makedirs(out,exist_ok=True); idx=[]; seen=set(); n=0
if k!="video":
    for q in P[k]:
        c=0; time.sleep(3)
        for t,ii,info in find(q,"bitmap"):
            if t in seen or c>=9 or ii.get("mime") not in("image/jpeg","image/png") or min(ii.get("width",0),ii.get("height",0))<800: continue
            seen.add(t); n+=1; c+=1; f=f"{k}_{n:02d}.jpg"
            if dl(ii.get("thumburl") or ii["url"],f"{out}/{f}"): idx.append({"file":f,**info})
            time.sleep(1.2)
else:
    for q in V:
        c=0; time.sleep(3)
        for t,ii,info in find(q,"video"):
            if t in seen or c>=6 or min(ii.get("width",0),ii.get("height",0))<700 or ii.get("size",0)>300e6: continue
            seen.add(t); f=f"{out}/{n:03d}.src"
            if not dl(ii["url"],f): continue
            dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout.strip() or 0)
            subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf",f"fps={max(12/max(dur,1),.01)},scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=6x2","-frames:v","1",f"{out}/{n:03d}.jpg"])
            os.remove(f); idx.append({"file":f"{n:03d}.jpg","dur":dur,"url":ii["url"],**info}); n+=1; c+=1; time.sleep(1)
json.dump(idx,open(f"studio/_fetch/{k}.json","w"),indent=1,ensure_ascii=False); print(len(idx))
