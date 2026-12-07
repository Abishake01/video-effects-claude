"""Batch 4: Shapes & Backgrounds (10 effects): gradient-backdrop, retro-grid, floating-blobs, halo-ring,
iris-reveal, ripple-rings, polka-dots, sunburst, memphis-shapes, aurora."""
import math, random
import numpy as np, cv2
from PIL import Image, ImageDraw
from core import *

S = 4  # background maths runs at 1/4 resolution, then is scaled up (smooth fields don't need more)


def lowgrid(c, s=S):
    h, w = max(2, c.H // s), max(2, c.W // s)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return xx * (c.W / w), yy * (c.H / h)


def up(c, a): return cv2.resize(a, (c.W, c.H), interpolation=cv2.INTER_LINEAR)
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def col(v, default): return np.float32(hexrgb(v, default)) / 255


def put_bg(c, bg, k=1.0):
    """Swap the room for `bg` (HxWx3), keeping the person. k fades it in and out."""
    keep = 1 - k * (1 - c.m[..., None])
    c.img = c.img * keep + bg * (1 - keep)


def put_layer(c, rgb, a, k=1.0):
    """Draw an effect layer (HxWx3 colour, HxW alpha) behind the person."""
    layer = np.dstack([rgb, np.clip(a, 0, 1)]).astype(np.float32)
    comp(c, layer, 0, 0, alpha=k, behind=True)


@effect('gradient-backdrop', 'a slowly turning two-colour gradient replaces the room', 'gradient')
def fx_gradient_backdrop(c, e):
    k = fade(c, e, 0.35, 0.35); xx, yy = lowgrid(c)
    a = math.radians(float(e.o.get('angle', 35))) + c.lt * 0.5
    t = ((xx - c.W / 2) * math.cos(a) + (yy - c.H / 2) * math.sin(a)) / math.hypot(c.W, c.H) + 0.5
    t = np.clip(t, 0, 1)[..., None]
    c1, c2 = col(e.o.get('color'), (255, 90, 120)), col(e.o.get('color2'), (90, 60, 255))
    put_bg(c, up(c, c1 + (c2 - c1) * t), k)


@effect('retro-grid', 'a neon synthwave grid and sun behind you', 'synthwave')
def fx_retro_grid(c, e):
    k = fade(c, e, 0.35, 0.35); xx, yy = lowgrid(c); h0 = c.H * 0.5
    v = np.clip(yy / c.H, 0, 1)[..., None]
    bg = np.float32([0.04, 0.0, 0.13]) * (1 - v) + np.float32([0.45, 0.05, 0.5]) * v
    sun_r = c.W * 0.3; d = np.hypot(xx - c.W / 2, yy - (h0 - sun_r * 0.55))
    sun = smoothstep(sun_r, sun_r - 3, d) * (yy < h0)
    stripes = (np.sin(yy / c.H * 90 - c.lt * 2) > -0.2 + (h0 - yy) / sun_r * 1.2) | (yy < h0 - sun_r * 0.9)
    sun = (sun * stripes)[..., None];     bg = bg * (1 - sun) + np.float32([1.0, 0.35, 0.55]) * sun
    gy = np.clip((yy - h0) / (c.H - h0), 0.001, 1); depth = 1 / gy
    u = (xx - c.W / 2) / c.W * depth * 3; vv = depth * 0.8 - c.lt * 1.2
    line = np.maximum(1 - np.abs(((u + 0.5) % 1) - 0.5) / 0.04 / np.minimum(depth, 8) * 3, 0) + np.maximum(1 - np.abs(((vv + 0.5) % 1) - 0.5) / 0.06, 0)
    line = np.clip(line, 0, 1) * (yy > h0) * np.clip(gy * 3, 0, 1)
    bg = np.clip(bg + line[..., None] * np.float32([0.2, 0.9, 1.0]), 0, 1)
    put_bg(c, up(c, bg), k)


@effect('floating-blobs', 'soft glowing colour blobs drift behind you', 'blobs')
def fx_floating_blobs(c, e):
    k = fade(c, e, 0.4, 0.4); xx, yy = lowgrid(c)
    cols = [np.float32(v) / 255 for v in ((255, 90, 140), (90, 120, 255), (60, 220, 200), (255, 190, 70), (170, 90, 255))]
    base = np.float32([0.05, 0.05, 0.1]); acc = np.zeros(xx.shape + (3,), np.float32); tot = np.zeros(xx.shape, np.float32)
    for i, cl in enumerate(cols):
        cx = c.W * (0.5 + 0.42 * math.sin(c.lt * (0.5 + i * 0.13) + i * 1.9)); cy = c.H * (0.45 + 0.38 * math.cos(c.lt * (0.4 + i * 0.11) + i * 2.7))
        r = c.W * (0.34 + 0.02 * i); g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))
        acc += g[..., None] * cl; tot += g
    s_ = np.clip(tot, 0, 1)[..., None] ** 0.7; bg = base * (1 - s_) + (acc / np.maximum(tot, 1e-4)[..., None]) * s_ * 0.9
    put_bg(c, up(c, bg), k)


