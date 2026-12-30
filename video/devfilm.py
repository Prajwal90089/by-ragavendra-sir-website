"""The redesigned middle of the film, drawn shot by shot (each class renders whole frames; compose.py adds the
transitions, light effects and the music timing):
  Raaganna     ನಮ್ಮ ರಾಘಣ್ಣ on the crowd photo: a golden burst of light, he rises in, the name lands akshara by akshara
  MapCool, DevTitle, Medallions
               the development intro in the cool colours of his outfit: the constituency map, the title, and
               "Transforming Shivamogga and its constituencies" with three medallions
  TempleIntro, Blessing
               the opening of the temple chapter
  Page         one fact of a chapter: a light page (photo on the right) or a dark full-screen photo moment
Every figure on the pages comes from the Development Report (sector-wise, from the BJP Lok Sabha 2024 flyers;
Byndoor from government pages); the airport from the film's earlier sources. Photos are only scaled, moved,
cropped, framed, blurred or dimmed; nothing inside a photo is changed."""
import os, math, functools, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

V = os.path.dirname(os.path.abspath(__file__)) + "/"
W, H = 1920, 1080
LANG = os.environ.get("FILM_LANG", "kn")
SLOW = 1.25
KN_RE = re.compile("[\u0C80-\u0CFF]")

NAVY = (27, 34, 62); NAVY2 = (46, 62, 104); STEEL = (84, 112, 166); SKY = (150, 178, 222); ICE = (217, 225, 245)
SNOW = (242, 244, 251); CGOLD = (198, 158, 70)                                  # cool palette (from his outfit)
GOLD = (242, 179, 61); DGOLD = (168, 126, 40); WGOLD = (232, 176, 74); CREAM = (245, 236, 220); WHITE = (255, 255, 255); SAFF = (240, 120, 30)
MAROON = (110, 28, 24); DEEP = (120, 62, 20); TGOLD = (196, 150, 60)


def L(p):
    """A (Kannada, English) pair -> the text for this film; a plain string is the same in both."""
    return p if isinstance(p, str) else (p[0] if LANG == "kn" else p[1])


FONT_FILES = {"kn": {"serif": "NotoSerifKannada-ExtraBold.ttf", "serif2": "NotoSerifKannada-SemiBold.ttf",
                     "sans": "NotoSansKannada-Medium.ttf", "sansb": "NotoSansKannada-Bold.ttf"},
              "en": {"serif": "NotoSerif-ExtraBold.ttf", "serif2": "NotoSerif-SemiBold.ttf",
                     "sans": "NotoSans-Medium.ttf", "sansb": "NotoSans-Bold.ttf"}}


@functools.lru_cache(None)
def F(kind, size, kn=True):
    return ImageFont.truetype(V + "fonts/" + FONT_FILES["kn" if kn else "en"][kind], size, layout_engine=ImageFont.Layout.RAQM)


def font(s, kind, size): return F(kind, size, bool(KN_RE.search(s)))


def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ease(u): u = clamp(u); return 1 - (1 - u) ** 3
def eio(u): u = clamp(u); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2
def lerp(a, b, u): return a + (b - a) * u


def tw(s, kind, size): return font(s, kind, size).getlength(s)


HALO = (236, 240, 250)


@functools.lru_cache(4096)
def timg(s, kind, size, col, halo=False):
    """Text as an RGBA image; pasting it at (x - P, y - P) puts the text's top-left anchor at (x, y)."""
    f = font(s, kind, size); P = 40
    x0, y0, x1, y1 = f.getbbox(s)
    im = Image.new("RGBA", (int(x1) + 2 * P, int(max(y1, size * 1.3)) + 2 * P), (0, 0, 0, 0))
    if halo:
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).text((P, P), s, font=f, fill=255)
        m = m.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .92))
        im.paste(HALO + (255,), (0, 0), m)
    ImageDraw.Draw(im).text((P, P), s, font=f, fill=tuple(col) + (255,))
    return im


def put(img, s, kind, size, col, x, y, a=1.0, align="l", halo=False):
    if a <= 0.004 or not s: return
    t = timg(s, kind, size, tuple(col), halo)
    if align == "c": x -= tw(s, kind, size) / 2
    elif align == "r": x -= tw(s, kind, size)
    if a < .999:
        t = t.copy(); t.putalpha(t.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(t, (int(round(x)) - 40, int(round(y)) - 40))


def rise(img, s, kind, size, col, x, y, lt, t0, dur=.55, align="l", fade=1.0, halo=False, dist=26):
    e = ease((lt - t0) / dur)
    if e > 0: put(img, s, kind, size, col, x, y + dist * (1 - e), clamp(e * 1.4) * fade, align, halo)


def fit(s, kind, size, maxw, minsize=24):
    while size > minsize and tw(s, kind, size) > maxw: size -= 1
    return size


def wrap(s, kind, size, maxw):
    """Split s into lines no wider than maxw (at " · " first, then at spaces)."""
    if tw(s, kind, size) <= maxw: return [s]
    if "  ·  " in s or " · " in s:
        parts = [p.strip() for p in re.split(r"\s+·\s+", s)]
        out = []
        for p in parts: out += wrap(p, kind, size, maxw)
        return out
    words, out, cur = s.split(" "), [], ""
    for w_ in words:
        c = (cur + " " + w_).strip()
        if tw(c, kind, size) <= maxw or not cur: cur = c
        else: out.append(cur); cur = w_
    return out + [cur]


def num(v, dec):
    """Indian digit grouping, with decimals: 1439.47 -> 1,439.47; 20000 -> 20,000."""
    i = int(math.floor(v + 1e-9)); s = str(i)
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        s = ",".join([head] + parts + [tail]) if head else ",".join(parts + [tail])
    if dec: s += ("%.*f" % (dec, v - i))[1:]
    return s


@functools.lru_cache(None)
def photo(name):
    if name.startswith("m:"): return Image.open(V + "img/mattes/" + name[2:] + ".png").convert("RGBA")
    return Image.open(V + "img/" + name + ".jpg").convert("RGB")


@functools.lru_cache(64)
def cover(name, cw, ch, fx=.5, fy=.5, blur=0):
    im = photo(name); s = max(cw / im.width, ch / im.height)
    r = im.resize((max(cw, round(im.width * s)), max(ch, round(im.height * s))), Image.LANCZOS)
    x = round((r.width - cw) * fx); y = round((r.height - ch) * fy); r = r.crop((x, y, x + cw, y + ch))
    if blur: r = r.resize((cw // 4, ch // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(blur / 4)).resize((cw, ch), Image.BICUBIC)
    return r


def push(src, z, px=.5, py=.5, size=(W, H)):
    """A view into src zoomed by z (>= 1) about (px, py), returned at size."""
    sw, sh = src.size; vw, vh = sw / z, sh / z
    cx = (sw - vw) * px + vw / 2; cy = (sh - vh) * py + vh / 2; k = vw / size[0]
    return src.transform(size, Image.AFFINE, (k, 0, cx - k * size[0] / 2, 0, vh / size[1], cy - vh / 2), Image.BICUBIC)


def view(src, u, a, b, size=(W, H)):
    """The camera: a level move over src from the view a to the view b, each (centre x, centre y, width) as fractions of
    src. The width changes by the same factor every moment and the centre keeps pace with it, so the move holds one
    steady speed: it never starts, stops or lurches while the shot is on screen."""
    sw, sh = src.size; w = a[2] * (b[2] / a[2]) ** u
    k = (w - a[2]) / (b[2] - a[2]) if abs(b[2] - a[2]) > 1e-4 else u
    vw = w * sw; vh = vw * size[1] / size[0]
    cx = max(vw / 2, min(sw - vw / 2, lerp(a[0], b[0], k) * sw)); cy = max(vh / 2, min(sh - vh / 2, lerp(a[1], b[1], k) * sh))
    f = vw / size[0]
    return src.transform(size, Image.AFFINE, (f, 0, cx - vw / 2, 0, f, cy - vh / 2), Image.BICUBIC)


@functools.lru_cache(6)
def view_src(name, w):
    """The whole photo at w px across: the size at which the tightest view of a move fills the frame."""
    im = photo(name); return im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)


def photo_view(name, u, a, b, size=(W, H)):
    return view(view_src(name, round(size[0] / min(a[2], b[2]))), u, a, b, size)


def glide(src, u, z0, z1, p0, p1, size=(W, H)):
    """The same steady move, given as zooms (1 = the whole of src, already at the frame's shape) and where the view
    sits in the free play at each end (0-1 across, 0-1 down)."""
    v = lambda z, p: (p[0] * (1 - 1 / z) + .5 / z, p[1] * (1 - 1 / z) + .5 / z, 1 / z)
    return view(src, u, v(z0, p0), v(z1, p1), size)


def place(dst, card, cx, cy, s=1.0, rot=0.0, ay=0.0, ax=0.0, alpha=1.0, f=1600.0):
    """Draw card (RGBA) on dst centred at (cx, cy), scaled by s, turned by rot degrees and tilted in 3D by ay and ax
    (radians, about its vertical and horizontal axes). It is resampled once, at fractions of a pixel, so slow moves
    glide; a tilted card catches the light from the front left."""
    if alpha <= 0: return
    w, h = card.size; pts = []; c0, s0 = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    cy_, sy_, cx_, sx_ = math.cos(ay), math.sin(ay), math.cos(ax), math.sin(ax)
    for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        x, y = (x * c0 + y * s0) * s, (-x * s0 + y * c0) * s
        X, Z = x * cy_, x * sy_; Y, Z = y * cx_ - Z * sx_, y * sx_ + Z * cx_
        k = f / (f + Z); pts.append((cx + X * k, cy + Y * k))
    x0, y0 = max(0, math.floor(min(p[0] for p in pts))), max(0, math.floor(min(p[1] for p in pts)))
    x1, y1 = min(dst.width, math.ceil(max(p[0] for p in pts))), min(dst.height, math.ceil(max(p[1] for p in pts)))
    if x1 <= x0 or y1 <= y0: return
    if abs(ay) > .01 or abs(ax) > .01:
        a = np.asarray(card, np.float32).copy(); xs = np.linspace(-1, 1, w, dtype=np.float32)[None, :, None]
        light = 1 - .42 * math.sin(ay) * xs - .15 * abs(math.sin(ax)); gx = -.9 * math.sin(ay) * 2.2      # a glint follows the turn
        a[..., :3] = np.clip(a[..., :3] * light + np.exp(-((xs - gx) / .22) ** 2) * 70 * min(1, abs(ay) * 3), 0, 255)
        card = Image.fromarray(a.astype(np.uint8), "RGBA")
    co = _persp([(0, 0), (w, 0), (w, h), (0, h)], [(px - x0, py - y0) for px, py in pts])
    out = card.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, co, Image.BICUBIC)
    if alpha < .999: out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    dst.alpha_composite(out, (x0, y0))


@functools.lru_cache(64)
def framed(name, maxw, maxh, border=12):
    im = photo(name); s = min(maxw / im.width, maxh / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    b = Image.new("RGB", (im.width + 2 * border, im.height + 2 * border), (250, 248, 242)); b.paste(im, (border, border))
    pad = 60; out = Image.new("RGBA", (b.width + 2 * pad, b.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0); ImageDraw.Draw(sh).rectangle((pad + 8, pad + 18, pad + b.width + 8, pad + b.height + 18), fill=150)
    out.paste(Image.new("RGBA", out.size, (10, 14, 30, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(20)))
    out.paste(b, (pad, pad)); return out


def paste_print(img, name, cx, cy, maxw, maxh, lt, t0=0.0, rot=-1.5, drift=(-14, -8), dur=8.0):
    """A framed print that turns gently into place and drifts slowly."""
    e = ease((lt - t0) / .9)
    if e <= 0: return
    p = framed(name, maxw, maxh); u = clamp(lt / dur)
    place(img, p, cx + drift[0] * u, cy + drift[1] * u + 50 * (1 - e), lerp(.94, 1.0, e) * lerp(1.0, 1.03, u),
          rot * (1 - .4 * e) + 2.5 * (1 - e), alpha=e)


@functools.lru_cache(None)
def gauss(cx, cy, r):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))


def add_glow(img, cx, cy, r, col, k):
    """Additive light (only light: the photo underneath is not changed)."""
    if k <= 0: return img
    a = np.asarray(img).astype(np.float32); g = gauss(cx, cy, r)[..., None] * k
    a[..., :3] += g * (np.array(col, np.float32) / 255.0)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def petals(img, t, seed, n=40, area=(0, W)):
    rng = np.random.default_rng(seed); Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr)
    for i in range(n):
        x0 = rng.uniform(*area); sp = rng.uniform(60, 140); y = (rng.uniform(-H, H) + t * sp * 2.2) % (H + 200) - 100
        x = x0 + 40 * math.sin(t * 1.3 + i); r = rng.uniform(7, 14); c = [(240, 140, 30), (250, 190, 40), (225, 60, 40)][i % 3]
        d.ellipse((x - r, y - r * .6, x + r, y + r * .6), fill=c + (220,))
    return Image.alpha_composite(img, Lr.filter(ImageFilter.GaussianBlur(1)))


class Shot:
    """t0, t1 are main-timeline times; lt (local time) inside render is in film seconds."""
    bright = False
    def __init__(self, t0, t1, xf=.6, tr="dissolve"):
        self.t0, self.t1, self.xf, self.tr = t0, t1, xf, tr
    def lt(self, t): return (t - self.t0) * SLOW
    @property
    def dur(self): return (self.t1 - self.t0) * SLOW


# ============================================================ ನಮ್ಮ ರಾಘಣ್ಣ
@functools.lru_cache(None)
def _crowd():
    return Image.open(V + "img/greet2.jpg").convert("RGB")


@functools.lru_cache(None)
def _crowd_grade():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.clip(1 - .55 * (((xx - W * .62) / W) ** 2 * 2.2 + ((yy - H * .45) / H) ** 2 * 2.0), 0, 1)
    return (v[..., None] * np.array([.5 * 1.12, .5, .5 * .85], np.float32))


@functools.lru_cache(None)
def _bokeh():
    rng = np.random.default_rng(3); Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr)
    for _ in range(60):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H * .8), rng.uniform(6, 30)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, int(rng.uniform(150, 215)), 80, int(rng.uniform(25, 80))))
    return Lr.filter(ImageFilter.GaussianBlur(3))


@functools.lru_cache(None)
def _wave():
    p = photo("m:n-wave"); p = p.crop(p.getbbox()); h = 1040; p = p.resize((round(p.width * h / p.height), h), Image.LANCZOS)
    a = p.getchannel("A")
    edge = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(9))).filter(ImageFilter.GaussianBlur(4))
    rim = Image.new("RGBA", p.size, (255, 190, 110, 0)); rim.putalpha(edge.point(lambda v: int(v * .55)))
    lay = Image.new("RGBA", (W, H)); x = 1080
    sh = Image.new("RGBA", (W, H)); sh.paste((0, 0, 0, 90), (x + 14, H - h + 44), a.filter(ImageFilter.GaussianBlur(18)))
    lay = Image.alpha_composite(lay, sh.filter(ImageFilter.GaussianBlur(10)))
    tmp = Image.new("RGBA", (W, H)); tmp.paste(p, (x, H - h + 40), p); lay = Image.alpha_composite(lay, tmp)
    tmp = Image.new("RGBA", (W, H)); tmp.paste(rim, (x, H - h + 40), rim); return Image.alpha_composite(lay, tmp)


RG_AKS = ["ರಾ", "ಘ", "ಣ್ಣ"]
RG_STYLE = os.environ.get("RG_STYLE", "A")    # A (chosen for the film): the crowd forms from gold dust; B: trails of light; C: a shower of flowers
_RG = np.random.default_rng(57)
RG_GLINTS = [(_RG.uniform(0, 1), _RG.uniform(.15, .85), _RG.uniform(0, 6.28), _RG.uniform(2.4, 4.0)) for _ in range(7)]


def _ss(u):
    u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def _up(q):
    """A quarter-size map (float) at full size."""
    return np.asarray(Image.fromarray(np.asarray(q, np.float32), "F").resize((W, H), Image.BILINEAR), np.float32)


@functools.lru_cache(None)
def _rg_noise(seed, cells=(7, 12)):
    """Smooth noise, 0-1, at quarter size."""
    r = (np.random.default_rng(seed).random(cells) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(r).resize((W // 4, H // 4), Image.BICUBIC), np.float32) / 255


def _over(img, sp, x, y):
    """alpha_composite sp onto img with its top-left corner at (x, y), even when it is partly off the frame."""
    x, y = int(round(x)), int(round(y)); sx, sy = max(0, -x), max(0, -y); x0, y0 = max(0, x), max(0, y)
    w, h = min(sp.width - sx, W - x0), min(sp.height - sy, H - y0)
    if w > 0 and h > 0: img.alpha_composite(sp, (x0, y0), (sx, sy, sx + w, sy + h))


def _splat(px, py, col, al, core=.9, glow=6.0, kc=4.0, kg=7.0):
    """Points of light (float RGB, full size): a sharp dot and a soft glow for each."""
    import cv2
    buf = np.zeros((H, W, 3), np.float32); ok = (px >= 0) & (px < W - 1) & (py >= 0) & (py < H - 1)
    np.add.at(buf, (py[ok].astype(np.int32), px[ok].astype(np.int32)), col[ok] * al[ok, None])
    return cv2.GaussianBlur(buf, (0, 0), core) * kc + cv2.GaussianBlur(buf, (0, 0), glow) * kg


@functools.lru_cache(None)
def _off_him():
    """0 on his figure, 1 elsewhere (full size): light drawn over the text never falls on him."""
    return 1 - np.asarray(_wave().getchannel("A"), np.float32)[..., None] / 255


@functools.lru_cache(None)
def _rg_box(s):
    """Where the letters of s (serif, 220) put at (120, 440) stand: left, top, right, bottom."""
    b = timg(s, "serif", 220, WHITE).getchannel("A").getbbox(); return 80 + b[0], 400 + b[1], 80 + b[2], 400 + b[3]


def _rg_glow(img, layer, blur, k):
    """Adds a blurred copy of layer (light on light) k times."""
    g = layer.filter(ImageFilter.GaussianBlur(blur))
    if k != 1: g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * k))))
    img.alpha_composite(g)


@functools.lru_cache(None)
def _rg_pts(k, M=1800):
    """Gold dust for akshara k of ರಾಘಣ್ಣ (as put() draws it at 120, 440): where each grain settles inside the akshara,
    its starting angle and distance, how long it flies."""
    m = np.asarray(timg("".join(RG_AKS), "serif", 220, WHITE).getchannel("A"))
    a0 = 40 + tw("".join(RG_AKS[:k]), "serif", 220) if k else -1e9
    a1 = 40 + tw("".join(RG_AKS[:k + 1]), "serif", 220) if k < len(RG_AKS) - 1 else 1e9
    ys, xs = np.nonzero(m > 150); sel = (xs >= a0 - 2) & (xs < a1 + 2); xs, ys = xs[sel], ys[sel]
    rng = np.random.default_rng(40 + k); i = rng.integers(0, len(xs), M)
    return ((xs[i] + 80).astype(np.float32), (ys[i] + 400).astype(np.float32), rng.uniform(0, 6.28, M).astype(np.float32),
            rng.uniform(150, 420, M).astype(np.float32), rng.uniform(.3, .5, M).astype(np.float32))


