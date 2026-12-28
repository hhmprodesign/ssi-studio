"""Opening as one drone take (short): full-screen chase in front of the train → out of the tunnel and up through the creek → beside a flying flamingo.
The tunnel is a real cylinder: the photo's wall is unrolled once (angle × depth) and re-projected for every camera position. prep_bird() cuts the bird out once."""
import math, os, sys
import cv2
import numpy as np
from hookshot import A, FLOOR, LAMPS, VPD, Hook, noise

R0 = 400.0; EX, EY = .86 * R0, .40 * R0; FY = .92 * R0        # tunnel in pixels at s = 1, seen from the vanishing point
DP = 1.6                                                      # depth of wall in the photo, then mirrored
BOX = (1330, 850, 2660, 1720)                                 # the bird in the 3840 px photo


HULL = [(583, 378), (581, 360), (620, 340), (700, 303), (722, 290), (712, 268), (735, 255), (758, 252), (752, 230), (733, 200), (718, 80), (745, 60), (767, 85), (802, 145), (837, 195), (848, 206), (858, 212), (862, 226), (880, 234), (896, 260), (908, 277), (928, 287), (944, 272), (958, 246),
        (984, 228), (1010, 213), (1050, 218), (1068, 250), (1056, 258), (1030, 245), (1000, 248), (976, 256), (961, 282), (941, 301), (915, 301), (888, 286), (868, 277), (840, 287), (800, 296), (776, 296), (720, 320), (660, 347), (610, 373)]


def prep_bird(src):
    im = cv2.imread(src); x0, y0, x1, y1 = BOX; c = im[y0:y1, x0:x1]; f = c.astype(np.float32); bg = cv2.GaussianBlur(cv2.medianBlur(cv2.resize(im, None, fx=.05, fy=.05, interpolation=cv2.INTER_AREA), 21), (0, 0), 5); bg = cv2.resize(bg, (im.shape[1], im.shape[0]))[y0:y1, x0:x1].astype(np.float32)
    d = np.abs(f - bg).max(2); d = cv2.GaussianBlur(d, (0, 0), 1.0); a = np.clip((d - 9) / 13, 0, 1); m = (a > .5).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); k = 1 + st[1:, 4].argmax(); big = (lab == k).astype(np.uint8); cs, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); fill = np.zeros_like(big); cv2.drawContours(fill, cs, -1, 1, -1)
    al = np.maximum(a * cv2.dilate(fill, np.ones((3, 3), np.uint8)), cv2.erode(fill, np.ones((7, 7), np.uint8))); P = np.array([(2.4 * x - 1330, 2.4 * y - 82) for x, y in HULL], np.int32); q = np.zeros(al.shape, np.uint8); cv2.fillPoly(q, [P], 255); al = al * cv2.GaussianBlur(q, (0, 0), 2) / 255.
    al = np.clip((cv2.GaussianBlur(cv2.erode((al * 255).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), (0, 0), 1.0) / 255. - .12) / .8, 0, 1); cv2.imwrite(os.path.join(A, "bird.png"), np.dstack([c, (al * 255).astype(np.uint8)])); print(c.shape)


