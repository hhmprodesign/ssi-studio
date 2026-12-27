import json,urllib.request,os
UA={"User-Agent":"ssi-studio"}; g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read(); o="studio/_fetch/ph"; os.makedirs(o,exist_ok=True)
for t,kw in (("models",("boat","ship","canoe","shell","rock","coast","driftwood","net","rope","crab","oar","anchor","buoy","barrel","coral")),("textures",("sand","beach","coast","mud","shore")),("hdris",("beach","sea","coast","sand","shore","umhlanga","blouberg","spiaggia","ocean","sunset","bay"))):
    d=json.loads(g("https://api.polyhaven.com/assets?t="+t))
    for k,v in d.items():
        s=(k+" "+" ".join(v.get("tags",[])+v.get("categories",[]))).lower()
        if any(w in s.split() or w in k for w in kw): open(f"{o}/{t[:3]}_{k}.png","wb").write(g(f"https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?height=200"))
