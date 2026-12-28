import json,os,subprocess,time,urllib.request
UA={"User-Agent":"SmartStudyIndia-studio/1.0 (https://github.com/hhmprodesign/ssi-studio)"}; o="studio/_fetch/clips"; os.makedirs(o,exist_ok=True)
C=[("vid2.json","011.jpg"),("vid2.json","012.jpg"),("video.json","000.jpg"),("video.json","001.jpg")]
for i,(f,k) in enumerate(C):
    p=[x for x in json.load(open("studio/_fetch/"+f)) if x["file"]==k][0]
    for a in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(p["url"],headers=UA),timeout=300) as r, open("/tmp/x","wb") as w: w.write(r.read()); break
        except Exception as e: print(e); time.sleep(15)
    subprocess.run(f"ffmpeg -v error -y -i /tmp/x -an -vf scale=1920:-2,fps=30 -c:v libx264 -preset fast -crf 24 -maxrate 6M -bufsize 12M {o}/{i}.mp4",shell=True); n=30
    subprocess.run(f"ffmpeg -v error -y -i {o}/{i}.mp4 -vf fps={60/max(p['dur'],1)},scale=240:-1,tile=10x6 -frames:v 1 {o}/{i}.jpg",shell=True)
subprocess.run("ls -la "+o,shell=True)