@functools.lru_cache(None)
def _rgA_T():
    """A: when each part of the frame forms (lt, quarter size): from the left, in drifting patches."""
    xq = np.linspace(0, 1, W // 4, dtype=np.float32)[None, :]
    return (.42 + .95 * xq + .6 * (_rg_noise(5) - .5)).astype(np.float32)


@functools.lru_cache(None)
def _rgA_dust(N=22000):
    """A: the grains the crowd forms from: where each settles, when, how long it flies, where it comes from."""
    rng = np.random.default_rng(91)
    tx = rng.uniform(0, W - 1, N).astype(np.float32); ty = rng.uniform(0, H - 1, N).astype(np.float32)
    Ti = _rgA_T()[(ty // 4).astype(int), (tx // 4).astype(int)] + rng.uniform(-.05, .05, N).astype(np.float32)
    return (tx, ty, Ti, rng.uniform(.45, .85, N).astype(np.float32), -rng.uniform(220, 760, N).astype(np.float32),
            rng.uniform(-170, 170, N).astype(np.float32), rng.uniform(-90, 90, N).astype(np.float32))


@functools.lru_cache(None)
def _rgB_trails():
    """B: trails of light: height, wave, wavelength, phase, slant, start, speed, length, width, warm, strength."""
    rng = np.random.default_rng(77); K = 16; ys = np.linspace(-10, H + 10, K) + rng.uniform(-22, 22, K); out = []
    for j, k in enumerate(rng.permutation(K)):
        out.append((ys[k], rng.uniform(14, 60), rng.uniform(800, 1700), rng.uniform(0, 6.28), rng.uniform(-.07, .07),
                    .25 + .062 * j + rng.uniform(-.04, .04), rng.uniform(2500, 3800), rng.uniform(1000, 1700), rng.uniform(2.2, 4.4), rng.random() < .45, 1.0))
    for j in range(7):     # a few more, fainter, while the name stands
        out.append((rng.uniform(80, H - 80), rng.uniform(10, 40), rng.uniform(700, 1500), rng.uniform(0, 6.28), rng.uniform(-.05, .05),
                    2.0 + .38 * j + rng.uniform(0, .2), rng.uniform(2400, 3600), rng.uniform(700, 1200), rng.uniform(1.2, 2.4), rng.random() < .35, .55))
    return out


@functools.lru_cache(None)
def _rgC_sprite(kind, s, blur, back):
    """C: a petal s px long, pointing up (RGBA); back: its paler underside."""
    base, hi = {"rose": ((190, 20, 56), (236, 96, 124)), "pink": ((222, 70, 124), (250, 164, 198)),
                "mari": ((244, 124, 10), (255, 192, 64)), "yel": ((250, 176, 18), (255, 226, 112))}[kind]
    if back: base, hi = mix(base, (255, 255, 255), .22), mix(hi, (255, 255, 255), .2)
    Sz = int(s * 1.6) + 12 + int(4 * blur); c = Sz / 2; frill = kind in ("mari", "yel"); wd = .3 if frill else .42
    A = Image.new("L", (Sz, Sz), 0); pts = []
    for i in range(64):
        t = 2 * math.pi * i / 64; r = 1 + (.08 * math.sin(9 * t) if frill and math.sin(t) > 0 else 0)
        pts.append((c + s * wd * math.cos(t) * (1 + .25 * math.sin(t)) * r, c - s * .5 * math.sin(t) * r))
    ImageDraw.Draw(A).polygon(pts, fill=255)
    col = Image.new("RGB", (Sz, Sz), base); hl = Image.new("L", (Sz, Sz), 0)
    ImageDraw.Draw(hl).ellipse((c - s * wd * .55, c - s * .42, c + s * wd * .55, c + s * .05), fill=150)
    col.paste(hi, (0, 0), hl.filter(ImageFilter.GaussianBlur(max(1, s * .08))))
    vein = Image.new("L", (Sz, Sz), 0); ImageDraw.Draw(vein).line((c, c - s * .38, c, c + s * .42), fill=70, width=max(1, int(s * .04)))
    col.paste(mix(base, (0, 0, 0), .3), (0, 0), vein)
    im = col.convert("RGBA"); im.putalpha(A)
    return im.filter(ImageFilter.GaussianBlur(.6 + blur))


@functools.lru_cache(None)
def _rgC_petals():
    """C: marigold and rose petals: far and mid ones fall behind him, near ones only on the left (never over him)."""
    rng = np.random.default_rng(64); P = []
    for layer, n, (s0, s1), (v0, v1), blur in (("far", 125, (12, 19), (110, 190), 0), ("mid", 62, (22, 34), (170, 270), 0),
                                               ("near", 12, (44, 66), (280, 400), 4)):
        for _ in range(n):
            v = rng.uniform(v0, v1)
            y0 = rng.uniform(-300, H - 100) if rng.random() < .62 else -60 - v * rng.uniform(.9, 5.2)   # y at lt = .5
            x0 = rng.uniform(-60, 820) if layer == "near" else rng.uniform(-80, W + 80)
            P.append(dict(layer=layer, s=int(rng.uniform(s0, s1)), v=v, y0=y0, x0=x0, A=rng.uniform(18, 70), w=rng.uniform(1.2, 2.6),
                          ph=rng.uniform(0, 6.28), dr=rng.uniform(10, 50), tw=rng.uniform(2.0, 5.0), tph=rng.uniform(0, 6.28),
                          rot=rng.uniform(0, 360), spin=rng.uniform(-90, 90), blur=blur,
                          kind=str(rng.choice(["mari", "yel", "rose", "pink"], p=[.35, .25, .25, .15]))))
    return P


class Raaganna(Shot):
    """ನಮ್ಮ ರಾಘಣ್ಣ on the crowd photo. Beat k of the section is at film second 0.5625 k: ನಮ್ಮ on beat 1, ರಾ ಘ ಣ್ಣ on beats
    2-4. RG_STYLE: A, the crowd forms out of gold dust blown in from the left, and dust spirals in and settles into each
    akshara; B, trails of light race across and leave the crowd in their wake, and a gold edge writes each akshara;
    C, marigold and rose petals shower down as the crowd comes into focus, and each akshara drops in. Then a sheen runs
    across the name and glints sparkle on it. No light touches his face."""
    AKS = RG_AKS

    def crowd(self, lt, blur=9):
        z = 1 + .06 * (.5 - .5 * math.cos(lt / 5 * math.pi * 2)); w, h = 600 / z, 400 / z; cx, cy = 700 + 6 * lt, 270
        k = min(w / W, h / H)
        im = _crowd().transform((W, H), Image.AFFINE, (k, 0, cx - k * W / 2, 0, k, cy - k * H / 2), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
        a = np.asarray(im).astype(np.float32) * _crowd_grade()
        return a + gauss(1250, 420, 330)[..., None] * (95 * ease(lt / 1.0)) * np.array([255, 140, 40], np.float32) / 255

    def dust(self, a, lt):
        """A: the crowd forms where the gold dust settles."""
        T = _rgA_T(); base = np.array((12, 9, 8), np.float32)
        out = base + (a - base) * _up(_ss((lt - T) / .35))[..., None]
        out += _up(np.exp(-((lt - T) / .16) ** 2) * .14)[..., None] * np.array((255, 238, 212), np.float32)
        tx, ty, Ti, F, dx, dy, sw = _rgA_dust(); u = (lt - Ti + F) / F; v = (u > 0) & (lt < Ti + .3)
        if v.any():
            uu = np.clip(u[v], 0, 1); e = 1 - (1 - uu) ** 3
            px = tx[v] + dx[v] * (1 - e); py = ty[v] + dy[v] * (1 - e) + sw[v] * np.sin(np.pi * uu)
            al = np.clip(uu / .15, 0, 1) * np.clip(1 - (lt - Ti[v]) / .3, 0, 1)
            gold = np.array((255, 214, 140), np.float32); tgt = np.minimum(a[ty[v].astype(int), tx[v].astype(int)] * 1.6, 255)
            out = out + _splat(px, py, gold + (tgt - gold) * (e ** 2)[:, None], al, 1.0, 6.0, 5.0, 9.0)
        return out

    def letter_dust(self, img, lt):
        """A: gold dust spirals in and settles into each akshara as it lands."""
        lights = None
        for k in range(3):
            q = lt - .5625 * (2 + k)
            if not -.52 < q < .3: continue
            gx, gy, th0, r0, F = _rg_pts(k); u = (q + F) / F; v = u > 0
            if not v.any(): continue
            uu = np.clip(u[v], 0, 1); e = 1 - (1 - uu) ** 3; th = th0[v] + 1.6 * (1 - e); r = r0[v] * (1 - e)
            px = gx[v] + r * np.cos(th); py = gy[v] + .55 * r * np.sin(th)
            al = np.clip(uu / .25, 0, 1) * clamp(1 - q / .3)
            col = np.array((255, 214, 140), np.float32) + np.array((0, 34, 90), np.float32) * (e ** 3)[:, None]
            Lk = _splat(px, py, col, al, .9, 5.0, 4.5, 8.0); lights = Lk if lights is None else lights + Lk
        if lights is None: return img
        out = np.asarray(img.convert("RGB"), np.float32) + lights * _off_him()
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")

    def trails(self, a, lt):
        """B: trails of light race across and the crowd appears in their wake (the background, and the trails as a layer)."""
        xq = (np.arange(W // 4, dtype=np.float32) * 4 + 2)[None, :]; yq = (np.arange(H // 4, dtype=np.float32) * 4 + 2)[:, None]
        R = np.zeros((H // 4, W // 4), np.float32); Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr)
        for y0, A, lam, ph, sl, s, v, L_, wd, warm, k in _rgB_trails():
            if lt < s: continue
            head = -150 + v * (lt - s)
            def yk(x): return y0 + A * np.sin(2 * np.pi * x / lam + ph) + sl * (x - W / 2)
            if k >= 1: R = np.maximum(R, np.exp(-((yq - yk(xq)) / (10 + 260 * ease((lt - s) / 2.0))) ** 2) * _ss((head - xq) / 160 + .5))
            tail = head - L_
            if tail > W + 20: continue
            xs = np.arange(max(tail, -40), min(head, W + 40), 12.0)
            if len(xs) < 2: continue
            ys = yk(xs); col = (255, 204, 120) if warm else (255, 244, 224)
            for i in range(len(xs) - 1):
                f = ((xs[i] - tail) / L_) ** 1.7
                d.line((xs[i], ys[i], xs[i + 1], ys[i + 1]), fill=col + (int(255 * k * f),), width=max(1, round(wd * (.4 + .6 * f))))
            if -30 < head < W + 30:
                yh = float(yk(head)); d.ellipse((head - 7, yh - 4, head + 7, yh + 4), fill=(255, 255, 250, int(255 * k)))
        base = np.array((12, 9, 8), np.float32)
        return base + (a - base) * _up(R)[..., None], Lr

    def petals(self, img, lt, layers):
        """C: the petals of the given layers, tumbling as they fall."""
        for p in _rgC_petals():
            if p["layer"] not in layers: continue
            y = p["y0"] + p["v"] * (lt - .5)
            if y < -90 or y > H + 90: continue
            x = p["x0"] + p["A"] * math.sin(p["w"] * lt + p["ph"]) + p["dr"] * lt
            c = math.cos(p["tw"] * lt + p["tph"]); sp = _rgC_sprite(p["kind"], p["s"], p["blur"], c < 0)
            sp = sp.resize((max(2, int(sp.width * max(.14, abs(c)))), sp.height), Image.BILINEAR).rotate(p["rot"] + p["spin"] * lt, Image.BILINEAR, expand=True)
            _over(img, sp, x - sp.width / 2, y - sp.height / 2)

    def sweep(self, img, lt):
        """A soft band of light crossing the background (behind him)."""
        if not 2.8 < lt < 4.0: return
        x = -400 + (lt - 2.8) / 1.2 * (W + 800); m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(x, 0), (x + 160, 0), (x - 140, H), (x - 300, H)], fill=60)
        img.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), 255)] * 3 + [m.filter(ImageFilter.GaussianBlur(40))]))

    def streak(self, img, lt):
        """B: ನಮ್ಮ arrives with a thin horizontal streak of light through it."""
        q = lt - .62
        if not 0 < q < .9: return
        k = math.exp(-q / .22); y = 330 + 82; xc = 140 + tw("ನಮ್ಮ", "serif2", 110) / 2
        Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr); hw = 220 + 900 * ease(q / .5)
        d.ellipse((xc - hw, y - 5, xc + hw, y + 5), fill=(255, 226, 160, int(230 * k)))
        d.ellipse((xc - hw * .35, y - 2, xc + hw * .35, y + 2), fill=(255, 255, 245, int(255 * k)))
        Lr.putalpha(ImageChops.multiply(Lr.getchannel("A"), ImageChops.invert(_wave().getchannel("A"))))
        img.alpha_composite(Lr.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(Lr.filter(ImageFilter.GaussianBlur(1.5)))

    def word(self, img, lt, lead, dur, how):
        """The aksharas that have come in, and the newest as it comes: how = fade, scan (a gold edge writes it) or drop."""
        starts = [.5625 * (2 + k) - lead for k in range(3)]; n = sum(lt >= s for s in starts)
        if not n: return
        k = n - 1; prev, shown = "".join(self.AKS[:k]), "".join(self.AKS[:n]); e = clamp((lt - starts[k]) / dur)
        if e >= 1: put(img, shown, "serif", 220, WHITE, 120, 440); return
        if prev: put(img, prev, "serif", 220, WHITE, 120, 440)
        x0 = 120 + (tw(prev, "serif", 220) if prev else 0) - 6; x1 = 120 + tw(shown, "serif", 220) + 30
        Lr = Image.new("RGBA", (W, H)); m = Image.new("L", (W, H), 0); dm = ImageDraw.Draw(m); bx = x0
        if how == "drop":
            ee = ease(e); put(Lr, shown, "serif", 220, WHITE, 120, 440 - 40 * (1 - ee)); dm.rectangle((x0, 0, W, H), fill=int(255 * ee))
        elif how == "fade":
            put(Lr, shown, "serif", 220, WHITE, 120, 440); dm.rectangle((x0, 0, W, H), fill=int(255 * ease(e)))
        else:
            bx = lerp(x0, x1, eio(e)); put(Lr, shown, "serif", 220, WHITE, 120, 440); dm.rectangle((x0, 0, bx, H), fill=255)
        Lr.putalpha(ImageChops.multiply(Lr.getchannel("A"), m)); img.alpha_composite(Lr)
        if how == "scan":          # the writing edge glows gold, with a thin upright line of light at it
            G = Image.new("RGBA", (W, H)); put(G, shown, "serif", 220, (255, 220, 150), 120, 440)
            gm = Image.new("L", (W, H), 0); ImageDraw.Draw(gm).rectangle((max(x0, bx - 30), 0, bx + 2, H), fill=255)
            G.putalpha(ImageChops.multiply(G.getchannel("A"), gm.filter(ImageFilter.GaussianBlur(5)))); img.alpha_composite(G); _rg_glow(img, G, 10, 2.0)
            _, y0, _, y1 = _rg_box("".join(self.AKS)); Lb = Image.new("RGBA", (W, H))
            ImageDraw.Draw(Lb).rectangle((bx - 7, y0 - 10, bx + 7, y1 + 10), fill=(255, 226, 160, int(150 * math.sin(math.pi * e))))
            _rg_glow(img, Lb, 14, 1.6)

    def shine(self, img, lt):
        """Each akshara glows as it lands (the whole name with the last); a sheen runs across the name; glints sparkle on it."""
        word = "".join(self.AKS); x0, y0, x1, y1 = _rg_box(word)
        for k in range(3):
            q = lt - (.5625 * (2 + k) + .12)
            if not 0 <= q < .5: continue
            a0 = 120 + tw("".join(self.AKS[:k]), "serif", 220) if k else x0; a1 = 120 + tw("".join(self.AKS[:k + 1]), "serif", 220)
            Lg = Image.new("RGBA", (W, H)); put(Lg, "".join(self.AKS[:k + 1]), "serif", 220, (255, 206, 110), 120, 440)
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((a0 - 8, 0, a1 + 8, H), fill=int(255 * math.exp(-q / .16)))
            Lg.putalpha(ImageChops.multiply(Lg.getchannel("A"), m)); _rg_glow(img, Lg, 16, 1.8); _rg_glow(img, Lg, 5, 1.0)
            if k == 2:
                Lw = Image.new("RGBA", (W, H)); put(Lw, word, "serif", 220, (255, 190, 90), 120, 440, a=math.exp(-q / .3)); _rg_glow(img, Lw, 34, 2.2)
        for t0, dur in ((2.62, .8), (4.5, .9)):
            u = (lt - t0) / dur
            if 0 < u < 1:
                T = Image.new("RGBA", (W, H)); put(T, word, "serif", 220, (255, 244, 214), 120, 440)
                bx = lerp(x0 - 260, x1 + 260, eio(u)); m = Image.new("L", (W, H), 0)
                ImageDraw.Draw(m).polygon([(bx - 40, y0 - 30), (bx + 70, y0 - 30), (bx - 10, y1 + 30), (bx - 120, y1 + 30)], fill=235)
                T.putalpha(ImageChops.multiply(T.getchannel("A"), m.filter(ImageFilter.GaussianBlur(18)))); img.alpha_composite(T); _rg_glow(img, T, 12, 1.2)
        kg = clamp((lt - 2.9) / .5)
        if kg > 0:
            G = Image.new("RGBA", (W, H)); dg = ImageDraw.Draw(G)
            for fx, fy, ph, spd in RG_GLINTS:
                g = max(0.0, math.sin(lt * spd + ph)) ** 10 * kg
                if g < .03: continue
                x, y = lerp(x0, x1, fx), lerp(y0, y1, fy); r = 6 + 20 * g
                dg.line((x - r * 1.6, y, x + r * 1.6, y), fill=(255, 246, 220, int(240 * g)), width=2)
                dg.line((x, y - r * 1.6, x, y + r * 1.6), fill=(255, 246, 220, int(240 * g)), width=2)
                dg.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255, int(255 * g)))
            img.alpha_composite(G.filter(ImageFilter.GaussianBlur(3))); img.alpha_composite(G)

    def render(self, t):
        lt = self.lt(t); st = RG_STYLE; trails = None
        a = self.crowd(lt, 9 + 16 * (1 - ease((lt - .45) / 1.3))) if st == "C" else self.crowd(lt)
        if st == "A": a = self.dust(a, lt)
        elif st == "B": a, trails = self.trails(a, lt)
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        kb = {"A": ease((lt - 1.3) / .9), "B": ease((lt - .9) / .9)}.get(st, 1.0)
        if kb > .99: img = Image.alpha_composite(img, _bokeh())
        elif kb > 0:
            Bk = _bokeh().copy(); Bk.putalpha(Bk.getchannel("A").point(lambda v: int(v * kb))); img = Image.alpha_composite(img, Bk)
        if trails is not None: _rg_glow(img, trails, 22, 2.6); _rg_glow(img, trails, 7, 2.0); img.alpha_composite(trails)
        if st == "C": self.petals(img, lt, ("far", "mid"))
        self.sweep(img, lt)
        u = ease((lt + .6) / .9); P = _wave()
        if u < .999:
            P = P.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -int((1 - u) * 120))); P.putalpha(P.getchannel("A").point(lambda v: int(v * u)))
        img = Image.alpha_composite(img, P)
        if st == "C": self.petals(img, lt, ("near",))
        rise(img, "ಜನರ ಮನದಲ್ಲಿ ಒಬ್ಬರೇ…", "serif2", 48, CREAM, 140, 250, lt, .25, .5, dist=0)
        rise(img, "ನಮ್ಮ", "serif2", 110, WGOLD, 140, 330, lt, .5625, .4, dist=0)
        if st == "A": self.word(img, lt, .1, .22, "fade"); img = self.letter_dust(img, lt)
        elif st == "B": self.streak(img, lt); self.word(img, lt, .12, .26, "scan")
        else: self.word(img, lt, 0, .3, "drop")
        self.shine(img, lt)
        if lt > 2.6:
            u2 = ease((lt - 2.6) / .6); ImageDraw.Draw(img).rectangle((150, 800, 150 + int(410 * u2), 804), fill=SAFF)
            if u2 < .999:                                                      # a spark runs along the line as it grows
                Lr = Image.new("RGBA", (W, H)); xt = 150 + 410 * u2
                ImageDraw.Draw(Lr).ellipse((xt - 16, 802 - 16, xt + 16, 802 + 16), fill=(255, 220, 150, int(255 * (1 - u2 * .6))))
                img.alpha_composite(Lr.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(Lr.filter(ImageFilter.GaussianBlur(2)))
        rise(img, "Namma Raaganna", "serif2", 46, CREAM, 150, 815, lt, 2.9, .5, dist=10)
        return img.convert("RGB")


# ============================================================ the development intro (cool palette)
@functools.lru_cache(None)
def _segs():
    html = open(V + "../index.html", encoding="utf-8").read()
    i = html.index('<svg class="lsm__svg"'); svg = html[i: html.index("</svg>", i)]
    NUM = r"(-?[\d.]+)[ ,](-?[\d.]+)"
    return [(n, [(float(a), float(b) / 0.64) for a, b in re.findall(NUM, d)]) for n, d in
            re.findall(r'data-seg="(\w+)"[^>]*>\s*<g class="lsm__walls">.*?</g>\s*<path class="lsm__top" d="([^"]+)"', svg, re.S)]


def _mxy():
    allp = [p for _, ps in _segs() for p in ps]; return np.mean([p[0] for p in allp]), np.mean([p[1] for p in allp])


def proj(x, y, z=0, cx=960, cy=540, sc=1.22, tilt=.56, rot=-.12):
    mx, my = _mxy(); x -= mx; y -= my
    xr = x * math.cos(rot) - y * math.sin(rot); yr = x * math.sin(rot) + y * math.cos(rot); d = 1 + yr * .0006
    return (cx + xr * sc / d, cy + yr * sc * tilt / d - z * sc)


def mix(c1, c2, t): return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


@functools.lru_cache(None)
def cool_bg(spot=(1450, 430)):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((xx / W * .45 + yy / H * .55), 0, 1)[..., None]
    a = np.array(SNOW, np.float32) * (1 - t) + np.array((200, 213, 238), np.float32) * t
    r2 = ((xx - spot[0]) / W) ** 2 + ((yy - spot[1]) / H) ** 2; a += np.exp(-r2 / .05)[..., None] * np.array((14, 12, 8))
    for o, w_, s in ((.15, .05, 10), (.42, .08, 8), (.78, .04, 9)):
        u = (xx / W - yy / H * .6) - o; a += np.exp(-(u / w_) ** 2)[..., None] * s
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


SEG_NAMES = {"sorab": ("ಸೊರಬ", "Soraba"), "shikaripura": ("ಶಿಕಾರಿಪುರ", "Shikaripura"), "sagar": ("ಸಾಗರ", "Sagara"),
             "rural": ("ಶಿವಮೊಗ್ಗ ಗ್ರಾಮಾಂತರ", "Shivamogga Rural"), "shivamogga": ("ಶಿವಮೊಗ್ಗ", "Shivamogga"),
             "bhadravati": ("ಭದ್ರಾವತಿ", "Bhadravathi"), "byndoor": ("ಬೈಂದೂರು", "Byndoor"), "tirthahalli": ("ತೀರ್ಥಹಳ್ಳಿ", "Thirthahalli")}
ORDER = ["sorab", "shikaripura", "sagar", "byndoor", "tirthahalli", "rural", "bhadravati", "shivamogga"]


@functools.lru_cache(None)
def map_studio():
    """The map's studio (float RGB): the film's cool light, brighter where the map stands, a gentle vignette. No grid."""
    a = np.asarray(cool_bg((960, 460))).astype(np.float32)[..., :3]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pool = np.exp(-(((xx - 960) / 860) ** 2 + ((yy - 610) / 340) ** 2))[..., None]
    a = a * (1 - .36 * pool) + 255 * .36 * pool
    vig = np.clip(((xx - W / 2) / (W * .6)) ** 2 + ((yy - H * .5) / (H * .72)) ** 2, 0, 1.6)[..., None]
    return a * (1 - .10 * vig)


# soft ribbons of light drifting behind the map: height, wave, waves across, speed, phase, slant, width, strength
SILK = ((.19, .055, .8, .045, 0.0, .16, .05, .85), (.31, .04, 1.25, -.035, 1.7, -.08, .036, .55),
        (.86, .05, .7, .04, 3.1, -.18, .06, .65), (.95, .03, 1.1, -.03, 4.4, .10, .035, .4))


def silk(lt):
    """The ribbons of light at film time lt (0-1, full frame)."""
    h, w = H // 4, W // 4
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]; x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    out = np.zeros((h, w), np.float32)
    for y0, A, f, v, ph, sl, wd, k in SILK:
        yc = y0 + sl * (x - .5) + A * np.sin(2 * np.pi * (f * x + v * lt) + ph); dd = (y - yc) / wd
        out += k * (.6 * np.exp(-dd ** 2) + .45 * np.exp(-((dd - .8) / .14) ** 2))
    return np.asarray(Image.fromarray(out.astype(np.float32), "F").resize((W, H), Image.BILINEAR), np.float32)


