import json,os,re,sys,time,subprocess,urllib.parse,urllib.request
sys.argv=[sys.argv[0]]+sys.argv[1:]
UA={"User-Agent":"SmartStudyIndia-studio/1.0 (https://github.com/hhmprodesign/ssi-studio)"}; API="https://commons.wikimedia.org/w/api.php"
OK=re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?([ -][0-9.]+)?( [a-z]+)?$|godl|government open data)",re.I); BAD=re.compile(r"\b(nc|nd)\b",re.I)
Q={"missile":["Mission Shakti anti-satellite missile","DRDO missile launch","Agni missile launch","Agni-V","Prithvi II missile launch","BrahMos launch Odisha","Akash missile test Chandipur"],
"cboat":["boats at low tide mudflat","fishing boat stranded low tide","boat aground sand low tide","wooden boat beach low tide India","traditional fishing boat Bay of Bengal beach"],
"ripple":["sand ripples low tide","ripple marks beach low tide","wet sand reflection beach low tide people","tidal flat people walking low tide"],
"khambhat":["Gulf of Khambhat","Gulf of Cambay satellite NASA","Bhavnagar mudflat tide","Stambheshwar temple Kavi Kamboi"],
"moon":["full moon","supermoon over sea","full moon India"],
"lab":["vaccine vials laboratory","vaccine vial syringe","Limulus amebocyte lysate test"],
"hopewell":["Hopewell Rocks","Hopewell Rocks low tide people","Hopewell Rocks high tide kayak"],
"crabgroup":["horseshoe crabs beach spawning Delaware","Limulus polyphemus spawning"]}
CATS={"chandipur":["Chandipur Beach, Balasore","Chandipur Beach","Chandipur, Odisha","Chandipur, Balasore","Chandipur"],"crabin":["Tachypleus gigas","Carcinoscorpius rotundicauda"],"balasore":["Beaches of Odisha","Balasore district"]}
V=["Hopewell Rocks","Bay of Fundy","low tide","ebb tide","tide timelapse","Gezeiten Zeitraffer","marée basse","Wattenmeer","Limulus polyphemus","horseshoe crabs","Pfeilschwanzkrebs","full moon","moon timelapse","Moon phases 2024 NASA","EPIC Earth moon transit","blue marble rotation","sea waves beach India","Bay of Bengal beach","Puri beach","drone beach aerial","sea shore waves","fishing boats sea India","vaccine manufacturing","DRDO","Agni","missile test"]
def get(p):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(API+"?"+urllib.parse.urlencode({**p,"format":"json"}),headers=UA),timeout=60))
        except Exception as e: print("ERR",e,flush=True); time.sleep(20*(i+1))
    return {}
cl=lambda h: re.sub(r"<[^>]+>","",h or "").strip()
def find(q,ft,n):
    d=get({"action":"query","generator":"search","gsrsearch":f"filetype:{ft} {q}","gsrnamespace":6,"gsrlimit":30,"prop":"imageinfo","iiprop":"url|size|extmetadata|mime","iiurlwidth":2000})
    for p in sorted(d.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",99)):
        ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{}); lic=cl(m.get("LicenseShortName",{}).get("value"))
        if OK.match(lic) and not BAD.search(lic): yield p["title"],ii,lic,{"title":p["title"],"license":lic,"artist":cl(m.get("Artist",{}).get("value"))[:120],"desc":cl(m.get("ImageDescription",{}).get("value"))[:200],"size":[ii.get("width"),ii.get("height")],"page":ii.get("descriptionurl")}
def dl(u,f):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=180) as r, open(f,"wb") as o: o.write(r.read()); return True
        except Exception as e: print(e,u); time.sleep(8*(i+1))
out="studio/_fetch/photos2"; os.makedirs(out,exist_ok=True); idx=[]
if sys.argv[1]=="photos":
    for k,qs in Q.items():
        seen=set(); n=0
        for q in qs:
            c=0
            for t,ii,lic,info in find(q,"bitmap",30):
                if t in seen or c>=(12 if k=="chandipur" else 6): continue
                if ii.get("mime") not in("image/jpeg","image/png") or min(ii.get("width",0),ii.get("height",0))<700: continue
                seen.add(t); n+=1; c+=1; f=f"{k}_{n:02d}.jpg"
                if dl(ii.get("thumburl") or ii["url"],f"{out}/{f}"): idx.append({"file":f,**info})
                time.sleep(1.2)
    for k,cs in CATS.items():
        seen=set(); n=0
        for c0 in cs:
            d=get({"action":"query","generator":"categorymembers","gcmtitle":"Category:"+c0,"gcmtype":"file","gcmlimit":60,"prop":"imageinfo","iiprop":"url|size|extmetadata|mime","iiurlwidth":2400})
            for p in d.get("query",{}).get("pages",{}).values():
                ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{}); lic=cl(m.get("LicenseShortName",{}).get("value")); t=p["title"]
                if t in seen or not OK.match(lic) or BAD.search(lic) or ii.get("mime") not in("image/jpeg","image/png") or min(ii.get("width",0),ii.get("height",0))<700 or n>=45: continue
                seen.add(t); n+=1; f=f"{k}_{n:02d}.jpg"
                if dl(ii.get("thumburl") or ii["url"],f"{out}/{f}"): idx.append({"file":f,"title":t,"license":lic,"artist":cl(m.get("Artist",{}).get("value"))[:120],"desc":cl(m.get("ImageDescription",{}).get("value"))[:200],"size":[ii.get("width"),ii.get("height")],"page":ii.get("descriptionurl")})
                time.sleep(1)
            time.sleep(3)
    json.dump(idx,open("studio/_fetch/photos2.json","w"),indent=1,ensure_ascii=False)
else:
    out="studio/_fetch/video2"; os.makedirs(out,exist_ok=True); seen=set(); n=0
    for q in V:
        c=0; time.sleep(3)
        for t,ii,lic,info in find(q,"video",30):
            if t in seen or c>=6 or min(ii.get("width",0),ii.get("height",0))<700 or ii.get("size",0)>250e6: continue
            seen.add(t); f=f"{out}/{n:03d}.src"
            if not dl(ii["url"],f): continue
            dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout.strip() or 0)
            fps=max(12/max(dur,1),.01)
            subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf",f"fps={fps},scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=6x2","-frames:v","1",f"{out}/{n:03d}.jpg"])
            os.remove(f); idx.append({"file":f"{n:03d}","q":q,"dur":dur,"url":ii["url"],**info}); n+=1; c+=1; time.sleep(1)
    json.dump(idx,open("studio/_fetch/video2.json","w"),indent=1,ensure_ascii=False)
print(len(idx))