class Drone:
    def __init__(s, W, H):
        s.W, s.H = W, H; s.hook = Hook(W, H, 800, 890, (500, 1350), 400, 840); s.pl = s.hook.plate; s.pv = np.array([500 - EX, 1350 - EY])
        # plate: slab front inside the mouth
        yy, xx = np.mgrid[0:H, 0:W]; ins = (np.hypot(xx - 500, yy - 1350) < 401) & (yy > s.pv[1] + FY - 1); s.pl[ins] = (np.array([84, 90, 94.]) * (.88 + .24 * noise(W, H, 50, 22))[..., None]).clip(0, 255).astype(np.uint8)[ins]
        s.pl = cv2.copyMakeBorder(s.pl, 0, 200, 300, 300, cv2.BORDER_REFLECT)
        s.walls(); s.floor(); s.tr = s.hook.train; h, w = s.tr.shape[:2]; acc = np.zeros((h, w, 4), np.float32); f = np.geomspace(.55, 1.75, 28)      # the passing coaches: every pixel smeared along the direction of travel
        for k in f: acc += cv2.warpAffine(s.tr, np.float32([[k, 0, VPD[0] * (1 - k)], [0, k, VPD[1] * (1 - k)]]), (w, h))
        a = np.maximum(acc[..., 3:], 1); acc = acc[..., :3] / a * 255; al = s.tr[..., 3:].astype(np.float32); s.stk = np.dstack([(acc * al / 255).clip(0, 255), al]).astype(np.uint8); s.dep = s.hook.dep; s.gx, s.gy = np.meshgrid(np.arange(0, W + 2, 2, dtype=np.float32), np.arange(0, H + 2, 2, dtype=np.float32))

    def walls(s):
        ph = cv2.imread(os.path.join(A, "tunnel.jpg")); hh, ww = ph.shape[:2]; pv = (.5795 * ww, .620 * hh); Rp = .62 * hh; n, m = 640, 2304
        d = 1 + DP * (np.arange(n, dtype=np.float32) + .5)[:, None] / n; a = (np.arange(m, dtype=np.float32)[None] / m) * 2 * np.pi + np.pi / 2; r = Rp / d
        t = cv2.remap(ph, (pv[0] + np.cos(a) * r).astype(np.float32), (pv[1] + np.sin(a) * r).astype(np.float32), cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        gm = t.mean(2, keepdims=True); t = (gm + (t - gm) * .45) * np.array([1.0, 1.0, .985]); g = cv2.GaussianBlur(t.mean(2), (0, 0), 60); t = np.clip(t * (92 / np.maximum(g, 12))[..., None], 0, 255); t = np.concatenate([t, t[::-1]])       # flat light, seamless in depth: one period = 2·DP
        s.per = 2 * DP; s.n = 2 * n; v = np.arange(s.n) / s.n * s.per
        # lamps: a warm strip on both walls every 0.8 units, with their pool of light, and a ring joint
        for k in range(4):
            c = (k + .5) * .8; dv = (v - c + s.per / 2) % s.per - s.per / 2; pool = np.exp(-(dv / .20) ** 2)
            for u0 in (.30, .70):
                du = np.abs(np.arange(m) / m - u0); w = np.exp(-(du / .085) ** 2); t *= (1 + .7 * pool[:, None] * w[None])[..., None]
                on = np.clip((.075 - np.abs(dv)) / .01, 0, 1)[:, None] * np.clip((.0075 - du) / .002, 0, 1)[None]; t = t * (1 - on[..., None]) + np.array([225, 246, 255.]) * on[..., None]
            j = np.exp(-(((v - k * .8 + s.per / 2) % s.per - s.per / 2) / .008) ** 2); t *= (1 - .55 * j)[:, None, None]
        rm = t.mean((1, 2)); rm = np.maximum(cv2.blur(np.concatenate([rm, rm, rm]).reshape(-1, 1).astype(np.float32), (1, 25))[s.n:2 * s.n, 0], 1); t *= (rm.mean() / rm)[:, None, None] ** .8      # no brightness pulse as it runs by
        s.wall = s.smear(np.clip(t, 0, 255).astype(np.uint8), .055)

    def smear(s, t, d):
        k = max(1, int(d / s.per * t.shape[0])) | 1; p = np.concatenate([t[-k:], t, t[:k]]); return cv2.blur(p, (1, k))[k:-k]

    def floor(s):
        n, m = s.n, 1200; u = (np.arange(m, dtype=np.float32) / m) * 3.0 - .6; v = np.arange(n) / n * s.per; f = np.full((n, m, 3), (84, 92, 95), np.float32) * (.86 + .28 * noise(m, n, 30, 4))[..., None]
        for c0 in (1.24, .50):
            q = np.abs(u - c0); f[:, q < .22] *= .62; sl = (np.sin(v / s.per * 2 * np.pi * 26) > .2)[:, None] & (q < .185)[None]; f[sl] *= 1.45
            for g in (-.125, .125): b = np.clip((.013 - np.abs(u - c0 - g)) / .004, 0, 1)[None, :, None]; f = f * (1 - b) + np.array([190, 202, 208.]) * b
        s.flo = s.smear(np.clip(f, 0, 255).astype(np.uint8), .055)

    def world(s, t, vx, vy, sm, z, roll=0.0, zoom=1.0, run=4.6):
        """(vx, vy) = vanishing point on screen, sm = how big the mouth is (large = we are inside), z = size of the train, roll in degrees"""
        W, H = s.W, s.H; c, q = math.cos(math.radians(roll)), math.sin(math.radians(roll)); X, Y = (s.gx - vx) / zoom, (s.gy - vy) / zoom; px, py = c * X + q * Y, -q * X + c * Y
        a = R0 * R0 - EX * EX - EY * EY; b = px * EX + py * EY; S = (-b + np.sqrt(np.maximum(b * b + a * (px * px + py * py), 0))) / a; S = np.maximum(S, 5e-3)
        th = np.arctan2((py / S - EY), (px / S - EX)); u = ((th - np.pi / 2) / (2 * np.pi)) % 1.0; up = lambda m: cv2.resize(m.astype(np.float32), (W + 2, H + 2), interpolation=cv2.INTER_LINEAR)[:H, :W]
        dv = -run * t; n = s.n; wm, hm = s.wall.shape[1], s.wall.shape[0]; depth = 1 / S
        o = cv2.remap(s.wall, up(u * wm), up((depth + dv) / s.per * n + 200 * n), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        sf = np.maximum(py / FY, 1e-3); lat = px / sf / R0; half = math.sqrt(R0 ** 2 - (FY - EY) ** 2); fm = np.clip((half - np.abs(lat * R0 - EX)) * sf * zoom + .5, 0, 1) * (py > .5)
        fl = cv2.remap(s.flo, up((lat + .6) / 3 * s.flo.shape[1]), up((np.minimum(1 / sf, 200) + dv) / s.per * n + 200 * n), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        M8 = lambda m: cv2.convertScaleAbs(up(m), alpha=255); mix = lambda p, r_, m: cv2.add(cv2.multiply(p, cv2.merge([cv2.bitwise_not(m)] * 3), scale=1 / 255), cv2.multiply(r_, cv2.merge([m] * 3), scale=1 / 255)); o = mix(o, fl, M8(fm))
        sd = np.where(fm > .5, sf, S); li = np.clip(.16 + .52 * np.clip(sd, 0, 1.6), 0, .95) + .55 * np.exp(-np.abs(np.log(sd / (z * 1.3))) * 1.5); o = cv2.multiply(o, cv2.merge([cv2.convertScaleAbs(up(np.clip(li, 0, 1.45)), alpha=170)] * 3), scale=1 / 170)
        k = .92 * R0 / FLOOR * z * zoom; Mx = np.float32([[k * c, -k * q, vx - k * (c * VPD[0] - q * VPD[1])], [k * q, k * c, vy - k * (q * VPD[0] + c * VPD[1])]])
        g = np.cos(s.dep * 7.5 + t * 26) * .5 + .5; g = cv2.resize((np.clip(.74 + .46 * g ** 2, 0, 1.2) * 200).astype(np.uint8), (s.tr.shape[1], s.tr.shape[0])); e = min(max((z - 1.95) / 1.3, 0), 1); e = e * e * (3 - 2 * e); body = cv2.addWeighted(s.tr, 1 - e, s.stk, e, 0); body[..., :3] = cv2.multiply(body[..., :3], cv2.merge([g] * 3), scale=1 / 200)
        tr = cv2.warpAffine(body, Mx, (W, H), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); al = tr[..., 3]
        sh = cv2.resize(cv2.GaussianBlur(cv2.resize(al, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 8), (W, H)); sh = cv2.warpAffine(sh, np.float32([[1, 0, -26], [0, 1, 30]]), (W, H)); o = cv2.multiply(o, cv2.merge([cv2.subtract(255, cv2.convertScaleAbs(sh, alpha=.75))] * 3), scale=1 / 255)
        dm = (R0 - np.hypot(px / sm - EX, py / sm - EY)) * sm * zoom
        if dm.min() < 1 or (py.max() / sm > FY):                      # part of the outside is in the picture
            inn = np.minimum(np.clip(dm + .5, 0, 1), np.clip((FY - py / sm) * sm * zoom + .5, 0, 1)); pl = cv2.remap(s.pl, up(px / sm + s.pv[0] + 300), up(py / sm + s.pv[1]), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); pl = cv2.convertScaleAbs(pl, alpha=min(1.0, .35 + .65 / sm)); o = mix(pl, o, M8(inn))
            if z < sm: al = cv2.multiply(al, M8(inn), scale=1 / 255); tr = tr.copy(); tr[..., :3] = cv2.multiply(tr[..., :3], cv2.merge([M8(inn)] * 3), scale=1 / 255)
        o = cv2.add(cv2.multiply(o, cv2.merge([cv2.bitwise_not(al)] * 3), scale=1 / 255), tr[..., :3])
        gl = np.zeros((H // 4, W // 4, 3), np.uint8)
        for hx, hy in (LAMPS if z < 2.6 else ()):
            x, y = Mx @ np.array([hx, hy, 1.0])
            if -200 < x < W + 200 and -200 < y < H + 200: cv2.circle(gl, (int(x * 4), int(y * 4)), int(max(1.0, 9 * k / 4) * 16), (225, 246, 255), -1, cv2.LINE_AA, 4)
        g = cv2.addWeighted(cv2.GaussianBlur(gl, (0, 0), 5), 1.3, cv2.GaussianBlur(gl, (0, 0), 34), 5.0, 0); return cv2.add(o, cv2.resize(cv2.add(g, gl), (W, H)))


class Flight:
    def __init__(s, W, H):
        s.W, s.H = W, H; b = cv2.imread(os.path.join(A, "aerial.jpg")); f = b.astype(np.float32) / 255; f = np.clip((f - .16) / .62, 0, 1); f = f ** 1.12 * np.array([1.04, .99, .95]); s.bg = (np.clip(f, 0, 1) * 255).astype(np.uint8)
        g = cv2.cvtColor(cv2.cvtColor(s.bg, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); s.bg = cv2.GaussianBlur(cv2.addWeighted(s.bg, 1.28, g, -.28, 0), (0, 0), 1.6)
        a = cv2.imread(os.path.join(A, "bird.png"), cv2.IMREAD_UNCHANGED); f = a[..., :3].astype(np.float32); f = np.clip(f * 1.30 + 4, 0, 255); g = f.mean(2, keepdims=True); f = np.clip(g + (f - g) * 1.25, 0, 255) * (a[..., 3:] / 255.); s.b = np.dstack([f, a[..., 3]]).astype(np.uint8)
        h, w = a.shape[:2]; 
        def mk(d): q = np.zeros((h, w), np.uint8); cv2.fillPoly(q, [np.array([(2.4 * x - 1330, 2.4 * y - 82 + (d if y > 200 else 0)) for x, y in s.WING], np.int32)], 255); return cv2.GaussianBlur(q, (0, 0), 3)
        s.wing = cv2.multiply(s.b, cv2.merge([mk(14)] * 4), scale=1 / 255); m = mk(-16); s.body = cv2.multiply(s.b, cv2.merge([cv2.bitwise_not(m)] * 4), scale=1 / 255)
    WING = [(705, 50), (775, 50), (810, 138), (846, 203), (862, 234), (822, 243), (786, 250), (757, 259), (745, 236)]

    def bird(s, o, x, y, k, t, hz=2.3, tilt=0.0, soft=0):
        """the wing turns about the shoulder: its tip rises and falls, and gets shorter in the middle of the beat"""
        W, H = s.W, s.H; ph = (math.sin(2 * math.pi * hz * t + 1.2) + 1) / 2; up = .30 + .72 * ph; T0 = np.float32([[494, 518], [739, 475], [458, 76]]); T1 = np.float32([[494, 518], [739, 475], [458 - 170 * (1 - ph), 496 - 420 * up]]); F = np.vstack([cv2.getAffineTransform(T0, T1), [0, 0, 1]])
        y += (.5 - ph) * 26 * k; c, q = math.cos(tilt), math.sin(tilt); G = np.array([[k * c, -k * q, x - k * (c * 640 - q * 470)], [k * q, k * c, y - k * (q * 640 + c * 470)], [0, 0, 1]])
        lay = cv2.warpAffine(s.body, G[:2].astype(np.float32), (W, H), flags=cv2.INTER_AREA); wi = cv2.warpAffine(s.wing, (G @ F)[:2].astype(np.float32), (W, H), flags=cv2.INTER_AREA)
        over = lambda p, r: cv2.add(cv2.multiply(p, cv2.merge([cv2.bitwise_not(r[..., 3])] * p.shape[2]), scale=1 / 255), r[..., :p.shape[2]]); lay = over(lay, wi)
        if soft: lay = cv2.GaussianBlur(lay, (0, 0), soft)
        return over(o, lay)

    def frame(s, t):
        """t = seconds from the start of the shot"""
        W, H = s.W, s.H; h, w = s.bg.shape[:2]; k = H / h * (1.16 + .05 * t); r = 2.5 * math.sin(t * .9); cx, cy = w * (.30 + .075 * t), h * .52
        M = cv2.getRotationMatrix2D((cx, cy), r - 4, k); M[0, 2] += W / 2 - cx; M[1, 2] += H / 2 - cy; o = cv2.warpAffine(s.bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); o = cv2.convertScaleAbs(o, alpha=.86)
        for i, (x, y, k, d) in enumerate(((900, 560, .13, 70), (690, 470, .10, 50), (250, 620, .12, 60), (960, 1290, .17, 90), (130, 1380, .20, 100))): o = s.bird(o, x - 60 + d * t, y, k, t + i * .37, 2.3, -.05, 1.2)
        return s.bird(o, 515 + 22 * math.sin(t * 1.5), 930 - 14 * t, .79 + .02 * t, t, 2.1, -.06 + .02 * math.sin(t * 2))


if __name__ == "__main__":
    prep_bird(sys.argv[1])
