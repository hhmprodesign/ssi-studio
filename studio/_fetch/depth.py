"""16-bit depth pictures (Depth Anything V2 Small, Apache 2.0): bright = near"""
import sys, os, numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
os.makedirs("studio/_fetch/depth", exist_ok=True); n = "depth-anything/Depth-Anything-V2-Small-hf"; P = AutoImageProcessor.from_pretrained(n); M = AutoModelForDepthEstimation.from_pretrained(n).eval()
for f in sys.argv[1:]:
    k = f.split("_")[0]; p = f"studio/_fetch/{k}/{f}.jpg"
    if not os.path.exists(p): print("no", p); continue
    im = Image.open(p).convert("RGB"); im.thumbnail((1600, 1600)); x = P(images=im, return_tensors="pt", size={"height": 1036, "width": 1036}, keep_aspect_ratio=True)
    with torch.no_grad(): d = M(**x).predicted_depth
    d = torch.nn.functional.interpolate(d[None], size=im.size[::-1], mode="bicubic")[0, 0].numpy(); d = (d - d.min()) / (d.max() - d.min()); Image.fromarray((d * 65535).astype(np.uint16)).save(f"studio/_fetch/depth/{f}.png"); print(f, im.size, flush=True)