_R = np.random.default_rng(23)
BOKEH = [(_R.uniform(0, W), _R.uniform(0, H), _R.uniform(18, 70), _R.uniform(-14, 14), _R.uniform(-18, -4), _R.uniform(.08, .2)) for _ in range(16)]
TWINK = [(_R.uniform(330, 1590), _R.uniform(180, 880), _R.uniform(0, 6.28), _R.uniform(2.2, 4.2)) for _ in range(12)]


@functools.lru_cache(4)
def _ang(cx, cy):
    """The angle of every half-size pixel round (cx, cy), from the top, clockwise, 0-1."""
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
    return ((np.arctan2(yy * 2 - cy, xx * 2 - cx) + math.pi / 2) / (2 * math.pi)) % 1.0


def _gold_band(img, m, cx, cy, prog, k=1.0, tip=True):
    """A gold line round the outside of mask m (half size), drawn clockwise from the top up to prog (0-1)."""
    band = np.asarray(ImageChops.subtract(m.filter(ImageFilter.MaxFilter(5)), m), np.float32)
    ang = _ang(round(cx / 8) * 8, round(cy / 8) * 8); band = band * (ang <= prog)
    al = Image.fromarray(band.astype(np.uint8), "L")
    glow = al.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 2.2)))
    for alpha, kk in ((glow, .9 * k), (al, k)):
        L_ = Image.new("RGBA", (W, H), GOLD + (0,)); L_.putalpha(alpha.resize((W, H), Image.BILINEAR).point(lambda v: int(v * kk))); img.alpha_composite(L_)
    if tip and prog < 1:                                                   # the bright tip as it draws
        near = (np.abs(ang - prog) < .012) & (band > 0)
        if near.any():
            ys, xs = np.nonzero(near); tx, ty = xs.mean() * 2, ys.mean() * 2
            tp = Image.new("RGBA", (80, 80), (0, 0, 0, 0)); ImageDraw.Draw(tp).ellipse((28, 28, 52, 52), fill=(255, 246, 222, 255))
            img.alpha_composite(tp.filter(ImageFilter.GaussianBlur(7)), (int(tx) - 40, int(ty) - 40))


