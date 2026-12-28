"""Opening shot: real Mumbai flamingos above, a real E5 bullet train in a real bored tunnel below (photo composite, not to scale).
make_train() cuts the train out once; Hook(W, H).frame(q, t) draws one picture (q = 0..1 progress of the train)."""
import math, os, sys
import cv2
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
VPD = np.array([62.0, 208.0])                         # vanishing point of the train photo, in cut-out pixels
FLOOR = 987.0                                         # how far the rails are below it at the nose
LAMPS = ((662, 177), (693, 177), (724, 177), (755, 177))
OUT = [(62, 206), (100, 192), (130, 183), (170, 171), (210, 159), (240, 147), (262, 134), (285, 118), (310, 106), (350, 98), (420, 92), (480, 92), (540, 96), (600, 102), (650, 109), (700, 123), (740, 135), (780, 151), (815, 170), (845, 194), (880, 230),
       (910, 266), (930, 290), (960, 310), (1000, 335), (1050, 362), (1090, 382), (1120, 388), (1180, 408), (1250, 437), (1330, 468), (1400, 497), (1470, 527), (1530, 552), (1600, 590), (1660, 630), (1720, 672), (1780, 725), (1820, 770), (1845, 815),
       (1855, 850), (1850, 890), (1822, 950), (1790, 1000), (1740, 1050), (1680, 1090), (1600, 1125), (1540, 1138), (1450, 1143), (1395, 1155), (1370, 1180), (1310, 1195), (1250, 1195), (1180, 1190), (1110, 1176), (1050, 1155), (990, 1124), (940, 1090),
       (880, 1030), (835, 985), (790, 935), (740, 880), (700, 838), (650, 788), (560, 693), (490, 620), (420, 546), (350, 476), (265, 393), (200, 328), (140, 272), (100, 238), (62, 211)]


