"""Pseudo-3D effects for drawn scenes (21 Nov 2026): volumetric-looking clouds, a shaded aircraft, glossy drops,
fog and god-rays. Pure numpy + PIL (fast, offline). Heavy things are cached; per-frame work is compositing only.

    cloud_tex(seed, w, h, look)  -> RGBA cloud with light from the top-left and self-shadowing
    fog_tex(seed, w, h, color)   -> soft full-width fog band
    plane_3d(bank=0)             -> RGBA side/3-quarter aircraft with shading, glass and highlights
    drop_3d(r) / sphere(r, col)  -> glossy water drop / sphere
    god_rays(w, h, cx, cy, ...)  -> additive light shafts
"""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _value_noise(h, w, cell, rng):
    gh, gw = max(2, h // cell + 2), max(2, w // cell + 2)
    g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
    return np.asarray(g.resize((w + cell * 2, h + cell * 2), Image.BICUBIC), np.float32)[cell:cell + h, cell:cell + w] / 255


def fbm(h, w, seed, base=180, octaves=6, gain=0.52):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp, tot, cell = 1.0, 0.0, base
    for _ in range(octaves):
        out += amp * _value_noise(h, w, max(2, int(cell)), rng); tot += amp
        amp *= gain; cell /= 2
    return out / tot


LOOKS = {   # (lit colour, shadow colour, ambient/rim colour)
    "white": ((255, 253, 246), (128, 142, 172), (226, 236, 252)),
    "storm": ((206, 212, 226), (34, 40, 58), (120, 132, 160)),
    "sunset": ((255, 236, 214), (120, 110, 150), (255, 190, 150)),
    "smog": ((222, 210, 192), (138, 124, 108), (190, 176, 156)),
}


def _blur(a, r):
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def shade_height(hf, light=(-0.5, -0.75, 0.45), relief=6.0):
    """Lambert shading of a height field (0..1) seen from the front: bumps facing the light are bright."""
    gy, gx = np.gradient(hf)
    nx, ny, nz = -gx * relief * hf.shape[0] / 100, -gy * relief * hf.shape[0] / 100, np.ones_like(hf)
    n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    lx, ly, lz = light; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    return np.clip((nx * lx + ny * ly + nz * lz) / (n * ln), 0, 1)


@lru_cache(32)
def cloud_tex(seed, w, h, look="white", puff=1.0, light=(-0.5, -0.75, 0.45)):
    """Cumulus cloud with real-looking volume: a sum of round puffs (each a dome in a height field) broken up by
    fractal noise; lit with Lambert shading of that height field + soft self-shadow + ambient occlusion at the
    base + translucent rim. Rendered at half size, upscaled."""
    rng = np.random.default_rng(seed)
    hw, hh = w // 2, h // 2
    yy, xx = np.mgrid[0:hh, 0:hw].astype(np.float32)
    height = np.zeros((hh, hw), np.float32)
    n = int(14 * puff) + 6
    for i in range(n):
        cx = rng.uniform(0.15, 0.85) * hw; spread = 1 - abs(cx / hw - 0.5) * 1.6
        r = rng.uniform(0.13, 0.24) * hh * (0.7 + spread)
        cy = hh * 0.72 - r * rng.uniform(0.2, 1.0) - spread * hh * rng.uniform(0.0, 0.22)
        cy = max(cy, r + hh * 0.04)
        dome = np.sqrt(np.clip(1 - ((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2, 0, 1)) * (r / hh)
        height = np.maximum(height, dome)
    height *= np.clip((hh * 0.78 - yy) / (hh * 0.05), 0, 1)                   # flat base
    noise = fbm(hh, hw, seed + 7, base=max(8, hh // 4), octaves=6)
    hf = height * (0.8 + 0.45 * noise) + (noise - 0.5) * 0.05 * (height > 0)
    edge_n = fbm(hh, hw, seed + 13, base=max(4, hh // 14), octaves=4)
    dens = np.clip(hf / (hf.max() + 1e-6) * 3.2 - 0.12 + (noise - 0.5) * 0.7 + (edge_n - 0.5) * 0.55, 0, 1)
    hfs = _blur(hf / (hf.max() + 1e-6), max(1.5, hh / 120))
    diff = shade_height(hfs, light, relief=7.0) ** 1.6
    fine = shade_height(_blur(noise, 0.8), light, relief=2.2) ** 1.4
    lx, ly, _ = light; sh = max(3, hh // 16)
    self_sh = np.clip((np.roll(np.roll(hfs, int(-ly * sh), 0), int(-lx * sh), 1) - hfs) * 6, 0, 1)
    ao = np.clip(1 - yy / (hh * 0.78), 0, 1) ** 0.6                           # base darker
    lit = np.clip(diff * 0.8 + fine * 0.3 - self_sh * 0.5, 0, 1) * (0.3 + 0.7 * ao) + 0.05
    lit = np.clip((lit - 0.5) * 1.35 + 0.55, 0, 1)
    lit = np.clip(lit, 0, 1)
    c_lit, c_sh, c_rim = (np.array(c, np.float32) for c in LOOKS[look])
    rgb = c_sh * (1 - lit[..., None]) + c_lit * lit[..., None]
    edge = np.clip((0.45 - dens) / 0.45, 0, 1) * (dens > 0.01)
    rgb = rgb * (1 - edge[..., None] * 0.45) + c_rim * edge[..., None] * 0.45
    alpha = np.clip(dens * 1.6, 0, 1) ** 1.6
    arr = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").resize((w, h), Image.BICUBIC)


def lit_cloud(seed, w, h, look, flash=0.0):
    """Cloud lit from inside by lightning (flash 0..1)."""
    c = cloud_tex(seed, w, h, look)
    if flash <= 0:
        return c
    a = np.asarray(c, np.float32).copy()
    yy, xx = np.mgrid[0:h, 0:w]
    glow = np.exp(-(((xx - w * 0.5) / (w * 0.3)) ** 2 + ((yy - h * 0.6) / (h * 0.35)) ** 2)) * flash
    a[..., :3] = np.clip(a[..., :3] + glow[..., None] * np.array([190, 200, 255]), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


@lru_cache(8)
def fog_tex(seed, w, h, color=(220, 230, 245), strength=0.55):
    n = fbm(h // 2, w // 2, seed, base=max(16, h // 4), octaves=5)
    yy = np.linspace(-1, 1, h // 2, dtype=np.float32)[:, None]
    band = np.clip(1 - yy ** 2, 0, 1)
    a = np.clip((n - 0.35) * 2.2, 0, 1) * band * strength
    arr = np.dstack([np.full_like(a, c) for c in color] + [a * 255]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA").resize((w, h), Image.BICUBIC)


def _shade_rect(w, h, top, mid, bot, spec=0.0):
    """Vertical shading of a cylinder seen from the side: light from the top."""
    y = np.linspace(-1, 1, h, dtype=np.float32)
    k = np.sqrt(np.clip(1 - y ** 2, 0, 1))
    col = np.where((y < 0)[:, None], np.outer(1 + y, mid) + np.outer(-y, top), np.outer(1 - y, mid) + np.outer(y, bot))
    col = col * (0.65 + 0.35 * k)[:, None]
    if spec:
        col += np.outer(np.exp(-((y + 0.45) / 0.12) ** 2) * spec, np.ones(3))
    return np.repeat(np.clip(col, 0, 255)[:, None, :], w, 1)


@lru_cache(4)
def plane_3d(scale=1.0):
    """Twin-engine seeding aircraft, right-facing, 3/4 view from slightly below. Supersampled 2x."""
    S = 2; W0, H0 = int(620 * scale), int(300 * scale)
    w, h = W0 * S, H0 * S
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    def part(poly, top, mid, bot, spec=0.0, bbox=None):
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).polygon([(x * S * scale, y * S * scale) for x, y in poly], fill=255)
        x0, y0, x1, y1 = m.getbbox()
        tex = Image.fromarray(_shade_rect(x1 - x0, y1 - y0, top, mid, bot, spec).astype(np.uint8))
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0)); layer.paste(tex, (x0, y0))
        out.paste(layer, (0, 0), m)

    WHITE_T, WHITE_M, WHITE_B = (255, 255, 255), (232, 236, 244), (128, 138, 160)
    # far wing (behind fuselage, darker, foreshortened)
    part([(250, 118), (330, 118), (372, 64), (338, 62)], (180, 188, 204), (150, 158, 176), (110, 118, 138))
    part([(318, 92), (372, 92), (372, 112), (318, 112)], (190, 196, 210), (150, 156, 172), (100, 108, 128))  # far engine
    # tail fin + stabiliser
    part([(64, 118), (26, 34), (64, 34), (128, 118)], WHITE_T, WHITE_M, WHITE_B, 40)
    part([(30, 126), (0, 112), (4, 132), (64, 138)], (226, 230, 240), (200, 206, 220), (140, 150, 170))
    # fuselage (tapered tail, rounded nose)
    body = [(60, 112), (420, 104), (520, 112), (560, 128), (575, 140), (560, 152), (520, 166), (420, 170), (110, 160), (60, 140)]
    part(body, WHITE_T, WHITE_M, WHITE_B, 60)
    d = ImageDraw.Draw(out)
    sp = lambda pts: [(x * S * scale, y * S * scale) for x, y in pts]
    d.polygon(sp([(110, 150), (520, 150), (556, 146), (552, 154), (520, 160), (110, 157)]), fill=(255, 122, 26))   # orange cheat line
    d.polygon(sp([(110, 158), (520, 160), (540, 158), (520, 163), (110, 161)]), fill=(14, 27, 64))
    for x in range(200, 430, 36):                                                                                    # windows (glass)
        d.rounded_rectangle([x * S * scale, 118 * S * scale, (x + 22) * S * scale, 134 * S * scale], 8 * S * scale, fill=(24, 44, 84))
        d.rounded_rectangle([(x + 3) * S * scale, 120 * S * scale, (x + 12) * S * scale, 125 * S * scale], 3 * S * scale, fill=(170, 210, 255))
    d.polygon(sp([(470, 112), (530, 114), (552, 128), (488, 128)]), fill=(20, 40, 80))                              # cockpit glass
    d.polygon(sp([(482, 115), (522, 116), (530, 121), (490, 121)]), fill=(150, 200, 255))
    # near wing (in front, big, lit from top)
    part([(230, 150), (360, 150), (300, 262), (246, 262)], (250, 252, 255), (214, 220, 232), (150, 160, 182), 30)
    # near engine nacelle
    part([(280, 160), (380, 160), (392, 172), (380, 190), (280, 190)], (240, 244, 250), (196, 204, 220), (110, 120, 142), 50)
    d.ellipse((384 * S * scale, 166 * S * scale, 398 * S * scale, 184 * S * scale), fill=(60, 66, 80))
    # flare rack under the wing
    part([(258, 232), (300, 232), (300, 244), (258, 244)], (120, 126, 140), (80, 86, 100), (50, 54, 66))
    out = out.resize((W0, H0), Image.LANCZOS)
    return out


def plane_frame(t, bank=0.0, blur=0.0, scale=1.0):
    """Aircraft with spinning propeller discs, optional bank (deg) and motion blur (px)."""
    p = plane_3d(scale).copy(); d = ImageDraw.Draw(p, "RGBA"); s = scale
    for cx, cy, r in ((577 * s, 140 * s, 46 * s), (400 * s, 175 * s, 40 * s)):
        a = int(90 + 50 * math.sin(t * 50))
        d.ellipse((cx - 6 * s, cy - r, cx + 6 * s, cy + r), fill=(210, 220, 235, a))
        d.line((cx, cy - r * math.cos(t * 70), cx, cy + r * math.cos(t * 70)), fill=(70, 76, 90, 160), width=max(2, int(4 * s)))
    if bank:
        p = p.rotate(bank, Image.BICUBIC, expand=True)
    if blur > 0.5:
        a = np.asarray(p, np.float32); acc = np.zeros_like(a); n = 5
        for j in range(n):
            acc += np.roll(a, -int(j * blur / n), axis=1)
        p = Image.fromarray((acc / n).astype(np.uint8), "RGBA")
    return p


@lru_cache(16)
def sphere(r, col=(90, 190, 255), alpha=235):
    S = 3; R = r * S; yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32) / R
    rr = xx ** 2 + yy ** 2; inside = rr <= 1
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    lx, ly, lz = -0.45, -0.6, 0.66
    diff = np.clip(xx * lx + yy * ly + z * lz, 0, 1)
    spec = np.clip(xx * lx + yy * ly + z * lz, 0, 1) ** 40
    rim = (1 - z) ** 3
    c = np.array(col, np.float32)
    rgb = c * (0.35 + 0.75 * diff[..., None]) + 255 * spec[..., None] * 0.9 + np.array([200, 235, 255]) * rim[..., None] * 0.35
    a = inside * alpha * (0.75 + 0.25 * (1 - z))
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    return im.resize((2 * r, 2 * r), Image.LANCZOS)


@lru_cache(8)
def drop_3d(r):
    """Glossy tear-drop: a sphere whose top half is pulled into a point (width profile), shaded with the
    sphere's normals (u across, v down) so it keeps one smooth highlight."""
    S = 3; R = r * S; w, h = 2 * R, int(2.9 * R)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy = h - R                                                  # centre of the round bottom
    y_rel = (yy - cy) / R                                       # -1.9 (tip) .. 1 (bottom)
    half = np.where(y_rel >= -0.35, np.sqrt(np.clip(1 - y_rel ** 2, 0, 1)),
                    np.sqrt(1 - 0.35 ** 2) * np.clip((y_rel + 1.9) / (1.9 - 0.35), 0, 1) ** 1.25) * R
    u = (xx - w / 2) / np.maximum(half, 1e-3)
    inside = (np.abs(u) <= 1) & (half > 0.5)
    v = np.clip(y_rel, -1, 1) * 0.9
    nz = np.sqrt(np.clip(1 - u ** 2, 0, 1)) * np.sqrt(np.clip(1 - v ** 2 * 0.6, 0.05, 1))
    nx, ny = u * 0.9, v
    n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-6
    lx, ly, lz = -0.45, -0.55, 0.7; ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    diff = np.clip((nx * lx + ny * ly + nz * lz) / (n * ln), 0, 1)
    spec = diff ** 40
    rim = (1 - nz / n) ** 3
    c = np.array([70, 170, 245], np.float32)
    rgb = c * (0.3 + 0.8 * diff[..., None]) + 255 * spec[..., None] + np.array([190, 230, 255]) * rim[..., None] * 0.4
    a = inside.astype(np.float32) * 235
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")
    return im.resize((2 * r, int(2.9 * r)), Image.LANCZOS)


@lru_cache(4)
def god_rays(w, h, cx, cy, n=14, color=(255, 236, 180), strength=60, seed=2):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.arctan2(yy - cy, xx - cx); dist = np.hypot(xx - cx, yy - cy)
    rays = np.zeros((h, w), np.float32)
    for i in range(n):
        a0 = rng.uniform(-math.pi, math.pi); width = rng.uniform(0.03, 0.09)
        rays += np.exp(-((np.angle(np.exp(1j * (ang - a0)))) / width) ** 2) * rng.uniform(0.4, 1)
    fall = np.exp(-dist / (0.7 * max(w, h)))
    a = np.clip(rays * fall * strength, 0, 255)
    return Image.fromarray(np.dstack([np.full_like(a, c) for c in color] + [a]).astype(np.uint8), "RGBA")
