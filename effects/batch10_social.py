"""Batch 10: Social Platform Moments (10 effects): profile-follow, story-ring, live-badge, action-column,
duet-frame, comment-pile, hashtag-chips, double-tap, poll-sticker, music-tag.

Everything is generic UI drawn in code: no real app logos, names or trademarks.
"""
import math, random, re, zlib
import numpy as np, cv2
from PIL import Image, ImageDraw
from core import *

WHITE = (255, 255, 255)
AV = [(255, 90, 140), (60, 200, 255), (255, 170, 40), (120, 100, 255), (60, 210, 150), (240, 90, 90)]
BLUE = (10, 132, 255)


def T(im, xy, s, size, fill=WHITE, kind='ui', anchor='lm'):
    ImageDraw.Draw(im).text(xy, str(s), font=font(kind, size), fill=tuple(fill) + (255,), anchor=anchor)


def avatar(size, name, ring=None):
    col_ = AV[zlib.crc32(name.encode()) % len(AV)]; S = 3; im = Image.new('RGBA', (size * S, size * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, size * S - 1, size * S - 1], fill=col_ + (255,)); d.ellipse([size * S * 0.3, size * S * 0.16, size * S * 0.7, size * S * 0.52], fill=(255, 255, 255, 215)); d.ellipse([size * S * 0.16, size * S * 0.58, size * S * 0.84, size * S * 1.25], fill=(255, 255, 255, 215))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).ellipse([0, 0, size * S - 1, size * S - 1], fill=255); im.putalpha(Image.composite(im.split()[3], Image.new('L', im.size, 0), m))
    return im.resize((size, size), Image.LANCZOS)


def parse_num(s):
    m = re.match(r'^([^0-9\-]*)(-?[\d.,]+)(.*)$', str(s))
    if not m: return '', 0.0, '', 0
    pre, num, suf = m.groups(); return pre, float(num.replace(',', '')), suf, (len(num.split('.')[1]) if '.' in num else 0)


def fmt(pre, v, suf, dec): return f'{pre}{v:,.{dec}f}{suf}'


def end_fade(c, e, t=0.25): return clamp((e.d - c.lt) / t)


@effect('profile-follow', 'a profile chip pops up and its Follow button flips to Following', 'follow-chip')
def fx_profile_follow(c, e):
    name, handle = (e.o.get('text', 'your name|@yourhandle') + '|').split('|')[:2]; tap = min(1.0, e.d * 0.45); done = c.lt >= tap
    w, h = int(c.W * 0.82), int(c.W * 0.19); im = rrect(w, h, h * 0.3, (255, 255, 255, 246)); av = avatar(int(h * 0.64), name); im.alpha_composite(av, (int(h * 0.18), int(h * 0.18)))
    T(im, (h * 1.0, h * 0.38), name, h * 0.22, INK, 'ui', 'lm'); T(im, (h * 1.0, h * 0.66), handle, h * 0.17, (120, 120, 128), 'ui', 'lm')
    bw, bh = int(h * 1.3), int(h * 0.46); pulse = 1 + 0.15 * math.sin(clamp((c.lt - tap) / 0.25) * math.pi) * done
    btn = rrect(bw, bh, bh / 2, ((235, 235, 240, 255) if done else BLUE + (255,))); T(btn, (bw / 2, bh / 2), 'Following' if done else 'Follow', bh * 0.4, INK if done else WHITE, 'ui', 'mm')
    btn = btn.resize((int(bw * pulse), int(bh * pulse)), Image.BILINEAR); im.alpha_composite(btn, (int(w - h * 0.2 - bw / 2 - btn.width / 2), int(h / 2 - btn.height / 2)))
    x, y = slot(c, w, h); k = ease_back(c.lt / 0.35); place(c, shadowed(im, 10, 7, 110), x, y, 0.5 + 0.5 * k, alpha=clamp(c.lt / 0.1) * end_fade(c, e), guard=(y - h / 2) < c.fy + c.fw * 0.7)