class MapCool(Shot):
    """The constituency as one map of eight assembly segments, in a bright studio with soft ribbons of light (no grid).
    A gold line first draws the constituency's border on the floor; the map rises from it as a pale plate; then each
    segment in turn rises to its full height and takes its shade of blue while its name comes in on a pin. Gold lines
    reach out from Shivamogga to every segment, a light runs back along each into Shivamogga, ripples spread out from
    it over the floor, and the line under it says it: eight assembly segments, one Lok Sabha constituency."""
    bright = True
    PALE = (236, 240, 250)
    def render(self, t):
        lt = self.lt(t); D = self.dur
        rot = -.12 + .16 * (1 - eio(lt / D)); sc = 1.17 + .06 * eio(lt / D)
        P = lambda x, y, zz=0: proj(x, y, zz, rot=rot, sc=sc)
        segs = _segs(); sg = dict(segs)
        a = map_studio(); a = a + (255 - a) * silk(lt)[..., None] * .5               # the studio and its ribbons of light
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        B = Image.new("RGBA", (W, H)); db = ImageDraw.Draw(B)
        for x, y, r, vx, vy, k in BOKEH:                                            # soft lights drifting out of focus
            xx, yy = (x + vx * lt) % (W + 200) - 100, (y + vy * lt) % (H + 200) - 100
            db.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 255, 255, int(255 * k)))
        img.alpha_composite(B.filter(ImageFilter.GaussianBlur(10)))
        st = {n: 1.5 + .45 * k for k, n in enumerate(ORDER)}
        plate = ease((lt - .9) / .6)                                                # the map rises from the floor as a pale plate
        lit = {n: ease((lt - st[n]) / .45) for n in ORDER}
        zz = {n: 7 * plate + 23 * back((lt - st[n]) / .55, 1.1) + .01 for n in ORDER}   # then each segment to its full height
        fin = {n: NAVY if n == "shivamogga" else mix(ICE, NAVY2, ORDER.index(n) / 7) for n in ORDER}
        tops = {n: mix(self.PALE, fin[n], lit[n]) for n in ORDER}
        sx, sy = np.mean([p[0] for p in sg["shivamogga"]]), np.mean([p[1] for p in sg["shivamogga"]])
        F0 = P(sx, sy, 0); R_ = Image.new("RGBA", (W, H)); dr = ImageDraw.Draw(R_)
        for k in range(3):                                                          # ripples over the floor from Shivamogga
            u = clamp((lt - 6.85 - .42 * k) / 1.9)
            if 0 < u < 1:
                r = 90 + 1100 * ease(u); dr.ellipse((F0[0] - r, F0[1] - r * .5, F0[0] + r, F0[1] + r * .5), outline=CGOLD + (int(190 * (1 - u) ** 1.5),), width=3)
        img.alpha_composite(R_.filter(ImageFilter.GaussianBlur(1.2)))
        ob = eio((lt - .25) / 1.1)                                                  # the border, drawn on the floor first
        if ob > 0:
            m = Image.new("L", (W // 2, H // 2), 0); dm = ImageDraw.Draw(m)
            for n, ps in segs: dm.polygon([(p[0] / 2, p[1] / 2) for p in (P(x, y, 0) for x, y in ps)], fill=255)
            _gold_band(img, m, *P(*_mxy(), 0), ob, 1.0 - .4 * clamp((lt - 1.6) / .8))
        if plate > 0:
            Sh = Image.new("RGBA", (W, H)); ds = ImageDraw.Draw(Sh)
            for n, ps in segs: ds.polygon([P(x, y) for x, y in ps], fill=NAVY + (int(100 * plate),))
            img.alpha_composite(ImageChops.offset(Sh.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(5)).resize((W, H)), 12, 26))
            Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr); sides = []
            for n, ps in segs:
                b = [P(x, y) for x, y in ps]; tt_ = [P(x, y, zz[n]) for x, y in ps]
                for i in range(len(ps)):
                    j = (i + 1) % len(ps); ex, ey = ps[j][0] - ps[i][0], ps[j][1] - ps[i][1]; L2 = math.hypot(ex, ey) or 1
                    lam = clamp(.5 + .5 * ((ey / L2) * .5 + (-ex / L2) * .85))
                    sides.append(((b[i][1] + b[j][1]) / 2, [b[i], b[j], tt_[j], tt_[i]], mix(NAVY, STEEL, lam)))
            for _, poly, c in sorted(sides, key=lambda s_: s_[0]): d.polygon(poly, fill=c + (255,))
            for n in sorted(ORDER, key=lambda n: zz[n]):                           # lower tops first: a risen segment stands over them
                tt_ = [P(x, y, zz[n]) for x, y in sg[n]]; d.polygon(tt_, fill=tops[n] + (255,))
                d.line(tt_ + tt_[:1], fill=(255, 255, 255, 220), width=4); d.line(tt_ + tt_[:1], fill=NAVY + (255,), width=2)
            if plate < 1: Lr.putalpha(Lr.getchannel("A").point(lambda v: int(v * clamp(plate * 1.6))))
            img.alpha_composite(Lr)
        cen = {n: P(np.mean([p[0] for p in ps]), np.mean([p[1] for p in ps]), zz[n]) for n, ps in segs}
        fl = math.exp(-((lt - 6.95) / .28) ** 2)                                    # Shivamogga lights up as the lines arrive
        if fl > .02:
            G = Image.new("RGBA", (W, H)); dg = ImageDraw.Draw(G); tt_ = [P(x, y, zz["shivamogga"]) for x, y in sg["shivamogga"]]
            dg.polygon(tt_, fill=GOLD + (int(200 * fl),)); dg.line(tt_ + tt_[:1], fill=GOLD + (int(255 * fl),), width=5)
            img.alpha_composite(G.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(G.filter(ImageFilter.GaussianBlur(2)))
        sw = clamp((lt - 7.0) / 1.1)                                                # a light passes over the map
        if 0 < sw < 1:
            m = Image.new("L", (W // 2, H // 2), 0); dm = ImageDraw.Draw(m)
            for n, ps in segs: dm.polygon([(p[0] / 2, p[1] / 2) for p in (P(x, y, zz[n]) for x, y in ps)], fill=255)
            xx = np.arange(W // 2, dtype=np.float32)[None, :] + np.arange(H // 2, dtype=np.float32)[:, None] * .5
            c = lerp(80, W // 2 + 360, eio(sw)); band = np.exp(-((xx - c) / 70) ** 2) * math.sin(math.pi * sw) * .38
            al = Image.fromarray((band * np.asarray(m, np.float32)).astype(np.uint8), "L").resize((W, H), Image.BILINEAR)
            wl = Image.new("RGBA", (W, H), (255, 255, 255, 0)); wl.putalpha(al); img.alpha_composite(wl)
        pa = clamp((lt - 5.3) / 1.0)
        if pa > 0:                                           # gold lines from Shivamogga to every segment, and a light back along each
            A = Image.new("RGBA", (W, H)); da = ImageDraw.Draw(A); C = cen["shivamogga"]; dots = []
            arc = lambda X, Y, q: (C[0] + (X - C[0]) * q, C[1] + (Y - C[1]) * q - math.sin(q * math.pi) * 95)
            for j, n in enumerate(n_ for n_ in ORDER if n_ != "shivamogga"):
                X, Y = cen[n]; da.line([arc(X, Y, q) for q in np.linspace(0, pa, 40)], fill=CGOLD + (255,), width=3)
                u = clamp((lt - 6.25 - .05 * j) / .6)
                if 0 < u < 1: dots.append(arc(X, Y, 1 - eio(u)))
            img.alpha_composite(A.filter(ImageFilter.GaussianBlur(5))); img.alpha_composite(A)
            if dots:
                Dt = Image.new("RGBA", (W, H)); dd_ = ImageDraw.Draw(Dt)
                for x, y in dots: dd_.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 244, 214, 255))
                img.alpha_composite(Dt.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(Dt.filter(ImageFilter.GaussianBlur(2)))
        d = ImageDraw.Draw(img)
        for n, _ in segs:                                    # a pin pops up on each segment as it rises, with its name
            e = ease((lit[n] - .3) / .7)
            if e <= 0: continue
            X, Y = cen[n]; h = (118 if n == "rural" else 62) * e; nm = L(SEG_NAMES[n]); f = font(nm, "sansb", 23)
            d.line((X, Y, X, Y - h), fill=NAVY + (230,), width=2); d.ellipse((X - 8, Y - 8, X + 8, Y + 8), fill=CGOLD, outline=(255, 255, 255), width=3)
            w_ = f.getlength(nm); bx = (X - w_ / 2 - 14, Y - h - 40, X + w_ / 2 + 14, Y - h - 4)
            Bx = Image.new("RGBA", (W, H)); db = ImageDraw.Draw(Bx)
            db.rounded_rectangle(bx, 14, fill=(255, 255, 255, int(240 * e)), outline=NAVY2 + (int(255 * e),), width=2)
            db.text((X, Y - h - 22), nm, font=f, fill=NAVY + (int(255 * e),), anchor="mm"); img.alpha_composite(Bx); d = ImageDraw.Draw(img)
        Tw = Image.new("RGBA", (W, H)); dt = ImageDraw.Draw(Tw)                     # a few twinkles over the map
        for x, y, ph, sp in TWINK:
            k = max(0.0, math.sin(lt * sp + ph)) ** 10 * clamp((lt - 1.6) / .6)
            if k > .03:
                r = 4 + 10 * k; dt.line((x - r * 2.2, y, x + r * 2.2, y), fill=(255, 255, 255, int(220 * k)), width=2)
                dt.line((x, y - r * 2.2, x, y + r * 2.2), fill=(255, 255, 255, int(220 * k)), width=2); dt.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255, int(255 * k)))
        img.alpha_composite(Tw.filter(ImageFilter.GaussianBlur(.8)))
        head = L(("ಶಿವಮೊಗ್ಗ ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ", "SHIVAMOGGA LOK SABHA CONSTITUENCY"))
        rise(img, head, "sansb", 34 if LANG == "kn" else 30, NAVY2, W / 2, 78, lt, .3, .7, "c", dist=14)
        if lt > .6: ImageDraw.Draw(img).rectangle((W / 2 - 60 * ease((lt - .6) / .6), 134, W / 2 + 60 * ease((lt - .6) / .6), 137), fill=CGOLD)
        rise(img, L(("ಎಂಟು ವಿಧಾನಸಭಾ ಕ್ಷೇತ್ರಗಳು · ಒಂದು ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ", "8 assembly segments · one Lok Sabha constituency")),
             "serif2", 42, NAVY, W / 2, 955, lt, 5.6, .7, "c")
        return img.convert("RGB")


@functools.lru_cache(None)
def faint_map_bg():
    img = cool_bg().copy(); Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr)
    for n, ps in _segs():
        tt_ = [proj(x, y, 0, cx=640, cy=790, sc=1.05) for x, y in ps]; d.polygon(tt_, fill=ICE + (80,)); d.line(tt_ + tt_[:1], fill=mix(SKY, STEEL, .5) + (185,), width=2)
    img.alpha_composite(Lr)
    a = np.asarray(img).astype(np.float32); g = gauss(1460, 470, 420)[..., None] * .55
    a[..., :3] = a[..., :3] * (1 - g) + 255 * g
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


@functools.lru_cache(None)
def _arms(h=1010):
    p = photo("m:n-armsfolded"); p = p.crop(p.getbbox()); p = p.resize((round(p.width * h / p.height), h), Image.LANCZOS)
    a = p.getchannel("A"); lay = Image.new("RGBA", (W, H)); x = 1030
    sh = Image.new("RGBA", (W, H)); sh.paste(NAVY + (85,), (x + 34, H - h + 16), a); lay = Image.alpha_composite(lay, sh.filter(ImageFilter.GaussianBlur(28)))
    tmp = Image.new("RGBA", (W, H)); tmp.paste(p, (x, H - h), p); return Image.alpha_composite(lay, tmp)


def _person(img, lt, t0=.2):
    u = ease((lt - t0) / .9)
    if u <= 0: return
    P = _arms()
    if u < .999:
        P = P.transform((W, H), Image.AFFINE, (1, 0, -int((1 - u) * 60), 0, 1, 0)); P.putalpha(P.getchannel("A").point(lambda v: int(v * u)))
    img.alpha_composite(P)


class DevTitle(Shot):
    bright = True
    def render(self, t):
        lt = self.lt(t); img = faint_map_bg().copy(); _person(img, lt, 0.0)
        if LANG == "en":
            e = ease((lt - .3) / .6); x = 140
            for ch in "LOK SABHA":
                put(img, ch, "sansb", 36, STEEL, x, 268 + 14 * (1 - e), clamp(e * 1.4), halo=True); x += tw(ch, "sansb", 36) + 8
        else: rise(img, "ಲೋಕಸಭಾ ಕ್ಷೇತ್ರ", "sansb", 40, STEEL, 140, 262, lt, .3, halo=True)
        rise(img, L(("ಶಿವಮೊಗ್ಗ", "Shivamogga")), "serif", 126, NAVY, 136, 318, lt, .55, .7, halo=True)
        rise(img, L(("ಅಭಿವೃದ್ಧಿ ಕಾರ್ಯಗಳು", "Developments")), "serif2", 86 if LANG == "en" else 76, STEEL, 136, 454 if LANG == "en" else 470, lt, .9, .7, halo=True)
        if lt > 1.3:
            e = ease((lt - 1.3) / .7); d = ImageDraw.Draw(img)
            d.rectangle((142, 596, 142 + 120 * e, 601), fill=CGOLD); d.rectangle((272, 596, 272 + 248 * ease((lt - 1.5) / .7), 601), fill=SKY)
        rise(img, L(("ಬಿ. ವೈ. ರಾಘವೇಂದ್ರ · ಸಂಸದರು", "B. Y. Raghavendra · Member of Parliament")), "sans", 34, NAVY2, 142, 628, lt, 1.7, halo=True)
        return img.convert("RGB")


K8 = 8
@functools.lru_cache(None)
def glyph(kind, px):
    K = K8; m = Image.new("L", (100 * K, 100 * K), 0); d = ImageDraw.Draw(m); P = lambda pts: [(x * K, y * K) for x, y in pts]
    E = lambda x0, y0, x1, y1: (x0 * K, y0 * K, x1 * K, y1 * K)
    if kind == "edu":
        d.rectangle(E(30, 50, 70, 70), fill=255); d.ellipse(E(30, 60, 70, 80), fill=255)
        d.polygon(P([(50, 17), (97, 38), (50, 59), (3, 38)]), fill=0); d.polygon(P([(50, 21), (92, 38), (50, 55), (8, 38)]), fill=255)
        d.line([(86 * K, 39 * K), (86 * K, 66 * K)], fill=255, width=3 * K); d.ellipse(E(82, 62, 90, 76), fill=255)
    elif kind == "ind":
        d.polygon(P([(8, 88), (8, 46), (29, 58), (29, 46), (50, 58), (50, 46), (68, 57), (68, 20), (84, 20), (84, 88)]), fill=255)
        for x in (15, 35, 55): d.rectangle(E(x, 68, x + 9, 78), fill=0)
        d.ellipse(E(80, 6, 90, 16), fill=255); d.ellipse(E(89, 0, 97, 8), fill=255)
    elif kind == "infra":
        d.rectangle(E(4, 88, 96, 93), fill=255); d.rectangle(E(19, 22, 29, 88), fill=255)
        for yy in range(28, 84, 9): d.line([(20 * K, yy * K), (28 * K, (yy + 7) * K)], fill=0, width=int(1.7 * K))
        d.polygon(P([(19, 22), (24, 6), (29, 22)]), fill=255); d.rectangle(E(6, 20, 95, 26), fill=255)
        d.line([(24 * K, 7 * K), (93 * K, 20 * K)], fill=255, width=2 * K); d.line([(24 * K, 7 * K), (7 * K, 20 * K)], fill=255, width=2 * K)
        d.rectangle(E(7, 26, 16, 35), fill=255); d.rectangle(E(73, 26, 80, 30), fill=255)
        d.line([(76.5 * K, 30 * K), (76.5 * K, 43 * K)], fill=255, width=2 * K); d.rectangle(E(68, 43, 85, 49), fill=255)
        d.rectangle(E(36, 46, 56, 88), fill=255); d.rectangle(E(61, 57, 91, 88), fill=255)
        for xx in (40, 48):
            for yy in (51, 59, 67, 75): d.rectangle(E(xx, yy, xx + 4.5, yy + 4.5), fill=0)
        for xx in (65, 73.5, 82):
            for yy in (62, 70, 78): d.rectangle(E(xx, yy, xx + 4.5, yy + 4.5), fill=0)
    return m.resize((px, px), Image.LANCZOS)


# ------------------------------------------------------------ symbols: one set of shapes, shown flat (2D) or as solid models (3D)
SEA = ("boat", "berth", "riverwall")
PARK_CARS = ((13, 39), (13, 56), (43, 56), (43, 73))          # the car park's cars: their left end, the deck they stand on
PARK_LAMPS = [(x + 19.4, yb - 5.4) for x, yb in PARK_CARS[::-1]]  # and their headlights, from the lowest car up


@functools.lru_cache(None)
def sym_mask(kind, px, solid=False):
    """A symbol as a px x px mask: "station" (a station building with its clock tower, and its track), "plane" (an
    airliner taking off, over its runway), "riverwall" (a river's stone retaining wall with a railed walk, lamps and
    a tree on top, and the river in front), "parking" (a multi-level car park with cars on its decks, and its P sign),
    "park" (a tree and a bench), "bicycle", "campus" (a university), "mill" (a paper mill and a tree), "mortar", "flask", "cap", "depot"
    (a train in its shed) or "ring" (a ring road where three roads meet, round a station). The solid version, for
    the 3D model, leaves out the station's track (the model lies it on the floor) and the ring's lane marks (painted on)."""
    K = K8; m = Image.new("L", (100 * K, 100 * K), 0); d = ImageDraw.Draw(m)
    P = lambda pts: [(x * K, y * K) for x, y in pts]; E = lambda x0, y0, x1, y1: (x0 * K, y0 * K, x1 * K, y1 * K)
    if kind == "station":
        d.rectangle(E(46, 5, 54, 13), fill=255); d.rectangle(E(35, 12, 65, 18), fill=255)   # the clock tower, flat-topped
        d.rectangle(E(38, 17, 62, 72), fill=255)
        d.ellipse(E(41, 22, 59, 40), fill=0); d.ellipse(E(43.5, 24.5, 56.5, 37.5), fill=255)  # its clock
        d.line(P([(50, 31), (50, 26.5)]), fill=0, width=int(1.8 * K)); d.line(P([(50, 31), (53.8, 32.6)]), fill=0, width=int(1.8 * K))
        d.rectangle(E(5, 36, 95, 41), fill=255); d.rectangle(E(8, 40, 92, 72), fill=255)       # the hall
        for x in (13, 21, 29, 64, 72, 80):                                                     # its arched windows
            d.rectangle(E(x, 51, x + 5.5, 64), fill=0); d.ellipse(E(x, 48.2, x + 5.5, 53.8), fill=0)
        d.rectangle(E(44, 55, 56, 72), fill=0); d.ellipse(E(44, 49, 56, 61), fill=0)          # the door
        d.rectangle(E(3, 72, 97, 77), fill=255)                                                # the platform
        if not solid:                                                                          # and the track in front
            d.rectangle(E(3, 84, 97, 86.5), fill=255); d.rectangle(E(3, 93, 97, 95.5), fill=255)
            for x in range(5, 96, 7): d.rectangle(E(x, 82, x + 3, 97.5), fill=255)
    elif kind == "plane":                                                                      # an airliner taking off
        L_ = Image.new("L", m.size, 0); dl = ImageDraw.Draw(L_)
        dl.rounded_rectangle(E(22, 42, 88, 56), radius=7 * K, fill=255); dl.ellipse(E(78, 42, 97, 56), fill=255)   # the fuselage
        dl.polygon(P([(30, 42), (5, 39.5), (5, 44), (14, 52), (30, 56)]), fill=255)            # its tail, swept up
        dl.polygon(P([(7, 41), (4, 13), (13, 13), (29, 42)]), fill=255)                         # the fin
        dl.polygon(P([(24, 46), (10, 45.5), (3, 49.5), (9, 50), (26, 48.5)]), fill=255)        # the tailplane
        dl.polygon(P([(42, 52), (62, 52), (44, 75), (35, 75)]), fill=255)                       # the wing
        dl.rounded_rectangle(E(46, 57, 63, 65), radius=3.5 * K, fill=255)                        # its engine
        dl.rounded_rectangle(E(27, 46.2, 77, 48.6), radius=1.2 * K, fill=0)                      # the band of windows
        dl.polygon(P([(86, 45.8), (92.5, 45.8), (94.5, 49.2), (86.5, 49.2)]), fill=0)          # the cockpit
        m.paste(255, (0, 0), L_.rotate(9, Image.BICUBIC, center=(50 * K, 47 * K)))              # nose up
        if not solid:                                                                          # the runway under it
            d.rectangle(E(3, 88, 97, 90), fill=255)
            for x in range(6, 95, 9): d.rectangle(E(x, 93.5, x + 5, 95), fill=255)
    elif kind == "riverwall":                                                                  # a river's stone retaining wall, its walk on top
        d.ellipse(E(39, 2, 61, 24), fill=255); d.rectangle(E(48.2, 22, 51.8, 46), fill=255)      # a tree on its trunk
        d.polygon(P([(50, 31), (44.5, 25.5), (46, 24.5), (50, 28.5)]), fill=255)                  # and a branch
        for x in (16, 84):                                                                       # lamp posts
            d.rectangle(E(x - 1.2, 18, x + 1.2, 46), fill=255); d.ellipse(E(x - 4.2, 11, x + 4.2, 19.5), fill=255)
            d.rectangle(E(x - 3, 9, x + 3, 11.5), fill=255)
        d.rectangle(E(5, 33, 95, 35.5), fill=255); d.rectangle(E(5, 39.5, 95, 40.8), fill=255)   # the railing
        for x in np.arange(6, 94, 6.9): d.rectangle(E(x, 33, x + 1.6, 46), fill=255)
        d.polygon(P([(5, 46), (95, 46), (98, 80), (2, 80)]), fill=255)                           # the wall, leaning back
        rows = (46, 53, 60, 67, 74, 80)
        for i in range(5):                                                                       # its courses of stone
            if i: d.line(P([(2, rows[i]), (98, rows[i])]), fill=0, width=int(1.1 * K))
            for x in np.arange(9 + 6 * (i % 2), 93, 12): d.line(P([(x, rows[i] + .7), (x, rows[i + 1] - .7)]), fill=0, width=int(1.1 * K))
        if not solid:                                                                            # the river in front
            for y in (86.5, 93.5):
                d.line(P([(x, y + 1.5 * math.sin(x / 4.0)) for x in np.arange(3, 97.1, .7)]), fill=255, width=int(2.2 * K), joint="curve")
    elif kind == "depot":
        d.ellipse(E(6, 8, 94, 78), fill=255); d.rectangle(E(6, 43, 94, 90), fill=255)    # the shed
        d.ellipse(E(14, 16, 86, 70), fill=0); d.rectangle(E(14, 43, 86, 90), fill=0)
        d.rounded_rectangle(E(31, 36, 69, 81), radius=8 * K, fill=255)                   # the train in it
        d.rounded_rectangle(E(36.5, 42, 63.5, 56), radius=3 * K, fill=0)
        d.ellipse(E(36.5, 66, 43.5, 73), fill=0); d.ellipse(E(56.5, 66, 63.5, 73), fill=0)
        d.rectangle(E(34, 81, 66, 90), fill=255); d.rectangle(E(3, 90, 97, 95), fill=255)   # its wheels and the track
    elif kind == "ring":
        for deg in (90, 215, 330):                                                              # the roads that meet it
            c_, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg)); w_ = 7.5
            d.polygon(P([(50 + c_ * r - s_ * w * w_, 50 + s_ * r + c_ * w * w_) for r, w in ((30, -1), (52, -1), (52, 1), (30, 1))]), fill=255)
        d.ellipse(E(14, 14, 86, 86), fill=255); d.ellipse(E(32, 32, 68, 68), fill=0)              # the ring road
        for a_ in range(0, 360, 30) if not solid else (): d.arc(E(22.5, 22.5, 77.5, 77.5), a_ + 5, a_ + 19, fill=0, width=int(2.2 * K))
        d.rectangle(E(41, 48, 59, 59), fill=255); d.rectangle(E(46.5, 41, 53.5, 48), fill=255)  # the station in the middle
        d.rectangle(E(39.5, 46.5, 60.5, 49), fill=255)
    elif kind == "boat":                                                                       # a fishing boat, bow to the right
        d.polygon(P([(5, 58), (88, 55), (97, 49), (91, 66), (82, 78), (19, 78), (9, 70)]), fill=255)   # the hull
        d.line(P([(8, 64), (92, 60.5)]), fill=0, width=int(1.8 * K))                                  # its painted band
        d.rectangle(E(13, 37, 43, 58), fill=255); d.rectangle(E(10, 33.5, 46, 38), fill=255)          # the wheelhouse
        for x in (16, 24.5, 33): d.rectangle(E(x, 41, x + 6, 47.5), fill=0)                           # its windows
        d.rectangle(E(58.8, 10, 61.8, 56), fill=255)                                                   # the mast
        d.line(P([(60, 17), (87, 45)]), fill=255, width=int(2.6 * K))                                 # the derrick
        d.line(P([(60, 11), (95, 50)]), fill=255, width=int(1.2 * K)); d.line(P([(60, 11), (12, 34)]), fill=255, width=int(1.2 * K))
        d.polygon(P([(61.5, 10), (72, 13), (61.5, 16.5)]), fill=255)                                   # a pennant
        d.ellipse(E(66, 46, 76, 56), fill=255); d.ellipse(E(69, 49, 73, 53), fill=0)                   # the net drum
    elif kind == "berth":                                                                      # a berth: a quay crane over a cargo ship
        d.rectangle(E(3, 70, 40, 80), fill=255)                                                        # the quay
        d.line(P([(10, 70), (15, 27)]), fill=255, width=int(3.2 * K)); d.line(P([(33, 70), (28, 27)]), fill=255, width=int(3.2 * K))
        d.line(P([(12.5, 50), (30.5, 50)]), fill=255, width=int(2.4 * K))                              # the crane's legs and brace
        d.rectangle(E(8, 24, 36, 29), fill=255); d.rectangle(E(2, 17, 74, 21.5), fill=255)            # its portal beam and boom
        d.rectangle(E(14, 9, 31, 17), fill=255)                                                        # its machinery house
        d.line(P([(58, 21), (58, 31)]), fill=255, width=int(1.3 * K))                                  # the hoist rope
        d.rectangle(E(52, 31, 64, 33.5), fill=255); d.rectangle(E(51, 33.5, 65, 40), fill=255)        # a box on the spreader
        d.polygon(P([(36, 60), (98, 60), (94, 75), (42, 75)]), fill=255)                               # the ship's hull
        d.line(P([(38, 66), (96, 66)]), fill=0, width=int(1.6 * K))
        for r, (y0, y1) in enumerate(((52.5, 60), (45, 52.5))):                                        # boxes on its deck
            for x in np.arange(42 + 3 * r, 75, 9): d.rectangle(E(x, y0, x + 8.2, y1 - .8), fill=255)
        d.rectangle(E(84, 40, 95, 60), fill=255); d.rectangle(E(82.5, 37, 96.5, 41), fill=255)        # the bridge
        for x in (85.5, 89.5): d.rectangle(E(x, 43.5, x + 2.6, 47), fill=0)
        d.rectangle(E(88, 30, 91, 37), fill=255)                                                       # its funnel
    elif kind == "parking":                                                                    # a multi-level car park and its P sign
        for y0, y1 in ((20, 26), (39, 43), (56, 60), (73, 77)): d.rectangle(E(6, y0, 70, y1), fill=255)   # the roof and decks
        for x0 in (6, 36, 66): d.rectangle(E(x0, 20, x0 + 4, 86), fill=255)                   # on columns
        for x, yb in PARK_CARS:                                                                # cars parked on the decks
            d.rounded_rectangle(E(x, yb - 7.2, x + 20, yb - 2.4), radius=2.2 * K, fill=255)
            d.polygon(P([(x + 4.5, yb - 7), (x + 7.5, yb - 11), (x + 14, yb - 11), (x + 17, yb - 7)]), fill=255)
            if solid:                                                                          # their windows (too small on a line)
                d.polygon(P([(x + 6.3, yb - 7.7), (x + 8.2, yb - 10.2), (x + 10.3, yb - 10.2), (x + 10.3, yb - 7.7)]), fill=0)
                d.polygon(P([(x + 11.3, yb - 7.7), (x + 11.3, yb - 10.2), (x + 13.5, yb - 10.2), (x + 15.4, yb - 7.7)]), fill=0)
            for wx in (x + 5, x + 15): d.ellipse(E(wx - 2.6, yb - 5.2, wx + 2.6, yb), fill=255)
        d.rectangle(E(14, 77, 17, 86), fill=255); d.rectangle(E(17, 79.2, 34, 81), fill=255)  # the barrier at the way in
        d.rectangle(E(82.5, 26, 85.5, 86), fill=255)                                           # the pylon
        d.rounded_rectangle(E(73, 5, 95, 27), radius=3.5 * K, fill=255)                         # and its sign, the P cut through it
        fP = ImageFont.truetype(V + "fonts/" + FONT_FILES["en"]["sansb"], int(23 * K))
        bb = d.textbbox((0, 0), "P", font=fP); d.text((84 * K - (bb[0] + bb[2]) / 2, 16 * K - (bb[1] + bb[3]) / 2), "P", font=fP, fill=0)
    elif kind == "park":                                                                       # a park: a tree, a bench, the ground
        d.ellipse(E(5, 6, 47, 46), fill=255); d.rectangle(E(23.5, 40, 28.5, 84), fill=255)    # the tree on its trunk
        d.polygon(P([(26, 62), (15.5, 50.5), (18, 48.5), (27, 57.5)]), fill=255)              # a branch
        d.rounded_rectangle(E(52, 50, 94, 56), radius=1.5 * K, fill=255)                        # the bench's back
        d.rounded_rectangle(E(50, 63, 96, 68), radius=1.5 * K, fill=255)                        # its seat
        for x in (55, 88): d.rectangle(E(x, 56, x + 3, 63), fill=255); d.rectangle(E(x, 68, x + 3, 84), fill=255)
        d.rectangle(E(2, 84, 98, 89), fill=255)
    elif kind == "bicycle":                                                                    # a bicycle
        for wx in (23, 77):
            d.ellipse(E(wx - 17, 47, wx + 17, 81), fill=255); d.ellipse(E(wx - 12.5, 51.5, wx + 12.5, 76.5), fill=0)   # the wheels
            d.ellipse(E(wx - 3, 61, wx + 3, 67), fill=255)                                     # their hubs
        Rh, Bb, Sc, Hd, Fh = (23, 64), (49, 64), (42, 38), (70, 38), (77, 64)
        for a_, b_ in ((Rh, Bb), (Bb, Sc), (Sc, Rh), (Sc, Hd), (Hd, Bb), (Hd, Fh)): d.line(P([a_, b_]), fill=255, width=int(4 * K))
        for q in (Bb, Sc, Hd): d.ellipse(E(q[0] - 2, q[1] - 2, q[0] + 2, q[1] + 2), fill=255)
        d.ellipse(E(44, 59, 54, 69), fill=255)                                                 # the chainring
        d.line(P([(42, 38), (40, 29)]), fill=255, width=int(3.4 * K)); d.rounded_rectangle(E(31, 26, 48, 31), radius=2.5 * K, fill=255)   # saddle
        d.line(P([(70, 38), (68, 27)]), fill=255, width=int(3.4 * K)); d.rounded_rectangle(E(62, 24, 76, 28.5), radius=2 * K, fill=255)  # handlebar
    elif kind == "campus":                                                                     # a university: columns, pediment and flag
        d.rectangle(E(5, 82, 95, 87), fill=255); d.rectangle(E(9, 77, 91, 82.5), fill=255)     # its steps
        for x in (15, 27.6, 40.2, 54.8, 67.4, 80):                                             # the columns
            d.rectangle(E(x, 47, x + 5, 78), fill=255); d.rectangle(E(x - 1.2, 45.5, x + 6.2, 49), fill=255)
        d.rectangle(E(10, 40, 90, 46), fill=255); d.polygon(P([(7, 40.5), (50, 19), (93, 40.5)]), fill=255)
        d.ellipse(E(45.5, 27.5, 54.5, 36.5), fill=0)                                           # a round window
        d.rectangle(E(49.1, 4, 50.9, 21), fill=255); d.polygon(P([(50.5, 4), (63, 7.6), (50.5, 11.5)]), fill=255)
    elif kind == "mill":                                                                       # a paper mill, still, with a tree beside it
        d.rectangle(E(2, 84, 98, 88), fill=255)
        d.polygon(P([(6, 85), (6, 52), (22, 39), (22, 52), (38, 39), (38, 52), (54, 39), (54, 85)]), fill=255)   # its saw-tooth roof
        for x in (10.5, 26.5, 42.5): d.rectangle(E(x, 60, x + 7.5, 70), fill=0)                 # windows
        d.polygon(P([(58.5, 85), (60.5, 13), (68.5, 13), (70.5, 85)]), fill=255); d.rectangle(E(58.8, 10, 70.2, 14.5), fill=255)  # the chimney
        d.ellipse(E(74, 44, 97, 70), fill=255); d.rectangle(E(83.9, 66, 87.1, 85), fill=255)     # the tree
        d.polygon(P([(85.5, 77), (78.5, 69.5), (80.5, 68), (86, 73)]), fill=255)
    elif kind == "mortar":                                                                     # Ayush: a mortar, its pestle and a leaf
        d.rounded_rectangle(E(12, 44, 82, 52), radius=3 * K, fill=255)
        d.polygon(P([(18, 51), (76, 51), (69, 74), (58, 82), (36, 82), (25, 74)]), fill=255)
        d.rounded_rectangle(E(30, 82, 64, 90), radius=2 * K, fill=255)
        d.line(P([(52, 45), (72, 12)]), fill=255, width=int(8 * K)); d.ellipse(E(66.5, 5.5, 78.5, 17.5), fill=255)
        d.polygon(P([(31, 45), (15, 34), (12, 15), (28, 21), (35, 34)]), fill=255); d.line(P([(33, 44), (18, 21)]), fill=0, width=int(1.8 * K))
    elif kind == "flask":                                                                      # science: a flask with bubbles
        d.rounded_rectangle(E(36, 6, 64, 14), radius=3 * K, fill=255); d.rectangle(E(42, 12, 58, 40), fill=255)
        d.polygon(P([(42, 38), (58, 38), (85, 82), (81, 91), (19, 91), (15, 82)]), fill=255)
        d.line(P([(28, 66), (72, 66)]), fill=0, width=int(3 * K))
        for x, y, r in ((40, 78, 4.2), (56, 75, 5.4), (64, 85, 3.4)): d.ellipse(E(x - r, y - r, x + r, y + r), fill=0)
    elif kind == "cap": m = glyph("edu", 100 * K)                                             # colleges: a graduation cap
    if kind in SEA and not solid:                                                              # water under it (the model has waves)
        for yy in (86, 93):
            d.line([(x * K, (yy + 1.7 * math.sin(x / 3.6)) * K) for x in np.arange(4, 96.5, .5)], fill=255, width=int(2.2 * K))
    return m.resize((px, px), Image.LANCZOS)


