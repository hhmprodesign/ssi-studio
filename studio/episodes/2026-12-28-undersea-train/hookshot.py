"""Opening shot: real Mumbai flamingos above, a real E5 bullet train in a real bored tunnel below (photo composite, not to scale).
make_train() cuts the train out once; Hook(W, H).frame(q, t) draws one picture (q = 0..1 progress of the train)."""
import math, os, sys
import cv2
import numpy as np
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
VPD = np.array([2207.0, 414.0])                       # vanishing point of the train photo, in cut-out pixels
B = .000347                                           # turns the train a little more towards the camera (a homography, so lines stay straight)


def make_train(src):
    im = cv2.imread(src)[600:1800, 300:]              # full-size photo, train part
    im = cv2.resize(im, None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
    # the sign and its pole: copy the coach from a little further back, along the train's own perspective
    k = .885; M = np.float32([[k, 0, (1 - k) * VPD[0]], [0, k, (1 - k) * VPD[1]]])
    cl = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (1006, 443), (1112, 552), 255, -1); cv2.rectangle(m, (1050, 540), (1074, 800), 255, -1)
    m = cv2.GaussianBlur(m, (0, 0), 2)[..., None] / 255.; im = (im * (1 - m) + cl * m).astype(np.uint8)
    P = [(28, 578), (36, 556), (58, 540), (84, 534), (104, 512), (134, 488), (180, 462), (222, 436), (234, 402), (248, 350), (261, 300), (265, 245), (277, 192), (298, 152), (328, 122), (370, 97), (420, 82), (490, 73), (560, 70), (640, 72),
         (720, 79), (800, 92), (860, 104), (910, 120), (950, 132), (1000, 140), (1055, 149), (1100, 157), (1200, 182), (1300, 206), (1400, 231), (1450, 243), (1560, 265), (1700, 298), (1800, 320), (1846, 332), (1846, 522), (1700, 565), (1500, 624),
         (1300, 684), (1100, 742), (900, 800), (760, 842), (700, 858), (600, 862), (470, 856), (330, 852), (180, 828), (100, 822), (66, 790), (50, 720), (40, 650)]
    a = np.zeros((h, w), np.uint8); cv2.fillPoly(a, [np.array(P, np.int32) * 16], 255, cv2.LINE_AA, 4); q = np.clip((cv2.GaussianBlur(a, (0, 0), 7).astype(np.float32) - 140) * 7 + 128, 0, 255).astype(np.uint8); q[:, 1500:] = a[:, 1500:]; a = cv2.GaussianBlur(cv2.erode(q, np.ones((3, 3), np.uint8)), (0, 0), .9)
    # coaches repeat towards the vanishing point (each copy is the last coach, smaller)
    W2 = 2210; out = np.zeros((h, W2, 4), np.uint8); c = np.dstack([im, a]); c[:, 1842:] = 0; seg = c.copy(); seg[:, :1652] = 0; cp = []; s = 1.0
    for i in range(9):
        s *= (VPD[0] - 1840) / (VPD[0] - 1652); M = np.float32([[s, 0, (1 - s) * VPD[0]], [0, s, (1 - s) * VPD[1]]]); cp.append(cv2.warpAffine(seg, M, (W2, h), flags=cv2.INTER_AREA))
    for x in cp[::-1] + [np.pad(c, ((0, 0), (0, max(0, W2 - w)), (0, 0)))[:, :W2]]:
        k = x[..., 3:] / 255.; out[..., :3] = (out[..., :3] * (1 - k) + x[..., :3] * k).astype(np.uint8); out[..., 3] = np.maximum(out[..., 3], x[..., 3])
    # tunnel light: cooler and darker, falling off towards the tail
    X = np.arange(W2) / W2; f = np.clip(1.02 - .75 * np.clip((X - .30) / .7, 0, 1) ** .8, .16, 1)[None, :, None]; Y = np.linspace(1.04, .74, h)[:, None, None]
    lab = out[..., :3].astype(np.float32); lab = 255 * (lab / 255) ** 1.22; out[..., :3] = np.clip(lab * f * Y * np.array([1.04, 1.0, .93]), 0, 255).astype(np.uint8)
    # homography: x' = x/(1+Bx), y' about the vanishing line
    Hm = np.array([[1, 0, 0], [B * VPD[1], 1, 0], [B, 0, 1]], np.float64); w3 = int(W2 / (1 + B * W2)) + 1
    o = out.copy(); o[..., :3] = (o[..., :3] * (o[..., 3:] / 255.)).astype(np.uint8); o = cv2.warpPerspective(o, Hm, (w3, h), flags=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(A, "train.png"), o)      # premultiplied
    print(o.shape, "vp", VPD[0] / (1 + B * VPD[0]), VPD[1])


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
        s.VP = s.M + np.array([.88 * R, .06 * R]); s.T = 1.0
        tr = cv2.imread(os.path.join(A, "train.png"), cv2.IMREAD_UNCHANGED); s.vt = np.array([VPD[0] / (1 + B * VPD[0]), VPD[1]]); s.k0 = .85 * R / 670
        s.train = tr; s.plate = s.back(ph, pcx); s.tun, s.S, s.mask = s.tunnel()
        s.small = cv2.resize(s.S, (W // 4, H // 4))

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
        fy = 178 / 370 * s.R; z = fy / np.maximum(py, .5); fx = px * z; half = math.sqrt(s.R ** 2 - (fy - e[1]) ** 2); aw = np.maximum(z / s.R * .9, 1e-4)
        def box(u, w): return np.clip((w - np.abs(u)) / aw + .5, 0, 1)
        on = box((fx - e[0]) / s.R, half / s.R) * (py > 1) * (py <= fy); sl = 1 / np.maximum(z, 1); fl = np.zeros((H, W, 3), np.float32) + np.array([88, 96, 98.]) * (.9 + .25 * noise(W, H, 40, 21))[..., None]
        for c0 in (-1.20, -.52):
            u = fx / s.R - c0; fl *= (1 - .34 * box(u, .22))[..., None]
            for g in (-.125, .125): q = box(u - g, .011)[..., None]; fl = fl * (1 - q) + np.array([168, 178, 184.]) * q
        fl *= (.25 + .75 * sl)[..., None]; t = t * (1 - on[..., None]) + fl * on[..., None]
        fc = np.clip(py - fy + .5, 0, 1)[..., None]; t = t * (1 - fc) + np.array([104, 112, 116.]) * (.85 + .3 * noise(W, H, 50, 22))[..., None] * fc
        t *= (np.clip(.34 + .55 * S, .2, .9))[..., None]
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
        S = s.small; L = np.clip(np.exp(-np.abs(np.log(np.maximum(S, 1e-3) / (z * 1.25))) * 1.5), 0, 1); L = cv2.resize(L, (W, H)); lit = cv2.addWeighted(s.tun, 1.0, cv2.multiply(s.tun, cv2.merge([cv2.convertScaleAbs(L, alpha=255)] * 3), scale=1 / 255), 1.05, 0)
        k = s.k0 * z; Mx = np.float32([[k, 0, s.VP[0] - k * s.vt[0]], [0, k, s.VP[1] - k * s.vt[1]]]); tr = cv2.warpAffine(s.train, Mx, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR); a = tr[..., 3]
        sh = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), max(1.5, 7 * z)), (W, H)); sh = cv2.warpAffine(sh, np.float32([[1, 0, 10 * z], [0, 1, 26 * z]]), (W, H))
        def dark(x): return cv2.multiply(x, cv2.merge([cv2.subtract(255, cv2.convertScaleAbs(sh, alpha=.72))] * 3), scale=1 / 255)
        lit = dark(lit); m = cv2.merge([s.mask] * 3); inv = cv2.bitwise_not(m)
        out = cv2.add(cv2.multiply(p if z < 1 else dark(p), inv, scale=1 / 255), cv2.multiply(lit, m, scale=1 / 255))
        ta = a if z >= 1.0 else cv2.multiply(a, s.mask, scale=1 / 255); c = tr[..., :3] if z >= 1.0 else cv2.multiply(tr[..., :3], m, scale=1 / 255)
        out = cv2.add(cv2.multiply(out, cv2.merge([cv2.bitwise_not(ta)] * 3), scale=1 / 255), c)
        # glow of the real headlights (they are on in the photo)
        gl = np.zeros((H // 4, W // 4, 3), np.uint8)
        for hx, hy in ((463, 216), (497, 217), (530, 219), (563, 221)):
            q = np.array([hx, hy + B * VPD[1] * hx]) / (1 + B * hx); x, y = s.VP + (q - s.vt) * k; cv2.circle(gl, (int(x * 4), int(y * 4)), int(max(1.2, 13 * k / 4) * 16), (225, 246, 255), -1, cv2.LINE_AA, 4)
        g = cv2.addWeighted(cv2.GaussianBlur(gl, (0, 0), 5 * z + 1), 1.5, cv2.GaussianBlur(gl, (0, 0), 26 * z + 2), 5.0, 0); g = cv2.resize(cv2.add(g, gl), (W, H)); return cv2.add(out, g)


if __name__ == "__main__":
    make_train(sys.argv[1])
