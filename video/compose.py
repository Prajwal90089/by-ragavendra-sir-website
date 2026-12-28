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
TOTAL = 320 * FPS
INS_AT, INS = 65.0, 20.0     # RSS section inserted at 1:05 (film time), 20 s long
OUT = V + "frames/"

GOLD = (242, 179, 61); SAFFRON = (229, 115, 27); CREAM = (250, 242, 228); WHITE = (255, 255, 255)
FONTS = {"serif": "NotoSerifKannada-ExtraBold.ttf", "serif2": "NotoSerifKannada-SemiBold.ttf",
         "sans": "NotoSansKannada-Medium.ttf", "sansb": "NotoSansKannada-Bold.ttf"}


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


def kb(name, u, z0, z1, p0, p1, focus=0.5, blur=0, dim=0.0):
    """Ken Burns: slow zoom and pan across a cover-cropped photo."""
    src = cover(name, CW, CH, focus, blur, dim)
    z = lerp(z0, z1, eio(u)); px = lerp(p0[0], p1[0], u); py = lerp(p0[1], p1[1], u)
    vw, vh = CW / z, CH / z
    x0, y0 = (CW - vw) * px, (CH - vh) * py
    return src.transform((W, H), Image.AFFINE, (vw / W, 0, x0, 0, vh / H, y0), Image.BILINEAR)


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
TR_CYCLE = ["zoom", "slide", "wipe", "fade", "zoom", "wipe", "slide"]
_tr_i = [0]
class Shot:
    xf = 0.6
    def __init__(self, t0, t1, xf=0.6, tr=None):
        self.t0, self.t1, self.xf = t0, t1, xf
        if tr is None: tr = TR_CYCLE[_tr_i[0] % len(TR_CYCLE)]; _tr_i[0] += 1
        self.tr = tr
    def u(self, t): return clamp((t - self.t0) / (self.t1 - self.t0))


class Fill(Shot):
    def __init__(self, name, t0, t1, z=(1.0, 1.12), p0=(.5, .5), p1=(.5, .5), focus=.5, dim=0.0, xf=.6, blur=0):
        super().__init__(t0, t1, xf); self.a = (name, z, p0, p1, focus, blur, dim)
    def render(self, t):
        n, z, p0, p1, f, b, d = self.a
        return kb(n, self.u(t), z[0], z[1], p0, p1, f, b, d)


class Item:
    """One framed photo in a collage: slides in, drifts (parallax), slowly grows."""
    def __init__(self, name, t_in, cx, cy, maxw, maxh, rot=0, drift=(0, 0), s=(1.0, 1.05), enter=(0, 70)):
        self.n, self.t_in, self.c, self.m, self.rot, self.drift, self.s, self.enter = name, t_in, (cx, cy), (maxw, maxh), rot, drift, s, enter


class Collage(Shot):
    def __init__(self, bg, t0, t1, items, xf=.6, bgdim=.55):
        super().__init__(t0, t1, xf); self.bg, self.items, self.bgdim = bg, items, bgdim
    def render(self, t):
        u = self.u(t)
        img = kb(self.bg, u, 1.04, 1.12, (.45, .5), (.55, .5), .5, 60, self.bgdim).convert("RGBA")
        for it in self.items:
            if t < it.t_in: continue
            e = eio((t - it.t_in) / 0.9)
            card = framed(it.n, it.m[0], it.m[1], it.rot)
            sc = lerp(it.s[0], it.s[1], u) * lerp(0.94, 1.0, e)
            cw, ch = round(card.width * sc), round(card.height * sc)
            c = card.resize((cw, ch), Image.BILINEAR)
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
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    boxes = [d0.textbbox((0, 0), s, font=font(k, z)) for s, k, z, c in lines]
    ws = [b[2] - b[0] for b in boxes]; hs = [round(z * 1.45) for s, k, z, c in lines]
    bw, bh = max(ws) + 60, sum(hs) + gap * (len(lines) - 1) + 60
    txt = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
    sh = Image.new("L", (bw, bh), 0); ds = ImageDraw.Draw(sh)
    y = 30
    for (s, k, z, c), w, h, b in zip(lines, ws, hs, boxes):
        x = 30 + (0 if align == "left" else (max(ws) - w) // 2 if align == "center" else max(ws) - w) - b[0]
        d.text((x, y), s, font=font(k, z), fill=c); ds.text((x, y + 3), s, font=font(k, z), fill=200)
        y += h + gap
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); out.paste(Image.new("RGBA", (bw, bh), (0, 0, 0, 210)), (0, 0), sh)
    out.alpha_composite(txt); return out


