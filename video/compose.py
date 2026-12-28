"""Builds every frame of the 5-minute film (except the 3D opening, rendered in Blender by opening.py)
and writes them as JPEGs to frames/. Blender (edit.py) then joins them with the music and encodes the MP4.

Run:  python3 compose.py [first_frame last_frame]   (frames are 0-based, 30 fps)
Photos are only scaled, moved, framed and faded; their content is never altered.
Every figure below comes from the website's reports (see storyboard.md for the source of each).
"""
import os, sys, math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

V = os.path.dirname(os.path.abspath(__file__)) + "/"
W, H, FPS = 1920, 1080, 30
TOTAL = 333 * FPS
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
TR_CYCLE = ["stretch", "cube", "whip", "iris", "stretch", "zoomblur", "cube", "strips", "flash", "stretch", "wipe", "cube", "slide"]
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
    """One framed photo in a collage: slides in, drifts (parallax), slowly grows."""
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
            e = eio((t - it.t_in) / 1.1)
            card = framed(it.n, it.m[0], it.m[1], it.rot)
            lt_ = clamp((t - it.t_in) / 1.1); eb = 1 + 2.2 * (lt_ - 1) ** 3 + 1.2 * (lt_ - 1) ** 2   # back-out: overshoots, settles
            sc = lerp(it.s[0], it.s[1], u) * lerp(0.86, 1.0, eb)
            st = (1 - e) * .28   # stretched sideways as it flies in, snaps back to shape
            cw, ch = round(card.width * sc * (1 + st)), round(card.height * sc * (1 - st * .5))
            c = card.resize((cw, ch), Image.BILINEAR)
            sgn = -1 if it.enter[0] > 0 else 1
            ay = sgn * math.radians(48) * (1 - e) + math.radians(4) * math.sin(t * .6 + it.c[0]) * .5
            ax = math.radians(14) * (1 - e) + math.radians(2.5) * math.sin(t * .5 + it.c[1])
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
        f = V + "render/opening/%04d.png" % min(540, int(round(t * FPS)) + 1)
        if not os.path.exists(f): return Image.new("RGB", (W, H))
        im = Image.open(f).convert("RGB")
        return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)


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
    """Warm light drifting across the frame."""
    def __init__(self, t0, t1, k=.22, y=.3): self.t0, self.t1, self.k, self.y = t0, t1, k, y
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        u = (t - self.t0) / (self.t1 - self.t0); f = clamp((t - self.t0) / 1.0) * clamp((self.t1 - t) / 1.0)
        add_light(a, lerp(-200, W + 200, u), H * self.y + 80 * math.sin(u * 6), 900, (255, 150, 60), self.k * f)


class Dust:
    """Slow golden dust / bokeh, drifting upward."""
    def __init__(self, t0, t1, n=46, seed=3, k=.55):
        self.t0, self.t1, self.k = t0, t1, k; rng = np.random.default_rng(seed)
        self.p = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(4, 22), rng.uniform(10, 40), rng.uniform(0, 6.28)) for _ in range(n)]
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        f = clamp((t - self.t0) / 1.2) * clamp((self.t1 - t) / 1.2)
        for x, y, r, sp, ph in self.p:
            yy = (y - sp * t) % (H + 100) - 50; xx = x + 30 * math.sin(t * .4 + ph)
            tw = .55 + .45 * math.sin(t * 1.3 + ph)
            add_light(a, xx, yy, int(r), (255, 200, 120), self.k * f * tw)


class Sweep:
    """A bright diagonal band that sweeps across at a scene change."""
    def __init__(self, tc, dur=1.0): self.t0, self.t1 = tc - dur / 2, tc + dur / 2
    def light(self, a, t):
        if not (self.t0 <= t < self.t1): return
        u = (t - self.t0) / (self.t1 - self.t0)
        x = np.arange(W, dtype=np.float32)[None, :] + np.arange(H, dtype=np.float32)[:, None] * .45
        c = lerp(-500, W + 900, eio(u))
        band = np.exp(-((x - c) / 140) ** 2) * math.sin(math.pi * u)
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
    def __init__(self, t0, t1, x, y, h): self.t0, self.t1, self.x, self.y, self.h = t0, t1, x, y, h
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        lf = int((t - self.t0) * FPS); i = lf + 1 if lf < 45 else 46 + (lf - 45) % 120
        if not os.path.exists(V + "render/lotus/%04d.png" % i): return
        im = lotus_frame(i, self.h); a = clamp((t - self.t0) / .3) * clamp((self.t1 - t) / .5)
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
        im = num(fmt(v))
        sc = lerp(.55, 1.0, eio(lt / .45)) + .08 * math.sin(math.pi * clamp(lt / .7))
        if abs(sc - 1) > .005: im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.BILINEAR)
        x_, y_ = x - 30 - round((im.width - num(fmt(v)).width) * 0), y - 30 + round((num(fmt(v)).height - im.height) / 2)
        g = clamp(1 - abs(lt - dur - .25) / .45)
        if g > 0:
            gi = glow(fmt(v1)); img.alpha_composite(alpha_mul(gi, g * a), (x - 30, y - 30))
        img.alpha_composite(alpha_mul(im, a), (x_, y_))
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


