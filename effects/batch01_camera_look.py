"""Batch 1: Camera & Look (10 effects): shake, whip-pan, rack-focus, film-grain, vhs,
light-leak, glitch-slice, duotone, color-pop, letterbox."""
import math
import numpy as np, cv2
from core import *


def _shift(img, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT)


def _blur(img, k):
    k = int(k) | 1
    return cv2.GaussianBlur(img, (k, k), 0) if k > 1 else img


@effect('shake', 'camera shake that settles, like an impact', 'impact')
def fx_shake(c, e):
    amp = float(e.o.get('amount', 0.012)) * c.W * math.exp(-c.lt * 3.5)
    t = c.lt * 60
    dx, dy = amp * math.sin(t * 1.7) , amp * math.cos(t * 2.3)
    rot = math.degrees(amp / c.W) * math.sin(t * 1.1)
    M = cv2.getRotationMatrix2D((c.W / 2, c.H / 2), rot, 1.06)
    M[:, 2] += (dx, dy)
    c.img = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)
    c.m = cv2.warpAffine(c.m, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)
    c.fx, c.fy = (M @ np.float32([c.fx, c.fy, 1])).tolist()


@effect('whip-pan', 'a fast sideways whip with motion blur', 'whip')
def fx_whip_pan(c, e):
    k = math.sin(clamp(c.lt / e.d) * math.pi)  # 0 -> 1 -> 0 across the window (use 0.3 to 0.6 s)
    if k < 0.02: return
    n = int(c.W * 0.14 * k) | 1
    kern = np.zeros((1, n), np.float32); kern[0, :] = 1.0 / n
    d = -1 if e.o.get('dir', 'left') == 'left' else 1
    c.img = cv2.filter2D(_shift(c.img, d * k * c.W * 0.05, 0), -1, kern, borderType=cv2.BORDER_REFLECT)


@effect('rack-focus', 'the room melts out of focus while you stay sharp', 'bokeh')
def fx_rack_focus(c, e):
    k = ease_inout(c.lt / 0.5) * clamp((e.d - c.lt) / 0.3) * float(e.o.get('blur', 1.0))
    if k < 0.02: return
    bg = _blur(c.img, 4 + c.W * 0.03 * k)
    bg = np.clip(bg * (1 - 0.12 * k), 0, 1)
    c.img = bg * (1 - c.m[..., None]) + c.img * c.m[..., None]


@effect('film-grain', 'warm film grain, soft vignette and a gentle fade', 'grain')
def fx_film_grain(c, e):
    k = fade(c, e, 0.3, 0.3)
    rnd = np.random.default_rng(c.frame)
    g = rnd.normal(0, 1, (c.H // 2, c.W // 2)).astype(np.float32)
    g = cv2.resize(g, (c.W, c.H), interpolation=cv2.INTER_LINEAR)[..., None]
    img = c.img * np.float32([1.04, 1.0, 0.93])
    img = (img - 0.5) * 0.92 + 0.52  # lifted blacks
    xx, yy = grid(c)
    d = np.clip(((xx - c.W / 2) / (c.W * 0.75)) ** 2 + ((yy - c.H / 2) / (c.H * 0.7)) ** 2, 0, 1)[..., None]
    img = img * (1 - 0.35 * d) + g * 0.05
    c.img = c.img * (1 - k) + np.clip(img, 0, 1) * k


@effect('vhs', 'a worn VHS tape: colour bleed, scanlines and tracking jitter', 'retro-tape')
def fx_vhs(c, e):
    k = fade(c, e, 0.15, 0.15)
    rnd = np.random.default_rng(c.frame // 2)
    out = c.img.copy()
    band = int(rnd.integers(0, c.H)); bh = int(c.H * 0.05)
    out[band:band + bh] = _shift(out, rnd.uniform(-1, 1) * c.W * 0.04, 0)[band:band + bh]
    sh = c.W * 0.006
    out[..., 0] = np.roll(out[..., 0], int(sh), axis=1)
    out[..., 2] = np.roll(out[..., 2], -int(sh), axis=1)
    out = cv2.GaussianBlur(out, (0, 0), 1.2)
    out[::3] *= 0.82  # scanlines
    out = np.clip((out - 0.5) * 1.1 + 0.5 + rnd.normal(0, 0.02, out.shape[:2])[..., None], 0, 1)
    c.img = c.img * (1 - k) + out * k


@effect('light-leak', 'warm film light leaks that sweep across', 'leak')
def fx_light_leak(c, e):
    k = math.sin(clamp(c.lt / e.d) * math.pi) ** 1.5
    xx, yy = grid(c)
    cx = lerp(-0.2, 1.2, clamp(c.lt / e.d)) * c.W
    d = ((xx - cx) / (c.W * 0.45)) ** 2 + ((yy - c.H * 0.35) / (c.H * 0.9)) ** 2
    glow = np.exp(-d * 1.6)[..., None]
    leak = glow * np.float32(hexrgb(e.o.get('color'), (255, 120, 40))) / 255
    c.img = 1 - (1 - c.img) * (1 - leak * 0.85 * k)  # screen blend


@effect('glitch-slice', 'digital glitch: sliced rows and RGB split', 'glitch')
def fx_glitch_slice(c, e):
    rnd = np.random.default_rng(c.frame)
    k = fade(c, e, 0.05, 0.1)
    if rnd.random() > 0.8 * k + 0.1: return
    out = c.img.copy()
    for _ in range(int(rnd.integers(4, 10))):
        y = int(rnd.integers(0, c.H)); h = int(rnd.integers(c.H // 60, c.H // 12))
        out[y:y + h] = np.roll(out[y:y + h], int(rnd.uniform(-0.12, 0.12) * c.W), axis=1)
    sh = int(c.W * 0.012 * k)
    out[..., 0] = np.roll(out[..., 0], sh, axis=1); out[..., 2] = np.roll(out[..., 2], -sh, axis=1)
    c.img = out


@effect('duotone', 'two-colour poster look behind you, you stay natural', 'poster')
def fx_duotone(c, e):
    k = fade(c, e, 0.3, 0.3)
    lo = np.float32(hexrgb(e.o.get('shadow'), (30, 20, 90))) / 255
    hi = np.float32(hexrgb(e.o.get('color'), (255, 120, 90))) / 255
    l = luma(c.img); l = np.clip((l - 0.5) * 1.2 + 0.5, 0, 1)
    duo = lo + (hi - lo) * l
    m = c.m[..., None] * (0 if e.o.get('all') else 1)
    c.img = c.img * (1 - k) + (duo * (1 - m) + c.img * m) * k


@effect('color-pop', 'the world goes black and white, you stay in colour', 'selective-color')
def fx_color_pop(c, e):
    k = ease_inout(c.lt / 0.4) * clamp((e.d - c.lt) / 0.3)
    bw = np.repeat(np.clip((luma(c.img) - 0.5) * 1.15 + 0.5, 0, 1), 3, axis=2)
    sat = 1 + 0.18 * k
    l = luma(c.img); pop = np.clip(l + (c.img - l) * sat, 0, 1)
    bgmix = c.img * (1 - k) + bw * k
    c.img = bgmix * (1 - c.m[..., None]) + (c.img * (1 - k) + pop * k) * c.m[..., None]


@effect('letterbox', 'cinematic black bars slide in', 'cinema')
def fx_letterbox(c, e):
    k = ease_out(c.lt / 0.5) * ease_out((e.d - c.lt) / 0.4)
    bar = int(c.H * float(e.o.get('bar', 0.11)) * k)
    if bar < 1: return
    c.img[:bar] = 0; c.img[c.H - bar:] = 0
