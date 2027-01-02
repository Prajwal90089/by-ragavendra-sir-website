"""Builds every frame of the 5-minute film (except the 3D opening, rendered in Blender by opening.py)
and writes them as JPEGs to frames/. Blender (edit.py) then joins them with the music and encodes the MP4.

Run:  python3 compose.py [first_frame last_frame]   (frames are 0-based, 30 fps)
Photos are only scaled, moved, framed and faded; their content is never altered.
Every figure below comes from the website's reports (see storyboard.md for the source of each).
"""
import os, sys, math, functools
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

V = os.path.dirname(os.path.abspath(__file__)) + "/"
W, H, FPS = 1920, 1080, 30
import beats as BT
import devfilm as DF, facts
import sketch as SKT
SLOW = BT.SLOW              # the film plays 1.25x slower than its timeline: frame f shows timeline time f / (FPS * SLOW)
TOTAL = round(BT.ENDF * FPS * SLOW)  # 15728 frames (8:44); every time below is timeline time as written (beats.py: the
                                     # 3D map plays faster, so frame f shows written time unwarp(f / (FPS * SLOW)))
MAP_AT = 45.5                # 0:45.5-1:18  the constituency on the 3D map, then B Y Raghavendra (film time)
INS_AT, INS = 78.0, 20.0     # 1:18-1:38  RSS section (film time), 20 s long
SH = INS_AT + INS - 65.0     # after the RSS section, film time t shows the main timeline at t - SH
OUT = V + "frames/"

GOLD = (242, 179, 61); SAFFRON = (229, 115, 27); CREAM = (250, 242, 228); WHITE = (255, 255, 255)
KN_FONTS = {"serif": "NotoSerifKannada-ExtraBold.ttf", "serif2": "NotoSerifKannada-SemiBold.ttf",
            "sans": "NotoSansKannada-Medium.ttf", "sansb": "NotoSansKannada-Bold.ttf"}
FONTS = dict(KN_FONTS, **{"kn" + k: v for k, v in KN_FONTS.items()})   # "kn..." keys stay Kannada in both films


import re
LANG = os.environ.get("FILM_LANG", "kn")          # kn (Kannada) or en (English)
if LANG == "en":
    FONTS = dict({"serif": "NotoSerif-ExtraBold.ttf", "serif2": "NotoSerif-SemiBold.ttf",
                  "sans": "NotoSans-Medium.ttf", "sansb": "NotoSans-Bold.ttf"}, **{"kn" + k: v for k, v in KN_FONTS.items()})
    OUT = V + "frames_en/"
    from film_en import EN
KN_RE = re.compile("[\u0C80-\u0CFF]")


def K(s):
    """Kannada text as written, or its English version (film_en.py) for the English film."""
    if LANG != "en" or not KN_RE.search(s): return s
    if s in EN: return EN[s]
    out = s
    for k in sorted(EN, key=len, reverse=True):
        if k in out: out = out.replace(k, EN[k])
    if KN_RE.search(out): raise ValueError("no English for: " + s)
    return out


@functools.lru_cache(None)
def font(key, size):
    return ImageFont.truetype(V + "fonts/" + FONTS[key], size, layout_engine=ImageFont.Layout.RAQM)


def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def lerp(a, b, u): return a + (b - a) * u


def inr(n):
    """Indian digit grouping: 204578 -> 2,04,578."""
    s = str(int(n))
    if len(s) <= 3: return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
    if head: parts.insert(0, head)
    return ",".join(parts) + "," + tail


@functools.lru_cache(None)
def photo(name):
    if name.startswith("m:"): return Image.open(V + "img/mattes/" + name[2:] + ".png").convert("RGB")
    return Image.open(V + "img/" + name + ".jpg").convert("RGB")


@functools.lru_cache(None)
def cover(name, cw, ch, focus=0.5, blur=0, dim=0.0):
    """Photo scaled to cover cw x ch (crop only), optionally blurred/dimmed for card backdrops."""
    im = photo(name); s = max(cw / im.width, ch / im.height)
    r = im.resize((max(cw, round(im.width * s)), max(ch, round(im.height * s))), Image.LANCZOS)
    x = (r.width - cw) // 2; y = round((r.height - ch) * focus)
    r = r.crop((x, y, x + cw, y + ch))
    if blur: r = r.resize((cw // 4, ch // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur / 4)).resize((cw, ch), Image.BICUBIC)
    if dim: r = Image.blend(r, Image.new("RGB", r.size, (8, 12, 10)), dim)
    return r


CW, CH = 2400, 1350   # working canvas, 1.25 x the frame, so zooms never upscale past it


def kb(name, u, z0, z1, p0, p1, focus=0.5, blur=0, dim=0.0, rot=(0, 0)):
    """Ken Burns: slow zoom, pan and a gentle roll across a cover-cropped photo."""
    src = cover(name, CW, CH, focus, blur, dim)
    z = lerp(z0, z1, eio(u)) * (1.05 if rot != (0, 0) else 1); px = lerp(p0[0], p1[0], u); py = lerp(p0[1], p1[1], u)
    vw, vh = CW / z, CH / z
    cx, cy = (CW - vw) * px + vw / 2, (CH - vh) * py + vh / 2
    th = math.radians(lerp(rot[0], rot[1], u)); k = vw / W
    a_, b_, d_, e_ = k * math.cos(th), -k * math.sin(th), k * math.sin(th), k * math.cos(th)
    return src.transform((W, H), Image.AFFINE, (a_, b_, cx - a_ * W / 2 - b_ * H / 2, d_, e_, cy - d_ * W / 2 - e_ * H / 2), Image.BILINEAR)


@functools.lru_cache(None)
def framed(name, maxw, maxh, rot=0, border=10):
    """Photo in a cream border with a soft shadow (presentation only)."""
    im = photo(name)
    s = min(maxw / im.width, maxh / im.height, 2.2)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    b = Image.new("RGB", (im.width + 2 * border, im.height + 2 * border), (246, 238, 222)); b.paste(im, (border, border))
    pad = 50
    out = Image.new("RGBA", (b.width + 2 * pad, b.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0); ImageDraw.Draw(sh).rectangle((pad + 6, pad + 14, pad + b.width + 6, pad + b.height + 14), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    out.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (0, 0), sh)
    out.paste(b, (pad, pad))
    if rot: out = out.rotate(rot, Image.BICUBIC, expand=True)
    return out


def alpha_mul(im, a):
    if a >= 0.999: return im
    r, g, b, al = im.split(); al = al.point(lambda v: int(v * a)); return Image.merge("RGBA", (r, g, b, al))


# ------------------------------------------------------------------ shots
TR_CYCLE = ["dissolve", "slide", "door", "wipe", "lotus", "dissolve", "streak", "slide", "iris", "dissolve", "door", "wipe", "flash", "slide", "lotus", "dissolve"]
ROLLS = [(-.7, .7), (.7, -.7), (0, .9), (.9, 0)]
_tr_i = [0]
class Shot:
    xf = 0.6
    def __init__(self, t0, t1, xf=0.6, tr=None):
        self.t0, self.t1, self.xf = t0, t1, xf
        if tr is None:
            tr = TR_CYCLE[_tr_i[0] % len(TR_CYCLE)]
            if xf >= .45: self.xf = max(xf, .85)
        self.roll = ROLLS[_tr_i[0] % 4]; _tr_i[0] += 1
        self.tr = tr
    def u(self, t): return clamp((t - self.t0) / (self.t1 - self.t0))


class Fill(Shot):
    def __init__(self, name, t0, t1, z=(1.0, 1.12), p0=(.5, .5), p1=(.5, .5), focus=.5, dim=0.0, xf=.6, blur=0, tr=None):
        super().__init__(t0, t1, xf, tr); self.a = (name, z, p0, p1, focus, blur, dim)
    def render(self, t):
        n, z, p0, p1, f, b, d = self.a
        return kb(n, self.u(t), z[0], z[1], p0, p1, f, b, d, self.roll)


class Item:
    """One framed photo in a collage: turns gently into place, drifts (parallax), slowly grows."""
    def __init__(self, name, t_in, cx, cy, maxw, maxh, rot=0, drift=(0, 0), s=(1.0, 1.05), enter=(0, 70)):
        self.n, self.t_in, self.c, self.m, self.rot, self.drift, self.s, self.enter = name, t_in, (cx, cy), (maxw, maxh), rot, drift, s, enter


def persp_coeffs(dst, src):
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float))


def tilt(card, ang_y, ang_x=0.0, f=1600):
    """Rotate a flat card in 3D (about its vertical and horizontal axes) with perspective."""
    w, h = card.size; pts = []
    cy, sy, cx_, sx = math.cos(ang_y), math.sin(ang_y), math.cos(ang_x), math.sin(ang_x)
    for (x, y) in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        X, Z = x * cy, x * sy
        Y, Z = y * cx_ - Z * sx, y * sx + Z * cx_
        s_ = f / (f + Z); pts.append((X * s_, Y * s_))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = min(xs), min(ys); dst = [(x - x0, y - y0) for x, y in pts]
    size = (int(max(xs) - x0) + 1, int(max(ys) - y0) + 1)
    c = persp_coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)])
    if abs(ang_y) > .01 or abs(ang_x) > .01:
        a = np.asarray(card, np.float32).copy(); xs_ = np.linspace(-1, 1, w, dtype=np.float32)[None, :, None]
        light = 1 - .42 * math.sin(ang_y) * xs_ - .15 * abs(math.sin(ang_x))          # key light from the front-left
        gx = -.9 * math.sin(ang_y) * 2.2                                               # glint follows the turn
        glint = np.exp(-((xs_ - gx) / .22) ** 2) * 70 * min(1, abs(ang_y) * 3)
        a[..., :3] = np.clip(a[..., :3] * light + glint, 0, 255); card = Image.fromarray(a.astype(np.uint8), "RGBA")
    return card.transform(size, Image.PERSPECTIVE, tuple(c), Image.BICUBIC)


class Collage(Shot):
    def __init__(self, bg, t0, t1, items, xf=.6, bgdim=.55, tr=None):
        super().__init__(t0, t1, xf, tr); self.bg, self.items, self.bgdim = bg, items, bgdim
    def render(self, t):
        u = self.u(t)
        img = kb(self.bg, u, 1.04, 1.12, (.45, .5), (.55, .5), .5, 60, self.bgdim).convert("RGBA")
        for it in self.items:
            if t < it.t_in: continue
            e = 1 - (1 - clamp((t - it.t_in) / 1.2)) ** 3        # eases into place: no overshoot, no stretch
            card = SKT.card(it.n[7:], it.m[0], it.m[1], it.rot, t - it.t_in) if it.n.startswith("sketch:") else framed(it.n, it.m[0], it.m[1], it.rot)
            sc = lerp(it.s[0], it.s[1], u) * lerp(.97, 1.0, e)
            c = card.resize((round(card.width * sc), round(card.height * sc)), Image.BILINEAR)
            sgn = -1 if it.enter[0] > 0 else 1
            ay = sgn * math.radians(20) * (1 - e) + math.radians(1.6) * math.sin(t * .5 + it.c[0])
            ax = math.radians(6) * (1 - e) + math.radians(1.2) * math.sin(t * .4 + it.c[1])
            c = tilt(c, ay, ax); cw, ch = c.size
            x = it.c[0] + it.drift[0] * u + it.enter[0] * (1 - e) - cw / 2
            y = it.c[1] + it.drift[1] * u + it.enter[1] * (1 - e) - ch / 2
            img.alpha_composite(alpha_mul(c, e), (round(x), round(y))) if 0 <= x and 0 <= y and x + cw <= W and y + ch <= H else img.paste(c, (round(x), round(y)), alpha_mul(c, e))
        return img.convert("RGB")


def card(name, t0, t1, cx=960, cy=540, maxw=1500, maxh=880, rot=0, drift=(0, -20), xf=.6, bgdim=.55):
    return Collage(name, t0, t1, [Item(name, t0, cx, cy, maxw, maxh, rot, drift, enter=(0, 40))], xf, bgdim)


class Opening(Shot):
    """Frames rendered by Blender (opening.py)."""
    def render(self, t):
        return seq_frame("opening", t * FPS + 1, 540)


SEQ_DIR = {"map": os.environ.get("MAP_DIR")}       # MAP_DIR: show a preview render of the map instead of render/map


@functools.lru_cache(8)
def _seq_img(name, i):
    f = (SEQ_DIR[name].rstrip("/") + "/%04d.png" % i) if SEQ_DIR.get(name) else V + "render/%s/%04d.png" % (name, i)
    if not os.path.exists(f): return Image.new("RGB", (W, H))
    im = Image.open(f).convert("RGB")
    return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)


def seq_frame(name, pos, n):
    """A Blender sequence (render/<name>/%04d.png, frames 1-n) at a fractional frame: the film plays SLOW times slower
    than the sequence was rendered, so a frame that falls between two rendered ones is blended from both."""
    pos = min(max(pos, 1.0), float(n)); i = int(pos); u = pos - i
    if u < .02 or i >= n: return _seq_img(name, i)
    if u > .98: return _seq_img(name, i + 1)
    return Image.blend(_seq_img(name, i), _seq_img(name, i + 1), u)


# ------------------------------------------------------------------ overlays
def text_img(lines, align="left", gap=14):
    """lines: [(text, fontkey, size, color)] -> RGBA block with a soft shadow."""
    lines = [(s if k.startswith("kn") else K(s), k, z, c) for s, k, z, c in lines]   # "kn" fonts: kept in Kannada
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    boxes = [d0.textbbox((0, 0), s, font=font(k, z)) for s, k, z, c in lines]
    ws = [b[2] - b[0] for b in boxes]; hs = [round(z * 1.45) for s, k, z, c in lines]
    bw, bh = max(ws) + 60, sum(hs) + gap * (len(lines) - 1) + 60
    txt = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
    sh = Image.new("L", (bw, bh), 0); ds = ImageDraw.Draw(sh)
    y = 30; bands = []
    for (s, k, z, c), w, h, b in zip(lines, ws, hs, boxes):
        bands.append((y - 10, h + 20))
        x = 30 + (0 if align == "left" else (max(ws) - w) // 2 if align == "center" else max(ws) - w) - b[0]
        d.text((x, y), s, font=font(k, z), fill=c); ds.text((x, y + 3), s, font=font(k, z), fill=200)
        y += h + gap
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); out.paste(Image.new("RGBA", (bw, bh), (0, 0, 0, 210)), (0, 0), sh)
    out.alpha_composite(txt); out.info["bands"] = bands; return out


def wipe_img(im, e):
    """Write-on: letters appear left to right behind a soft edge while a warm light sweeps through them."""
    if e >= 1: return im
    w = im.width; edge = -0.25 * w + 1.5 * w * e
    ramp = np.clip((edge - np.arange(w)) / (0.25 * w), 0, 1)
    arr = np.array(im); arr[..., 3] = (arr[..., 3] * ramp[None, :]).astype(np.uint8)
    if e < .98:
        sh = np.exp(-((np.arange(w, dtype=np.float32) - edge) / 45) ** 2) * math.sin(math.pi * e) * .75
        rgb = arr[..., :3].astype(np.float32); rgb += (np.array((255, 236, 190), np.float32) - rgb) * sh[None, :, None]
        arr[..., :3] = rgb.astype(np.uint8)
    return Image.fromarray(arr)


class Text:
    def __init__(self, lines, t0, t1, x, y, align="left", anim="rise", anchor="tl", gap=14):
        self.img = text_img(lines, align, gap); self.t0, self.t1, self.anim = t0, t1, anim
        self.bar = False   # clean editorial captions: no side bars
        w, h = self.img.size
        room = (W - 50 - (x - 30)) if anchor[1] == "l" else W - 40 if anchor[1] == "c" else x + 20
        if w > room:   # longer (English) lines: shrink the block to fit the frame
            k = room / w; bands = self.img.info["bands"]
            self.img = self.img.resize((int(w * k), int(h * k)), Image.LANCZOS)
            self.img.info["bands"] = [(int(a * k), int(b * k)) for a, b in bands]; w, h = self.img.size
        self.x = x - 30 if anchor[1] == "l" else x - w // 2 if anchor[1] == "c" else x - w + 30
        self.y = y - 30 if anchor[0] == "t" else y - h // 2 if anchor[0] == "c" else y - h + 30
    def alpha(self, t): return clamp((t - self.t0) / .6) * clamp((self.t1 - t) / .5)
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        a = self.alpha(t); im = self.img; dy = 0
        if self.anim == "rise":
            fade = clamp((self.t1 - t) / .5)
            for j, (by, bh) in enumerate(im.info["bands"]):
                e = eio((t - self.t0 - j * .14) / .75)
                if e <= 0: continue
                band = im.crop((0, max(0, by), im.width, min(im.height, by + bh)))
                off = round(band.height * (1 - e)); vis = band.height - off
                if vis <= 0: continue
                img.alpha_composite(alpha_mul(band.crop((0, 0, band.width, vis)), fade * clamp(e * 1.6)), (self.x, self.y + max(0, by) + off))
            if self.bar:
                hh = round((im.height - 60) * eio((t - self.t0 - .15) / .7))
                if hh > 2: ImageDraw.Draw(img).rectangle((self.x + 6, self.y + 34, self.x + 12, self.y + 34 + hh), fill=SAFFRON + (int(255 * fade),))
            return
        elif self.anim == "wipe":
            im = wipe_img(im, eio((t - self.t0) / 1.4)); a = clamp((self.t1 - t) / .5)
        img.alpha_composite(alpha_mul(im, a), (self.x, self.y + dy))


@functools.lru_cache(None)
def gradient(kind):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    if kind == "left": a = np.clip(1 - x / (W * .62), 0, 1) ** 1.3 * 0.78
    elif kind == "bottom": a = np.clip((y - H * .45) / (H * .55), 0, 1) ** 1.2 * 0.8
    elif kind == "right": a = np.clip((x - W * .4) / (W * .6), 0, 1) ** 1.2 * 0.75
    else: a = np.full((H, W), 0.5, np.float32)
    g = np.zeros((H, W, 4), np.uint8); g[..., :3] = (6, 10, 8); g[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(g, "RGBA")


class Grad:
    def __init__(self, kind, t0, t1): self.k, self.t0, self.t1 = kind, t0, t1
    def draw(self, img, t):
        if self.t0 <= t < self.t1:
            img.alpha_composite(alpha_mul(gradient(self.k), clamp((t - self.t0) / .6) * clamp((self.t1 - t) / .6)))


class Glass:
    """Frosted-glass panel that slides open behind facts."""
    def __init__(self, box, t0, t1): self.b, self.t0, self.t1 = box, t0, t1
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        x0, y0, x1, y1 = self.b; e = eio((t - self.t0) / .8); a = clamp((self.t1 - t) / .5)
        w = int((x1 - x0) * e)
        if w < 8: return
        reg = img.crop((x0, y0, x0 + w, y1)).convert("RGB").resize((max(1, w // 4), max(1, (y1 - y0) // 4)), Image.BILINEAR)
        reg = reg.filter(ImageFilter.GaussianBlur(5)).resize((w, y1 - y0), Image.BILINEAR)
        reg = Image.blend(reg, Image.new("RGB", reg.size, (10, 16, 13)), .5).convert("RGBA")
        m = Image.new("L", reg.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, y1 - y0 - 1), 10, fill=int(235 * a))
        img.paste(reg, (x0, y0), m)
        if w > 80: comp(img, alpha_mul(hair(w - 40, 1), .5 * a), x0 + 20, y0)      # thin light edge along the top


class Fn:
    """Custom animation: fn(img, local_time, duration)."""
    def __init__(self, fn, t0, t1): self.fn, self.t0, self.t1 = fn, t0, t1
    def draw(self, img, t):
        if self.t0 <= t < self.t1: self.fn(img, t - self.t0, self.t1 - self.t0)


# ---- light effects (numpy, additive)
@functools.lru_cache(None)
def vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    return (1 - 0.28 * np.clip(r - 0.45, 0, 1) ** 1.5)[..., None]


@functools.lru_cache(None)
def blob(r):
    y, x = np.mgrid[-r:r, -r:r].astype(np.float32)
    return np.clip(1 - np.sqrt(x * x + y * y) / r, 0, 1) ** 2


def add_light(a, cx, cy, r, color, k):
    b = blob(r); x0, y0 = int(cx - r), int(cy - r)
    xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + 2 * r), min(H, y0 + 2 * r)
    if xs >= xe or ys >= ye: return
    a[ys:ye, xs:xe] += b[ys - y0:ye - y0, xs - x0:xe - x0, None] * np.array(color, np.float32) * k


class Leak:
    """Warm light drifting across the frame. behind(t), if given, is a mask (1 on a figure the light passes behind) or None."""
    def __init__(self, t0, t1, k=.22, y=.3, behind=None): self.t0, self.t1, self.k, self.y, self.behind = t0, t1, k, y, behind
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        u = (t - self.t0) / (self.t1 - self.t0); f = clamp((t - self.t0) / 1.0) * clamp((self.t1 - t) / 1.0)
        m = self.behind(t) if self.behind else None
        if m is None: add_light(a, lerp(-200, W + 200, u), H * self.y + 80 * math.sin(u * 6), 900, (255, 150, 60), self.k * f); return
        b = np.zeros_like(a); add_light(b, lerp(-200, W + 200, u), H * self.y + 80 * math.sin(u * 6), 900, (255, 150, 60), self.k * f)
        a += b * (1 - m)[..., None]


class Dust:
    """Slow golden dust / bokeh, drifting upward. behind(t): None, or a mask (H x W, 1 = a figure in front) that the dust
    passes behind, so no light falls on him."""
    def __init__(self, t0, t1, n=46, seed=3, k=.55, behind=None):
        self.t0, self.t1, self.k, self.behind = t0, t1, k, behind; rng = np.random.default_rng(seed)
        self.p = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(4, 22), rng.uniform(10, 40), rng.uniform(0, 6.28)) for _ in range(n)]
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        f = clamp((t - self.t0) / 1.2) * clamp((self.t1 - t) / 1.2)
        m = self.behind(t) if self.behind else None; dst = a if m is None else np.zeros_like(a)
        for x, y, r, sp, ph in self.p:
            yy = (y - sp * t) % (H + 100) - 50; xx = x + 30 * math.sin(t * .4 + ph)
            tw = .55 + .45 * math.sin(t * 1.3 + ph)
            add_light(dst, xx, yy, int(r), (255, 200, 120), self.k * f * tw)
        if m is not None: a += dst * (1 - m)[..., None]


