"""Real-elevation 3D terrain flyover (25 Nov 2026) — pure numpy, no GPU.

Elevation: NOAA ETOPO1 (public domain), 1 arc-minute, 58–102°E × 4–44°N, in assets/india_etopo1.npz
(fetched once on GitHub). Colour: NASA Blue Marble (public domain, basemap-data) blended with an elevation
tint, snow on high gentle slopes, baked sun shading. Rivers are draped ON the terrain (they follow valleys and
hide behind ridges) and can grow from source to mouth with a flowing shimmer.

Renderer: column ray-casting with a y-buffer ("voxel space") + fractional depth, aerial haze, curved earth.
Camera: Cam(lon, lat, alt_km, heading_deg, pitch_deg). Heights are exaggerated by VE for drama."""
import math, os
from dataclasses import dataclass
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates, gaussian_filter, grey_erosion

HERE = os.path.dirname(os.path.abspath(__file__))
LON0, LON1, LAT0, LAT1 = 58.0, 102.0, 4.0, 44.0
TX = 120                       # texture texels per degree (0.5 arc-minute)
VE = 4.0                       # vertical exaggeration
R_EARTH = 6371.0 * 2.2      # flattened a little so the horizon sits higher in the tall frame
RW, RH = 720, 1280             # render size (upscaled 1.5x to 1080x1920)
F = RW / 2 / math.tan(math.radians(31))
SKY_TOP, SKY_HOR = np.array([18, 52, 120], np.float32), np.array([168, 204, 236], np.float32)
HAZE = np.array([178, 206, 232], np.float32)


@dataclass
class Cam:
    lon: float
    lat: float
    alt: float        # km above sea level (in exaggerated space)
    heading: float    # degrees, 0 = looking north, 90 = east
    pitch: float      # degrees looking down