class MapShot(Shot):
    """Frames rendered by Blender (map3d.py): the eight assembly segments rise, are lit one by one and counted."""
    def render(self, t):
        p = V + "render/map/%04d.png" % map_frame(t)
        if not os.path.exists(p): return Image.new("RGB", (W, H))
        return Image.open(p).convert("RGB")


@functools.lru_cache(None)
def map_anchors():
    """Screen position of each segment's label point for every map frame (written by map3d.py)."""
    try:
        import json; return json.load(open(V + "render/map/anchors.json"))
    except Exception: return {}


SEG_KN = [("bhadravati", "ಭದ್ರಾವತಿ", -1), ("shivamogga", "ಶಿವಮೊಗ್ಗ", 1), ("rural", "ಶಿವಮೊಗ್ಗ ಗ್ರಾಮಾಂತರ", -1),
          ("tirthahalli", "ತೀರ್ಥಹಳ್ಳಿ", -1), ("shikaripura", "ಶಿಕಾರಿಪುರ", -1), ("sagar", "ಸಾಗರ", -1),
          ("sorab", "ಸೊರಬ", -1), ("byndoor", "ಬೈಂದೂರು", -1)]          # -1: name above its point, 1: below
SW_FR = sorted(150 + 12 * i for i in range(8))                       # map frames at which the saffron sweep lights each segment


@functools.lru_cache(None)
def seg_tag(s, hot, k=1.0):
    im = text_img([(s, "sansb", 31, WHITE if hot else CREAM)])
    return im if k == 1.0 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def map_labels(img, lt, D):
    """Each segment's name pops up when its block has risen, and turns gold while it is lit."""
    A_ = map_anchors().get(str(map_frame(MAP_AT + lt)))
    if not A_: return
    fade = clamp((D - lt) / .5); d = ImageDraw.Draw(img)
    for j, (n, s, side) in enumerate(SEG_KN):     # Bhadravati first (the steel town we came from), the rest once the title has moved
        x, y, rise, hot = A_[n]; a = clamp((rise - .6) / .3) * fade * clamp((lt - (.8 if j == 0 else 3.0 + .12 * j)) / .4)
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


@functools.lru_cache(None)
def dist_tag(s): return text_img([(s, "serif2", 46, WHITE)])


def district_labels(img, lt, D):
    """The two districts are named while they are lit: Shivamogga (seven segments) and Udupi (Byndoor)."""
    f = map_frame(MAP_AT + lt); A_ = map_anchors().get(str(f))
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
    mv = eio(clamp((lt - 2.1) / 1.1)); s = lerp(1.05, 1.0, eio(lt / 1.8)) * lerp(1.0, .5, mv)
    im2 = wipe_img(im, eio(lt / 1.4))
    if abs(s - 1) > .002: im2 = im2.resize((max(1, round(im2.width * s)), max(1, round(im2.height * s))), Image.LANCZOS)
    x = lerp(W / 2 - im2.width / 2, 96, mv); y = lerp(330 - im2.height / 2, 48, mv)
    comp(img, alpha_mul(im2, a), x, y)
    if mv > .6:
        L_ = int(330 * eio((mv - .6) / .4))
        if L_ > 2: comp(img, alpha_mul(hair(330, 2).crop((0, 0, L_, 2)), a), 112, round(y + im2.height - 6))


@functools.lru_cache(None)
def count_img(k): return text_img([(str(k), "serif", 150, GOLD)])


def map_count(t0):
    """Big gold count, 1 to 8, ticking up as the saffron sweep lights each segment (coast to Bhadravati)."""
    cap = text_img([("ವಿಧಾನಸಭಾ ಕ್ಷೇತ್ರಗಳು", "sansb", 42, CREAM)])
    def fn(img, lt, D):
        f = (t0 + lt - MAP_AT) * FPS + 1; k = sum(1 for q in SW_FR if f >= q + 3)
        a = clamp(lt / .4) * clamp((D - lt) / .5)
        im = count_img(k); sc = 1.0
        if k: sc = 1 + .32 * (1 - eio(clamp((f - SW_FR[k - 1] - 3) / FPS / .35)))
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
gaur = Fill("gaur", 21.0, 24.4, (1.0, 1.14), (.6, .5), (.4, .45)); S(gaur)
S(Collage("u-coast", 24.0, 27.6, [Item("u-coast", 24.0, 1300, 540, 800, 900, -2, (-30, -10))]))
L(Leak(17.6, 27.5, .2)); L(Dust(17.6, 45.2, n=34, seed=9, k=.4))
O(Grad("left", 18.2, 27.4))
O(Text([("ಮಲೆನಾಡಿನ", "serif2", 64, GOLD), ("ಹೆಬ್ಬಾಗಿಲು", "serif", 128, WHITE)], 18.6, 27.3, 120, 360, anim="wipe", gap=0))
O(gold_line(124, 700, 380, 19.6, 27.3))
O(Text([("ಹಸಿರು, ನದಿ, ಕಡಲು —", "sans", 42, CREAM), ("ಪ್ರಕೃತಿಯ ತವರು", "sans", 42, CREAM)], 20.2, 27.3, 120, 730))
O(Depth(gaur, "ಮಲೆನಾಡು", "serif", 250, CREAM, 21.7, 24.3, 1330, 360, alpha=.85, maxw=1150))

