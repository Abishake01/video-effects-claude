"""Batch 8: Data & Infographics (10 effects): count-up, bar-chart, donut-chart, line-graph, percent-ring,
stat-cards, timeline-steps, leaderboard, versus, growth-arrow.

Numbers come from options (see each effect), e.g. {"fx":"bar-chart","text":"Mon|Tue|Wed","values":"40|65|90"}.
Cards sit above your head when there is room, otherwise along the bottom of the frame.
"""
import math, re
import numpy as np
from PIL import Image, ImageDraw
from core import *

WHITE = (255, 255, 255)
PAL = [(255, 90, 140), (60, 200, 255), (255, 214, 10), (110, 90, 255), (60, 220, 150)]
GREEN = (52, 211, 120)


def T(im, xy, s, size, fill=WHITE, kind='ui', anchor='lm'):
    ImageDraw.Draw(im).text(xy, str(s), font=font(kind, size), fill=tuple(fill) + (255,), anchor=anchor)


def dcard(w, h, r=0.1):
    return rrect(w, h, min(w, h) * r, (18, 20, 26, 232), (255, 255, 255, 40), 2)


def nums(s, default):
    return [float(v) for v in str(s if s is not None else default).split('|')]


def parse_num(s):
    m = re.match(r'^([^0-9\-]*)(-?[\d.,]+)(.*)$', str(s))
    if not m: return '', 0.0, '', 0
    pre, num, suf = m.groups(); dec = len(num.split('.')[1]) if '.' in num else 0
    return pre, float(num.replace(',', '')), suf, dec


def fmt(pre, v, suf, dec): return f'{pre}{v:,.{dec}f}{suf}'


def slot(c, w, h):
    """Where a w x h card goes: above the head if there is room, otherwise along the bottom."""
    cy = c.fy - c.fw * 1.27 - h / 2
    if cy - h / 2 >= c.H * 0.02: return clamp(c.fx, w / 2 + 4, c.W - w / 2 - 4), cy
    return c.W / 2, c.H - h / 2 - c.H * 0.03


def show(c, e, im, tin=0.35):
    w, h = im.size; x, y = slot(c, w, h); k = ease_back(c.lt / tin)
    place(c, shadowed(im, 10, 7, 110), x, y, 0.5 + 0.5 * k, alpha=clamp(c.lt / 0.1) * clamp((e.d - c.lt) / 0.25), guard=(y - h / 2) < c.fy + c.fw * 0.7)


def prog(c, e, t0=0.25, frac=0.6): return ease_out((c.lt - t0) / max(0.3, e.d * frac))