# ── data ────────────────────────────────────────────────────────────────
class World:
    def __init__(self, cache):
        d = np.load(os.path.join(HERE, "assets", "india_etopo1.npz"))
        z = d["z"].astype(np.float32)[::-1]                    # row 0 = north (40°N)
        self.dem_ppd = 60.0
        self.h = np.maximum(z, 0) / 1000.0 * VE                # km, exaggerated, sea = 0
        self.zraw = z
        f = os.path.join(cache, "terrain_tex.npy")
        if os.path.exists(f):
            self.tex = np.load(f, mmap_mode=None)
        else:
            self.tex = self._build_tex(z)
            os.makedirs(cache, exist_ok=True); np.save(f, self.tex)
        self.tex_lo = np.stack([gaussian_filter(self.tex[..., c].astype(np.float32), 2.2) for c in range(3)], -1).astype(np.uint8)
        self.rivers = {}

    def _build_tex(self, z):
        import paths, mapkit as mk
        th, tw = int((LAT1 - LAT0) * TX), int((LON1 - LON0) * TX)
        zz = np.asarray(Image.fromarray(z).resize((tw, th), Image.BICUBIC), np.float32)
        zs = gaussian_filter(zz, 1.0)
        # Blue Marble crop
        bm = Image.open(paths.nasa_image("bmng.jpg")).convert("RGB"); bw, bh = bm.size
        box = ((LON0 + 180) / 360 * bw, (90 - LAT1) / 180 * bh, (LON1 + 180) / 360 * bw, (90 - LAT0) / 180 * bh)
        bmc = np.asarray(bm.resize((tw, th), Image.BICUBIC, box=box), np.float32)
        # elevation tint
        stops = [(-10, (70, 104, 58)), (200, (92, 120, 64)), (600, (128, 128, 82)), (1500, (130, 108, 78)),
                 (3000, (118, 100, 84)), (4300, (150, 128, 100)), (5200, (170, 152, 130))]
        e = np.clip(zs, -10, 5200)
        tint = np.zeros(zs.shape + (3,), np.float32)
        xs = [s[0] for s in stops]
        for c in range(3):
            tint[..., c] = np.interp(e, xs, [s[1][c] for s in stops])
        col = bmc * 0.62 + tint * 0.38
        # snow: high + not too steep, broken by noise
        gy, gx = np.gradient(zs, 1000 / TX * 1.85, 1000 / TX * 1.85 * 0.9)   # metres per metre-ish
        slope = np.hypot(gx, gy)
        rng = np.random.default_rng(4)
        noise = gaussian_filter(rng.standard_normal(zs.shape).astype(np.float32), 6) * 1400
        snow = np.clip((zs + noise - 5300) / 700, 0, 1) * np.clip(1.3 - slope * 1.6, 0, 1)
        col = col * (1 - snow[..., None]) + np.array([246, 249, 255], np.float32) * snow[..., None]
        # sun shading (sun from south-west, low) with exaggerated relief
        gy2, gx2 = np.gradient(zs * VE * 0.9, 1000 / TX * 1.85)
        nx, ny, nz = -gx2, gy2, np.ones_like(zs)       # image rows go south → flip y
        n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
        L = np.array([-0.55, -0.45, 0.70]); L /= np.linalg.norm(L)
        lam = (nx * L[0] + ny * L[1] + nz * L[2]) / n
        shade = 0.58 + 0.62 * np.clip(lam, 0, 1)
        ao = np.clip(1 + (zs - gaussian_filter(zs, 18)) / 2500, 0.75, 1.15)
        col *= (shade * ao)[..., None]
        # sea
        sea = zz < 0
        depth = np.clip(-zz / 3500, 0, 1)[..., None]
        seac = np.array([38, 118, 168], np.float32) * (1 - depth) + np.array([10, 40, 92], np.float32) * depth
        col[sea] = seac[sea]
        # lakes
        im = Image.new("L", (tw, th), 0); d = ImageDraw.Draw(im)
        for _, g in mk.LAKES:
            for p in mk.polys(g):
                if p.bounds[2] < LON0 or p.bounds[0] > LON1 or p.bounds[3] < LAT0 or p.bounds[1] > LAT1:
                    continue
                d.polygon([((x - LON0) * TX, (LAT1 - y) * TX) for x, y in p.exterior.coords], fill=255)
        lm = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255
        col = col * (1 - lm) + np.array([40, 150, 210], np.float32) * lm
        # India stands out: neighbours slightly dimmed + desaturated (official boundary)
        im = Image.new("L", (tw, th), 0); d = ImageDraw.Draw(im)
        for p in mk.polys(mk.BYNAME["India"]):
            d.polygon([((x - LON0) * TX, (LAT1 - y) * TX) for x, y in p.exterior.coords], fill=255)
        ind = np.asarray(im.filter(ImageFilter.GaussianBlur(2)), np.float32)[..., None] / 255
        self_ind = ind
        land = (~sea)[..., None].astype(np.float32)
        grey = col.mean(-1, keepdims=True)
        other = (col * 0.6 + grey * 0.4) * 0.86
        warm = col * np.array([1.06, 1.03, 0.94], np.float32)
        col = col * (1 - land) + land * (other * (1 - ind) + warm * ind)
        # borders: thin light lines, India's official boundary brighter
        bl = Image.new("L", (tw, th), 0); d = ImageDraw.Draw(bl)
        for name, _, g in mk.COUNTRIES:
            for p in mk.polys(g):
                b = p.bounds
                if b[2] < LON0 or b[0] > LON1 or b[3] < LAT0 or b[1] > LAT1:
                    continue
                pts = [((x - LON0) * TX, (LAT1 - y) * TX) for x, y in p.exterior.coords]
                d.line(pts, fill=255 if name == "India" else 140, width=2)
        bm_ = np.asarray(bl.filter(ImageFilter.GaussianBlur(0.8)), np.float32)[..., None] / 255
        col = col * (1 - 0.4 * bm_) + np.array([255, 226, 150], np.float32) * 0.4 * bm_
        return np.clip(col, 0, 255).astype(np.uint8)

    # rivers draped on the terrain
    def add_river(self, key, pts_lonlat, color, core_w=5, glow_s=7):
        xs = np.array([(x - LON0) * TX for x, _ in pts_lonlat]); ys = np.array([(LAT1 - y) * TX for _, y in pts_lonlat])
        seg = np.hypot(np.diff(xs), np.diff(ys)); cum = np.concatenate([[0], np.cumsum(seg)]); cum /= cum[-1]
        pad = 40
        c0, r0 = int(xs.min()) - pad, int(ys.min()) - pad
        w, h = int(xs.max()) + pad - c0, int(ys.max()) + pad - r0
        fr = Image.new("F", (w, h), 9.0); dfr = ImageDraw.Draw(fr)
        cov = Image.new("L", (w * 2, h * 2), 0); dcv = ImageDraw.Draw(cov)
        for i in range(len(xs) - 1):
            a, b = (xs[i] - c0, ys[i] - r0), (xs[i + 1] - c0, ys[i + 1] - r0)
            dfr.line([a, b], fill=float(cum[i + 1]), width=core_w + 8)
            dcv.line([(a[0] * 2, a[1] * 2), (b[0] * 2, b[1] * 2)], fill=255, width=core_w * 2)
            r = core_w
            dcv.ellipse((b[0] * 2 - r, b[1] * 2 - r, b[0] * 2 + r, b[1] * 2 + r), fill=255)
        frac = np.asarray(fr, np.float32)
        frac = grey_erosion(frac, size=(glow_s * 4 + 1, glow_s * 4 + 1))
        core = np.asarray(cov.resize((w, h), Image.BILINEAR), np.float32) / 255
        glow = gaussian_filter(core, glow_s)
        glow /= max(glow.max(), 1e-6)
        self.rivers[key] = dict(r0=r0, c0=c0, frac=frac.astype(np.float16), core=core.astype(np.float16),
                                glow=glow.astype(np.float16), color=np.array(color, np.float32),
                                lon=np.array([p[0] for p in pts_lonlat]), lat=np.array([p[1] for p in pts_lonlat]), cum=cum)

    def river_point(self, key, frac):
        r = self.rivers[key]; frac = min(max(frac, 0), 1)
        return float(np.interp(frac, r["cum"], r["lon"])), float(np.interp(frac, r["cum"], r["lat"]))

    def height_at(self, lon, lat):
        r = (LAT1 - np.asarray(lat)) * self.dem_ppd; c = (np.asarray(lon) - LON0) * self.dem_ppd
        return map_coordinates(self.h, [np.ravel(r), np.ravel(c)], order=1, mode="nearest").reshape(np.shape(lon))


