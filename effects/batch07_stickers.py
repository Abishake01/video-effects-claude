"""Batch 7: Stickers & Emoji Reactions (10 effects): emoji-reaction, reaction-rain, speech-bubble, thought-cloud,
circle-callout, arrow-point, underline-scribble, sparkles, exclaim-pop, sticker-pack.

All artwork is drawn in code (no emoji font needed), so it looks the same on every machine.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from core import *

SS = 4  # supersampling for the artwork


def _canvas(size): return Image.new('RGBA', (size * SS, size * SS), (0, 0, 0, 0))
def _done(im, size): return im.resize((size, size), Image.LANCZOS)


def _face_base(d, S, top=(255, 214, 74), edge=(242, 150, 24)):
    d.ellipse([S * 0.02, S * 0.02, S * 0.98, S * 0.98], fill=edge + (255,))
    d.ellipse([S * 0.05, S * 0.04, S * 0.95, S * 0.93], fill=top + (255,))
    d.ellipse([S * 0.2, S * 0.1, S * 0.62, S * 0.4], fill=(255, 235, 150, 120))


def art(kind, size):
    """Draw a sticker: smile laugh wow cool love fire heart star bolt check hundred."""
    S = size * SS; im = _canvas(size); d = ImageDraw.Draw(im)
    dark = (60, 35, 20, 255)
    if kind in ('smile', 'laugh', 'wow', 'cool', 'love'):
        _face_base(d, S)
        if kind == 'cool':
            d.rounded_rectangle([S * 0.14, S * 0.32, S * 0.46, S * 0.5], S * 0.05, fill=(20, 20, 24, 255)); d.rounded_rectangle([S * 0.54, S * 0.32, S * 0.86, S * 0.5], S * 0.05, fill=(20, 20, 24, 255))
            d.rectangle([S * 0.46, S * 0.35, S * 0.54, S * 0.39], fill=(20, 20, 24, 255))
        elif kind == 'love':
            h = heart_img(int(S * 0.26), (255, 40, 80)); im.alpha_composite(h, (int(S * 0.17), int(S * 0.3))); im.alpha_composite(h, (int(S * 0.57), int(S * 0.3)))
        elif kind == 'wow':
            for cx in (0.34, 0.66): d.ellipse([S * (cx - 0.07), S * 0.3, S * (cx + 0.07), S * 0.5], fill=dark)
        else:
            for cx in (0.34, 0.66): d.ellipse([S * (cx - 0.06), S * 0.3, S * (cx + 0.06), S * 0.48], fill=dark)
        if kind == 'smile' or kind == 'cool' or kind == 'love': d.arc([S * 0.24, S * 0.4, S * 0.76, S * 0.8], 20, 160, fill=dark, width=int(S * 0.045))
        elif kind == 'laugh':
            d.chord([S * 0.22, S * 0.46, S * 0.78, S * 0.86], 0, 180, fill=dark); d.chord([S * 0.3, S * 0.6, S * 0.7, S * 0.84], 0, 180, fill=(235, 80, 90, 255))
        elif kind == 'wow': d.ellipse([S * 0.4, S * 0.58, S * 0.6, S * 0.82], fill=dark)
    elif kind == 'heart':
        im = heart_img(size, (255, 45, 85)); hi = ImageDraw.Draw(im); hi.ellipse([size * 0.2, size * 0.18, size * 0.38, size * 0.32], fill=(255, 170, 190, 190)); return im
    elif kind == 'star':
        d.polygon(star_poly(S / 2, S * 0.54, S * 0.48), fill=(255, 190, 20, 255), outline=(220, 130, 0, 255)); d.polygon(star_poly(S / 2, S * 0.54, S * 0.3), fill=(255, 226, 90, 255))
    elif kind == 'bolt':
        pts = [(0.58, 0.0), (0.18, 0.56), (0.45, 0.56), (0.34, 1.0), (0.84, 0.4), (0.55, 0.4)]
        d.polygon([(x * S, y * S) for x, y in pts], fill=(255, 224, 40, 255), outline=(230, 140, 0, 255), width=int(S * 0.03))
    elif kind == 'check':
        d.ellipse([S * 0.04, S * 0.04, S * 0.96, S * 0.96], fill=(48, 200, 96, 255)); d.line([(S * 0.26, S * 0.52), (S * 0.43, S * 0.7), (S * 0.76, S * 0.32)], fill=(255, 255, 255, 255), width=int(S * 0.11), joint='curve')
    elif kind == 'fire':
        out = [(0.5, 0.0), (0.62, 0.22), (0.8, 0.4), (0.9, 0.65), (0.8, 0.9), (0.5, 1.0), (0.2, 0.9), (0.1, 0.65), (0.22, 0.45), (0.3, 0.55), (0.36, 0.3)]
        d.polygon([(x * S, y * S) for x, y in out], fill=(255, 110, 20, 255)); inn = [(0.5, 0.42), (0.68, 0.66), (0.62, 0.92), (0.5, 0.96), (0.36, 0.9), (0.32, 0.66)]
        d.polygon([(x * S, y * S) for x, y in inn], fill=(255, 220, 70, 255))
    elif kind == 'hundred':
        t = text_img('100', size * 0.62, 'bold', (255, 50, 60), stroke=2, stroke_fill=(255, 255, 255)); u = Image.new('RGBA', (size, size), (0, 0, 0, 0)); u.alpha_composite(t, ((size - t.width) // 2, (size - t.height) // 2 - int(size * 0.05)))
        ImageDraw.Draw(u).line([(size * 0.12, size * 0.82), (size * 0.88, size * 0.82)], fill=(255, 50, 60, 255), width=max(3, size // 14)); return u
    elif kind == 'sparkle':
        pts = []
        for i in range(8):
            a = i * math.pi / 4 - math.pi / 2; r = S * (0.5 if i % 2 == 0 else 0.1); pts.append((S / 2 + r * math.cos(a), S / 2 + r * math.sin(a)))
        d.polygon(pts, fill=(255, 255, 255, 255))
    return _done(im, size)


def diecut(im, border):
    """A white sticker border around any RGBA artwork, with a soft shadow."""
    pad = border * 2 + 2; w, h = im.width + 2 * pad, im.height + 2 * pad
    a = Image.new('L', (w, h), 0); a.paste(im.split()[3], (pad, pad))
    k = border * 2 + 1; a = a.filter(ImageFilter.MaxFilter(k if k % 2 else k + 1)).filter(ImageFilter.GaussianBlur(1))
    out = Image.new('RGBA', (w, h), (255, 255, 255, 0)); out.putalpha(a); out.alpha_composite(im, (pad, pad))
    return shadowed(out, 6, 5, 110)


def poly_layer(pts, width, color, outline=None):
    """Draw a polyline into a tight RGBA image; returns (image, x0, y0)."""
    pad = int(width * 3) + 4; xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = int(min(xs)) - pad, int(min(ys)) - pad; w, h = int(max(xs) - x0) + pad, int(max(ys) - y0) + pad
    im = Image.new('RGBA', (max(2, w), max(2, h)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = [(x - x0, y - y0) for x, y in pts]
    if len(q) > 1:
        if outline: d.line(q, fill=tuple(outline) + (255,), width=int(width + 6), joint='curve')
        d.line(q, fill=tuple(color) + (255,), width=int(width), joint='curve')
        for p in (q[0], q[-1]):
            r = width / 2
            if outline: d.ellipse([p[0] - r - 3, p[1] - r - 3, p[0] + r + 3, p[1] + r + 3], fill=tuple(outline) + (255,))
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=tuple(color) + (255,))
    return im, x0, y0


def wrap_lines(t): return t.split('|')


# ------------------------------------------------------------------ effects
@effect('emoji-reaction', 'an emoji pops beside your head and floats up', 'emoji')
def fx_emoji_reaction(c, e):
    kind = e.o.get('emoji', 'laugh'); size = int(c.W * float(e.o.get('size', 0.2)))
    im = cached(e, 'im', lambda: diecut(art(kind, size), max(3, size // 22)))
    side = 1 if c.fx < c.W * 0.55 else -1
    k = ease_back(c.lt / 0.3); rise = c.lt * c.H * 0.05
    x = clamp(c.fx + side * (c.fw * 1.5 + size * 0.5), size * 0.6, c.W - size * 0.6) + math.sin(c.lt * 4) * c.W * 0.01
    place(c, im, x, c.fy - c.fw * 0.2 - rise, 0.3 + 0.7 * k, math.sin(c.lt * 3) * 8, alpha=clamp(c.lt / 0.08) * clamp((e.d - c.lt) / 0.3), guard=True)


@effect('reaction-rain', 'live-stream style reactions float up the screen', 'reactions')
def fx_reaction_rain(c, e):
    kinds = e.o.get('emoji', 'heart|fire|star|laugh').split('|')
    ims = cached(e, 'ims', lambda: {k: art(k, int(c.W * 0.11)) for k in kinds}); rnd = random.Random(11)
    n = int(e.o.get('count', 22)); life = 2.2
    for i in range(n):
        t0 = rnd.uniform(0, max(0.1, e.d - 0.6)); x0 = rnd.uniform(0.08, 0.92); sz = rnd.uniform(0.55, 1.0); kind = kinds[i % len(kinds)]; ph = rnd.uniform(0, 6.28)
        age = c.lt - t0
        if age < 0 or age > life: continue
        y = c.H * (1.05 - 1.1 * ease_out(age / life) ** 0.8); x = x0 * c.W + math.sin(age * 3 + ph) * c.W * 0.035
        place(c, ims[kind], x, y, sz * ease_back(age / 0.25), math.sin(age * 2 + ph) * 12, alpha=clamp(age / 0.12) * clamp((life - age) / 0.5), guard=True)


@effect('speech-bubble', 'a comic speech bubble pops up beside your head', 'say')
def fx_speech_bubble(c, e):
    lines = wrap_lines(e.o.get('text', 'wait what?!')); side = 1 if c.fx < c.W * 0.5 else -1
    def build():
        fs = c.W * 0.07; w = int(max(font('bold', fs).getlength(l) for l in lines) + fs * 1.6); h = int(fs * (1.7 + 1.15 * (len(lines) - 1)) + fs * 0.4)
        tail = int(fs * 1.1); im = Image.new('RGBA', (w + 8, h + tail + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        tx = w * (0.22 if side == 1 else 0.78)
        d.rounded_rectangle([4, 4, w + 4, h + 4], h * 0.35, fill=(255, 255, 255, 255), outline=(20, 20, 24, 255), width=5)
        d.polygon([(tx - fs * 0.5, h + 2), (tx + fs * 0.3 * (-side), h + tail + 4), (tx + fs * 0.5, h + 2)], fill=(255, 255, 255, 255), outline=(20, 20, 24, 255))
        d.line([(tx - fs * 0.5 + 3, h + 3), (tx + fs * 0.5 - 3, h + 3)], fill=(255, 255, 255, 255), width=8)
        for j, l in enumerate(lines): d.text((w / 2 + 4, h * (0.5 if len(lines) == 1 else 0.3 + 0.4 * j)), l, font=font('bold', fs), fill=(20, 20, 24, 255), anchor='mm')
        return shadowed(im, 8, 6, 100)
    im = cached(e, 'im', build); k = ease_back(c.lt / 0.3)
    x = clamp(c.fx + side * (c.fw * 0.72 + im.width * 0.5), im.width * 0.5 + 4, c.W - im.width * 0.5 - 4)
    place(c, im, x, c.fy - c.fw * 1.0, 0.3 + 0.7 * k, side * -3 + math.sin(c.lt * 6) * 1.2, alpha=clamp(c.lt / 0.08) * clamp((e.d - c.lt) / 0.2))


@effect('thought-cloud', 'a thought cloud with trailing bubbles floats by your head', 'thought')
def fx_thought_cloud(c, e):
    lines = wrap_lines(e.o.get('text', 'hmm...|what if?')); side = 1 if c.fx < c.W * 0.5 else -1
    def build():
        fs = c.W * 0.06; tw = max(font('hand', fs).getlength(l) for l in lines); w = int(tw + fs * 2.4); h = int(fs * (2.6 + 1.1 * (len(lines) - 1)))
        im = Image.new('RGBA', (w + 20, h + int(fs * 2.2)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        blobs = [(w * 0.2, h * 0.55, h * 0.36), (w * 0.38, h * 0.3, h * 0.38), (w * 0.62, h * 0.3, h * 0.38), (w * 0.8, h * 0.55, h * 0.36), (w * 0.5, h * 0.62, h * 0.4)]
        trail = [(w * (0.3 if side == 1 else 0.7), h + fs * 0.45, fs * 0.38), (w * (0.22 if side == 1 else 0.78), h + fs * 1.1, fs * 0.27), (w * (0.16 if side == 1 else 0.84), h + fs * 1.65, fs * 0.17)]
        for x, y, r in blobs + trail: d.ellipse([x - r - 5 + 10, y - r - 5 + 10, x + r + 5 + 10, y + r + 5 + 10], fill=(20, 20, 24, 255))
        for x, y, r in blobs + trail: d.ellipse([x - r + 10, y - r + 10, x + r + 10, y + r + 10], fill=(255, 255, 255, 255))
        for j, l in enumerate(lines): d.text((w / 2 + 10, h * (0.5 if len(lines) == 1 else 0.38 + 0.3 * j)), l, font=font('hand', fs), fill=(20, 20, 24, 255), anchor='mm')
        return shadowed(im, 8, 6, 90)
    im = cached(e, 'im', build); k = ease_back(c.lt / 0.35)
    x = clamp(c.fx + side * (c.fw * 0.9 + im.width * 0.5), im.width * 0.5, c.W - im.width * 0.5)
    place(c, im, x, c.fy - c.fw * 1.5 - im.height * 0.1, 0.3 + 0.7 * k, alpha=clamp(c.lt / 0.1) * clamp((e.d - c.lt) / 0.25), guard=True)


@effect('circle-callout', 'a hand-drawn red circle scribbles itself around a spot', 'ring')
def fx_circle_callout(c, e):
    cx = float(e.o['x']) * c.W if 'x' in e.o else c.fx; cy = float(e.o['y']) * c.H if 'y' in e.o else c.fy - c.fw * 0.15
    rx = float(e.o.get('rx', 0)) * c.W or c.fw * 1.2; ry = float(e.o.get('ry', 0)) * c.W or c.fw * 1.55
    p = ease_inout(c.lt / 0.7); n = int(120 * p) + 2; col_ = hexrgb(e.o.get('color'), (255, 50, 60)); rnd = random.Random(2)
    wob = [rnd.uniform(-1, 1) for _ in range(6)]
    pts = []
    for i in range(n):
        t = i / 119 * 2 * math.pi * 1.1 - math.pi * 0.6; r = 1 + 0.035 * math.sin(3 * t + wob[0]) + 0.025 * math.sin(5 * t + wob[1]) + 0.05 * (i / 119)
        pts.append((cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)))
    im, x0, y0 = poly_layer(pts, max(5, c.W * 0.011), col_, (255, 255, 255))
    a = clamp((e.d - c.lt) / 0.25); comp(c, shadowed(im, 3, 2, 90), x0 - 8 - 3, y0 - 8 - 3 + 0, alpha=a)
    if e.o.get('text') and p > 0.9:
        t = text_img(e.o['text'], c.W * 0.06, 'hand', col_, stroke=5, stroke_fill=(255, 255, 255)); place(c, t, cx, cy - ry * 1.2 - t.height * 0.3, ease_back((c.lt - 0.6) / 0.25), -4, alpha=a, guard=True)


@effect('arrow-point', 'a hand-drawn arrow swoops in and points at you, with a label', 'pointer')
def fx_arrow_point(c, e):
    side = 1 if c.fx < c.W * 0.55 else -1; col_ = hexrgb(e.o.get('color'), (255, 214, 10))
    ex, ey = c.fx + side * c.fw * 0.78, c.fy - c.fw * 0.25
    sx, sy = clamp(c.fx + side * c.W * 0.34, c.W * 0.16, c.W * 0.84), max(c.H * 0.14, c.fy - c.fw * 1.9)
    cx_, cy_ = sx + side * c.W * 0.02, ey + (sy - ey) * 0.15 + 0
    p = ease_out(c.lt / 0.55); n = max(2, int(40 * p)); pts = []
    for i in range(n + 1):
        t = i / 40; pts.append(((1 - t) ** 2 * sx + 2 * (1 - t) * t * cx_ + t * t * ex, (1 - t) ** 2 * sy + 2 * (1 - t) * t * cy_ + t * t * ey))
    w = max(6, c.W * 0.013); layers = poly_layer(pts, w, col_, INK); a = clamp((e.d - c.lt) / 0.25) * clamp(c.lt / 0.05)
    comp(c, layers[0], layers[1], layers[2], alpha=a)
    if p > 0.97:  # arrow head
        ax, ay = pts[-1]; bx, by = pts[-4]; ang = math.atan2(ay - by, ax - bx); L = c.W * 0.06
        head = [(ax, ay), (ax - L * math.cos(ang - 0.5), ay - L * math.sin(ang - 0.5)), (ax - L * math.cos(ang + 0.5), ay - L * math.sin(ang + 0.5))]
        hl, hx, hy = poly_layer(head + [head[0]], 4, col_, INK); comp(c, hl, hx, hy, alpha=a)
    t = e.o.get('text', 'THIS GUY')
    lab = cached(e, 'lab', lambda: text_img(t, c.W * 0.07, 'hand', col_, stroke=6, stroke_fill=INK, shadow=4))
    place(c, lab, clamp(sx, lab.width / 2, c.W - lab.width / 2), sy - c.W * 0.05, ease_back((c.lt - 0.1) / 0.3), -5 * side, alpha=a, guard=True)


@effect('underline-scribble', 'handwritten words get a wavy double underline drawn in', 'scribble-underline')
def fx_underline_scribble(c, e):
    txt = e.o.get('text', 'this is key'); tc = contrast(c); sc = (255, 255, 255) if tc == INK else INK
    im = cached(e, 'im', lambda: fit_text(txt, c.W * 0.8, 'hand', 160, fill=tc, stroke=4, stroke_fill=sc, shadow=3))
    cy = above_head(c, im.height + c.W * 0.05); a = clamp((e.d - c.lt) / 0.2); k = ease_back(c.lt / 0.25)
    place(c, im, c.fx, cy, 0.6 + 0.4 * k, -2, alpha=clamp(c.lt / 0.08) * a, guard=True)
    p = ease_out((c.lt - 0.3) / 0.5)
    if p > 0.02:
        x0, x1 = c.fx - im.width * 0.42, c.fx + im.width * 0.42; yb = cy + im.height * 0.38; col_ = hexrgb(e.o.get('color'), (255, 50, 60))
        for r_, dy in ((0, 0), (1, c.W * 0.022)):
            m = max(2, int(60 * p)); pts = [(lerp(x0, x1, i / 59 + (0.0 if r_ == 0 else 0.0)), yb + dy + math.sin(i * 0.55 + r_ * 2) * c.W * 0.006 + (i / 59) * -c.W * 0.01) for i in range(m)]
            l, lx, ly = poly_layer(pts, max(4, c.W * 0.009), col_); comp(c, l, lx, ly, alpha=a, guard=True)


@effect('sparkles', 'twinkling sparkles glitter around your head', 'glitter')
def fx_sparkles(c, e):
    n = int(e.o.get('count', 18)); size = int(c.W * 0.13); tint = hexrgb(e.o.get('color'), (255, 190, 30))
    def build():
        im = art('sparkle', size); g = Image.new('RGBA', im.size, tint + (0,)); g.putalpha(im.split()[3]); glow = shadowed(g, size // 6, 0, 230); return glow
    im = cached(e, 'im', build); rnd = random.Random(8)
    for i in range(n):
        ang = rnd.uniform(0, 6.283); rad = c.fw * rnd.uniform(0.75, 1.5); off = rnd.uniform(0, 1); sp = rnd.uniform(0.7, 1.3); sz = rnd.uniform(0.5, 1.1)
        ph = (c.lt * sp + off) % 1; s = math.sin(ph * math.pi) ** 1.5
        x = c.fx + rad * math.cos(ang) * 1.3; y = c.fy - c.fw * 0.2 + rad * math.sin(ang) * 1.05
        place(c, im, x, y, sz * s * 1.4, ph * 70, alpha=clamp(c.lt / 0.2) * clamp((e.d - c.lt) / 0.25) * s, guard=True)


@effect('exclaim-pop', 'huge comic !! or ?! marks pop over your shoulder', 'alert')
def fx_exclaim_pop(c, e):
    txt = e.o.get('text', '!!'); side = 1 if c.fx < c.W * 0.55 else -1
    im = cached(e, 'im', lambda: text_img(txt, c.W * 0.3, 'bold', hexrgb(e.o.get('color'), (255, 50, 60)), stroke=int(c.W * 0.012), stroke_fill=(255, 255, 255), shadow=10))
    k = ease_back(c.lt / 0.25); x = clamp(c.fx + side * (c.fw * 1.4 + im.width * 0.25), im.width * 0.55, c.W - im.width * 0.55); y = max(im.height * 0.55, c.fy - c.fw * 1.05)
    a = clamp(c.lt / 0.05) * clamp((e.d - c.lt) / 0.2); sh = math.sin(c.lt * 40) * 4 * math.exp(-c.lt * 3)
    for j in range(5):  # burst lines
        ang = math.radians(200 + j * 35 if side == 1 else -20 - j * 35 + 180); r0, r1 = im.width * 0.55, im.width * 0.55 + c.W * 0.06 * ease_out((c.lt - 0.05) / 0.25)
        l, lx, ly = poly_layer([(x + r0 * math.cos(ang), y + r0 * 0.9 * math.sin(ang)), (x + r1 * math.cos(ang), y + r1 * 0.9 * math.sin(ang))], max(4, c.W * 0.009), INK)
        if c.lt > 0.05: comp(c, l, lx, ly, alpha=a * clamp((0.7 - c.lt) / 0.2 + 1), guard=True)
    place(c, im, x, y, 0.2 + 0.8 * k, side * 8 + sh, alpha=a, guard=True)


@effect('sticker-pack', 'die-cut stickers slap onto the frame around you', 'stickers')
def fx_sticker_pack(c, e):
    kinds = e.o.get('emoji', 'star|fire|heart|bolt|hundred|check').split('|'); size = int(c.W * 0.15)
    ims = cached(e, 'ims', lambda: [diecut(art(k, size), max(3, size // 14)) for k in kinds]); rnd = random.Random(13)
    for i, im in enumerate(ims):
        side = -1 if i % 2 == 0 else 1; row = i // 2
        dx = c.fw * (1.5 + 0.5 * (row % 2)) + im.width * 0.3; dy = (row - (len(ims) / 4)) * c.fw * 1.05 + rnd.uniform(-0.15, 0.15) * c.fw
        x = clamp(c.fx + side * dx, im.width * 0.55, c.W - im.width * 0.55); y = clamp(c.fy + dy, im.height * 0.55, c.H - im.height * 0.55); rot = rnd.uniform(-18, 18)
        t0 = i * 0.13
        if c.lt < t0: continue
        k = ease_back((c.lt - t0) / 0.25); s = lerp(1.9, 1.0, clamp((c.lt - t0) / 0.18))
        place(c, im, x, y, s * (0.4 + 0.6 * k), rot, alpha=clamp((c.lt - t0) / 0.05) * clamp((e.d - c.lt) / 0.25), guard=True)
