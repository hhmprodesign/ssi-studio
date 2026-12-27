import json,urllib.request,os
UA={"User-Agent":"ssi-studio"}; g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=180).read(); R="studio/_fetch/polyhaven/"
def w(p,b): os.makedirs(os.path.dirname(p),exist_ok=True); open(p,"wb").write(b)
for kind,names in {"hdris":["kloofendal_48d_partly_cloudy_puresky","ingwe_beach_sunny","blouberg_sunrise_2","photo_studio_loft_hall"],"textures":["damp_beach_sand","damp_sand","aerial_beach_01","aerial_beach_03","sand_03","oak_wood_planks","wood_table_001","coast_sand_01"],"models":["ocean_buoy","lateral_sea_marker","lifebuoy","lambis_shell"]}.items():
    for n in names:
        try:
            f=json.loads(g("https://api.polyhaven.com/files/"+n)); d=R+kind+"/"+n+"/"
            if kind=="hdris": w(d+n+".hdr",g(f["hdri"]["2k"]["hdr"]["url"]))
            elif kind=="textures":
                for k in ("Diffuse","nor_gl","Rough","Displacement"):
                    e=f[k]["2k"]; w(d+k+".jpg",g((e.get("jpg") or e["png"])["url"]))
            else:
                x=f["gltf"]["2k"]["gltf"]; w(d+n+".gltf",g(x["url"]))
                for r,i in x.get("include",{}).items(): w(d+r,g(i["url"]))
            print(n)
        except Exception as e: print(n,repr(e))
