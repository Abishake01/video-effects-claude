"""Batch 3: UI Mockups (10 effects): notification-banner, chat-bubbles, like-burst, progress-bar,
search-box, dynamic-island, rating-stars, subscribe-button, alert-dialog, audio-player."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from core import *

WHITE = (255, 255, 255)


def ui_text(s, size, fill=INK, kind='ui'):
    return text_img(s, size, kind, fill)


def draw_text(im, xy, s, size, fill, kind='ui', anchor='lm'):
    ImageDraw.Draw(im).text(xy, s, font=font(kind, size), fill=tuple(fill) + (255,), anchor=anchor)


def pad_alpha(c, e, tin=0.25, tout=0.2): return clamp(c.lt / tin) * clamp((e.d - c.lt) / tout)


@effect('notification-banner', 'a phone notification banner drops in from the top', 'notify')
def fx_notification_banner(c, e):
    parts = e.o.get('text', 'Messages|New message|You have to see this').split('|')
    app, title, body = (parts + ['', '', ''])[:3]
    def build():
        w, h = int(c.W * 0.92), int(c.W * 0.19)
        im = rrect(w, h, h * 0.28, (246, 246, 248, 238))
        ic = int(h * 0.58); icon = rrect(ic, ic, ic * 0.24, hexrgb(e.o.get('color'), (52, 199, 89)) + (255,))
        draw_text(icon, (ic / 2, ic / 2), (app or 'M')[0].upper(), ic * 0.55, WHITE, 'bold', 'mm'); im.alpha_composite(icon, (int(h * 0.2), int(h * 0.21)))
        x = int(h * 0.2) + ic + int(h * 0.16)
        draw_text(im, (x, h * 0.3), title, h * 0.2, INK, 'ui', 'lm'); draw_text(im, (x, h * 0.66), body, h * 0.17, (90, 90, 96), 'ui', 'lm')
        draw_text(im, (w - h * 0.22, h * 0.3), 'now', h * 0.15, (120, 120, 126), 'ui', 'rm')
        return shadowed(im, 12, 8, 90)
    im = cached(e, 'im', build)
    k = ease_back(c.lt / 0.45) * ease_out((e.d - c.lt) / 0.3)
    place(c, im, c.W / 2, lerp(-im.height * 0.5, im.height * 0.5 + c.H * 0.015, k), guard=True)


@effect('chat-bubbles', 'iMessage-style bubbles pop in one after another', 'chat')
def fx_chat_bubbles(c, e):
    msgs = e.o.get('text', 'hey|are you free tonight?|yes!! tell me more').split('|'); n = len(msgs)
    def build():
        out = []
        for i, m in enumerate(msgs):
            mine = i % 2 == 1; fs = c.W * 0.048; w = int(font('ui', fs).getlength(m) + fs * 1.6); h = int(fs * 2.1)
            im = rrect(w, h, h * 0.5, ((10, 132, 255, 255) if mine else (233, 233, 235, 255)))
            draw_text(im, (w / 2, h / 2), m, fs, WHITE if mine else INK, 'ui', 'mm'); out.append((shadowed(im, 6, 4, 70), mine))
        return out
    bubs = cached(e, 'b', build)
    step = e.d / (n + 0.5); base = min(c.H * 0.9, c.fy + c.fw * 2.7)
    for i, (im, mine) in enumerate(bubs):
        t0 = i * step * 0.9
        if c.lt < t0: continue
        k = ease_back((c.lt - t0) / 0.28)
        y = base - (n - 1 - i) * im.height * 0.95
        x = c.W - c.W * 0.04 - im.width / 2 if mine else c.W * 0.04 + im.width / 2
        place(c, im, x, y, 0.5 + 0.5 * k, alpha=clamp((c.lt - t0) / 0.08) * clamp((e.d - c.lt) / 0.2), guard=True)


@effect('like-burst', 'a heart button gets tapped and hearts float up', 'hearts')
def fx_like_burst(c, e):
    hs = int(c.W * 0.13); tap = 0.35
    gray = cached(e, 'g', lambda: heart_img(hs, (235, 235, 240))); red = cached(e, 'r', lambda: heart_img(hs, (255, 45, 85)))
    bx, by = c.W * 0.86, min(c.H * 0.68, c.fy + c.fw * 3.0)
    pulse = 1 + 0.35 * math.sin(clamp((c.lt - tap) / 0.3) * math.pi) * (c.lt > tap)
    a = pad_alpha(c, e, 0.15, 0.2)
    place(c, shadowed(red if c.lt >= tap else gray, 6, 4, 90), bx, by, pulse, alpha=a)
    if c.lt >= tap:
        lbl = cached(e, 'l', lambda: text_img(e.o.get('text', '12.4K'), c.W * 0.045, 'ui', WHITE, stroke=3))
        place(c, lbl, bx, by + hs * 0.95, alpha=a)
    rnd = random.Random(5)
    for i in range(14):
        t0 = tap + i * 0.07; age = c.lt - t0
        if age < 0 or age > 1.4: continue
        x0 = bx + rnd.uniform(-0.5, 0.5) * hs; sz = rnd.uniform(0.25, 0.55)
        x = x0 + math.sin(age * 4 + i) * hs * 0.5; y = by - age * c.H * 0.25
        place(c, red, x, y, sz, rot=math.sin(age * 3 + i) * 15, alpha=clamp(1 - age / 1.4) * a)


@effect('progress-bar', 'a loading bar fills up with a live percentage', 'loading')
def fx_progress_bar(c, e):
    label = e.o.get('text', 'Uploading'); w, h = int(c.W * 0.8), int(c.W * 0.045)
    p = ease_inout(c.lt / max(0.3, e.d * 0.8)); done = p >= 1
    col = (52, 199, 89) if done else hexrgb(e.o.get('color'), (10, 132, 255))
    im = Image.new('RGBA', (w, int(h * 3.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, h * 1.9, w, h * 2.9], h * 0.5, fill=(128, 128, 134, 90), outline=(128, 128, 134, 160), width=2)
    if p > 0.01: d.rounded_rectangle([0, h * 1.9, max(h, w * p), h * 2.9], h * 0.5, fill=col + (255,))
    tc = contrast(c); draw_text(im, (0, h * 0.8), label + ('' if done else '...'), h * 1.0, tc, 'ui', 'lm'); draw_text(im, (w, h * 0.8), 'Done' if done else f'{int(p * 100)}%', h * 1.0, tc, 'ui', 'rm')
    place(c, shadowed(im, 8, 4, 120), c.W / 2, min(c.H * 0.93, c.fy + c.fw * 3.4), alpha=pad_alpha(c, e), guard=True)


@effect('search-box', 'a search bar types your query, then a result pops out', 'search')
def fx_search_box(c, e):
    q = e.o.get('text', 'how to edit like this'); res = e.o.get('result', 'Top result: this video')
    w, h = int(c.W * 0.84), int(c.W * 0.13); fs = h * 0.38
    n = int(min(len(q), max(0, (c.lt - 0.3) * 15))); cur = '|' if int(c.lt * 2.5) % 2 == 0 else ''
    im = Image.new('RGBA', (w, int(h * 2.0)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w, h], h / 2, fill=(255, 255, 255, 245))
    r = h * 0.17; cx, cy = h * 0.55, h * 0.45
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(110, 110, 118, 255), width=max(3, int(h * 0.06)))
    d.line([cx + r * 0.7, cy + r * 0.7, cx + r * 1.5, cy + r * 1.5], fill=(110, 110, 118, 255), width=max(3, int(h * 0.06)))
    draw_text(im, (h * 1.0, h / 2), q[:n] + cur, fs, INK, 'ui', 'lm')
    if c.lt > 0.3 + len(q) / 15 + 0.2:
        k = ease_out((c.lt - (0.5 + len(q) / 15)) / 0.25)
        d.rounded_rectangle([w * 0.06, h * 1.15, w * 0.94, h * (1.15 + 0.62 * k)], h * 0.2, fill=(255, 214, 10, int(255 * k)))
        if k > 0.7: draw_text(im, (w * 0.1, h * 1.46), res, fs * 0.85, INK, 'ui', 'lm')
    place(c, shadowed(im, 10, 6, 110), c.fx, above_head(c, im.height), ease_back(c.lt / 0.3), alpha=clamp((e.d - c.lt) / 0.2), guard=True)


@effect('dynamic-island', 'a pill at the top expands into a live activity', 'island')
def fx_dynamic_island(c, e):
    txt = e.o.get('text', 'Recording'); k = ease_back(c.lt / 0.45) * ease_out((e.d - c.lt) / 0.3)
    w0, w1 = c.W * 0.26, c.W * 0.7; w = int(lerp(w0, w1, clamp(k))); h = int(c.W * 0.095)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], h / 2, fill=(0, 0, 0, 255))
    if k > 0.55:
        a = clamp((k - 0.55) / 0.3); pulse = 0.7 + 0.3 * math.sin(c.lt * 9)
        d.ellipse([h * 0.35, h * 0.32, h * 0.71, h * 0.68], fill=(255, int(59 * pulse), int(48 * pulse), int(255 * a)))
        draw_text(im, (h * 1.0, h / 2), txt, h * 0.3, WHITE, 'ui', 'lm')
        for j in range(5):
            bh = h * (0.18 + 0.28 * abs(math.sin(c.lt * 7 + j * 1.3))); x = w - h * 0.5 - j * h * 0.16
            d.rounded_rectangle([x - 3, h / 2 - bh / 2, x + 3, h / 2 + bh / 2], 3, fill=(52, 199, 89, int(255 * a)))
    place(c, im, c.W / 2, h * 0.7 + c.H * 0.012, alpha=1.0)


@effect('rating-stars', 'five gold stars fill in one by one with a rating', 'stars')
def fx_rating_stars(c, e):
    lbl = e.o.get('text', '5.0 rated'); S = int(c.W * 0.13); n = 5
    im = Image.new('RGBA', (S * n + 20, int(S * 1.75)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i in range(n):
        cx = 10 + S * (i + 0.5); poly = star_poly(cx, S * 0.55, S * 0.46)
        d.polygon(poly, fill=(255, 255, 255, 80), outline=(255, 255, 255, 140))
        k = clamp((c.lt - 0.15 - i * 0.18) / 0.2)
        if k > 0:
            sc = 0.6 + 0.4 * ease_back(k); pol = star_poly(cx, S * 0.55, S * 0.46 * sc); d.polygon(pol, fill=(255, 204, 0, int(255 * clamp(k * 2))), outline=(255, 160, 0, 255))
    if c.lt > 0.15 + n * 0.18: draw_text(im, (im.width / 2, S * 1.4), lbl, S * 0.34, contrast(c), 'ui', 'mm')
    place(c, shadowed(im, 6, 4, 130), c.fx, above_head(c, im.height), alpha=clamp((e.d - c.lt) / 0.2), guard=True)


@effect('subscribe-button', 'a Subscribe button gets clicked and turns to Subscribed with a bell', 'subscribe')
def fx_subscribe_button(c, e):
    tap = 0.9; done = c.lt >= tap; w, h = int(c.W * 0.5), int(c.W * 0.13)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h / 2, fill=((70, 70, 76, 255) if done else (255, 0, 0, 255)))
    draw_text(im, (w * 0.5 + (h * 0.3 if done else 0), h / 2), 'SUBSCRIBED' if done else 'SUBSCRIBE', h * 0.32, WHITE, 'ui', 'mm')
    if done:
        bx, by = h * 0.55, h / 2; d.ellipse([bx - h * 0.16, by - h * 0.18, bx + h * 0.16, by + h * 0.12], fill=WHITE + (255,)); d.rectangle([bx - h * 0.2, by + 0.05 * h, bx + h * 0.2, by + h * 0.13], fill=WHITE + (255,))
    pulse = 1 + 0.12 * math.sin(clamp((c.lt - tap) / 0.25) * math.pi) * done
    x, y = c.W * 0.04 + w / 2, min(c.H * 0.86, c.fy + c.fw * 2.9)
    place(c, shadowed(im, 8, 5, 110), x, y, ease_back(c.lt / 0.3) * pulse, alpha=clamp((e.d - c.lt) / 0.2), guard=True)
    cur = cached(e, 'cur', lambda: cursor_img(int(c.W * 0.1)))
    k = ease_inout(c.lt / tap)
    if c.lt < tap + 0.35: place(c, cur, lerp(x + c.W * 0.35, x + w * 0.1, k), lerp(y + c.H * 0.12, y + h * 0.15, k), alpha=clamp((tap + 0.35 - c.lt) / 0.15))


@effect('alert-dialog', 'an iOS alert pops up and gets dismissed with a tap', 'popup')
def fx_alert_dialog(c, e):
    title, msg = (e.o.get('text', 'Wait for it|This is about to change everything') + '|').split('|')[:2]
    def build():
        w, h = int(c.W * 0.62), int(c.W * 0.42)
        im = rrect(w, h, h * 0.09, (246, 246, 248, 245)); d = ImageDraw.Draw(im)
        draw_text(im, (w / 2, h * 0.2), title, h * 0.11, INK, 'ui', 'mm'); draw_text(im, (w / 2, h * 0.4), msg, h * 0.075, (80, 80, 86), 'ui', 'mm')
        d.line([0, h * 0.62, w, h * 0.62], fill=(200, 200, 205, 255), width=2); d.line([w / 2, h * 0.62, w / 2, h], fill=(200, 200, 205, 255), width=2)
        draw_text(im, (w * 0.25, h * 0.81), 'Cancel', h * 0.1, (10, 132, 255), 'ui', 'mm'); draw_text(im, (w * 0.75, h * 0.81), 'OK', h * 0.1, (10, 132, 255), 'ui', 'mm')
        return shadowed(im, 16, 10, 110), w, h
    im, w, h = cached(e, 'im', build); tap = min(e.d - 0.4, 1.3)
    k = ease_back(c.lt / 0.3) * (1 - ease_out((c.lt - tap - 0.1) / 0.2))
    cy = min(c.H - h * 0.6, c.fy + c.fw * 1.7 + h / 2); cx = c.W / 2
    place(c, im, cx, cy, clamp(k, 0.01, 1.2), alpha=clamp(c.lt / 0.08) * clamp(k * 3), guard=True)
    cur = cached(e, 'cur', lambda: cursor_img(int(c.W * 0.1))); kk = ease_inout((c.lt - 0.4) / (tap - 0.4))
    if 0.4 < c.lt < tap + 0.3: place(c, cur, lerp(cx + w * 0.6, cx + w * 0.24, kk), lerp(cy + h * 0.9, cy + h * 0.31, kk), alpha=clamp((tap + 0.3 - c.lt) / 0.1))


@effect('audio-player', 'a voice-note player with a live waveform', 'voice-note')
def fx_audio_player(c, e):
    title = e.o.get('text', 'Voice note'); w, h = int(c.W * 0.86), int(c.W * 0.2)
    im = rrect(w, h, h * 0.3, (30, 30, 34, 240)); d = ImageDraw.Draw(im)
    d.ellipse([h * 0.2, h * 0.2, h * 0.8, h * 0.8], fill=hexrgb(e.o.get('color'), (255, 214, 10)) + (255,))
    d.rectangle([h * 0.38, h * 0.36, h * 0.44, h * 0.64], fill=INK + (255,)); d.rectangle([h * 0.54, h * 0.36, h * 0.6, h * 0.64], fill=INK + (255,))
    bars = 34; x0, x1 = h * 1.0, w - h * 0.2; p = clamp(c.lt / max(0.5, e.d))
    for i in range(bars):
        x = lerp(x0, x1, i / (bars - 1)); a = 0.25 + 0.75 * abs(math.sin(i * 0.9 + c.lt * 6) * math.cos(i * 0.37)); bh = h * 0.5 * a
        played = i / bars < p; d.rounded_rectangle([x - 3, h * 0.42 - bh / 2, x + 3, h * 0.42 + bh / 2], 3, fill=((255, 255, 255, 255) if played else (120, 120, 128, 255)))
    secs = int(p * 24); draw_text(im, (x0, h * 0.84), title, h * 0.13, (170, 170, 176), 'ui', 'lm'); draw_text(im, (x1, h * 0.84), f'0:{secs:02d}', h * 0.13, (170, 170, 176), 'ui', 'rm')
    k = ease_out(c.lt / 0.35)
    place(c, shadowed(im, 12, 8, 110), c.W / 2, lerp(c.H + h, min(c.H * 0.9, c.fy + c.fw * 3.3), k), alpha=clamp((e.d - c.lt) / 0.2), guard=True)
