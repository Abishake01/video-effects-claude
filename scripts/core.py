"""Core engine: registry, drawing helpers, person/face tracking, frame IO.

Effects are plain functions `fn(c, e)` registered with @effect. For every frame inside an
effect's window the renderer builds a context `c`:
    c.img  float32 HxWx3 in 0..1 (edit in place)      c.m   float32 HxW person mask 0..1
    c.W, c.H  frame size                              c.fx, c.fy, c.fw  face centre x, y and width (px)
    c.t  video time (s)                               c.lt  seconds since this effect started
and an effect object `e` with `e.d` (duration), `e.o` (options dict), `e.state` (per-effect cache).
"""
import math, os, subprocess
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_FILES = {'bold': 'ArchivoBlack-Regular.ttf', 'serif': 'InstrumentSerif-Italic.ttf', 'mono': 'SpaceMono-Bold.ttf',
              'hand': 'PermanentMarker-Regular.ttf', 'ui': 'Inter.ttf', 'anton': 'Anton-Regular.ttf',
              'mont': 'Montserrat.ttf', 'didone': 'PlayfairDisplay.ttf'}
VARIABLE = {'ui': [24, 640], 'mont': [700], 'didone': [700]}
CREAM, INK, YELLOW, RED = (244, 233, 216), (22, 22, 24), (255, 214, 10), (235, 50, 45)

EFFECTS, ALIASES = {}, {}


def effect(name, desc, *aliases):
    def deco(fn):
        EFFECTS[name] = (fn, desc)
        for a in aliases: ALIASES[a] = name
        return fn
    return deco


# ---------- math ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_inout(x): x = clamp(x); return x * x * (3 - 2 * x)
def ease_back(x): x = clamp(x); s = 1.70158; x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k
def fade(c, e, tin=0.2, tout=0.2): return clamp(c.lt / tin) * clamp((e.d - c.lt) / tout)


def hexrgb(v, default):
    if v is None: return default
    v = str(v).lstrip('#'); return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


# ---------- text and shapes ----------
_fc = {}
def font(kind, size):
    k = (kind, int(size))
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(ROOT, 'fonts', FONT_FILES[kind]), max(6, int(size)))
        if kind in VARIABLE:
            try: f.set_variation_by_axes(VARIABLE[kind])
            except Exception: pass
        _fc[k] = f
    return _fc[k]


def text_img(s, size, kind='bold', fill=(255, 255, 255), stroke=0, stroke_fill=INK, shadow=0, glow=None):
    f = font(kind, size); bb = f.getbbox(s, stroke_width=stroke)
    pad = int(size * 0.2 + shadow * 2.5 + (glow[1] * 2.5 if glow else 0)) + 4
    w, h = bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad; pos = (pad - bb[0], pad - bb[1])
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pos[0], pos[1] + shadow * 0.5), s, font=f, fill=(0, 0, 0, 170), stroke_width=stroke)
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(shadow)))
    if glow:
        g = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(g).text(pos, s, font=f, fill=tuple(glow[0]) + (255,))
        g = g.filter(ImageFilter.GaussianBlur(glow[1])); im = Image.alpha_composite(Image.alpha_composite(im, g), g)
    ImageDraw.Draw(im).text(pos, s, font=f, fill=tuple(fill) + (255,), stroke_width=stroke, stroke_fill=tuple(stroke_fill) + (255,))
    return im


def fit_text(s, max_w, kind='bold', start=400, **kw):
    size = start
    while size > 10 and font(kind, size).getlength(s) > max_w: size = int(size * 0.92)
    return text_img(s, size, kind, **kw)


def rrect(w, h, r, fill, outline=None, width=0):
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], int(r), fill=fill, outline=outline, width=width)
    return im