def _persp(src, dst):
    """Image.transform PERSPECTIVE coefficients that take output points dst back to input points src."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]; B += [u, v]
    return tuple(np.linalg.solve(np.array(A, float), np.array(B, float)))


SYM_PX = 640


@functools.lru_cache(4)
def _sym_parts(kind):
    """The symbol's mask at SYM_PX, the outward normal of its walls (x, and y up), its rim, and the angle of every
    pixel round its centre (0-1, clockwise from the top) for drawing the outline in."""
    m = sym_mask(kind, SYM_PX, True)
    b = np.asarray(m.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    gy, gx = np.gradient(b); ln = np.hypot(gx, gy) + 1e-4
    rim = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(9)))
    yy, xx = np.mgrid[0:SYM_PX, 0:SYM_PX].astype(np.float32) - SYM_PX / 2
    ang = ((np.arctan2(yy, xx) + math.pi / 2) / (2 * math.pi)) % 1.0
    return m, (-gx / ln).astype(np.float32), (gy / ln).astype(np.float32), rim, ang


@functools.lru_cache(4)
def _sym_paint(kind):
    """Marks painted on a model's face (the ring road's lane marks), or None."""
    if kind != "ring": return None
    K = K8; m = Image.new("L", (100 * K, 100 * K), 0); d = ImageDraw.Draw(m)
    for a_ in range(0, 360, 30): d.arc((22.5 * K, 22.5 * K, 77.5 * K, 77.5 * K), a_ + 5, a_ + 19, fill=255, width=int(2.2 * K))
    return (np.asarray(m.resize((SYM_PX, SYM_PX), Image.LANCZOS), np.float32) / 255)[..., None]


def _sym_pt(size, yaw, pitch, X, Y, Z, dc=7.0):
    """Where the model's point (X, Y, Z) lands on screen, from the model's centre."""
    cy_, sy_, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch); f = size / 2 * dc
    x1 = X * cy_ + Z * sy_; z1 = -X * sy_ + Z * cy_; y2 = Y * cp - z1 * sp; z2 = Y * sp + z1 * cp
    return f * x1 / (dc - z2), -f * y2 / (dc - z2)


def _sym_xf(size, yaw, pitch, z, out, dc=7.0):
    """Coefficients that put the symbol's plane at depth z, turned by yaw and tilted by pitch, size px across,
    in the middle of an out x out canvas."""
    cy_, sy_, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch); f = size / 2 * dc; c = out / 2; dst = []
    for X, Y in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        x1 = X * cy_ + z * sy_; z1 = -X * sy_ + z * cy_; y2 = Y * cp - z1 * sp; z2 = Y * sp + z1 * cp
        dst.append((c + f * x1 / (dc - z2), c - f * y2 / (dc - z2)))
    return _persp([(0, 0), (SYM_PX, 0), (SYM_PX, SYM_PX), (0, SYM_PX)], dst)


def sym3d(kind, size, yaw, depth, pitch=.2, face=(250, 247, 240), wall=GOLD, sheen=-1.0, out=None):
    """The symbol as a solid model: its walls stacked from the back to the face, each lit by its outward normal,
    then the face, with a gold rim and a sheen that crosses it as it turns. Returns an out x out RGBA image."""
    out = out or int(size * 1.5); m, nx, ny, rim, _ = _sym_parts(kind)
    cy_, sy_, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Lx, Ly, Lz = -.42, .62, .66; n_ = math.sqrt(Lx * Lx + Ly * Ly + Lz * Lz)
    wx = nx * cy_; wz = -nx * sy_; wy2 = ny * cp - wz * sp; wz2 = ny * sp + wz * cp
    dif = np.clip((wx * Lx + wy2 * Ly + wz2 * Lz) / n_, 0, 1); spec = dif ** 24
    can = Image.new("RGBA", (out, out), (0, 0, 0, 0)); dz = depth / 2; ma = np.asarray(m)
    if depth > .004:
        n = int(clamp(size / 2 * depth * .9, 6, 44)); shades = []
        for k3 in (.5, .74, 1.0):                                           # the walls darken toward the back
            sh = (.28 + .72 * dif)[..., None] * np.array(wall, np.float32) * k3 + spec[..., None] * 110
            shades.append(Image.fromarray(np.dstack([np.clip(sh, 0, 255).astype(np.uint8), ma]), "RGBA"))
        for i in range(n):
            z = -dz + depth * i / n
            can.alpha_composite(shades[min(2, 3 * i // n)].transform((out, out), Image.PERSPECTIVE, _sym_xf(size, yaw, pitch, z, out), Image.BILINEAR))
    yy = np.linspace(0, 1, SYM_PX, dtype=np.float32)[:, None]; xx = np.linspace(0, 1, SYM_PX, dtype=np.float32)[None, :]
    g = (1 - .12 * yy + 0 * xx)[..., None] * np.array(face, np.float32)
    band = np.exp(-(((xx + .6 * yy) / 1.6 - (.5 + sheen)) / .07) ** 2) * .6
    g = g + (255 - g) * band[..., None]
    r = (np.asarray(rim, np.float32) / 255 * .85)[..., None]; g = g * (1 - r) + np.array((236, 186, 84), np.float32) * r
    p = _sym_paint(kind)
    if p is not None: g = g * (1 - p) + np.array(GOLD, np.float32) * p
    F = Image.fromarray(np.dstack([np.clip(g, 0, 255).astype(np.uint8), ma]), "RGBA")
    can.alpha_composite(F.transform((out, out), Image.PERSPECTIVE, _sym_xf(size, yaw, pitch, dz, out), Image.BILINEAR))
    return can


@functools.lru_cache(None)
def sym_bg():
    """A dark page with no photo: deep navy, lit from behind the symbol on the right."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - 1440) / 640) ** 2 + ((yy - 470) / 440) ** 2))[..., None]
    a = np.array((11, 16, 36), np.float32) * (1 - g) + np.array((44, 60, 104), np.float32) * g
    v = np.clip(((xx - W * .5) / (W * .62)) ** 2 + ((yy - H * .5) / (H * .7)) ** 2, 0, 1.5)[..., None]
    return Image.fromarray(np.clip(a * (1 - .32 * v), 0, 255).astype(np.uint8)).convert("RGBA")


@functools.lru_cache(None)
def sym_bg_light():
    """A light page with no photo: the light page's ground, with a cool glow behind the symbol on the right."""
    a = np.asarray(light_bg().convert("RGB")).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - 1440) / 640) ** 2 + ((yy - 520) / 440) ** 2))[..., None] * .55
    a = a * (1 - g) + np.array(ICE, np.float32) * g
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


_R2 = np.random.default_rng(31)
SYM_GLINT = [(_R2.uniform(-380, 380), _R2.uniform(-300, 260), _R2.uniform(0, 6.28), _R2.uniform(2.0, 3.6)) for _ in range(9)]
SYM_FLOOR = {"station": -.54, "depot": -.9, "ring": -1.0, "boat": -.56, "berth": -.6, "plane": -.86, "riverwall": -.6,
             "parking": -.72, "park": -.78, "bicycle": -.62, "campus": -.74, "mill": -.76}   # the plane flies above its shadow      # where each model's foot is (y, in model units)
SYM_SEGS = ((0.0, 3.4), (4.1, 5.5), (6.2, 99.0))             # when each of a page's symbols holds the stage (film s)
SYM_REST = ((-.44, -.12), (-.38, .06), (-.30, .16))          # and how it turns while it does
FLIP = .7


def _sym_rest(i, lt):
    a, b = SYM_SEGS[i]; y0, y1 = SYM_REST[i]
    if i == 0: return y0 * ease((lt - 1.25) / 1.1) + (y1 - y0) * eio((lt - 2.35) / (b - 2.35))
    return y0 + (y1 - y0) * eio((lt - a) / (min(b, a + 2.2) - a))


def sym_sched(kinds, lt):
    """Which of a page's symbols is the model at lt and how it is turned: kind, yaw, then the symbol it is turning
    from and to with how far through the turn it is (0 when resting), and how far it is from edge-on (1 when resting)."""
    n = len(kinds)
    for i in range(n):
        a, b = SYM_SEGS[i]
        if i == n - 1 or lt < b: return kinds[i], _sym_rest(i, lt), kinds[i], kinds[i], 0.0, 1.0
        if lt < SYM_SEGS[i + 1][0]:
            u = (lt - b) / FLIP
            if u < .5: y = _sym_rest(i, b); return kinds[i], y + (1.5 - y) * (2 * u) ** 2, kinds[i], kinds[i + 1], u, 1 - 2 * u
            v = 2 * u - 1; y = _sym_rest(i + 1, SYM_SEGS[i + 1][0])
            return kinds[i + 1], -1.5 + (y + 1.5) * (1 - (1 - v) ** 2), kinds[i], kinds[i + 1], u, v


def sym_focus(n, lt):
    """How strongly each line's 2D symbol is lit: the one whose model is on the stage."""
    out = []
    for j in range(n):
        a, b = SYM_SEGS[j]; a = max(a, 2.5)
        out.append(clamp((lt - a) / .4) * (1 - (clamp((lt - b) / .4) if j < n - 1 else 0)))
    return out


def sym_stage(kinds, lt, D, cx=1440, fy=770, size=600, pitch=.2, light=False):
    """A page's symbols: the first one's outline draws in gold (2D), it fills, then it is pulled out into a solid
    model (3D) standing on a lit floor and turning slowly; later it flips round to become each of the others in
    turn, as each line's 2D symbol lights up. The station stands behind a track laid on the floor, and lights run
    round the ring road."""
    img = (sym_bg_light() if light else sym_bg()).copy(); out = int(size * 1.6)
    kind, yaw, k0, k1, u, rest = sym_sched(kinds, lt)
    if len(kinds) == 1: yaw = -.44 * ease((lt - 1.25) / 1.1) + .64 * eio((lt - 2.35) / max(1.0, D - 2.35))   # one model: it keeps turning
    C_POOL, C_SHADE, C_RING = ((STEEL, 60), NAVY + (95,), CGOLD) if light else ((GOLD, 80), (4, 7, 18, 170), GOLD)
    depth = .26 * back((lt - 1.25) / 1.0, 1.1); dz = depth / 2
    foot = lambda k: _sym_pt(size, 0, pitch, 0, SYM_FLOOR[k], 0)[1]
    cy = fy - lerp(foot(k0), foot(k1), eio(u)) + 6 * math.sin(lt * 1.6) * clamp(lt - 2.2)   # the model's foot on the floor
    po = ease((lt - 1.3) / .8)
    if po > 0:                                                                     # its pool of light, shadow and ripples
        F = Image.new("RGBA", (W, H)); df = ImageDraw.Draw(F)
        df.ellipse((cx - 360, fy - 70, cx + 360, fy + 70), fill=C_POOL[0] + (int(C_POOL[1] * po),))
        img.alpha_composite(F.filter(ImageFilter.GaussianBlur(44)))
        S2 = Image.new("RGBA", (W, H)); ds = ImageDraw.Draw(S2)
        ds.ellipse((cx - 260, fy - 20, cx + 260, fy + 20), fill=C_SHADE[:3] + (int(C_SHADE[3] * po),))
        img.alpha_composite(S2.filter(ImageFilter.GaussianBlur(14)))
        R = Image.new("RGBA", (W, H)); dr = ImageDraw.Draw(R)
        for t_ in [1.95, 2.5] + [SYM_SEGS[i][0] + .05 for i in range(1, len(kinds))]:
            for k in range(2):
                q = clamp((lt - t_ - .5 * k) / 2.1)
                if 0 < q < 1:
                    r = 220 + 560 * ease(q); dr.ellipse((cx - r, fy - r * .15, cx + r, fy + r * .15), outline=C_RING + (int(150 * (1 - q) ** 1.4),), width=2)
        img.alpha_composite(R.filter(ImageFilter.GaussianBlur(1)))
    if kind in SEA and po > 0:                                                     # water: waves running across the floor round its foot
        Wv = Image.new("RGBA", (W, H)); dw = ImageDraw.Draw(Wv); fl = SYM_FLOOR[kind]; wc = STEEL if light else (176, 198, 240)
        Q = lambda X, Z: (lambda p: (cx + p[0], cy + p[1]))(_sym_pt(size, yaw, pitch, X, fl, Z))
        for j, Z in enumerate(np.arange(-.55, .76, .13)):
            Xs = np.arange(-1.6, 1.61, .05); pts = [Q(X, Z + .03 * math.sin(X * 6.5 + lt * 2.4 + j * 1.7)) for X in Xs]
            for X, a_, b_ in zip(Xs, pts, pts[1:]):
                k = clamp((1.65 - abs(X)) / .7) * clamp((.85 - abs(Z - .1)) / .45) * po
                if k > .02: dw.line([a_, b_], fill=wc + (int((150 if light else 120) * k),), width=3)
        img.alpha_composite(Wv.filter(ImageFilter.GaussianBlur(1.2)))
    ox, oy = int(cx - out / 2), int(cy - out / 2)
    fa = ease((lt - .8) / .6)                                                      # the face fills in after the outline
    if fa > 0:
        M = sym3d(kind, size, yaw, depth, pitch, face=(40, 56, 98) if light else (250, 247, 240), sheen=yaw * 1.25, out=out)
        if fa < 1: M.putalpha(M.getchannel("A").point(lambda v: int(v * fa)))
        img.alpha_composite(M, (ox, oy))
    tk = po * (1 - eio(u * 2) if k0 == "station" else (eio(u * 2 - 1) if k1 == "station" else 0)) if "station" in (k0, k1) else 0
    if tk > .01:                                                                   # the station's track, laid on the floor in front
        T = Image.new("RGBA", (W, H)); dt = ImageDraw.Draw(T); fl = SYM_FLOOR["station"]
        Q = lambda X, Z: (lambda p: (cx + p[0], cy + p[1]))(_sym_pt(size, yaw, pitch, X, fl, Z))
        for X in np.arange(-1.2, 1.21, .15):
            a_ = int(200 * tk * clamp((1.32 - abs(X)) / .45))
            dt.polygon([Q(X - .03, dz + .1), Q(X + .03, dz + .1), Q(X + .03, dz + .46), Q(X - .03, dz + .46)], fill=DGOLD + (a_,))
        for Z in (dz + .17, dz + .39):
            for X in np.arange(-1.3, 1.3, .1):
                a_ = int(255 * tk * clamp((1.36 - abs(X + .05)) / .45)); dt.line([Q(X, Z), Q(X + .1, Z)], fill=GOLD + (a_,), width=5)
        img.alpha_composite(T.filter(ImageFilter.GaussianBlur(4))); img.alpha_composite(T)
    if kind == "ring" and rest > .6:                                               # lights running round the ring road
        Lr = Image.new("RGBA", (W, H)); dl = ImageDraw.Draw(Lr); kk = clamp((rest - .6) / .4)
        for i in range(10):
            th = i * 2 * math.pi / 10 + lt * (.9 if i % 2 else -.7)
            x, y = _sym_pt(size, yaw, pitch, .55 * math.cos(th), .55 * math.sin(th), dz + .01)
            dl.ellipse((cx + x - 7, cy + y - 7, cx + x + 7, cy + y + 7), fill=(255, 244, 214, int(255 * kk)))
        img.alpha_composite(Lr.filter(ImageFilter.GaussianBlur(6))); img.alpha_composite(Lr.filter(ImageFilter.GaussianBlur(1.5)))
    if kind == "parking" and rest > .6:                                            # the cars' headlights come on, one by one
        Lh = Image.new("RGBA", (W, H)); dh = ImageDraw.Draw(Lh); kk = clamp((rest - .6) / .4)
        for i, (hx, hy) in enumerate(PARK_LAMPS):
            q = ease((lt - 2.45 - .3 * i) / .3) * kk
            if q <= 0: continue
            x, y = _sym_pt(size, yaw, pitch, hx / 50 - 1, 1 - hy / 50, dz + .01); r = 6 + 3 * q
            dh.ellipse((cx + x - r, cy + y - r, cx + x + r, cy + y + r), fill=(255, 244, 214, int(255 * q)))
        img.alpha_composite(Lh.filter(ImageFilter.GaussianBlur(10))); img.alpha_composite(Lh.filter(ImageFilter.GaussianBlur(1.5)))
    if 0 < u < 1:                                                                  # a flash as it turns edge-on
        k = math.exp(-((u - .5) / .13) ** 2)
        G = Image.new("RGBA", (W, H)); ImageDraw.Draw(G).ellipse((cx - 70, cy - 220, cx + 70, cy + 220), fill=((255, 214, 140) if light else (255, 240, 205)) + (int(230 * k),))
        img.alpha_composite(G.filter(ImageFilter.GaussianBlur(36)))
    tr = eio((lt - .15) / 1.0); ol = 1 - ease((lt - 1.3) / .5)                      # the first outline, drawn round from the top
    if tr > 0 and ol > 0:
        m, _, _, rim, ang = _sym_parts(kinds[0]); xf = _sym_xf(size, 0, pitch, 0, out)
        band = np.asarray(rim, np.float32) * (ang <= tr) * ol
        a = Image.fromarray(band.astype(np.uint8), "L").transform((out, out), Image.PERSPECTIVE, xf, Image.BILINEAR)
        glow = a.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v * 2.4)))
        for al in (glow, a):
            Lr = Image.new("RGBA", (out, out), GOLD + (0,)); Lr.putalpha(al); img.alpha_composite(Lr, (ox, oy))
        if tr < 1:
            near = np.asarray(rim, np.float32) * (np.abs(ang - tr) < .015)
            tip = Image.fromarray(near.astype(np.uint8), "L").transform((out, out), Image.PERSPECTIVE, xf, Image.BILINEAR)
            tip = tip.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(8)).point(lambda v: min(255, v * 4))
            Lr = Image.new("RGBA", (out, out), (255, 246, 222, 0)); Lr.putalpha(tip); img.alpha_composite(Lr, (ox, oy))
    Tw = Image.new("RGBA", (W, H)); dt = ImageDraw.Draw(Tw)                        # a few glints round it
    for gx, gy, ph, sp in SYM_GLINT:
        k = max(0.0, math.sin(lt * sp + ph)) ** 12 * clamp((lt - 2.2) / .6)
        if k > .03:
            x, y = cx + gx, fy - 300 + gy; r = 5 + 12 * k; gc = DGOLD if light else (255, 240, 200)
            dt.line((x - r * 2, y, x + r * 2, y), fill=gc + (int(230 * k),), width=2)
            dt.line((x, y - r * 2, x, y + r * 2), fill=gc + (int(230 * k),), width=2)
            dt.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(GOLD if light else (255, 255, 255)) + (int(255 * k),))
    img.alpha_composite(Tw.filter(ImageFilter.GaussianBlur(.8)))
    return img


