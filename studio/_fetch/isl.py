# Great Nicobar: cloud-free Sentinel-2 colour (median of many days) + Copernicus GLO-30 heights on one 15 m UTM grid
import json,time,urllib.request,numpy as np,rasterio,os,cv2
from concurrent.futures import ThreadPoolExecutor
from rasterio.warp import transform_bounds,reproject,Resampling
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
os.environ.update(AWS_NO_SIGN_REQUEST="YES",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_MAX_RETRY="5",GDAL_HTTP_RETRY_DELAY="2")
B=(93.56,6.66,94.02,7.32); CRS="EPSG:32646"; R=15; x0,y0,x1,y1=transform_bounds("EPSG:4326",CRS,*B); W,H=int((x1-x0)/R),int((y1-y0)/R); T=from_origin(x0,y1,R,R); out="studio/_fetch/isl"; os.makedirs(out,exist_ok=True); print(W,H)
def rd(u,rs):
    with rasterio.open(u) as d, WarpedVRT(d,crs=CRS,transform=T,width=W,height=H,resampling=rs) as v: return v.read(1)
F=[]
for y in range(2018,2027):
    q={"collections":["sentinel-2-l2a"],"bbox":B,"query":{"eo:cloud_cover":{"lt":45}},"datetime":f"{y}-01-01T00:00:00Z/{y}-12-28T00:00:00Z","limit":60,"sortby":[{"field":"properties.eo:cloud_cover","direction":"asc"}]}
    for k in range(7):
        try: r=json.load(urllib.request.urlopen(urllib.request.Request("https://earth-search.aws.element84.com/v1/search",data=json.dumps(q).encode(),headers={"Content-Type":"application/json"}),timeout=90)); F+=r["features"]; break
        except Exception as e: print(y,e,flush=True); time.sleep(8*(k+1))
F.sort(key=lambda f:f["properties"]["eo:cloud_cover"]); print(len(F),"scenes",[(f["id"],round(f["properties"]["eo:cloud_cover"])) for f in F[:8]],flush=True); F=F[:64]
def one(f):
    try:
        a=f["assets"]; s=rd(a["scl"]["href"],Resampling.nearest); ok=np.isin(s,(4,5,6)); 
        if ok.mean()<.08: return None
        ok=cv2.erode(ok.astype(np.uint8),np.ones((9,9),np.uint8))>0; pr=f["properties"]; off=1000 if (not pr.get("earthsearch:boa_offset_applied",False)) and float(str(pr.get("s2:processing_baseline","2.0")))>=4 else 0; veg=cv2.erode((s==4).astype(np.uint8),np.ones((9,9),np.uint8))>0
        b=np.stack([rd(a[k]["href"],Resampling.bilinear) for k in("red","green","blue","nir")]).astype(np.float32)-off; md=np.median(b[:,veg],axis=1) if veg.sum()>5000 else None; b[:,~ok]=np.nan; print(f["id"],pr.get("s2:processing_baseline"),pr.get("earthsearch:boa_offset_applied"),off,round(float(ok.mean()),2),md,flush=True); return None if md is None else (b.astype(np.float16),md)
    except Exception as e: print(f["id"],e,flush=True)
with ThreadPoolExecutor(6) as ex: S=[x for x in ex.map(one,F) if x is not None]
REF=np.median(np.stack([m for _,m in S]),0); print("used",len(S),"forest",REF)
for b,m in S: b+=(REF-m).astype(np.float16)[:,None,None]
S=[b for b,_ in S]; O=np.zeros((4,H,W),np.float32); n=np.zeros((H,W),np.uint8)
for j in range(0,H,200):
    c=np.stack([s[:,j:j+200].astype(np.float32) for s in S]); n[j:j+200]=np.isfinite(c[:,0]).sum(0); O[:,j:j+200]=np.nanpercentile(c,38,axis=0)
np.save("/tmp/o.npy",O); print("holes",float((n==0).mean()))
O=np.nan_to_num(O,nan=0); cv2.imwrite(out+"/rgb16.png",np.clip(O[[2,1,0]]*8,0,65535).astype(np.uint16).transpose(1,2,0)); cv2.imwrite(out+"/nir16.png",np.clip(O[3]*8,0,65535).astype(np.uint16)); cv2.imwrite(out+"/n.png",n)
D=np.full((H,W),-9999,np.float32)
for la in (6,7):
    for lo in (93,94):
        t=f"Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM"
        try: e=rd(f"https://copernicus-dem-30m.s3.amazonaws.com/{t}/{t}.tif",Resampling.bilinear); D=np.maximum(D,e)
        except Exception as x: print(t,x)
D=np.maximum(D,0); print("max height",D.max()); cv2.imwrite(out+"/dem16.png",np.clip(D*50,0,65535).astype(np.uint16))
json.dump(dict(x0=x0,y1=y1,res=R,W=W,H=H,crs=CRS,scenes=len(S),first=min(f["properties"]["datetime"][:10] for f in F),last=max(f["properties"]["datetime"][:10] for f in F)),open(out+"/meta.json","w"))
v=np.clip((O[[2,1,0]]/2200),0,1)**.55*255; cv2.imwrite(out+"/view.jpg",cv2.resize(v.transpose(1,2,0).astype(np.uint8),None,fx=.4,fy=.4,interpolation=cv2.INTER_AREA))
