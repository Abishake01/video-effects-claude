"""Batch 5: Transitions & Cuts (10 effects): flash-cut, zoom-through, spin-wipe, slide-push, circle-wipe,
shutter, glitch-cut, pixelate-dissolve, panel-wipe, film-burn.

Each one covers or transforms the frame at the MIDDLE of its window and gives it back by the end, so put the window
around your cut (e.g. start = cut - 0.3, end = cut + 0.3) and the cut itself is hidden at the peak.
"""
import math
import numpy as np, cv2
from core import *

PALETTE = [(255, 90, 140), (255, 214, 10), (60, 200, 255), (110, 90, 255), (60, 220, 150)]


def tri(c, e): p = clamp(c.lt / e.d); return 1 - abs(2 * p - 1)        # 0 -> 1 -> 0
def cover(c, e): return ease_inout(clamp(tri(c, e) * 1.5))              # 0 -> 1 (held) -> 0
def col(v, default): return np.float32(hexrgb(v, default)) / 255


def zoom_about(img, z, cx, cy):
    M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


@effect('flash-cut', 'a bright flash hides the cut', 'flash')
def fx_flash_cut(c, e):
    k = tri(c, e) ** 2.2; colr = col(e.o.get('color'), (255, 255, 255))
    c.img = np.clip(c.img * (1 - k) + colr * k + k * (1 - k) * 0.4, 0, 1)


@effect('zoom-through', 'a fast radial zoom blur punches through the cut', 'zoom-blur')
def fx_zoom_through(c, e):
    k = cover(c, e); zmax = 1 + float(e.o.get('amount', 1.2)) * k
    if k < 0.01: return
    acc = np.zeros_like(c.img); n = 16
    for j in range(n): acc += zoom_about(c.img, 1 + (zmax - 1) * j / (n - 1), c.W / 2, c.H / 2)
    out = acc / n; f = k ** 3
    c.img = np.clip(out * (1 - 0.7 * f) + 0.7 * f, 0, 1)