class Text:
    def __init__(self, lines, t0, t1, x, y, align="left", anim="rise", anchor="tl", gap=14):
        self.img = text_img(lines, align, gap); self.t0, self.t1, self.anim = t0, t1, anim
        self.bar = align == "left" and lines[0][2] <= 60
        w, h = self.img.size
        self.x = x - 30 if anchor[1] == "l" else x - w // 2 if anchor[1] == "c" else x - w + 30
        self.y = y - 30 if anchor[0] == "t" else y - h // 2 if anchor[0] == "c" else y - h + 30
    def alpha(self, t): return clamp((t - self.t0) / .6) * clamp((self.t1 - t) / .5)
    def draw(self, img, t):
        if not (self.t0 <= t < self.t1): return
        a = self.alpha(t); im = self.img; dy = 0
        if self.anim == "rise": dy = round(26 * (1 - eio((t - self.t0) / .8)))
        elif self.anim == "wipe":
            e = eio((t - self.t0) / 1.4); w = im.width
            edge = -0.25 * w + 1.5 * w * e
            ramp = np.clip((edge - np.arange(w)) / (0.25 * w), 0, 1)
            arr = np.array(im); arr[..., 3] = (arr[..., 3] * ramp[None, :]).astype(np.uint8)
            im = Image.fromarray(arr); a = clamp((self.t1 - t) / .5)
        img.alpha_composite(alpha_mul(im, a), (self.x, self.y + dy))
        if self.anim == "rise" and self.bar:
            hh = round((im.height - 60) * eio((t - self.t0 - .15) / .7))
            if hh > 2: ImageDraw.Draw(img).rectangle((self.x + 6, self.y + 34, self.x + 12, self.y + 34 + hh), fill=SAFFRON + (int(255 * a),))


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


def gold_line(x, y, w, t0, t1, th=4):
    def fn(img, lt, D):
        a = clamp((D - lt) / .5); L = int(w * eio(lt / 1.0))
        if L > 2: ImageDraw.Draw(img).rectangle((x, y, x + L, y + th), fill=GOLD + (int(255 * a),))
    return Fn(fn, t0, t1)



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


# ------------------------------------------------------------------ the film
shots, overlays, lights = [], [], []
S, O, L = shots.append, overlays.append, lights.append