@effect('halo-ring', 'a glowing pulsing ring behind your head', 'halo')
def fx_halo_ring(c, e):
    k = fade(c, e, 0.3, 0.3); xx, yy = lowgrid(c)
    r = c.fw * 1.55 * (1 + 0.04 * math.sin(c.lt * 5)) * ease_back(c.lt / 0.5); cx, cy = c.fx, c.fy - c.fw * 0.05
    d = np.hypot(xx - cx, yy - cy); w = c.fw * 0.09
    ring = np.exp(-((d - r) ** 2) / (2 * w * w)); glow = np.exp(-((d - r) ** 2) / (2 * (w * 4) ** 2)) * 0.45
    colr = col(e.o.get('color'), (255, 214, 10))
    a = np.clip(ring + glow, 0, 1)
    put_layer(c, up(c, np.broadcast_to(colr, xx.shape + (3,)).copy()), up(c, a), k)


@effect('iris-reveal', 'a circular iris opens on your face (and closes at the end)', 'iris')
def fx_iris_reveal(c, e):
    R = math.hypot(c.W, c.H) * 0.7
    k = ease_inout(c.lt / 0.8) * ease_inout((e.d - c.lt) / 0.6); r = max(1.0, R * k)
    xx, yy = lowgrid(c); d = np.hypot(xx - c.fx, yy - (c.fy + c.fw * 0.5))
    inside = up(c, smoothstep(r + 2, r - 2, d))[..., None]
    ring = up(c, np.exp(-((d - r) ** 2) / (2 * (c.W * 0.004) ** 2)))[..., None] * (1 - float(k >= 0.999))
    bgc = col(e.o.get('color'), (10, 10, 12))
    c.img = c.img * inside + bgc * (1 - inside)
    c.img = np.clip(c.img + ring * 0.9, 0, 1)


@effect('ripple-rings', 'rings pulse outward from your head like a sound wave', 'ripples')
def fx_ripple_rings(c, e):
    k = fade(c, e, 0.3, 0.3); xx, yy = lowgrid(c); d = np.hypot(xx - c.fx, yy - c.fy) / (c.W * 0.9)
    phase = (d * 3.2 - c.lt * 0.9) % 1.0
    ring = np.exp(-((phase - 0.5) ** 2) / (2 * 0.06 ** 2)) * np.clip(1 - d * 1.1, 0, 1) * smoothstep(0.02, 0.12, d)
    colr = col(e.o.get('color'), contrast(c))
    put_layer(c, up(c, np.broadcast_to(colr, xx.shape + (3,)).copy()), up(c, ring * 0.9), k)


@effect('polka-dots', 'a bouncy polka-dot wall replaces the room', 'dots-bg')
def fx_polka_dots(c, e):
    k = fade(c, e, 0.3, 0.3); xx, yy = lowgrid(c); cell = c.W * 0.09; a = math.radians(20)
    u = (xx * math.cos(a) + yy * math.sin(a)) / cell; v = (-xx * math.sin(a) + yy * math.cos(a)) / cell + c.lt * 0.4
    fu, fv = (u % 1) - 0.5, (v % 1) - 0.5; ci, cj = np.floor(u), np.floor(v)
    rad = 0.3 + 0.12 * np.sin(c.lt * 4 + ci * 0.9 + cj * 1.3)
    dist = np.hypot(fu, fv); dots = smoothstep(rad + 0.04, rad - 0.04, dist)[..., None]
    bgc, dc = col(e.o.get('color'), (255, 214, 10)), col(e.o.get('color2'), (255, 90, 70))
    put_bg(c, up(c, bgc * (1 - dots) + dc * dots), k)