@effect('spin-wipe', 'the whole frame spins a full turn through the cut', 'spin')
def fx_spin_wipe(c, e):
    p = clamp(c.lt / e.d); ang = 360 * ease_inout(p); s = 1 + 0.9 * math.sin(p * math.pi)
    if p < 0.01: return
    acc = np.zeros_like(c.img); n = 5
    for j in range(n):
        a = ang - j * 6 * math.sin(p * math.pi)
        M = cv2.getRotationMatrix2D((c.W / 2, c.H / 2), a, s)
        acc += cv2.warpAffine(c.img, M, (c.W, c.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    c.img = acc / n


@effect('slide-push', 'the frame slides sideways with motion blur and wraps back', 'push')
def fx_slide_push(c, e):
    p = clamp(c.lt / e.d); x = ease_inout(p); speed = abs(ease_inout(clamp(p + 0.02)) - ease_inout(clamp(p - 0.02))) / 0.04
    d = -1 if e.o.get('dir', 'left') == 'left' else 1
    M = np.float32([[1, 0, d * x * c.W], [0, 1, 0]])
    img = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_WRAP)
    n = int(c.W * 0.1 * clamp(speed / 3)) | 1
    if n > 2:
        taps = 9; acc = np.zeros_like(img)
        for j in range(taps): acc += np.roll(img, int((j / (taps - 1) - 0.5) * n), axis=1)
        img = acc / taps
    c.img = img


@effect('circle-wipe', 'a colour circle grows from your face, covers the frame, then retreats', 'circle')
def fx_circle_wipe(c, e):
    k = ease_inout(clamp(tri(c, e) * 1.15))
    if k < 0.005: return
    xx, yy = grid(c); R = math.hypot(c.W, c.H); r = R * k * 0.85
    d = np.hypot(xx - c.fx, yy - c.fy); a = np.clip((r - d) / 3 + 0.5, 0, 1)[..., None]
    c.img = c.img * (1 - a) + col(e.o.get('color'), (255, 90, 140)) * a


@effect('shutter', 'venetian-blind slats close over the frame and open again', 'blinds')
def fx_shutter(c, e):
    k = cover(c, e); n = int(e.o.get('slats', 8)); hs = c.H / n; colr = col(e.o.get('color'), (14, 14, 16))
    if k < 0.01: return
    for i in range(n):
        y0 = int(i * hs); h = int(hs * clamp(k * 1.25 - i * 0.02))
        if h > 0: c.img[y0:y0 + h] = colr


@effect('glitch-cut', 'a violent glitch burst: blocks tear, colour splits, frames invert', 'glitch-transition')
def fx_glitch_cut(c, e):
    g = tri(c, e) ** 0.8; rnd = np.random.default_rng(c.frame * 7 + 1)
    if g < 0.05: return
    out = c.img.copy()
    for _ in range(int(4 + g * 14)):
        w = int(rnd.uniform(0.1, 0.7) * c.W); h = int(rnd.uniform(0.02, 0.12) * c.H * (0.5 + g))
        x = int(rnd.uniform(0, c.W - w)); y = int(rnd.uniform(0, c.H - h)); dx = int(rnd.uniform(-1, 1) * c.W * 0.25 * g)
        blk = np.roll(c.img[y:y + h, x:x + w], dx, axis=1)
        out[y:y + h, x:x + w] = 1 - blk if rnd.random() < 0.15 * g else blk
    sh = int(c.W * 0.03 * g); out[..., 0] = np.roll(out[..., 0], sh, axis=1); out[..., 2] = np.roll(out[..., 2], -sh, axis=1)
    if g > 0.85 and rnd.random() < 0.4: out = 1 - out
    c.img = out


@effect('pixelate-dissolve', 'the picture breaks into big blocks and resolves again', 'mosaic')
def fx_pixelate(c, e):
    k = cover(c, e); bs = int(1 + (c.W / 14) * k ** 1.5)
    if bs < 3: return
    small = cv2.resize(c.img, (max(2, c.W // bs), max(2, c.H // bs)), interpolation=cv2.INTER_AREA)
    c.img = cv2.resize(small, (c.W, c.H), interpolation=cv2.INTER_NEAREST)


@effect('panel-wipe', 'colour panels slide down over the frame and exit out the bottom', 'panels')
def fx_panel_wipe(c, e):
    p = clamp(c.lt / e.d); n = int(e.o.get('panels', 5)); pw = c.W / n
    for i in range(n):
        st = i * 0.05; q = clamp((p - st) / (1 - st * n * 0.25))
        a = ease_inout(clamp(q * 2)); b = ease_inout(clamp(q * 2 - 1))
        top, bot = int(b * c.H), int(a * c.H)
        if bot > top: c.img[top:bot, int(i * pw):int((i + 1) * pw + 1)] = col(None, PALETTE[i % 5])


@effect('film-burn', 'an orange film burn eats across the frame and burns away', 'burn')
def fx_film_burn(c, e):
    def noise():
        rnd = np.random.default_rng(int(e.o.get('seed', 4))); f = np.zeros((c.H // 8, c.W // 8), np.float32)
        for s in (2, 4, 8, 16, 32):
            f += cv2.resize(rnd.random((max(2, c.H // 8 // s), max(2, c.W // 8 // s))).astype(np.float32), (c.W // 8, c.H // 8), interpolation=cv2.INTER_CUBIC) * s
        f = (f - f.min()) / (f.max() - f.min()); return cv2.resize(f, (c.W, c.H), interpolation=cv2.INTER_LINEAR)
    nz = cached(e, 'n', noise); k = tri(c, e)
    th = lerp(-0.15, 1.25, clamp(k * 1.25)); v = th - nz            # >0 is burnt
    a = np.clip(v * 6, 0, 1)[..., None]; edge = np.clip(1 - np.abs(v - 0.05) * 9, 0, 1)[..., None]
    heat = np.clip(v * 3, 0, 1)[..., None]
    burn = np.float32([1.0, 0.45, 0.05]) * (1 - heat) + np.float32([1.0, 0.95, 0.7]) * heat
    out = c.img * (1 - a * 0.9) + burn * a * 0.9
    c.img = np.clip(1 - (1 - out) * (1 - edge * np.float32([1.0, 0.55, 0.1]) * 0.9), 0, 1)
