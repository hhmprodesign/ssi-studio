# Sentinel-2 true colour around Chandipur: many clear dates → small previews + water share, to pick high / low tide
import json,urllib.request,numpy as np,rasterio,os
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from PIL import Image
os.environ.update(AWS_NO_SIGN_REQUEST="YES",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"); B=(86.93,21.36,87.085,21.50); out="studio/_fetch/sat2"; os.makedirs(out,exist_ok=True)
q={"collections":["sentinel-2-l2a"],"intersects":{"type":"Point","coordinates":[87.05,21.43]},"query":{"eo:cloud_cover":{"lt":12}},"datetime":"2018-01-01T00:00:00Z/2026-12-25T00:00:00Z","limit":250}
r=json.load(urllib.request.urlopen(urllib.request.Request("https://earth-search.aws.element84.com/v1/search",data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=90)); res=[]; print(len(r["features"])); seen=set()
def rd(u,shape=None):
    with rasterio.open(u) as d:
        w=from_bounds(*transform_bounds("EPSG:4326",d.crs,*B),d.transform); return d.read(window=w,out_shape=shape)
for it in r["features"]:
    a=it["assets"]; day=it["properties"]["datetime"][:10]
    if day in seen: continue
    try:
        n=rd(a["nir"]["href"],(1,400,420))[0].astype(float); v=rd(a["visual"]["href"],(3,400,420)).astype(float)
        if (n==0).mean()>.001 or (v.min(0)>200).mean()>.01: continue
        yy,xx=np.mgrid[0:400,0:420]; seen.add(day)
        g=rd(a["green"]["href"],(1,400,420))[0].astype(float); wat=(g-n)/(g+n+1)>0.0
        res.append([float(wat.mean()),day,it["properties"]["datetime"],a["visual"]["href"],it["properties"]["eo:cloud_cover"]])
    except Exception as e: print(e)
res.sort(); json.dump(res,open(out+"/index.json","w"),indent=1); print(len(res))
pick=[res[int(i)] for i in np.linspace(0,len(res)-1,min(36,len(res)))]
for i,x in enumerate(pick): Image.fromarray(np.moveaxis(rd(x[3]),0,-1)).save(f"{out}/s{i:02d}_{x[1]}.jpg",quality=92)