MED = {"kn": ([("ಶಿವಮೊಗ್ಗ ಮತ್ತು ಕ್ಷೇತ್ರಗಳ", "serif", 66, NAVY), ("ಪರಿವರ್ತನೆ", "serif2", 46, STEEL)], 1.25,
              [("infra", ["ಮೂಲಸೌಕರ್ಯ", "ಅಭಿವೃದ್ಧಿ"]), ("edu", ["ಶಿಕ್ಷಣ"]), ("ind", ["ಕೈಗಾರಿಕೆ"])], "ಉತ್ತಮ ನಾಳೆಯ ಭಾರತಕ್ಕಾಗಿ"),
       "en": ([("Transforming Shivamogga", "serif", 66, NAVY), ("and its constituencies", "serif2", 46, STEEL)], 1.22,
              [("infra", ["Infrastructure", "development"]), ("edu", ["Education"]), ("ind", ["Industries"])], "for a better next India")}


@functools.lru_cache(None)
def _medal(kind, i):
    """One medallion (white ring, navy disc, gold inner ring, white glyph) with its shadow, 300 x 300."""
    r = 88; S_ = 300; c = S_ // 2; im = Image.new("RGBA", (S_, S_), (0, 0, 0, 0))
    sh = Image.new("L", (S_, S_), 0); ImageDraw.Draw(sh).ellipse((c - r - 12, c - r - 2, c + r + 12, c + r + 22), fill=70)
    im.paste(NAVY + (255,), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.ellipse((c - r - 12, c - r - 12, c + r + 12, c + r + 12), fill=(255, 255, 255)); d.ellipse((c - r - 12, c - r - 12, c + r + 12, c + r + 12), outline=ICE, width=3)
    d.ellipse((c - r, c - r, c + r, c + r), fill=NAVY); d.ellipse((c - r + 7, c - r + 7, c + r - 7, c + r - 7), outline=CGOLD, width=2)
    im.paste((255, 255, 255), (c - 48, c - 50), glyph(kind, 96)); return im


class Medallions(Shot):
    bright = True
    def render(self, t):
        lt = self.lt(t); img = faint_map_bg().copy(); _person(img, 9.0)
        head, gap, items, tag = MED[LANG]; y = 190
        for j, (s, k, sz, col) in enumerate(head):
            rise(img, s, k, sz, col, 140, y, lt, .1 + .2 * j, .6, halo=True); y += int(sz * gap)
        cy = 540; xs = [262, 572, 882]; r = 88
        p = ease((lt - .5) / 1.2)
        if p > 0:
            Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr); xe = 150 + 845 * p
            for x in range(150, int(xe), 2): d.line((x, cy, x + 2, cy), fill=CGOLD + (int(255 * min(1, (x - 150) / 90, (995 - x) / 90)),), width=3)
            for x in (417, 727):
                if xe > x: d.ellipse((x - 6, cy - 6, x + 6, cy + 6), fill=CGOLD)
            img.alpha_composite(Lr)
        lsz = 36
        while max(tw(s_, "sansb", lsz) for _, ls in items for s_ in ls) > 290: lsz -= 1
        for i, (k, ls) in enumerate(items):
            t0 = 1.0 + .45 * i; e = ease((t0 and (lt - t0)) / .5)
            if e <= 0: continue
            sc = .55 + .45 * e + .08 * math.sin(math.pi * clamp((lt - t0) / .5)); m = _medal(k, i)
            m = m.resize((round(300 * sc), round(300 * sc)), Image.BICUBIC)
            if e < .999: m.putalpha(m.getchannel("A").point(lambda v: int(v * e)))
            img.alpha_composite(m, (int(xs[i] - m.width / 2), int(cy - m.height / 2)))
            rise(img, f"0{i + 1}", "sansb", 24, CGOLD, xs[i], cy + r + 30, lt, t0 + .3, .5, "c", halo=True, dist=12)
            for j, s_ in enumerate(ls):
                rise(img, s_, "sansb", lsz, NAVY, xs[i], cy + r + 62 + j * 42, lt, t0 + .4 + .1 * j, .5, "c", halo=True, dist=12)
        e = eio((lt - 2.9) / 1.2)
        if e > 0:     # the tagline wipes in from the left
            Lr = Image.new("RGBA", (W, H)); put(Lr, tag, "serif2", 56, NAVY2, 140, 850, halo=True)
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((0, 0, 100 + 1100 * e, H), fill=255)
            Lr.putalpha(ImageChops.multiply(Lr.getchannel("A"), m.filter(ImageFilter.GaussianBlur(20)))); img.alpha_composite(Lr)
        if lt > 3.8:
            uy = 932 if LANG == "en" else int(850 + font(tag, "serif2", 56).getbbox(tag)[3] + 18)
            ImageDraw.Draw(img).rectangle((142, uy, 142 + 120 * ease((lt - 3.8) / .6), uy + 5), fill=CGOLD)
        return img.convert("RGB")


# ============================================================ the temple chapter's opening
def mandala(lt, frac, cx, cy):
    Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr)
    rings = [(120, 12, 40), (200, 16, 58), (290, 24, 70), (380, 32, 80)]
    tot = sum(n for _, n, _ in rings); shown = int(tot * frac); c = 0
    for j, (R, n, pl) in enumerate(rings):
        d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=TGOLD + (110,), width=2)
        for i in range(n):
            if c >= shown: break
            c += 1; a = 2 * math.pi * i / n + lt * .12 * (1 if j % 2 else -1)
            px, py = cx + math.cos(a) * (R + pl * .5), cy + math.sin(a) * (R + pl * .5); pts = []
            for u in range(24):
                th = 2 * math.pi * u / 24; ex, ey = pl * .5 * math.cos(th), pl * .18 * math.sin(th)
                pts.append((px + ex * math.cos(a) - ey * math.sin(a), py + ex * math.sin(a) + ey * math.cos(a)))
            d.polygon(pts, outline=TGOLD + (150,))
    return Lr


@functools.lru_cache(None)
def _ivory():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = np.exp(-((xx - 1400) ** 2 + (yy - 470) ** 2) / (2 * 520 ** 2))
    a = np.zeros((H, W, 3), np.float32) + np.array([246, 238, 222]); a += g[..., None] * np.array([9, 14, 30]); a = a * (1 - .18 * ((yy / H) ** 2))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


@functools.lru_cache(None)
def _namaste(h=1010):
    p = photo("m:n-namaste"); p = p.crop(p.getbbox()); return p.resize((round(p.width * h / p.height), h), Image.LANCZOS)


class TempleIntro(Shot):
    bright = True
    def __init__(self, t0, t1, num, **kw):
        super().__init__(t0, t1, **kw); self.num = num
    def render(self, t):
        lt = self.lt(t); img = _ivory().copy()
        R = Image.new("L", (W // 4, H // 4)); dr = ImageDraw.Draw(R)
        for i in range(14):
            an = i / 14 * 2 * math.pi + lt * .08; c = (350, 117.5)
            dr.polygon([c, (c[0] + 400 * math.cos(an - .05), c[1] + 400 * math.sin(an - .05)), (c[0] + 400 * math.cos(an + .05), c[1] + 400 * math.sin(an + .05))], fill=int(55 * ease(lt / 1.2)))
        R = R.filter(ImageFilter.GaussianBlur(8)).resize((W, H), Image.BILINEAR)
        img.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), c) for c in (255, 214, 140)] + [R]))
        img.alpha_composite(mandala(lt, ease(lt / 2.0), 1400, 470))
        if lt > .45:
            u = ease((lt - .45) / 1.1); p = _namaste(); h = p.height; al = p.getchannel("A")
            sh = Image.new("RGBA", (W, H)); sh.paste((70, 40, 10, int(70 * u)), (1400 - p.width // 2 + 18, H - h + 30), al.filter(ImageFilter.GaussianBlur(14)))
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
            Pp = Image.new("RGBA", (W, H)); Pp.paste(p, (1400 - p.width // 2, H - h + int((1 - u) * 60) + 20), p)
            if u < .999: Pp.putalpha(Pp.getchannel("A").point(lambda v: int(v * u)))
            img.alpha_composite(Pp)
        K = f"{self.num:02d}  ·  " + L(("ದೇವಾಲಯಗಳು", "TEMPLES"))
        T1, T2 = L(("ದೇವಾಲಯಗಳು", "Temples")), L(("ಮತ್ತು ಅವುಗಳ ಸಬಲೀಕರಣ", "and their empowerment"))
        rise(img, K, "sansb", 32, DEEP, 140, 300, lt, 1.6, .5, dist=10)
        if lt > 1.8: ImageDraw.Draw(img).rectangle((142, 352, 142 + int(110 * ease((lt - 1.8) / .6)), 356), fill=TGOLD)
        rise(img, T1, "serif", 132 if LANG == "kn" else 140, MAROON, 130, 390, lt, 1.9, .7, dist=30)
        rise(img, T2, "serif2", 62, DEEP, 140, 575 if LANG == "kn" else 580, lt, 2.6, .7)
        if lt > 1.0: img = petals(img, lt, 5, 26, (0, 1100))
        return push(img.convert("RGB"), 1.035 ** clamp(lt / self.dur), .62, .45)


class Blessing(Shot):
    WORDS = "ಶ್ರೀ ಸಿಗಂದೂರು ಚೌಡೇಶ್ವರಿ ಅಮ್ಮನವರ ಆಶೀರ್ವಾದದೊಂದಿಗೆ".split()
    def render(self, t):
        lt = self.lt(t); img = glide(photo("n-blessing"), clamp(lt / self.dur), 1.0, 1.06, (.5, .5), (.56, .46)).convert("RGBA")
        fl = 1 - ease(lt / .8)
        if fl > 0: img.alpha_composite(Image.new("RGBA", (W, H), (255, 236, 190, int(255 * fl))))
        k = .25 + .06 * math.sin(lt * 9) + .04 * math.sin(lt * 17)
        a = np.asarray(img).astype(np.float32)
        for gx, gy, r, s in ((960, 470, 260, 40 * ease(lt / 1.5)), (712, 338, 40, 70 * k), (1158, 338, 40, 70 * k)):
            g = gauss(gx, gy, r) * s; a[..., 0] += g; a[..., 1] += g * .8; a[..., 2] += g * .35
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); img = petals(img, lt, 11, 46)
        G = _bless_grad()
        e = ease((lt - 1) / .8)
        if e > 0:
            Gi = G.copy(); Gi.putalpha(G.getchannel("A").point(lambda v: int(v * e))); img.alpha_composite(Gi)
        x0 = W / 2 - tw(" ".join(self.WORDS), "serif", 60) / 2; x = x0
        for i, w_ in enumerate(self.WORDS):
            ew = ease((lt - (1.4 + i * .3)) / .3)
            if ew > 0: put(img, w_, "serif", 60, (250, 206, 110), x, 862 + 10 * (1 - ew), ew)
            x += tw(w_ + " ", "serif", 60)
        if lt > 3.0:
            u = ease((lt - 3.0) / .6); ImageDraw.Draw(img).rectangle((W / 2 - int(180 * u), 955, W / 2 + int(180 * u), 958), fill=WGOLD)
        rise(img, L(("ಜನರ ಜೀವನಮಟ್ಟದ ಉನ್ನತಿಗಾಗಿ", "Enhancing the lifestyle of people")), "sans", 40, CREAM, W / 2, 972, lt, 3.3, .6, "c", dist=10)
        return img.convert("RGB")


@functools.lru_cache(None)
def _bless_grad():
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32); gr = np.clip((yy - 700) / 380, 0, 1) ** 1.3
    return Image.merge("RGBA", [Image.new("L", (W, H), c) for c in (24, 10, 4)] + [Image.fromarray((gr * 235).astype(np.uint8), "L")])


# ============================================================ chapter pages
@functools.lru_cache(None)
def light_bg():
    img = cool_bg((500, 400)).copy(); a = np.asarray(img).astype(np.float32); g = gauss(420, 520, 520)[..., None] * .35
    a[..., :3] = a[..., :3] * (1 - g) + 255 * g; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


PX = 880


@functools.lru_cache(None)
def fade_mask(w, h, ramp=220):
    r = np.clip(np.arange(w) / ramp, 0, 1) ** 1.6; return Image.fromarray((np.repeat(r[None, :], h, 0) * 255).astype(np.uint8), "L")


@functools.lru_cache(4)
def _wide_base(name, h):
    im = photo(name); s = h / im.height
    return im.resize((round(im.width * s), h), Image.LANCZOS)


def wide_photo(img, name, hf, fade, u):
    """A group photo at nearly the full height of a light page, its right edge on the frame's right edge, so the
    people standing at that edge stay in the picture; it fades into the page on the left (fade: x where it starts
    and where it is solid) and softly at its top, and grows slowly about the bottom right corner."""
    z = 1.04 ** u; base = _wide_base(name, round(H * hf * 1.04)); k = base.height / (H * hf * z); y0 = H - H * hf * z
    ph = base.transform((W, H), Image.AFFINE, (k, 0, base.width - W * k, 0, k, base.height - H * k), Image.BICUBIC)
    ax = np.clip((np.arange(W, dtype=np.float32) - fade[0]) / (fade[1] - fade[0]), 0, 1) ** 1.6
    ay = np.clip((np.arange(H, dtype=np.float32) - y0) / 120.0, 0, 1) ** 1.3
    img.paste(ph, (0, 0), Image.fromarray((ay[:, None] * ax[None, :] * 255).astype(np.uint8), "L"))


@functools.lru_cache(None)
def dark_grad(side, y0=700):
    """The shade under a dark page's text: from the left or right, or from just above the text block (y0, its top) when
    the text runs along the bottom, so the faces above it stay clear; and a soft corner under the chapter line."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if side == "left": a = .14 + .82 * np.clip(1 - xx / (W * .74), 0, 1) ** 1.05
    elif side == "right": a = .14 + .82 * np.clip((xx - W * .26) / (W * .74), 0, 1) ** 1.05
    else:
        q = np.clip((yy - (y0 - 175)) / 235, 0, 1); a = .04 + .58 * q * q * (3 - 2 * q) + .30 * np.clip((yy - y0) / (H - y0), 0, 1)
    a = np.maximum(a, .68 * np.clip(1 - np.hypot(xx / 1060, yy / 370), 0, 1) ** .72)
    g = np.zeros((H, W, 4), np.uint8); g[..., :3] = (10, 14, 32); g[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(g, "RGBA")


# ------------------------------------------------------------ data graphics (the PM-USP pages), drawn straight onto the page
def back(u, c1=1.25):
    """Ease out with a small overshoot, for stems that spring up and dots that pop."""
    u = clamp(u); c3 = c1 + 1; return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2


def layer_alpha(im, a):
    if a < .999: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def mono_curve(pts, n=16):
    """Points along a monotone cubic through pts (Steffen's method, as d3's curveMonotoneX): the curve turns only at the
    data points, so it never rises above or dips below a value that is not in the data."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; k = len(pts)
    sl = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(k - 1)]; m = [0.0] * k
    for i in range(1, k - 1):
        h0, h1 = xs[i] - xs[i - 1], xs[i + 1] - xs[i]; p = (sl[i - 1] * h1 + sl[i] * h0) / (h0 + h1)
        m[i] = ((sl[i - 1] > 0) - (sl[i - 1] < 0) + (sl[i] > 0) - (sl[i] < 0)) * min(abs(sl[i - 1]), abs(sl[i]), .5 * abs(p))
    m[0] = (3 * sl[0] - m[1]) / 2; m[-1] = (3 * sl[-1] - m[-2]) / 2
    out = []
    for i in range(k - 1):
        h = xs[i + 1] - xs[i]
        for j in range(n):
            t = j / n; t2, t3 = t * t, t * t * t
            out.append((xs[i] + h * t, (2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h * m[i + 1]))
    return out + [tuple(pts[-1])]


@functools.lru_cache(256)
def dot_img(r2, col, ring=5):
    """An antialiased dot of radius r2 / 2 with a white ring around it."""
    r = r2 / 2; S = 4; size = int(2 * (r + ring) + 6); big = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    c = size * S / 2
    d.ellipse((c - (r + ring) * S, c - (r + ring) * S, c + (r + ring) * S, c + (r + ring) * S), fill=(255, 255, 255, 255))
    d.ellipse((c - r * S, c - r * S, c + r * S, c + r * S), fill=tuple(col) + (255,))
    return big.resize((size, size), Image.LANCZOS)


@functools.lru_cache(128)
def pulse_img(rr2, a, col):
    rr = rr2 / 2; S = 3; size = int(2 * rr + 10); big = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    c = size * S / 2; ImageDraw.Draw(big).ellipse((c - rr * S, c - rr * S, c + rr * S, c + rr * S), outline=tuple(col) + (a,), width=3 * S)
    return big.resize((size, size), Image.LANCZOS)


def paste_c(img, im, cx, cy): img.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))


@functools.lru_cache(4)
def wash_grad(w, h, col):
    g = np.zeros((h, w, 4), np.uint8); g[..., :3] = col
    g[..., 3] = (np.linspace(1, 0, h)[:, None] ** 1.3 * 62).astype(np.uint8); return Image.fromarray(g, "RGBA")