# 0:27-0:37  Kuvempu: layered collage that builds in depth
S(Collage("u-kuppalli", 27.2, 37.4, [
    Item("u-kuvempu", 27.2, 560, 450, 500, 700, 2, (20, -10), (1.0, 1.06), (-120, 0)),
    Item("u-kavishaila", 30.6, 1200, 410, 480, 560, -3, (-25, 10), (1.0, 1.05), (120, 0)),
    Item("u-kuppalli", 32.8, 1560, 500, 430, 540, 4, (-40, -10), (1.0, 1.05), (0, 120))], xf=.8, bgdim=.62))
L(Sweep(27.3, 1.1))
O(Grad("bottom", 27.6, 37.2))
O(Text([("ರಾಷ್ಟ್ರಕವಿ ಕುವೆಂಪು", "serif", 92, WHITE)], 28.0, 37.2, W // 2, 975, "center", "wipe", "bc"))
O(Text([("ಕುಪ್ಪಳ್ಳಿ  ·  ಕವಿಶೈಲ", "sansb", 44, GOLD)], 31.2, 37.2, W // 2, 1050, "center", "rise", "bc"))
O(Text([("ಚಿತ್ರ: ಗೌತಮ್ ಅಪ್ಪಿ", "sans", 20, CREAM)], 33.6, 37.2, 1880, 40, "right", "rise", "tr"))

# 0:37-0:45  Sir M. Visvesvaraya and the Bhadravati steel works
S(Collage("u-visvesvaraya", 37.0, 41.6, [Item("u-visvesvaraya", 37.0, 620, 540, 640, 880, -2, (10, -15), (1.0, 1.05), (-100, 0))], bgdim=.6))
visl = Fill("visl", 41.2, MAP_AT + .9, (1.0, 1.12), (.5, .5), (.5, .32)); S(visl)
L(Sweep(41.3, 1.0)); L(Leak(37, 45.2, .18, .7))
O(Grad("right", 37.4, 41.4))
O(Text([("ಸರ್ ಎಂ.", "serif2", 60, GOLD), ("ವಿಶ್ವೇಶ್ವರಯ್ಯ", "serif", 104, WHITE)], 37.6, 41.4, 1060, 380, anim="wipe", gap=0))
O(Grad("bottom", 41.4, 45.3))
O(Text([("ಭದ್ರಾವತಿ ಉಕ್ಕಿನ ಕಾರ್ಖಾನೆ  ·  1923", "sansb", 50, GOLD), ("ನಾಡು ಕಟ್ಟಿದ ಮಹನೀಯರ ನೆಲ", "serif", 84, WHITE)], 41.6, 45.3, W // 2, 1020, "center", "rise", "bc"))

# 0:45.5-1:18 (film time): the 3D map and the introduction are built below as intro_parts
sw_map = Sweep(MAP_AT, 1.0); L(sw_map)

# 1:38-2:08 (film time; main timeline 1:05-1:35)  The journey of "Raganna"
L(Sweep(65.0, 1.0))
S(Fill("stage1", 65.0, 75.4, (1.0, 1.1), (.5, .5), (.5, .4), dim=.55, xf=0))
TL = [(2009, "ಮೊದಲ ಬಾರಿಗೆ ಲೋಕಸಭೆಗೆ"), (2014, "ಶಿಕಾರಿಪುರ ಶಾಸಕ"), (2018, ""), (2019, ""), (2024, "ನಾಲ್ಕನೇ ಬಾರಿ ಸಂಸದ")]
tl_labels = [(text_img([(str(y), "serif", 56, GOLD)]), text_img([(s, "sans", 32, CREAM)]) if s else None) for y, s in TL]
def timeline(img, lt, D):
    a = clamp(lt / .4) * clamp((D - lt) / .5)
    x0, x1, y = 200, 1720, 640
    p = eio(lt / 4.0); d = ImageDraw.Draw(img); reach = p * 4
    d.rectangle((x0, y - 2, x0 + (x1 - x0) * p, y + 2), fill=GOLD + (int(220 * a),))
    for i, (yl, lb) in enumerate(tl_labels):
        xi = x0 + (x1 - x0) * i / 4
        if reach < i - 1e-6: continue
        e = clamp((reach - i) / .4) if i < 4 else clamp((lt - 3.6) / .6)
        r = 12 + 6 * (1 - e)
        d.ellipse((xi - r, y - r, xi + r, y + r), fill=SAFFRON + (int(255 * a),), outline=WHITE + (int(255 * a),), width=3)
        img.alpha_composite(alpha_mul(yl, a * e), (int(xi - yl.width / 2), y - 150))
        if lb: img.alpha_composite(alpha_mul(lb, a * e), (int(clamp(xi - lb.width / 2, 20, W - 20 - lb.width)), y + 18 + 46 * (i % 2)))
O(Fn(timeline, 65.6, 75.2))
O(big_counter(0, 778721, lambda v: inr(v), 71.0, 75.2, 700, 160, "ಮತಗಳು · 2024", dur=2.6))
O(Lotus3D(71.2, 75.2, 560, 240, 200))

S(Fill("covid1", 75.0, 78.7, (1.0, 1.1), (.5, .5), (.5, .45), focus=.35))
S(Fill("covid2", 78.3, 81.9, (1.04, 1.14), (.4, .5), (.6, .5)))
S(Fill("covid3", 81.5, 85.4, (1.0, 1.12), (.6, .5), (.4, .5)))
O(Grad("bottom", 75.4, 85.2))
O(Text([("ಸಂಕಷ್ಟದಲ್ಲಿ ಜನರ ಜೊತೆ", "serif", 84, WHITE)], 75.8, 85.2, 120, 930, anim="wipe", anchor="bl"))
O(Text([("1.74 ಲಕ್ಷ ಆಯುಷ್ಮಾನ್ ಕಾರ್ಡ್ ಉಚಿತ ವಿತರಣೆ", "sansb", 44, GOLD)], 77.4, 85.2, 120, 1010, anchor="bl"))

S(Fill("greet1", 85.0, 91.2, (1.0, 1.1), (.5, .5), (.5, .4), focus=.4))
# ನಮ್ಮ ‘ರಾಗಣ್ಣ’: a flash on the music hit, then the crowd pulls back and dims while he stays still, and comes in again
g2 = Parallax("greet2", 90.5, 95.6, (1.2, 1.23), (91.0, 92.8), (93.9, 95.0), dim=.55, blur=5.0, xf=.6, tr="flash"); S(g2)
L(Leak(85, 95.3, .26, .4)); L(Dust(85, 95.3, n=40, seed=5, k=.5))
O(Grad("bottom", 85.4, 90.2))
O(Text([("ಜನರ ಮನದಲ್ಲಿ ಒಬ್ಬರೇ…", "serif2", 70, WHITE)], 85.8, 90.2, W // 2, 1000, "center", "wipe", "bc"))
L(Burst(92.75, 1370, 430, k=1.15))
O(Raganna(g2, 91.0, (91.45, 91.9, 92.35), 95.1, 960, 430))      # Kannada in both films; ನಮ್ಮ and each akshara land on a piano note
if LANG == "en": O(Text([("Our ‘Raganna’", "serif2", 52, CREAM)], 93.0, 94.9, 1360, 650, "center", "rise", "tc"))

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

CHAPTERS = [
    ("ರಸ್ತೆ ಮತ್ತು ಸೇತುವೆಗಳು", [("card", "sigandur"), ("card", "gadkari"), ("fill", "jogreview")],
     (0, 2.25, lambda v: f"{v:.2f} ಕಿ.ಮೀ.", "ಸಿಗಂದೂರು ಕೇಬಲ್ ಸೇತುವೆ"),
     ["₹423.15 ಕೋಟಿ  ·  14 ಜುಲೈ 2025", "15 ಪ್ರಮುಖ ಕಾಮಗಾರಿಗಳು  ·  ಸುಮಾರು ₹8,846 ಕೋಟಿ"], ("ss", bridge)),
    ("ವಿಮಾನ ನಿಲ್ದಾಣ ಮತ್ತು ರೈಲು", [("fill", "air1"), ("card", "pmvisit"), ("fill", "vande"), ("card", "kumsi")],
     (8, 28, lambda v: f"{int(round(v))} ರೈಲುಗಳು", "2009ಕ್ಕೂ ಮೊದಲು 8–10 ರೈಲುಗಳು"),
     ["ರಾಷ್ಟ್ರಕವಿ ಕುವೆಂಪು ವಿಮಾನ ನಿಲ್ದಾಣ · 3.2 ಕಿ.ಮೀ. ರನ್‌ವೇ", "27 ಫೆಬ್ರವರಿ 2023 · ಪ್ರಧಾನ ಮಂತ್ರಿಗಳಿಂದ ಉದ್ಘಾಟನೆ", "ಅರಸಾಳು: ಮಾಲ್ಗುಡಿ ಮ್ಯೂಸಿಯಂ"], ("ss", plane)),
    ("ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಶಿವಮೊಗ್ಗ", [("card", "smartcity"), ("card", "station"), ("fill", "review")],
     (0, 73, lambda v: f"{int(round(v))} ಯೋಜನೆಗಳು", "ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಕಾಮಗಾರಿಗಳು"),
     ["ಸುಮಾರು ₹990 ಕೋಟಿ"], ("ss", grid)),
    ("ರೈತರಿಗೆ ನೀರಾವರಿ", [("fill", "dam"), ("card", "irrigsite"), ("card", "lamp")],
     (0, 500, lambda v: f"{int(round(v))}+ ಕೆರೆಗಳಿಗೆ", "ನೀರು ತುಂಬಿಸುವ ಯೋಜನೆ"),
     ["7 ಏತ ನೀರಾವರಿ ಯೋಜನೆಗಳು  ·  ₹1,403.71 ಕೋಟಿ"], ("ss", water)),
    ("ಶಿಕ್ಷಣ, ಆರೋಗ್ಯ, ಕ್ರೀಡೆ", [("fill", "medcol"), ("fill", "students"), ("card", "khelo")],
     (0, 204578, lambda v: inr(v), "ಜನರಿಗೆ ಆಯುಷ್ಮಾನ್ ಉಚಿತ ಚಿಕಿತ್ಸೆ"),
     ["787 ಎಕರೆ ಕೃಷಿ-ತೋಟಗಾರಿಕೆ ವಿಶ್ವವಿದ್ಯಾಲಯ", "100 ಹಾಸಿಗೆಗಳ ಇಎಸ್‌ಐ ಆಸ್ಪತ್ರೆ", "ಖೇಲೋ ಇಂಡಿಯಾ ಒಳಾಂಗಣ ಕ್ರೀಡಾಂಗಣಗಳು · ₹3.5 ಕೋಟಿ"], ("ss", three)),
    ("ಪ್ರವಾಸೋದ್ಯಮ", [("fill", "jogplan"), ("fill", "gaur"), ("fill", "lioness")],
     (0, 81, lambda v: f"₹{int(round(v))} ಕೋಟಿ", "ಜೋಗ ಜಲಪಾತ ಅಭಿವೃದ್ಧಿ"),
     ["ತ್ಯಾವರೆಕೊಪ್ಪ ಕಾಡೆಮ್ಮೆ ಸಫಾರಿ", "ಕೊಡಚಾದ್ರಿ–ಕೊಲ್ಲೂರು 3.8 ಕಿ.ಮೀ. ಕೇಬಲ್ ಕಾರ್ (ಪ್ರಸ್ತಾವ)"], ("ss", route)),
    ("ಬೈಂದೂರಿನ ಮೀನುಗಾರರಿಗೆ", [("fill", "u-coast"), ("trio", ("harbour1", "harbour2", "fishroad"))],
     (0, 501, lambda v: f"₹{int(round(v))} ಕೋಟಿ", "ಬೈಂದೂರು ಕರಾವಳಿಯ ಬಂದರು ಯೋಜನೆಗಳು"),
     ["ಗಂಗೊಳ್ಳಿ ಕರಾವಳಿ ಬರ್ತ್ (ಸಾಗರಮಾಲಾ)", "ಬೈಂದೂರು–ನಾಗೋಡಿ ಹೆದ್ದಾರಿ (ರಾ.ಹೆ.-766ಸಿ)"], ("full", waves)),
    ("ಸಾರ್ವಜನಿಕ ಸೇವೆಗಳು", [("fill", "raf2"), ("card", "akash"), ("fill", "covid3")],
     (0, 50000, lambda v: inr(v) + "+", "ಸ್ಥಳೀಯವಾಗಿ ವಿತರಿಸಿದ ಪಾಸ್‌ಪೋರ್ಟ್‌ಗಳು"),
     [], ("full", services)),
]

T = 95.0
for k, (title, pics, big, lines, anim) in enumerate(CHAPTERS):
    t_end = T + 22.5
    # title card: first photo, blurred and dark, with the chapter title written on
    first = pics[0][1]
    S(Fill(first, T - .3, T + 3.4, (1.1, 1.16), (.5, .5), (.5, .5), blur=40, dim=.55, xf=.6))
    L(Sweep(T + .1, 1.0))
    O(Fn(big_number(f"{k + 1:02d}"), T - .2, T + 3.2))
    O(Lotus3D(T + .1, T + 3.2, W // 2, 310, 230))
    O(Text([(f"{k + 1:02d}  /  08", "sansb", 38, GOLD)], T + .2, T + 3.2, W // 2, 420, "center", "rise", "tc"))
    O(Text([(title, "serif", 104, WHITE)], T + .4, T + 3.2, W // 2, 540, "center", "wipe", "cc"))
    O(Fn(centre_lines(640, 520), T + .6, T + 3.2))
    # photos
    t0 = T + 3.0; seg = (t_end - t0) / len(pics)
    for i, (mode, n) in enumerate(pics):
        a, b = t0 + i * seg, t0 + (i + 1) * seg + .5
        if mode == "fill":
            S(Fill(n, a, b, (1.0, 1.18), (.65 if i % 2 else .35, .5), (.35 if i % 2 else .65, .45), focus=.35, xf=.8))
        elif mode == "trio":   # small photos stay near their own size (sharp), laid out like prints
            its = [Item(m_, a + .15 + j * .5, x, y, round(photo(m_).width * 1.1), round(photo(m_).height * 1.1), r, (-16, -8), (1.0, 1.03), (0, 60))
                   for j, (m_, (x, y, r)) in enumerate(zip(n, ((1235, 330, -3), (1640, 565, 2), (1255, 800, -1))))]
            S(Collage(n[0], a, b, its, bgdim=.6))
        elif anim[1] is services:   # the services list fills the top left, so the print sits below it on the right
            S(Collage(n, a, b, [Item(n, a, 1440, 760, 820, 470, (-2, 2, -1)[i % 3], (-30, -10))], bgdim=.6))
        else:
            S(Collage(n, a, b, [Item(n, a, 1330, 520, 1000, 780, (-2, 2, -1)[i % 3], (-30, -10))], bgdim=.6))
    # facts panel on the left
    O(Grad("left", T + 3.2, t_end))
    _py = 560 if anim[1] is not services else 610
    _pw = max([820] + [text_img([(ln, "sans", 36, CREAM)]).width + 40 for ln in lines] + [text_img([(big[3], "sansb", 44, CREAM)]).width + 40])
    O(Glass((80, _py - 50, 80 + _pw, _py + (250 + 54 * len(lines) + 20 if lines else 240)), T + 3.6, t_end))
    O(Text([(f"{k + 1:02d}  ·  {title}", "sansb", 30, GOLD)], T + 3.4, t_end, 120, 70))
    v0, v1, fmt, cap = big
    py = 560 if anim[1] is not services else 610
    O(big_counter(v0, v1, fmt, T + 4.0, t_end, 120, py, cap))
    for j, ln in enumerate(lines):
        O(Text([(ln, "sans", 36, CREAM)], T + 5.4 + j * .6, t_end, 120, py + 250 + j * 54))
    if anim[0] == "ss": O(Fn(ss_layer(anim[1], (120, 150, 1100, 450)), T + 4.4, t_end))
    else: O(Fn(anim[1], T + 4.4, t_end))
    T = t_end

# 5:08-5:23 (film time)  closing montage, one photo per second
L(Sweep(275.0, 1.0))
MONT = ["sigandur", "air1", "pmvisit", "loksabha", "vande", "dam", "medcol", "portrait3", "u-jog", "kumsi", "raf2", "stage1", "schoolwalk", "rally", "greet1"]
for i, n in enumerate(MONT):
    a = 275.0 + i
    if n in ("sigandur", "loksabha", "portrait3"):
        S(Collage(n, a, a + 1.2, [Item(n, a, 960, 540, 1300, 900, 0, (0, -10), (1.0, 1.05), (0, 0))], xf=.3, tr=("whip", "flash", "zoomblur", "iris")[i % 4]))
    else:
        S(Fill(n, a, a + 1.2, (1.0, 1.1), (.45, .5), (.55, .5), focus=.35, xf=.3, tr=("whip", "flash", "zoomblur", "iris")[i % 4]))
L(Leak(275, 290, .2, .5))

# 5:23-5:33 (film time)  final portrait and thanks
S(Collage("portrait2", 290.0, 300.0, [Item("portrait2", 290.0, 600, 540, 640, 900, 0, (0, -20), (1.0, 1.05), (-80, 0))], xf=.6, bgdim=.68))
L(Sweep(290.1, 1.0)); L(Dust(290, 300, n=50, seed=11, k=.55))
O(Grad("right", 290.4, 300))
O(Lotus3D(290.6, 300, 1180, 205, 240))
O(Text([("ಶಿವಮೊಗ್ಗದ ಜನತೆಗೆ", "serif2", 66, GOLD), ("ಹೃತ್ಪೂರ್ವಕ", "serif", 100, WHITE), ("ಧನ್ಯವಾದಗಳು", "serif", 100, WHITE)], 290.8, 300, 1040, 300, anim="wipe", gap=0))
O(gold_line(1044, 720, 420, 292.6, 300))
O(Text([("ನಿಮ್ಮ ಸೇವೆಯಲ್ಲಿ — ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ", "sansb", 42, CREAM)], 293.2, 300, 1040, 750))


# 1:18-1:38 (film time)  Rashtriya Swayamsevak Sangh: Sankalp and Nishtha  [website: RSS section]
L(Dust(0, 300, n=28, seed=21, k=.28))
main = (shots, overlays, lights)
shots, overlays, lights = [], [], []
S, O, L = shots.append, overlays.append, lights.append
A = INS_AT
S(Fill("rss-01-path-sanchalan", A, A + 5.4, (1.0, 1.12), (.4, .5), (.6, .45), focus=.4, xf=0))
r2 = Fill("rss-02-shakha-seated", A + 5.0, A + 10.4, (1.04, 1.14), (.6, .5), (.4, .5), focus=.4); S(r2)
S(Fill("rss-03-path-sanchalan-march", A + 10.0, A + 15.4, (1.0, 1.12), (.5, .55), (.5, .4), focus=.4))
S(Fill("rss-04-path-sanchalan-procession", A + 15.0, A + 20.0, (1.02, 1.14), (.4, .5), (.6, .5), focus=.4))
L(Sweep(A, 1.0)); L(Sweep(A + INS, 1.0)); L(Dust(A, A + 20, n=30, seed=4, k=.35)); L(Leak(A, A + 20, .18, .35))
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
O(Fn(map_labels, MAP_AT, 57.55)); O(Fn(district_labels, MAP_AT, 57.55))   # gone before the flash brings in the portrait
O(Fn(map_title, 46.1, 56.4))
O(Fn(map_count(50.2), 50.2, 56.4))
O(Text([("ಶಿವಮೊಗ್ಗ ಜಿಲ್ಲೆಯ ಏಳು", "sansb", 38, GOLD)], 53.9, 56.4, 112, 500))
O(Text([("ಮತ್ತು ಉಡುಪಿ ಜಿಲ್ಲೆಯ ಬೈಂದೂರು", "sansb", 38, CREAM)], 54.6, 56.4, 112, 556))
O(Grad("bottom", 55.7, 57.9))
O(Text([("ಎರಡು ಜಿಲ್ಲೆಗಳ ಎಂಟು ವಿಧಾನಸಭಾ ಕ್ಷೇತ್ರಗಳು ಸೇರಿ", "sans", 40, CREAM)], 55.9, 57.6, W // 2, 905, "center", "rise", "bc"))
O(Text([("ಒಂದು ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ", "serif", 96, WHITE)], 56.2, 57.6, W // 2, 1045, "center", "wipe", "bc"))

# B Y Raghavendra: his name behind him, "from this land, for this land"
L(Sweep(57.6, 1.0)); L(Leak(57.6, 63.2, .2, .35))
p1 = Fill("portrait1", 57.3, 63.4, (1.0, 1.07), (.5, .2), (.5, .3), focus=.0, dim=.42, xf=.6, tr="flash"); S(p1)
O(Grad("bottom", 57.8, 63.2)); O(Grad("left", 59.3, 63.2))
O(Depth(p1, "ರಾಘವೇಂದ್ರ", "serif", 330, SAFFRON, 57.8, 63.2, 960, 400, alpha=.96, pop=.05))
O(Text([("ಬಿ. ವೈ.", "serif", 96, WHITE)], 58.4, 63.2, 140, 120, anim="wipe"))
BIG = 80 if LANG == "kn" else 56      # "from this land, for this land": a stack on the dark left of the portrait
O(Text([("ಈ ಸಮೃದ್ಧ ಮಲೆನಾಡಿನ", "serif2", 46, GOLD)], 59.6, 63.2, 100, 610))
O(Text([("ನೆಲದಿಂದ,", "serif", BIG, WHITE), ("ಈ ನೆಲಕ್ಕಾಗಿ", "serif", BIG, WHITE)], 60.1, 63.2, 100, 686, anim="wipe", gap=0))

# the card: pencil-sketch lotus, name, birth, MP, four Lok Sabha terms
L(Sweep(63.0, 1.0))
S(Collage("portrait1", 62.8, 69.6, [Item("portrait1", 62.8, 600, 540, 640, 900, 0, (0, -20), (1.0, 1.06), (-80, 0))], bgdim=.65, tr="stretch"))
O(Grad("right", 63.1, 69.0))
O(Lotus3D(63.2, 69.0, 1250, 262, 250))
O(Text([("ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ", "serif", 100, WHITE)], 63.5, 69.0, 1020, 400, anim="wipe"))
O(gold_line(1024, 560, 420, 64.1, 69.0))
O(Text([("ಜನನ: 16 ಆಗಸ್ಟ್ 1973, ಶಿಕಾರಿಪುರ", "sans", 44, CREAM)], 64.4, 69.0, 1020, 600))
O(Text([("ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ಸಂಸದರು", "sansb", 40, GOLD)], 65.0, 69.0, 1020, 670))
O(Fn(ss_layer(word_row(["15ನೇ", "16ನೇ", "17ನೇ", "18ನೇ ಲೋಕಸಭೆ"], 40, .7, idx=False), (1020, 735, 1900, 865)), 65.6, 69.0))

# in his father's footsteps
S(Fill("temple", 68.6, 74.3, (1.0, 1.1), (.5, .4), (.5, .5), focus=.3))
S(Fill("partymeet", 73.4, 78.4, (1.02, 1.12), (.3, .5), (.5, .5), focus=.3))
O(Grad("bottom", 69.0, 78.0))
O(Text([("ತಂದೆ ಶ್ರೀ ಬಿ. ಎಸ್. ಯಡಿಯೂರಪ್ಪ ಅವರ ಹಾದಿಯಲ್ಲಿ", "serif2", 60, WHITE)], 69.4, 78.0, 120, 900, anim="wipe", anchor="bl"))
O(Text([("1993  ·  ಕುವೆಂಪು ವಿಶ್ವವಿದ್ಯಾಲಯ ಸೆನೆಟ್", "sans", 40, GOLD)], 71.2, 78.0, 120, 960, anchor="bl"))
O(Text([("2007  ·  ಶಿಕಾರಿಪುರ ಪುರಸಭೆ", "sans", 40, GOLD)], 73.0, 78.0, 120, 1020, anchor="bl"))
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
    if kind == "zoom":       # push through: old grows and fades, new settles from slightly larger
        e = eio(a); return Image.blend(scale_center(prev, 1 + .14 * e), scale_center(new, 1.14 - .14 * e), smooth(a))
    if kind == "slide":      # parallax push with a gold seam
        e = eio(a); out = Image.new("RGB", (W, H)); xn = round(W * (1 - e))
        out.paste(prev, (round(-W * .35 * e), 0)); out.paste(new, (xn, 0))
        ImageDraw.Draw(out).rectangle((xn - 3, 0, xn + 3, H), fill=GOLD); return out
    if kind == "wipe":       # diagonal reveal with a glowing edge
        e = eio(a); d = diag(); edge = -.08 + 1.16 * e
        m = np.clip((edge - d) / .05, 0, 1)[..., None]
        out = np.asarray(prev, np.float32) * (1 - m) + np.asarray(new, np.float32) * m
        out += np.exp(-((d - edge) / .012) ** 2)[..., None] * np.array((255, 190, 90), np.float32) * .8
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "stretch":    # old shot stretches out sideways and burns away, the new one snaps in from a stretch
        src, k = (prev, eio(a / .5)) if a < .5 else (new, eio((1 - a) / .5))
        sx, sy = 1 + 1.8 * k * k, 1 - .1 * k
        out = src.transform((W, H), Image.AFFINE, (1 / sx, 0, W / 2 - W / 2 / sx, 0, 1 / sy, H / 2 - H / 2 / sy), Image.BILINEAR)
        if k > .05: bl = 1 + 24 * k; out = out.resize((max(8, int(W / bl)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
        o = np.asarray(out, np.float32); o = o + (255 - o) * (.45 * k * k)
        return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
    if kind == "cube":       # 3D cube turn: the old shot is one face, the new shot the next
        return cube_turn(prev, new, eio(a))
    if kind == "whip":       # fast pan with motion blur
        e = eio(a); b = math.sin(math.pi * a); out = Image.new("RGB", (W, H))
        out.paste(prev, (round(-W * e), 0)); out.paste(new, (round(W * (1 - e)), 0))
        if b > .05:
            k = 1 + 60 * b; out = out.resize((max(8, int(W / k)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
        return out
    if kind == "zoomblur":   # rush into the old shot, burst of light, settle into the new one
        src, u = (prev, a / .5) if a < .5 else (new, (1 - a) / .5)
        u = eio(clamp(u)); layers = [scale_center(src, 1 + .35 * u * k) for k in (0, .33, .66, 1)]
        out = np.mean([np.asarray(l, np.float32) for l in layers], 0)
        out += 255 * .55 * math.sin(math.pi * a) ** 2
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "iris":       # circle opens from the centre with a gold ring
        e = eio(a); r = e * 1150; dd = dist()
        m = np.clip((r - dd) / 18, 0, 1)[..., None]
        out = np.asarray(prev, np.float32) * (1 - m) + np.asarray(new, np.float32) * m
        out += np.exp(-((dd - r) / 7) ** 2)[..., None] * np.array((255, 196, 90), np.float32) * .95 * (1 - e * .6)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if kind == "strips":     # six panels drop in one after another
        out = prev.copy(); n = 6; sw = W // n + 1; d = ImageDraw.Draw(out)
        for i in range(n):
            e = eio(clamp((a - i * .07) / .6)); yo = round(-H * (1 - e))
            if e <= 0: continue
            out.paste(new.crop((i * sw, 0, min(W, (i + 1) * sw), H)), (i * sw, yo))
            if e < 1: d.rectangle((i * sw, yo + H - 4, (i + 1) * sw, yo + H), fill=GOLD)
        return out
    if kind == "flash":      # warm light burn
        if a < .5:
            k = smooth(a / .5); out = np.asarray(scale_center(prev, 1 + .05 * k), np.float32)
        else:
            k = 1 - smooth((a - .5) / .5); out = np.asarray(scale_center(new, 1 + .05 * k), np.float32)
        out = out + (np.array((255, 236, 200), np.float32) - out) * (k * .92)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    return Image.blend(prev, new, smooth(a))

@functools.lru_cache(None)
def studio():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / W) ** 2 + ((y - H * .45) / H) ** 2)
    g = np.clip(1 - r * 1.6, 0, 1)[..., None]
    return Image.fromarray((np.array((10, 9, 8), np.float32) + g * np.array((58, 44, 30), np.float32)).astype(np.uint8))


@functools.lru_cache(None)
def _white():
    return Image.new("L", (W, H), 255)


def cube_turn(prev, new, e):
    th = -math.radians(90 * e); Dc = 2600.0; c = W / 2
    pull = 1 + .55 * math.sin(math.pi * e)            # camera pulls back mid-turn so the whole cube is seen
    def proj(x, y, z):
        x2 = x * math.cos(th) - (z - c) * math.sin(th); z2 = c + x * math.sin(th) + (z - c) * math.cos(th)
        k = Dc / (Dc * pull + z2); return (W / 2 + x2 * k, H / 2 + y * k)
    out = studio().copy()
    if e > .02 and e < .98:
        k = math.sin(math.pi * e); bot = H / 2 + (H / 2) * Dc / (Dc * pull + W * .5 * abs(math.sin(th)))
        sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse((W * .18, bot - 30, W * .82, bot + 60), fill=int(200 * k))
        out.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(40)))
    faces = [(new, [(-W / 2, -H / 2, 0), (W / 2, -H / 2, 0), (W / 2, H / 2, 0), (-W / 2, H / 2, 0)], 0),
             (prev, [(-W / 2, -H / 2, 0), (W / 2, -H / 2, 0), (W / 2, H / 2, 0), (-W / 2, H / 2, 0)], 1)]
    # the new shot sits on the cube's right-hand face: x = +W/2, z from 0 to W
    rf = [(W / 2, -H / 2, 0), (W / 2, -H / 2, W), (W / 2, H / 2, W), (W / 2, H / 2, 0)]
    for im, pts, shade in ((prev, faces[1][1], math.cos(th)), (new, rf, abs(math.sin(th)))):
        dst = [proj(*p) for p in pts]
        if dst[1][0] - dst[0][0] < 2: continue          # face turned away from the camera
        try: co = persp_coeffs(dst, [(0, 0), (W, 0), (W, H), (0, H)])
        except np.linalg.LinAlgError: continue
        face = im.transform((W, H), Image.PERSPECTIVE, tuple(co), Image.BILINEAR)
        mask = _white().transform((W, H), Image.PERSPECTIVE, tuple(co), Image.BILINEAR)
        face = Image.blend(Image.new("RGB", (W, H)), face, .45 + .55 * max(0, shade))
        out.paste(face, (0, 0), mask)
    return out


def render(f):
    t = f / FPS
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
    arr = np.asarray(img, np.float32) * vignette()
    for l in lights: l.light(arr, t)
    if t > 298.6: arr *= clamp((300 - t) / 1.4)   # fade to black
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    for o in overlays: o.draw(img, t)
    if t > 298.6:
        img = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H)), 1 - clamp((300 - t) / 1.4))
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
