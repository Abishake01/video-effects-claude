"""Batch 11: Finishing Touches (8 effects): film-leader, rec-overlay, viewfinder, timecode-glitch,
vignette-pulse, beat-zoom, title-card, end-screen.  (Batches 1 to 11 make the 108.)"""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from core import *

WHITE = (255, 255, 255)
S = 4


def mixk(c, out, k): c.img = np.clip(c.img * (1 - k) + out * k, 0, 1)
def end_fade(c, e, t=0.25): return clamp((e.d - c.lt) / t)
def tc(sec, fps): f = int(round(sec * fps)); return f'{f // (fps * 3600):02d}:{f // (fps * 60) % 60:02d}:{f // fps % 60:02d}:{f % fps:02d}'


def layer(c): return Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0))
def put(c, im, behind=False, alpha=1.0): comp(c, im, 0, 0, alpha=alpha, behind=behind)


def lowgrid(c):
    h, w = c.H // S, c.W // S; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); return xx * S, yy * S


def up(c, a): return cv2.resize(a, (c.W, c.H), interpolation=cv2.INTER_LINEAR)


def txt(d, xy, s, size, fill=WHITE, kind='mono', anchor='lm', shadow=True):
    if shadow: d.text((xy[0] + size * 0.06, xy[1] + size * 0.06), s, font=font(kind, size), fill=(0, 0, 0, 200), anchor=anchor)
    d.text(xy, s, font=font(kind, size), fill=tuple(fill) + (255,), anchor=anchor)


def brackets(d, x0, y0, x1, y1, L, w, colr):
    for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(px, py + dy * L), (px, py), (px + dx * L, py)], fill=tuple(colr) + (255,), width=int(w), joint='curve')


def round_paste(canvas, panel, x, y, radius):
    h, w = panel.shape[:2]; m = np.zeros((h, w), np.float32); r = int(radius); cv2.rectangle(m, (r, r), (w - 1 - r, h - 1 - r), 1, -1)
    m = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))), (0, 0), 1.0)[..., None]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(canvas.shape[1], x + w), min(canvas.shape[0], y + h)
    if x1 <= x0 or y1 <= y0: return
    mm = m[y0 - y:y1 - y, x0 - x:x1 - x]; reg = canvas[y0:y1, x0:x1]; reg[:] = reg * (1 - mm) + panel[y0 - y:y1 - y, x0 - x:x1 - x] * mm