def panel_stems(img, lt, sp, light, dur):
    """The years as a graph drawn straight onto the page: a stem springs up for each year and a dot pops at its top
    with the value counting up; then a soft curve draws through the dots and a light wash fills in under it.
    The highest year is gold, with rings that pulse out from its dot. Each stem's value sits on its cap, in text ink."""
    x0, x1, base, top = 1010, 1810, 836, 430
    vals = sp["values"]; n = len(vals); vmax = sp["vmax"]; hl = vals.index(max(vals)); HG = DGOLD if light else GOLD
    xs = [x0 + (x1 - x0) * (i + .5) / n for i in range(n)]; ys = [base - v / vmax * (base - top) for v in vals]
    rise(img, L(sp["title"]), "serif", 46, NAVY, x0, 190, lt, .3, .6)
    rise(img, L(sp["sub"]), "sans", 28, STEEL, x0 + 2, 262, lt, .45, .6)
    d = ImageDraw.Draw(img)
    if lt > .6: d.rectangle((x0 + 2, 314, x0 + 2 + int(110 * ease((lt - .6) / .6)), 317), fill=CGOLD)
    bw_ = int((x1 - x0) * ease((lt - .5) / .8))
    if bw_ > 0: d.line((x0, base, x0 + bw_, base), fill=SKY, width=2)
    tc = 1.0 + .26 * n + .25; fc = eio((lt - tc) / 1.2)          # the curve and the wash, once every dot is up
    if fc > 0:
        pts = mono_curve(list(zip(xs, ys))); seg = pts[:max(2, int(len(pts) * fc))]
        ox, oy, lw, lh = x0 - 20, top - 110, x1 - x0 + 40, base - top + 112
        loc = [(p[0] - ox, p[1] - oy) for p in seg]
        wa = clamp((lt - tc - .25) / .9)
        if wa > 0:
            m = Image.new("L", (lw, lh), 0)
            ImageDraw.Draw(m).polygon(loc + [(loc[-1][0], base - oy), (loc[0][0], base - oy)], fill=int(255 * wa))
            g = wash_grad(lw, lh, STEEL).copy(); g.putalpha(ImageChops.multiply(g.getchannel("A"), m)); img.alpha_composite(g, (ox, oy))
        S = 2; cl = Image.new("RGBA", (lw * S, lh * S), (0, 0, 0, 0))
        ImageDraw.Draw(cl).line([(p[0] * S, p[1] * S) for p in loc], fill=SKY + (130,), width=14 * S, joint="curve")
        cl = cl.filter(ImageFilter.GaussianBlur(8 * S))
        ImageDraw.Draw(cl).line([(p[0] * S, p[1] * S) for p in loc], fill=NAVY2 + (255,), width=4 * S, joint="curve")
        img.alpha_composite(cl.resize((lw, lh), Image.LANCZOS), (ox, oy))
    d = ImageDraw.Draw(img)
    for i, v in enumerate(vals):
        t0 = 1.0 + .26 * i; u = (lt - t0) / .7
        put(img, sp["years"][i], "sans", 27, STEEL, xs[i], base + 20, clamp((lt - .8 - .1 * i) / .4), "c")
        if u <= 0: continue
        yy = base - (base - ys[i]) * ease(u / .9); col = HG if i == hl else NAVY2
        if yy < base - 3: d.rectangle((round(xs[i]) - 2, round(yy), round(xs[i]) + 1, base - 2), fill=col)
        if i == hl and lt > t0 + 1.0:                          # rings pulsing out of the highest year
            for ph in (0, .8):
                q = ((lt - t0 - 1.0 + ph) % 1.6) / 1.6
                paste_c(img, pulse_img(round(2 * (22 + 44 * q)), int(190 * (1 - q) ** 1.5), HG), xs[i], yy)
        s = back((lt - t0 - .5) / .35, 1.7)
        if s > 0: paste_c(img, dot_img(max(2, round(2 * 17 * s)), col), xs[i], yy)
        put(img, num(v * ease(u / .9), 0), "sansb", 44 if i == hl else 38, NAVY, xs[i], yy - (86 if i == hl else 84), clamp(u * 3), "c")
    if sp.get("foot"):
        rise(img, L(sp["foot"]), "sansb", fit(L(sp["foot"]), "sansb", 30, x1 - x0, 24), NAVY2, x0, base + 84, lt, 3.0, .6)
    return img


@functools.lru_cache(4)
def spark_img(r=26):
    im = Image.new("RGBA", (4 * r, 4 * r), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((r * 1.4, r * 1.4, r * 2.6, r * 2.6), fill=(255, 246, 214, 255))
    return im.filter(ImageFilter.GaussianBlur(r * .45))


def panel_hbars(img, lt, sp, light, dur):
    """The scholarship amounts as thin bars on one rupee scale: a baseline draws down, each bar grows out of it with a
    spark at its tip and the amount riding the tip as it counts up; what each is for above its bar."""
    x0, BL, BH = 1052, 470, 22; d = ImageDraw.Draw(img)
    rise(img, L(sp["head"]), "sansb", 34, GOLD, x0, 196, lt, .6, .5)
    if lt > .8: d.rectangle((x0 + 2, 254, x0 + 2 + int(90 * ease((lt - .8) / .6)), 257), fill=GOLD)
    rows = sp["items"]; y0, pitch = 318, 176
    lh = int((len(rows) * pitch - 40) * ease((lt - .7) / .8))
    if lh > 1: img.alpha_composite(Image.new("RGBA", (2, lh), (255, 255, 255, 70)), (x0, y0 - 10))
    for i, (pre, v, unit, label, sub) in enumerate(rows):
        y = y0 + i * pitch; t0 = 1.0 + .38 * i
        rise(img, L(label), "sansb", 31, CREAM, x0 + 22, y, lt, t0, .5)
        if L(sub): rise(img, L(sub), "sans", fit(L(sub), "sans", 25, 1860 - x0 - 22, 20), (196, 205, 228), x0 + 22, y + 44, lt, t0 + .12, .5)
        e = eio((lt - t0 - .2) / 1.25)
        if e <= 0: continue
        by = y + 92; ln = max(1, round(BL * v / sp["vmax"] * e)); S = 3
        bar = Image.new("RGBA", ((ln + 8) * S, BH * S), (0, 0, 0, 0))
        ImageDraw.Draw(bar).rounded_rectangle((0, 0, ln * S, BH * S - 1), radius=min(4, ln / 2) * S, fill=GOLD + (255,))
        ImageDraw.Draw(bar).rectangle((0, 0, min(4, ln / 2) * S, BH * S - 1), fill=GOLD + (255,))       # square at the baseline
        bar = bar.resize((ln + 8, BH), Image.LANCZOS)
        glow = Image.new("RGBA", (ln + 68, BH + 60), (0, 0, 0, 0)); glow.alpha_composite(bar, (30, 30))
        glow = layer_alpha(glow.filter(ImageFilter.GaussianBlur(14)), .55)
        img.alpha_composite(glow, (x0 + 2 - 30, by - 30)); img.alpha_composite(bar, (x0 + 2, by))
        if e < 1: paste_c(img, layer_alpha(spark_img(), clamp(min(e * 5, (1 - e) * 5))), x0 + 2 + ln, by + BH / 2)
        amt = L(pre) + num(v * e, 0); fs = 44; fa = font(amt, "serif", fs); ya = by + BH / 2 - fa.getmetrics()[0] + fs * .36
        put(img, amt, "serif", fs, WHITE, x0 + 2 + ln + 22, ya, clamp(e * 4))          # digits centred on the bar
        aw = tw(L(pre) + num(v, 0), "serif", fs); fu = font(L(unit), "sans", 25)
        put(img, L(unit), "sans", 25, (196, 205, 228), x0 + 2 + ln + 22 + aw + 12, ya + fa.getmetrics()[0] - fu.getmetrics()[0],
            clamp((lt - t0 - .9) / .4))                                                 # on the amount's baseline
    if sp.get("foot"):
        parts = [p.strip() for p in re.split(r"\s+·\s+", L(sp["foot"]))]
        fs = min(fit(p, "sans", 29, 790, 22) for p in parts)
        for j, p in enumerate(parts):
            rise(img, p, "sans", fs, (214, 220, 238), x0 + 2, 868 + j * round(fs * 1.5), lt, 2.8 + .15 * j, .6)
    return img


BEFORE = (170, 182, 214)            # the muted blue of an earlier figure, beside today's gold


TRAIN_WIN = lambda E0: [(E0 - 6 - i * 126 - 120 + 18 + j * 15) for i in range(6) for j in range(6)]   # coach windows' left edges


@functools.lru_cache(4)
def train_strip(col, lit=False, S=3):
    """A train seen from the side, facing right: an electric locomotive and six coaches behind it, 888 x 64 px, its
    wheels' bottom on the last row. With lit, the coaches' windows glow warm."""
    w, h, T, B = 888, 64, 12, 50; E0 = w - 132
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); dk = tuple(int(c * .55) for c in col)
    P = lambda pts: [(x * S, y * S) for x, y in pts]; R = lambda xa, ya, xb, yb: (xa * S, ya * S, xb * S, yb * S)
    win = (255, 236, 190, 255) if lit else NAVY + (215,)
    def wheels(xs):
        for x in xs: d.ellipse(R(x - 7, h - 14, x + 7, h), fill=(26, 30, 50, 255), outline=col + (255,), width=2 * S)
    for i in range(6):                                                # the coaches, from the locomotive back
        xb = E0 - 6 - i * 126; xa = xb - 120
        d.rectangle(R(xb, B - 7, xb + 6, B - 3), fill=(24, 28, 46, 255))              # the coupling
        d.rounded_rectangle(R(xa, T + 2, xb, B), radius=5 * S, fill=col + (255,))
        d.rectangle(R(xa, B - 13, xb, B - 10), fill=dk + (255,))                      # the livery band
        for xd in (xa + 4, xb - 12): d.rectangle(R(xd, T + 8, xd + 8, B - 16), fill=dk + (255,))   # the doors
        for j in range(6): xw = xa + 18 + j * 15; d.rounded_rectangle(R(xw, T + 9, xw + 11, T + 19), radius=2 * S, fill=win)
        d.rectangle(R(xa + 4, B, xb - 4, B + 4), fill=(24, 28, 46, 255))
        wheels((xa + 16, xa + 32, xb - 32, xb - 16))
    d.line(P([(E0 + 40, T), (E0 + 50, 3), (E0 + 60, T)]), fill=dk + (255,), width=2 * S)        # the pantograph
    d.line(P([(E0 + 42, 3), (E0 + 58, 3)]), fill=dk + (255,), width=2 * S)
    d.rounded_rectangle(R(E0, T, w - 24, B), radius=5 * S, fill=col + (255,))
    d.polygon(P([(w - 32, T), (w - 26, T), (w, T + 20), (w, B), (w - 32, B)]), fill=col + (255,))   # the sloping nose
    d.polygon(P([(w - 24, T + 4), (w - 5, T + 19), (w - 24, T + 19)]), fill=NAVY + (240,))         # the windscreen
    for x in (E0 + 12, E0 + 36, E0 + 60): d.rounded_rectangle(R(x, T + 8, x + 16, T + 19), radius=2 * S, fill=NAVY + (215,))
    d.rectangle(R(E0, B - 13, w, B - 10), fill=dk + (255,))
    d.rectangle(R(E0 + 4, B, w - 4, B + 4), fill=(24, 28, 46, 255))
    wheels((E0 + 20, E0 + 38, w - 46, w - 28))
    d.ellipse(R(w - 8, B - 21, w - 2, B - 15), fill=(255, 246, 220, 255))                    # the headlamp
    out = im.resize((w, h), Image.LANCZOS)
    if lit:                                                           # a soft bloom around the lit windows
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dg = ImageDraw.Draw(g)
        for xw in TRAIN_WIN(E0): dg.rectangle((xw - 2, T + 7, xw + 13, T + 21), fill=(255, 214, 140, 255))
        out.alpha_composite(layer_alpha(g.filter(ImageFilter.GaussianBlur(5)), .55))
    return out


@functools.lru_cache(4)
def beam_img(col):
    """The soft light the locomotive's headlamp throws ahead of it."""
    im = Image.new("RGBA", (150, 60), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((10, 24, 120, 36), fill=col + (255,))
    return im.filter(ImageFilter.GaussianBlur(9))


def rail_line(img, xa, xb, ry, col, a=1.0, dash=False):
    """A railway line seen from the side, from xa to xb: the rail on top (its top at ry - 2), sleepers under it."""
    n = int(xb - xa)
    if n < 2 or a <= 0: return
    R = Image.new("RGBA", (n + 2, 20), (0, 0, 0, 0)); d = ImageDraw.Draw(R)
    for x in range(6, n - 8, 24): d.rectangle((x, 9, x + 10, 15), fill=col + (int(130 * a),))
    if dash:
        for x in range(0, n, 16): d.rectangle((x, 5, min(n, x + 9), 8), fill=col + (int(210 * a),))
    else: d.rectangle((0, 5, n, 8), fill=col + (int(255 * a),))
    img.alpha_composite(R, (int(xa), ry - 7))


def panel_rails(img, lt, sp, light, dur):
    """Trains a week as trains on one scale: each row's train comes out from behind the baseline and runs along its
    line, the length of the train being the figure, which rides ahead of it; it pulls in like a train at a platform.
    A dotted mark keeps the earlier figure as today's train runs past it, and today's train lights its windows."""
    x0, TL, vmax = 1040, 680, sp["vmax"]; X = lambda v: x0 + TL * v / vmax
    rise(img, L(sp["head"]), "sansb", 34, GOLD, x0, 232, lt, .6, .5)
    d = ImageDraw.Draw(img)
    if lt > .8: d.rectangle((x0 + 2, 290, x0 + 2 + int(90 * ease((lt - .8) / .6)), 293), fill=GOLD)
    rows = sp["rows"]; y0, pitch, RY = 372, 250, 140                  # RY: from a row's label down to its rail
    lh = int(((len(rows) - 1) * pitch + RY + 14) * ease((lt - .7) / .8))
    if lh > 1: img.alpha_composite(Image.new("RGBA", (2, lh), (255, 255, 255, 70)), (x0, y0 - 6))
    span = lambda r: r["v"] if isinstance(r["v"], tuple) else (r["v"], r["v"])
    prog = [eio((lt - r["t"]) / r["d"]) for r in rows]
    if len(rows) > 1:                                                 # the earlier figure's mark, dotted down to today's line
        r0 = rows[0]; xm = int(round(X(span(r0)[0]))); ry0 = y0 + RY
        am = clamp((lt - r0["t"] - r0["d"] - .2) / .5) * 80
        if am > 0 and prog[1] > 0:                                    # it lights up as today's train runs past it
            dx = abs(X(span(rows[1])[0] * prog[1]) - xm)
            if dx < 40: am = max(am, 230 * (1 - dx / 40))
        if am > 0:
            M = Image.new("RGBA", (2, pitch - 20), (0, 0, 0, 0)); dm = ImageDraw.Draw(M)
            for yy in range(0, pitch - 20, 10): dm.rectangle((0, yy, 1, yy + 4), fill=(255, 255, 255, int(am)))
            img.alpha_composite(M, (xm - 1, ry0 + 16))
    for i, r in enumerate(rows):
        y = y0 + i * pitch; ry = y + RY; t0, td = r["t"], r["d"]; hl = r.get("hl"); col = GOLD if hl else BEFORE
        rise(img, L(r["label"]), "sansb", 31, CREAM, x0 + 22, y, lt, t0 - .25, .5)
        e = prog[i]
        if e <= 0: continue
        lo, hi = span(r); xt = X(lo * e)
        if hl and e >= 1:                                             # a warm glow along today's rail
            G = Image.new("RGBA", (TL + 80, 40), (0, 0, 0, 0)); ImageDraw.Draw(G).rectangle((40, 16, 40 + TL, 22), fill=GOLD + (150,))
            img.alpha_composite(G.filter(ImageFilter.GaussianBlur(9)), (x0 - 40, ry - 21))
        rail_line(img, x0 + 2, xt, ry, col)
        if hi > lo:                                                   # the range: the rest of it dashed
            er = ease((lt - t0 - td) / .45)
            if er > 0: rail_line(img, xt, X(lo + (hi - lo) * er), ry, col, .8, dash=True)
        bm = layer_alpha(beam_img((255, 238, 200)), (.8 if hl else .45) * (1 if e < 1 else .75 + .25 * math.sin(lt * 3.1)))
        img.alpha_composite(bm, (int(round(xt)) - 14, ry - 61))      # the headlamp's light, ahead of the nose
        n = int(round(xt)) - (x0 + 2)                                 # how much of the train is out
        if n > 0:
            st = train_strip(col); tr_ = st.crop((st.width - n, 0, st.width, st.height))
            wl = clamp((lt - t0 - td) / .9) if hl else 0              # its windows light up from the back to the front
            if wl > 0:
                li = train_strip(col, True).crop((st.width - n, 0, st.width, st.height))
                m = np.clip((wl * (n + 60) - np.arange(n, dtype=np.float32)) / 60, 0, 1)
                tr_ = Image.composite(li, tr_, Image.fromarray(np.repeat((m * 255).astype(np.uint8)[None, :], st.height, 0), "L"))
            img.alpha_composite(tr_, (x0 + 2, ry - 66))
        fs = 60 if hl else 50; xl = (X(hi) if hi > lo else xt) + 28
        lab = num(lo * e, 0) if (e < 1 or hi == lo) else f"{lo}–{hi}"
        a = clamp(e * 4) if hi == lo else (clamp((lt - t0 - td) / .35) if e >= 1 else 0)
        fa = font(lab, "serif", fs); put(img, lab, "serif", fs, WHITE, xl, ry - 33 - fa.getmetrics()[0] + fs * .36, a)
    return img


PANELS = {"stems": panel_stems, "hbars": panel_hbars, "rails": panel_rails}


# ------------------------------------------------------------------ the airport's opening picture (the client's own edited picture)
DOLLY_C = (1000, 800)        # the centre of the camera move in the picture (2000 x 1125): the airliner, where the runway's lines meet
DOLLY_GLOW = (1400, 210)     # the brightest light in its clouds, where the sun breaks through
DUST = [((i * 0.6180339) % 1.0, (i * 0.4142136) % 1.0, 1.4 + (i * 7 % 5) * .5, (i * 2.399) % 6.283) for i in range(40)]


def dolly_frame(name, lt, dur):
    """The picture as the camera moves in towards the airliner and back out again: the runway in front grows faster than
    the terminal and the sky behind it, which gives the picture depth. The light in the clouds glows softly and warm dust
    drifts in it."""
    import cv2
    src = np.asarray(photo(name))
    p = clamp(lt / dur); u = .5 - .5 * math.cos(2 * math.pi * p)                 # in, then back out
    k = src.shape[1] / W; cx, cy = DOLLY_C
    def z(y): q = np.clip((y - 860) / 265, 0, 1); return 1 + u * (.07 + .12 * (.3 + .7 * q * q * (3 - 2 * q)))   # nearer rows grow more
    Y = (np.arange(H, dtype=np.float32) + .5) * k - .5; sy = cy + (Y - cy) / z(Y)
    for _ in range(3): sy = cy + (Y - cy) / z(sy)
    X = (np.arange(W, dtype=np.float32) + .5) * k - .5
    mx = (cx + (X[None, :] - cx) / z(sy)[:, None]).astype(np.float32); my = np.repeat(sy[:, None], W, 1).astype(np.float32)
    out = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
    zu = 1 + u * (.07 + .12 * .3); gx_, gy_ = (cx + (DOLLY_GLOW[0] - cx) * zu) / k, (cy + (DOLLY_GLOW[1] - cy) * zu) / k
    gx = np.arange(W, dtype=np.float32)[None, :] - gx_; gy = np.arange(H, dtype=np.float32)[:, None] - gy_
    g = np.exp(-(gx * gx + gy * gy) / (2 * 190 ** 2)) * (.12 + .06 * math.sin(2 * math.pi * lt / 2.6))
    out = 1 - (1 - out) * (1 - g[..., None] * np.array((1.0, .88, .68), np.float32))     # screen: a soft warm glow
    img = Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8)).convert("RGBA")
    dl = Image.new("RGBA", (W, H)); dd = ImageDraw.Draw(dl)
    for fx, fy, r, ph in DUST:                                                       # warm dust drifting in the light
        x = 900 + ((fx * 1100 - 26 * lt) % 1100); y = 40 + ((fy * 620 - 9 * lt) % 620); tw = .5 + .5 * math.sin(lt * 1.9 + ph)
        dd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 220, 160, int(150 * tw)))
    img.alpha_composite(dl.filter(ImageFilter.GaussianBlur(1.2)))
    return img


