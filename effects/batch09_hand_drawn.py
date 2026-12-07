"""Batch 9: Hand-Drawn & Doodles (10 effects): doodle-border, pencil-sketch, cartoon-ink, paper-cutout,
scribble-fill, head-doodles, chalkboard, notebook, line-boil, comic-halftone.

Hand-drawn looks "boil": the wobble is re-rolled about 8 times a second (frame // 3), like real animation on 3s.
"""
import math, random
import numpy as np, cv2
from PIL import Image, ImageDraw
from core import *

PAL = [(255, 90, 140), (60, 200, 255), (255, 214, 10), (110, 90, 255), (60, 220, 150)]


def col(v, default): return np.float32(hexrgb(v, default)) / 255
def boil(c): return c.frame // 3                                   # a new drawing every 3 frames
def mixk(c, out, k): c.img = np.clip(c.img * (1 - k) + out * k, 0, 1)


def put_bg(c, bg, k=1.0):
    keep = 1 - k * (1 - c.m[..., None]); c.img = c.img * keep + bg * (1 - keep)


def wob(pts, amp, seed):
    """Shake a polyline by a smooth random amount so it looks drawn by hand."""
    r = random.Random(seed); p1, p2, f = r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0.5, 0.9)
    return [(x + amp * math.sin(i * f + p1), y + amp * math.cos(i * f * 1.3 + p2)) for i, (x, y) in enumerate(pts)]


def strokes_layer(c, strokes):
    """strokes: list of (points, rgb, width, fraction_drawn). Returns a full-frame RGBA float layer."""
    im = Image.new('RGBA', (c.W, c.H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for pts, colr, w, frac in strokes:
        if frac <= 0.005 or len(pts) < 2: continue
        colr = tuple(int(v) for v in colr)
        n = frac * (len(pts) - 1); i = int(n); cur = list(pts[:i + 1])
        if i < len(pts) - 1: f = n - i; cur.append((lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)))
        d.line(cur, fill=tuple(colr) + (255,), width=int(w), joint='curve'); r = w / 2
        for p in (cur[0], cur[-1]): d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=tuple(colr) + (255,))
    return np.asarray(im, np.float32) / 255


def circle_pts(cx, cy, rx, ry, n=40, a0=0.0, turns=1.0):
    return [(cx + rx * math.cos(a0 + 2 * math.pi * turns * i / n), cy + ry * math.sin(a0 + 2 * math.pi * turns * i / n)) for i in range(n + 1)]


def star_pts(cx, cy, r):
    return star_poly(cx, cy, r) + [star_poly(cx, cy, r)[0]]


def heart_pts(cx, cy, r, n=50):
    out = []
    for i in range(n + 1):
        t = i / n * 2 * math.pi; out.append((cx + r * 16 * math.sin(t) ** 3 / 17, cy - r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17))
    return out


def bolt_pts(cx, cy, r): return [(cx + x * r, cy + y * r) for x, y in ((0.15, -1), (-0.55, 0.1), (-0.05, 0.1), (-0.3, 1), (0.6, -0.2), (0.05, -0.2), (0.15, -1))]
def spiral_pts(cx, cy, r, n=60): return [(cx + r * (i / n) * math.cos(i / n * 5.5 * math.pi), cy + r * (i / n) * math.sin(i / n * 5.5 * math.pi)) for i in range(n + 1)]
def squiggle_pts(cx, cy, r, n=40): return [(cx - r + 2 * r * i / n, cy + r * 0.3 * math.sin(i / n * 6 * math.pi)) for i in range(n + 1)]
def plus_pts(cx, cy, r): return [(cx, cy - r), (cx, cy + r), (cx, cy), (cx - r, cy), (cx + r, cy)]


@effect('doodle-border', 'a wobbly hand-drawn frame scribbles itself around the screen', 'frame-doodle')
def fx_doodle_border(c, e):
    ins = c.W * 0.035; p = ease_out(c.lt / 0.9); seed = boil(c); w = max(5, c.W * 0.011); tc = col(e.o.get('color'), contrast(c)) * 255
    def rect(inset, ph):
        x0, y0, x1, y1 = inset, inset, c.W - inset, c.H - inset; pts = []
        for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
            for i in range(30): pts.append((lerp(ax, bx, i / 30), lerp(ay, by, i / 30)))
        pts.append(pts[0]); return wob(pts, c.W * 0.004, seed * 3 + ph)
    st = [(rect(ins, 1), tc, w, p), (rect(ins * 1.45, 2), PAL[int(e.o.get('accent', 2))], w * 0.7, clamp(p * 1.1 - 0.1))]
    r = c.W * 0.06; corners = [(ins * 2.6, ins * 2.6, 0), (c.W - ins * 2.6, ins * 2.6, 1), (c.W - ins * 2.6, c.H - ins * 2.6, 2), (ins * 2.6, c.H - ins * 2.6, 3)]
    for i, (x, y, j) in enumerate(corners):
        q = clamp((c.lt - 0.7 - i * 0.12) / 0.3); f = (star_pts, heart_pts, bolt_pts, star_pts)[i]
        st.append((wob(f(x, y, r), c.W * 0.002, seed + i), PAL[(i + 2) % 5], w * 0.8, q))
    layer = strokes_layer(c, st); comp(c, layer, 0, 0, alpha=clamp((e.d - c.lt) / 0.25), guard=True)


