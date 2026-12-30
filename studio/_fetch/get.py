import json,os,re,sys,time,subprocess,urllib.parse,urllib.request
UA={"User-Agent":"SmartStudyIndia-studio/1.0 (https://github.com/hhmprodesign/ssi-studio)"}; API="https://commons.wikimedia.org/w/api.php"
OK=re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?([ -][0-9.]+)?( [a-z]+)?$|godl|government open data)",re.I); BAD=re.compile(r"\b(nc|nd)\b",re.I)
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


Q={"crowd":["Charminar crowd street Hyderabad","Laad Bazaar Hyderabad crowd","Hyderabad street people walking","Hyderabad market crowd aerial","Charminar aerial view road","crowd India street from above","Ameerpet Hyderabad street"],
"panj":["Panjagutta Hyderabad","Punjagutta flyover","Punjagutta police station","Hyderabad police station building","Telangana police","Hyderabad city police","Telangana Integrated Command and Control Centre","Hyderabad skyline night","Hitec City night","Hyderabad Metro Punjagutta"],
"cctv":["CCTV camera close up","surveillance camera dome street","security camera pole India","CCTV control room monitors","surveillance camera night","facial recognition surveillance"],
"detr":["Detroit skyline","Detroit downtown street","Detroit Police car","Detroit police headquarters","Shinola store Detroit","wristwatches shop display","luxury watches display window","Detroit night"],
"law":["Constitution of India book original","handcuffs","police station India desk","New Parliament House India","Maharashtra Police","police lights night blue red","Nagpur skyline","First Information Report India police","touchscreen kiosk","Indian woman writing complaint","gavel court","Mantralaya Mumbai"],
"bheed":["crowd stampede India festival crowd","Ganesh immersion Hyderabad crowd","Khairatabad Ganesh crowd","Kumbh Mela crowd aerial","stadium crowd India","railway station crowd India"]}
Q["thief"]=["hooded man silhouette","hooded man dark","hoodie hacker mask","burglar","balaclava","masked man portrait","ski mask man","robber mask","thief costume","anonymous hooded figure night","man in black hoodie","burglar crowbar window"]
Q["cop"]=["Indian police officer","India police uniform back","police constable India","Mumbai police officer","Kolkata police officer","Delhi police personnel","Telangana police officer","police officer from behind","Indian police cap","police lathi India","IPS officer uniform","police barricade India"]
Q["cam2"]=["bullet CCTV camera","CCTV camera wall","outdoor security camera closeup","CCTV camera blue sky","surveillance camera isolated","CCTV India"]
Q["gand"]=["Gandikota gorge","Gandikota canyon","Gandikota Penna river","Gandikota sunrise","Gandikota view point","Grand Canyon of India","Pennar river gorge"]
Q["fort"]=["Gandikota fort","Gandikota fort wall","Gandikota Jamia Masjid","Gandikota Madhavaraya temple","Gandikota Charminar","Gandikota granary","Gandikota aerial"]
Q["riv"]=["Penna river Andhra","Pennar river dry","Hampi Tungabhadra river","Talakaveri","Nandi Hills sunrise Karnataka","Nizam Sagar dam","Manjira river","Mylavaram reservoir Kadapa","Penna river Nellore","quartzite cliff Cuddapah"]
Q["riv2"]=["Hampi Tungabhadra river coracle","Hampi river boulders","Virupaksha temple river Tungabhadra","Tungabhadra river Hampi aerial","Nizam Sagar Dam","Nizamsagar reservoir","Manjira river Medak","Singur dam Manjira","Mahabaleshwar valley view","Balaghat range Maharashtra","Penna river flood Nellore","Talakaveri temple tank"]
C={"riv2":["Tungabhadra River","Nizam Sagar Dam","Manjira River","Hampi"],"gand":["Gandikota","Gandikota Gorge","Penna River"],"fort":["Gandikota Fort","Jamia Masjid, Gandikota","Madhavaraya Temple, Gandikota"],"riv":["Penna River","Nandi Hills","Talakaveri","Tungabhadra River in Hampi"],"thief":["Balaclavas","Burglary","Hoodies","Ski masks"],"cop":["Police officers of India","Police of India","Police uniforms of India","Kolkata Police"],"cam2":["Bullet cameras","Closed-circuit television cameras","Security cameras"],"crowd":["Laad Bazaar","Streets in Hyderabad, India","Charminar in the 2020s","People of Hyderabad, India"],"panj":["Panjagutta","Punjagutta","Hyderabad City Police","Telangana Police","Telangana Integrated Command and Control Centre"],"cctv":["Surveillance cameras","CCTV cameras in India","Video surveillance control rooms","CCTV control rooms"],"detr":["Detroit Police Department","Shinola","Police automobiles of Detroit"],"law":["First Information Report","Handcuffs","MARVEL"],"bheed":["Crowds in India","Khairatabad Ganesh"]}
VQ=["Hyderabad traffic","Hyderabad Charminar","Hyderabad street","Charminar","CCTV footage","surveillance camera","Detroit downtown","Detroit police","crowd India","crowd walking street","people walking time lapse","police lights","police car Detroit","Hyderabad drone","India street walking","Hyderabad metro"]
Q["nico"]=["Great Nicobar","Indira Point","Indira Point lighthouse","Campbell Bay Nicobar","Galathea Bay","Galathea river Nicobar","Great Nicobar satellite","Nicobar beach","Nicobar megapode","leatherback turtle nesting","Nicobar islands aerial","Nicobar rainforest"]
Q["suma"]=["Pulau Rondo Indonesia","Sabang Pulau Weh","Banda Aceh coast aerial","Sumatra satellite Aceh","container ship aerial sea","Malacca Strait ships","Great Nicobar tsunami 2004","robber crab coconut crab","Sentinel-2 Nicobar","ISS photo Nicobar","Kilometre Zero Indonesia Sabang"]
Q["n2"]=["leatherback turtle","leatherback sea turtle beach","Dermochelys coriacea nesting","leatherback hatchling","container ship aerial","container ship ocean","container port cranes aerial","Vizhinjam port","container terminal India","Marina Beach Chennai aerial","Sentinel satellite Great Nicobar"]
Q["camel"]=["Kharai camel","Kharai camel swimming","camel swimming Kutch","camel mangrove Kutch","Kutch camel herder","Kutch mangrove"]
C["nico"]=["Great Nicobar Island","Indira Point","Galathea National Park","Campbell Bay","Great Nicobar Biosphere Reserve","Nicobar Islands"]; C["suma"]=["Rondo Island","Pulau Weh","Container ships at sea","Birgus latro"]; C["camel"]=["Kharai camel","Camels in Kutch"]
C["n2"]=["Dermochelys coriacea","Vizhinjam International Seaport"]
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
            if OK.match(lic) and not BAD.search(lic) and min(ii.get("width",0),ii.get("height",0))>=(700 if "v" in k else 900): yield p["title"],ii,{"title":p["title"],"license":lic,"artist":cl(m.get("Artist",{}).get("value"))[:120],"desc":cl(m.get("ImageDescription",{}).get("value"))[:200],"size":[ii.get("width"),ii.get("height")],"page":ii.get("descriptionurl")}

