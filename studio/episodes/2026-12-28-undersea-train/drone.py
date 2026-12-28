"""Opening as one drone take: full-screen chase in front of the train → out of the tunnel → up through the sea → out of the water to the flamingos.
The tunnel is a real cylinder: the photo's wall is unrolled once (angle × depth) and re-projected for every camera position."""
import math, os, sys
import cv2
import numpy as np
from hookshot import A, FLOOR, LAMPS, VPD, Hook, noise

R0 = 400.0; EX, EY = .86 * R0, .40 * R0; FY = .92 * R0        # tunnel in pixels at s = 1, seen from the vanishing point
DP = 1.6                                                      # depth of wall in the photo, then mirrored
DEEP = 1537                                                   # extra height of the sea (the creek is shallow in reality: 'not to scale')


class Drone:
    def __init__(s, W, H):
        s.SW, s.SH = W, H; W, H = 1080, 1920; s.W, s.H = W, H; s.hook = Hook(W, H, 800, 890, (500, 1350), 400, 840); s.pl = s.hook.plate; s.pv = np.array([500 - EX, 1350 - EY]); s.bird = cv2.imread(os.path.join(A, 'flamingos.jpg')); s.bs = max(W / s.bird.shape[1], 840 / s.bird.shape[0]); s.wm = s.hook.wm
        # plate: slab front inside the mouth
        yy, xx = np.mgrid[0:H, 0:W]; ins = (np.hypot(xx - 500, yy - 1350) < 401) & (yy > s.pv[1] + FY - 1); s.pl[ins] = (np.array([84, 90, 94.]) * (.88 + .24 * noise(W, H, 50, 22))[..., None]).clip(0, 255).astype(np.uint8)[ins]
        # the sea between the birds and the ground: a real underwater photo, from the sand up to the sunlight
        tall = np.zeros((H + DEEP, W, 3), np.uint8); tall[:800] = s.pl[:800]; tall[800 + DEEP:] = s.pl[800:]; sea = cv2.imread(os.path.join(A, 'sea.jpg')); h = 90 + DEEP + 40; sea = cv2.resize(sea, (W, h), interpolation=cv2.INTER_AREA)
        ed = 890 + DEEP + (noise(W, 4, 6, 12)[2] - .5) * 46; Y = np.arange(800, 800 + h)[:, None]; a = np.clip((ed[None] - Y) / 3 + .5, 0, 1)[..., None]; sh = 1 - .45 * np.clip((Y - ed[None] + 60) / 60, 0, 1)[..., None]
        tall[800:800 + h] = (sea * sh * a + tall[800:800 + h] * (1 - a)).astype(np.uint8); s.pl = tall; s.pv[1] += DEEP
        s.ray = np.clip(noise(1024, 8, 10, 9)[4] * 1.6 - .5, 0, 1); m0 = s.hook.M.copy(); s.hook.M = np.array([-9000., -9000.]); so = s.hook.back(840, .5); s.hook.M = m0; pad = tall.copy(); a = np.clip((np.arange(H + DEEP)[:, None] - ed[None] - 4) / 3, 0, 1)[..., None]
        soil = np.zeros_like(tall); soil[800 + DEEP:] = so[800:]; pad = (pad * (1 - a) + soil * a).astype(np.uint8); p3 = cv2.copyMakeBorder(pad, 0, 200, 300, 300, cv2.BORDER_REFLECT); p3[:H + DEEP, 300:300 + W] = s.pl; s.pl = p3      # no second tunnel at the sides
        s.walls(); s.floor(); s.tr = s.hook.train; h, w = s.tr.shape[:2]; acc = np.zeros((h, w, 4), np.float32); f = np.geomspace(.55, 1.75, 28)      # the passing coaches: every pixel smeared along the direction of travel
        for k in f: acc += cv2.warpAffine(s.tr, np.float32([[k, 0, VPD[0] * (1 - k)], [0, k, VPD[1] * (1 - k)]]), (w, h))
        a = np.maximum(acc[..., 3:], 1); acc = acc[..., :3] / a * 255; al = s.tr[..., 3:].astype(np.float32); s.stk = np.dstack([(acc * al / 255).clip(0, 255), al]).astype(np.uint8); s.dep = s.hook.dep; s.gx, s.gy = np.meshgrid(np.arange(0, s.SW + 2, 2, dtype=np.float32), np.arange(0, s.SH + 2, 2, dtype=np.float32))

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

    def outside(s, wx, wy, sc, t, up, mix, M8):
        """ground, sea (moving, with sun rays) and the birds' photo in full quality; wx, wy = plate coordinates"""
        d = np.clip((wy - 800) / DEEP, 0, 1); ins = ((wy > 800) & (wy < 800 + DEEP + 40)).astype(np.float32); am = 5 * ins * (1.3 - d)
        o = cv2.remap(s.pl, up(wx + 300 + am * np.sin(wy * .021 - t * 2.6 + wx * .006)), up(wy + am * .8 * np.sin(wx * .017 + t * 2.1)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if ins.any():                                                 # rays fan out from the sun in the photo
            u = (np.arctan2(wx - 545, wy - 700) * 300 + 512).astype(np.float32); g = cv2.remap(s.ray[None].astype(np.float32), (u + t * 26) % 1023, np.zeros_like(u), cv2.INTER_LINEAR) * cv2.remap(s.ray[None].astype(np.float32), (u * 1.7 - t * 34) % 1023, np.zeros_like(u), cv2.INTER_LINEAR)
            g = np.clip(g * 120 * ins * (1 - d) * np.clip((wy - 800) / 260, 0, 1), 0, 90); g = np.clip(cv2.resize(cv2.GaussianBlur(g.astype(np.float32), (0, 0), 3), (s.SW + 2, s.SH + 2))[:s.SH, :s.SW], 0, 255); o = cv2.add(o, cv2.merge([(g * .95).astype(np.uint8), g.astype(np.uint8), (g * .72).astype(np.uint8)]))
        if wy.min() < 800:
            k = s.bs; x0 = (s.bird.shape[1] * k - 1080) / 2; w = cv2.remap(s.wm, np.clip(wx, 0, s.W - 1).astype(np.float32), np.clip(wy, 0, 795).astype(np.float32), cv2.INTER_LINEAR).astype(np.float32) / 255; q = np.clip((wy - 560) / 240, 0, 1); am = w * (.4 + 2.4 * q) * (wy > 540)
            X = (wx + x0 + am * np.sin(wy * .35 - t * 4.2 + wx * .012)) / k; Y = (np.minimum(wy, 799) + s.bird.shape[0] * k - 800 + am * .6 * np.sin(wy * .22 + t * 3.1 + wx * .02)) / k
            b = cv2.remap(s.bird, up(X), up(np.minimum(Y, s.bird.shape[0] - 3)), cv2.INTER_AREA if sc * k < .7 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); sh = np.clip(1.06 - .34 * np.clip(1 - wy / 560, 0, 1), 0, 1); b = cv2.multiply(b, cv2.merge([M8(sh)] * 3), scale=1 / 255)
            o = mix(o, b, M8(np.clip((800 - wy) * sc / 3 + .5, 0, 1))); g = np.exp(-((wy - 800) * sc / 9) ** 2) * .8; o = mix(o, np.full_like(o, (250, 246, 236)), M8(g))
        return o

    def world(s, t, vx, vy, sm, z, roll=0.0, zoom=1.0, run=4.6):
        """(vx, vy) = vanishing point on screen, sm = how big the mouth is (large = we are inside), z = size of the train, roll in degrees"""
        W, H = s.SW, s.SH; c, q = math.cos(math.radians(roll)), math.sin(math.radians(roll)); X, Y = (s.gx - vx) / zoom, (s.gy - vy) / zoom; px, py = c * X + q * Y, -q * X + c * Y
        a = R0 * R0 - EX * EX - EY * EY; b = px * EX + py * EY; S = (-b + np.sqrt(np.maximum(b * b + a * (px * px + py * py), 0))) / a; S = np.maximum(S, 5e-3)
        th = np.arctan2((py / S - EY), (px / S - EX)); u = ((th - np.pi / 2) / (2 * np.pi)) % 1.0; up = lambda m: cv2.resize(m.astype(np.float32), (W + 2, H + 2), interpolation=cv2.INTER_LINEAR)[:H, :W]
        dv = -run * t; n = s.n; wm, hm = s.wall.shape[1], s.wall.shape[0]; depth = 1 / S
        o = cv2.remap(s.wall, up(u * wm), up((depth + dv) / s.per * n + 200 * n), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        sf = np.maximum(py / FY, 1e-3); lat = px / sf / R0; half = math.sqrt(R0 ** 2 - (FY - EY) ** 2); fm = np.clip((half - np.abs(lat * R0 - EX)) * sf * zoom + .5, 0, 1) * (py > .5)
        fl = cv2.remap(s.flo, up((lat + .6) / 3 * s.flo.shape[1]), up((np.minimum(1 / sf, 200) + dv) / s.per * n + 200 * n), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        M8 = lambda m: cv2.convertScaleAbs(up(m), alpha=255); mix = lambda p, r_, m: cv2.add(cv2.multiply(p, cv2.merge([cv2.bitwise_not(m)] * 3), scale=1 / 255), cv2.multiply(r_, cv2.merge([m] * 3), scale=1 / 255)); o = mix(o, fl, M8(fm))
        sd = np.where(fm > .5, sf, S); li = np.clip(.16 + .52 * np.clip(sd, 0, 1.6), 0, .95) + .55 * np.exp(-np.abs(np.log(sd / (max(z, .25) * 1.3))) * 1.5); o = cv2.multiply(o, cv2.merge([cv2.convertScaleAbs(up(np.clip(li, 0, 1.45)), alpha=170)] * 3), scale=1 / 170)
        no = z < .02; z = max(z, .02); k = .92 * R0 / FLOOR * z * zoom; Mx = np.float32([[k * c, -k * q, vx - k * (c * VPD[0] - q * VPD[1])], [k * q, k * c, vy - k * (q * VPD[0] + c * VPD[1])]])
        g = np.cos(s.dep * 7.5 + t * 26) * .5 + .5; g = cv2.resize((np.clip(.74 + .46 * g ** 2, 0, 1.2) * 200).astype(np.uint8), (s.tr.shape[1], s.tr.shape[0])); e = min(max((z - 1.95) / 1.3, 0), 1); e = e * e * (3 - 2 * e); body = cv2.addWeighted(s.tr, 1 - e, s.stk, e, 0); body[..., :3] = cv2.multiply(body[..., :3], cv2.merge([g] * 3), scale=1 / 200)
        tr = cv2.warpAffine(body, Mx, (W, H), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); al = tr[..., 3]
        if no: tr = np.zeros_like(tr); al = tr[..., 3].copy()
        sh = cv2.resize(cv2.GaussianBlur(cv2.resize(al, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 8), (W, H)); sh = cv2.warpAffine(sh, np.float32([[1, 0, -26], [0, 1, 30]]), (W, H)); o = cv2.multiply(o, cv2.merge([cv2.subtract(255, cv2.convertScaleAbs(sh, alpha=.75))] * 3), scale=1 / 255)
        dm = (R0 - np.hypot(px / sm - EX, py / sm - EY)) * sm * zoom
        if dm.min() < 1 or (py.max() / sm > FY):                      # part of the outside is in the picture
            inn = np.minimum(np.clip(dm + .5, 0, 1), np.clip((FY - py / sm) * sm * zoom + .5, 0, 1)); pl = s.outside(px / sm + s.pv[0], py / sm + s.pv[1], sm * zoom, t, up, mix, M8); pl = cv2.convertScaleAbs(pl, alpha=min(1.0, .35 + .65 / sm)); o = mix(pl, o, M8(inn))
            if z < sm: al = cv2.multiply(al, M8(inn), scale=1 / 255); tr = tr.copy(); tr[..., :3] = cv2.multiply(tr[..., :3], cv2.merge([M8(inn)] * 3), scale=1 / 255)
        o = cv2.add(cv2.multiply(o, cv2.merge([cv2.bitwise_not(al)] * 3), scale=1 / 255), tr[..., :3])
        gl = np.zeros((H // 4, W // 4, 3), np.uint8)
        for hx, hy in (LAMPS if z < 2.6 and not no else ()):
            x, y = Mx @ np.array([hx, hy, 1.0])
            if -200 < x < W + 200 and -200 < y < H + 200: cv2.circle(gl, (int(x * 4), int(y * 4)), int(max(1.0, 9 * k / 4) * 16), (225, 246, 255), -1, cv2.LINE_AA, 4)
        g = cv2.addWeighted(cv2.GaussianBlur(gl, (0, 0), 5), 1.3, cv2.GaussianBlur(gl, (0, 0), 34), 5.0, 0); return cv2.add(o, cv2.resize(cv2.add(g, gl), (W, H)))
