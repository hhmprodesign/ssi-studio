import json,urllib.request,numpy as np,rasterio,os
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from PIL import Image
os.environ.update(AWS_NO_SIGN_REQUEST="YES",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"); B=(72.83,18.98,73.09,19.24); out="studio/_fetch/satt"; os.makedirs(out,exist_ok=True)
q={"collections":["sentinel-2-l2a"],"intersects":{"type":"Point","coordinates":[72.98,19.12]},"query":{"eo:cloud_cover":{"lt":3}},"datetime":"2023-10-01T00:00:00Z/2026-12-25T00:00:00Z","limit":100}
r=json.load(urllib.request.urlopen(urllib.request.Request("https://earth-search.aws.element84.com/v1/search",data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=90)); print(len(r["features"])); n=0; meta=[]
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as fb
for it in r["features"]:
    if n>=8: break
    try:
        with rasterio.open(it["assets"]["visual"]["href"]) as d, WarpedVRT(d,crs="EPSG:4326",transform=fb(*B,2740,2900),width=2740,height=2900,resampling=Resampling.cubic) as v: a=v.read()
        if (a.max(0)==0).mean()>.002: continue
        Image.fromarray(np.moveaxis(a[:3],0,-1)).save(f"{out}/{n}.jpg",quality=92); meta.append([n,it["properties"]["datetime"],it["properties"]["eo:cloud_cover"]]); n+=1
    except Exception as e: print(e)
json.dump(meta,open(out+"/meta.json","w")); print(meta)
