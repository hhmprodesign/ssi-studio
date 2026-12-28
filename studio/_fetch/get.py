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

CAT={"sea":["Underwater sun rays","Sun rays underwater","Crepuscular rays underwater","Underwater light","Water surfaces from below","Water surface from below","Underwater views of the water surface","Snell's window","Sunlight underwater","Underwater photographs","Underwater photography"],
"tr2":["E5 Series Shinkansen","E5 series Shinkansen","JR East E5","E5 Series Shinkansen trains","E5 Series Shinkansen by JR East","H5 Series Shinkansen","N700S Series Shinkansen","Side views of Shinkansen trains","Shinkansen in motion","Shinkansen E5"],
"tun2":["Interiors of railway tunnels","Interior of railway tunnels","Seikan Tunnel","Shinkansen tunnels","Gotthard Base Tunnel","Railway tunnels under construction","Tunnels with segmental lining","Channel Tunnel"],
"tbm2":["Tunnel boring machines","Tunnel boring machines by Herrenknecht","Herrenknecht","Cutterheads of tunnel boring machines","Mixshield","Tunnel boring machine cutter heads","Slurry shield tunnel boring machines"],
"mah2":["Mumbai–Ahmedabad high-speed rail corridor","Mumbai-Ahmedabad high-speed rail corridor","Mumbai–Ahmedabad High Speed Rail Corridor","High-speed rail in India","National High Speed Rail Corporation"],
"vid2":["Videos of Shinkansen","Videos of E5 Series Shinkansen","Videos of high-speed trains","Videos of flamingos","Videos of Phoenicopteridae","Videos of Phoenicopterus roseus","Videos of Phoeniconaias minor","Videos of tunnel boring machines","Videos of trains in tunnels","Videos of Shinkansen trains"]}
def cat(name,depth=1):
    d=get({"action":"query","list":"categorymembers","cmtitle":"Category:"+name,"cmtype":"file|subcat","cmlimit":200}); time.sleep(1.5); out=[]; subs=[]
    for m in d.get("query",{}).get("categorymembers",[]): (subs if m["title"].startswith("Category:") else out).append(m["title"])
    print(name,len(out),len(subs),subs[:12],flush=True)
    if depth:
        for x in subs[:12]: out+=cat(x[9:],depth-1)[:25]
    return out
def info(ts):
    for i in range(0,len(ts),40):
        d=get({"action":"query","titles":"|".join(ts[i:i+40]),"prop":"imageinfo","iiprop":"url|size|extmetadata|mime","iiurlwidth":2400}); time.sleep(1.5)
        for p in d.get("query",{}).get("pages",{}).values():
            ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{}); lic=cl(m.get("LicenseShortName",{}).get("value"))
            if OK.match(lic) and not BAD.search(lic) and min(ii.get("width",0),ii.get("height",0))>=(700 if "vid" in k else 1000): yield p["title"],ii,{"title":p["title"],"license":lic,"artist":cl(m.get("Artist",{}).get("value"))[:120],"desc":cl(m.get("ImageDescription",{}).get("value"))[:200],"size":[ii.get("width"),ii.get("height")],"page":ii.get("descriptionurl")}
k=sys.argv[1]
if k=='sea':
    CAT['sea']=CAT['sea']
    Q=['underwater sun rays sea surface','underwater sunlight beams ocean','sea surface seen from below underwater','underwater sunbeams blue water','snells window ocean']
out=f"studio/_fetch/{k}"; os.makedirs(out,exist_ok=True); idx=[]; T=[]
for c in CAT[k]:
    for t in cat(c):
        if t not in T: T.append(t)
if k=='sea':
    pre=[t for q in Q for t,_,_ in find(q,'bitmap')]; T=list(dict.fromkeys(pre+T))
ex=(".webm",".ogv",".mpg") if k=="vid2" else (".jpg",".jpeg",".png"); T=[t for t in T if t.lower().endswith(ex)]; print(len(T),"files",flush=True); n=0
for t,ii,inf in info(T[:400]):
    if n>=(60 if k=='sea' else 30 if k=="vid2" else 80): break
    if k=="vid2":
        if ii.get("size",0)>250e6 or not dl(ii["url"],out+"/x.src"): continue
        f=out+"/x.src"; dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout.strip() or 0)
        subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf",f"fps={max(12/max(dur,1),.01)},scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=6x2","-frames:v","1",f"{out}/{n:03d}.jpg"]); os.remove(f); idx.append({"file":f"{n:03d}.jpg","dur":dur,"url":ii["url"],**inf})
    else:
        f=f"{k}_{n:02d}.jpg"
        if not dl(ii.get("thumburl") or ii["url"],f"{out}/{f}"): continue
        idx.append({"file":f,**inf})
    n+=1; time.sleep(.9)
json.dump(idx,open(f"studio/_fetch/{k}.json","w"),indent=1,ensure_ascii=False); print(len(idx))