@effect('sunburst', 'retro rays spin out from behind your head', 'rays')
def fx_sunburst(c, e):
    k = fade(c, e, 0.3, 0.3); xx, yy = lowgrid(c); ang = np.arctan2(yy - c.fy, xx - c.fx); n = int(e.o.get('rays', 14))
    t = smoothstep(-0.12, 0.12, np.sin(ang * n + c.lt * 1.2))[..., None]
    c1, c2 = col(e.o.get('color'), (255, 180, 60)), col(e.o.get('color2'), (255, 235, 180))
    bg = c1 * t + c2 * (1 - t); d = np.hypot(xx - c.fx, yy - c.fy) / c.W
    bg = bg * (1 - 0.25 * np.clip(d, 0, 1.2)[..., None])
    put_bg(c, up(c, bg.astype(np.float32)), k)


@effect('memphis-shapes', 'playful geometric shapes pop around you, 80s-poster style', 'memphis')
def fx_memphis_shapes(c, e):
    cols = [(255, 90, 140), (60, 200, 255), (255, 214, 10), (110, 90, 255), (60, 220, 150)]
    def build():
        rnd = random.Random(int(e.o.get('seed', 3))); items = []
        for i in range(14):
            sz = int(c.W * rnd.uniform(0.07, 0.14)); im = Image.new('RGBA', (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cl = cols[i % 5] + (255,); kind = i % 6; w = max(4, sz // 6)
            if kind == 0: d.ellipse([2, 2, sz - 2, sz - 2], fill=cl)
            elif kind == 1: d.ellipse([w // 2, w // 2, sz - w // 2, sz - w // 2], outline=cl, width=w)
            elif kind == 2: d.polygon([(sz / 2, 2), (sz - 2, sz - 2), (2, sz - 2)], fill=cl)
            elif kind == 3: d.rectangle([sz * 0.38, 2, sz * 0.62, sz - 2], fill=cl); d.rectangle([2, sz * 0.38, sz - 2, sz * 0.62], fill=cl)
            elif kind == 4: d.line([(2, sz * 0.7), (sz * 0.25, sz * 0.3), (sz * 0.5, sz * 0.7), (sz * 0.75, sz * 0.3), (sz - 2, sz * 0.7)], fill=cl, width=w, joint='curve')
            else: d.rectangle([4, 4, sz - 4, sz - 4], fill=cl)
            side = -1 if i % 2 == 0 else 1
            items.append((im, side, rnd.uniform(0.0, 1.0), rnd.uniform(0.15, 0.95), rnd.uniform(0, 6.28), rnd.uniform(-60, 60)))
        return items
    for i, (im, side, rx, ry, ph, spin) in enumerate(cached(e, 'it', build)):
        t0 = i * 0.07; kk = ease_back((c.lt - t0) / 0.35)
        if c.lt < t0: continue
        x = c.fx + side * (c.fw * 1.25 + rx * (c.W * 0.5 - c.fw * 1.25)); x = clamp(x, im.width / 2, c.W - im.width / 2)
        y = c.H * ry * 0.85 + c.H * 0.03 * math.sin(c.lt * 2 + ph)
        place(c, im, x, y, 0.4 + 0.6 * kk, spin * c.lt, alpha=clamp((c.lt - t0) / 0.1) * clamp((e.d - c.lt) / 0.25), behind=True)


@effect('aurora', 'northern-lights ribbons flow across a dark sky behind you', 'northern-lights')
def fx_aurora(c, e):
    k = fade(c, e, 0.4, 0.4); xx, yy = lowgrid(c); nx, ny = xx / c.W, yy / c.H; t = c.lt * 0.6
    bg = np.float32([0.01, 0.02, 0.07]) + np.float32([0.0, 0.01, 0.04]) * ny[..., None]
    for i, cl in enumerate(((0.1, 1.0, 0.55), (0.3, 0.6, 1.0), (0.7, 0.3, 1.0))):
        wave = ny - (0.3 + 0.12 * i + 0.12 * np.sin(nx * (3 + i) + t * (1 + i * 0.4)) + 0.05 * np.sin(nx * 9 - t * 2))
        band = np.exp(-(wave ** 2) / (2 * 0.07 ** 2)) * (0.6 + 0.4 * np.sin(nx * 7 + t * 2 + i))
        bg = bg + band[..., None] * np.float32(cl) * 0.8
    put_bg(c, up(c, np.clip(bg, 0, 1)), k)