# ── camera geometry ─────────────────────────────────────────────────────
def _kx(lat):
    return 111.32 * math.cos(math.radians(lat))


def project(world, cam, lon, lat, elev=None):
    """(lon, lat[, exaggerated height km]) → screen x, y (1080x1920 space) and forward distance (km)."""
    if elev is None:
        elev = float(world.height_at(lon, lat))
    e = (lon - cam.lon) * _kx(cam.lat); n = (lat - cam.lat) * 110.57
    hd = math.radians(cam.heading)
    fwd = e * math.sin(hd) + n * math.cos(hd); side = e * math.cos(hd) - n * math.sin(hd)
    if fwd < 1:
        return None
    s2 = e * e + n * n
    hrel = elev - s2 / (2 * R_EARTH) - cam.alt
    x = RW / 2 + F * side / fwd
    y = RH / 2 - F * math.tan(math.radians(cam.pitch)) - F * hrel / fwd
    return x * 1.5, y * 1.5, fwd


def render(world, cam, t=0.0, progress=None, river_alpha=None, n_samp=900, far=2600.0):
    """RGB uint8 (RH, RW, 3) render of the terrain."""
    progress = progress or {}; river_alpha = river_alpha or {}
    cx, cy = RW / 2, RH / 2
    horizon = cy - F * math.tan(math.radians(cam.pitch))
    xs = np.arange(RW, dtype=np.float32) + 0.5
    tanphi = (xs - cx) / F
    phi = np.arctan(tanphi); cosphi = np.cos(phi)
    ang = math.radians(cam.heading) + phi
    # nearest visible forward distance at the bottom row
    below = (RH - horizon) / F
    gnd = max(cam.alt - float(world.height_at(cam.lon, cam.lat)) - 0.3, 0.5)
    u_near = max(0.5, (cam.alt - 9.0 * VE / 4) / max(below, 1e-3) * 0.6) if cam.alt > 40 else 0.4
    u_near = min(u_near, gnd / max(below, 1e-3) * 0.7)
    s = np.geomspace(u_near, far, n_samp).astype(np.float32)          # distance along each column ray
    S = s[:, None] / 1.0
    east = S * np.sin(ang)[None, :]; north = S * np.cos(ang)[None, :]
    lat = cam.lat + north / 110.57
    lon = cam.lon + east / _kx(cam.lat)
    r = (LAT1 - lat) * world.dem_ppd; c = (lon - LON0) * world.dem_ppd
    hz = map_coordinates(world.h, [r.ravel(), c.ravel()], order=1, mode="nearest").reshape(r.shape)
    outside = (lat < LAT0) | (lat > LAT1) | (lon < LON0) | (lon > LON1)
    hz = np.where(outside, 0.0, hz)
    u = S * cosphi[None, :]
    hrel = hz - (S * S) / (2 * R_EARTH) - cam.alt
    ys = horizon - F * hrel / u
    ys = np.clip(ys, -4 * RH, 5 * RH)
    rm = np.minimum.accumulate(ys, axis=0)                           # y-buffer along depth
    BIG = 100000.0
    keys = (-rm + np.arange(RW)[None, :] * BIG).T.ravel()            # column-major, increasing per column
    rows = np.arange(RH, dtype=np.float32) + 0.5
    q = (-rows[:, None] + np.arange(RW)[None, :] * BIG)              # (RH, RW)
    g = np.searchsorted(keys, q.ravel(), side="left").reshape(RH, RW)
    k = g - np.arange(RW)[None, :] * n_samp
    sky = k >= n_samp
    k = np.clip(k, 1, n_samp - 1)
    colidx = np.broadcast_to(np.arange(RW)[None, :], (RH, RW))
    ya, yb = rm[k - 1, colidx], rm[k, colidx]
    fr = np.clip((ya - rows[:, None]) / np.maximum(ya - yb, 1e-4), 0, 1)
    sp = s[k - 1] + fr * (s[k] - s[k - 1])                           # distance of the visible surface
    plat = cam.lat + sp * np.cos(ang)[None, :] / 110.57
    plon = cam.lon + sp * np.sin(ang)[None, :] / _kx(cam.lat)
    tr = (LAT1 - plat) * TX - 0.5; tc = (plon - LON0) * TX - 0.5
    col = np.empty((RH, RW, 3), np.float32)
    # texel footprint grows with distance → blend to the pre-blurred texture far away (no shimmer)
    fp = np.clip((sp / F * TX / 111.0 - 1.2) / 2.0, 0, 1)[..., None]
    for ch in range(3):
        a = map_coordinates(world.tex[..., ch], [tr, tc], order=1, mode="nearest")
        b = map_coordinates(world.tex_lo[..., ch], [tr, tc], order=1, mode="nearest")
        col[..., ch] = a * (1 - fp[..., 0]) + b * fp[..., 0]
    out_m = (plat < LAT0) | (plat > LAT1) | (plon < LON0) | (plon > LON1)
    col[out_m] = HAZE
    col[out_m & (plat < 22)] = (12, 44, 96)                       # beyond the data in the south-west: open sea
    edge = np.minimum(LAT1 - plat, np.minimum(plon - LON0 + np.where(plat < 22, 9.0, 0.0), LON1 - plon))
    # rivers (draped)
    for key, rv in world.rivers.items():
        pr = progress.get(key, 0.0); ra = river_alpha.get(key, 1.0)
        if pr <= 0 or ra <= 0:
            continue
        rr = (tr - rv["r0"]).astype(np.int32); cc = (tc - rv["c0"]).astype(np.int32)
        hgt, wid = rv["frac"].shape
        m = (rr >= 0) & (rr < hgt) & (cc >= 0) & (cc < wid) & ~sky
        if not m.any():
            continue
        ri, ci = rr[m], cc[m]
        fq = rv["frac"][ri, ci].astype(np.float32)
        on = np.clip((pr - fq) * 60, 0, 1)
        core = rv["core"][ri, ci].astype(np.float32) * on
        glow = rv["glow"][ri, ci].astype(np.float32) * on
        flow = 0.75 + 0.25 * np.sin(fq * 260 - t * 9.0)              # shimmer moving downstream
        base = col[m]
        rc = rv["color"]
        base = base * (1 - 0.45 * glow[:, None] * ra) + rc * 0.45 * glow[:, None] * ra
        bright = np.minimum(rc * 0.55 + 140 * flow[:, None], 255)
        base = base * (1 - core[:, None] * ra) + bright * core[:, None] * ra
        col[m] = base
    # aerial haze + sky
    haze = 1 - np.exp(-sp / 1100.0)
    haze = np.clip(haze * 0.85 + np.clip((sp - 1500) / 1100, 0, 1) * 0.15, 0, 1)
    haze = np.maximum(haze, np.clip(1 - edge / 3.5, 0, 1) ** 1.5)      # fade out at the edge of the elevation data
    col = col * (1 - haze[..., None]) + HAZE * haze[..., None]
    yy = np.clip((horizon + 60 - rows) / max(horizon + 260, 1), 0, 1)[:, None, None]
    yy = yy * yy * (3 - 2 * yy)
    skyc = SKY_HOR * (1 - yy) + SKY_TOP * yy
    skyc = np.broadcast_to(skyc, (RH, RW, 3))
    col = np.where(sky[..., None], skyc, col)
    return np.clip(col, 0, 255).astype(np.uint8)