class Sweep:
    """A bright diagonal band that sweeps across at a scene change. behind(t), if given, is a mask (1 where the band
    passes behind something, such as a photo of him) or None."""
    def __init__(self, tc, dur=1.0, behind=None): self.t0, self.t1, self.behind = tc - dur / 2, tc + dur / 2, behind
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        u = (t - self.t0) / (self.t1 - self.t0)
        x = np.arange(W, dtype=np.float32)[None, :] + np.arange(H, dtype=np.float32)[:, None] * .45
        c = lerp(-500, W + 900, eio(u))
        band = np.exp(-((x - c) / 140) ** 2) * math.sin(math.pi * u)
        m = self.behind(t) if self.behind else None
        if m is not None: band = band * (1 - m)
        a += band[..., None] * np.array((255, 214, 150), np.float32) * .55



@functools.lru_cache(None)
def lotus(h):
    """A simple drawn lotus flower (saffron petals, green leaves)."""
    k = 4; S_ = h * k; im = Image.new("RGBA", (int(S_ * 1.5), S_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, base = im.width / 2, S_ * .72
    def petal(ang, length, width, col):
        pts = []
        for i in range(41):
            u = i / 40; yy = -length * u; xx = width * math.sin(math.pi * u) ** .9
            pts.append((xx, yy))
        pts = pts + [(-x, y) for x, y in reversed(pts)]
        ca, sa = math.cos(ang), math.sin(ang)
        d.polygon([(cx + x * ca - y * sa, base + x * sa + y * ca) for x, y in pts], fill=col, outline=(255, 244, 225, 255), width=max(2, k))
    for ang, ln, wd, col in [(-1.15, .5, .13, (214, 96, 18, 255)), (1.15, .5, .13, (214, 96, 18, 255)),
                             (-.72, .6, .15, (232, 118, 28, 255)), (.72, .6, .15, (232, 118, 28, 255)),
                             (-.34, .68, .16, (243, 140, 40, 255)), (.34, .68, .16, (243, 140, 40, 255)), (0, .74, .17, (250, 160, 52, 255))]:
        petal(ang, ln * S_, wd * S_, col)
    for sgn in (-1, 1):   # leaves
        pts = [(cx + sgn * S_ * .62 * u, base + S_ * .05 + S_ * .16 * math.sin(math.pi * u) * (1 if i < 41 else 0)) for i, u in enumerate([j / 40 for j in range(41)])]
        pts += [(cx + sgn * S_ * .62 * u, base + S_ * .05 + S_ * .04 * math.sin(math.pi * u)) for u in [j / 40 for j in range(40, -1, -1)]]
        d.polygon(pts, fill=(34, 128, 58, 255))
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


class Sprite:
    def __init__(self, img, t0, t1, x, y): self.img, self.t0, self.t1, self.x, self.y = img, t0, t1, x, y
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        e = eio((t - self.t0) / .9); a = clamp((t - self.t0) / .6) * clamp((self.t1 - t) / .5)
        sc = lerp(.7, 1.0, e); im = self.img.resize((max(1, round(self.img.width * sc)), max(1, round(self.img.height * sc))), Image.LANCZOS)
        img.alpha_composite(alpha_mul(im, a), (round(self.x - im.width / 2), round(self.y - im.height / 2)))

def comp(dst, src, x, y):
    """alpha_composite that tolerates src hanging off the frame."""
    x, y = round(x), round(y); sx0, sy0 = max(0, -x), max(0, -y)
    x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
    if x1 <= x + sx0 or y1 <= y + sy0: return
    dst.alpha_composite(src.crop((sx0, sy0, x1 - x, y1 - y)), (x + sx0, y + sy0))


class Depth:
    """Giant word placed BEHIND the person or object in a Fill shot (subject cut out with rembg, img/mattes/).
    The word stretches in and out; the subject lifts slowly towards the camera (2.5D parallax)."""
    def __init__(self, shot, text, fk, size, color, t0, t1, x, y, alpha=.92, pop=.045, maxw=1800):
        self.sh, self.t0, self.t1, self.x, self.y, self.alpha, self.pop = shot, t0, t1, x, y, alpha, pop
        w = text_img([(text, fk, size, color)])
        if w.width > maxw: w = w.resize((maxw, round(w.height * maxw / w.width)), Image.LANCZOS)
        self.word = w
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        sh = self.sh; n, z, p0, p1, f, b, d = sh.a; u = sh.u(t)
        m = kb("m:" + n, u, z[0], z[1], p0, p1, f, 0, 0, sh.roll).getchannel(0)
        lt, D = t - self.t0, self.t1 - self.t0
        ei = eio(clamp(lt / 1.0)); eo = eio(clamp((lt - (D - .6)) / .6)); g = 1 + .035 * lt / D
        sx = lerp(1.9, 1.0, ei) * lerp(1, 1.4, eo) * g; sy = lerp(.55, 1.0, ei) * lerp(1, .8, eo) * g
        wd = self.word.resize((max(1, round(self.word.width * sx)), max(1, round(self.word.height * sy))), Image.BILINEAR)
        subj = img.copy()
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        comp(layer, alpha_mul(wd, self.alpha * clamp(lt / .45) * (1 - eo)), self.x - wd.width / 2, self.y - wd.height / 2)
        sm = m.resize((W // 4, H // 4), Image.BILINEAR).transform((W // 4, H // 4), Image.AFFINE, (1, 0, -7, 0, 1, -5)).filter(ImageFilter.GaussianBlur(6))
        sh_ = np.asarray(sm.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
        la = np.asarray(layer, np.float32).copy(); la[..., :3] *= 1 - .6 * sh_
        img.alpha_composite(Image.fromarray(la.astype(np.uint8), "RGBA"))
        ma = np.asarray(m.resize((W // 8, H // 8)), np.float32)
        if ma.sum() < 1: return
        ys, xs = np.mgrid[0:H // 8, 0:W // 8]; cx, cy = (ma * xs).sum() / ma.sum() * 8, (ma * ys).sum() / ma.sum() * 8
        k = 1 + self.pop * eio(clamp(lt / D))
        co = (1 / k, 0, cx - cx / k, 0, 1 / k, cy - cy / k)
        img.paste(subj.transform((W, H), Image.AFFINE, co, Image.BILINEAR), (0, 0), m.transform((W, H), Image.AFFINE, co, Image.BILINEAR))


@functools.lru_cache(None)
def lotus_frame(i, h):
    """Frame i (1-165) of the Blender 3D lotus (lotus3d.py), cropped and scaled to height h."""
    im = Image.open(V + "render/lotus/%04d.png" % i).convert("RGBA").crop(LOTUS_BOX)
    a = np.asarray(im, np.float32).copy(); hh, ww = a.shape[:2]; f = 40.0     # feather the edges: the soft shadow fades out
    fx = np.clip(np.minimum(np.arange(ww), ww - 1 - np.arange(ww)) / f, 0, 1); fy = np.clip(np.minimum(np.arange(hh), hh - 1 - np.arange(hh)) / f, 0, 1)
    a[..., 3] *= fy[:, None] * fx[None, :]; im = Image.fromarray(a.astype(np.uint8), "RGBA")
    return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)


def _lotus_box():
    try:
        bb = [Image.open(V + "render/lotus/%04d.png" % i).getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox() for i in (45, 90, 165)]
        return (max(0, min(b[0] for b in bb) - 30), max(0, min(b[1] for b in bb) - 30), min(640, max(b[2] for b in bb) + 30), min(640, max(b[3] for b in bb) + 30))
    except Exception: return (0, 0, 640, 640)
LOTUS_BOX = _lotus_box()


class Lotus3D:
    """The 3D lotus blooms open, then keeps turning (seamless loop)."""
    def __init__(self, t0, t1, x, y, h, out=.5): self.t0, self.t1, self.x, self.y, self.h, self.out = t0, t1, x, y, h, out   # out=0: no fade-out
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        lf = (t - self.t0) * FPS                      # frames 1-45: the bloom; then 46-165 loop
        if lf < 45: i, j, u = int(lf) + 1, int(lf) + 2, lf - int(lf)
        else: q = (lf - 45) % 120; i, j, u = 46 + int(q), 46 + (int(q) + 1) % 120, q - int(q)
        if not (os.path.exists(V + "render/lotus/%04d.png" % i) and os.path.exists(V + "render/lotus/%04d.png" % j)): return
        im = lotus_frame(i, self.h)
        if u > .02: im = Image.blend(im, lotus_frame(j, self.h), u)
        a = clamp((t - self.t0) / .3) * (clamp((self.t1 - t) / self.out) if self.out else 1)
        comp(img, alpha_mul(im, a), self.x - im.width / 2, self.y - im.height / 2)


class Aura:
    """Opening: a soft, slowly shifting saffron-gold-emerald light that hugs the 3D word, with colour washes behind it."""
    def __init__(self, t0, t1): self.t0, self.t1 = t0, t1
    def light(self, arr, t):
        if not (self.t0 <= t < self.t1): return
        k = clamp((t - self.t0) / 1.5) * clamp((self.t1 - t) / 1.5)
        sw, sh_ = W // 4, H // 4
        small = np.asarray(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((sw, sh_), Image.BILINEAR).convert("L"), np.float32) / 255
        m = np.clip((small - .14) / .18, 0, 1); mi = Image.fromarray((m * 255).astype(np.uint8))
        h1 = np.asarray(mi.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
        h2 = np.asarray(mi.filter(ImageFilter.GaussianBlur(30)), np.float32) / 255
        glow = np.clip(h1 * 1.5 + h2 * 1.1 - m, 0, 1)
        x = np.linspace(0, 1, sw, dtype=np.float32)[None, :]; y = np.linspace(0, 1, sh_, dtype=np.float32)[:, None]
        w = .5 + .5 * np.sin(2 * np.pi * (x * .9 - t * .09))
        sa, go, em = np.array((255, 130, 25), np.float32), np.array((255, 205, 90), np.float32), np.array((36, 150, 64), np.float32)
        col = sa * w[..., None] + em * (1 - w[..., None]); col = col * .7 + go * .3
        b1 = np.exp(-(((x - .28 - .08 * math.sin(t * .35)) / .22) ** 2 + ((y - .5) / .35) ** 2))
        b2 = np.exp(-(((x - .74 + .08 * math.sin(t * .3)) / .22) ** 2 + ((y - .45) / .35) ** 2))
        add = glow[..., None] * col * .85 + (b1[..., None] * sa + b2[..., None] * em) * .14 * (1 - m[..., None])
        add = np.asarray(Image.fromarray(np.clip(add, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) * k
        arr[:] = 255 - (255 - arr) * (255 - add) / 255


# ------------------------------------------------------------------ helpers for chapters
def big_counter(v0, v1, fmt, t0, t1, x, y, caption, dur=2.2):
    """Big gold number rolling up, then a caption under it."""
    cap = text_img([(caption, "sansb", 44, CREAM)])
    @functools.lru_cache(64)
    def num(s): return text_img([(s, "serif", 128, GOLD)])
    @functools.lru_cache(4)
    def glow(s_):
        g = num(s_).copy(); r, gg, b, al = g.split()
        al = al.filter(ImageFilter.GaussianBlur(16)); return Image.merge("RGBA", (r, gg, b, al))
    def fn(img, lt, D):
        a = clamp(lt / .35) * clamp((D - lt) / .5)
        v = lerp(v0, v1, 1 - (1 - clamp(lt / dur)) ** 3)
        im = num(fmt(v)); x_, y_ = x - 30, y - 30 + round(28 * (1 - eio(clamp(lt / .6))))      # rises softly into place
        g = clamp(1 - abs(lt - dur - .25) / .45)
        if g > 0:
            gi = glow(fmt(v1)); img.alpha_composite(alpha_mul(gi, g * a), (x - 30, y - 30))
        img.alpha_composite(alpha_mul(im, a), (x_, y_))
        fu = clamp((lt - dur + .05) / .6)
        if 0 < fu < 1: flare(img, x - 30 + num(fmt(v1)).width * .55, y + 64, .3 * math.sin(math.pi * fu) * a, 620)
        if lt > .5: img.alpha_composite(alpha_mul(cap, clamp((lt - .5) / .6) * a), (x - 30 + round(40 * (1 - eio((lt - .5) / .7))), y + 150))
    return Fn(fn, t0, t1)


@functools.lru_cache(None)
def hair(w, th=2):
    """Gold hairline that fades out towards its right end."""
    a = np.zeros((th, w, 4), np.uint8); a[..., :3] = GOLD
    a[..., 3] = (255 * np.clip(1 - np.linspace(0, 1, w) ** 1.6, 0, 1))[None, :].astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def gold_line(x, y, w, t0, t1, th=2):
    def fn(img, lt, D):
        a = clamp((D - lt) / .5); L = int(w * eio(lt / 1.0))
        if L > 2: comp(img, alpha_mul(hair(w, th).crop((0, 0, L, th)), a), x, y)
    return Fn(fn, t0, t1)


def word_row(words, size=46, step=.8, idx=True):
    """Editorial row of words: small gold index numbers, hairline dividers, a saffron underline gliding word to word."""
    def fn(d, lt, D, s):
        f_, fi = font("serif2", size * s), font("sansb", 19 * s); x = 0; spans = []
        for i, w in enumerate(words):
            w = K(w); tw = d.textlength(w, font=f_); e = eio(clamp((lt - .15 - i * .35) / .7)); dy = 22 * s * (1 - e)
            if e > 0:
                if idx: d.text((x, 8 * s + dy), f"{i + 1:02d}", font=fi, fill=GOLD + (int(255 * e),))
                d.text((x, 34 * s + dy), w, font=f_, fill=WHITE + (int(255 * e),))
                if i < len(words) - 1: d.line((x + tw + 34 * s, 16 * s, x + tw + 34 * s, (34 + size * 1.5) * s), fill=GOLD + (int(110 * e),), width=s)
            spans.append((x, tw)); x += tw + 68 * s
        cur = clamp((lt - .9) / step, 0, len(words) - 1); i0 = int(cur); i1 = min(len(words) - 1, i0 + 1); fr = eio(clamp((cur - i0) * 2.5 - 1.5))
        ux, uw = lerp(spans[i0][0], spans[i1][0], fr), lerp(spans[i0][1], spans[i1][1], fr); uy = (34 + size * 1.62) * s
        ua = int(255 * clamp((lt - .7) / .4))
        if ua: d.rectangle((ux, uy, ux + uw, uy + 3 * s), fill=SAFFRON + (ua,))
    return fn



@functools.lru_cache(None)
def outline_num(sx):
    f_ = font("serif", 520); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); b = d0.textbbox((0, 0), sx, font=f_)
    im = Image.new("RGBA", (b[2] - b[0] + 40, b[3] - b[1] + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), sx, font=f_, fill=(0, 0, 0, 0), stroke_width=4, stroke_fill=GOLD + (255,))
    return im

def big_number(sx):
    def fn(img, lt, D):
        im = outline_num(sx); e = eio(lt / 2.6); sc = lerp(1.5, 1.0, e)
        im = im.resize((round(im.width * sc), round(im.height * sc)), Image.BILINEAR)
        im = tilt(im, math.radians(75) * (1 - eio(lt / 1.6)) + math.radians(8) * math.sin(lt * 1.3), math.radians(6) * math.sin(lt * .9))
        a = .32 * clamp(lt / .6) * clamp((D - lt) / .5)
        img.alpha_composite(alpha_mul(im, a), (round(W / 2 - im.width / 2), round(H / 2 - im.height / 2)))
    return fn

def centre_lines(y, w):
    def fn(img, lt, D):
        a = int(255 * clamp((D - lt) / .5)); L_ = w / 2 * eio(lt / .9)
        d = ImageDraw.Draw(img); d.rectangle((W / 2 - L_, y, W / 2 + L_, y + 3), fill=GOLD + (a,))
        r = 7 * clamp(lt / .5); d.ellipse((W / 2 - r, y + 1.5 - r, W / 2 + r, y + 1.5 + r), fill=SAFFRON + (a,))
    return fn

def ss_layer(fn, box, scale=2):
    """Draw anti-aliased vector graphics: fn(draw, local_t, D, s) on a 2x tile, pasted at box."""
    x0, y0, x1, y1 = box
    def go(img, lt, D):
        tile = Image.new("RGBA", ((x1 - x0) * scale, (y1 - y0) * scale), (0, 0, 0, 0))
        fn(ImageDraw.Draw(tile), lt, D, scale)
        tile = tile.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        img.alpha_composite(alpha_mul(tile, clamp(lt / .4) * clamp((D - lt) / .5)), (x0, y0))
    return go



# ------------------------------------------------------------------ the 3D map of the constituency (map3d.py)
MAPN = 360
def map_frame(t): return max(1, min(MAPN, int(round((t - MAP_AT) * FPS)) + 1))
def map_pos(t): return max(1.0, min(float(MAPN), (t - MAP_AT) * FPS + 1))


class MapShot(Shot):
    """Frames rendered by Blender (map3d.py): the eight assembly segments rise, are lit one by one and counted."""
    def render(self, t):
        return seq_frame("map", map_pos(t), MAPN)


@functools.lru_cache(None)
def map_anchors():
    """Screen position of each segment's label point for every map frame (written by map3d.py)."""
    try:
        import json; return json.load(open((SEQ_DIR["map"] or V + "render/map").rstrip("/") + "/anchors.json"))
    except Exception: return {}


def map_anchor(t):
    """The label points at time t: between two rendered map frames they are interpolated, as the picture is blended."""
    A = map_anchors(); p = map_pos(t); i = int(p); u = p - i
    a, b = A.get(str(i)), A.get(str(min(MAPN, i + 1)))
    if not a or not b or u < 1e-3: return a
    return {k: [lerp(x, y, u) for x, y in zip(a[k], b[k])] for k in a}


SEG_KN = [("bhadravati", "ಭದ್ರಾವತಿ", -1), ("shivamogga", "ಶಿವಮೊಗ್ಗ", 1), ("rural", "ಶಿವಮೊಗ್ಗ ಗ್ರಾಮಾಂತರ", -1),
          ("tirthahalli", "ತೀರ್ಥಹಳ್ಳಿ", -1), ("shikaripura", "ಶಿಕಾರಿಪುರ", -1), ("sagar", "ಸಾಗರ", -1),
          ("sorab", "ಸೊರಬ", -1), ("byndoor", "ಬೈಂದೂರು", -1)]          # -1: name above its point, 1: below
SW_FR = sorted(150 + 12 * i for i in range(8))                       # map frames at which the saffron sweep lights each segment
SEG_NAME = {n: s for n, s, _ in SEG_KN}; SEG_SIDE = {n: sd for n, _, sd in SEG_KN}


@functools.lru_cache(None)
def seg_tag(s, hot, k=1.0):
    im = text_img([(s, "sansb", 31, WHITE if hot else CREAM)])
    return im if k == 1.0 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def map_labels(img, lt, D):
    """Each segment's name pops up when its block has risen, and turns gold while it is lit."""
    A_ = map_anchor(MAP_AT + lt)
    if not A_: return
    fade = clamp((D - lt) / .5); d = ImageDraw.Draw(img)
    for j, (n, s, side) in enumerate(SEG_KN):     # Bhadravati first (the steel town we came from), the rest once the title has moved
        x, y, rise, hot = A_[n][:4]; a = clamp((rise - .6) / .3) * fade * clamp((lt - (.8 if j == 0 else 3.0 + .12 * j)) / .4)
        a *= 1 - clamp((lt - 10.2) / .4) * clamp((y - 760) / 80)      # keep the bottom clear for the closing caption
        if a <= 0 or not (-300 < x < W + 300 and -200 < y < H + 200): continue
        hot = round(hot * 8) / 8
        y1 = y + side * (28 + 12 * hot)
        col = tuple(round(lerp(c0, c1, hot)) for c0, c1 in zip(CREAM, WHITE))
        d.line((x, y, x, y1), fill=col + (int(220 * a),), width=2)
        r = 5 + 3 * hot; d.ellipse((x - r, y - r, x + r, y + r), fill=(SAFFRON if hot > .5 else col) + (int(255 * a),))
        k = round(1 + .14 * hot, 2)
        for hh, al in ((0, a * (1 - hot)), (1, a * hot)):
            if al < .02: continue
            tg = seg_tag(s, hh, k)
            ty = y1 - (30 + 46) * k + 2 if side < 0 else y1 - 30 * k + 4
            comp(img, alpha_mul(tg, al), x - tg.width / 2, ty)


def map_tour():
    """The tour of the eight segments that map3d.py wrote into anchors.json: order, first frame, frames each, finale."""
    return map_anchors().get("tour")


@functools.lru_cache(None)
def tour_name_img(s, dist):
    """A segment's name, large, with its district under it (no box)."""
    return text_img([(s, "serif", 66, WHITE), (dist, "sansb", 30, CREAM)], align="center", gap=0)


def tour_labels(img, lt, D):
    """Each segment is named large, with its district, just above its block while it is lifted out of the map
    (a gold line down to its point); then it keeps a small name like the others."""
    T = map_tour(); A_ = map_anchor(MAP_AT + lt)
    if not T or not A_: return
    f = map_pos(MAP_AT + lt); fade = clamp((D - lt) / .5); d = ImageDraw.Draw(img); bigs = []
    for i, n in enumerate(T["order"]):                                         # the large names first (they push the small ones away)
        a = T["t0"] + i * T["step"]; x, y, rise, hot, top = A_[n]
        big = clamp((f - a - 3) / 5) * (1 - clamp((f - a - T["step"] + 2) / 5)) * fade
        if big <= .01: continue
        e = eio(big); tg = tour_name_img(SEG_NAME[n], "ಉಡುಪಿ ಜಿಲ್ಲೆ" if n == "byndoor" else "ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ")
        yb = max(tg.height - 10, min(y - 70, top - 6))                         # the label's foot: above the block's top edge
        Ln = (y - yb) * e
        u = clamp((f - a - 2) / 14)                                            # a ring of light goes out from the point
        if 0 < u < 1:
            r = 10 + 70 * eio(u); d.ellipse((x - r, y - r * .55, x + r, y + r * .55), outline=GOLD + (int(200 * (1 - u)),), width=3)
        d.line((x, y, x, y - Ln), fill=GOLD + (int(240 * big),), width=3)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=GOLD + (int(255 * big),))
        lx, ly = x - tg.width / 2, y - Ln - tg.height + 24 + 26 * (1 - e)
        comp(img, alpha_mul(tg, big), lx, ly); bigs.append((lx + 20, ly + 20, lx + tg.width - 20, ly + tg.height - 20, big))
    for i, n in enumerate(T["order"]):
        a = T["t0"] + i * T["step"]; x, y, rise, hot, top = A_[n]
        if f < a + 2 or not (-300 < x < W + 300 and -200 < y < H + 200): continue
        s = SEG_NAME[n]; side = SEG_SIDE[n]
        sm = clamp((f - a - T["step"] + 3) / 5) * fade
        sm *= 1 - clamp((lt - 10.2) / .4) * clamp((y - 760) / 80)              # keep the bottom clear for the closing caption
        y1 = y + side * 30; tg = seg_tag(s, False); ty = y1 - 76 + 2 if side < 0 else y1 - 30 + 4
        for bx0, by0, bx1, by1, bk in bigs:                                    # a small name under a large one gives way
            if x - tg.width / 2 < bx1 and x + tg.width / 2 > bx0 and min(y, ty) < by1 and max(y, ty + tg.height) > by0: sm *= 1 - bk
        if sm > .01:
            hot_ = round(clamp(hot) * 8) / 8
            col = tuple(round(lerp(c0, c1, hot_)) for c0, c1 in zip(CREAM, WHITE))
            d.line((x, y, x, y1), fill=col + (int(220 * sm),), width=2)
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(SAFFRON if hot_ > .5 else col) + (int(255 * sm),))
            tg = seg_tag(s, hot_ > .5)
            comp(img, alpha_mul(tg, sm), x - tg.width / 2, ty)


@functools.lru_cache(None)
def dist_tag(s): return text_img([(s, "serif2", 46, WHITE)])


def district_labels(img, lt, D):
    """The two districts are named while they are lit: Shivamogga (seven segments) and Udupi (Byndoor)."""
    f = map_pos(MAP_AT + lt); A_ = map_anchor(MAP_AT + lt)
    if not A_: return
    for key, s, f0, f1, dy in (("dist7", "ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆ", 250, 300, -255), ("udupi", "ಉಡುಪಿ ಜಿಲ್ಲೆ", 274, 306, 75)):
        a = clamp((f - f0) / 9) * clamp((f1 - f) / 9)
        if a <= 0: continue
        x, y = A_[key]; tg = dist_tag(s); e = eio(clamp((f - f0) / 14))
        ty = y + dy - tg.height / 2 + 24 * (1 - e) * (1 if dy < 0 else -1)
        comp(img, alpha_mul(tg, a), x - tg.width / 2, ty)
        L_ = int((tg.width - 60) * e)
        if L_ > 2: comp(img, alpha_mul(hair(tg.width - 60, 2).crop((0, 0, L_, 2)), a), x - tg.width / 2 + 30, ty + tg.height - 22)


@functools.lru_cache(None)
def map_title_img(): return text_img([("ಶಿವಮೊಗ್ಗ", "serif", 170, WHITE), ("ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ", "serif2", 84, GOLD)], gap=0)


def map_title(img, lt, D):
    """The title writes on large in the middle, then glides to the top-left corner as the camera pulls back."""
    im = map_title_img(); a = clamp((D - lt) / .5)
    m0, md = (1.8, .9) if map_tour() else (2.1, 1.1)                       # the tour needs the middle of the screen sooner
    mv = eio(clamp((lt - m0) / md)); s = lerp(1.05, 1.0, eio(lt / 1.8)) * lerp(1.0, .5, mv)
    im2 = wipe_img(im, eio(lt / 1.4))
    if abs(s - 1) > .002: im2 = im2.resize((max(1, round(im2.width * s)), max(1, round(im2.height * s))), Image.LANCZOS)
    x = lerp(W / 2 - im2.width / 2, 96, mv); y = lerp(330 - im2.height / 2, 48, mv)
    comp(img, alpha_mul(im2, a), x, y)
    if mv > .6:
        L_ = int(330 * eio((mv - .6) / .4))
        if L_ > 2: comp(img, alpha_mul(hair(330, 2).crop((0, 0, L_, 2)), a), 112, round(y + im2.height - 6))


@functools.lru_cache(None)
def count_img(k): return text_img([(str(k), "serif", 150, GOLD)])


def map_count(t0, fr=SW_FR):
    """Big gold count, 1 to 8, ticking up as each segment is lit (fr: the map frames at which they are lit)."""
    cap = text_img([("ವಿಧಾನಸಭಾ ಕ್ಷೇತ್ರಗಳು", "sansb", 42, CREAM)])
    def fn(img, lt, D):
        f = (t0 + lt - MAP_AT) * FPS + 1; k = sum(1 for q in fr if f >= q + 3)
        a = clamp(lt / .4) * clamp((D - lt) / .5)
        im = count_img(k); sc = 1.0
        if k: sc = 1 + .32 * (1 - eio(clamp((f - fr[k - 1] - 3) / FPS / .35)))
        if sc > 1.001: im = im.resize((round(im.width * sc), round(im.height * sc)), Image.BILINEAR)
        base = count_img(k)
        comp(img, alpha_mul(im, a), 92 - (im.width - base.width) / 2, 268 - (im.height - base.height) / 2)
        comp(img, alpha_mul(cap, a * clamp((lt - .3) / .5)), 92 + base.width - 40 + round(30 * (1 - eio(clamp((lt - .3) / .7)))), 362)
    return fn


class Parallax(Fill):
    """The person in front and the crowd behind as two layers (person cut out with the matte in img/mattes/).
    The person holds still while the background pulls back, dims and softens, then comes in again (a 'dolly zoom').
    The photo's content is not changed: both layers are the same photo, only scaled, dimmed and softened."""
    def __init__(self, name, t0, t1, z, out_t, in_t, k=.9, dim=.45, blur=3.0, focus=.5, xf=.6, tr=None):
        super().__init__(name, t0, t1, z, (.5, .5), (.5, .5), focus, 0, xf, 0, tr); self.roll = (0, 0)
        self.out_t, self.in_t, self.k, self.dimk, self.blurk = out_t, in_t, k, dim, blur
    def amount(self, t):
        (a0, a1), (b0, b1) = self.out_t, self.in_t
        return clamp(eio((t - a0) / (a1 - a0)) - eio((t - b0) / (b1 - b0)))
    def zs(self, t): return lerp(self.a[1][0], self.a[1][1], eio(self.u(t)))
    @functools.lru_cache(None)
    def src(self):   # the photo on the working canvas, gently sharpened after upscaling
        return cover(self.a[0], CW, CH, self.a[4]).filter(ImageFilter.UnsharpMask(2.4, 70, 2))
    @functools.lru_cache(None)
    def centre(self):   # the person's centre on the canvas
        m = np.asarray(cover("m:" + self.a[0], CW, CH, self.a[4]).getchannel(0).resize((CW // 8, CH // 8)), np.float32)
        ys, xs = np.mgrid[0:CH // 8, 0:CW // 8]; return (m * xs).sum() / m.sum() * 8, (m * ys).sum() / m.sum() * 8
    def affine(self, z, k=1.0):
        """screen -> canvas for a centred view at zoom z, scaled by k about the person's centre."""
        sc = CW / z / W; x0, y0 = (CW - CW / z) / 2, (CH - CH / z) / 2
        if k >= .9999: return (sc, 0, x0, 0, sc, y0)
        cx, cy = ((c - o) / sc for c, o in zip(self.centre(), (x0, y0)))
        return (sc / k, 0, sc * cx * (1 - 1 / k) + x0, 0, sc / k, sc * cy * (1 - 1 / k) + y0)
    def matte(self, t):
        return cover("m:" + self.a[0], CW, CH, self.a[4]).transform((W, H), Image.AFFINE, self.affine(self.zs(t)), Image.BILINEAR).getchannel(0)
    def render(self, t):
        zs, amt = self.zs(t), self.amount(t)
        bg = self.src().transform((W, H), Image.AFFINE, self.affine(zs, 1 - (1 - self.k) * amt), Image.BILINEAR)
        if amt > .01:   # rack focus and dim, stronger at the top where the words sit
            if self.blurk * amt > .3: bg = bg.filter(ImageFilter.GaussianBlur(self.blurk * amt))
            k = (self.dimk * amt * np.linspace(1.0, .55, H, dtype=np.float32))[:, None, None]
            bg = Image.fromarray((np.asarray(bg, np.float32) * (1 - k) + np.float32([8, 10, 12]) * k).astype(np.uint8))
        bg.paste(self.src().transform((W, H), Image.AFFINE, self.affine(zs), Image.BILINEAR), (0, 0), self.matte(t))
        return bg


class Raganna:
    """ನಮ್ಮ ‘ರಾಗಣ್ಣ’ in Kannada in both films. ನಮ್ಮ slides out from behind him in gold; ‘ರಾಗಣ್ಣ’ lands one akshara
    per piano note (big, blurred, then sharp), glows and a light runs through it; at the end the words stretch
    out and slide away behind him. He stays in front: the parallax shot's matte is pasted back over the words."""
    def __init__(self, shot, t0, beats, t1, x, y):
        self.sh, self.t0, self.beats, self.t1, self.x, self.y = shot, t0, beats, t1, x, y
        self.top = text_img([("ನಮ್ಮ", "knserif2", 118, GOLD)])
        self.word = text_img([("‘ರಾಗಣ್ಣ’", "knserif", 228, WHITE)])
        f_ = font("knserif", 228); cuts = [0] + [30 + round(f_.getlength(p)) for p in ("‘ರಾ", "‘ರಾಗ")] + [self.word.width]
        self.slices = [(self.word.crop((a, 0, b, self.word.height)), a) for a, b in zip(cuts, cuts[1:])]
        r, g, b, al = self.word.split(); gl = Image.merge("RGBA", (*[Image.new("L", self.word.size, v) for v in GOLD], al))
        self.glow = gl.resize((gl.width // 4, gl.height // 4)).filter(ImageFilter.GaussianBlur(7)).resize(gl.size, Image.BILINEAR)
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        subj = img.copy(); layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        eo = eio(clamp((t - (self.t1 - .65)) / .65))                        # exit: stretch out and slide behind him
        wx, wy = self.x, self.y - self.word.height // 2
        # ನಮ್ಮ: out from behind his head, to the left edge of the word
        e = clamp((t - self.t0) / .75); eb = 1 + 2.2 * (e - 1) ** 3 + 1.2 * (e - 1) ** 2
        if e > 0: comp(layer, alpha_mul(self.top, clamp(e * 3)), round(lerp(wx - 560, wx + 6, eb)), wy - self.top.height + 78)
        # ‘ರಾಗಣ್ಣ’: one akshara per beat
        for (im, ox), tb in zip(self.slices, self.beats):
            e = clamp((t - tb) / .42)
            if e <= 0: continue
            eb = 1 + 2.2 * (e - 1) ** 3 + 1.2 * (e - 1) ** 2; sc = lerp(1.9, 1.0, eb); bl = 1 + 7 * (1 - e) ** 2
            p = im
            if bl > 1.05: p = p.resize((max(1, round(p.width / bl)), max(1, round(p.height / bl))), Image.BILINEAR)
            p = p.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.BILINEAR)
            cx, cy = wx + ox + im.width / 2, wy + im.height / 2 - 26 * (1 - eb)
            comp(layer, alpha_mul(p, clamp(e * 2.5)), cx - p.width / 2, cy - p.height / 2)
        g = clamp(1 - abs(t - self.beats[-1] - .55) / .5)                     # glow once the word is complete
        if g > 0: comp(layer, alpha_mul(self.glow, .9 * g), wx, wy)
        la = np.asarray(layer, np.float32).copy()
        sw = clamp((t - self.beats[-1] - .5) / .8)                             # a warm light runs through the letters
        if 0 < sw < 1:
            c = lerp(wx - 100, wx + self.word.width + 100, eio(sw))
            k = np.exp(-((np.arange(W, dtype=np.float32) - c) / 60) ** 2)[None, :, None] * .85 * math.sin(math.pi * sw)
            la[..., :3] += (255 - la[..., :3]) * k
        if eo > 0:   # stretch out sideways, slide left behind him, fade
            L_ = Image.fromarray(np.clip(la, 0, 255).astype(np.uint8), "RGBA"); sx = 1 + .45 * eo
            L_ = L_.transform((W, H), Image.AFFINE, (1 / sx, 0, wx - wx / sx + 520 * eo / sx, 0, 1, 0), Image.BILINEAR)
            la = np.asarray(L_, np.float32).copy(); la[..., 3] *= 1 - eo
        m = self.sh.matte(t)
        sm = m.resize((W // 4, H // 4), Image.BILINEAR).transform((W // 4, H // 4), Image.AFFINE, (1, 0, -8, 0, 1, -6)).filter(ImageFilter.GaussianBlur(6))
        la[..., :3] *= 1 - .55 * np.asarray(sm.resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
        img.alpha_composite(Image.fromarray(np.clip(la, 0, 255).astype(np.uint8), "RGBA"))
        img.paste(subj, (0, 0), m)


class Burst:
    """Gold sparks bursting outwards from a point and drifting down (additive light)."""
    def __init__(self, t0, x, y, n=46, seed=7, k=.9, dur=1.9):
        rng = np.random.default_rng(seed); self.t0, self.t1, self.x, self.y, self.k, self.dur = t0, t0 + dur, x, y, k, dur
        self.p = [(rng.uniform(0, 2 * math.pi), rng.uniform(220, 820), int(rng.uniform(6, 18)), rng.uniform(.5, 1.0)) for _ in range(n)]
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        u = (t - self.t0) / self.dur
        for ang, sp, r, br in self.p:
            dd = sp * (1 - (1 - u) ** 2.4)
            add_light(a, self.x + math.cos(ang) * dd * 1.35, self.y + math.sin(ang) * dd * .75 + 140 * u * u, r, (255, 206, 120), self.k * br * (1 - u) ** 1.4)



# ------------------------------------------------------------------ B. Y. Raghavendra: the stage, his portrait, his name
import unicodedata
import beats as BT
import devfilm as DF, facts


def clusters(s):
    """Split text into aksharas in Kannada (consonant, virama and consonant ..., then vowel signs), letters otherwise."""
    out = []
    for ch in s:
        if out and (unicodedata.category(ch) in ("Mn", "Mc") or ch in "\u200c\u200d" or out[-1][-1] == "\u0ccd"): out[-1] += ch
        else: out.append(ch)
    return out


def flare(img, x, y, k, length=760, tint=(255, 214, 150)):
    """Anamorphic lens flare: a bright core with a long horizontal streak (added as light onto an RGBA image)."""
    if k <= .01: return
    y0, y1 = max(0, int(y - 70)), min(H, int(y + 70))
    if y1 <= y0: return
    xs = np.arange(W, dtype=np.float32)[None, :] - x; ys = np.arange(y0, y1, dtype=np.float32)[:, None] - y
    streak = np.exp(-(ys / 2.6) ** 2) * np.exp(-np.abs(xs) / length) + .35 * np.exp(-(ys / 16) ** 2) * np.exp(-np.abs(xs) / (length * .45))
    core = np.exp(-(xs ** 2 + (ys * 1.6) ** 2) / (2 * 38 ** 2)) * 1.4
    add = (streak + core)[..., None] * np.array(tint, np.float32) * k
    a = np.asarray(img, np.float32)[y0:y1].copy(); a[..., :3] = 255 - (255 - a[..., :3]) * np.clip(1 - add / 255, 0, 1)
    a[..., 3] = np.maximum(a[..., 3], np.clip((streak + core) * 255 * k, 0, 255))
    img.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"), (0, y0))


@functools.lru_cache(None)
def _ray_geom(cx, cy):
    sw, sh_ = W // 4, H // 4; y, x = np.mgrid[0:sh_, 0:sw].astype(np.float32); dx, dy = x * 4 + 2 - cx, y * 4 + 2 - cy
    r = np.sqrt(dx * dx + dy * dy); return np.arctan2(dy, dx), np.exp(-r / 620) * (1 - np.exp(-r / 140))


def rays(cx, cy, t):
    """Soft light rays fanning out from behind the head, turning slowly (full-size array, 0-1)."""
    th, fall = _ray_geom(round(cx), round(cy))
    p = (.5 + .5 * np.cos(11 * th + t * .32)) ** 6 + .6 * (.5 + .5 * np.cos(17 * th - t * .21 + 1.3)) ** 8
    up = np.clip(-np.sin(th) * 1.4 + .25, 0, 1)                      # mostly upwards and to the sides
    return np.asarray(Image.fromarray((p * fall * up).astype(np.float32), "F").resize((W, H), Image.BILINEAR), np.float32)


PROFILE_BOX = (1080, 96, 1800, 984)            # the framed portrait on the right of the stage


@functools.lru_cache(None)
def profile_stage():
    """The stage for his introduction (float RGB): the constituency map he has just been seen on (its last frame),
    out of focus and dimmed, darker on the left where his name is, with a soft saffron light behind the portrait."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    p = V + "render/map/%04d.png" % MAPN
    a = np.zeros((H, W, 3), np.float32)
    if os.path.exists(p):
        m = Image.open(p).convert("RGB").resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
        a = np.asarray(m.resize((W, H), Image.BICUBIC), np.float32) * .26
    left = (np.clip(1 - x / (W * .66), 0, 1) ** 1.1 * .82)[..., None]          # darker behind the text
    a = a * (1 - left) + np.array((8, 8, 10), np.float32) * left
    a = a * (1 - .35 * (y / H) ** 2)[..., None]                                 # and towards the floor
    a = a + np.exp(-(((x - 1440) / 720) ** 2 + ((y - 470) / 600) ** 2))[..., None] * np.array((52, 28, 10), np.float32)
    return a


@functools.lru_cache(None)
def frame_shadow(box):
    """The soft shadow a framed print casts on the stage, down and to the right (0-1)."""
    x0, y0, x1, y1 = box; m = Image.new("L", (W // 4, H // 4), 0)
    ImageDraw.Draw(m).rectangle(((x0 + 18) // 4, (y0 + 30) // 4, (x1 + 18) // 4, (y1 + 30) // 4), fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255


@functools.lru_cache(None)
def frame_glow(box):
    """A faint gold glow round a frame (RGBA, full frame)."""
    x0, y0, x1, y1 = box; lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rectangle((x0, y0, x1 - 1, y1 - 1), outline=GOLD + (255,), width=4)
    return alpha_mul(lay.filter(ImageFilter.GaussianBlur(7)), .8)


def sheen(im, u, k=.16, width=120):
    """A soft band of light that passes once, diagonally, across an image as u goes from 0 to 1."""
    if not 0 < u < 1: return im
    a = np.asarray(im, np.float32).copy(); h, w = a.shape[:2]
    xx = np.arange(w, dtype=np.float32)[None, :] + np.arange(h, dtype=np.float32)[:, None] * .45
    c = lerp(-2 * width, w + h * .45 + 2 * width, eio(u))
    a[..., :3] += (255 - a[..., :3]) * (np.exp(-((xx - c) / width) ** 2) * k * math.sin(math.pi * u))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), im.mode)


class ProfileCard(Shot):
    """B. Y. Raghavendra's official introduction, the picture side: a dark stage with a soft saffron light, and his
    portrait as a framed print on the right. On the hit a thin gold border draws round the frame and the photo fades
    up inside it as a light passes over it; later the print turns over in 3D to him speaking in the Lok Sabha. Inside the
    frame a photo only moves slowly (a gentle push towards the face). Photos are only scaled and cropped."""
    def __init__(self, t0, t1, t_open, pics, t_flip, flip_d=.7, box=PROFILE_BOX, xf=.6, tr="flash"):
        super().__init__(t0, t1, xf, tr); self.roll = (0, 0)
        self.t_open, self.pics, self.t_flip, self.flip_d, self.box = t_open, pics, t_flip, flip_d, box

    def inner(self, i, t):
        """Photo i cropped to the frame, pushing in slowly towards the face (always below its own resolution)."""
        n, focus = self.pics[i]; x0, y0, x1, y1 = self.box; w, h = x1 - x0, y1 - y0
        src = cover(n, round(w * 1.08), round(h * 1.08), focus)
        a, b = (self.t_open, self.t_flip + self.flip_d) if i == 0 else (self.t_flip, self.t1)
        z = 1 + .045 * clamp((t - a) / max(.1, b - a))
        vw, vh = src.width / z, src.height / z; vx, vy = .5 * (src.width - vw), .3 * (src.height - vh)
        return src.transform((w, h), Image.AFFINE, (vw / w, 0, vx, 0, vh / h, vy), Image.BICUBIC)

    def print_(self, i, t):
        """The framed print: the photo with a thin gold border (RGBA)."""
        im = self.inner(i, t).convert("RGBA")
        ImageDraw.Draw(im).rectangle((0, 0, im.width - 1, im.height - 1), outline=GOLD + (255,), width=3)
        return im

    def border(self, out, e):
        """The gold border drawing round the frame, from the bottom centre both ways up to the top centre."""
        x0, y0, x1, y1 = self.box; x0, y0, x1, y1 = x0 + 1, y0 + 1, x1 - 2, y1 - 2
        cx = (x0 + x1) / 2; w, h = x1 - x0, y1 - y0; d_ = e * (w + h)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
        for sg, xe in ((-1, x0), (1, x1)):
            pts = [(cx, y1), (cx + sg * min(d_, w / 2), y1)]
            if d_ > w / 2: pts.append((xe, y1 - min(d_ - w / 2, h)))
            if d_ > w / 2 + h: pts.append((xe - sg * min(d_ - w / 2 - h, w / 2), y0))
            dr.line(pts, fill=GOLD + (255,), width=3, joint="curve")
            if e < 1: px, py = pts[-1]; dr.ellipse((px - 5, py - 5, px + 5, py + 5), fill=(255, 242, 214, 255))
        gl = lay.filter(ImageFilter.GaussianBlur(7)); out.alpha_composite(gl); out.alpha_composite(lay)

    def render(self, t):
        x0, y0, x1, y1 = self.box; w, h = x1 - x0, y1 - y0
        e = eio(clamp((t - self.t_open) / .9)); r = eio(clamp((t - self.t_open - .15) / 1.1))
        flip = self.t_flip <= t < self.t_flip + self.flip_d
        k = r * ((.4 + .6 * abs(math.cos(math.pi * eio((t - self.t_flip) / self.flip_d)))) if flip else 1)
        bg = profile_stage() * (1 - .6 * frame_shadow(self.box) * k)
        out = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
        if flip:        # the print turns over about its vertical axis to the second photo
            a = eio((t - self.t_flip) / self.flip_d); ang = math.pi * a; i = 0 if ang < math.pi / 2 else 1
            c = tilt(self.print_(i, t), ang if i == 0 else ang - math.pi, 0.0, 2600)
            comp(out, c, (x0 + x1) / 2 - c.width / 2, (y0 + y1) / 2 - c.height / 2)
            return out.convert("RGB")
        i = 1 if t >= self.t_flip + self.flip_d else 0
        ts = self.t_open + .35 if i == 0 else self.t_flip + self.flip_d + .1
        if i == 0 and r < 1:       # the photo fades up inside the frame while the border draws round it
            comp(out, alpha_mul(sheen(self.inner(0, t).convert("RGBA"), (t - ts) / 1.3), r), x0, y0)
        else:
            out.alpha_composite(frame_glow(self.box))
            comp(out, sheen(self.print_(i, t), (t - ts) / 1.3), x0, y0)
        if i == 0 and r < 1: self.border(out, e)
        return out.convert("RGB")


FIG_BB = (417, 460, 1086, 1996)                 # his figure in the waving portrait (img/mattes/n-wave.png)
FIG_HEAD_X, FIG_FEET_X = 785, 855              # the centre of his head and of his feet, in that photo's pixels
FIG_PAD = 160


@functools.lru_cache(None)
def fig_cut():
    """The waving portrait, cut out from its studio backdrop (RGBA, cropped to the figure). Only cut out and scaled."""
    return Image.open(V + "img/mattes/n-wave.png").convert("RGBA").crop(FIG_BB)


@functools.lru_cache(None)
def fig_halo4():
    """A soft glow round his silhouette at a quarter of the photo's size, with FIG_PAD of room round it (L)."""
    c = fig_cut(); A = Image.new("L", (c.width + 2 * FIG_PAD, c.height + 2 * FIG_PAD), 0); A.paste(c.getchannel("A"), (FIG_PAD, FIG_PAD))
    return A.resize((A.width // 4, A.height // 4), Image.BILINEAR).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12))


@functools.lru_cache(None)
def stage_beam():
    """A soft cone of stage light falling from above onto where he stands (0-1, full frame)."""
    y, x = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
    ax, ay = 1480.0, -420.0; dy = y - ay; half = 70 + dy * .25                  # the cone widens as it falls
    k = np.exp(-((x - ax - (y + 420) * -.04) / half) ** 2 * 1.6) * np.clip(1 - (y / H) * .35, 0, 1)
    k *= np.clip((y + 60) / 260, 0, 1) * .85 + .15
    return np.asarray(Image.fromarray(k.astype(np.float32), "F").resize((W, H), Image.BILINEAR), np.float32)


@functools.lru_cache(None)
def floor_pool():
    """The pool of light on the floor at his feet (0-1, full frame)."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.exp(-(((x - 1496) / 330) ** 2 + ((y - 1056) / 46) ** 2)).astype(np.float32)


class StageFigure(Shot):
    """B. Y. Raghavendra's introduction, the picture side: on the warm stage a light comes on from above and he is
    revealed standing in it, waving, from his feet up behind a line of gold light; a glow rises round him, sparks lift
    past him and a soft light passes over him on the groove. On the fourth bar the camera moves in from the full
    figure to three-quarters as his details come in. His photo is only cut out, scaled and moved (never altered)."""
    def __init__(self, t0, t1, t_open, t_sheen, t_move, move_d=1.3, xf=.8, tr="glow"):
        super().__init__(t0, t1, xf, tr); self.roll = (0, 0)
        self.t_open, self.t_sheen, self.t_move, self.move_d = t_open, t_sheen, t_move, move_d
        rng = np.random.default_rng(41)
        self.sparks = [(rng.uniform(1180, 1780), rng.uniform(0, H), rng.uniform(2, 6), rng.uniform(30, 90), rng.uniform(0, 6.28)) for _ in range(46)]
        self.motes = [(rng.uniform(1260, 1720), rng.uniform(0, H), rng.uniform(2, 4), rng.uniform(6, 18), rng.uniform(0, 6.28)) for _ in range(36)]
        self.front = [(rng.uniform(0, W), rng.uniform(80, H - 80), rng.uniform(60, 120), rng.uniform(14, 30), rng.uniform(0, 6.28)) for _ in range(6)]

    def frame(self, t):
        """His scale and where his head is (centre x, top of the hair y) at time t."""
        m = eio((t - self.t_move) / self.move_d)
        s = lerp(.655 + .02 * clamp((t - self.t_open) / max(.1, self.t_move - self.t_open)), .975 + .02 * clamp((t - self.t_move - self.move_d) / 6), m)
        return s, lerp(1452, 1478, m), lerp(46, 64, m), m

    def render(self, t):
        a = profile_stage().copy()
        o = clamp((t - self.t_open) / .45); bloom = math.exp(-((t - self.t_open - .35) / .3) ** 2)
        s, hx, hy, m = self.frame(t); c = fig_cut()
        fx, fy = hx - (FIG_HEAD_X - FIG_BB[0]) * s, hy                         # the cut-out's top-left on the frame
        if o > 0:
            a += stage_beam()[..., None] * np.array((255, 232, 196), np.float32) * (.20 * o + .16 * bloom)
            a += floor_pool()[..., None] * np.array((255, 190, 120), np.float32) * (.30 * o * (1 - m))
            for x, y, r, sp, ph in self.motes:                                   # dust turning in the light
                yy = (y + sp * t) % H; xx = x + 18 * math.sin(t * .5 + ph)
                add_light(a, xx, yy, int(r * 2), (255, 236, 200), .5 * o * (.5 + .5 * math.sin(t * 2.1 + ph)))
        rv = clamp((t - self.t_open - .05) / 1.0)                                # the reveal, from his feet up
        fw, fh = round(c.width * s), round(c.height * s); sy = lerp(fh + 30, -60, eio(rv))
        if rv > 0:
            hl = fig_halo4(); hw, hh = round(hl.width * 4 * s), round(hl.height * 4 * s)
            H_ = Image.new("L", (W, H), 0); H_.paste(hl.resize((hw, hh), Image.BILINEAR), (round(fx - FIG_PAD * s), round(fy - FIG_PAD * s)))
            breathe = .9 + .1 * math.sin((t - self.t_open) * 1.6)
            hal = np.asarray(H_, np.float32) / 255
            if rv < 1: hal = hal * np.clip((np.arange(H, dtype=np.float32)[:, None] - (fy + sy)) / 46 + .5, 0, 1)   # only behind what is revealed
            a += hal[..., None] * np.array((255, 170, 70), np.float32) * (.38 * breathe + .22 * bloom)
            if m < 1:                                                              # his contact shadow on the floor
                sh = np.exp(-(((np.arange(W, dtype=np.float32)[None, :] - (fx + (FIG_FEET_X - FIG_BB[0]) * s)) / 150) ** 2
                              + ((np.arange(H, dtype=np.float32)[:, None] - (fy + (FIG_BB[3] - FIG_BB[1] - 8) * s)) / 12) ** 2))
                a *= (1 - .5 * sh * (1 - m) * eio(rv))[..., None]
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        if rv > 0:
            P = c.resize((fw, fh), Image.LANCZOS, reducing_gap=2.0)
            u = clamp((t - self.t_sheen) / 1.3)
            if 0 < u < 1: P = sheen(P, u, k=.18, width=140)
            if rv < 1:                                                             # visible below the line of light
                g = np.clip((np.arange(fh, dtype=np.float32) - sy) / 46 + .5, 0, 1)
                gm = Image.fromarray((g[:, None] * 255).astype(np.uint8).repeat(fw, 1), "L")
                P.putalpha(ImageChops.multiply(P.getchannel("A"), gm))
            comp(out, P, fx, fy)
            top = np.asarray(out.convert("RGB"), np.float32)
            if rv < 1:                                                             # the line of gold light
                sy_f = fy + sy; yy = np.arange(H, dtype=np.float32)[:, None]
                band = np.exp(-((yy - sy_f) / 5) ** 2) + .35 * np.exp(-((yy - sy_f) / 26) ** 2)
                hl_ = np.asarray(H_, np.float32) / 255
                top += (band * np.clip(hl_ * 1.6, 0, 1))[..., None] * np.array((255, 214, 120), np.float32) * 1.1 * math.sin(math.pi * min(1, rv * 1.15))
            fl = math.exp(-((t - self.t_open - 1.05) / .2) ** 2)                 # a flare as the light reaches his head
            if fl > .01:
                y0_, y1_ = max(0, int(fy - 80)), min(H, int(fy + 80)); yy = np.arange(y0_, y1_, dtype=np.float32)[:, None]; xx = np.arange(W, dtype=np.float32)[None, :]
                st_ = np.exp(-((xx - hx) / 460) ** 2 - ((yy - fy - 6) / 6) ** 2) + .8 * np.exp(-(((xx - hx) / 70) ** 2 + ((yy - fy - 6) / 70) ** 2))
                top[y0_:y1_] += st_[..., None] * np.array((255, 228, 176), np.float32) * fl
            for x, y, r, sp, ph in self.sparks:                                  # sparks lifting past him
                yy = (y - sp * (t - self.t_open)) % (H + 80) - 40; xx = x + 26 * math.sin(t * .7 + ph)
                add_light(top, xx, yy, int(r * 3), (255, 170, 70), (.7 * eio(rv) + .8 * bloom) * (.45 + .55 * math.sin(t * 3 + ph) ** 2))
            for x, y, r, sp, ph in self.front:                                   # soft out-of-focus lights in front
                xx = (x + sp * t) % (W + 300) - 150; yy = y + 40 * math.sin(t * .3 + ph)
                add_light(top, xx, yy, int(r), (255, 200, 150), .10 * eio(rv))
            return Image.fromarray(np.clip(top, 0, 255).astype(np.uint8))
        return out.convert("RGB")


# ------------------------------------------------------------ his figure forms from gold particles (the reveal chosen for the introduction)
import cv2
A4W, A4H = 167, 384                                        # a quarter of the cut-out's size


@functools.lru_cache(None)
def alpha4():
    return np.asarray(fig_cut().getchannel("A").resize((A4W, A4H), Image.BILINEAR), np.float32) / 255


@functools.lru_cache(None)
def pt_targets(n=2800, seed=7):
    """Where each particle lands on his figure (fractions of the cut-out), when, and where it comes from."""
    a = alpha4(); ys, xs = np.nonzero(a > .7); rng = np.random.default_rng(seed)
    idx = rng.choice(len(xs), n, replace=len(xs) < n)
    u = (xs[idx] + rng.random(n)) / A4W; v = (ys[idx] + rng.random(n)) / A4H
    land = .30 + 1.05 * (.6 * (1 - v) + .4 * rng.random(n))            # mostly from his feet up
    dur = rng.uniform(.5, .9, n); th = rng.uniform(0, 2 * np.pi, n); R = rng.uniform(620, 1200, n)
    spin = np.where(rng.random(n) < .8, 1.0, -1.0) * rng.uniform(.9, 1.9, n)
    return u, v, land, dur, th, R, spin, rng.uniform(.6, 1.4, n)


class ParticleFigure(StageFigure):
    """StageFigure, but his figure forms where about 2,800 gold particles land: they stream in from all round,
    swirl, and each leaves a small spark where it settles; then the photo is whole. The photo is only cut out,
    scaled and moved; the light is added round it as it forms."""
    def reveal(self, t, fw, fh, fx, fy):
        to = self.t_open
        u, v, land, dur, th, R, spin, sz = pt_targets(); tl = to + land
        w = np.clip((t - tl) / .22, 0, 1)
        if t > to + 1.9: return None, 1.0
        M = np.zeros((A4H, A4W), np.float32)
        np.add.at(M, (np.minimum(A4H - 1, (v * A4H).astype(int)), np.minimum(A4W - 1, (u * A4W).astype(int))), w)
        M = np.clip(cv2.GaussianBlur(M, (0, 0), 2.4) * 2.4, 0, 1)
        M = np.maximum(M, eio((t - to - 1.35) / .45)) * alpha4()
        return cv2.resize(M, (fw, fh), interpolation=cv2.INTER_LINEAR), float(clamp(w.mean() * 1.15))

    def effects(self, top, t, fx, fy, fw, fh, s, hx, m):
        to = self.t_open
        u, v, land, dur, th, R, spin, sz = pt_targets(); tl = to + land; t0 = tl - dur
        buf = np.zeros((H // 2, W // 2), np.float32)
        tx, ty = fx + u * fw, fy + v * fh
        for k_, wk in ((0, 1.0), (.025, .55), (.05, .32), (.08, .18)):       # each particle and its short trail
            uu = np.clip((t - k_ - t0) / dur, 0, 1); act = (uu > 0) & (uu < 1)
            if not act.any(): continue
            e = np.where(uu < .5, 4 * uu ** 3, 1 - (-2 * uu + 2) ** 3 / 2)
            ph = spin * 1.7 * (1 - e); dx, dy = np.cos(th) * R, np.sin(th) * R * .75
            rx, ry = dx * np.cos(ph) - dy * np.sin(ph), dx * np.sin(ph) + dy * np.cos(ph)
            px = (tx + rx * (1 - e)) / 2; py = (ty + ry * (1 - e)) / 2
            ok = act & (px >= 0) & (px < W // 2 - 1) & (py >= 0) & (py < H // 2 - 1)
            np.add.at(buf, (py[ok].astype(int), px[ok].astype(int)), wk * sz[ok] * (.5 + .5 * e[ok]))
        sp = np.exp(-np.clip(t - tl, 0, None) / .16) * (t > tl)                # a spark where each one lands
        if (sp > .02).any():
            ok = sp > .02; px, py = (tx[ok] / 2).astype(int), (ty[ok] / 2).astype(int)
            okk = (px >= 0) & (px < W // 2) & (py >= 0) & (py < H // 2)
            np.add.at(buf, (py[okk], px[okk]), .9 * sp[ok][okk])
        core = cv2.GaussianBlur(buf, (0, 0), .9); glow = cv2.GaussianBlur(buf, (0, 0), 6)
        L_ = cv2.resize(core * 1.5 + glow * 4.2, (W, H), interpolation=cv2.INTER_LINEAR)
        top += np.clip(L_, 0, 1.5)[..., None] * np.array((255, 190, 100), np.float32)

    def render(self, t):
        a = profile_stage().copy(); to = self.t_open
        o = clamp((t - to) / .45); bloom = math.exp(-((t - to - .35) / .3) ** 2)
        s, hx, hy, m = self.frame(t); c = fig_cut()
        fx, fy = hx - (FIG_HEAD_X - FIG_BB[0]) * s, hy; fw, fh = round(c.width * s), round(c.height * s)
        if o > 0:
            a += stage_beam()[..., None] * np.array((255, 232, 196), np.float32) * (.20 * o + .16 * bloom)
            a += floor_pool()[..., None] * np.array((255, 190, 120), np.float32) * (.30 * o * (1 - m))
            for x, y, r, sp, ph in self.motes:
                yy = (y + sp * t) % H; xx = x + 18 * math.sin(t * .5 + ph)
                add_light(a, xx, yy, int(r * 2), (255, 236, 200), .5 * o * (.5 + .5 * math.sin(t * 2.1 + ph)))
        mask, kr = self.reveal(t, fw, fh, fx, fy) if t >= to else (None, 0.0)
        if kr > 0:
            hl = fig_halo4(); hw, hh = round(hl.width * 4 * s), round(hl.height * 4 * s)
            H_ = Image.new("L", (W, H), 0); H_.paste(hl.resize((hw, hh), Image.BILINEAR), (round(fx - FIG_PAD * s), round(fy - FIG_PAD * s)))
            breathe = .9 + .1 * math.sin((t - to) * 1.6)
            a += (np.asarray(H_, np.float32) / 255)[..., None] * np.array((255, 170, 70), np.float32) * (.38 * breathe + .22 * bloom) * kr
            if m < 1:
                sh = np.exp(-(((np.arange(W, dtype=np.float32)[None, :] - (fx + (FIG_FEET_X - FIG_BB[0]) * s)) / 150) ** 2
                              + ((np.arange(H, dtype=np.float32)[:, None] - (fy + (FIG_BB[3] - FIG_BB[1] - 8) * s)) / 12) ** 2))
                a *= (1 - .5 * sh * (1 - m) * kr)[..., None]
        out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        if kr > 0:
            P = c.resize((fw, fh), Image.LANCZOS, reducing_gap=2.0)
            u = clamp((t - self.t_sheen) / 1.3)
            if 0 < u < 1: P = sheen(P, u, k=.18, width=140)
            if mask is not None:
                P.putalpha(ImageChops.multiply(P.getchannel("A"), Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), "L")))
            comp(out, P, fx, fy)
        top = np.asarray(out.convert("RGB"), np.float32)
        if t >= to: self.effects(top, t, fx, fy, fw, fh, s, hx, m)
        if t >= to:
            for x, y, r, sp, ph in self.sparks:
                yy = (y - sp * (t - to)) % (H + 80) - 40; xx = x + 26 * math.sin(t * .7 + ph)
                add_light(top, xx, yy, int(r * 3), (255, 170, 70), (.7 * kr + .8 * bloom) * (.45 + .55 * math.sin(t * 3 + ph) ** 2))
            for x, y, r, sp, ph in self.front:
                xx = (x + sp * t) % (W + 300) - 150; yy = y + 40 * math.sin(t * .3 + ph)
                add_light(top, xx, yy, int(r), (255, 200, 150), .10 * kr)
        return Image.fromarray(np.clip(top, 0, 255).astype(np.uint8))


@functools.lru_cache(None)
def rule_img(w, th=4):
    """A saffron rule turning to gold at its end, with a soft glow (RGBA, 12 px margin)."""
    u = np.linspace(0, 1, w, dtype=np.float32)[:, None]
    a = np.zeros((th + 24, w + 24, 4), np.uint8)
    a[12:12 + th, 12:12 + w, :3] = (np.array(SAFFRON, np.float32) * (1 - u) + np.array(GOLD, np.float32) * u)[None].astype(np.uint8)
    a[12:12 + th, 12:12 + w, 3] = 255
    im = Image.fromarray(a, "RGBA"); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(alpha_mul(im.filter(ImageFilter.GaussianBlur(5)), .9)); out.alpha_composite(im)
    return out


class NameCard:
    """His name, set like a title card on the left of the stage. ಬಿ. ವೈ. rises word by word; each akshara of
    ರಾಘವೇಂದ್ರ (each letter in the English film) rises into place from behind a line, one on each tom; on the groove
    a saffron rule draws under the name and a soft light passes once through the letters. Nothing pops or flares."""
    def __init__(self, t_small, t_big, step, t_rule, t1, x, y, width=900):
        self.t_small, self.t_big, self.step, self.t_rule, self.t1, self.x, self.y = t_small, t_big, step, t_rule, t1, x, y
        d0 = ImageDraw.Draw(Image.new("L", (1, 1))); size = 200 if LANG == "kn" else 150
        while True:
            self.big = text_img([("ರಾಘವೇಂದ್ರ", "serif", size, WHITE)])
            if self.big.width - 60 <= width or size <= 80: break
            size -= 4
        s_ = K("ರಾಘವೇಂದ್ರ"); f_ = font("serif", size); cl = clusters(s_); bb = d0.textbbox((0, 0), s_, font=f_)
        self.cuts = [0] + [30 - bb[0] + round(f_.getlength("".join(cl[:i]))) for i in range(1, len(cl))] + [self.big.width]
        zs = 84 if LANG == "kn" else 68; f2 = font("serif2", zs); sm = K("ಬಿ. ವೈ."); bs = d0.textbbox((0, 0), sm, font=f2)
        self.small = text_img([("ಬಿ. ವೈ.", "serif2", zs, GOLD)]); words = sm.split(" ")
        self.scuts = [0] + [30 + round(f2.getlength(" ".join(words[:i]) + " ")) for i in range(1, len(words))] + [self.small.width]
        self.gap = bs[3] + 22 - bb[1]                               # the big name starts just under ಬಿ. ವೈ.
        self.rule_y = y - 30 + self.gap + 30 + bb[3] + 30            # where the rule sits, in the frame
        self.rule_w = min(self.big.width - 60, 640)

    @staticmethod
    def rise(dst, sl, x, y, e, depth=.8):
        """A piece of the name rising into place from behind the line at its own lower edge."""
        if e <= 0: return
        eo = 1 - (1 - clamp(e)) ** 3; off = round(sl.height * depth * (1 - eo)); vis = sl.height - off
        if vis > 0: comp(dst, alpha_mul(sl.crop((0, 0, sl.width, vis)), clamp(e * 1.7)), x, y + off)

    def draw(self, img, t):
        if not (self.t_small <= t < self.t1): return
        bw, bh = self.big.size; lay = Image.new("RGBA", (max(bw, self.small.width), self.gap + bh), (0, 0, 0, 0))
        for j, (a, b) in enumerate(zip(self.scuts, self.scuts[1:])):
            self.rise(lay, self.small.crop((a, 0, b, self.small.height)), a, 0, (t - self.t_small - j * .16) / .6)
        for j, (a, b) in enumerate(zip(self.cuts, self.cuts[1:])):
            if b > a: self.rise(lay, self.big.crop((a, 0, b, bh)), a, self.gap, (t - self.t_big - j * self.step) / .5)
        u = clamp((t - self.t_rule - .1) / 1.0)
        if 0 < u < 1:                # a soft light passes once through the letters
            a_ = np.asarray(lay, np.float32).copy()
            xx = np.arange(lay.width, dtype=np.float32)[None, :] + np.arange(lay.height, dtype=np.float32)[:, None] * .3
            c = lerp(-200, lay.width + 260, eio(u)); k = np.exp(-((xx - c) / 90) ** 2)[..., None] * math.sin(math.pi * u) * .5
            a_[..., :3] += (np.array((255, 234, 196), np.float32) - a_[..., :3]) * k
            lay = Image.fromarray(np.clip(a_, 0, 255).astype(np.uint8), "RGBA")
        fade = clamp((self.t1 - t) / .5)
        comp(img, alpha_mul(lay, fade), self.x - 30, self.y - 30)
        e = eio(clamp((t - self.t_rule) / .8))           # the saffron rule draws under the name
        if e > 0:
            L_ = max(1, round(self.rule_w * e)); ri = rule_img(self.rule_w)
            comp(img, alpha_mul(ri.crop((0, 0, L_ + 24, ri.height)), fade), self.x - 12, self.rule_y - 12)
            if e < 1:
                tip = Image.new("RGBA", (40, 40), (0, 0, 0, 0)); ImageDraw.Draw(tip).ellipse((14, 14, 26, 26), fill=(255, 244, 220, 255))
                comp(img, alpha_mul(tip.filter(ImageFilter.GaussianBlur(4)), fade * (1 - e) ** .5), self.x + L_ - 20, self.rule_y + 2 - 20)


class Kinetic:
    """A title that builds akshara by akshara (letter by letter in English): each one rises softly into place as it
    fades in; then a soft light passes once through the line."""
    def __init__(self, text, fk, size, color, t0, t1, x, y, anchor="cc", build=.9, shine=True):
        self.img = text_img([(text, fk, size, color)]); self.t0, self.t1, self.shine = t0, t1, shine
        s_ = text if fk.startswith("kn") else K(text); f_ = font(fk, size); cl = clusters(s_)
        b0 = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), s_, font=f_)[0]
        self.cuts = [0] + [30 - b0 + round(f_.getlength("".join(cl[:i]))) for i in range(1, len(cl))] + [self.img.width]
        self.step = min(.12, build / max(1, len(cl))); w, h = self.img.size
        if w > W - 60:
            k = (W - 60) / w; self.img = self.img.resize((int(w * k), int(h * k)), Image.LANCZOS)
            self.cuts = [round(c * k) for c in self.cuts]; w, h = self.img.size
        self.x = x - 30 if anchor[1] == "l" else x - w // 2 if anchor[1] == "c" else x - w + 30
        self.y = y - 30 if anchor[0] == "t" else y - h // 2 if anchor[0] == "c" else y - h + 30
        self.ts = t0 + len(cl) * self.step + .25
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        w, h = self.img.size; lay = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); fade = clamp((self.t1 - t) / .5)
        for j, (a, b) in enumerate(zip(self.cuts, self.cuts[1:])):
            e = clamp((t - self.t0 - j * self.step) / .5)
            if e <= 0 or b <= a: continue
            sl = self.img.crop((a, 0, b, h)); eo = 1 - (1 - e) ** 3
            if e < .6: sl = sl.filter(ImageFilter.GaussianBlur(2.5 * (1 - e / .6)))
            comp(lay, alpha_mul(sl, clamp(e * 1.8)), 40 + a, 40 + round(30 * (1 - eo)))
        u = clamp((t - self.ts) / .9)
        if self.shine and 0 < u < 1:
            a_ = np.asarray(lay, np.float32).copy(); xx = np.arange(lay.width, dtype=np.float32)[None, :] + np.arange(lay.height, dtype=np.float32)[:, None] * .3
            c = lerp(-120, lay.width + 200, eio(u)); k = np.exp(-((xx - c) / 70) ** 2)[..., None] * math.sin(math.pi * u) * .5
            a_[..., :3] += (np.array((255, 236, 200), np.float32) - a_[..., :3]) * k; lay = Image.fromarray(np.clip(a_, 0, 255).astype(np.uint8), "RGBA")
        comp(img, alpha_mul(lay, fade), self.x - 40, self.y - 40)


class RaysL:
    """Soft light rays from a point, as light (behind the overlays drawn on top)."""
    def __init__(self, t0, t1, cx, cy, k=.32): self.t0, self.t1, self.cx, self.cy, self.k = t0, t1, cx, cy, k
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        f = clamp((t - self.t0) / .6) * clamp((self.t1 - t) / .6)
        a += rays(self.cx, self.cy, t)[..., None] * np.array((255, 196, 120), np.float32) * self.k * f


def settle(shots):
    """Keep each shot on screen until the transition into the next one has finished."""
    sh = sorted(shots, key=lambda s: s.t0)
    for p, q in zip(sh, sh[1:]):
        if q.t0 <= p.t1 + .5 and q.xf > 0: p.t1 = max(p.t1, q.t0 + q.xf + 1 / FPS)


# ------------------------------------------------------------------ the film
shots, overlays, lights = [], [], []
S, O, L = shots.append, overlays.append, lights.append

# 0:00-0:18  3D opening (Blender): ಶಿವಮೊಗ್ಗ with Jog Falls inside, fly-through into the falls
S(Opening(0, 18.3, xf=0))
L(Aura(.6, 7.9)); L(Dust(0, 12.5, n=60, k=.7))
if LANG == "en": O(Text([("S H I V A M O G G A", "sansb", 46, GOLD)], 2.6, 9.6, W // 2, 900, "center", "rise", "tc"))
O(Grad("bottom", 12.6, 18.2))
O(Text([("ಶರಾವತಿ 253 ಮೀಟರ್ ಧುಮುಕುವ", "sans", 46, CREAM), ("ಜೋಗ", "serif", 150, WHITE)], 12.8, 18.0, W // 2, 1010, "center", "wipe", "bc", 0))
O(gold_line(W // 2 - 160, 1030, 320, 13.4, 18.0))

# 0:18-0:27  Malenadu: nature montage
S(Fill("dam", 17.6, 21.4, (1.06, 1.18), (.3, .5), (.6, .45), xf=.8))
gaur = Fill("gaur", BT.bar("nature", 2) - .425, 24.4, (1.0, 1.14), (.6, .5), (.4, .45)); S(gaur)
S(Collage("u-coast", 24.0, 27.6, [Item("u-coast", 24.0, 1300, 540, 800, 900, -2, (-30, -10))]))
L(Leak(17.6, 27.5, .2)); L(Dust(17.6, 45.2, n=34, seed=9, k=.4))
O(Grad("left", 18.2, 27.4))
O(Text([("ಮಲೆನಾಡಿನ", "serif2", 64, GOLD), ("ಹೆಬ್ಬಾಗಿಲು", "serif", 128, WHITE)], 18.6, 27.3, 120, 360, anim="wipe", gap=0))
O(gold_line(124, 700, 380, 19.6, 27.3))
O(Text([("ಹಸಿರು, ನದಿ, ಕಡಲು —", "sans", 42, CREAM), ("ಪ್ರಕೃತಿಯ ತವರು", "sans", 42, CREAM)], 20.2, 27.3, 120, 730))
O(Depth(gaur, "ಮಲೆನಾಡು", "serif", 250, CREAM, 21.9, 24.3, 1330, 360, alpha=.85, maxw=1150))

# 0:27-0:37  Kuvempu: layered collage that builds in depth; his portrait is drawn in pencil on the sheet as it comes in
S(Collage("u-kuppalli", 27.2, 37.4, [
    Item("sketch:u-kuvempu", 27.2, 560, 450, 500, 700, 2, (20, -10), (1.0, 1.06), (-120, 0)),   # drawn in pencil (sketch.py)
    Item("u-kavishaila", 30.6, 1200, 410, 480, 560, -3, (-25, 10), (1.0, 1.05), (120, 0)),
    Item("u-kuppalli", 32.8, 1560, 500, 430, 540, 4, (-40, -10), (1.0, 1.05), (0, 120))], xf=.8, bgdim=.62))
L(Sweep(27.3, 1.1))
O(Grad("bottom", 27.6, 37.2))
O(Kinetic("ರಾಷ್ಟ್ರಕವಿ ಕುವೆಂಪು", "serif", 92, WHITE, BT.beat("nature", 21.5), 37.2, W // 2, 975, "bc"))
O(Text([("ಕುಪ್ಪಳ್ಳಿ  ·  ಕವಿಶೈಲ", "sansb", 44, GOLD)], 31.2, 37.2, W // 2, 1050, "center", "rise", "bc"))
O(Text([("ಚಿತ್ರ: ಗೌತಮ್ ಅಪ್ಪಿ", "sans", 20, CREAM)], 33.6, 37.2, 1880, 40, "right", "rise", "tr"))

# 0:37-0:45  Sir M. Visvesvaraya and the Bhadravati steel works
S(Collage("u-visvesvaraya", BT.beat("nature", 42) - .425, 41.6, [Item("u-visvesvaraya", BT.beat("nature", 42) - .425, 620, 540, 640, 880, -2, (10, -15), (1.0, 1.05), (-100, 0))], bgdim=.6))
visl = Fill("visl", BT.beat("nature", 52) - .425, MAP_AT + .9, (1.0, 1.12), (.5, .5), (.5, .32)); S(visl)
L(Sweep(BT.beat("nature", 52), 1.0)); L(Leak(37, 45.2, .18, .7))
O(Grad("right", 37.4, 41.4))
O(Text([("ಸರ್ ಎಂ.", "serif2", 60, GOLD), ("ವಿಶ್ವೇಶ್ವರಯ್ಯ", "serif", 104, WHITE)], 37.6, 41.4, 1060, 380, anim="wipe", gap=0))
O(Grad("bottom", 41.4, 45.3))
O(Text([("ಭದ್ರಾವತಿ ಉಕ್ಕಿನ ಕಾರ್ಖಾನೆ  ·  1923", "sansb", 50, GOLD), ("ನಾಡು ಕಟ್ಟಿದ ಮಹನೀಯರ ನೆಲ", "serif", 84, WHITE)], 41.95, 45.3, W // 2, 1020, "center", "rise", "bc"))

# 0:45.5-1:18 (film time): the 3D map and the introduction are built below as intro_parts
sw_map = Sweep(MAP_AT, 1.0); L(sw_map)

# 1:58-2:11 (film time; main timeline 1:05-1:15.1)  The journey of "Raganna": his namaste portrait (the green screen keyed out
# into img/mattes/by-namaste.png, its edges despilled; nothing in the photo itself is changed) on a studio backdrop with saffron.
# Parliament's round colonnade rises and turns faintly behind, silk flows along the floor. He stands on the left (the photo is
# moved, never flipped) and the timeline runs down the right to the lotus and the 2024 votes. NM_THEME picks the backdrop:
# A warm ivory, B deep saffron, C charcoal.
SKY = (125, 175, 240); NAVY = (7, 18, 48); ROYAL = (20, 58, 130); ORANGE = (247, 137, 30); SILK = (246, 248, 252)
DEEP = (206, 82, 10); INK = (46, 36, 30)
NM_THEMES = {
    "A": dict(light=True, bg=((242, 233, 218), (253, 249, 242)), glow=((255, 226, 184), .55), floor=((233, 216, 192), .55),
              stripe=((214, 140, 60), .09), col=((200, 124, 50), .3), bokeh=([(247, 160, 60), GOLD, (232, 120, 30)], .16),
              silk=[(ORANGE, .92), (GOLD, .78), (DEEP, .82)], halo=("shadow", (96, 64, 40), .34, (-24, 8)),
              years=((247, 152, 40), DEEP), label=INK, track=((214, 140, 60), 80), line=(232, 120, 30), comet=(255, 160, 60),
              node=(WHITE, (232, 120, 30), WHITE), ripple=(232, 120, 30), bracket=(214, 120, 40), cap=INK, streak=ORANGE, spark=ORANGE),
    "B": dict(light=False, bg=((96, 28, 6), (206, 92, 14)), glow=((255, 196, 110), .5), floor=((34, 8, 2), .45),
              stripe=((255, 200, 140), .06), col=((255, 214, 160), .16), bokeh=([(255, 220, 160), WHITE, (255, 180, 90)], .12),
              silk=[(WHITE, .72), (GOLD, .9), ((140, 32, 6), .85)], halo=("glow", (255, 236, 205), .7, (0, 0)),
              years=((255, 248, 226), (255, 204, 112)), label=WHITE, track=((255, 220, 170), 70), line=(255, 226, 180),
              comet=(255, 240, 210), node=((96, 28, 6), GOLD, (150, 40, 8)), ripple=(255, 236, 200), bracket=(255, 220, 170),
              streak=(255, 230, 170), spark=GOLD,
              cap=WHITE),
    "C": dict(light=False, bg=((14, 13, 16), (40, 34, 30)), glow=((255, 150, 60), .26), floor=((0, 0, 0), .45),
              stripe=((247, 137, 30), .05), col=((247, 160, 70), .16), bokeh=([(247, 150, 50), GOLD, WHITE], .12),
              silk=[(ORANGE, .92), (SILK, .55), (GOLD, .8)], halo=("glow", (255, 226, 190), .55, (0, 0)),
              years=((255, 222, 140), ORANGE), label=WHITE, track=((247, 150, 60), 70), line=(247, 150, 60),
              comet=(255, 220, 170), node=((14, 13, 16), ORANGE, WHITE), ripple=(255, 200, 140), bracket=(247, 150, 60),
              streak=ORANGE, spark=GOLD,
              cap=WHITE),
}
NP = NM_THEMES[os.environ.get("NM_THEME", "A")]
NM_BG = os.environ.get("NM_BG", "map")             # the backdrop's motif: map, jaali or light (pillars: the first version)
NM_S, NM_X = .81, 40                              # his scale (the photo's foot is the frame's foot); the left edge of his figure
NM_BB = (828, 85, 1805, 1332)                     # his figure in the photo (2000 x 1333)
NM_IN = 65.0                                      # the cut into the scene (on the hit); the cut out is on beat 22
NM_CUT = BT.beat("journey", 22) - SH


def blend(a, m, col):
    """a (float RGB) towards col by the weight m (H x W): light on a dark backdrop, a tint on a light one."""
    a *= 1 - m[..., None]; a += m[..., None] * np.array(col, np.float32)


@functools.lru_cache(None)
def nm_figure():
    """His cut-out, scaled, and what sits behind it: a soft rim glow on a dark backdrop, a soft shadow on a light one
    (both outside his outline, never on his face)."""
    im = Image.open(V + "img/mattes/by-namaste.png").convert("RGBA")
    im = im.resize((round(im.width * NM_S), round(im.height * NM_S)), Image.LANCZOS)
    a = im.getchannel("A"); sw, sh_ = a.width // 4, a.height // 4
    g1 = np.asarray(a.filter(ImageFilter.GaussianBlur(16)), np.float32)
    g2 = np.asarray(a.resize((sw, sh_), Image.BILINEAR).filter(ImageFilter.GaussianBlur(16)).resize(a.size, Image.BILINEAR), np.float32)
    kind, col, k, off = NP["halo"]
    g = g1 * .5 + g2 * .55 if kind == "glow" else g1 * .35 + g2 * .65
    halo = Image.new("RGBA", im.size, col + (0,)); halo.putalpha(Image.fromarray(np.clip(g * k, 0, 255).astype(np.uint8)))
    return im, halo, off, (NM_X - NM_BB[0] * NM_S, H - im.height + 2)


@functools.lru_cache(None)
def nm_base():
    """The backdrop: a gradient across the frame (lightest behind him, on the left), a soft light behind his shoulders,
    the floor and fine pinstripes."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = (1 - x / W)[..., None]
    (c0, c1), (gc, gk), (fc, fk), (sc, sk) = NP["bg"], NP["glow"], NP["floor"], NP["stripe"]
    a = np.array(c0, np.float32) * (1 - u) + np.array(c1, np.float32) * u
    blend(a, np.exp(-(((x - (NM_X + 414)) / 640) ** 2 + ((y - 380) / 540) ** 2)) * gk, gc)
    blend(a, fk * np.clip((y / H - .62) / .38, 0, 1) ** 1.4, fc)
    if NM_BG == "pillars": blend(a, (((x + y) % 18) < 1.2).astype(np.float32) * np.clip(1 - x / 1150, 0, 1) * np.clip(1 - y / 820, 0, 1) * sk, sc)
    return a


@functools.lru_cache(None)
def disc(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32); d = np.sqrt(x * x + y * y)
    return np.clip(r - d, 0, 1.5) / 1.5 * (.5 + .5 * (d / r) ** 3)        # a lens bokeh: a flat disc with a brighter rim


_rng = np.random.default_rng(73)
NM_BOKEH = [(_rng.uniform(0, W), _rng.uniform(0, H * .85), int(_rng.uniform(7, 34)), int(_rng.integers(5)),
             _rng.uniform(5, 16), _rng.uniform(0, 6.28)) for _ in range(30)]


def nm_bokeh(a, t, k):
    cols, kk = NP["bokeh"]
    for x, y, r, ci, sp, ph in NM_BOKEH:
        cx = (x + sp * t * .6) % (W + 80) - 40; cy = y - 6 * math.sin(t * .5 + ph); b = disc(r)
        x0, y0 = int(cx - r), int(cy - r); xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + b.shape[1]), min(H, y0 + b.shape[0])
        if xs >= xe or ys >= ye: continue
        blend(a[ys:ye, xs:xe], b[ys - y0:ye - y0, xs - x0:xe - x0] * kk * k * (.6 + .4 * math.sin(t * 1.1 + ph)), cols[min(ci, 4) % len(cols)])


def nm_colonnade(a, t, k, rise):
    """Parliament House's round colonnade as faint line art: the columns rise from the plinth, then turn slowly round the drum."""
    if k <= 0: return
    m = Image.new("L", (W // 2, H // 2), 0); d = ImageDraw.Draw(m)
    cx, base, R, re, h = 300, 470, 250, 22, 82 * rise        # half resolution
    for i in range(64):
        th = 2 * math.pi * i / 64 + .045 * t; c = math.cos(th)
        if c < .04: continue
        x = cx + R * math.sin(th); yb = base + re * c; w_ = max(1.0, 3.6 * c)
        d.rectangle((x - w_ / 2, yb - h, x + w_ / 2, yb), fill=int(255 * (.3 + .7 * c)))
    arc = [(cx + R * math.sin(q), base + re * math.cos(q)) for q in np.linspace(-math.pi / 2, math.pi / 2, 120)]
    d.line([(x, y + 4) for x, y in arc], fill=230, width=3); d.line([(x, y + 11) for x, y in arc], fill=150, width=2)   # the plinth
    if rise > .02:
        d.line([(x, y - h - 3) for x, y in arc], fill=255, width=4); d.line([(x, y - h - 11) for x, y in arc], fill=170, width=2)
        dw, dh = 80 * rise, 52 * rise
        d.chord((cx - dw, base - h - 16 - dh, cx + dw, base - h - 16 + dh), 180, 360, fill=40, outline=210, width=2)   # the dome
    blend(a, np.asarray(m.resize((W, H), Image.BILINEAR), np.float32) / 255 * NP["col"][1] * k, NP["col"][0])


def nm_silk(a, t, k):
    """Three silk ribbons flowing along the floor; the light catches each fold."""
    y0 = 920; y = np.arange(y0, H, dtype=np.float32)[:, None]; x = np.arange(W, dtype=np.float32)[None, :]
    sub = a[y0:]
    for (yc0, amp, lam, sp, ph, th), (col, op) in zip(((1004, 30, 900, .16, 0.0, 44), (1032, 26, 760, .21, 1.9, 26), (1062, 34, 980, .13, 3.3, 50)), NP["silk"]):
        w_ = 2 * math.pi / lam; ph_ = x * w_ - t * sp * 2 * math.pi + ph
        yc = yc0 + amp * np.sin(ph_); th_ = th * (.45 + .55 * np.abs(np.sin(x * w_ * .55 + ph * 1.3 - t * .7)))
        m = np.clip((y - (yc - th_ / 2)) / 1.6 + .5, 0, 1) * np.clip(((yc + th_ / 2) - y) / 1.6 + .5, 0, 1) * op * k
        sh = (.58 + .42 * np.cos(ph_ + 1.2)) if not NP["light"] else (.8 + .2 * np.cos(ph_ + 1.2))
        sub[:] = sub * (1 - m[..., None]) + (m * sh)[..., None] * np.array(col, np.float32)


@functools.lru_cache(None)
def nm_map():
    """The constituency's eight assembly segments (and its rail line) from the website's own map, as map3d.py reads them,
    with the website's tilt undone, fitted into the space behind the timeline."""
    html = open(V + "../index.html", encoding="utf-8").read(); i = html.index('<svg class="lsm__svg"'); svg = html[i: html.index("</svg>", i)]
    NUM = r"(-?[\d.]+)[ ,](-?[\d.]+)"
    pl = lambda d: [(float(a), float(b) / .64) for a, b in re.findall(NUM, d)]
    segs = [pl(d) for n, d in re.findall(r'data-seg="(\w+)"[^>]*>\s*<g class="lsm__walls">.*?</g>\s*<path class="lsm__top" d="([^"]+)"', svg, re.S)]
    rail = [pl(d) for d in re.findall(r'class="lsm__rail" d="([^"]+)"', svg)]
    pts = [p for s in segs for p in s]; x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    bx0, by0, bx1, by1 = 860, 60, 1880, 1040; sc = min((bx1 - bx0) / (x1 - x0), (by1 - by0) / (y1 - y0))   # behind the timeline, on the right
    ox = bx0 + ((bx1 - bx0) - (x1 - x0) * sc) / 2 - x0 * sc; oy = by0 + ((by1 - by0) - (y1 - y0) * sc) / 2 - y0 * sc
    f = lambda s: [(ox + x * sc, oy + y * sc) for x, y in s]
    segs = sorted(segs, key=lambda s: -sum(p[0] for p in s) / len(s))          # drawn on from the right, towards him
    return [f(s) for s in segs], [f(s) for s in rail]


def part(line, e):
    """The first fraction e of a polyline (for lines that draw themselves on)."""
    if e >= 1: return line
    L = [math.dist(a, b) for a, b in zip(line, line[1:])]; want = sum(L) * e; out = [line[0]]
    for (a, b), l in zip(zip(line, line[1:]), L):
        if want <= l: out.append((lerp(a[0], b[0], want / max(l, 1e-6)), lerp(a[1], b[1], want / max(l, 1e-6)))); break
        out.append(b); want -= l
    return out


def nm_bg_map(a, t, lt):
    """The constituency drawn in fine saffron lines: each segment's outline draws itself on, a soft tint fills it in turn,
    and a glint of light passes over the map now and then."""
    segs, rail = nm_map(); m = Image.new("L", (W, H), 0); f = Image.new("L", (W, H), 0); d, df = ImageDraw.Draw(m), ImageDraw.Draw(f)
    for k, s in enumerate(segs):
        e = eio((lt - .15 - .14 * k) / 1.3)
        if e <= 0: continue
        d.line(part(s + [s[0]], e), fill=255, width=3, joint="curve")
        q = clamp((lt - 1.6 - .25 * k) / .8)
        if q > 0: df.polygon(s, fill=int(255 * q))
    er = eio((lt - 1.2) / 1.5)
    for r in rail:
        if er > 0:
            for i, (p0, p1) in enumerate(zip(part(r, er), part(r, er)[1:])):
                if i % 2 == 0: d.line((p0, p1), fill=150, width=2)
    x = np.arange(W, dtype=np.float32)[None, :]; y = np.arange(H, dtype=np.float32)[:, None]
    fade = np.clip(1.25 - (W - x) / 1150, 0, .85)                                             # it fades out towards him (and stays soft behind the labels)
    glint = np.exp(-(((W - x) + .5 * y - lerp(-600, 2300, ((lt - 2.0) / 3.2) % 1.0)) / 110) ** 2)  # a soft light passing over it, towards him
    mm = np.asarray(m, np.float32) / 255; ff = np.asarray(f, np.float32) / 255
    blend(a, (mm * (.34 + .5 * glint) + ff * .07) * fade, (214, 120, 40))


@functools.lru_cache(None)
def jaali_mask():
    """A traditional jaali: interlocking circles on a square grid, the pattern of a carved stone screen."""
    s = 84; r = s / math.sqrt(2); m = Image.new("L", (1300, H + 2 * s), 0); d = ImageDraw.Draw(m)
    for gy in range(-1, (H + 2 * s) // s + 2):
        for gx in range(-1, 1300 // s + 2):
            cx, cy = gx * s, gy * s; d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=2)
            d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline=255, width=2)
    return np.asarray(m, np.float32) / 255


def nm_bg_jaali(a, t, lt):
    """The jaali behind the timeline, fading out towards him, drifting slowly, with a glint of light passing across it."""
    jm = jaali_mask(); oy = int(84 - (t * 6) % 84); sub = jm[oy:oy + H, :1300]
    x = np.arange(1300, dtype=np.float32)[None, :]; y = np.arange(H, dtype=np.float32)[:, None]
    fade = np.clip(1.15 - x / 1150, 0, 1) * clamp((lt - .1) / 1.0)
    glint = np.exp(-((x + .5 * y - lerp(-600, 2000, ((lt - 1.2) / 3.6) % 1.0)) / 120) ** 2)
    blend(a[:, :1300], sub * fade * (.17 + .45 * glint), (206, 112, 36))


def nm_bg_light(a, t, lt):
    """Soft beams of warm light drifting across the backdrop, and fine gold threads flowing along the floor, a bead of
    light running along each."""
    x = np.arange(W, dtype=np.float32)[None, :]; y = np.arange(H, dtype=np.float32)[:, None]; k = clamp(lt / .8)
    for c0, w_, sp, col, kk in ((200, 150, 40, (255, 196, 120), .16), (900, 230, -28, (255, 214, 160), .14), (1500, 120, 34, (250, 170, 80), .12)):
        c = c0 + sp * t % 2600 - 300
        blend(a, np.exp(-((x * .94 + y * .34 - c) / w_) ** 2) * kk * k, col)
    y0 = 860; sub = a[y0:]; yy = np.arange(y0, H, dtype=np.float32)[:, None]
    for yc0, amp, lam, sp, ph in ((940, 46, 1500, .05, 0.0), (972, 38, 1250, .07, 1.7), (1004, 52, 1800, .04, 3.1), (1036, 34, 1100, .06, 4.4)):
        ph_ = x * 2 * math.pi / lam - t * sp * 2 * math.pi + ph; yc = yc0 + amp * np.sin(ph_)
        bead = np.exp(-((x - (((t * 260 + ph * 400) % 2400) - 240)) / 90) ** 2)
        m = np.clip(1.2 - np.abs(yy - yc), 0, 1) * (.45 + .55 * bead) * k
        blend(sub, m, (214, 140, 40))


NM_GLIT = [(_rng.uniform(0, 1150), _rng.uniform(40, H - 40), _rng.uniform(5, 13), _rng.uniform(4, 14), _rng.uniform(0, 6.28)) for _ in range(34)]
@functools.lru_cache(None)
def glint_star(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32); s = r / 2.6
    return np.clip(np.exp(-(y / .9) ** 2) * np.exp(-np.abs(x) / s) + np.exp(-(x / .9) ** 2) * np.exp(-np.abs(y) / s)
                   + np.exp(-(x * x + y * y) / (2 * (r * .16) ** 2)), 0, 1)


def nm_glitter(a, t, k):
    """Gold sparkles twinkling as they drift slowly up behind the timeline."""
    for x, y, r, sp, ph in NM_GLIT:
        tw = math.sin(t * 2.3 + ph) * .5 + .5
        if tw < .15: continue
        rr = max(2, int(r * (.5 + .5 * tw))); g = glint_star(rr); cx, cy = W - .913 * x, (y - sp * t) % (H - 60) + 30   # behind the timeline (x 870-1920), clear of him
        x0, y0 = int(cx - rr), int(cy - rr); xs, ys = max(0, x0), max(0, y0); xe, ye = min(W, x0 + g.shape[1]), min(H, y0 + g.shape[0])
        if xs < xe and ys < ye: blend(a[ys:ye, xs:xe], g[ys - y0:ye - y0, xs - x0:xe - x0] * k * tw * .85, (226, 150, 40))


class Journey(Shot):
    """The backdrop, its light and silk, and him: he rises gently into place as the orange line wipes across."""
    bright = NP["light"]                               # a light backdrop is not vignetted
    def render(self, t):
        a = nm_base().copy(); lt = t - self.t0
        if NM_BG == "pillars":
            nm_colonnade(a, t, clamp((lt - .15) / .8), eio((lt - .2) / 1.4))
            nm_bokeh(a, t, clamp(lt / .8)); nm_silk(a, t, clamp((lt - .1) / .7))
        else:
            {"map": nm_bg_map, "jaali": nm_bg_jaali, "light": nm_bg_light}[NM_BG](a, t, lt); nm_glitter(a, t, clamp((lt - .2) / .8))
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        fig, halo, (ox, oy), (fx, fy) = nm_figure(); dx, dy, al = self.place(t)
        comp(img, alpha_mul(halo, al * (.88 + .12 * math.sin(lt * 1.4))), fx + dx + ox, fy + dy + oy)
        comp(img, alpha_mul(fig, al), fx + dx, fy + dy)
        return img.convert("RGB")

    def place(self, t):
        """His offset and opacity: he rises gently into place, nearly whole by the time the orange line (wiping in from
        the left) uncovers him, and drifts slowly towards the timeline."""
        lt = t - self.t0; e = eio((lt - .05) / 1.2)
        return 14 * self.u(t), 70 * (1 - e), clamp((lt + .1) / .4)


NM_SHOT = Journey(NM_IN, 75.4, xf=0); S(NM_SHOT)


@functools.lru_cache(None)
def nm_outline():
    """His outline, a little wider and soft at the edge (1 = him)."""
    a = nm_figure()[0].getchannel("A").filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(3))
    return np.asarray(a, np.float32) / 255


def nm_behind(t):
    """While he stands in the journey scene (up to the cut on beat 22), the film's drifting dust passes behind him."""
    if not NM_IN <= t < NM_CUT: return None
    (fx, fy), (dx, dy, al) = nm_figure()[3], NM_SHOT.place(t); o = nm_outline()
    x, y = round(fx + dx), round(fy + dy); m = np.zeros((H, W), np.float32)
    xs, ys, xe, ye = max(0, x), max(0, y), min(W, x + o.shape[1]), min(H, y + o.shape[0])
    if xs < xe and ys < ye: m[ys:ye, xs:xe] = o[ys - y:ye - y, xs - x:xe - x] * al
    return m
TL = [(2009, "ಮೊದಲ ಬಾರಿಗೆ ಲೋಕಸಭೆಗೆ"), (2014, "ಶಿಕಾರಿಪುರ ಶಾಸಕ"), (2018, ""), (2019, ""), (2024, "ನಾಲ್ಕನೇ ಬಾರಿ ಸಂಸದ")]
TL_BACK = "ಮತ್ತೆ ಲೋಕಸಭೆಗೆ"          # 2018 and 2019 together (the website: "2018–19 Back in the Lok Sabha")
TLX, TLY = 1040, (140, 252, 364, 476, 588)          # the timeline on the right, clear of his figure (x 37-849 as he drifts)
TLT = [BT.beat("journey", n) - SH for n in (2, 4, 6, 8, 10)]     # each year lands on a beat
TL_LOTUS = (TLX, 772); TLT_LOTUS = BT.beat("journey", 13) - SH
NM_SLIDE = 36                                        # the labels glide in this far from the right as they write on


def flat_text(s, key, size, col):
    """Text without the soft shadow (for a light backdrop), laid out like text_img; straight alpha, so no dark fringe."""
    s = s if key.startswith("kn") else K(s); f = font(key, size)
    b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), s, font=f)
    m = Image.new("L", (b[2] - b[0] + 60, round(size * 1.45) + 60), 0); ImageDraw.Draw(m).text((30 - b[0], 30), s, font=f, fill=255)
    im = Image.new("RGBA", m.size, tuple(col) + (0,)); im.putalpha(m); return im


def nm_text(s, key, size, col):
    return flat_text(s, key, size, col) if NP["light"] else text_img([(s, key, size, col)])


def grad_text_(s, key, size):
    """Text filled with the theme's vertical gradient for the years and the votes."""
    top, bot = NP["years"]; im = nm_text(s, key, size, WHITE); a = np.asarray(im, np.float32).copy()
    gy = np.clip((np.arange(im.height, dtype=np.float32) - 30 - size * .15) / (size * 1.05), 0, 1)[:, None, None]
    a[..., :3] = a[..., :3] / 255 * (np.array(top, np.float32) * (1 - gy) + np.array(bot, np.float32) * gy)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def shine(im, u):
    """A glint of light passing over the letters (only where they are bright, so a shadow stays dark)."""
    if not 0 < u < 1: return im
    a = np.asarray(im, np.float32).copy(); h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    b = np.exp(-((x + .45 * y - lerp(-.3 * w, 1.4 * w, u)) / (w * .07)) ** 2) * math.sin(math.pi * u) * (a[..., :3].mean(-1) / 255) * (a[..., 3] / 255)
    a[..., :3] += (255 - a[..., :3]) * b[..., None] * .9
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


@functools.lru_cache(None)
def glow_dot(r, col):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32); d2 = (x * x + y * y) / (r * .38) ** 2
    out = np.zeros((2 * r + 1, 2 * r + 1, 4), np.uint8); out[..., :3] = col; out[..., 3] = np.clip(np.exp(-d2 / 2) * 255, 0, 255)
    return Image.fromarray(out, "RGBA")


@functools.lru_cache(None)
def odo_strip(size):
    """The digits 0-9 three times over (and 0 again), stacked in one column in the colours of the years, for numbers that roll
    like an odometer; with a running sum down the column, so a fast roll can be blurred along its motion."""
    cells = [grad_text_(str(k), "serif", size) for k in range(10)]; bbs = [c.getchannel("A").getbbox() for c in cells]
    top, bot = min(b[1] for b in bbs) - 2, max(b[3] for b in bbs) + 2
    cw = max(b[2] - b[0] for b in bbs) + 4; gh = bot - top; pitch = round(gh * 1.2)
    strip = Image.new("RGBA", (cw, pitch * 30 + gh), (0, 0, 0, 0))
    for k in range(31):
        c, b = cells[k % 10], bbs[k % 10]; g = c.crop((b[0], top, b[2], bot)); strip.alpha_composite(g, ((cw - g.width) // 2, k * pitch))
    a = np.asarray(strip, np.float64); pm = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3:]])
    cs = np.concatenate([np.zeros((1, cw, 4)), np.cumsum(pm, 0)], 0)
    return strip, cw, gh, pitch, top, cs


@functools.lru_cache(None)
def odo_comma(size):
    c = grad_text_(",", "serif", size); b = c.getchannel("A").getbbox(); top = odo_strip(size)[4]
    return c.crop((b[0] - 2, top, b[2] + 6, b[3] + 2))


def odo_digit(size, v, blur=0.0):
    """One digit window at roll position v (in digits); a fast roll is blurred along its motion (blur: half-length in digits)."""
    strip, cw, gh, pitch, _, cs = odo_strip(size)
    p = round(((v % 10) + 10) * pitch); hl = int(round(min(1.2, blur) * pitch))
    if hl < 1: return strip.crop((0, p, cw, p + gh))
    r = np.arange(gh) + p; m = (cs[r + hl + 1] - cs[r - hl]) / (2 * hl + 1)
    al = m[..., 3]; rgb = m[..., :3] * 255 / np.maximum(al, 1e-3)[..., None]
    return Image.fromarray(np.dstack([rgb, al]).clip(0, 255).astype(np.uint8), "RGBA")


def odo_roll(text, size, t, t0, d0=.42, dd=.09, spin0=1, lag=0.0):
    """A number rolling into place: each digit spins from 0 and lands in turn, left to right (commas stand still)."""
    strip, cw, gh, pitch, _, _ = odo_strip(size); cm = odo_comma(size)
    out = Image.new("RGBA", (sum(cm.width if ch == "," else cw for ch in text), max(gh, cm.height)), (0, 0, 0, 0)); x = j = 0
    for ch in text:
        if ch == ",": out.alpha_composite(cm, (x, 0)); x += cm.width; continue
        dur = d0 + dd * j; u = clamp((t - t0 - lag * j) / dur); tot = int(ch) + 10 * (spin0 + j)
        v = tot * (1 - (1 - u) ** 3); spd = tot * 3 * (1 - u) ** 2 / dur / (FPS * SLOW)          # digits per frame
        out.alpha_composite(odo_digit(size, v, spd * .5), (x, 0)); x += cw; j += 1
    return out


@functools.lru_cache(None)
def streak_bar(h, col):
    x = np.arange(-24, 25, dtype=np.float32); yy = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    a = np.zeros((h, 49, 4), np.uint8); a[..., :3] = col; a[..., 3] = np.clip(np.exp(-(x / 6) ** 2)[None, :] * (1 - yy ** 4) * 255, 0, 255)
    return Image.fromarray(a, "RGBA")


def streak_on(dst, im, x, y, e, slide=0):
    """Write-on behind a saffron streak of light: the letters appear left to right as the streak passes (slide: and
    glide that many px in from the right as they do)."""
    if e <= 0: return
    if e >= 1: dst.alpha_composite(im, (int(x), int(y))); return
    x += slide * (1 - eio(e)); w = im.width; edge = -.08 * w + 1.12 * w * eio(e)
    arr = np.array(im); arr[..., 3] = (arr[..., 3] * np.clip((edge - np.arange(w, dtype=np.float32)) / 22 + .5, 0, 1)[None, :]).astype(np.uint8)
    dst.alpha_composite(Image.fromarray(arr), (int(x), int(y)))
    comp(dst, alpha_mul(streak_bar(im.height - 34, NP["streak"]), math.sin(math.pi * e)), x + edge - 24, y + 17)


def nm_line(dst, x, y0, y1):
    """The timeline's orange line, drawn down to y1 (5 px, fading in at its top)."""
    h = int(y1 - y0)
    if h < 3: return
    m = np.clip(3.0 - np.abs(np.arange(20, dtype=np.float32)[None, :] - 10), 0, 1) * np.clip(np.arange(h, dtype=np.float32)[:, None] / 40, 0, 1)
    a = np.zeros((h, 20, 4), np.uint8); a[..., :3] = ORANGE; a[..., 3] = (m * 255).astype(np.uint8)
    comp(dst, Image.fromarray(a, "RGBA"), x - 10, y0)


NM_SPARK = [(2 * math.pi * j / 12 + .35 * math.sin(j * 7.1), 90 + 70 * ((j * 37) % 11) / 10) for j in range(12)]
def sparkle(dst, x, y, tau):
    """A burst of saffron sparks from a marker as its year lands."""
    if not 0 <= tau < .8: return
    g = alpha_mul(glow_dot(9, NP["spark"]), 1 - tau / .8)
    for th, sp in NM_SPARK: comp(dst, g, x + math.cos(th) * sp * tau - 9, y + math.sin(th) * sp * tau + 110 * tau * tau - 9)


def diamond(d, x, y, r, fill, line, inner):
    d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=fill + (255,), outline=line + (255,), width=3)
    q = r * .36; d.polygon([(x, y - q), (x + q, y), (x, y + q), (x - q, y)], fill=inner + (255,))


@functools.lru_cache(None)
def hairline(w, col):
    a = np.zeros((2, w, 4), np.uint8); a[..., :3] = col; a[..., 3] = (170 * np.clip(1 - np.linspace(0, 1, w) ** 1.4, 0, 1))[None, :]
    return Image.fromarray(a, "RGBA")


_, ODO_CW, ODO_GH, _, _, _ = odo_strip(74)
tl_labels = [nm_text(s, "sans", 38, NP["label"]) if s else None for y, s in TL]
tl_back = nm_text(TL_BACK, "sans", 38, NP["label"])
TL_YX = TLX + 40                                         # the years
TL_LX = TL_YX + 4 * ODO_CW + 34                          # the label column
TL_END = max(TL_LX + (l.width - 60 if l else 0) for l in tl_labels + [tl_back])


def tl_head(t):
    """Where the line has drawn down to: down to each year on its beat, then on to the lotus."""
    if t < TLT[0]: return lerp(TLY[0] - 70, TLY[0], eio((t - (TLT[0] - .55)) / .55))
    for i in range(4):
        if t < TLT[i + 1]: return lerp(TLY[i], TLY[i + 1], eio((t - TLT[i + 1] + .45) / .45))
    return lerp(TLY[4], TL_LOTUS[1] - 70, eio((t - TLT_LOTUS + .6) / .55))


def journey_tl(img, lt, D):
    t = NM_IN + .3 + lt; d = ImageDraw.Draw(img); top, hy = TLY[0] - 70, tl_head(t)
    nm_line(img, TLX, top, hy)
    if hy > top + 4: comp(img, glow_dot(30, NP["comet"]), TLX - 30, hy - 30)                       # its glowing tip
    nf, nr, nd = NP["node"]
    for i, ((yr, lb), ys) in enumerate(zip(TL, TLY)):
        ti = TLT[i]
        if t < ti - .05: continue
        e = clamp((t - ti) / .35); sparkle(img, TLX, ys, t - ti)
        el = clamp((t - ti - .2) / .7)                                                                # a hairline draws under the row
        if el > 0 and i != 2:                                                                         # (2018 shares its row group with 2019)
            hl = hairline(TL_END - TLX + 10, NP["line"]); comp(img, hl.crop((0, 0, max(1, int(hl.width * eio(el))), 2)), TLX + 18, ys + 42)
        diamond(d, TLX, ys, 13 * (1 + .7 * math.sin(math.pi * min(1, e * 1.2)) * (1 - e)), nr, WHITE, nd)
        yi = odo_roll(str(yr), 74, t, ti - .05)
        if t > ti + .6: yi = shine(yi, (t - ti - .6) / .7)
        img.alpha_composite(alpha_mul(yi, clamp((t - ti + .05) / .18)), (int(TL_YX), int(ys - ODO_GH / 2 - 2)))
        if lb: streak_on(img, tl_labels[i], TL_LX - 30, ys - tl_labels[i].height / 2 + 2, (t - ti - .32) / .55, NM_SLIDE)
    eb = clamp((t - TLT[3] - .15) / .45)                                                             # 2018 and 2019: back in the Lok Sabha
    if eb > 0:
        xb = TL_LX - 8; y0, y1 = TLY[2], TLY[3]; ym = (y0 + y1) / 2; k = int(230 * eb); bc = NP["bracket"]
        d.line((xb - 14, y0, xb, y0, xb, lerp(y0, ym, eb)), fill=bc + (k,), width=3)
        d.line((xb - 14, y1, xb, y1, xb, lerp(y1, ym, eb)), fill=bc + (k,), width=3)
        d.line((xb, ym, xb + 12 * eb, ym), fill=bc + (k,), width=3)
        streak_on(img, tl_back, xb + 26 - 30, ym - tl_back.height / 2 + 2, (t - TLT[3] - .35) / .55, NM_SLIDE)


O(Fn(journey_tl, NM_IN + .3, NM_CUT))


def nm_counter(v1, t0, t1, x, y, caption):
    """The 2024 votes: each digit spins and lands in turn like an odometer, then a glint passes over the number."""
    cap = nm_text(caption, "sansb", 44, NP["cap"]); s = inr(v1); land = .9 + .35 * 5
    def fn(img, lt, D):
        t = t0 + lt; im = odo_roll(s, 128, t, t0, d0=.9, dd=.25, spin0=2, lag=.1)
        if lt > land: im = shine(im, (lt - land - .1) / .8)
        img.alpha_composite(alpha_mul(im, clamp(lt / .25)), (x, y + round(24 * (1 - eio(clamp(lt / .5))))))
        streak_on(img, cap, x - 30, y + 118, (lt - .7) / .6, NM_SLIDE)
    return Fn(fn, t0, t1)


O(nm_counter(778721, TLT_LOTUS, NM_CUT, TL_LX - 34, 720, "ಮತಗಳು · 2024"))
O(Lotus3D(TLT_LOTUS + .1, NM_CUT, TL_LOTUS[0], TL_LOTUS[1], 170, out=0))   # held to the cut: the orange line wipes it away


JB = lambda n: BT.beat("journey", n) - SH - .425      # main-timeline start of a shot whose cut lands on beat n
S(Fill("covid1", NM_CUT, 78.7, (1.0, 1.1), (.5, .5), (.5, .45), focus=.35, xf=0, tr="dissolve"))   # on beat 22, behind the orange line wipe (LINE_WIPES)
S(Fill("covid2", JB(30), 81.9, (1.04, 1.14), (.4, .5), (.6, .5)))
S(Fill("covid3", JB(36), 85.4, (1.0, 1.12), (.6, .5), (.4, .5)))
O(Grad("bottom", 75.4, 85.2))
O(Kinetic("ಸಂಕಷ್ಟದಲ್ಲಿ ಜನರ ಜೊತೆ", "serif", 84, WHITE, 75.6, 85.2, 120, 930, "bl"))
O(Text([("1.74 ಲಕ್ಷ ಆಯುಷ್ಮಾನ್ ಕಾರ್ಡ್ ಉಚಿತ ವಿತರಣೆ", "sansb", 44, GOLD)], 77.4, 85.2, 120, 1010, anchor="bl"))

S(Fill("greet1", JB(44), 91.2, (1.0, 1.1), (.5, .5), (.5, .4), focus=.4))
# ನಮ್ಮ ‘ರಾಗಣ್ಣ’: a flash on the music hit, then the crowd pulls back and dims while he stays still, and comes in again
L(Leak(85, 90.6, .26, .4)); L(Dust(85, 95.3, n=40, seed=5, k=.5))

# ನಮ್ಮ ರಾಘಣ್ಣ (devfilm.Raaganna): Kannada in both films, with "Namma Raaganna" under it
S(DF.Raaganna(BT.beat("raganna", 0) - SH, BT.SECTIONS["devintro"][0] - SH + .5, xf=.6, tr="flash"))

# 2:40-2:59 (film time; main timeline 1:35-1:50)  the development intro: the constituency map, the title, the medallions
DB = lambda n: BT.bar("devintro", n) - SH
S(DF.MapCool(DB(0) - .425, DB(3) + .5, xf=.85, tr="wipe"))
S(DF.DevTitle(DB(3) - .425, DB(5) + .5, xf=.85, tr="dissolve"))
S(DF.Medallions(DB(5) - .425, DB(8) + .5, xf=.85, tr="dissolve"))
L(Sweep(DB(0), 1.0))

# 2:08-5:08 (film time; main timeline 1:35-4:35)  Eight development chapters, 22.5 s each
def bridge(d, lt, D, s):
    p = eio(lt / 3.0); px = 300 * s; top = 20 * s; deck = 230 * s
    d.line((px, deck + 30 * s, px, top), fill=GOLD + (255,), width=6 * s)
    for i in range(1, 7):
        for sgn in (-1, 1):
            ex = px + sgn * i * 42 * s; q = clamp(p * 7 - i + 1)
            if q > 0: d.line((px, top + i * 14 * s, lerp(px, ex, q), lerp(top + i * 14 * s, deck, q)), fill=GOLD + (230,), width=2 * s)
    d.line((px - 290 * s * p, deck, px + 290 * s * p, deck), fill=WHITE + (255,), width=5 * s)

def plane(d, lt, D, s):
    p = eio(lt / 3.2); pts = [(lerp(20, 560, k / 40) * s, (230 - 200 * math.sin(k / 40 * math.pi / 2) ** 1.6) * s) for k in range(41)]
    n = max(2, int(41 * p)); d.line(pts[:n], fill=GOLD + (255,), width=4 * s)
    x, y = pts[n - 1]; d.ellipse((x - 10 * s, y - 10 * s, x + 10 * s, y + 10 * s), fill=WHITE + (255,))
    d.line((20 * s, 250 * s, 560 * s, 250 * s), fill=WHITE + (120,), width=2 * s)

def grid(d, lt, D, s):
    k = int(73 * clamp(lt / 3.0))
    for i in range(k):
        c, r = i % 12, i // 12; x, y = (10 + c * 46) * s, (10 + r * 40) * s
        r_ = 13 * s; cx_, cy_ = x + 19 * s, y + 16 * s
        d.ellipse((cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_), fill=(GOLD if i % 5 else SAFFRON) + (235,))

def water(d, lt, D, s):
    p = eio(lt / 3.6); x0, x1, y = 20 * s, 560 * s, 140 * s
    d.line((x0, y, x1, y), fill=WHITE + (90,), width=8 * s); d.line((x0, y, lerp(x0, x1, p), y), fill=(90, 190, 255, 255), width=8 * s)
    for i in range(8):
        cx = lerp(x0, x1, (i + .5) / 8); full = p * 8 > i + .5
        d.line((cx, y, cx, y + 60 * s), fill=((90, 190, 255, 255) if full else WHITE + (90,)), width=3 * s)
        d.ellipse((cx - 22 * s, y + 60 * s, cx + 22 * s, y + 104 * s), fill=((90, 190, 255, 255) if full else (0, 0, 0, 0)), outline=WHITE + (200,), width=3 * s)

three = word_row(["ಶಿಕ್ಷಣ", "ಆರೋಗ್ಯ", "ಕ್ರೀಡೆ"], 54)

def route(d, lt, D, s):
    p = eio(lt / 3.2); a = (60 * s, 240 * s); b = (480 * s, 40 * s)
    pts = [(lerp(a[0], b[0], k / 40), lerp(a[1], b[1], k / 40) - 60 * s * math.sin(k / 40 * math.pi)) for k in range(41)]
    n = max(2, int(41 * p))
    for i in range(0, n - 1, 2): d.line(pts[i:i + 2], fill=GOLD + (255,), width=5 * s)
    for (x, y), lab, on in ((a, "ಕೊಲ್ಲೂರು", True), (b, "ಕೊಡಚಾದ್ರಿ", p > .97)):
        if on:
            d.ellipse((x - 12 * s, y - 12 * s, x + 12 * s, y + 12 * s), fill=SAFFRON + (255,), outline=WHITE + (255,), width=3 * s)
            d.text((x + 22 * s, y), K(lab), font=font("sansb", 30 * s), fill=WHITE, anchor="lm")

def waves(img, lt, D):
    d = ImageDraw.Draw(img); a = int(200 * clamp(lt / .6) * clamp((D - lt) / .5)); p = eio(lt / 2.5)
    for j, col in enumerate((GOLD, (90, 190, 255))):
        pts = [(x, 1040 - j * 18 + 10 * math.sin(x / 90 + lt * 2 + j)) for x in range(0, int(W * p) + 1, 8)]
        if len(pts) > 1: d.line(pts, fill=col + (a,), width=3)

SERV = ["ಆರ್‌ಎಎಫ್ 97ನೇ ಬೆಟಾಲಿಯನ್, ಭದ್ರಾವತಿ", "ಆಕಾಶವಾಣಿ ಭದ್ರಾವತಿ · 10 ಕಿ.ವ್ಯಾ. ಎಫ್‌ಎಂ", "ಕ್ಷೇತ್ರದಾದ್ಯಂತ 118 ಸಮುದಾಯ ಭವನಗಳು (63 ಪೂರ್ಣ)", "ಸಂಸದರ ನಿಧಿಯಿಂದ 4 ಆಂಬ್ಯುಲೆನ್ಸ್"]
serv_img = [text_img([(s, "sansb", 34, WHITE)]) for s in SERV]
serv_num = [text_img([(f"{i + 1:02d}", "serif", 40, GOLD)]) for i in range(len(SERV))]
def services(img, lt, D):
    """Numbered list with hairline dividers."""
    a = clamp((D - lt) / .5)
    for i, im in enumerate(serv_img):
        e = eio(clamp((lt - i * .6) / .8))
        if e <= 0: continue
        y = 160 + i * 100; dy = round(26 * (1 - e))
        comp(img, alpha_mul(serv_num[i], a * e), 90, y - 22 + dy)
        comp(img, alpha_mul(im, a * e), 170, y - 18 + dy)
        L = int((im.width + 40) * e)
        if L > 2: comp(img, alpha_mul(hair(im.width + 40, 1).crop((0, 0, L, 1)), .8 * a), 120, y + 66)


CH_TR = ["wipe", "slide", "door", "iris", "streak", "dissolve", "flash", "lotus", "slide", "wipe", "glow", "door"]
for k, (title, items) in enumerate(facts.CHAPTERS):
    assert len(items) == len(BT.CH_ITEMS[k]), k            # music.py puts a crash on each photo cut
    title = DF.L(title)
    CB = lambda n, b=0, k=k: BT.chapter(k, n, b) - SH                      # main time of bar n, beat b
    T = CB(0); t_end = CB(BT.CH_BARS[k])
    if k == 3:     # the temple chapter opens with its introduction (namaste) and the blessing of Sri Sigandur Chowdeshwari
        S(DF.TempleIntro(T - .425, CB(4) + .5, k + 1, xf=.85, tr="flash"))
        S(DF.Blessing(CB(4) - .425, CB(8) + .5, xf=.85, tr="glow"))
        L(Sweep(CB(4), 1.0))
    else:          # title card (bars 0-1): the first photo, blurred and dark; the title builds akshara by akshara
        first = items[0]["pic"]
        S(Fill(first, T - .425, CB(2) + .5, (1.1, 1.16), (.5, .5), (.5, .5), blur=40, dim=.6, xf=.85, tr="dissolve" if k else "wipe"))
        L(Sweep(T + .1, 1.0)); L(RaysL(T, CB(2) - .1, W // 2, 330, .3))
        O(Fn(big_number(f"{k + 1:02d}"), T - .2, CB(2) - .2))
        O(Lotus3D(T + .1, CB(2) - .2, W // 2, 310, 230))
        O(Text([(f"{k + 1:02d}  /  09", "sansb", 38, GOLD)], T + .2, CB(2) - .2, W // 2, 420, "center", "rise", "tc"))
        O(Kinetic(title, "serif", 104, WHITE, CB(0, 1), CB(2) - .2, W // 2, 540, "cc"))
        O(Fn(centre_lines(640, 520), T + .6, CB(2) - .2))
    cuts = BT.CUTS[k]
    for i, it in enumerate(items):          # one fact per photo, each cut on a bar line
        if it.get("skip"): continue         # a page taken out (facts.py): its bars go to the page before it
        nx = next((j for j in range(i + 1, len(items)) if not items[j].get("skip")), None)
        a = CB(cuts[i]) - .425; b = (CB(cuts[nx]) - .425 + .9) if nx is not None else t_end + .9
        S(DF.Page(a, b, it, title, k + 1, it.get("tr") or CH_TR[(3 * k + i) % len(CH_TR)], xf=.85))   # a page may name its own transition
        if it["mode"] == "dark":       # the light sweep: after a page turn, once it has turned; none over the cable car's sky
            if it.get("seq") != "cablecar": L(Sweep(CB(cuts[i]) + .2 + (.75 if it.get("tr") == "door" else 0), 1.0))
            L(Dust(a, b, n=26, seed=k * 7 + i, k=.35))

CL = BT.SECTIONS["closing"][0] - SH      # main time where the closing starts (350 with 128 chapter bars)
# 8:19-8:36 (film time)  closing montage, one photo per second
L(Sweep(CL, 1.0))
MONT = facts.THANKS                       # the closing slideshow's photos (facts.py): the client's thanksgiving photos
MONT_TR = ("dissolve", "slide", "dissolve", "wipe")
MONT_FOCUS = facts.THANKS_FOCUS
_mont_i, _b = _tr_i[0], 0
for i, (n, nb) in enumerate(zip(MONT, facts.thanks_beats())):     # each photo on its own beats of the closing march
    a = CL - .15 + .5 * _b; d = .5 * nb + .2; _b += nb
    if n in facts.THANKS_FRAMED:
        m_ = Collage(n, a, a + d, [Item(n, a - .6, 960, 540, 1300, 900, 0, (0, -8), (1.0, 1.02), (0, 0))], xf=.3, tr=MONT_TR[i % 4])
    else:
        m_ = Fill(n, a, a + d, (1.02, 1.05), (.47, .5), (.53, .5), focus=MONT_FOCUS.get(n, .35), xf=.3, tr=MONT_TR[i % 4])
    m_.roll = (0, 0); S(m_)
_tr_i[0] = _mont_i + 15     # the shots built after the slideshow (the card, the shorts' pages) keep their transitions and
                            # camera rolls, however many photos it has
L(Leak(CL, (CL + 15), .2, .5, behind=lambda t: final_behind(t)))     # it ends as the thank-you card comes in: never on him

# 8:36-8:49 (film time)  final portrait and thanks
# the client's photo of him, arms folded, on its own white studio backdrop (img/n-armsfolded.jpg; the same photo stands
# cut out on the development title at 2:40): a light page, the thanks on the white at the left and him at the right
FINAL_T = CL + 14.575
FINAL_PIC, FINAL_AX = "n-armsfolded", 1420           # the photo, and the column of his face in it, where the camera pushes in
FINAL_LOTUS_AT = (322, 250)                           # the gold lotus over the words
FINAL_TR_AT = (420, 620)                              # where the lotus transition opens: the middle of the words' side


def final_box(u):
    """The part of the photo the frame shows: it fills the frame (all its width, its top 1125 rows, so his head keeps
    the photo's own headroom), then a slow 4% push towards his face that keeps the top edge: nothing is cut off him."""
    im = photo(FINAL_PIC); s0 = max(W / im.width, H / im.height); z = lerp(1.0, 1.04, eio(u))
    x0 = FINAL_AX * (1 - 1 / z)
    return (x0, 0.0, x0 + W / (s0 * z), H / (s0 * z))


@functools.lru_cache(1)
def final_soft():
    """His cut-out (img/mattes/n-armsfolded.png, made from this same photo), grown by about 10 px and softened."""
    a = Image.open(V + "img/mattes/" + FINAL_PIC + ".png").getchannel("A")
    return a.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, v * 3))


def final_matte(u):
    return np.asarray(final_soft().transform((W, H), Image.EXTENT, final_box(u), Image.BILINEAR), np.float32) / 255


@functools.lru_cache(1)
def final_matte_q():
    """His figure as the card comes in, at a quarter of the frame size (for the lotus transition's rim)."""
    return np.asarray(Image.fromarray((final_matte(0) * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR), np.float32) / 255


class FinalThanks(Shot):
    """The thank-you card: his photo fills the frame, white, and the camera pushes slowly in towards him."""
    bright = True                                       # a light page: no vignette
    def __init__(self, t0, t1): super().__init__(t0, t1, xf=.85, tr="lotus_soft")
    def render(self, t):
        return photo(FINAL_PIC).transform((W, H), Image.EXTENT, final_box(self.u(t)), Image.BICUBIC)


FINAL_SHOT = FinalThanks(FINAL_T, CL + 25); S(FINAL_SHOT)


def final_behind(t, whole=False):
    """His figure on the thank-you card as a mask (1 on him, soft at his edge) as the card comes in: the dust and the
    light leak pass behind him, never over him."""
    if t < FINAL_T: return None
    return final_matte(FINAL_SHOT.u(t)) * (1.0 if whole else clamp((t - FINAL_T) / FINAL_SHOT.xf))


def wipe_text(img, s, kind, size, col, x, y, u, dist=14):
    """s is revealed from left to right as u goes from 0 to 1 (a soft 70 px edge), rising dist px into place."""
    if u <= 0: return
    tm = DF.timg(s, kind, size, tuple(col))
    if u < 1:
        w = tm.width; ramp = np.clip((u * (w + 70) - np.arange(w, dtype=np.float32)) / 70, 0, 1)
        tm = tm.copy(); tm.putalpha(Image.fromarray((np.asarray(tm.getchannel("A"), np.float32) * ramp[None, :]).astype(np.uint8)))
    img.alpha_composite(tm, (int(round(x)) - 40, int(round(y + dist * (1 - eio(u)))) - 40))


FINAL_INK, FINAL_SAFF, FINAL_LINE = DF.NAVY, (212, 98, 20), DF.SAFF       # navy words, a deep saffron greeting, the orange line
def final_words(img, lt, D):
    """On the white, left of him: the greeting, the thanks (revealed left to right), an orange line, his name. lt is in
    seconds of main time from the card's start, so the words come in on the beats the old card's did."""
    x = 150
    g = DF.L(("ಶಿವಮೊಗ್ಗದ ಜನತೆಗೆ", "To the people of Shivamogga")); gs = DF.fit(g, "serif2", 66, 720)
    DF.rise(img, g, "serif2", gs, FINAL_SAFF, x, 384, lt, 1.2, .55)
    for i, w in enumerate((DF.L(("ಹೃತ್ಪೂರ್ವಕ", "Heartfelt")), DF.L(("ಧನ್ಯವಾದಗಳು", "thanks")))):
        wipe_text(img, w, "serif", 114, FINAL_INK, x - 4, 466 + 140 * i, clamp((lt - 1.35 - .25 * i) / .8))
    ln = int(460 * eio(clamp((lt - 3.0) / 1.0)))
    if ln > 2: ImageDraw.Draw(img).rectangle((x, 768, x + ln, 772), fill=FINAL_LINE)
    n = DF.L(("ನಿಮ್ಮ ಸೇವೆಯಲ್ಲಿ — ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ", "At your service — B. Y. Raghavendra")); ns = DF.fit(n, "sansb", 44, 720)
    DF.rise(img, n, "sansb", ns, DF.NAVY2, x, 798, lt, 3.6, .55)


O(Lotus3D((CL + 15.6), (CL + 25), FINAL_LOTUS_AT[0], FINAL_LOTUS_AT[1], 220))
O(Fn(final_words, FINAL_T, (CL + 25)))


# 1:18-1:38 (film time)  Rashtriya Swayamsevak Sangh: Sankalp and Nishtha  [website: RSS section]
PHOTO_LEFT = [s for s in shots if isinstance(s, DF.Page) and s.bright and s.it.get("side") == "right" and "pic" in s.it]
PHOTO_LEFT_MASK = np.repeat(np.clip((1140 - np.arange(W, dtype=np.float32)) / 160, 0, 1)[None, :], H, 0)


def photo_left_behind(t, pages=None):
    """On a light page with its photo on the left (the AMRUT page), the dust stays on the text side, off his photo."""
    for s in (PHOTO_LEFT if pages is None else pages):
        if s.t0 <= t < s.t1: return PHOTO_LEFT_MASK * (clamp((t - s.t0) / .3) * clamp((s.t1 - t) / .3))
    return None


def dust_behind(t):
    m = nm_behind(t)
    if m is None: m = photo_left_behind(t)
    return m if m is not None else final_behind(t)


L(Dust(0, BT.END - SH, n=28, seed=21, k=.28, behind=dust_behind))
main = (shots, overlays, lights)
shots, overlays, lights = [], [], []
S, O, L = shots.append, overlays.append, lights.append
A = INS_AT
S(Fill("rss-01-path-sanchalan", A, A + 5.4, (1.0, 1.12), (.4, .5), (.6, .45), focus=.4, xf=0))
r2 = Fill("rss-02-shakha-seated", A + 4.575, A + 10.4, (1.04, 1.14), (.6, .5), (.4, .5), focus=.4); S(r2)
S(Fill("rss-03-path-sanchalan-march", A + 9.575, A + 15.4, (1.0, 1.12), (.5, .55), (.5, .4), focus=.4))
S(Fill("rss-04-path-sanchalan-procession", A + 14.575, A + 20.0, (1.02, 1.14), (.4, .5), (.6, .5), focus=.4))
L(Sweep(A, 1.0)); L(Dust(A, A + 20, n=30, seed=4, k=.35)); L(Leak(A, A + 20, .18, .35))
O(Grad("left", A + .2, A + 19.8))
O(Depth(r2, "ಸಂಕಲ್ಪ", "serif", 220, WHITE, A + 5.9, A + 10.2, 1655, 185, alpha=.92, maxw=520))
O(Text([("ರಾಷ್ಟ್ರೀಯ ಸ್ವಯಂಸೇವಕ ಸಂಘ", "sansb", 40, GOLD)], A + .4, A + 10.0, 120, 300))
O(Text([("ಸಂಕಲ್ಪ ಮತ್ತು", "serif2", 70, WHITE), ("ನಿಷ್ಠೆ", "serif", 140, WHITE)], A + .8, A + 10.0, 120, 370, anim="wipe", gap=0))
O(gold_line(124, 720, 380, A + 1.6, A + 10.0))
VAL = ["ಸಂಕಲ್ಪ", "ನಿಷ್ಠೆ", "ಸಮಯಪಾಲನೆ"]
values = word_row(VAL, 44)
O(Fn(ss_layer(values, (120, 735, 900, 880)), A + 5.2, A + 10.0))
O(Text([("ಪ್ರತಿ ಕೆಲಸದಲ್ಲಿ ಸಂಕಲ್ಪ, ಪ್ರತಿ ಕರ್ತವ್ಯದಲ್ಲಿ ನಿಷ್ಠೆ.", "serif2", 36, CREAM)], A + 6.4, A + 10.0, 120, 895))
O(Text([("1970", "serif", 110, GOLD)], A + 10.4, A + 15.2, 120, 380, anim="wipe"))
O(Text([("ಯೌವನದಿಂದಲೇ ಸ್ವಯಂಸೇವಕರಾಗಿದ್ದ ತಂದೆ", "sans", 40, CREAM), ("ಶ್ರೀ ಬಿ. ಎಸ್. ಯಡಿಯೂರಪ್ಪ ಅವರು", "serif2", 56, WHITE), ("ಸಂಘದ ಶಿಕಾರಿಪುರ ಘಟಕದ ಕಾರ್ಯವಾಹರಾಗಿ ನೇಮಕ", "sans", 40, CREAM)], A + 11.0, A + 15.2, 120, 560))
O(Text([("2008", "serif", 110, GOLD)], A + 15.4, A + 19.8, 120, 380, anim="wipe"))
O(Text([("ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ ಅವರು ಸಂಘವನ್ನು ಸೇರಿ,", "serif2", 56, WHITE), ("ಅದರ ಸಂಕಲ್ಪವನ್ನು ಸ್ವೀಕರಿಸಿ", "sans", 40, CREAM), ("ನಿಷ್ಠೆಯಿಂದ ಮುಂದುವರಿಸುತ್ತಿದ್ದಾರೆ", "sans", 40, CREAM)], A + 16.0, A + 19.8, 120, 560))
rss_parts = (shots, overlays, lights)


# 0:45.5-1:18 (film time)  Shivamogga Lok Sabha constituency on the 3D map, then B Y Raghavendra
shots, overlays, lights = [], [], []
S, O, L = shots.append, overlays.append, lights.append
S(visl); L(sw_map)
S(MapShot(MAP_AT, 57.9, xf=.9, tr="pullout"))           # the VISL photo shrinks onto Bhadravati on the map
L(Dust(MAP_AT, INS_AT, n=28, seed=21, k=.28)); L(Dust(MAP_AT, 57.6, n=24, seed=13, k=.3))
if map_tour():   # each segment in turn is lifted out of the map and named large with its district
    _T = map_tour(); _t0 = MAP_AT + (_T["t0"] - 1) / FPS
    O(Fn(tour_labels, MAP_AT, 57.55))
    O(Fn(map_title, 46.1, 56.4))
    O(Fn(map_count(_t0, [_T["t0"] + i * _T["step"] + 1 for i in range(8)]), _t0, 56.4))
else:
    O(Fn(map_labels, MAP_AT, 57.55)); O(Fn(district_labels, MAP_AT, 57.55))   # gone before the flash brings in the portrait
    O(Fn(map_title, 46.1, 56.4))
    O(Fn(map_count(50.2), 50.2, 56.4))
    O(Text([("ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆಯ ಏಳು", "sansb", 38, GOLD)], 53.9, 56.4, 112, 500))
    O(Text([("ಮತ್ತು ಉಡುಪಿ ಜಿಲ್ಲೆಯ ಬೈಂದೂರು", "sansb", 38, CREAM)], 54.6, 56.4, 112, 556))
O(Grad("bottom", 55.7, 57.9))
O(Text([("ಎರಡು ಜಿಲ್ಲೆಗಳ ಎಂಟು ವಿಧಾನಸಭಾ ಕ್ಷೇತ್ರಗಳು ಸೇರಿ", "sans", 40, CREAM)], 55.9, 57.6, W // 2, 905, "center", "rise", "bc"))
O(Kinetic("ಒಂದು ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ", "serif", 96, WHITE, 56.1, 57.6, W // 2, 1045, "bc", build=.6))

# B. Y. Raghavendra (11 bars of the intro section), set like an official profile. His portrait is a framed print on
# the right of a dark stage: a gold border draws round it on the hit and the photo rises into it. On the left the
# 3D lotus, his name (ಬಿ. ವೈ., then the name akshara by akshara on the toms; a saffron rule on the groove) and
# "from and for the land of this prosperous Malenadu". The print turns over to him in the Lok Sabha and his
# details build in place of that line.
IB = lambda n, b=0: BT.beat("intro", 4 * n + b)                 # bar n, beat b of the intro section
L(Leak(57.6, IB(7), .1, .3)); L(Dust(57.6, IB(7), n=30, seed=17, k=.3))
S(ParticleFigure(57.2, IB(7) - .425, 57.6, IB(2) + .1, IB(3), xf=.8, tr="glow"))
O(Lotus3D(57.9, IB(7) + .2, 268, 150, 212))
nc = NameCard(IB(0, 1), IB(1), BT.spb("intro") / (2 if LANG == "kn" else 4), IB(2), IB(7) + .2, 140, 262, width=860); O(nc)
ty = nc.rule_y + 44                                             # the lines under the rule
# "from and for the land of this prosperous Malenadu"
O(Text([("ಈ ಸಮೃದ್ಧ ಮಲೆನಾಡಿನ ನೆಲದಿಂದ,", "serif2", 54, CREAM)], IB(2), IB(4) - .1, 140, ty, anim="wipe"))
O(Text([("ಈ ನೆಲಕ್ಕಾಗಿ", "serif2", 54, GOLD)], IB(2, 1), IB(4) - .1, 140, ty + 88, anim="wipe"))
# his details: MP for Shivamogga; born 16 August 1973, Shikaripura; four Lok Sabha terms
O(Text([("ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ಸಂಸದರು", "sansb", 48, GOLD)], IB(4), IB(7) + .2, 140, ty))
O(Text([("ಜನನ: 16 ಆಗಸ್ಟ್ 1973, ಶಿಕಾರಿಪುರ", "sans", 44, CREAM)], IB(4, 1), IB(7) + .2, 140, ty + 84))
O(Fn(ss_layer(word_row(["15ನೇ", "16ನೇ", "17ನೇ", "18ನೇ ಲೋಕಸಭೆ"], 44, .7, idx=False), (140, ty + 156, 1060, ty + 296)), IB(4, 2), IB(7) + .2))

# in his father's footsteps
S(Fill("temple", IB(7) - .425, IB(9.5) + .5, (1.0, 1.1), (.5, .4), (.5, .5), focus=.3, xf=.85, tr="dissolve"))
S(Fill("partymeet", IB(9.5) - .425, 78.4, (1.02, 1.12), (.3, .5), (.5, .5), focus=.3, xf=.85, tr="wipe"))
O(Grad("bottom", IB(7), 78.0))
O(Text([("ತಂದೆ ಶ್ರೀ ಬಿ. ಎಸ್. ಯಡಿಯೂರಪ್ಪ ಅವರ ಹಾದಿಯಲ್ಲಿ", "serif2", 60, WHITE)], IB(7, 1), 78.0, 120, 900, anim="wipe", anchor="bl"))
O(Text([("1993  ·  ಕುವೆಂಪು ವಿಶ್ವವಿದ್ಯಾಲಯ ಸೆನೆಟ್", "sans", 40, GOLD)], IB(8), 78.0, 120, 960, anchor="bl"))
O(Text([("2007  ·  ಶಿಕಾರಿಪುರ ಪುರಸಭೆ", "sans", 40, GOLD)], IB(9), 78.0, 120, 1020, anchor="bl"))
intro_parts = (shots, overlays, lights)
shots, overlays, lights = main
for _sh in (shots, rss_parts[0], intro_parts[0]): settle(_sh)



def scale_center(im, z):
    vw, vh = W / z, H / z; x0, y0 = (W - vw) / 2, (H - vh) / 2
    return im.transform((W, H), Image.AFFINE, (vw / W, 0, x0, 0, vh / H, y0), Image.BILINEAR)


@functools.lru_cache(None)
def dist():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); return np.sqrt((x - W / 2) ** 2 + (y - H / 2) ** 2)


@functools.lru_cache(None)
def diag():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); return (x + .55 * y) / (W + .55 * H)


def transition(prev, new, a, kind):
    """Calm, official transitions: nothing zooms in or out."""
    if kind == "pullout":    # the old shot shrinks into a framed print and drops onto the new one
        e = eio(a); k = 1 - smooth((a - .72) / .28); out = new.copy()
        if k <= 0: return out
        sc = 1 - .84 * e; w, h = max(2, round(W * sc)), max(2, round(H * sc)); bd = round(12 * e)
        card = Image.new("RGB", (w + 2 * bd, h + 2 * bd), (246, 238, 222)); card.paste(prev.resize((w, h), Image.BILINEAR), (bd, bd))
        x0, y0 = round(W / 2 - card.width / 2), round(H / 2 + 60 * e - card.height / 2)
        shd = Image.new("L", (W // 4, H // 4), 0)
        ImageDraw.Draw(shd).rectangle(((x0 + 10) // 4, (y0 + 18) // 4, (x0 + card.width + 10) // 4, (y0 + card.height + 18) // 4), fill=int(170 * k * e))
        out.paste((0, 0, 0), (0, 0), shd.filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR))
        out.paste(card, (x0, y0), Image.new("L", card.size, int(255 * k)))
        return out
    if kind == "slide":      # parallax push with a gold seam
        e = eio(a); out = Image.new("RGB", (W, H)); xn = round(W * (1 - e))
        out.paste(prev, (round(-W * .35 * e), 0)); out.paste(new, (xn, 0))
        ImageDraw.Draw(out).rectangle((xn - 3, 0, xn + 3, H), fill=GOLD); return out
    if kind in ("wipe", "wipe_soft"):    # diagonal reveal with a glowing edge; wipe_soft has no glow (it reveals his photo)
        e = eio(a); d = diag(); edge = -.08 + 1.16 * e
        m = np.clip((edge - d) / .05, 0, 1)[..., None]
        out = np.asarray(prev, np.float32) * (1 - m) + np.asarray(new, np.float32) * m
        if kind == "wipe": out += np.exp(-((d - edge) / .012) ** 2)[..., None] * np.array((255, 190, 90), np.float32) * .8
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "door":       # 3D page turn: the old shot swings away on a hinge at its left edge, the new one is behind it
        return door_turn(prev, new, eio(a))
    if kind == "iris":       # circle opens from the centre with a gold ring
        e = eio(a); r = e * 1150; dd = dist()
        m = np.clip((r - dd) / 18, 0, 1)[..., None]
        out = np.asarray(prev, np.float32) * (1 - m) + np.asarray(new, np.float32) * m
        out += np.exp(-((dd - r) / 7) ** 2)[..., None] * np.array((255, 196, 90), np.float32) * .95 * (1 - e * .6)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "lotus":      # the new shot opens out of a growing lotus, with a gold rim
        e = eio(a); sz = round(lerp(30, 5200, e ** 1.6))
        if sz >= 5000: return new
        m = Image.new("L", (W, H), 0); lm = lotus_mask(sz); comp_l(m, lm, W / 2 - lm.width / 2, H * .56 - lm.height * .62)
        out = Image.composite(new, prev, m)
        rim = np.clip(np.asarray(m.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255 * 2 -
                      np.asarray(m.resize((W // 4, H // 4), Image.BILINEAR), np.float32) / 255 * 1.6, 0, 1)
        o = np.asarray(out, np.float32) + np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255 * np.array((255, 196, 90), np.float32) * (1 - e * .5)
        return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
    if kind == "lotus_soft":     # the thank-you card: the lotus opens on the left, where the words come (away from him in
        e = eio(a); sz = round(lerp(30, 6200, e ** 1.6))      # both photos); its gold rim glows only while it is small there,
        if sz >= 6000: return new                             # and its soft edge never splits his face
        ox, oy = FINAL_TR_AT
        m = Image.new("L", (W, H), 0); lm = lotus_mask(sz); comp_l(m, lm, ox - lm.width / 2, oy - lm.height * .62)
        q = m.resize((W // 4, H // 4), Image.BILINEAR)
        out = Image.composite(new, prev, q.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR))    # a soft edge: it never splits his face
        rim = np.clip(np.asarray(q.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255 * 2 - np.asarray(q, np.float32) / 255 * 1.6, 0, 1)
        rim *= (1 - final_matte_q()) * clamp(1 - sz / 650)
        o = np.asarray(out, np.float32) + np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255 * np.array((255, 196, 90), np.float32) * (1 - e * .5)
        return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
    if kind == "streak":     # a line of light opens into a slit that grows over the frame
        e = eio(a); hh = H / 2 * clamp(e * 1.1); y = np.arange(H, dtype=np.float32)[:, None, None]
        m = np.clip((hh - np.abs(y - H / 2)) / 6, 0, 1)
        out = np.asarray(prev, np.float32) * (1 - m) * (1 - .55 * e) + np.asarray(new, np.float32) * m
        edge = np.exp(-((np.abs(y - H / 2) - hh) / 5) ** 2) * (1 - e * .7)
        x = np.arange(W, dtype=np.float32)[None, :, None]; core = np.exp(-np.abs(x - W / 2) / 700)
        out += edge * core * np.array((255, 222, 170), np.float32) * 1.2
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "flash":      # a dip through warm light (the picture itself holds still)
        if a < .5: k = smooth(a / .5); out = np.asarray(prev, np.float32)
        else: k = 1 - smooth((a - .5) / .5); out = np.asarray(new, np.float32)
        out = out + (np.array((255, 236, 200), np.float32) - out) * (k * .85)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "glow":       # dissolve through a soft warm bloom
        out = np.asarray(Image.blend(prev, new, smooth(a)), np.float32)
        out = out + (np.array((255, 226, 180), np.float32) - out) * (.42 * math.sin(math.pi * a) ** 2)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    return Image.blend(prev, new, smooth(a))        # "dissolve"

@functools.lru_cache(None)
def lotus_shape():
    """The lotus (petals and leaves) as a white silhouette, 1000 px tall, for the lotus transition."""
    return lotus(1000).getchannel("A")


def lotus_mask(sz):
    m = lotus_shape(); return m.resize((max(1, round(m.width * sz / m.height)), max(1, sz)), Image.BILINEAR)


def comp_l(dst, src, x, y):
    """paste an L mask that may hang off the frame (max with what is there)."""
    x, y = round(x), round(y); sx0, sy0 = max(0, -x), max(0, -y)
    x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
    if x1 <= x + sx0 or y1 <= y + sy0: return
    dst.paste(src.crop((sx0, sy0, x1 - x, y1 - y)), (x + sx0, y + sy0))


@functools.lru_cache(None)
def _white():
    return Image.new("L", (W, H), 255)


def door_turn(prev, new, e):
    """The old shot swings away like a door (or a page) hinged on its left edge; the new shot is behind it, in its
    shadow at first. Nothing zooms: the hinge edge stays where it is and the rest turns away into depth."""
    th = math.radians(113 * e); f = 2200.0          # at about 113 degrees the page is edge-on to the camera
    def proj(x, y, z):
        k = f / (f + z); return (W / 2 + (x - W / 2) * k, H / 2 + (y - H / 2) * k)
    xe, ze = W * math.cos(th), W * math.sin(th)
    dst = [proj(0, 0, 0), proj(xe, 0, ze), proj(xe, H, ze), proj(0, H, 0)]
    out = Image.eval(new, lambda v, k=.45 + .55 * smooth(e): int(v * k))
    if e < .995 and dst[1][0] - dst[0][0] > 2:
        try: co = persp_coeffs(dst, [(0, 0), (W, 0), (W, H), (0, H)])
        except np.linalg.LinAlgError: return out
        face = Image.eval(prev, lambda v, k=1 - .5 * math.sin(min(th, math.pi / 2)): int(v * k))      # turns away from the light
        out.paste(face.transform((W, H), Image.PERSPECTIVE, tuple(co), Image.BILINEAR), (0, 0),
                  _white().transform((W, H), Image.PERSPECTIVE, tuple(co), Image.BILINEAR))
    return out


@functools.lru_cache(None)
def lw_coord():
    return np.arange(W, dtype=np.float32)[None, :] + np.arange(H, dtype=np.float32)[:, None] * .36   # leans like "/"


def line_wipe(old, new, a):
    """A thin saffron line sweeps across the frame; the next scene opens behind it."""
    s = lw_coord(); edge = lerp(-40, W + H * .36 + 40, eio(a)); dd = s - edge
    m = np.clip(.5 - dd / 2, 0, 1)[..., None]                                   # the new scene, behind (left of) the line
    out = np.asarray(old, np.float32) * (1 - m) + np.asarray(new, np.float32) * m
    k = np.maximum(np.clip(3.2 - np.abs(dd), 0, 1), .3 * np.exp(-(dd / 14) ** 2))[..., None]   # a 6 px line with a soft glow
    out = out * (1 - k) + np.array(ORANGE, np.float32) * k
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


# Cuts made as an orange line wipe (written time of the cut, length): the old scene holds its last frame while the line
# sweeps across and the new one plays behind it. Into the journey (the end of the RSS section) and out of it (beat 22).
LINE_WIPES = [(INS_AT + INS, .7), (NM_CUT + SH, .7)]
@functools.lru_cache(4)
def held(t): return render_plain(t)


def render(f):
    t = BT.unwarp(f / (FPS * SLOW))  # timeline time as written
    for tc, d in LINE_WIPES:
        if tc <= t < tc + d: return line_wipe(held(tc - 1e-3), render_plain(t), (t - tc) / d)
    return render_plain(t)


def render_plain(t):
    if t < MAP_AT: return render_t(t, shots, overlays, lights)
    if t < INS_AT: return render_t(t, *intro_parts)
    if t < INS_AT + INS: return render_t(t, *rss_parts)
    return render_t(t - SH, shots, overlays, lights)


def render_t(t, shots, overlays, lights):
    act = [s for s in shots if s.t0 <= t < s.t1]
    act.sort(key=lambda s: s.t0)
    img = act[0].render(t) if act else Image.new("RGB", (W, H))
    for s in act[1:]:
        a = clamp((t - s.t0) / s.xf) if s.xf > 0 else 1
        img = transition(img, s.render(t), a, s.tr) if a < 1 else s.render(t)
    vk = 1.0                                   # light pages (devfilm) are not vignetted
    if act and getattr(act[-1], "bright", False) or (len(act) > 1 and getattr(act[-2], "bright", False)):
        top = act[-1]; a_ = clamp((t - top.t0) / top.xf) if top.xf > 0 else 1
        kn_ = 0.0 if getattr(top, "bright", False) else 1.0; kp_ = 0.0 if len(act) > 1 and getattr(act[-2], "bright", False) else 1.0
        vk = kn_ if a_ >= 1 or len(act) < 2 else lerp(kp_, kn_, a_)
    arr = np.asarray(img, np.float32) * (1 - (1 - vignette()) * vk)
    for l in lights: l.light(arr, t)
    if t > BT.END - SH - 1.4: arr *= clamp((BT.END - SH - t) / 1.4)   # fade to black
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    for o in overlays: o.draw(img, t)
    if t > BT.END - SH - 1.4:
        img = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H)), 1 - clamp((BT.END - SH - t) / 1.4))
    return img.convert("RGB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    a = int([x for x in sys.argv[1:] if not x.startswith("--")][0]) if len(sys.argv) > 1 else 0
    b = int([x for x in sys.argv[1:] if not x.startswith("--")][1]) if len(sys.argv) > 2 else TOTAL - 1
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    step = int(args[2]) if len(args) > 2 else 1
    for f in range(a, b + 1, step):
        p = OUT + "%05d.jpg" % f
        if os.path.exists(p) and "--force" not in sys.argv: continue
        render(f).save(p, quality=92)