def make_train(src):
    """E5 in Ueno's underground station: cut out, the red tail lamps switched to white headlights, darker towards the tail"""
    im = cv2.imread(src)[500:2350, 550:3350]; im = cv2.resize(im, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
    im = cv2.bilateralFilter(im, 5, 14, 3); a = np.zeros((h, w), np.uint8); cv2.fillPoly(a, [np.array(OUT, np.int32) * 16], 255, cv2.LINE_AA, 4)
    q = np.clip((cv2.GaussianBlur(a, (0, 0), 5).astype(np.float32) - 136) * 7 + 128, 0, 255).astype(np.uint8); q[:, :330] = a[:, :330]; a = cv2.GaussianBlur(cv2.erode(q, np.ones((3, 3), np.uint8)), (0, 0), .8)
    for x in (634, 784):                                          # red lamp → dark glass
        b = im[163:194, x - 22:x + 22].astype(np.float32); g = b[..., :1] * .6; k = np.clip((b[..., 2:] - b[..., :1] - 25) / 40, 0, 1); im[163:194, x - 22:x + 22] = (b * (1 - k) + g * k).astype(np.uint8)
    for x, y in LAMPS: cv2.ellipse(im, (x * 16, y * 16), (9 * 16, 5 * 16), 0, 0, 360, (250, 254, 255), -1, cv2.LINE_AA, 4)
    X = np.arange(w)[None, :, None] / w; f = np.clip(.42 + 1.5 * X, .42, 1.0); f = np.where(X > .30, np.maximum(f, .87), f); o = im.astype(np.float32) * f * np.array([1.03, 1.0, .97])
    o = np.clip(o * (a[..., None] / 255.), 0, 255).astype(np.uint8); cv2.imwrite(os.path.join(A, "train.png"), np.dstack([o, a]))
    chk = (im * .35).astype(np.uint8); chk[a > 128] = im[a > 128]; cv2.imwrite("/tmp/w/cut.jpg", chk)


def crop(src, w, h, cx=.5, cy=.5):
    im = cv2.imread(src); s = max(w / im.shape[1], h / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    x = int((im.shape[1] - w) * cx); y = int((im.shape[0] - h) * cy); return im[y:y + h, x:x + w].copy()


def noise(w, h, cells, seed, sx=1.0):
    r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); a = 1.0
    for i in range(5):
        c = cells * 2 ** i; o += a * cv2.resize(r.random((max(2, int(c * h / w)), max(2, int(c * sx))), np.float32), (w, h), interpolation=cv2.INTER_CUBIC); a *= .55
    return (o - o.min()) / (o.max() - o.min())


class Hook:
    def __init__(s, W, H, water, bed, M, R, ph, pcx=.5):
        """water = y of the water surface, bed = y of the creek bed, M/R = the tunnel mouth, ph = height of the bird photo"""
        s.W, s.H, s.R, s.M = W, H, R, np.array(M, float); s.water, s.bed = water, bed
        s.VP = s.M + np.array([-.86 * R, -.40 * R])
        tr = cv2.imread(os.path.join(A, "train.png"), cv2.IMREAD_UNCHANGED); s.vt = VPD; s.k0 = .92 * R / FLOOR
        th, tw = tr.shape[0] // 4, tr.shape[1] // 4; gx, gy = np.meshgrid(np.arange(tw, dtype=np.float32) * 4 - VPD[0], np.arange(th, dtype=np.float32) * 4 - VPD[1]); s.dep = np.log(np.maximum(np.maximum(gx / 1793, gy / FLOOR), .02))
        s.train = tr; s.plate = s.back(ph, pcx); s.tun, s.S, s.mask = s.tunnel()
        s.slab = int(s.VP[1] + .92 * R + 1); s.small = cv2.resize(s.S, (W // 4, H // 4))

    def back(s, ph, pcx):
        W, H, water, bed = s.W, s.H, s.water, s.bed; p = np.zeros((H, W, 3), np.uint8)
        b = crop(os.path.join(A, "flamingos.jpg"), W, max(ph, water), pcx, 1.0); p[:water] = b[b.shape[0] - water:]
        # water cut open
        yy = np.arange(H)[:, None].astype(np.float32); n = noise(W, H, 5, 3); d = np.clip((yy - water) / (bed - water + 40), 0, 1)
        top, bot = np.array([128, 112, 74.]), np.array([46, 50, 34.]); wa = top * (1 - d[..., None]) + bot * d[..., None]; wa = np.repeat(wa, W, 1) if wa.shape[1] == 1 else wa
        rays = np.clip(noise(W, 8, 14, 9)[4], 0, 1); sh = np.tile(rays, (H, 1)).astype(np.float32); XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        sh = cv2.remap(sh, XX + (YY - water) * .5, YY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); wa = wa * (.72 + .7 * sh * (1 - d))[..., None]
        # soil: a real rock/shotcrete photo, tinted, with soft layers
        so = cv2.rotate(crop(os.path.join(A, "soil.jpg"), H, W * 2), cv2.ROTATE_90_CLOCKWISE); so = cv2.GaussianBlur(cv2.resize(so, (W, H), interpolation=cv2.INTER_AREA), (0, 0), 1.0).astype(np.float32); g = so.mean(2); g = (g - cv2.GaussianBlur(g, (0, 0), 60)) / 60
        warp = (noise(W, H, 3, 5) - .5) * 90; lay = (YY + warp - bed) / (H - bed); st = np.zeros((H, W, 3), np.float32)
        cols = [(0, (40, 50, 62)), (.10, (46, 60, 78)), (.24, (54, 76, 104)), (.50, (44, 62, 88)), (.75, (36, 50, 70)), (1.1, (24, 34, 48))]
        for c in range(3): st[..., c] = np.interp(lay, [q for q, _ in cols], [v[c] for _, v in cols])
        band = np.interp((lay * 9 + n * 1.2) % 1, [0, .06, .5, .94, 1], [0, .9, .5, .2, 0]); st *= (1 + .34 * g + .34 * (band - .45))[..., None]
        edge = bed + (noise(W, 4, 6, 12)[2] - .5) * 46; a = np.clip((YY - edge[None]) / 5 + .5, 0, 1)[..., None]; lip = np.exp(-((YY - edge[None]) / 10) ** 2)[..., None]
        low = wa * (1 - a) + st * a + lip * 16; a2 = np.clip((YY - water) / 2 + .5, 0, 1)[..., None]; out = p * (1 - a2) + low * a2
        ln = np.exp(-((YY - water - 1) / 3.2) ** 2)[..., None]; out = out * (1 - .75 * ln) + np.array([246, 236, 214]) * .75 * ln
        pf = p.astype(np.float32); s.wm = cv2.GaussianBlur(cv2.erode(((pf[..., 0] > pf[..., 2] * 1.02) * 255).astype(np.uint8), np.ones((7, 7), np.uint8)), (0, 0), 4)
        # shadow round the mouth and to the corners
        r = np.hypot(XX - s.M[0], YY - s.M[1]) / s.R; out *= np.where(YY > bed, 1 - .5 * np.exp(-np.clip(r - 1.05, 0, 9) * 5), 1)[..., None]
        top = np.clip(1 - YY / (water * .72), 0, 1)[..., None]; out *= 1 - .42 * top; dn = np.clip((YY - H * .80) / (H * .2), 0, 1)[..., None]; out *= 1 - .55 * dn
        return np.clip(out, 0, 255).astype(np.uint8)

    def tunnel(s):
        """the real tunnel photo as a cylinder: every pixel of the mouth finds its ring (S = size of the ring seen there) and its angle"""
        W, H = s.W, s.H; ph = cv2.imread(os.path.join(A, "tunnel.jpg")); hh, ww = ph.shape[:2]; pv = np.array([.5795, .620]) * [ww, hh]; Rp = .62 * hh
        XX, YY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); px, py = XX - s.VP[0], YY - s.VP[1]; e = s.M - s.VP
        a = s.R ** 2 - e @ e; b = px * e[0] + py * e[1]; c = px * px + py * py; S = (-b + np.sqrt(np.maximum(b * b + a * c, 0))) / a      # |p - S e| = S R
        ux, uy = (px / np.maximum(S, 1e-4) - e[0]) / s.R, (py / np.maximum(S, 1e-4) - e[1]) / s.R
        t = cv2.remap(ph, (pv[0] + ux * S * Rp).astype(np.float32), (pv[1] + uy * S * Rp).astype(np.float32), cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        t = 255 * (t / 255) ** .86 * np.array([.96, 1.0, 1.02])
        # floor slab with two tracks, in the same perspective
        fy = .92 * s.R; z = fy / np.maximum(py, .5); fx = px * z; half = math.sqrt(s.R ** 2 - (fy - e[1]) ** 2); aw = np.maximum(z / s.R * .9, 1e-4)
        def box(u, w): return np.clip((w - np.abs(u)) / aw + .5, 0, 1)
        on = box((fx - e[0]) / s.R, half / s.R) * (py > 1) * (py <= fy); sl = 1 / np.maximum(z, 1); fl = np.zeros((H, W, 3), np.float32) + np.array([88, 96, 98.]) * (.9 + .25 * noise(W, H, 40, 21))[..., None]
        for c0 in (1.24, .50):
            u = fx / s.R - c0; fl *= (1 - .34 * box(u, .22))[..., None]
            for g in (-.125, .125): q = box(u - g, .011)[..., None]; fl = fl * (1 - q) + np.array([168, 178, 184.]) * q
        fl *= (.25 + .75 * sl)[..., None]; t = t * (1 - on[..., None]) + fl * on[..., None]
        fc = np.clip(py - fy + .5, 0, 1)[..., None]; t = t * (1 - fc) + np.array([84, 90, 94.]) * (.88 + .24 * noise(W, H, 50, 22))[..., None] * fc
        t *= (np.clip(.26 + .40 * S, .16, .62))[..., None]
        r = np.hypot(XX - s.M[0], YY - s.M[1]); m = np.clip((s.R - r) + .5, 0, 1)
        # the concrete ring, cut face
        k = .062; ring = np.clip(s.R * (1 + k) - r + .5, 0, 1); ang = np.arctan2(YY - s.M[1], XX - s.M[0]); li = .80 - .22 * np.sin(ang + .5); con = np.array([176, 184, 186.]) * li[..., None] * (.9 + .2 * noise(W, H, 60, 8))[..., None]
        j = np.abs(((ang * 9 / (2 * math.pi) + .3) % 1) - .5) > .492; con[j] *= .45; con *= (1 - .35 * np.exp(-((r - s.R) / 5) ** 2))[..., None]
        p = s.plate.astype(np.float32); rr = ring[..., None]; mm = m[..., None]; o = p * (1 - rr) + con * rr; s.plate = np.clip(o, 0, 255).astype(np.uint8)
        return np.clip(t, 0, 255).astype(np.uint8), S.astype(np.float32), (m * 255).astype(np.uint8)

    def frame(s, z, t):
        """z = size of the train at its nose (1 = at the mouth, >1 = in front of it)"""
        W, H = s.W, s.H; p = s.plate.copy()
        # moving water under the birds
        y0 = int(s.water * .80); h = s.water - y0; yy = np.arange(h, dtype=np.float32)[:, None]; xx = np.arange(W, dtype=np.float32)[None]; amp = (yy / h) * 2.6
        k = amp * (s.wm[y0:s.water].astype(np.float32) / 255); mx = np.clip(xx + k * np.sin(yy * .35 - t * 4.2 + xx * .012), 0, W - 1); my = np.minimum(yy + y0 + k * .6 * np.sin(yy * .22 + t * 3.1 + xx * .02), s.water - 3)
        p[y0:s.water] = cv2.remap(s.plate, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR)
        # headlights run along the wall just in front of the nose
        S = s.small; L = np.clip(np.exp(-np.abs(np.log(np.maximum(S, 1e-3) / (z * 1.25))) * 1.5), 0, 1); L = cv2.resize(L, (W, H)); lit = cv2.addWeighted(s.tun, 1.0, cv2.multiply(s.tun, cv2.merge([cv2.convertScaleAbs(L, alpha=255)] * 3), scale=1 / 255), .95, 0); lit[s.slab:] = s.tun[s.slab:]
        k = s.k0 * z
        # tunnel lamps slide along the body from the nose to the tail: this is what makes it feel fast
        g = np.cos(s.dep * 7.5 + t * 9.0) * .5 + .5; g = cv2.resize((np.clip(.74 + .42 * g ** 2, 0, 1.2) * 200).astype(np.uint8), (s.train.shape[1], s.train.shape[0])); body = s.train.copy(); body[..., :3] = cv2.multiply(s.train[..., :3], cv2.merge([g] * 3), scale=1 / 200)
        Mx = np.float32([[k, 0, s.VP[0] - k * s.vt[0]], [0, k, s.VP[1] - k * s.vt[1]]]); tr = cv2.warpAffine(body, Mx, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR); a = tr[..., 3]
        sh = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), max(1.5, 7 * z)), (W, H)); sh = cv2.warpAffine(sh, np.float32([[1, 0, -14 * z], [0, 1, 20 * z]]), (W, H))
        def dark(x): return cv2.multiply(x, cv2.merge([cv2.subtract(255, cv2.convertScaleAbs(sh, alpha=.72))] * 3), scale=1 / 255)
        lit = dark(lit); m = cv2.merge([s.mask] * 3); inv = cv2.bitwise_not(m)
        out = cv2.add(cv2.multiply(p if z < 1 else dark(p), inv, scale=1 / 255), cv2.multiply(lit, m, scale=1 / 255))
        ta = a if z >= 1.0 else cv2.multiply(a, s.mask, scale=1 / 255); c = tr[..., :3] if z >= 1.0 else cv2.multiply(tr[..., :3], m, scale=1 / 255)
        out = cv2.add(cv2.multiply(out, cv2.merge([cv2.bitwise_not(ta)] * 3), scale=1 / 255), c)
        # glow of the real headlights (they are on in the photo)
        gl = np.zeros((H // 4, W // 4, 3), np.uint8)
        for hx, hy in LAMPS:
            x, y = s.VP + (np.array([hx, hy]) - s.vt) * k; cv2.circle(gl, (int(x * 4), int(y * 4)), int(max(1.0, 9 * k / 4) * 16), (225, 246, 255), -1, cv2.LINE_AA, 4)
        g = cv2.addWeighted(cv2.GaussianBlur(gl, (0, 0), 5 * z + 1), 1.5, cv2.GaussianBlur(gl, (0, 0), 26 * z + 2), 5.0, 0); g = cv2.resize(cv2.add(g, gl), (W, H)); return cv2.add(out, g)


if __name__ == "__main__":
    make_train(sys.argv[1])