# ── flat map with a real perspective camera (top-down map → tilted table-top) ──
def _basis(heading, pitch):
    h, p = math.radians(heading), math.radians(pitch)
    f = np.array([math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), -math.sin(p)])
    r = np.array([math.cos(h), -math.sin(h), 0.0])
    u = np.array([math.sin(h) * math.sin(p), math.cos(h) * math.sin(p), math.cos(p)])
    return f, r, u


class PCam:
    """camera looking at ground target (lon, lat) from dist km, heading/pitch in degrees (pitch 90 = top-down map)"""
    def __init__(self, lon, lat, heading, dist, pitch):
        self.lon, self.lat, self.heading, self.dist, self.pitch = lon, lat, heading, dist, pitch
        self.f, self.r, self.u = _basis(heading, pitch)
        self.kx = _kx(lat)
        self.c = -self.f * dist                       # camera position relative to the target (km, E/N/Z)

    def project_many(self, lons, lats):
        v = np.stack([(np.asarray(lons) - self.lon) * self.kx, (np.asarray(lats) - self.lat) * 110.57,
                      np.zeros(len(lons))], -1) - self.c
        zc = v @ self.f
        ok = zc > 1e-3
        zc = np.where(ok, zc, 1)
        x = (RW / 2 + F * (v @ self.r) / zc) * 1.5; y = (RH / 2 - F * (v @ self.u) / zc) * 1.5
        return x, y, ok

    def project(self, lon, lat, z=0.0):
        v = np.array([(lon - self.lon) * self.kx, (lat - self.lat) * 110.57, z]) - self.c
        zc = v @ self.f
        if zc < 1e-3:
            return None
        return (RW / 2 + F * (v @ self.r) / zc) * 1.5, (RH / 2 - F * (v @ self.u) / zc) * 1.5