# ------------------------------------------------------------------ effects
@effect('count-up', 'a big number counts up to your figure', 'counter')
def fx_count_up(c, e):
    pre, to, suf, dec = parse_num(e.o.get('to', '12.4K')); p = ease_out(c.lt / max(0.4, e.d * 0.7))
    start = float(e.o.get('from', 0)); val = start + (to - start) * p; label = e.o.get('text', 'views')
    tc = contrast(c); sc = WHITE if tc == INK else INK
    num = text_img(fmt(pre, val, suf, dec), c.W * 0.17, 'bold', tc, stroke=int(c.W * 0.006), stroke_fill=sc, shadow=6)
    lab = text_img(label.upper(), c.W * 0.045, 'mono', tc, stroke=3, stroke_fill=sc)
    im = Image.new('RGBA', (max(num.width, lab.width), num.height + lab.height - 10), (0, 0, 0, 0))
    im.alpha_composite(num, ((im.width - num.width) // 2, 0)); im.alpha_composite(lab, ((im.width - lab.width) // 2, num.height - 14))
    x, y = slot(c, im.width, im.height); pop = 1 + 0.06 * math.sin(clamp((c.lt - e.d * 0.7) / 0.25) * math.pi)
    place(c, im, x, y, ease_back(c.lt / 0.3) * pop, alpha=clamp((e.d - c.lt) / 0.25), guard=True)


@effect('bar-chart', 'animated bars grow up in a dark card', 'bars')
def fx_bar_chart(c, e):
    labels = e.o.get('text', 'Mon|Tue|Wed|Thu|Fri').split('|'); vals = nums(e.o.get('values'), '30|55|42|78|95'); n = len(vals); mx = max(vals)
    w, h = int(c.W * 0.78), int(c.W * 0.5); im = dcard(w, h); T(im, (w * 0.06, h * 0.12), e.o.get('title', 'Growth'), h * 0.09, WHITE, 'ui', 'lm')
    bw = w * 0.76 / n; x0 = w * 0.12; base = h * 0.82; top = h * 0.24; d = ImageDraw.Draw(im)
    for i, v in enumerate(vals):
        k = ease_back(clamp((c.lt - 0.2 - i * 0.1) / 0.45)); bh = (base - top) * (v / mx) * clamp(k, 0, 1.08)
        x = x0 + i * bw + bw * 0.14; col_ = PAL[i % 5] if e.o.get('multi') else hexrgb(e.o.get('color'), PAL[1])
        d.rounded_rectangle([x, base - bh, x + bw * 0.72, base], bw * 0.12, fill=col_ + (255,))
        if k > 0.7: T(im, (x + bw * 0.36, base - bh - h * 0.05), f'{int(v)}', h * 0.075, WHITE, 'ui', 'mm')
        T(im, (x + bw * 0.36, base + h * 0.08), labels[i % len(labels)], h * 0.07, (170, 172, 180), 'ui', 'mm')
    show(c, e, im)


@effect('donut-chart', 'a donut chart sweeps open with a legend', 'donut')
def fx_donut_chart(c, e):
    vals = nums(e.o.get('values'), '45|30|25'); labels = e.o.get('text', 'Reels|Posts|Stories').split('|'); tot = sum(vals); p = prog(c, e, 0.2, 0.55)
    w, h = int(c.W * 0.8), int(c.W * 0.46); S = 4; R = int(h * 0.36)
    ring = Image.new('RGBA', (R * 2 * S, R * 2 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(ring); a = -90.0; width = int(R * 0.34 * S)
    for i, v in enumerate(vals):
        sweep = 360 * v / tot * p
        if sweep > 0.5: d.arc([width // 2, width // 2, R * 2 * S - width // 2, R * 2 * S - width // 2], a, a + sweep - 1.2, fill=PAL[i % 5] + (255,), width=width)
        a += 360 * v / tot * p
    ring = ring.resize((R * 2, R * 2), Image.LANCZOS); im = dcard(w, h); im.alpha_composite(ring, (int(w * 0.07), int(h / 2 - R)))
    T(im, (w * 0.07 + R, h / 2), f'{int(vals[0] / tot * 100 * p)}%', R * 0.34, WHITE, 'bold', 'mm')
    for i, v in enumerate(vals):
        y = h * (0.28 + 0.22 * i); ImageDraw.Draw(im).ellipse([w * 0.52, y - h * 0.03, w * 0.52 + h * 0.06, y + h * 0.03], fill=PAL[i % 5] + (255,))
        T(im, (w * 0.59, y), labels[i % len(labels)], h * 0.085, WHITE, 'ui', 'lm'); T(im, (w * 0.93, y), f'{int(v / tot * 100)}%', h * 0.085, (170, 172, 180), 'ui', 'rm')
    show(c, e, im)


@effect('line-graph', 'a glowing line graph draws itself and climbs', 'trend')
def fx_line_graph(c, e):
    vals = nums(e.o.get('values'), '10|18|14|28|35|31|52|70'); n = len(vals); lo, hi = min(vals), max(vals); w, h = int(c.W * 0.8), int(c.W * 0.46)
    im = dcard(w, h); d = ImageDraw.Draw(im); px0, px1, py0, py1 = w * 0.08, w * 0.92, h * 0.3, h * 0.88
    for g in range(4): d.line([(px0, py0 + (py1 - py0) * g / 3), (px1, py0 + (py1 - py0) * g / 3)], fill=(255, 255, 255, 25), width=2)
    pts = [(lerp(px0, px1, i / (n - 1)), lerp(py1, py0, (v - lo) / max(1e-6, hi - lo))) for i, v in enumerate(vals)]
    p = prog(c, e, 0.2, 0.6); seg = p * (n - 1); i0 = int(seg); cur = pts[:i0 + 1]
    if i0 < n - 1: f = seg - i0; cur = cur + [(lerp(pts[i0][0], pts[i0 + 1][0], f), lerp(pts[i0][1], pts[i0 + 1][1], f))]
    col_ = hexrgb(e.o.get('color'), GREEN)
    if len(cur) > 1:
        area = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(area).polygon(cur + [(cur[-1][0], py1), (cur[0][0], py1)], fill=col_ + (60,)); im.alpha_composite(area)
        d.line(cur, fill=col_ + (255,), width=max(4, int(h * 0.025)), joint='curve')
        ex, ey = cur[-1]; r = h * 0.03 * (1 + 0.3 * math.sin(c.lt * 8)); d.ellipse([ex - r * 1.8, ey - r * 1.8, ex + r * 1.8, ey + r * 1.8], fill=col_ + (70,)); d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=WHITE + (255,))
    pre, to, suf, dec = parse_num(e.o.get('to', '+248%')); T(im, (w * 0.08, h * 0.14), fmt(pre, to * p, suf, dec), h * 0.14, col_, 'bold', 'lm'); T(im, (w * 0.92, h * 0.14), e.o.get('text', 'this month'), h * 0.075, (170, 172, 180), 'ui', 'rm')
    show(c, e, im)


@effect('percent-ring', 'a progress ring fills to your percentage', 'ring-progress')
def fx_percent_ring(c, e):
    pre, to, suf, dec = parse_num(e.o.get('to', '87%')); to = to or 87; p = prog(c, e, 0.2, 0.6); S = 4; D = int(c.W * 0.4); wd = int(D * 0.11 * S)
    ring = Image.new('RGBA', (D * S, D * S), (0, 0, 0, 0)); d = ImageDraw.Draw(ring); box = [wd // 2, wd // 2, D * S - wd // 2, D * S - wd // 2]
    d.arc(box, 0, 360, fill=(255, 255, 255, 60), width=wd); col_ = hexrgb(e.o.get('color'), GREEN)
    if p > 0.01:
        d.arc(box, -90, -90 + 360 * to / 100 * p, fill=col_ + (255,), width=wd)
        a = math.radians(-90 + 360 * to / 100 * p); r0 = D * S / 2 - wd / 2; d.ellipse([D * S / 2 + r0 * math.cos(a) - wd / 2, D * S / 2 + r0 * math.sin(a) - wd / 2, D * S / 2 + r0 * math.cos(a) + wd / 2, D * S / 2 + r0 * math.sin(a) + wd / 2], fill=col_ + (255,))
    ring = ring.resize((D, D), Image.LANCZOS); im = Image.new('RGBA', (D, int(D * 1.0)), (0, 0, 0, 0)); bg = Image.new('RGBA', (D, D), (0, 0, 0, 0)); ImageDraw.Draw(bg).ellipse([0, 0, D - 1, D - 1], fill=(18, 20, 26, 225)); im.alpha_composite(bg); im.alpha_composite(ring)
    T(im, (D / 2, D * 0.46), fmt(pre, to * p, suf, 0), D * 0.24, WHITE, 'bold', 'mm'); T(im, (D / 2, D * 0.68), e.o.get('text', 'complete').upper(), D * 0.075, (170, 172, 180), 'mono', 'mm')
    show(c, e, im)


@effect('stat-cards', 'three stat cards pop in a row, number plus label', 'stats')
def fx_stat_cards(c, e):
    items = [t.split('::') for t in e.o.get('text', '10K::views|2.4K::likes|312::shares').split('|')]; n = len(items); cw, ch = int(c.W * 0.29), int(c.W * 0.24)
    gap = int(c.W * 0.025); W_ = n * cw + (n - 1) * gap; row = Image.new('RGBA', (W_, ch), (0, 0, 0, 0)); x0, y0 = slot(c, W_, ch)
    for i, (num, lab) in enumerate((it + [''])[:2] for it in items):
        t0 = i * 0.15; k = ease_back((c.lt - t0) / 0.35)
        if c.lt < t0: continue
        cd = dcard(cw, ch); T(cd, (cw / 2, ch * 0.42), num, ch * 0.3, PAL[i % 5], 'bold', 'mm'); T(cd, (cw / 2, ch * 0.78), lab.upper(), ch * 0.11, (180, 182, 190), 'mono', 'mm')
        place(c, shadowed(cd, 8, 5, 110), x0 - W_ / 2 + cw / 2 + i * (cw + gap), y0, 0.5 + 0.5 * k, alpha=clamp((c.lt - t0) / 0.1) * clamp((e.d - c.lt) / 0.25), guard=True)


@effect('timeline-steps', 'a horizontal timeline lights up step by step', 'steps')
def fx_timeline_steps(c, e):
    labels = e.o.get('text', 'Idea|Build|Launch|Scale').split('|'); n = len(labels); w, h = int(c.W * 0.88), int(c.W * 0.26); im = dcard(w, h); d = ImageDraw.Draw(im)
    x0, x1, y = w * 0.1, w * 0.9, h * 0.42; p = prog(c, e, 0.2, 0.65) * (n - 1); col_ = hexrgb(e.o.get('color'), (60, 200, 255))
    d.line([(x0, y), (x1, y)], fill=(255, 255, 255, 50), width=6); d.line([(x0, y), (lerp(x0, x1, clamp(p / (n - 1))), y)], fill=col_ + (255,), width=6)
    for i, lab in enumerate(labels):
        x = lerp(x0, x1, i / (n - 1)); on = p >= i - 0.001; r = h * (0.095 if on else 0.07) * (1 + 0.25 * math.sin(clamp(p - i) * math.pi) * (p < i + 1))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(col_ if on else (60, 62, 70)) + (255,), outline=WHITE + (255 if on else 60,), width=3)
        T(im, (x, y), i + 1, h * 0.09, INK if on else (170, 172, 180), 'ui', 'mm'); T(im, (x, h * 0.75), lab, h * 0.1, WHITE if on else (130, 132, 140), 'ui', 'mm')
    show(c, e, im)


@effect('leaderboard', 'a ranked list slides in with bars racing to their scores', 'ranking')
def fx_leaderboard(c, e):
    rows = [t.split('::') for t in e.o.get('text', 'Claude::96|Alpha::81|Beta::64').split('|')]; n = len(rows); scores = [float(r[1]) if len(r) > 1 else 50 for r in rows]; mx = max(scores)
    w, h = int(c.W * 0.82), int(c.W * (0.1 + 0.12 * n)); im = dcard(w, h); d = ImageDraw.Draw(im); medals = [(255, 200, 40), (190, 195, 205), (205, 125, 60)]
    for i, (r, sc) in enumerate(zip(rows, scores)):
        t0 = 0.15 * i; k = ease_out((c.lt - t0) / 0.6); y = h * (0.12 + 0.88 * (i + 0.5) / n) - h * 0.06
        if k <= 0: continue
        bx0, bx1 = w * 0.4, w * 0.86; d.rounded_rectangle([bx0, y - h * 0.035, bx1, y + h * 0.035], h * 0.04, fill=(255, 255, 255, 30))
        d.rounded_rectangle([bx0, y - h * 0.035, bx0 + (bx1 - bx0) * sc / mx * k, y + h * 0.035], h * 0.04, fill=(medals[i] if i < 3 else (90, 92, 100)) + (255,))
        d.ellipse([w * 0.05, y - h * 0.065, w * 0.05 + h * 0.13, y + h * 0.065], fill=(medals[i] if i < 3 else (90, 92, 100)) + (255,)); T(im, (w * 0.05 + h * 0.065, y), i + 1, h * 0.085, INK, 'bold', 'mm')
        T(im, (w * 0.05 + h * 0.17, y), r[0], h * 0.075, WHITE, 'ui', 'lm'); T(im, (w * 0.93, y), f'{int(sc * k)}', h * 0.075, WHITE, 'bold', 'rm')
    T(im, (w * 0.05, h * 0.06), e.o.get('title', 'LEADERBOARD'), h * 0.05, (150, 152, 160), 'mono', 'lm')
    show(c, e, im)


@effect('versus', 'a head-to-head: two names, two numbers, bars face off', 'vs')
def fx_versus(c, e):
    names = e.o.get('text', 'BEFORE|AFTER').split('|'); a, b = (nums(e.o.get('values'), '12|94') + [1])[:2]; mx = max(a, b)
    w, h = int(c.W * 0.82), int(c.W * 0.4); im = dcard(w, h); d = ImageDraw.Draw(im); p = prog(c, e, 0.2, 0.5)
    for side, nm, v, colr in ((-1, names[0], a, (255, 90, 140)), (1, names[1 % len(names)], b, (60, 220, 150))):
        cx = w / 2 + side * w * 0.24; bh = h * 0.5 * (v / mx) * p; base = h * 0.8
        d.rounded_rectangle([cx - w * 0.09, base - bh, cx + w * 0.09, base], w * 0.02, fill=colr + (255,)); T(im, (cx, base - bh - h * 0.09), int(v * p), h * 0.14, WHITE, 'bold', 'mm'); T(im, (cx, h * 0.9), nm, h * 0.075, (180, 182, 190), 'mono', 'mm')
    vs = ease_back((c.lt - 0.1) / 0.3); r = h * 0.1 * vs; d.ellipse([w / 2 - r, h * 0.2 - r, w / 2 + r, h * 0.2 + r], fill=YELLOW + (255,));
    if vs > 0.5: T(im, (w / 2, h * 0.2), 'VS', h * 0.085, INK, 'bold', 'mm')
    show(c, e, im)


@effect('growth-arrow', 'a jagged green chart line shoots up with a big percentage', 'stonks')
def fx_growth_arrow(c, e):
    w, h = int(c.W * 0.7), int(c.W * 0.42); S = 3; col_ = hexrgb(e.o.get('color'), GREEN); p = prog(c, e, 0.15, 0.5)
    pts = [(0.02, 0.98), (0.18, 0.84), (0.3, 0.92), (0.46, 0.7), (0.58, 0.78), (0.74, 0.5), (0.84, 0.6), (0.97, 0.2)]
    seg = p * (len(pts) - 1); i0 = min(int(seg), len(pts) - 2); f = seg - i0; cur = pts[:i0 + 1] + [(lerp(pts[i0][0], pts[i0 + 1][0], f), lerp(pts[i0][1], pts[i0 + 1][1], f))]
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(big); P = [(x * w * S, y * h * S * 0.8 + h * S * 0.15) for x, y in cur]
    lw = int(h * 0.05 * S); d.line(P, fill=INK + (255,), width=lw + 10 * S // 2, joint='curve'); d.line(P, fill=col_ + (255,), width=lw, joint='curve')
    ex, ey = P[-1]; ang = math.atan2(P[-1][1] - P[-2][1], P[-1][0] - P[-2][0]) if len(P) > 1 else 0; L = h * 0.16 * S
    if p > 0.95: d.polygon([(ex + L * 0.5 * math.cos(ang), ey + L * 0.5 * math.sin(ang)), (ex - L * math.cos(ang - 0.6), ey - L * math.sin(ang - 0.6)), (ex - L * math.cos(ang + 0.6), ey - L * math.sin(ang + 0.6))], fill=col_ + (255,), outline=INK + (255,), width=3 * S)
    big = big.resize((w, h), Image.LANCZOS); pre, to, suf, dec = parse_num(e.o.get('to', '+248%'))
    tc = contrast(c); sc = WHITE if tc == INK else INK; num = text_img(fmt(pre, to * p, suf, dec), h * 0.34, 'bold', col_, stroke=int(h * 0.025), stroke_fill=INK, shadow=6)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); im.alpha_composite(big, (0, 0)); im.alpha_composite(num, (0, -int(num.height * 0.12)))
    x, y = slot(c, im.width, im.height); place(c, shadowed(im, 8, 5, 100), x, y, ease_back(c.lt / 0.3), alpha=clamp((e.d - c.lt) / 0.25), guard=True)
