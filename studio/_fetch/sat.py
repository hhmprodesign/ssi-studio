# Sentinel-2 true colour around Chandipur: many clear dates → small previews + water share, to pick high / low tide
import json,urllib.request,numpy as np,rasterio,os
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from PIL import Image
os.environ.update(AWS_NO_SIGN_REQUEST="YES",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"); B=(86.96,21.36,87.16,21.50); out="studio/_fetch/sat"; os.makedirs(out,exist_ok=True)
q={"collections":["sentinel-2-l2a"],"intersects":{"type":"Point","coordinates":[87.05,21.43]},"query":{"eo:cloud_cover":{"lt":6}},"datetime":"2018-01-01T00:00:00Z/2026-12-25T00:00:00Z","limit":250}
r=json.load(urllib.request.urlopen(urllib.request.Request("https://earth-search.aws.element84.com/v1/search",data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=90)); res=[]; print(len(r["features"]))
for it in r["features"]:
    a=it["assets"]
    try:
        with rasterio.open(a["nir"]["href"]) as d:
            w=from_bounds(*transform_bounds("EPSG:4326",d.crs,*B),d.transform); n=d.read(1,window=w,out_shape=(350,500),boundless=False).astype(float)
        if (n==0).mean()>.02: continue
        res.append([float((n<1300).mean()),it["id"],it["properties"]["datetime"],a["visual"]["href"]]); print(res[-1][:3])
    except Exception as e: print(e)
res.sort(); json.dump(res,open(out+"/index.json","w"),indent=1)
for tag,L in (("low",res[:6]),("high",res[-6:])):
    for i,x in enumerate(L):
        with rasterio.open(x[3]) as d:
            w=from_bounds(*transform_bounds("EPSG:4326",d.crs,*B),d.transform); im=np.moveaxis(d.read(window=w),0,-1); Image.fromarray(im).save(f"{out}/{tag}_{i}.jpg",quality=93)