def render_plane(world, cam):
    xn = (np.arange(RW, dtype=np.float32) + 0.5 - RW / 2) / F
    yn = (np.arange(RH, dtype=np.float32) + 0.5 - RH / 2) / F
    f, r, u = cam.f, cam.r, cam.u
    dx = f[0] + xn[None, :] * r[0] - yn[:, None] * u[0]
    dy = f[1] + xn[None, :] * r[1] - yn[:, None] * u[1]
    dz = f[2] + 0 * xn[None, :] - yn[:, None] * u[2]
    ground = dz < -1e-4
    tt = np.where(ground, -cam.c[2] / np.where(ground, dz, -1), 0)
    E = cam.c[0] + tt * dx; N = cam.c[1] + tt * dy
    lat = cam.lat + N / 110.57; lon = cam.lon + E / cam.kx
    tr = (LAT1 - lat) * TX - 0.5; tc = (lon - LON0) * TX - 0.5
    # footprint (texels per pixel) → choose sharp or blurred texture
    fpx = tt / F * TX / 111.0
    blend = np.clip((fpx - 1.5) / 2.0, 0, 1)
    col = np.empty((RH, RW, 3), np.float32)
    for ch in range(3):
        a_ = map_coordinates(world.tex[..., ch], [tr, tc], order=1, mode="nearest")
        b_ = map_coordinates(world.tex_lo[..., ch], [tr, tc], order=1, mode="nearest")
        col[..., ch] = a_ * (1 - blend) + b_ * blend
    out = (tr < 0) | (tc < 0) | (tr > world.tex.shape[0] - 1) | (tc > world.tex.shape[1] - 1)
    col[out] = HAZE * 0.5 + np.array([14, 46, 98]) * 0.5
    col[out & (lat < 22)] = (12, 44, 96)                              # south of the data: open ocean
    edge = np.minimum(LAT1 - lat, np.minimum(lon - LON0 + np.where(lat < 22, 9.0, 0.0), LON1 - lon))
    hz = np.clip(1 - np.exp(-tt / 2200.0), 0, 1) * (1 - math.sin(math.radians(cam.pitch)) ** 4)
    hz = np.maximum(hz, np.clip(1 - edge / 3.5, 0, 1) ** 1.5 * 0.85)
    col = col * (1 - hz[..., None]) + HAZE * hz[..., None]
    rows = np.arange(RH, dtype=np.float32)[:, None, None]
    sky = SKY_HOR * 0.7 + SKY_TOP * 0.3
    col = np.where(ground[..., None], col, sky)
    return np.clip(col, 0, 255).astype(np.uint8)


def to_full(rgb):
    from mapkit import W, H
    return Image.fromarray(rgb).resize((W, H), Image.BICUBIC).filter(ImageFilter.UnsharpMask(1.2, 60, 2))