@effect('film-leader', 'an old film countdown leader: sweep, crosshair and a big number behind you', 'countdown-leader')
def fx_film_leader(c, e):
    k = fade(c, e, 0.25, 0.25); n0 = int(e.o.get('from', 3)); step = e.d / n0; idx = min(n0 - 1, int(c.lt / step)); num = n0 - idx; loc = (c.lt - idx * step) / step
    lum = luma(c.img); sep = lum * np.float32([1.0, 0.9, 0.74]) * 0.85; rnd = np.random.default_rng(c.frame); grain = cv2.resize(rnd.normal(0, 1, (c.H // 3, c.W // 3)).astype(np.float32), (c.W, c.H))[..., None]
    out = np.clip(sep + grain * 0.05, 0, 1); out = out * (1 - 0.35 * np.clip(((grid(c)[0] - c.W / 2) / (c.W * 0.7)) ** 2 + ((grid(c)[1] - c.H / 2) / (c.H * 0.7)) ** 2, 0, 1)[..., None])
    mixk(c, out, k)
    cx, cy = c.W / 2, c.H * 0.45; xx, yy = lowgrid(c); ang = np.arctan2(yy - cy, xx - cx); d = ((loc * 2 * math.pi - (ang + math.pi / 2)) % (2 * math.pi)); wedge = np.exp(-d * 2.2) * (np.hypot(xx - cx, yy - cy) < c.W * 0.62)
    colr = np.broadcast_to(np.float32([1.0, 0.96, 0.85]), (c.H // S, c.W // S, 3)).copy(); a = (wedge * 0.38)[..., None]
    comp(c, np.dstack([up(c, colr), up(c, a[..., 0])]).astype(np.float32), 0, 0, alpha=k, behind=True)
    im = layer(c); dr = ImageDraw.Draw(im); lw = max(3, int(c.W * 0.006)); R = c.W * 0.34
    for r_ in (R, R * 1.12): dr.ellipse([cx - r_, cy - r_, cx + r_, cy + r_], outline=(250, 240, 215, 220), width=lw)
    dr.line([(0, cy), (c.W, cy)], fill=(250, 240, 215, 200), width=lw); dr.line([(cx, 0), (cx, c.H)], fill=(250, 240, 215, 200), width=lw)
    ang_ = loc * 2 * math.pi - math.pi / 2; dr.line([(cx, cy), (cx + R * 1.12 * math.cos(ang_), cy + R * 1.12 * math.sin(ang_))], fill=(255, 250, 235, 255), width=lw * 2)
    put(c, im, behind=True, alpha=k)
    n = text_img(str(num), c.W * 0.7, 'bold', (252, 244, 225), shadow=0); place(c, n, cx, cy, 1 + 0.05 * math.sin(loc * math.pi), alpha=k * 0.95, behind=True)


@effect('rec-overlay', 'camcorder viewfinder: blinking REC, running timecode and battery', 'camcorder')
def fx_rec_overlay(c, e):
    im = layer(c); d = ImageDraw.Draw(im); m = c.W * 0.05; fs = c.W * 0.065; on = int((c.t + c.lt) * 1.6) % 2 == 0
    if on: r = fs * 0.34; d.ellipse([m, m + fs * 0.1, m + 2 * r, m + fs * 0.1 + 2 * r], fill=(235, 30, 40, 255))
    txt(d, (m + fs * 0.95, m + fs * 0.45), 'REC', fs, WHITE, 'mono'); txt(d, (m, m + fs * 1.55), tc(c.t, int(round(c.fps))), fs * 0.68, WHITE, 'mono')
    bx, by, bw, bh = c.W - m - fs * 1.6, m + fs * 0.1, fs * 1.4, fs * 0.7; d.rounded_rectangle([bx, by, bx + bw, by + bh], bh * 0.18, outline=WHITE + (255,), width=max(2, int(c.W * 0.004))); d.rectangle([bx + bw, by + bh * 0.3, bx + bw + fs * 0.1, by + bh * 0.7], fill=WHITE + (255,))
    for j in range(3): d.rectangle([bx + bh * 0.14 + j * bw * 0.3, by + bh * 0.2, bx + bh * 0.14 + j * bw * 0.3 + bw * 0.24, by + bh * 0.8], fill=WHITE + (255,))
    txt(d, (c.W - m, m + fs * 1.5), 'SP  1080', fs * 0.55, WHITE, 'mono', 'rm'); brackets(d, m * 0.6, m * 0.6, c.W - m * 0.6, c.H - m * 0.6, fs * 0.9, max(3, c.W * 0.005), WHITE)
    put(c, im, alpha=clamp(c.lt / 0.15) * end_fade(c, e))


@effect('viewfinder', 'a camera viewfinder: grid, focus box that locks green, and exposure info', 'focus')
def fx_viewfinder(c, e):
    im = layer(c); d = ImageDraw.Draw(im); lock = ease_out(c.lt / 0.55); a = clamp(c.lt / 0.1) * end_fade(c, e)
    for g in (1, 2): d.line([(c.W * g / 3, 0), (c.W * g / 3, c.H)], fill=(255, 255, 255, 70), width=2); d.line([(0, c.H * g / 3), (c.W, c.H * g / 3)], fill=(255, 255, 255, 70), width=2)
    hw, hh = c.fw * lerp(1.5, 0.82, lock), c.fw * lerp(1.9, 1.08, lock); cx, cy = c.fx, c.fy - c.fw * 0.1; done = lock > 0.98
    colr = (70, 230, 120) if done else WHITE; brackets(d, cx - hw, cy - hh, cx + hw, cy + hh, c.fw * 0.28, max(4, c.W * 0.007), colr)
    fs = c.W * 0.04; y = c.H - c.W * 0.07; txt(d, (c.W * 0.06, y), 'ISO 400   1/60   F2.8', fs, WHITE, 'mono'); txt(d, (c.W * 0.94, y), 'AF-C' if not done else 'AF  LOCK', fs, colr, 'mono', 'rm')
    for j, v in enumerate(range(-3, 4)): x = c.W * (0.38 + 0.04 * j); d.line([(x, y - fs * 1.7), (x, y - fs * (1.7 - (0.7 if v == 0 else 0.4)))], fill=WHITE + (230,), width=3)
    put(c, im, alpha=a)


@effect('timecode-glitch', 'a glitchy running timecode flickers along the bottom', 'timecode')
def fx_timecode_glitch(c, e):
    rnd = np.random.default_rng(c.frame); s = tc(c.t, int(round(c.fps))); fs = c.W * 0.075; base = text_img(s, fs, 'mono', WHITE, shadow=4); y = c.H - base.height * 0.9; x = c.W * 0.5; a = clamp(c.lt / 0.1) * end_fade(c, e)
    if rnd.random() < 0.08: return
    j = c.W * 0.012 * (1 + 3 * (rnd.random() < 0.15)); red = Image.new('RGBA', base.size, (255, 30, 60, 0)); red.putalpha(base.split()[3]); cy_ = Image.new('RGBA', base.size, (0, 240, 255, 0)); cy_.putalpha(base.split()[3])
    place(c, red, x - j, y, alpha=0.8 * a); place(c, cy_, x + j, y, alpha=0.8 * a); place(c, base, x + (rnd.uniform(-1, 1) * c.W * 0.01 if rnd.random() < 0.2 else 0), y, alpha=a)
    if rnd.random() < 0.3: yy = int(rnd.uniform(0.7, 1.0) * c.H); h = int(c.H * rnd.uniform(0.005, 0.03)); c.img[yy:yy + h] = np.roll(c.img[yy:yy + h], int(rnd.uniform(-0.1, 0.1) * c.W), axis=1)


def _heart(phase):
    def bump(c0): d = min(abs(phase - c0), 1 - abs(phase - c0)); return math.exp(-(d / 0.06) ** 2)
    return clamp(bump(0.0) + 0.6 * bump(0.2))


@effect('vignette-pulse', 'the edges darken to a heartbeat rhythm', 'heartbeat')
def fx_vignette_pulse(c, e):
    bpm = float(e.o.get('bpm', 72)); b = _heart((c.lt * bpm / 60) % 1); k = fade(c, e, 0.3, 0.3); xx, yy = grid(c)
    face_cam(c, 1 + 0.018 * b * k, 0.45)
    xx, yy = grid(c); dd = np.clip(((xx - c.W / 2) / (c.W * 0.62)) ** 2 + ((yy - c.H / 2) / (c.H * 0.6)) ** 2, 0, 1.4)[..., None]
    tint = np.float32(hexrgb(e.o.get('color'), (90, 0, 10))) / 255; s = (0.35 + 0.9 * b) * k
    c.img = c.img * (1 - s * dd) + tint * s * dd * 0.45


@effect('beat-zoom', 'a punchy zoom and flash on every beat of your bpm', 'pulse')
def fx_beat_zoom(c, e):
    bpm = float(e.o.get('bpm', 120)); ph = (c.lt * bpm / 60) % 1; k = fade(c, e, 0.1, 0.1); amt = float(e.o.get('amount', 0.07)) * k
    z = 1 + amt * math.exp(-ph * 6); camera(c, z, (c.W / 2 + c.fx) / 2, (c.H / 2 + c.fy) / 2)
    c.img = np.clip(c.img + 0.07 * k * math.exp(-ph * 12), 0, 1)


@effect('title-card', 'a cinematic title with letter-spaced serif type and thin rules', 'title')
def fx_title_card(c, e):
    title = e.o.get('text', 'THE REAL STORY').upper(); sub = e.o.get('sub', 'a short film'); a = clamp(c.lt / 0.5) * end_fade(c, e, 0.4); track = lerp(0.35, 0.18, ease_out(c.lt / 1.2))
    band = np.clip((grid(c)[1] / c.H - 0.62) / 0.38, 0, 1)[..., None] ** 1.3; c.img = c.img * (1 - 0.6 * a * band)
    fs = c.W * 0.075; f = font('didone', fs); widths = [f.getlength(ch) + fs * track for ch in title]; tw = sum(widths) - fs * track
    im = layer(c); d = ImageDraw.Draw(im); y = c.H * 0.84; x = c.W / 2 - tw / 2
    for ch, w_ in zip(title, widths): d.text((x, y), ch, font=f, fill=(250, 244, 232, 255), anchor='ls'); x += w_
    ln = ease_out((c.lt - 0.2) / 0.7) * tw * 0.62; d.line([(c.W / 2 - ln, y - fs * 1.15), (c.W / 2 + ln, y - fs * 1.15)], fill=(250, 244, 232, 200), width=2); d.line([(c.W / 2 - ln, y + fs * 0.5), (c.W / 2 + ln, y + fs * 0.5)], fill=(250, 244, 232, 200), width=2)
    d.text((c.W / 2, y + fs * 1.0), sub.upper(), font=font('mono', fs * 0.3), fill=(250, 244, 232, int(255 * clamp((c.lt - 0.6) / 0.5))), anchor='mm')
    put(c, im, alpha=a)


@effect('end-screen', 'an end-screen layout: your video shrinks, next-video cards and a follow circle appear', 'outro')
def fx_end_screen(c, e):
    k = ease_inout(c.lt / 0.5); name = e.o.get('text', 'Thanks for watching|@yourhandle').split('|'); xx, yy = grid(c)
    bg = np.stack([0.07 + 0.05 * yy / c.H, 0.07 + 0.02 * yy / c.H, 0.12 + 0.08 * yy / c.H], -1).astype(np.float32); pw = int(c.W * 0.86); ph = int(pw * 0.78)
    cw = c.W * 0.78; chh = cw * ph / pw; x0 = int(clamp(c.fx - cw / 2, 0, c.W - cw)); y0 = int(clamp(c.fy - chh * 0.38, 0, c.H - chh)); crop = cv2.resize(c.img[y0:y0 + int(chh), x0:x0 + int(cw)], (pw, ph), interpolation=cv2.INTER_AREA)
    px, py = (c.W - pw) // 2, int(c.H * 0.07); round_paste(bg, crop, px, py, pw * 0.04)
    cards = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); d = ImageDraw.Draw(cards); cwid = int(c.W * 0.42); chgt = int(cwid * 0.58); y1 = py + ph + int(c.H * 0.035)
    for i, lab in enumerate(('Next video', 'Best of')):
        x1 = int(c.W * 0.06) + i * (cwid + int(c.W * 0.04)); d.rounded_rectangle([x1, y1, x1 + cwid, y1 + chgt], cwid * 0.05, fill=(34, 36, 48, 255), outline=(255, 255, 255, 45), width=2)
        r = chgt * 0.17; cx_, cy_ = x1 + cwid / 2, y1 + chgt * 0.42; d.ellipse([cx_ - r, cy_ - r, cx_ + r, cy_ + r], fill=(255, 255, 255, 235)); d.polygon([(cx_ - r * 0.32, cy_ - r * 0.5), (cx_ - r * 0.32, cy_ + r * 0.5), (cx_ + r * 0.55, cy_)], fill=(34, 36, 48, 255))
        d.text((cx_, y1 + chgt * 0.85), lab, font=font('ui', chgt * 0.12), fill=(230, 232, 240, 255), anchor='mm')
    y2 = y1 + chgt + int(c.H * 0.03); r = c.W * 0.075; cx2 = c.W * 0.16; d.ellipse([cx2 - r, y2, cx2 + r, y2 + 2 * r], fill=(10, 132, 255, 255)); d.text((cx2, y2 + r), '+', font=font('bold', r * 1.1), fill=WHITE + (255,), anchor='mm')
    d.text((cx2 + r * 1.4, y2 + r * 0.7), name[0], font=font('ui', c.W * 0.045), fill=WHITE + (255,), anchor='lm'); d.text((cx2 + r * 1.4, y2 + r * 1.4), (name + [''])[1], font=font('ui', c.W * 0.035), fill=(160, 164, 180, 255), anchor='lm')
    a = np.asarray(cards, np.float32) / 255; al = a[..., 3:4] * clamp((c.lt - 0.3) / 0.4); bg = bg * (1 - al) + a[..., :3] * al
    kk = k * ease_inout((e.d - c.lt) / 0.4); c.img = c.img * (1 - kk) + bg * kk
