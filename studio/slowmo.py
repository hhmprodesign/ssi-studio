"""Key pictures from blender_props.py → smooth 30 fps clip (optical flow): python slowmo.py DIR OUT.mp4 N   (N = pictures per key picture; add `flat` when the picture is one table top: exact camera move, no smearing; `mix` = a flat screen inside a room)"""
import glob, subprocess, sys
import cv2, numpy as np
d, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); F = sorted(glob.glob(d + "/f*.jpg")); I = [cv2.imread(f) for f in F]; h, w = I[0].shape[:2]; tall = h > w; W, H = (1080, 1920) if tall else (1920, 1080)
p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); G = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in I]


def put(a): a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC); p.stdin.write(cv2.addWeighted(a, 1.3, cv2.GaussianBlur(a, (0, 0), 1.6), -.3, 0).tobytes())


warp = lambda a, f, t: cv2.remap(a, xx + f[..., 0] * t, yy + f[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
MIX = "mix" in sys.argv; FLAT = "flat" in sys.argv or MIX; orb = cv2.SIFT_create(4000); KP = [orb.detectAndCompute(g, None) for g in G] if FLAT else None
C = np.float32([[0, 0], [w, 0], [w, h], [0, h]])


def homog(i, j):
    m = [a for a, b in cv2.BFMatcher().knnMatch(KP[i][1], KP[j][1], k=2) if a.distance < .7 * b.distance and np.hypot(*(np.array(KP[i][0][a.queryIdx].pt) - KP[j][0][a.trainIdx].pt)) < 90]
    return cv2.findHomography(np.float32([KP[i][0][q.queryIdx].pt for q in m]), np.float32([KP[j][0][q.trainIdx].pt for q in m]), cv2.RANSAC, 1.5)[0]


for i in range(len(I) - 1):
    put(I[i])
    if FLAT:
        Hm = homog(i, i + 1); C1 = cv2.perspectiveTransform(C[None], Hm)[0]
        if MIX: f, k = dis.calc(G[i], G[i + 1], None), dis.calc(G[i + 1], G[i], None)
        for j in range(1, n):
            t = j / n; mid = (C * (1 - t) + C1 * t).astype(np.float32); a = cv2.warpPerspective(I[i], cv2.getPerspectiveTransform(C, mid), (w, h), borderMode=cv2.BORDER_REPLICATE); b = cv2.warpPerspective(I[i + 1], cv2.getPerspectiveTransform(C1.astype(np.float32), mid), (w, h), borderMode=cv2.BORDER_REPLICATE); o = cv2.addWeighted(a, 1 - t, b, t, 0)
            if MIX:                                              # the screen follows the exact move, everything else the optical flow
                e = cv2.GaussianBlur(cv2.absdiff(a, b).max(2).astype(np.float32), (0, 0), 9); m = cv2.GaussianBlur(cv2.morphologyEx((e < 5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((25, 25), np.uint8)).astype(np.float32), (0, 0), 6)[..., None]; u, v = warp(I[i], f, -t), warp(I[i + 1], k, -(1 - t)); q = cv2.addWeighted(u, 1 - t, v, t, 0); o = (o * m + q * (1 - m)).astype(np.uint8)
            put(o)
    elif n > 1:
        f, b = dis.calc(G[i], G[i + 1], None), dis.calc(G[i + 1], G[i], None)
        for j in range(1, n): t = j / n; put(cv2.addWeighted(warp(I[i], f, -t), 1 - t, warp(I[i + 1], b, -(1 - t)), t, 0))
put(I[-1]); p.stdin.close(); p.wait(); print(out, (len(I) - 1) * n + 1)