@effect('pencil-sketch', 'the picture becomes a graphite pencil drawing on paper', 'sketch')
def fx_pencil_sketch(c, e):
    k = fade(c, e, 0.4, 0.4); g = (luma(c.img)[..., 0] * 255).astype(np.uint8); inv = 255 - g
    bl = cv2.GaussianBlur(inv, (0, 0), max(2, c.W * 0.012)); sk = cv2.divide(g, 255 - bl + 1, scale=256).astype(np.float32) / 255
    rnd = np.random.default_rng(boil(c)); grain = cv2.resize(rnd.normal(0, 1, (c.H // 3, c.W // 3)).astype(np.float32), (c.W, c.H))
    sk = np.clip(sk ** 1.4 + grain * 0.025, 0, 1)[..., None]; paper = np.float32([0.97, 0.95, 0.9])
    out = paper * (0.15 + 0.85 * sk); out = out * np.float32([0.95, 0.96, 1.0])
    mixk(c, out, k)


@effect('cartoon-ink', 'flat cartoon colours with bold black ink outlines', 'toon')
def fx_cartoon_ink(c, e):
    k = fade(c, e, 0.35, 0.35); s = 2; h, w = c.H // s, c.W // s
    small = cv2.resize((c.img * 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_AREA)
    for _ in range(2): small = cv2.bilateralFilter(small, 7, 40, 7)
    L = int(e.o.get('levels', 6)); q = (np.floor(small.astype(np.float32) / 256 * L) + 0.5) / L
    gray = cv2.medianBlur(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), 5)
    edge = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 5).astype(np.float32) / 255
    edge = cv2.erode(edge, np.ones((2, 2), np.uint8)); out = q * edge[..., None]
    out = cv2.resize(out.astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_LINEAR); lum = luma(out); out = lum + (out - lum) * 1.25
    mixk(c, out, k)


@effect('paper-cutout', 'you become a stop-motion paper cut-out on coloured paper', 'cutout')
def fx_paper_cutout(c, e):
    k = fade(c, e, 0.35, 0.35); r = random.Random(boil(c) * 7); dx, dy = r.uniform(-1, 1) * c.W * 0.004, r.uniform(-1, 1) * c.W * 0.004; ang = r.uniform(-0.6, 0.6)
    M = cv2.getRotationMatrix2D((c.fx, c.fy), ang, 1.0); M[:, 2] += (dx, dy)
    img = cv2.warpAffine(c.img, M, (c.W, c.H), borderMode=cv2.BORDER_REFLECT); m = cv2.warpAffine(c.m, M, (c.W, c.H), borderMode=cv2.BORDER_CONSTANT)
    rnd = np.random.default_rng(3); tex = cv2.resize(rnd.normal(0, 1, (c.H // 6, c.W // 6)).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_CUBIC)
    paper = (col(e.o.get('color'), (250, 205, 150)) + tex[..., None] * 0.018)
    kern = max(3, int(c.W * 0.014)) | 1; solid = (m > 0.45).astype(np.float32); border = cv2.GaussianBlur(cv2.dilate(solid, np.ones((kern, kern), np.uint8)), (0, 0), 1.2)
    shadow = cv2.GaussianBlur(np.roll(np.roll(border, int(c.W * 0.012), 0), int(c.W * 0.008), 1), (0, 0), c.W * 0.008)
    out = paper * (1 - shadow[..., None] * 0.42); out = out * (1 - border[..., None]) + np.float32([1, 1, 0.98]) * border[..., None]
    out = out * (1 - m[..., None]) + img * m[..., None]
    mixk(c, out, k)


@effect('scribble-fill', 'marker scribbles fill the background behind you', 'marker')
def fx_scribble_fill(c, e):
    k = fade(c, e, 0.2, 0.3); s = 4; h, w = c.H // s, c.W // s; canvas = np.zeros((h, w), np.uint8); rnd = random.Random(boil(c)); prog = ease_out(c.lt / 0.9)
    th = max(2, int(w * 0.045)); y = -th; x_dir = 1; pts = []; step = th * 0.82; ymax = h * prog
    while y < ymax:
        pts.append((2 if x_dir > 0 else w - 3, y)); pts.append((w - 3 if x_dir > 0 else 2, y + step * 0.5 + rnd.uniform(-3, 3))); y += step; x_dir *= -1
    if len(pts) > 1: cv2.polylines(canvas, [np.int32(pts).reshape(-1, 1, 2)], False, 255, th, cv2.LINE_AA)
    a = cv2.resize(canvas, (c.W, c.H), interpolation=cv2.INTER_LINEAR).astype(np.float32)[..., None] / 255
    paper = np.float32([0.98, 0.96, 0.9]); bg = paper * (1 - a) + col(e.o.get('color'), (255, 90, 140)) * a
    put_bg(c, bg, k)


@effect('head-doodles', 'little doodles draw themselves in an arc around your head', 'doodles')
def fx_head_doodles(c, e):
    shapes = [star_pts, heart_pts, bolt_pts, spiral_pts, squiggle_pts, plus_pts, star_pts, heart_pts]; seed = boil(c); n = len(shapes)
    st = []; r_ = c.fw * 0.2
    for i, f in enumerate(shapes):
        ang = math.radians(-165 + 150 * i / (n - 1)) if i < 6 else math.radians(15 - 30 * (i - 6)); rad = c.fw * (0.95 + 0.25 * (i % 2)); cx = c.fx + rad * math.cos(ang) * 1.2; cy = c.fy - c.fw * 0.1 + rad * math.sin(ang) * 1.05
        cx = clamp(cx, r_ * 2, c.W - r_ * 2); cy = clamp(cy, r_ * 2, c.H - r_ * 2); q = ease_out((c.lt - i * 0.14) / 0.45)
        st.append((wob(f(cx, cy, r_), c.W * 0.002, seed + i), PAL[i % 5], max(4, c.W * 0.0085), q))
    layer = strokes_layer(c, st); comp(c, layer, 0, 0, alpha=clamp((e.d - c.lt) / 0.25), guard=True)


@effect('chalkboard', 'a green chalkboard with chalk doodles replaces the room', 'blackboard')
def fx_chalkboard(c, e):
    k = fade(c, e, 0.35, 0.35); rnd = np.random.default_rng(5)
    def board():
        n1 = cv2.resize(rnd.random((c.H // 40, c.W // 40)).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_CUBIC)
        n2 = cv2.resize(rnd.random((c.H // 4, c.W // 4)).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_LINEAR)
        smear = cv2.GaussianBlur(rnd.random((c.H // 8, c.W // 8)).astype(np.float32), (0, 0), 6); smear = cv2.resize(smear, (c.W, c.H))
        base = np.float32([0.11, 0.2, 0.17]) * (0.8 + 0.4 * n1[..., None]) + n2[..., None] * 0.03 + np.clip(smear - 0.55, 0, 1)[..., None] * 0.25
        return np.clip(base, 0, 1).astype(np.float32)
    bg = cached(e, 'bg', board).copy(); seed = boil(c); chalk = np.float32([0.96, 0.96, 0.92]); w = max(4, c.W * 0.01); p = ease_out(c.lt / 1.0)
    txt = e.o.get('text', 'ideas'); tim = cached(e, 'tim', lambda: text_img(txt, c.W * 0.15, 'hand', (245, 245, 235)))
    st = [(wob(star_pts(c.W * 0.17, c.H * 0.2, c.W * 0.07), c.W * 0.002, seed), (245, 245, 235), w, clamp(p * 1.4)),
          (wob(squiggle_pts(c.W * 0.78, c.H * 0.13, c.W * 0.14), c.W * 0.002, seed + 1), (255, 220, 120), w, clamp(p * 1.2 - 0.1)),
          (wob(spiral_pts(c.W * 0.84, c.H * 0.78, c.W * 0.07), c.W * 0.002, seed + 2), (160, 220, 255), w, clamp(p * 1.2 - 0.2)),
          (wob(heart_pts(c.W * 0.14, c.H * 0.74, c.W * 0.06), c.W * 0.002, seed + 3), (255, 170, 190), w, clamp(p * 1.2 - 0.3))]
    layer = strokes_layer(c, st); dust = (np.random.default_rng(seed).random((c.H, c.W)) > 0.35).astype(np.float32)[..., None] * 0.35 + 0.65
    a = layer[..., 3:4] * dust; bg = bg * (1 - a) + layer[..., :3] * a
    put_bg(c, bg, k)
    place(c, tim, c.W * 0.5, c.H * 0.1, ease_back((c.lt - 0.3) / 0.3), -4, alpha=k, behind=True)


@effect('notebook', 'lined notebook paper replaces the room, with a margin and doodles', 'lined-paper')
def fx_notebook(c, e):
    k = fade(c, e, 0.35, 0.35); xx, yy = grid(c); gap = c.H * 0.042
    bg = np.broadcast_to(np.float32([0.99, 0.98, 0.94]), (c.H, c.W, 3)).copy()
    lines = np.clip(1 - np.abs(((yy / gap) % 1) - 0.0) * gap / 2.2, 0, 1) + np.clip(1 - np.abs(((yy / gap) % 1) - 1) * gap / 2.2, 0, 1); lines = lines * (yy > gap * 2.5)
    bg = bg * (1 - lines[..., None] * 0.4) + np.float32([0.45, 0.65, 0.95]) * lines[..., None] * 0.4
    mx = np.clip(1 - np.abs(xx - c.W * 0.12) / 2.0, 0, 1); bg = bg * (1 - mx[..., None] * 0.55) + np.float32([1.0, 0.3, 0.35]) * mx[..., None] * 0.55
    for i in range(3):
        hx, hy = c.W * 0.045, c.H * (0.2 + 0.3 * i); d_ = np.hypot(xx - hx, yy - hy); hole = np.clip((c.W * 0.016 - d_) / 2 + 0.5, 0, 1); bg = bg * (1 - hole[..., None]) + np.float32([0.82, 0.8, 0.78]) * hole[..., None]
    shadow = cv2.GaussianBlur(np.roll(np.roll(c.m, int(c.W * 0.015), 0), int(c.W * 0.01), 1), (0, 0), c.W * 0.014); bg = bg * (1 - shadow[..., None] * 0.35)
    put_bg(c, bg, k)
    t = cached(e, 't', lambda: text_img(e.o.get('text', 'notes'), c.W * 0.13, 'hand', (40, 70, 190)))
    place(c, t, c.W * 0.55, c.H * 0.09, ease_back((c.lt - 0.2) / 0.3), -3, alpha=k, behind=True)


@effect('line-boil', 'the whole picture wobbles like hand-drawn animation', 'wobble')
def fx_line_boil(c, e):
    k = fade(c, e, 0.2, 0.2) * float(e.o.get('amount', 1.0)); rnd = np.random.default_rng(boil(c) + 11); h, w = c.H // 24, c.W // 24
    dx = cv2.resize(rnd.normal(0, 1, (h, w)).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_CUBIC) * c.W * 0.0052 * k
    dy = cv2.resize(rnd.normal(0, 1, (h, w)).astype(np.float32), (c.W, c.H), interpolation=cv2.INTER_CUBIC) * c.W * 0.0052 * k
    xx, yy = grid(c); c.img = cv2.remap(c.img, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    c.m = cv2.remap(c.m, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    g = cv2.GaussianBlur(luma(c.img)[..., 0], (0, 0), 1.0); ed = np.clip(np.abs(cv2.Laplacian(g, cv2.CV_32F)) * 6, 0, 1)[..., None]
    c.img = c.img * (1 - 0.55 * k * ed)


@effect('comic-halftone', 'pop-art comic print: halftone dots and bold flat colour', 'pop-art')
def fx_comic_halftone(c, e):
    k = fade(c, e, 0.3, 0.3); xx, yy = grid(c); cell = c.W * 0.014; a = math.radians(45)
    u = (xx * math.cos(a) + yy * math.sin(a)) / cell; v = (-xx * math.sin(a) + yy * math.cos(a)) / cell
    d = np.hypot((u % 1) - 0.5, (v % 1) - 0.5); lum = luma(c.img)[..., 0]
    r = 0.62 * np.sqrt(np.clip((0.88 - lum) / 0.88, 0, 1)); dots = np.clip((r - d) / 0.08 + 0.5, 0, 1)[..., None]
    L = 5; post = (np.floor(c.img * L) + 0.5) / L; lm = luma(post); post = lm + (post - lm) * 1.4
    out = np.clip(post, 0, 1) * (1 - dots * 0.78)
    mixk(c, np.clip(out + 0.06, 0, 1), k)
