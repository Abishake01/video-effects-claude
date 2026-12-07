"""Batch 6: Cinematic Grades & Light (10 effects): teal-orange, bleach-bypass, golden-hour, neon-night,
dream-glow, anamorphic-flare, halation, day-for-night, rim-light, god-rays."""
import math
import numpy as np, cv2
from core import *

V = lambda *a: np.float32(a)


def col(v, default): return np.float32(hexrgb(v, default)) / 255
def screen(a, b): return 1 - (1 - a) * (1 - b)
def mixk(c, out, k): c.img = np.clip(c.img * (1 - k) + out * k, 0, 1)


def soft(img, sigma):
    """Gaussian blur computed at 1/4 resolution (cheap and plenty smooth for glows)."""
    h, w = img.shape[:2]; s = cv2.resize(img, (max(2, w // 4), max(2, h // 4)), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(s, (0, 0), max(0.5, sigma / 4)); return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)


def vig(c, strength):
    xx, yy = grid(c); d = np.clip(((xx - c.W / 2) / (c.W * 0.7)) ** 2 + ((yy - c.H / 2) / (c.H * 0.65)) ** 2, 0, 1)
    return (1 - strength * d)[..., None]


@effect('teal-orange', 'the classic blockbuster look: teal shadows, orange highlights', 'blockbuster')
def fx_teal_orange(c, e):
    k = fade(c, e, 0.4, 0.4) * float(e.o.get('amount', 1.0)); img = c.img; l = luma(img); m = c.m[..., None]
    room = img * V(0.93, 1.0, 1.02) + V(-0.03, 0.015, 0.045) * (1 - l * 0.3)       # room goes teal
    skin = img * V(1.06, 1.0, 0.92) + V(0.04, 0.015, -0.03) * l                    # you go warm
    out = room * (1 - m) + skin * m
    out = out + (1 - l) ** 1.6 * V(-0.04, 0.02, 0.06)
    out = 0.5 + (out - 0.5) * 1.12; lum = luma(out); out = lum + (out - lum) * 1.12
    mixk(c, out, k)


@effect('bleach-bypass', 'gritty, desaturated, high-contrast film look', 'gritty')
def fx_bleach_bypass(c, e):
    k = fade(c, e, 0.4, 0.4); img = c.img; lum = luma(img); des = lum + (img - lum) * 0.4
    ov = np.where(lum < 0.5, 2 * des * lum, 1 - 2 * (1 - des) * (1 - lum))
    out = des * 0.3 + ov * 0.7; out = 0.5 + (out - 0.5) * 1.12
    mixk(c, out * vig(c, 0.25), k)


@effect('golden-hour', 'warm low sun: golden light and a glow from the corner', 'sunset')
def fx_golden_hour(c, e):
    k = fade(c, e, 0.5, 0.5); xx, yy = grid(c); sx, sy = c.W * (1.05 if e.o.get('side', 'right') == 'right' else -0.05), c.H * 0.12
    d = np.hypot(xx - sx, yy - sy) / c.W; glow = np.exp(-d * d * 2.4)[..., None]
    out = c.img * V(1.1, 0.97, 0.78) + 0.03; out = screen(out, glow * V(1.0, 0.62, 0.22) * 0.75)
    out = 0.5 + (out - 0.5) * 1.05
    mixk(c, out * vig(c, 0.2), k)


@effect('neon-night', 'a dark city night: magenta light from one side, cyan from the other', 'cyberpunk')
def fx_neon_night(c, e):
    k = fade(c, e, 0.4, 0.4); xx, yy = grid(c); nx = xx / c.W
    base = c.img * V(0.5, 0.58, 0.9) * 0.9; base = 0.5 + (base - 0.5) * 1.15 - 0.04
    pulse = 0.85 + 0.15 * math.sin(c.lt * 4)
    left = np.exp(-(nx / 0.45) ** 2)[..., None] * col(e.o.get('color'), (255, 40, 170)); right = np.exp(-((1 - nx) / 0.45) ** 2)[..., None] * col(e.o.get('color2'), (30, 210, 255))
    spill = (left + right) * pulse
    person = 0.55 + 0.45 * c.m[..., None]
    base = base * (1 + 0.35 * c.m[..., None])
    out = screen(np.clip(base, 0, 1), spill * 0.55 * person)
    mixk(c, out * vig(c, 0.35), k)


@effect('dream-glow', 'a soft pastel Orton glow, like a dream sequence', 'orton')
def fx_dream_glow(c, e):
    k = fade(c, e, 0.5, 0.5); img = c.img; g = soft(np.clip(img * 1.15, 0, 1), c.W * 0.03)
    out = screen(img, g * 0.75) * 0.92 + 0.07; lum = luma(out); out = lum + (out - lum) * 0.85
    out = out + V(0.05, 0.0, 0.03) * (1 - lum)
    mixk(c, out, k)


@effect('anamorphic-flare', 'a cinematic blue streak flare sweeps across the frame', 'lens-flare')
def fx_anamorphic_flare(c, e):
    p = clamp(c.lt / e.d); a = math.sin(p * math.pi) ** 1.3; xx, yy = grid(c)
    sx = lerp(-0.15, 1.15, ease_inout(p)) * c.W; sy = clamp(c.fy - c.fw * 1.45, c.H * 0.06, c.H * 0.7)
    colr = col(e.o.get('color'), (90, 150, 255))
    streak = np.exp(-(((yy - sy) / (c.H * 0.006)) ** 2)) * np.exp(-(((xx - sx) / (c.W * 0.55)) ** 2))
    core = np.exp(-(((xx - sx) ** 2 + (yy - sy) ** 2) / (2 * (c.W * 0.05) ** 2)))
    ghost = 0
    for f_, r_, w_ in ((0.45, 0.04, 0.5), (-0.35, 0.025, 0.4), (0.9, 0.06, 0.3)):
        gx = c.W / 2 + (c.W / 2 - sx) * f_; ghost = ghost + np.exp(-(((xx - gx) ** 2 + (yy - c.H * 0.5 - (sy - c.H * 0.5) * -f_) ** 2) / (2 * (c.W * r_) ** 2))) * w_
    fl = streak[..., None] * colr * 1.2 + core[..., None] * V(1, 0.95, 0.9) * 0.9 + np.asarray(ghost)[..., None] * colr * 0.35
    c.img = np.clip(screen(c.img, np.clip(fl, 0, 1) * a), 0, 1)


@effect('halation', 'film halation: bright areas bleed a soft red-orange glow', 'film-glow')
def fx_halation(c, e):
    k = fade(c, e, 0.4, 0.4); lum = luma(c.img); thr = min(0.8, float(np.percentile(lum[::6, ::6], 85)))
    hi = np.clip((lum - thr) / max(0.08, 0.98 - thr), 0, 1)
    g1, g2 = soft(hi, c.W * 0.02).reshape(hi.shape), soft(hi, c.W * 0.06).reshape(hi.shape)
    dark = (1 - lum) ** 0.8                                                     # the glow spills into the dark side of a bright edge
    out = c.img + (g1 * 0.9 + g2 * 0.7) * dark * V(1.0, 0.26, 0.08) * float(e.o.get('amount', 1.5))
    out = out + (g1 * 0.12) * V(1.0, 0.4, 0.15)
    mixk(c, out, k)


@effect('day-for-night', 'turn day into moonlit night: dark, blue and quiet', 'moonlight')
def fx_day_for_night(c, e):
    k = fade(c, e, 0.5, 0.5); lum = luma(c.img); xx, yy = grid(c)
    moon = np.exp(-(((xx - c.W * 0.2) ** 2 + (yy - c.H * 0.12) ** 2) / (2 * (c.W * 0.35) ** 2)))[..., None]
    night = (lum * V(0.28, 0.42, 0.75) + c.img * V(0.08, 0.1, 0.16)) * (0.5 + 0.28 * c.m[..., None])
    out = screen(night, moon * V(0.12, 0.17, 0.3) * (0.4 + 0.6 * c.m[..., None] + 0.4))
    mixk(c, out * vig(c, 0.5), k)


@effect('rim-light', 'a coloured backlight glows around your outline', 'backlight')
def fx_rim_light(c, e):
    k = fade(c, e, 0.3, 0.3); m = c.m; xx, yy = grid(c); nx = (xx / c.W)[..., None]
    outer = np.clip(soft(m, c.fw * 0.18) * (1 - m) * 1.8, 0, 1)[..., None]
    inner = np.clip(m * (1 - soft(m, c.fw * 0.05)) * 4, 0, 1)[..., None]
    colr = col(e.o.get('color'), (0, 220, 255)) * (1 - nx) + col(e.o.get('color2'), (255, 40, 180)) * nx
    pulse = 0.85 + 0.15 * math.sin(c.lt * 5); base = c.img * (0.85 + 0.15 * c.m[..., None])
    out = screen(base, colr * (outer * 0.9 + inner * 0.8) * pulse)
    mixk(c, out, k)


@effect('god-rays', 'volumetric light shafts stream in from the top corner', 'light-shafts')
def fx_god_rays(c, e):
    k = fade(c, e, 0.5, 0.5); xx, yy = grid(c)
    lx, ly = c.W * (0.95 if e.o.get('side', 'right') == 'right' else 0.05), -c.H * 0.08
    dx, dy = xx - lx, yy - ly; ang = np.arctan2(dy, dx); dist = np.hypot(dx, dy) / math.hypot(c.W, c.H)
    shafts = 0.55 + 0.45 * np.sin(ang * 11 + c.lt * 0.4) * np.sin(ang * 5 - c.lt * 0.25 + 1.3); shafts = np.clip(shafts, 0, 1) ** 1.6
    rays = shafts * np.exp(-dist * 1.7) * (1 - 0.65 * c.m)
    src = np.exp(-(dist ** 2) / (2 * 0.12 ** 2))
    fl = (rays * 0.7 + src * 0.6)[..., None] * col(e.o.get('color'), (255, 225, 170))
    mixk(c, screen(c.img * V(0.82, 0.8, 0.8), np.clip(fl * 1.3, 0, 1)), k)