k=sys.argv[1]; out=f"studio/_fetch/{k}"; os.makedirs(out,exist_ok=True); idx=[]; n=0
if k=="head":
    import zipfile
    for v in ("1.4.1","1.4.0","1.3.0","1.2.0","1.1.0","1.0.0"):
        u=f"https://download.blender.org/demo/asset-bundles/human-base-meshes/human-base-meshes-bundle-v{v}.zip"
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=300) as r, open("/tmp/h.zip","wb") as o: o.write(r.read())
            z=zipfile.ZipFile("/tmp/h.zip"); print(v,[(i.filename,i.file_size) for i in z.infolist()][:40]); z.extractall("/tmp/h")
            for r_,d_,f_ in os.walk("/tmp/h"):
                for f in f_:
                    p=os.path.join(r_,f)
                    if os.path.getsize(p)<95e6: subprocess.run(["cp",p,out+"/"])
            break
        except Exception as e: print(v,e)
    sys.exit()
if k=="vid":
    seen=set()
    for q in VQ:
        m=0
        for t,ii,inf in find(q,"video"):
            if t in seen or m>=4 or ii.get("size",0)>220e6 or min(ii.get("width",0),ii.get("height",0))<700: continue
            seen.add(t); f="/tmp/x.src"
            if not dl(ii["url"],f): continue
            dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout.strip() or 0)
            subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf",f"fps={max(12/max(dur,1),.01)},scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=6x2","-frames:v","1",f"{out}/{n:03d}.jpg"]); idx.append({"file":f"{n:03d}.jpg","dur":dur,"url":ii["url"],"q":q,**inf}); n+=1; m+=1; time.sleep(1)
else:
    seen=set()
    def add(t,ii,inf):
        global n
        if t in seen or n>=90 or not t.lower().endswith((".jpg",".jpeg",".png")) or min(ii.get("width",0),ii.get("height",0))<900: return 0
        seen.add(t); f=f"{k}_{n:02d}.jpg"
        if not dl(ii.get("thumburl") or ii["url"],f"{out}/{f}"): return 0
        idx.append({"file":f,**inf}); n+=1; time.sleep(.9); return 1
    for q in Q[k]:
        m=0
        for x in find(q,"bitmap"):
            if m>=(14 if k not in ('thief','cop','riv','riv2') else 7): break
            m+=add(*x)
        time.sleep(1)
    for c in C[k]:
        m=0; T=cat(c)
        for x in info(T[:60]):
            if m>=12: break
            m+=add(*x)
json.dump(idx,open(f"studio/_fetch/{k}.json","w"),indent=1,ensure_ascii=False); print(len(idx))
