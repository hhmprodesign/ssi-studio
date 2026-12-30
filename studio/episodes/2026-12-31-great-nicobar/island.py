"""prep: raw satellite grid (rgb16, nir16, dem16) → assets/isl: col.jpg (land colour), sea.jpg (shallow water), shore.png (0 deep … 1 shore), land.png, dem16.png, meta.json.  usage: island.py RAWDIR"""
import sys, os, json, numpy as np, cv2
A = sys.argv[1]; O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "isl"); os.makedirs(O, exist_ok=True)
c = cv2.imread(A + "/rgb16.png", -1).astype(np.float32) / 8; ir = cv2.imread(A + "/nir16.png", -1).astype(np.float32) / 8; h = cv2.imread(A + "/dem16.png", -1).astype(np.float32) / 50; m = json.load(open(A + "/meta.json"))
bad = c.sum(2) < 30; d = (h > 1.2).astype(np.uint8); d = cv2.morphologyEx(cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(d); big = 1 + int(np.argmax(st[1:, 4])); land = np.isin(L, [i for i in range(1, n) if st[i, 4] > 400]); isle = L == big
inv = (~land).astype(np.uint8); n2, L2, s2, _ = cv2.connectedComponentsWithStats(inv); land |= np.isin(L2, [i for i in range(1, n2) if s2[i, 4] < 1500])                      # small holes
def fill(x, ok, s=(2, 6, 20, 60, 200)):
    y = x * ok[..., None]; done = ok.copy().astype(np.float32)
    for k in s:
        w = cv2.GaussianBlur(ok.astype(np.float32), (0, 0), k); v = cv2.GaussianBlur(x * ok[..., None], (0, 0), k); u = (done < .5) & (w > .02); y[u] = v[u] / w[u][:, None]; done[u] = 1
    return y
g = lambda x, hi, p: (np.clip(x / hi, 0, 1) ** p * 255).astype(np.uint8)
L_ = fill(c, land & ~bad); W_ = fill(c, ~land & ~bad)
col = g(L_, 2300, .62).astype(np.float32); hsv = cv2.cvtColor(col.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * 1.15, 0, 255); col = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR); cv2.imwrite(O + "/col.jpg", (255 * (col / 255.0) ** 1.35).astype(np.uint8), [1, 93]); sea = cv2.cvtColor(g(W_, 2300, .62), cv2.COLOR_BGR2HSV).astype(np.float32); sea[..., 1] = np.clip(sea[..., 1] * 1.55, 0, 255); cv2.imwrite(O + "/sea.jpg", cv2.cvtColor(sea.astype(np.uint8), cv2.COLOR_HSV2BGR), [1, 93])
dist = cv2.distanceTransform((~land).astype(np.uint8), cv2.DIST_L2, 5) * m["res"]; gb = W_[..., 1]; deep = np.median(gb[(dist > 4000) & ~bad]) if ((dist > 4000) & ~bad).any() else 200; shal = np.clip((gb - deep - 40) / 500, 0, 1); near = np.clip(1 - dist / 2600, 0, 1); sh = np.clip(np.maximum(shal * np.clip(near * 2.2, 0, 1), np.clip(1 - dist / 130, 0, 1)), 0, 1); cv2.imwrite(O + "/shore.png", (cv2.GaussianBlur(sh, (0, 0), 2) * 255).astype(np.uint8)); cv2.imwrite(O + "/land.png", (land * 255).astype(np.uint8)); cv2.imwrite(O + "/dem16.png", (h * 50).astype(np.uint16))
q = cv2.resize((land * 255).astype(np.uint8), None, fx=.1, fy=.1, interpolation=cv2.INTER_AREA); cv2.imwrite(O + "/near.png", np.clip(cv2.GaussianBlur(cv2.dilate(q, np.ones((9, 9), np.uint8)), (0, 0), 14).astype(float) * 1.25, 0, 255).astype(np.uint8))
y, x = np.where(isle); m.update(tip=[float(x[y > y.max() - 12].mean()), float(y.max())], mid=[float((x.min() + x.max()) / 2), float((y.min() + y.max()) / 2)]); json.dump(m, open(O + "/meta.json", "w")); print(m, "deep", deep)
