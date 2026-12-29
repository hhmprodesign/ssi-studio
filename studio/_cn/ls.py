import json,urllib.request
def g(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"SmartStudyIndia-studio/1.0"}),timeout=60).read())
o=[]
for t,k in (("hdris",("sunset","sunrise","dusk","puresky","golden")),("textures",("rock","cliff","sandstone","stone","soil","gravel")),("models",("rock","boulder","shrub","searsia","bush","tree","plant","cliff","grass"))):
    d=g("https://api.polyhaven.com/assets?t="+t); o.append(t+": "+" ".join(sorted(n for n,v in d.items() if any(x in n or x in " ".join(v.get("tags",[])+v.get("categories",[])) for x in k))))
open("studio/_cn/assets.txt","w").write("\n".join(o))