def shadowed(im, blur=14, dy=8, alpha=120):
    pad = blur * 2 + abs(dy)
    out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(im.split()[3].point(lambda v: v * alpha // 255))
    out.paste(sh, (pad, pad + dy), sh); out = out.filter(ImageFilter.GaussianBlur(blur)); out.alpha_composite(im, (pad, pad))
    return out


# ---------- compositing ----------
def comp(c, layer, x, y, alpha=1.0, behind=False, guard=False):
    """Alpha-composite an RGBA PIL image/array at top-left (x, y).
    behind=True hides it wherever the person is; guard=True only hides it over the face."""
    L = np.asarray(layer.convert('RGBA'), np.float32) / 255 if isinstance(layer, Image.Image) else layer
    h, w = L.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; a = L[..., 3:4] * alpha; m = c.m[y0:y1, x0:x1, None]
    if behind: a = a * (1 - m)
    elif guard:
        yy, xx = np.ogrid[y0:y1, x0:x1]
        e = ((xx - c.fx) / (c.fw * 0.95)) ** 2 + ((yy - c.fy) / (c.fw * 1.3)) ** 2
        a = a * (1 - np.clip((1.2 - e) / 0.3, 0, 1)[..., None] * m)
    d = c.img[y0:y1, x0:x1]; d[:] = d * (1 - a) + L[..., :3] * a


def place(c, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0, behind=False, guard=False):
    """Draw a PIL image centred on (cx, cy), scaled and rotated (degrees, counter-clockwise)."""
    if scale <= 0.01 or alpha <= 0: return
    if abs(scale - 1) > 0.005: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if abs(rot) > 0.05: im = im.rotate(rot, Image.BICUBIC, expand=True)
    comp(c, im, cx - im.width / 2, cy - im.height / 2, alpha, behind, guard)


def camera(c, zoom, cx, cy):
    """Zoom the frame and person mask toward (cx, cy). Capped at 2x so it stays sharp."""
    zoom = min(zoom, 2.0)
    if zoom <= 1.002: return
    cw, ch = c.W / zoom, c.H / zoom; x0 = clamp(cx - cw / 2, 0, c.W - cw); y0 = clamp(cy - ch / 2, 0, c.H - ch)
    M = np.float32([[zoom, 0, -x0 * zoom], [0, zoom, -y0 * zoom]])
    c.img = cv2.warpAffine(c.img, M, (c.W, c.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    c.m = cv2.warpAffine(c.m, M, (c.W, c.H), flags=cv2.INTER_LINEAR)
    c.fx, c.fy, c.fw = (c.fx - x0) * zoom, (c.fy - y0) * zoom, c.fw * zoom


def face_cam(c, zoom, head_at=0.40):
    z = min(zoom, 2.0); camera(c, z, c.fx, c.fy + (c.H / z) * (0.5 - head_at))


def luma(img): return (img @ np.float32([0.299, 0.587, 0.114]))[..., None]


def cached(e, key, fn):
    if key not in e.state: e.state[key] = fn()
    return e.state[key]


_grid = {}
def grid(c):
    if (c.W, c.H) not in _grid: _grid[(c.W, c.H)] = np.mgrid[0:c.H, 0:c.W].astype(np.float32)[::-1]
    return _grid[(c.W, c.H)]  # (xx, yy)


def above_head(c, h, gap=0.15):
    """Centre y for an h-tall element sitting just above the hair line, kept on screen."""
    return max(h / 2 + c.H * 0.03, c.fy - c.fw * (1.15 + gap) - h / 2)


def contrast(c):
    """Dark ink on a bright room, cream on a dark one."""
    return INK if float(luma(c.img[::8, ::8]).mean()) > 0.55 else CREAM


def slot(c, w, h):
    """Where a w x h card goes: above the head if there is room, otherwise along the bottom."""
    cy = c.fy - c.fw * 1.27 - h / 2
    if cy - h / 2 >= c.H * 0.02: return clamp(c.fx, w / 2 + 4, c.W - w / 2 - 4), cy
    return c.W / 2, c.H - h / 2 - c.H * 0.03


def star_poly(cx, cy, r, pts=5):
    out = []
    for i in range(pts * 2):
        a = -math.pi / 2 + i * math.pi / pts; rr = r if i % 2 == 0 else r * 0.42
        out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return out


def heart_img(size, color=(255, 45, 85)):
    """A heart drawn from the classic parametric curve, supersampled for smooth edges."""
    from PIL import ImageDraw
    S = size * 4; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); pts = []
    for i in range(200):
        t = i / 200 * 2 * math.pi
        x = 16 * math.sin(t) ** 3; y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((S / 2 + x * S / 36, S / 2 + 1 + y * S / 36 + S * 0.02))
    ImageDraw.Draw(im).polygon(pts, fill=tuple(color) + (255,))
    return im.resize((size, size), Image.LANCZOS)


def cursor_img(size):
    from PIL import ImageDraw
    S = size * 4; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(0.08, 0.04), (0.08, 0.82), (0.3, 0.62), (0.46, 0.96), (0.6, 0.9), (0.45, 0.58), (0.76, 0.58)]
    pts = [(x * S, y * S) for x, y in pts]
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=S // 24)
    return shadowed(im.resize((size, size), Image.LANCZOS), 4, 3, 120)


# ---------- tracking ----------
def guided(I, p, r=8, eps=2e-3):
    box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
    mI, mp_ = box(I), box(p); a = (box(I * p) - mI * mp_) / (box(I * I) - mI * mI + eps); b = mp_ - a * mI
    return np.clip(box(a) * I + box(b), 0, 1)


class Tracker:
    """Person mask (MediaPipe selfie segmenter) + face box (YuNet) for one frame at a time."""
    def __init__(self, aw, ah):
        import mediapipe as mp
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions
        self.mp = mp
        self.seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(ROOT, 'models', 'selfie_segmenter.tflite')),
            running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
        self.fd = cv2.FaceDetectorYN.create(os.path.join(ROOT, 'models', 'yunet.onnx'), '', (aw, ah), 0.6, 0.3, 20)
        self.prev = None

    def __call__(self, rgb, ms):
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        m = self.seg.segment_for_video(img, ms).confidence_masks[-1].numpy_view().astype(np.float32)
        m = m.reshape(m.shape[0], m.shape[1])
        if m.shape != rgb.shape[:2]: m = cv2.resize(m, (rgb.shape[1], rgb.shape[0]))
        m = guided(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255, m)
        m = np.clip((m - 0.5) * 1.6 + 0.5, 0, 1)
        if self.prev is not None: m = 0.65 * m + 0.35 * self.prev
        self.prev = m
        _, f = self.fd.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)); face = None
        if f is not None and len(f):
            r = max(f, key=lambda r: r[2] * r[3] * r[-1]); face = (r[0] + r[2] / 2, r[1] + r[3] / 2, r[2])
        else:  # fall back to the top of the person mask
            rows = np.where((m > 0.5).sum(1) > m.shape[1] * 0.01)[0]
            if len(rows):
                top = rows[0]; band = m[top:top + max(4, int(m.shape[0] * 0.06))] > 0.5; xs = np.where(band.any(0))[0]
                fw = max(8.0, (xs.max() - xs.min()) * 0.8); face = (float(xs.mean()), top + fw * 0.7, fw)
        return (m * 255).astype(np.uint8), face