RUNWAY_V = (322 / 630, 50 / 300)   # where the runway's edges meet at the horizon, as fractions of the runway photo


def roll_frame(name, lt, dur):
    """The runway photo across the full width of a light page, at its own height (not cropped or stretched), as the
    camera rolls forward along the runway: the ground comes towards the camera, each row by its distance (the
    threshold stripes, nearest, fastest), while the sky at the horizon stays where it is. Drawn at twice the size and
    scaled down, so the stripes and the grass stay clean as they move."""
    import cv2
    src = np.asarray(photo(name)); sh, sw = src.shape[:2]
    pw, ph = 2 * W, 2 * round(W * sh / sw); k = sw / pw              # the full width; the height follows the photo
    vx, yh = RUNWAY_V[0] * sw, RUNWAY_V[1] * sh / k; xv = vx / k     # the runway's far end, where it is in the photo
    c = .45 / (ph - yh) * clamp(lt / dur) ** 1.4                     # how far the camera has rolled
    s = np.arange(ph, dtype=np.float32) - yh
    f = np.where(s > 0, 1 / (1 + c * np.maximum(s, 0)), 1).astype(np.float32)   # each ground row comes nearer
    my = np.repeat(((yh + s * f) * k)[:, None], pw, 1).astype(np.float32)
    mx = (vx + (np.arange(pw, dtype=np.float32)[None, :] - xv) * f[:, None] * k).astype(np.float32)
    out = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return Image.fromarray(cv2.resize(out, (pw // 2, ph // 2), interpolation=cv2.INTER_AREA))


@functools.lru_cache(2)
def roll_mask(h, ramp=40):
    """The full-width photo's mask: solid, softening into the page along its bottom edge."""
    r = np.clip((h - 1 - np.arange(h, dtype=np.float32)) / ramp, 0, 1) ** 1.3
    return Image.fromarray((np.repeat(r[:, None], W, 1) * 255).astype(np.uint8), "L")


@functools.lru_cache(1)
def top_veil():
    """A soft light veil at the top left of a full-width photo, under the chapter line."""
    y = np.arange(250, dtype=np.float32)[:, None]; x = np.arange(W, dtype=np.float32)[None, :]
    a = np.clip(1 - y / 250, 0, 1) ** 1.4 * np.clip(1 - (x - 560) / 620, 0, 1) ** 1.2 * .7
    m = np.zeros((H, W), np.uint8); m[:250] = (a * 255).astype(np.uint8)
    v = Image.new("RGBA", (W, H), SNOW + (0,)); v.putalpha(Image.fromarray(m, "L")); return v


# How the camera moves over a page's photo when the page does not say (zoom and place at the start, then at the end):
# in or out, and from either side, turn by turn.
MOVES = [((1.02, (.35, .55)), (1.11, (.6, .45))), ((1.11, (.6, .5)), (1.02, (.4, .5))),
         ((1.02, (.65, .5)), (1.11, (.4, .5))), ((1.11, (.4, .45)), (1.02, (.6, .55)))]


class Page(Shot):
    """One fact. it: dict(mode "light"/"dark", pic, print (small photo shown as a framed print), side, fx, fy,
    view (the camera's start and end on the photo: see view()), kick, big (prefix, value, suffix, decimals[, from]) or
    title, cap, lines; or sym (3D models instead of a photo); or panel (kind, spec): a graph ("stems") or bars on one
    scale ("hbars") drawn on the right instead of a photo, with pic as a blurred backdrop, and rows (figure, text) under
    the text). i: the page's place in its chapter; nx, set by the compositor: the shot that follows."""
    nx = None
    def __init__(self, t0, t1, it, chap, num, tr, xf=.85, i=0):
        super().__init__(t0, t1, xf, tr); self.it, self.chap, self.num, self.i = it, chap, num, i
        self.bright = it["mode"] == "light"; self.move = MOVES[(3 * num + i) % 4]
        self.at = (1440, 560) if self.bright or it.get("sym") or it.get("panel") else (1180, 520)      # where a circle opens from
    def text_k(self, t):
        """1, falling to 0 as the next shot starts to dissolve in, so the two pages' words are never read through each other."""
        q = self.nx; return 1.0 if q is None or q.tr not in ("dissolve", "glow") else 1 - eio((t - q.t0) / q.xf / .36)
    def photo_(self, u, size=(W, H)):
        """The page's photo under its camera move."""
        it = self.it
        if it.get("view"): return photo_view(it["pic"], u, *it["view"], size)
        k = 1.15 if size[0] == W else 1.12; src = cover(it["pic"], round(size[0] * k), round(size[1] * k), it.get("fx", .5), it.get("fy", .5))
        (z0, p0), (z1, p1) = self.move
        if not it.get("pan", 1): z0, z1, p0, p1 = (1.0, 1.08, (.5, .55), (.5, .45)) if z1 > z0 else (1.08, 1.0, (.5, .45), (.5, .55))
        elif size[0] != W: z0, z1 = (1.0, 1.08) if z1 > z0 else (1.08, 1.0)
        return glide(src, u, z0, z1, p0, p1, size)
    def render(self, t):
        lt = self.lt(t); it = self.it; u = clamp(lt / max(self.dur, 1))
        light = self.bright; side = it.get("side", "left")
        if light:
            img = sym_stage(it.get("models") or it.get("icons") or [it["sym"]], lt, self.dur, light=True) if it.get("sym") else light_bg().copy()
            if it.get("sym"): pass
            elif it.get("panel"):
                if it.get("pic"):
                    bgp = cover(it["pic"], W - PX, H, it.get("fx", .5), it.get("fy", .5), blur=40)
                    bgp = Image.blend(bgp, Image.new("RGB", bgp.size, SNOW), .72)
                    img.paste(bgp, (PX, 0), fade_mask(W - PX, H))
            elif it.get("print"):
                bgp = cover(it["pic"], W - PX, H, .5, .5, blur=40)
                bgp = Image.blend(bgp, Image.new("RGB", bgp.size, SNOW), .55)
                img.paste(bgp, (PX, 0), fade_mask(W - PX, H))
                paste_print(img, it["pic"], 1384, 540, 880, 780, lt, .15, dur=self.dur)
            elif it.get("wide"):
                wide_photo(img, it["pic"], it["wide"], it.get("fade", (700, 940)), u)
            elif it.get("roll"):                             # the photo across the full width at its own height; the text in a band under it
                rf = roll_frame(it["pic"], lt, self.dur); img.paste(rf, (0, 0), roll_mask(rf.height)); img.alpha_composite(top_veil())
            else:
                img.paste(self.photo_(u, (W - PX, H)), (PX, 0), fade_mask(W - PX, H))
        else:
            shade = dark_grad(side, self.layout[0] // 10 * 10) if side == "bottom" else dark_grad(side)
            if it.get("sym"):
                img = sym_stage(it.get("models") or it.get("icons") or [it["sym"]], lt, self.dur)
            elif it.get("panel"):
                img = Image.blend(cover(it["pic"], W, H, it.get("fx", .5), it.get("fy", .5), blur=50), Image.new("RGB", (W, H), NAVY), .62).convert("RGBA")
                img.alpha_composite(shade)
                img = add_glow(img, 1430, 520, 420, (60, 80, 140), .35)
            elif it.get("print"):
                img = Image.blend(cover(it["pic"], W, H, .5, .5, blur=50), Image.new("RGB", (W, H), NAVY), .55).convert("RGBA")
                img.alpha_composite(shade)
                paste_print(img, it["pic"], 1330 if side == "left" else 590, 520, 900, 760, lt, .15, dur=self.dur)
            elif it.get("dolly"):
                img = dolly_frame(it["pic"], lt, self.dur); img.alpha_composite(shade)
            else:
                img = self.photo_(u).convert("RGBA")
                w2 = eio((lt - .45 * self.dur) / .9) if it.get("pic2") else 0
                if w2 > 0:                                   # halfway, a second photo of the same moment wipes in from the right behind a gold seam
                    s2 = cover(it["pic2"], round(W * 1.15), round(H * 1.15), it.get("fx2", .5), it.get("fy2", .5))
                    p2 = glide(s2, clamp((lt - .45 * self.dur) / (.55 * self.dur)), 1.0, 1.06, (.5, .54), (.5, .46)).convert("RGBA")
                    if w2 < 1:
                        xb = lerp(W + 40, -40, w2)
                        m2 = np.clip((np.arange(W, dtype=np.float32) - xb) / 36 + .5, 0, 1)
                        img = Image.composite(p2, img, Image.fromarray(np.repeat((m2 * 255).astype(np.uint8)[None, :], H, 0), "L"))
                        k2 = math.sin(math.pi * w2) ** .6; sx = int(round(xb))
                        G2 = Image.new("RGBA", (160, H)); dg = ImageDraw.Draw(G2)
                        dg.rectangle((74, 0, 86, H), fill=GOLD + (int(110 * k2),)); G2 = G2.filter(ImageFilter.GaussianBlur(14))
                        dg = ImageDraw.Draw(G2); dg.rectangle((78, 0, 81, H), fill=GOLD + (int(235 * k2),))
                        img.alpha_composite(G2, (sx - 80, 0)) if -80 < sx < W + 80 else None
                    else: img = p2
                img.alpha_composite(shade)
        if it.get("roll"): self.strip(img, lt); return img.convert("RGB")
        self.tag(img, lt if self.i == 0 else 9.0, light)
        k = self.text_k(t); base = img.copy() if k < 1 else None
        if it.get("panel"): img = PANELS[it["panel"][0]](img, lt, it["panel"][1], light, self.dur)
        self.text(img, lt, light)
        if base is not None: img = Image.blend(base, img, k)
        return img.convert("RGB")

    def tag(self, img, lt, light):
        """The chapter line at the top. It draws in on a chapter's first page and stands still on the others."""
        rise(img, f"{self.num:02d}  ·  {L(self.chap)}", "sansb", 30, STEEL if light else GOLD, 120, 92, lt, .1, .5, dist=10)
        if lt > .3: ImageDraw.Draw(img).rectangle((122, 144, 122 + int(90 * ease((lt - .3) / .6)), 147), fill=CGOLD if light else GOLD)

    def strip(self, img, lt):
        """The text of a page whose photo runs the full width (the runway): the chapter line at the top, as on every
        page; under the photo, in one band, the kick over the number, a gold hairline, and the caption."""
        it = self.it; im = photo(it["pic"]); yb = round(W * im.height / im.width); x = 120
        rise(img, f"{self.num:02d}  ·  {L(self.chap)}", "sansb", 30, STEEL, 120, 92, lt, .1, .5, dist=10)
        if lt > .3: ImageDraw.Draw(img).rectangle((122, 144, 122 + int(90 * ease((lt - .3) / .6)), 147), fill=CGOLD)
        rise(img, L(it["kick"]), "sansb", 28, STEEL, x, yb + 14, lt, .35, .5, dist=14)
        pre, v, suf, dec = it["big"][:4]; zb = 96; us = (70 if not KN_RE.search(L(suf)) else 62) * zb / 150
        self.big(img, x, yb + 40, lt, .55, NAVY, True, zb=zb, lim=900)
        xc = x + round(tw(L(pre) + num(v, dec), "serif", zb) + (10 + tw(L(suf), "serif2", round(us)) if L(suf) else 0)) + 84
        e = ease((lt - 1.0) / .6)
        if e > 0: ImageDraw.Draw(img).rectangle((xc - 42, yb + 54 + round(46 * (1 - e)), xc - 41, yb + 146 - round(46 * (1 - e))), fill=CGOLD)
        cap = L(it["cap"]); rise(img, cap, "sansb", fit(cap, "sansb", 40, W - 120 - xc, 30), NAVY, xc, yb + 74, lt, 1.1, .55, dist=18)

    @functools.cached_property
    def layout(self):
        """Where the text goes: its top, left edge and width, and its blocks with their heights."""
        it, light, side = self.it, self.bright, self.it.get("side", "left")
        maxw = (750 if it.get("print") else 780) if light else (700 if it.get("print") else 980)
        if it.get("panel"): maxw = 800
        if it.get("sym"): maxw = 972                    # the lines with symbols may run up to the model's floor
        x = 120 if side != "right" else W - 120 - maxw
        if side == "bottom": maxw = 1500
        blocks = []
        if it.get("kick"): blocks.append(("kick", L(it["kick"]), "sansb", fit(L(it["kick"]), "sansb", 36, maxw, 28) if it.get("panel") else 36))
        if it.get("big"):
            blocks.append(("big",))
        if it.get("title"):
            tt = L(it["title"]); tm = 900 if it.get("sym") else maxw                 # a title stops well short of the model
            if "\n" in tt:                    # a chosen line break: the size is the largest that fits every line
                parts = tt.split("\n"); ts = min(fit(p, "serif", 84, tm, 60) for p in parts)
                for ln in parts: blocks.append(("title", ln, "serif", ts))
            else:
                ts = fit(tt, "serif", 92 if side == "bottom" else 84, tm, 66)
                for ln in wrap(tt, "serif", ts, tm): blocks.append(("title", ln, "serif", ts))
        if it.get("cap"):
            cs = fit(L(it["cap"]), "sansb", 44, maxw, 34)
            for ln in wrap(L(it["cap"]), "sansb", cs, maxw): blocks.append(("cap", ln, "sansb", cs))
        lines = []; icons = it.get("icons") or []; ix = 66 if icons else 0
        ls_ = min([fit(L(ln), "sans", 36, maxw - ix, 28 if icons else 30) for ln in it.get("lines", [])] or [36])   # one size for all its lines
        for j, ln in enumerate(it.get("lines", [])):
            ws_ = wrap(L(ln), "sans", ls_, maxw - ix)
            lines += [(w_, ls_, (icons[j], j) if q == 0 and j < len(icons) else None) for q, w_ in enumerate(ws_)]
        for w_, ls_, ic in lines: blocks.append(("line", w_, "sans", ls_, ic))
        hs = []
        for b in blocks:
            if b[0] == "big": hs.append(190)
            elif b[0] == "kick": hs.append(62)
            elif b[0] == "title": hs.append(int(b[3] * 1.32))
            elif b[0] == "cap": hs.append(int(b[3] * 1.45))
            else: hs.append(int(b[3] * 1.5))
        rows = it.get("rows", []); total = sum(hs) + (len(rows) * 74 + 24 if rows else 0)
        y = (H - 90 - total) if side == "bottom" else max(230 if rows else 250, min(330, 560 - total // 2))
        return y, x, maxw, blocks, hs, ix

    def text(self, img, lt, light):
        it = self.it; y, x, maxw, blocks, hs, ix = self.layout; icons = it.get("icons") or []; rows = it.get("rows", [])
        c_k, c_big, c_cap, c_ln = (STEEL, NAVY, NAVY, NAVY2) if light else (GOLD, WHITE, CREAM, (232, 226, 214))
        tl = .35; ln_i = 0
        M = it.get("models")                    # a page whose 3D models are not its lines' symbols: each lights with its model
        foc = [sym_focus(len(M), lt)[M.index(k)] if k in M else 0.0 for k in icons] if M else sym_focus(len(icons), lt)
        for b, h in zip(blocks, hs):
            if b[0] == "kick": rise(img, b[1], b[2], b[3], c_k, x, y, lt, tl, .5); tl += .2
            elif b[0] == "big": self.big(img, x, y, lt, tl, c_big, light); tl += .5
            elif b[0] == "title":
                rise(img, b[1], b[2], b[3], c_big if light else WHITE, x, y, lt, tl, .7, dist=34); tl += .25
            elif b[0] == "cap": rise(img, b[1], b[2], b[3], c_cap, x, y + 6, lt, tl + .35, .55); tl += .15
            else:
                if b[4]: self.icon(img, b[4][0], x, y + 10, b[3], lt, tl + .6 + .22 * ln_i, light,
                                   foc[b[4][1]] if it.get("sym") else 0)
                rise(img, b[1], b[2], b[3], c_ln, x + ix, y + 10, lt, tl + .6 + .22 * ln_i, .55); ln_i += 1
            y += h
        if rows: self.rows(img, rows, x, y + 24, lt, tl + .5, light, maxw)

    def icon(self, img, kind, x, y, size, lt, t0, light, focus=0.0):
        """A line's 2D symbol, in gold, rising in with its line; lit up (focus) while its 3D model is on the stage."""
        e = ease((lt - t0) / .55)
        if e <= 0: return
        g = sym_mask(kind, 48); a = g.point(lambda v: int(v * clamp(e * 1.4)))
        col = mix(CGOLD, DGOLD, focus) if light else mix(GOLD, (255, 246, 224), .7 * focus)   # lit: deeper on light pages
        Lr = Image.new("RGBA", g.size, col + (0,)); Lr.putalpha(a)
        pos = (int(x), int(y + size * .62 - 24 + 26 * (1 - e)))
        if not light:
            gl = Image.new("RGBA", (88, 88), GOLD + (0,)); m2 = Image.new("L", (88, 88), 0); m2.paste(a, (20, 20))
            gl.putalpha(m2.filter(ImageFilter.GaussianBlur(7 + 5 * focus)).point(lambda v: min(255, int(v * (.8 + 1.4 * focus)))))
            img.alpha_composite(gl, (pos[0] - 20, pos[1] - 20))
        img.alpha_composite(Lr, pos)

    def rows(self, img, rows, x, y, lt, t0, light, maxw):
        """Feature rows without boxes: the figure in gold, then what it means; a hairline draws in under each row."""
        fw = 196; right = 990
        for i, (fig, text) in enumerate(rows):
            e = ease((lt - t0 - .2 * i) / .55)
            if e <= 0: continue
            dx = round((1 - e) * -40); yy = y + i * 74
            ft = L(fig); fs = fit(ft, "serif2", 42, fw - 22, 26)
            put(img, ft, "serif2", fs, CGOLD if light else GOLD, x + dx, yy + 30 - fs * .74, e)
            tx = L(text); ts = fit(tx, "sans", 32, right - (x + fw), 24)
            put(img, tx, "sans", ts, NAVY if light else CREAM, x + dx + fw, yy + 30 - ts * .74, e)
            lw = int((right - x) * ease((lt - t0 - .2 * i - .1) / .7))
            if lw > 1: img.alpha_composite(Image.new("RGBA", (lw, 2), (NAVY2 + (60,)) if light else (255, 255, 255, 46)), (x, yy + 64))

    def big(self, img, x, y, lt, t0, col, light, zb=150, lim=None):
        b = self.it["big"]; pre, v, suf, dec = b[:4]; v0 = b[4] if len(b) > 4 else 0
        e = eio((lt - t0) / 1.4); val = lerp(v0, v, e) if e < 1 else v
        s = L(pre) + num(val, dec); a = clamp((lt - t0) / .3)
        if a <= 0: return
        suf = L(suf); lim = lim or (760 if light else (820 if self.it.get("panel") else 960))   # the number and its unit shrink together to stay clear of the photo or graph
        us = (70 if not KN_RE.search(suf) else 62) * zb / 150          # zb: the number's size before it shrinks to fit
        w0 = tw(L(pre) + num(v, dec), "serif", zb) + (10 + tw(suf, "serif2", round(us)) if suf else 0)
        k = min(1.0, lim / w0); z = round(zb * k); us = round(us * k)
        put(img, s, "serif", z, col, x - 4, y + round((zb - z) * .55), a)
        sw = tw(L(pre) + num(v, dec), "serif", z)
        if suf:
            put(img, suf, "serif2", us, STEEL if light else GOLD, x - 4 + sw + 10, y + round((zb - z) * .55) + round((68 + (6 if KN_RE.search(suf) else 0)) * k * zb / 150), clamp((lt - t0 - .9) / .4))