@effect('story-ring', 'a spinning gradient story ring circles your head, with a + badge', 'avatar-ring')
def fx_story_ring(c, e):
    cx, cy = c.fx, c.fy - c.fw * 0.12; rx, ry = c.fw * 0.88, c.fw * 1.12; wd = max(6, c.fw * 0.065); pad = int(wd * 3); x0, y0 = int(cx - rx - pad), int(cy - ry - pad); w, h = int(2 * (rx + pad)), int(2 * (ry + pad))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); dx, dy = (xx - (cx - x0)) / rx, (yy - (cy - y0)) / ry; d = np.hypot(dx, dy); ang = (np.arctan2(dy, dx) + c.lt * 2.2) % (2 * math.pi) / (2 * math.pi)
    stops = np.float32([[255, 214, 10], [255, 60, 120], [150, 70, 255], [255, 214, 10]]) / 255; t = ang * 3; i0 = np.clip(t.astype(int), 0, 2); f = (t - i0)[..., None]; colr = stops[i0] * (1 - f) + stops[i0 + 1] * f
    prog = ease_out(c.lt / 0.5); half = wd / (2 * ry)
    a = np.clip((half - np.abs(d - 1.0)) * ry / 1.2 + 0.5, 0, 1) * np.clip(prog * 1.2, 0, 1)
    layer = np.dstack([colr, a]).astype(np.float32); comp(c, layer, x0, y0, alpha=end_fade(c, e), behind=True)
    bs = int(c.fw * 0.34); badge = Image.new('RGBA', (bs, bs), (0, 0, 0, 0)); bd = ImageDraw.Draw(badge); bd.ellipse([0, 0, bs - 1, bs - 1], fill=BLUE + (255,), outline=WHITE + (255,), width=max(3, bs // 8))
    bd.line([(bs * 0.28, bs / 2), (bs * 0.72, bs / 2)], fill=WHITE + (255,), width=max(3, bs // 7)); bd.line([(bs / 2, bs * 0.28), (bs / 2, bs * 0.72)], fill=WHITE + (255,), width=max(3, bs // 7))
    place(c, shadowed(badge, 4, 3, 100), cx + rx * 0.72, cy + ry * 0.72, ease_back((c.lt - 0.35) / 0.3), alpha=end_fade(c, e), guard=True)


@effect('live-badge', 'a LIVE badge with a pulsing dot and a climbing viewer count', 'live')
def fx_live_badge(c, e):
    pre, to, suf, dec = parse_num(e.o.get('to', '12.4K')); mult = 1000 if suf.upper() == 'K' else (1e6 if suf.upper() == 'M' else 1); p = ease_out(c.lt / max(0.5, e.d * 0.8)); val = to * mult * p
    txt = f'{val / 1000:.1f}K' if val >= 1000 else f'{int(val)}'; h = int(c.W * 0.075); lw, vw = int(h * 2.4), int(font('ui', h * 0.42).getlength(txt) + h * 1.5)
    im = Image.new('RGBA', (lw + vw + int(h * 0.2), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, lw, h - 1], h * 0.22, fill=(238, 36, 52, 255))
    pr = h * 0.14 * (1 + 0.35 * math.sin(c.lt * 7)); d.ellipse([h * 0.38 - pr, h / 2 - pr, h * 0.38 + pr, h / 2 + pr], fill=WHITE + (255,)); T(im, (h * 0.68, h / 2), 'LIVE', h * 0.42, WHITE, 'bold', 'lm')
    x0 = lw + int(h * 0.2); d.rounded_rectangle([x0, 0, x0 + vw, h - 1], h * 0.22, fill=(20, 20, 24, 215)); ex, ey = x0 + h * 0.5, h / 2
    d.ellipse([ex - h * 0.24, ey - h * 0.14, ex + h * 0.24, ey + h * 0.14], outline=WHITE + (255,), width=max(2, int(h * 0.05))); d.ellipse([ex - h * 0.07, ey - h * 0.07, ex + h * 0.07, ey + h * 0.07], fill=WHITE + (255,))
    T(im, (x0 + h * 0.9, h / 2), txt, h * 0.42, WHITE, 'ui', 'lm'); k = ease_out(c.lt / 0.35)
    comp(c, shadowed(im, 6, 4, 100), lerp(-im.width, c.W * 0.03, k), c.H * 0.035, alpha=end_fade(c, e))


@effect('action-column', 'a reel-style column of like, comment and share with climbing counts', 'reel-buttons')
def fx_action_column(c, e):
    counts = e.o.get('to', '24.8K|1.2K|3.4K').split('|'); sz = int(c.W * 0.11); tap = min(0.9, e.d * 0.4); liked = c.lt >= tap; x = c.W * 0.9; y0 = min(c.H * 0.46, c.fy + c.fw * 0.9)
    def icon(kind):
        S = 4; im = Image.new('RGBA', (sz * S, sz * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); col_ = (255, 45, 85) if (kind == 0 and liked) else WHITE
        if kind == 0: return heart_img(sz, col_)
        if kind == 1: d.rounded_rectangle([sz * S * 0.1, sz * S * 0.12, sz * S * 0.9, sz * S * 0.7], sz * S * 0.2, fill=WHITE + (255,)); d.polygon([(sz * S * 0.28, sz * S * 0.66), (sz * S * 0.2, sz * S * 0.92), (sz * S * 0.5, sz * S * 0.7)], fill=WHITE + (255,))
        else: d.polygon([(sz * S * 0.92, sz * S * 0.1), (sz * S * 0.1, sz * S * 0.46), (sz * S * 0.42, sz * S * 0.56), (sz * S * 0.52, sz * S * 0.9)], fill=WHITE + (255,))
        return im.resize((sz, sz), Image.LANCZOS)
    for i in range(3):
        t0 = i * 0.14; k = ease_back((c.lt - t0) / 0.3)
        if c.lt < t0: continue
        pre, n, suf, dec = parse_num(counts[i % len(counts)]); val = n * ease_out((c.lt - t0) / max(0.4, e.d * 0.7)); pulse = 1 + 0.4 * math.sin(clamp((c.lt - tap) / 0.3) * math.pi) * (i == 0 and liked)
        ic = shadowed(icon(i), 3, 2, 255); lab = text_img(fmt(pre, val, suf, dec), sz * 0.34, 'ui', WHITE, stroke=2, stroke_fill=(0, 0, 0)); y = y0 + i * sz * 1.9
        a = clamp((c.lt - t0) / 0.1) * end_fade(c, e); place(c, ic, x, y, (0.4 + 0.6 * k) * pulse, alpha=a); place(c, lab, x, y + sz * 0.85, 0.4 + 0.6 * k, alpha=a)


@effect('duet-frame', 'split screen: you and a mirrored duet partner side by side', 'duet')
def fx_duet_frame(c, e):
    k = ease_inout(c.lt / 0.4) * ease_inout((e.d - c.lt) / 0.4); pw = int(c.W * 0.47); ph = int(pw * 1.55); cw = c.W * 0.62; ch = cw * ph / pw
    x0 = int(clamp(c.fx - cw / 2, 0, c.W - cw)); y0 = int(clamp(c.fy - ch * 0.36, 0, c.H - ch)); crop = c.img[y0:y0 + int(ch), x0:x0 + int(cw)]
    crop = cv2.resize(crop, (pw, ph), interpolation=cv2.INTER_AREA); left = crop; right = crop[:, ::-1] * np.float32([0.95, 0.98, 1.05])
    bg = np.broadcast_to(np.float32([0.07, 0.07, 0.1]), c.img.shape).copy(); gap = int(c.W * 0.02); xl = c.W // 2 - gap // 2 - pw; xr = c.W // 2 + gap // 2; yy0 = int(c.H * 0.5 - ph / 2)
    for x, panel in ((xl, left), (xr, right)):
        m = np.zeros((ph, pw), np.float32); cv2.rectangle(m, (0, 0), (pw - 1, ph - 1), 1, -1); r = int(pw * 0.06); m = cv2.GaussianBlur(cv2.erode(m, np.ones((2 * r + 1, 2 * r + 1), np.uint8)), (0, 0), r * 0.7)[..., None]
        reg = bg[yy0:yy0 + ph, x:x + pw]; reg[:] = reg * (1 - m) + panel * m
    out = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).convert('RGBA'); d = ImageDraw.Draw(out); fs = c.W * 0.04
    for x, lab in ((xl, e.o.get('text', 'You|Duet').split('|')[0]), (xr, (e.o.get('text', 'You|Duet').split('|') + ['Duet'])[1])):
        tw = font('ui', fs).getlength(lab) + fs * 1.4; d.rounded_rectangle([x + pw / 2 - tw / 2, yy0 + ph + c.H * 0.012, x + pw / 2 + tw / 2, yy0 + ph + c.H * 0.012 + fs * 1.7], fs * 0.85, fill=(255, 255, 255, 235)); d.text((x + pw / 2, yy0 + ph + c.H * 0.012 + fs * 0.85), lab, font=font('ui', fs), fill=INK + (255,), anchor='mm')
    full = np.asarray(out.convert('RGB'), np.float32) / 255; c.img = c.img * (1 - k) + full * k


@effect('comment-pile', 'comments slide up the screen one after another', 'comments')
def fx_comment_pile(c, e):
    items = [t.split('::') for t in e.o.get('text', 'maya::this is insane|dev::wait how?!|sam::saving this|lee::part 2 please').split('|')]; n = len(items); w, h = int(c.W * 0.74), int(c.W * 0.115); step = max(0.3, (e.d - 0.5) / n)
    def build(i):
        nm, tx = (items[i] + [''])[:2]; im = rrect(w, h, h / 2, (20, 20, 24, 215)); im.alpha_composite(avatar(int(h * 0.7), nm), (int(h * 0.16), int(h * 0.15)))
        T(im, (h * 1.05, h * 0.34), nm, h * 0.23, (190, 192, 200), 'ui', 'lm'); T(im, (h * 1.05, h * 0.68), tx, h * 0.27, WHITE, 'ui', 'lm'); return shadowed(im, 6, 4, 90)
    ims = cached(e, 'ims', lambda: [build(i) for i in range(n)]); base = c.H * 0.9
    for i in range(n):
        t0 = 0.15 + i * step
        if c.lt < t0: continue
        push = sum(ease_out((c.lt - (0.15 + j * step)) / 0.3) for j in range(i + 1, n)); y = base - push * (h * 1.18); a = clamp((c.lt - t0) / 0.15) * clamp((y - c.H * 0.55) / (h * 1.5)) * end_fade(c, e)
        place(c, ims[i], c.W * 0.03 + ims[i].width / 2, y + (1 - ease_back((c.lt - t0) / 0.3)) * h, alpha=a, guard=True)


@effect('hashtag-chips', 'trending hashtag chips pop in around your head', 'hashtags')
def fx_hashtag_chips(c, e):
    tags = e.o.get('text', '#fyp|#viral|#edit|#reels|#trending').split('|'); rnd = random.Random(4); fs = c.W * 0.05
    def build():
        out = []
        for i, t in enumerate(tags):
            w = int(font('ui', fs).getlength(t) + fs * 1.5); h = int(fs * 1.9); im = rrect(w, h, h / 2, ((255, 255, 255, 245) if i % 2 == 0 else AV[i % 6] + (255,))); T(im, (w / 2, h / 2), t, fs, INK if i % 2 == 0 else WHITE, 'ui', 'mm'); out.append(shadowed(im, 6, 4, 100))
        return out
    ims = cached(e, 'ims', build)
    for i, im in enumerate(ims):
        side = -1 if i % 2 == 0 else 1; ang = math.radians(-120 + 30 * (i // 2) + rnd.uniform(-8, 8)) if side == 1 else math.radians(-60 - 30 * (i // 2) + rnd.uniform(-8, 8)); rad = c.fw * (1.2 + 0.2 * (i % 3))
        x = clamp(c.fx + side * abs(rad * math.cos(ang)) * 1.15 + side * im.width * 0.2, im.width * 0.55, c.W - im.width * 0.55); y = clamp(c.fy - c.fw * 0.1 + rad * math.sin(ang) * 1.1, c.H * 0.04, c.H * 0.9); t0 = i * 0.18
        if c.lt < t0: continue
        place(c, im, x, y + math.sin(c.lt * 2 + i) * c.W * 0.008, 0.4 + 0.6 * ease_back((c.lt - t0) / 0.3), rnd.uniform(-8, 8), alpha=clamp((c.lt - t0) / 0.1) * end_fade(c, e), guard=True)


@effect('double-tap', 'a big double-tap heart pops, spins and bursts into little hearts', 'big-heart')
def fx_double_tap(c, e):
    cx = float(e.o['x']) * c.W if 'x' in e.o else c.W * 0.5; cy = float(e.o['y']) * c.H if 'y' in e.o else min(c.H * 0.82, c.fy + c.fw * 2.4); size = int(c.W * 0.34)
    big = cached(e, 'big', lambda: shadowed(heart_img(size, (255, 45, 85)), 10, 6, 130)); k = ease_back(c.lt / 0.28); fall = clamp((c.lt - 0.9) / 0.5); a = clamp(c.lt / 0.05) * (1 - fall) * end_fade(c, e)
    place(c, big, cx, cy - fall * c.H * 0.06, (0.2 + 0.8 * k) * (1 - 0.15 * fall), -14 + 14 * ease_out(c.lt / 0.4), alpha=a)
    small = cached(e, 'sm', lambda: heart_img(int(c.W * 0.07), (255, 90, 120))); rnd = random.Random(6)
    for i in range(9):
        age = c.lt - 0.2 - i * 0.04; ang = rnd.uniform(-math.pi, 0); sp = rnd.uniform(0.18, 0.4)
        if age < 0 or age > 1.0: continue
        place(c, small, cx + math.cos(ang) * age * sp * c.W * 1.6, cy + math.sin(ang) * age * sp * c.W * 1.6 + age * age * c.W * 0.2, 1 - age * 0.5, alpha=clamp(1 - age) * end_fade(c, e))


@effect('poll-sticker', 'a story-style poll card: vote bars fill to the results', 'poll')
def fx_poll_sticker(c, e):
    q = e.o.get('text', 'Would you watch part 2?'); opts = e.o.get('options', 'Yes|No').split('|'); pcs = [float(v) for v in e.o.get('values', '72|28').split('|')]; p = ease_out((c.lt - 0.5) / max(0.4, e.d * 0.5))
    w, h = int(c.W * 0.74), int(c.W * 0.4); im = rrect(w, h, h * 0.1, (255, 255, 255, 248)); d = ImageDraw.Draw(im); T(im, (w / 2, h * 0.17), q, h * 0.1, INK, 'ui', 'mm')
    for i, (o, v) in enumerate(zip(opts, pcs)):
        y0 = h * (0.34 + 0.3 * i); y1 = y0 + h * 0.24; d.rounded_rectangle([w * 0.06, y0, w * 0.94, y1], (y1 - y0) / 2, fill=(235, 235, 240, 255))
        win = v == max(pcs)
        if p > 0.02: d.rounded_rectangle([w * 0.06, y0, w * 0.06 + w * 0.88 * v / 100 * p, y1], (y1 - y0) / 2, fill=((140, 90, 255) if win else (190, 190, 200)) + (255,))
        T(im, (w * 0.12, (y0 + y1) / 2), o, h * 0.095, WHITE if (win and p > 0.5) else INK, 'ui', 'lm'); T(im, (w * 0.9, (y0 + y1) / 2), f'{int(v * p)}%', h * 0.095, INK, 'ui', 'rm')
    x, y = slot(c, w, h); place(c, shadowed(im, 10, 7, 110), x, y, 0.5 + 0.5 * ease_back(c.lt / 0.35), alpha=clamp(c.lt / 0.1) * end_fade(c, e), guard=(y - h / 2) < c.fy + c.fw * 0.7)


@effect('music-tag', 'a now-playing tag with a scrolling title and a live equalizer', 'now-playing')
def fx_music_tag(c, e):
    title = e.o.get('text', 'Original audio  -  your name'); h = int(c.W * 0.085); w = int(c.W * 0.62); im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], h / 2, fill=(20, 20, 24, 220))
    nx, ny = h * 0.5, h * 0.55; d.ellipse([nx - h * 0.13, ny + h * 0.03, nx + h * 0.05, ny + h * 0.2], fill=WHITE + (255,)); d.line([(nx + h * 0.04, ny + h * 0.1), (nx + h * 0.04, ny - h * 0.3)], fill=WHITE + (255,), width=max(2, int(h * 0.05))); d.line([(nx + h * 0.04, ny - h * 0.3), (nx + h * 0.2, ny - h * 0.18)], fill=WHITE + (255,), width=max(2, int(h * 0.05)))
    fs = h * 0.38; unit = title + '      '; uw = int(font('ui', fs).getlength(unit)) + 1; strip = Image.new('RGBA', (uw * 3, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(strip)
    for r in range(3): sd.text((r * uw, h / 2), unit, font=font('ui', fs), fill=WHITE + (255,), anchor='lm')
    x0, x1 = int(h * 0.95), int(w - h * 1.25); off = int(c.lt * c.W * 0.1) % uw; im.alpha_composite(strip.crop((off, 0, off + x1 - x0, h)), (x0, 0))
    for j in range(4): bh = h * (0.18 + 0.34 * abs(math.sin(c.lt * 8 + j * 1.7))); bx = w - h * 0.85 + j * h * 0.17; d.rounded_rectangle([bx, h / 2 - bh / 2, bx + h * 0.09, h / 2 + bh / 2], 2, fill=(60, 220, 150, 255))
    k = ease_out(c.lt / 0.35); comp(c, shadowed(im, 6, 4, 100), lerp(-w, c.W * 0.03, k), c.H * 0.035 + (c.W * 0.095 if e.o.get('stack') else 0), alpha=end_fade(c, e))
