"""Batch 2: Text & Typography (10 effects): word-slam, kinetic-words, lower-third, typewriter,
outline-word, marquee, stacked-words, highlight-marker, sticky-note, glitch-title."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageChops
from core import *


def above_head(c, h, gap=0.15):
    """Centre y for an h-tall element sitting just above the hair line, kept on screen."""
    return max(h / 2 + c.H * 0.03, c.fy - c.fw * (1.15 + gap) - h / 2)


def contrast(c):
    """Dark ink on a bright room, cream on a dark one."""
    return INK if float(luma(c.img[::8, ::8]).mean()) > 0.55 else CREAM


def words_of(e, default):
    t = e.o.get('text', default)
    return [w for w in (t.split('|') if '|' in t else t.split()) if w]


@effect('word-slam', 'a big word slams in above your head and thuds', 'slam')
def fx_word_slam(c, e):
    im = cached(e, 'im', lambda: fit_text(e.o.get('text', 'BOOM').upper(), c.W * 0.86, 'bold', 300, fill=hexrgb(e.o.get('color'), (255, 255, 255)), stroke=int(c.W * 0.008), shadow=10))
    s = lerp(2.4, 1.0, ease_out(c.lt / 0.16)) + 0.06 * math.sin(clamp((c.lt - 0.16) / 0.3) * math.pi) * (1 - clamp((c.lt - 0.16) / 0.3))
    place(c, im, c.fx, above_head(c, im.height), s, rot=-3, alpha=clamp(c.lt / 0.05) * clamp((e.d - c.lt) / 0.15), guard=True)
    if c.lt < 0.4:  # thud
        a = c.W * 0.012 * math.exp(-c.lt * 14); dy = a * math.sin(c.lt * 90)
        M = np.float32([[1, 0, 0], [0, 1, dy]]); import cv2
        c.img = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT)


@effect('kinetic-words', 'your words pop on screen one at a time, big and bold', 'kinetic')
def fx_kinetic_words(c, e):
    ws = words_of(e, 'THIS CHANGES EVERYTHING')
    n = len(ws); i = min(n - 1, int(c.lt / e.d * n)); lt = c.lt - i * e.d / n
    cols = [(255, 255, 255), YELLOW, (120, 220, 255), (255, 140, 170)]
    im = cached(e, f'w{i}', lambda: fit_text(ws[i].upper(), c.W * 0.9, 'anton', 260, fill=cols[i % 4], stroke=int(c.W * 0.007), shadow=8))
    k = ease_back(lt / 0.14)
    place(c, im, c.W / 2, min(c.H * 0.86, c.fy + c.fw * 2.6), 0.7 + 0.3 * k, rot=[-2, 2, -1.5, 1.5][i % 4], alpha=clamp(lt / 0.05) * clamp((e.d - c.lt) / 0.1))


@effect('lower-third', 'a name bar slides in at the bottom: name and title', 'name-tag')
def fx_lower_third(c, e):
    parts = e.o.get('text', 'YOUR NAME|Creator').split('|'); name, role = parts[0], (parts[1] if len(parts) > 1 else '')
    acc = hexrgb(e.o.get('color'), YELLOW)
    def build():
        nh = int(c.W * 0.07); w = int(c.W * 0.66); h = int(c.W * 0.15)
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, int(c.W * 0.018), h], fill=acc + (255,))
        d.rectangle([int(c.W * 0.018), 0, w, h], fill=(18, 18, 20, 235))
        n = fit_text(name, w * 0.8, 'bold', 90, fill=(255, 255, 255)); im.alpha_composite(n, (int(c.W * 0.04), int(h * 0.04) - 8))
        if role: r = fit_text(role.upper(), w * 0.7, 'mono', 40, fill=acc); im.alpha_composite(r, (int(c.W * 0.04), int(h * 0.56)))
        return shadowed(im, 10, 6, 110)
    im = cached(e, 'im', build)
    k = ease_out(c.lt / 0.4) * ease_out((e.d - c.lt) / 0.35)
    x = lerp(-im.width, c.W * 0.04, k)
    comp(c, im, x, c.H * 0.8)


@effect('typewriter', 'a terminal box types your line with a blinking cursor', 'type')
def fx_typewriter(c, e):
    txt = e.o.get('text', 'ship it today')
    f = font('mono', c.W * 0.05); full = int(f.getlength('> ' + txt + '_')) + int(c.W * 0.1)
    n = int(min(len(txt), max(0, (c.lt - 0.25) * float(e.o.get('cps', 16)))))
    cur = '_' if int(c.lt * 2.2) % 2 == 0 or n < len(txt) else ' '
    h = int(c.W * 0.13)
    im = rrect(full, h, h * 0.22, (14, 16, 20, 240), (255, 255, 255, 50), 2); d = ImageDraw.Draw(im)
    for j, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))): d.ellipse([18 + j * 28, 14, 34 + j * 28, 30], fill=col + (255,))
    d.text((int(c.W * 0.04), h * 0.62), '> ' + txt[:n] + cur, font=f, fill=hexrgb(e.o.get('color'), (120, 255, 150)) + (255,), anchor='lm')
    place(c, shadowed(im, 10, 6, 110), c.fx, above_head(c, h), ease_back(c.lt / 0.3), alpha=clamp((e.d - c.lt) / 0.2), guard=True)


def _outline(s, size, kind, color, wid):
    f = font(kind, size); bb = f.getbbox(s, stroke_width=wid); pad = wid + 8
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad
    big = Image.new('L', (w, h), 0); inner = Image.new('L', (w, h), 0)
    ImageDraw.Draw(big).text((pad - bb[0], pad - bb[1]), s, font=f, fill=255, stroke_width=wid, stroke_fill=255)
    ImageDraw.Draw(inner).text((pad - bb[0], pad - bb[1]), s, font=f, fill=255)
    ring = ImageChops.subtract(big, inner)
    im = Image.new('RGBA', (w, h), tuple(color) + (0,)); im.putalpha(ring); return im


@effect('outline-word', 'a giant hollow outlined word wipes in behind your head', 'hollow')
def fx_outline_word(c, e):
    word = e.o.get('text', 'FOCUS').upper()
    def build():
        size = 600
        while size > 20 and font('anton', size).getlength(word) > c.W * 0.92: size = int(size * 0.92)
        return _outline(word, size, 'anton', hexrgb(e.o.get('color'), contrast(c)), max(4, int(c.W * 0.008)))
    im = cached(e, 'im', build)
    k = ease_out(c.lt / 0.5); keep = max(1, int(im.width * k))
    part = im.crop((0, 0, keep, im.height)); full = Image.new('RGBA', im.size, (0, 0, 0, 0)); full.paste(part, (0, 0))
    place(c, full, c.fx, max(im.height / 2 + c.H * 0.02, c.fy - c.fw * 0.6), alpha=clamp((e.d - c.lt) / 0.2), behind=True)


@effect('marquee', 'a scrolling ticker band, like breaking news', 'ticker')
def fx_marquee(c, e):
    txt = e.o.get('text', 'BREAKING  *  WATCH THIS  *  ') ; bh = int(c.W * 0.1)
    def build():
        f = font('bold', bh * 0.52); unit = txt + '   '; uw = int(f.getlength(unit)) + 1
        reps = int(c.W * 2 / uw) + 2; strip = Image.new('RGBA', (uw * reps, bh), hexrgb(e.o.get('color'), YELLOW) + (255,))
        d = ImageDraw.Draw(strip)
        for r in range(reps): d.text((r * uw, bh / 2), unit, font=f, fill=INK + (255,), anchor='lm')
        return strip, uw
    strip, uw = cached(e, 's', build)
    off = int(c.lt * c.W * 0.35) % uw
    band = strip.crop((off, 0, off + c.W + 40, bh))
    k = ease_out(c.lt / 0.3) * ease_out((e.d - c.lt) / 0.3)
    y = max(c.H * 0.05, c.fy - c.fw * 1.6) if e.o.get('y') is None else float(e.o['y']) * c.H
    place(c, shadowed(band, 8, 4, 100), c.W / 2, y - (1 - k) * bh * 2, rot=-2.5)


@effect('stacked-words', 'stacked giant words slide in behind your head, one per line', 'stack')
def fx_stacked_words(c, e):
    ws = words_of(e, 'MAKE|IT|LOUD'); n = len(ws)
    def build():
        size = int(c.H * 0.13)
        for w in ws:
            while size > 20 and font('bold', size).getlength(w.upper()) > c.W * 0.88: size = int(size * 0.92)
        base = contrast(c)
        return [text_img(w.upper(), size, 'bold', [base, RED, YELLOW][i % 3]) for i, w in enumerate(ws)]
    ims = cached(e, 'ims', build)
    lh = max(im.height for im in ims) * 0.8; total = lh * n
    top = max(c.H * 0.02, c.fy - c.fw * 1.0 - total * 0.8)
    for i, im in enumerate(ims):
        k = ease_out((c.lt - i * 0.14) / 0.35)
        if k <= 0: continue
        side = -1 if i % 2 == 0 else 1
        place(c, im, c.fx + side * (1 - k) * c.W, top + lh * (i + 0.5), alpha=clamp((e.d - c.lt) / 0.2), behind=True)


@effect('highlight-marker', 'a text line gets swiped with a yellow highlighter', 'highlight')
def fx_highlight_marker(c, e):
    txt = e.o.get('text', 'THIS is the part that matters')
    def build():
        t = fit_text(txt, c.W * 0.84, 'ui', 120, fill=INK); pad = int(t.height * 0.16)
        bar = Image.new('RGBA', (t.width + pad * 2, t.height + pad), hexrgb(e.o.get('color'), YELLOW) + (255,))
        bar.alpha_composite(t, (pad, pad // 2)); return bar
    im = cached(e, 'im', build)
    k = ease_inout(c.lt / 0.45); keep = max(1, int(im.width * k))
    shown = Image.new('RGBA', im.size, (0, 0, 0, 0)); shown.paste(im.crop((0, 0, keep, im.height)), (0, 0))
    place(c, shadowed(shown, 6, 4, 90), c.W / 2, above_head(c, im.height), rot=-1.5, alpha=clamp((e.d - c.lt) / 0.2), guard=True)


@effect('sticky-note', 'a handwritten sticky note slaps on beside your head', 'note')
def fx_sticky_note(c, e):
    lines = e.o.get('text', 'dont forget|to subscribe').split('|'); s = int(c.W * 0.3)
    def build():
        im = Image.new('RGBA', (s, s), (255, 226, 90, 255)); d = ImageDraw.Draw(im)
        fs = s * 0.15
        while fs > 8 and max(font('hand', fs).getlength(l) for l in lines) > s * 0.84: fs *= 0.92
        f = font('hand', fs)
        for j, ln in enumerate(lines): d.text((s / 2, s * (0.3 + 0.17 * j)), ln, font=f, fill=(40, 30, 20, 255), anchor='mm')
        tape = Image.new('RGBA', (int(s * 0.34), int(s * 0.1)), (255, 255, 255, 170)); im.alpha_composite(tape, (int(s * 0.33), 0))
        return shadowed(im, 12, 8, 120)
    im = cached(e, 'im', build)
    side = 1 if c.fx < c.W * 0.55 else -1
    cx = min(c.W - s * 0.62, max(s * 0.62, c.fx + side * (c.fw * 1.0 + s * 0.55)))
    k = ease_back(c.lt / 0.3)
    place(c, im, cx, c.fy - c.fw * 0.3, 0.6 + 0.4 * k, rot=lerp(20, 6, k) * side * -1, alpha=clamp(c.lt / 0.08) * clamp((e.d - c.lt) / 0.2), guard=True)


@effect('glitch-title', 'a title flickers with an RGB split like a broken screen', 'title-glitch')
def fx_glitch_title(c, e):
    txt = e.o.get('text', 'SYSTEM ERROR').upper()
    base = cached(e, 'b', lambda: fit_text(txt, c.W * 0.84, 'mono', 200, fill=(255, 255, 255)))
    rnd = np.random.default_rng(c.frame); k = clamp(c.lt / 0.1) * clamp((e.d - c.lt) / 0.15)
    if rnd.random() < 0.12: return  # flicker off
    j = c.W * 0.012 * (1 + 2 * (rnd.random() < 0.25)); y = above_head(c, base.height)
    red = Image.new('RGBA', base.size, (255, 30, 60, 0)); red.putalpha(base.split()[3])
    cy = Image.new('RGBA', base.size, (0, 240, 255, 0)); cy.putalpha(base.split()[3])
    dy = rnd.uniform(-1, 1) * c.W * 0.006
    place(c, red, c.fx - j, y + dy, alpha=0.85 * k, guard=True); place(c, cy, c.fx + j, y - dy, alpha=0.85 * k, guard=True)
    place(c, base, c.fx, y, alpha=k, guard=True)