# 0:00-0:18  3D opening (Blender): ಶಿವಮೊಗ್ಗ with Jog Falls inside, fly-through into the falls
S(Opening(0, 18.3, xf=0))
L(Dust(0, 12.5, n=60, k=.7))
O(Grad("bottom", 12.6, 18.2))
O(Text([("ಶರಾವತಿ 253 ಮೀಟರ್ ಧುಮುಕುವ", "sans", 46, CREAM), ("ಜೋಗ", "serif", 150, WHITE)], 12.8, 18.0, W // 2, 1010, "center", "wipe", "bc", 0))
O(gold_line(W // 2 - 160, 1030, 320, 13.4, 18.0))

# 0:18-0:27  Malenadu: nature montage
S(Fill("dam", 17.6, 21.4, (1.06, 1.18), (.3, .5), (.6, .45), xf=.8))
S(Fill("gaur", 21.0, 24.4, (1.0, 1.14), (.6, .5), (.4, .45)))
S(Collage("u-coast", 24.0, 27.6, [Item("u-coast", 24.0, 1300, 540, 800, 900, -2, (-30, -10))]))
L(Leak(17.6, 27.5, .2)); L(Dust(17.6, 45.2, n=34, seed=9, k=.4))
O(Grad("left", 18.2, 27.4))
O(Text([("ಮಲೆನಾಡಿನ", "serif2", 64, GOLD), ("ಹೆಬ್ಬಾಗಿಲು", "serif", 128, WHITE)], 18.6, 27.3, 120, 360, anim="wipe", gap=0))
O(gold_line(124, 700, 380, 19.6, 27.3))
O(Text([("ಹಸಿರು, ನದಿ, ಕಡಲು —", "sans", 42, CREAM), ("ಪ್ರಕೃತಿಯ ತವರು", "sans", 42, CREAM)], 20.2, 27.3, 120, 730))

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
S(Fill("visl", 41.2, 45.5, (1.0, 1.14), (.5, .6), (.5, .4)))
L(Sweep(41.3, 1.0)); L(Leak(37, 45.2, .18, .7))
O(Grad("right", 37.4, 41.4))
O(Text([("ಸರ್ ಎಂ.", "serif2", 60, GOLD), ("ವಿಶ್ವೇಶ್ವರಯ್ಯ", "serif", 104, WHITE)], 37.6, 41.4, 1060, 380, anim="wipe", gap=0))
O(Grad("bottom", 41.4, 45.3))
O(Text([("ಭದ್ರಾವತಿ ಉಕ್ಕಿನ ಕಾರ್ಖಾನೆ  ·  1923", "sansb", 50, GOLD), ("ನಾಡು ಕಟ್ಟಿದ ಮಹನೀಯರ ನೆಲ", "serif", 84, WHITE)], 41.6, 45.3, W // 2, 1020, "center", "rise", "bc"))

# 0:45-1:35  The journey of "Raganna"
L(Sweep(45.0, 1.0))
S(Collage("portrait1", 44.8, 55.4, [Item("portrait1", 44.8, 600, 540, 640, 900, 0, (0, -20), (1.0, 1.06), (-80, 0))], bgdim=.65))
O(Grad("right", 45.2, 55.2))
O(Sprite(lotus(150), 45.4, 55.2, 1250, 300))
O(Text([("ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ", "serif", 100, WHITE)], 45.8, 55.2, 1020, 400, anim="wipe"))
O(Text([("ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರದ ಸಂಸದರು", "sansb", 40, GOLD)], 48.2, 55.2, 1020, 670))
O(gold_line(1024, 560, 420, 46.8, 55.2))
O(Text([("ಜನನ: 16 ಆಗಸ್ಟ್ 1973, ಶಿಕಾರಿಪುರ", "sans", 44, CREAM)], 47.4, 55.2, 1020, 600))

S(Fill("temple", 55.0, 60.4, (1.0, 1.1), (.5, .4), (.5, .5), focus=.3))
S(Fill("withbsy", 60.0, 65.4, (1.02, 1.12), (.4, .5), (.6, .5), focus=.3))
O(Grad("bottom", 55.4, 65.2))
O(Text([("ತಂದೆ ಶ್ರೀ ಬಿ. ಎಸ್. ಯಡಿಯೂರಪ್ಪ ಅವರ ಹಾದಿಯಲ್ಲಿ", "serif2", 60, WHITE)], 55.8, 65.2, 120, 900, anim="wipe", anchor="bl"))
O(Text([("1993  ·  ಕುವೆಂಪು ವಿಶ್ವವಿದ್ಯಾಲಯ ಸೆನೆಟ್", "sans", 40, GOLD)], 57.6, 65.2, 120, 960, anchor="bl"))
O(Text([("2007  ·  ಶಿಕಾರಿಪುರ ಪುರಸಭೆ", "sans", 40, GOLD)], 59.4, 65.2, 120, 1020, anchor="bl"))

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
        if lb: img.alpha_composite(alpha_mul(lb, a * e), (int(xi - lb.width / 2), y + 18))
O(Fn(timeline, 65.6, 75.2))
O(big_counter(0, 778721, lambda v: inr(v), 71.0, 75.2, 700, 160, "ಮತಗಳು · 2024", dur=2.6))
O(Sprite(lotus(120), 71.2, 75.2, 560, 250))

S(Fill("covid1", 75.0, 78.7, (1.0, 1.1), (.5, .5), (.5, .45), focus=.35))
S(Fill("covid2", 78.3, 81.9, (1.04, 1.14), (.4, .5), (.6, .5)))
S(Fill("covid3", 81.5, 85.4, (1.0, 1.12), (.6, .5), (.4, .5)))
O(Grad("bottom", 75.4, 85.2))
O(Text([("ಸಂಕಷ್ಟದಲ್ಲಿ ಜನರ ಜೊತೆ", "serif", 84, WHITE)], 75.8, 85.2, 120, 930, anim="wipe", anchor="bl"))
O(Text([("1.74 ಲಕ್ಷ ಆಯುಷ್ಮಾನ್ ಕಾರ್ಡ್ ಉಚಿತ ವಿತರಣೆ", "sansb", 44, GOLD)], 77.4, 85.2, 120, 1010, anchor="bl"))

S(Fill("greet1", 85.0, 90.4, (1.0, 1.1), (.5, .5), (.5, .4), focus=.4))
S(Fill("greet2", 90.0, 95.6, (1.0, 1.14), (.5, .5), (.5, .45)))
L(Leak(85, 95.3, .26, .4)); L(Dust(85, 95.3, n=40, seed=5, k=.5))
O(Grad("bottom", 85.4, 90.2))
O(Text([("ಜನರ ಮನದಲ್ಲಿ ಒಬ್ಬರೇ…", "serif2", 70, WHITE)], 85.8, 90.2, W // 2, 1000, "center", "wipe", "bc"))
O(Grad("all", 90.4, 95.3))
O(Text([("ನಮ್ಮ", "serif2", 72, GOLD), ("‘ರಾಗಣ್ಣ’", "serif", 170, WHITE)], 90.8, 95.3, W // 2, H // 2, "center", "wipe", "cc", 0))

# 1:35-4:35  Eight development chapters, 22.5 s each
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
        d.rounded_rectangle((x, y, x + 38 * s, y + 32 * s), 5 * s, fill=(GOLD if i % 5 else SAFFRON) + (230,))

def water(d, lt, D, s):
    p = eio(lt / 3.6); x0, x1, y = 20 * s, 560 * s, 140 * s
    d.line((x0, y, x1, y), fill=WHITE + (90,), width=8 * s); d.line((x0, y, lerp(x0, x1, p), y), fill=(90, 190, 255, 255), width=8 * s)
    for i in range(8):
        cx = lerp(x0, x1, (i + .5) / 8); full = p * 8 > i + .5
        d.line((cx, y, cx, y + 60 * s), fill=((90, 190, 255, 255) if full else WHITE + (90,)), width=3 * s)
        d.ellipse((cx - 22 * s, y + 60 * s, cx + 22 * s, y + 104 * s), fill=((90, 190, 255, 255) if full else (0, 0, 0, 0)), outline=WHITE + (200,), width=3 * s)

def three(d, lt, D, s):
    for i, w in enumerate(["ಶಿಕ್ಷಣ", "ಆರೋಗ್ಯ", "ಕ್ರೀಡೆ"]):
        on = lt > .6 + i * .9; x = (10 + i * 190) * s
        d.rounded_rectangle((x, 60 * s, x + 170 * s, 140 * s), 40 * s, fill=(SAFFRON + (255,)) if on else (0, 0, 0, 90), outline=GOLD + (255,), width=3 * s)
        d.text((x + 85 * s, 100 * s), w, font=font("sansb", 34 * s), fill=WHITE, anchor="mm")

def route(d, lt, D, s):
    p = eio(lt / 3.2); a = (60 * s, 240 * s); b = (480 * s, 40 * s)
    pts = [(lerp(a[0], b[0], k / 40), lerp(a[1], b[1], k / 40) - 60 * s * math.sin(k / 40 * math.pi)) for k in range(41)]
    n = max(2, int(41 * p))
    for i in range(0, n - 1, 2): d.line(pts[i:i + 2], fill=GOLD + (255,), width=5 * s)
    for (x, y), lab, on in ((a, "ಕೊಲ್ಲೂರು", True), (b, "ಕೊಡಚಾದ್ರಿ", p > .97)):
        if on:
            d.ellipse((x - 12 * s, y - 12 * s, x + 12 * s, y + 12 * s), fill=SAFFRON + (255,), outline=WHITE + (255,), width=3 * s)
            d.text((x + 22 * s, y), lab, font=font("sansb", 30 * s), fill=WHITE, anchor="lm")

def waves(img, lt, D):
    d = ImageDraw.Draw(img); a = int(200 * clamp(lt / .6) * clamp((D - lt) / .5)); p = eio(lt / 2.5)
    for j, col in enumerate((GOLD, (90, 190, 255))):
        pts = [(x, 1040 - j * 18 + 10 * math.sin(x / 90 + lt * 2 + j)) for x in range(0, int(W * p) + 1, 8)]
        if len(pts) > 1: d.line(pts, fill=col + (a,), width=3)

SERV = ["ಆರ್‌ಎಎಫ್ 97ನೇ ಬೆಟಾಲಿಯನ್, ಭದ್ರಾವತಿ", "ಆಕಾಶವಾಣಿ ಭದ್ರಾವತಿ · 10 ಕಿ.ವ್ಯಾ. ಎಫ್‌ಎಂ", "ಭದ್ರಾವತಿಯಲ್ಲಿ 118 ಸಮುದಾಯ ಭವನ ಮಂಜೂರು", "ಸಂಸದರ ನಿಧಿಯಿಂದ 4 ಆಂಬ್ಯುಲೆನ್ಸ್"]
serv_img = [text_img([(s, "sansb", 34, WHITE)]) for s in SERV]
def services(img, lt, D):
    a = clamp((D - lt) / .5)
    for i, im in enumerate(serv_img):
        e = eio((lt - i * .7) / .7)
        if e <= 0: continue
        x = int(120 - 300 * (1 - e)); y = 150 + i * 104
        ImageDraw.Draw(img).rounded_rectangle((x, y, x + im.width - 20, y + 84), 14, fill=(10, 14, 12, int(170 * a * e)), outline=GOLD + (int(255 * a * e),), width=2)
        ImageDraw.Draw(img).rectangle((x, y, x + 8, y + 84), fill=SAFFRON + (int(255 * a * e),))
        img.alpha_composite(alpha_mul(im, a * e), (x - 6, y - 10))

CHAPTERS = [
    ("ರಸ್ತೆ ಮತ್ತು ಸೇತುವೆಗಳು", [("card", "sigandur"), ("fill", "gadkari"), ("fill", "jogreview")],
     (0, 2.25, lambda v: f"{v:.2f} ಕಿ.ಮೀ.", "ಸಿಗಂದೂರು ಕೇಬಲ್ ಸೇತುವೆ"),
     ["₹423.15 ಕೋಟಿ  ·  14 ಜುಲೈ 2025", "15 ಪ್ರಮುಖ ಕಾಮಗಾರಿಗಳು  ·  ₹8,846 ಕೋಟಿ"], ("ss", bridge)),
    ("ವಿಮಾನ ನಿಲ್ದಾಣ ಮತ್ತು ರೈಲು", [("fill", "air1"), ("fill", "vande"), ("card", "malgudi")],
     (8, 28, lambda v: f"{int(round(v))} ರೈಲುಗಳು", "2009ರಲ್ಲಿ 8–10 ರೈಲುಗಳು"),
     ["ರಾಷ್ಟ್ರಕವಿ ಕುವೆಂಪು ವಿಮಾನ ನಿಲ್ದಾಣ · 3.2 ಕಿ.ಮೀ. ರನ್‌ವೇ", "ಅರಸಾಳು: ಮಾಲ್ಗುಡಿ ಮ್ಯೂಸಿಯಂ"], ("ss", plane)),
    ("ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಶಿವಮೊಗ್ಗ", [("card", "smart"), ("fill", "station"), ("fill", "review")],
     (0, 73, lambda v: f"{int(round(v))} ಯೋಜನೆಗಳು", "ಸ್ಮಾರ್ಟ್ ಸಿಟಿ ಕಾಮಗಾರಿಗಳು"),
     ["ಸುಮಾರು ₹990 ಕೋಟಿ"], ("ss", grid)),
    ("ರೈತರಿಗೆ ನೀರಾವರಿ", [("fill", "dam"), ("card", "irrig")],
     (0, 500, lambda v: f"{int(round(v))}+ ಕೆರೆಗಳಿಗೆ", "ನೀರು ತುಂಬಿಸುವ ಯೋಜನೆ"),
     ["7 ಏತ ನೀರಾವರಿ ಯೋಜನೆ  ·  ₹1,403.71 ಕೋಟಿ"], ("ss", water)),
    ("ಶಿಕ್ಷಣ, ಆರೋಗ್ಯ, ಕ್ರೀಡೆ", [("fill", "medcol"), ("fill", "students"), ("card", "sports")],
     (0, 204578, lambda v: inr(v), "ಜನರಿಗೆ ಆಯುಷ್ಮಾನ್ ಉಚಿತ ಚಿಕಿತ್ಸೆ"),
     ["787 ಎಕರೆ ಕೃಷಿ-ತೋಟಗಾರಿಕೆ ವಿಶ್ವವಿದ್ಯಾಲಯ", "100 ಹಾಸಿಗೆಯ ಇಎಸ್‌ಐ ಆಸ್ಪತ್ರೆ"], ("ss", three)),
    ("ಪ್ರವಾಸೋದ್ಯಮ", [("fill", "jogplan"), ("fill", "gaur"), ("fill", "lioness")],
     (0, 81, lambda v: f"₹{int(round(v))} ಕೋಟಿ", "ಜೋಗ ಜಲಪಾತ ಅಭಿವೃದ್ಧಿ"),
     ["ತ್ಯಾವರೆಕೊಪ್ಪ ಕಾಟಿ ಸಫಾರಿ", "ಕೊಡಚಾದ್ರಿ–ಕೊಲ್ಲೂರು 3.8 ಕಿ.ಮೀ. ಕೇಬಲ್ ಕಾರ್ (ಪ್ರಸ್ತಾವ)"], ("ss", route)),
    ("ಬೈಂದೂರಿನ ಮೀನುಗಾರರಿಗೆ", [("card", "harbour1"), ("card", "harbour2"), ("card", "fishroad")],
     (0, 501, lambda v: f"₹{int(round(v))} ಕೋಟಿ", "ಬೈಂದೂರು ಕರಾವಳಿಯ ಬಂದರು ಯೋಜನೆಗಳು"),
     ["ಗಂಗೊಳ್ಳಿ ಕರಾವಳಿ ಬರ್ತ್ (ಸಾಗರಮಾಲಾ)", "ಬೈಂದೂರು–ನಾಗೋಡಿ ಹೆದ್ದಾರಿ (NH-766C)"], ("full", waves)),
    ("ಸಾರ್ವಜನಿಕ ಸೇವೆಗಳು", [("fill", "raf2"), ("fill", "akash"), ("fill", "covid3")],
     (0, 50000, lambda v: inr(v) + "+", "ಪಾಸ್‌ಪೋರ್ಟ್ ಸೇವಾ ಕೇಂದ್ರದಿಂದ ಪಾಸ್‌ಪೋರ್ಟ್"),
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
    O(Sprite(lotus(110), T + .1, T + 3.2, W // 2, 340))
    O(Text([(f"{k + 1:02d}  /  08", "sansb", 38, GOLD)], T + .2, T + 3.2, W // 2, 420, "center", "rise", "tc"))
    O(Text([(title, "serif", 104, WHITE)], T + .4, T + 3.2, W // 2, 540, "center", "wipe", "cc"))
    O(Fn(centre_lines(640, 520), T + .6, T + 3.2))
    # photos
    t0 = T + 3.0; seg = (t_end - t0) / len(pics)
    for i, (mode, n) in enumerate(pics):
        a, b = t0 + i * seg, t0 + (i + 1) * seg + .5
        if mode == "fill":
            S(Fill(n, a, b, (1.0, 1.18), (.65 if i % 2 else .35, .5), (.35 if i % 2 else .65, .45), focus=.35, xf=.8))
        else:
            S(Collage(n, a, b, [Item(n, a, 1250, 520, 1050, 800, (-2, 2, -1)[i % 3], (-30, -10))], bgdim=.6))
    # facts panel on the left
    O(Grad("left", T + 3.2, t_end))
    O(Text([(f"{k + 1:02d}  ·  {title}", "sansb", 30, GOLD)], T + 3.4, t_end, 120, 70))
    v0, v1, fmt, cap = big
    py = 560 if anim[1] is not services else 590
    O(big_counter(v0, v1, fmt, T + 4.0, t_end, 120, py, cap))
    for j, ln in enumerate(lines):
        O(Text([(ln, "sans", 36, CREAM)], T + 5.4 + j * .6, t_end, 120, py + 250 + j * 54))
    if anim[0] == "ss": O(Fn(ss_layer(anim[1], (120, 150, 720, 450)), T + 4.4, t_end))
    else: O(Fn(anim[1], T + 4.4, t_end))
    T = t_end

# 4:35-4:50  closing montage, one photo per second
L(Sweep(275.0, 1.0))
MONT = ["sigandur", "air1", "loksabha", "vande", "dam", "medcol", "portrait3", "u-jog", "raf2", "harbour1", "stage1", "akash", "students", "greet1", "greet2"]
for i, n in enumerate(MONT):
    a = 275.0 + i
    if n in ("sigandur", "harbour1", "loksabha", "portrait3"):
        S(Collage(n, a, a + 1.2, [Item(n, a, 960, 540, 1300, 900, 0, (0, -10), (1.0, 1.05), (0, 0))], xf=.25))
    else:
        S(Fill(n, a, a + 1.2, (1.0, 1.08), (.45, .5), (.55, .5), focus=.35, xf=.25))
L(Leak(275, 290, .2, .5))

# 4:50-5:00  final portrait and thanks
S(Collage("portrait2", 290.0, 300.0, [Item("portrait2", 290.0, 600, 540, 640, 900, 0, (0, -20), (1.0, 1.05), (-80, 0))], xf=.6, bgdim=.68))
L(Sweep(290.1, 1.0)); L(Dust(290, 300, n=50, seed=11, k=.55))
O(Grad("right", 290.4, 300))
O(Sprite(lotus(130), 290.6, 300, 1180, 220))
O(Text([("ಶಿವಮೊಗ್ಗದ ಜನತೆಗೆ", "serif2", 66, GOLD), ("ಹೃತ್ಪೂರ್ವಕ", "serif", 100, WHITE), ("ಧನ್ಯವಾದಗಳು", "serif", 100, WHITE)], 290.8, 300, 1040, 300, anim="wipe", gap=0))
O(gold_line(1044, 720, 420, 292.6, 300))
O(Text([("ನಿಮ್ಮ ಸೇವೆಯಲ್ಲಿ — ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ", "sansb", 42, CREAM)], 293.2, 300, 1040, 750))


# 1:05-1:25 (film time)  Rashtriya Swayamsevak Sangh: Sankalp and Nishtha  [website: RSS section]
L(Dust(0, 300, n=28, seed=21, k=.28))
main = (shots, overlays, lights)
shots, overlays, lights = [], [], []
S, O, L = shots.append, overlays.append, lights.append
A = INS_AT
S(Fill("rss-01-path-sanchalan", A, A + 5.4, (1.0, 1.12), (.4, .5), (.6, .45), focus=.4, xf=0))
S(Fill("rss-02-shakha-seated", A + 5.0, A + 10.4, (1.04, 1.14), (.6, .5), (.4, .5), focus=.4))
S(Fill("rss-03-path-sanchalan-march", A + 10.0, A + 15.4, (1.0, 1.12), (.5, .55), (.5, .4), focus=.4))
S(Fill("rss-04-path-sanchalan-procession", A + 15.0, A + 20.0, (1.02, 1.14), (.4, .5), (.6, .5), focus=.4))
L(Sweep(A, 1.0)); L(Sweep(A + INS, 1.0)); L(Dust(A, A + 20, n=30, seed=4, k=.35)); L(Leak(A, A + 20, .18, .35))
O(Grad("left", A + .2, A + 19.8))
O(Text([("ರಾಷ್ಟ್ರೀಯ ಸ್ವಯಂಸೇವಕ ಸಂಘ", "sansb", 40, GOLD)], A + .4, A + 10.0, 120, 300))
O(Text([("ಸಂಕಲ್ಪ ಮತ್ತು", "serif2", 70, WHITE), ("ನಿಷ್ಠೆ", "serif", 140, WHITE)], A + .8, A + 10.0, 120, 370, anim="wipe", gap=0))
O(gold_line(124, 720, 380, A + 1.6, A + 10.0))
VAL = ["ಸಂಕಲ್ಪ", "ನಿಷ್ಠೆ", "ಸಮಯಪಾಲನೆ"]
def values(d, lt, D, s):
    for i, w in enumerate(VAL):
        on = lt > .3 + i * .8; x = (0 + i * 200) * s; wd = (180 if i < 2 else 230) * s
        if i == 2: x = 400 * s
        d.rounded_rectangle((x, 10 * s, x + wd, 80 * s), 35 * s, fill=(SAFFRON + (255,)) if on else (0, 0, 0, 90), outline=GOLD + (255,), width=3 * s)
        d.text((x + wd / 2, 45 * s), w, font=font("sansb", 32 * s), fill=WHITE, anchor="mm")
O(Fn(ss_layer(values, (120, 760, 780, 860)), A + 5.2, A + 10.0))
O(Text([("ಪ್ರತಿ ಕೆಲಸದಲ್ಲಿ ಸಂಕಲ್ಪ, ಪ್ರತಿ ಕರ್ತವ್ಯದಲ್ಲಿ ನಿಷ್ಠೆ.", "sans", 36, CREAM)], A + 6.4, A + 10.0, 120, 880))
O(Text([("1970", "serif", 110, GOLD)], A + 10.4, A + 15.2, 120, 380, anim="wipe"))
O(Text([("ಯೌವನದಿಂದಲೇ ಸ್ವಯಂಸೇವಕರಾಗಿದ್ದ ತಂದೆ", "sans", 40, CREAM), ("ಶ್ರೀ ಬಿ.ಎಸ್. ಯಡಿಯೂರಪ್ಪ ಅವರು", "serif2", 56, WHITE), ("ಸಂಘದ ಶಿಕಾರಿಪುರ ಘಟಕದ ಕಾರ್ಯವಾಹರಾಗಿ ನೇಮಕ", "sans", 40, CREAM)], A + 11.0, A + 15.2, 120, 560))
O(Text([("2008", "serif", 110, GOLD)], A + 15.4, A + 19.8, 120, 380, anim="wipe"))
O(Text([("ಬಿ.ವೈ. ರಾಘವೇಂದ್ರ ಅವರು ಸಂಘವನ್ನು ಸೇರಿ,", "serif2", 56, WHITE), ("ಅದರ ಸಂಕಲ್ಪವನ್ನು ಸ್ವೀಕರಿಸಿ", "sans", 40, CREAM), ("ನಿಷ್ಠೆಯಿಂದ ಮುಂದುವರಿಸುತ್ತಿದ್ದಾರೆ", "sans", 40, CREAM)], A + 16.0, A + 19.8, 120, 560))
rss_parts = (shots, overlays, lights)
shots, overlays, lights = main



def scale_center(im, z):
    vw, vh = W / z, H / z; x0, y0 = (W - vw) / 2, (H - vh) / 2
    return im.transform((W, H), Image.AFFINE, (vw / W, 0, x0, 0, vh / H, y0), Image.BILINEAR)


@functools.lru_cache(None)
def diag():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); return (x + .55 * y) / (W + .55 * H)


def transition(prev, new, a, kind):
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
    return Image.blend(prev, new, smooth(a))

def render(f):
    t = f / FPS
    if INS_AT <= t < INS_AT + INS: return render_t(t, *rss_parts)
    return render_t(t if t < INS_AT else t - INS, shots, overlays, lights)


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