def smooth(vals, fps, tau=0.18):
    """Fill gaps, then forward+backward exponential smoothing (no lag)."""
    idx = [i for i, v in enumerate(vals) if v is not None]
    if not idx: return None
    arr = np.array([vals[i] if vals[i] is not None else (np.nan,) * 3 for i in range(len(vals))], np.float64)
    for k in range(3):
        col = arr[:, k]; good = ~np.isnan(col); col[~good] = np.interp(np.where(~good)[0], np.where(good)[0], col[good]); arr[:, k] = col
    a = 1 - math.exp(-1 / (fps * tau))
    for i in range(1, len(arr)): arr[i] = arr[i - 1] + a * (arr[i] - arr[i - 1])
    for i in range(len(arr) - 2, -1, -1): arr[i] = arr[i + 1] + a * (arr[i] - arr[i + 1])
    return arr


# ---------- video IO ----------
def probe(path):
    o = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                 'stream=width,height,r_frame_rate:format=duration', '-of', 'json', path])
    import json; j = json.loads(o); s = j['streams'][0]; n, d = s['r_frame_rate'].split('/')
    fps = float(n) / float(d)
    rot = 0
    try:
        t = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream_side_data=rotation', '-of', 'csv=p=0', path]).decode().strip()
        rot = int(float(t.split()[0])) if t else 0
    except Exception: pass
    w, h = int(s['width']), int(s['height'])
    if abs(rot) in (90, 270): w, h = h, w  # ffmpeg auto-rotates
    return fps, float(j['format']['duration']), w, h


def read_frames(path, W, H, fps):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fps},scale={W}:{H}:flags=bicubic,format=rgb24', '-f', 'rawvideo', '-'],
                         stdout=subprocess.PIPE, bufsize=10 ** 8)
    n = W * H * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally:
        if p.poll() is None: p.kill()
        p.stdout.close(); p.wait()
