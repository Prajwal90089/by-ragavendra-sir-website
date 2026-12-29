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
    return src.transform(size, Image.AFFINE, (k, 0, cx - k * size[0] / 2, 0, vh / size[1], cy - vh / 2), Image.BILINEAR)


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
    s = lerp(.94, 1.0, e) * lerp(1.0, 1.03, u)
    p = p.resize((max(2, round(p.width * s)), max(2, round(p.height * s))), Image.BICUBIC)
    p = p.rotate(rot * (1 - .4 * e) + 2.5 * (1 - e), Image.BICUBIC, expand=True)
    if e < .999: p.putalpha(p.getchannel("A").point(lambda v: int(v * e)))
    x = cx - p.width / 2 + drift[0] * u; y = cy - p.height / 2 + drift[1] * u + 50 * (1 - e)
    img.alpha_composite(p, (int(x), int(y)))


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
        self.t0, self.t1, self.xf, self.tr, self.roll = t0, t1, xf, tr, (0, 0)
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


class Raaganna(Shot):
    """Approved design. Beat k of the section is at film second 0.5625 k: ನಮ್ಮ on beat 1, ರಾ ಘ ಣ್ಣ on beats 2-4."""
    AKS = ["ರಾ", "ಘ", "ಣ್ಣ"]
    def render(self, t):
        lt = self.lt(t)
        z = 1 + .06 * (.5 - .5 * math.cos(lt / 5 * math.pi * 2)); w, h = 600 / z, 400 / z; cx, cy = 700 + 6 * lt, 270
        im = _crowd().crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2)))
        sc = max(W / im.width, H / im.height); im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.BILINEAR)
        im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(9))
        a = np.asarray(im).astype(np.float32) * _crowd_grade()
        a += gauss(1250, 420, 330)[..., None] * (95 * ease(lt / 1.0)) * np.array([255, 140, 40], np.float32) / 255
        if lt < 1.7:                                         # the golden-white burst, receding to the right
            fx = -500 + (lt / 1.7) ** 1.4 * 2900
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); front = fx + 180 * np.sin(yy / H * np.pi)
            dd = (xx - front) / 260.0; wa = np.clip(dd, 0, 1)[..., None]; ga = np.clip(np.exp(-(dd ** 2) * 1.6) * .85, 0, 1)[..., None]
            a = a * (1 - ga) + np.array([255, 214, 90], np.float32) * ga
            a = a * (1 - wa) + np.array([255, 252, 240], np.float32) * wa
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        img = Image.alpha_composite(img, _bokeh())
        u = ease((lt + .6) / .9); P = _wave()
        if u < .999:
            P = P.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -int((1 - u) * 120))); P.putalpha(P.getchannel("A").point(lambda v: int(v * u)))
        img = Image.alpha_composite(img, P)
        rise(img, "ಜನರ ಮನದಲ್ಲಿ ಒಬ್ಬರೇ…", "serif2", 48, CREAM, 140, 250, lt, .25, .5, dist=0)
        rise(img, "ನಮ್ಮ", "serif2", 110, WGOLD, 140, 330, lt, .5625, .4, dist=0)
        shown = ""
        for k, ak in enumerate(self.AKS):
            t0 = .5625 * (2 + k)
            if lt >= t0: shown += ak
        if shown:
            k = len([1 for j in range(3) if lt >= .5625 * (2 + j)]) - 1; t0 = .5625 * (2 + k)
            prev = "".join(self.AKS[:k]); e = ease((lt - t0) / .3)
            if prev: put(img, prev, "serif", 220, WHITE, 120, 440)
            if e < .999:      # the newest akshara drops in
                full_w = tw(shown, "serif", 220); prev_w = tw(prev, "serif", 220) if prev else 0
                Lr = Image.new("RGBA", (W, H)); put(Lr, shown, "serif", 220, WHITE, 120, 440 - 40 * (1 - e))
                m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((120 + prev_w - 6, 0, W, H), fill=int(255 * e)); Lr.putalpha(ImageChops.multiply(Lr.getchannel("A"), m))
                img.alpha_composite(Lr)
            else: put(img, shown, "serif", 220, WHITE, 120, 440)
        if lt > 2.6:
            u2 = ease((lt - 2.6) / .6); ImageDraw.Draw(img).rectangle((150, 800, 150 + int(410 * u2), 804), fill=SAFF)
        if 2.8 < lt < 4.0:                                   # a light sweep
            u3 = (lt - 2.8) / 1.2; x = -400 + u3 * (W + 800)
            m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(x, 0), (x + 160, 0), (x - 140, H), (x - 300, H)], fill=60)
            img = Image.alpha_composite(img, Image.merge("RGBA", [Image.new("L", (W, H), 255)] * 3 + [m.filter(ImageFilter.GaussianBlur(40))]))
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


class MapCool(Shot):
    bright = True
    def render(self, t):
        lt = self.lt(t); rot = -.12 + .16 * (1 - eio(lt / self.dur)); z = 30 * ease(lt / 1.2) + .01
        P = lambda x, y, zz=0: proj(x, y, zz, rot=rot)
        img = cool_bg((960, 300)).copy(); d = ImageDraw.Draw(img)
        for i in range(-30, 31):
            d.line([P(i * 40, -900), P(i * 40, 1200)], fill=STEEL + (22,), width=1); d.line([P(-1300, i * 40), P(1300, i * 40)], fill=STEEL + (22,), width=1)
        segs = _segs()
        lit = {n: ease((lt - (1.4 + .5 * k)) / .45) for k, n in enumerate(ORDER)}
        tops = {n: mix((236, 240, 250), (NAVY if n == "shivamogga" else mix(ICE, NAVY2, ORDER.index(n) / 7)), lit[n]) for n, _ in segs}
        Sh = Image.new("RGBA", (W, H)); ds = ImageDraw.Draw(Sh)
        for n, ps in segs: ds.polygon([P(x, y) for x, y in ps], fill=NAVY + (110,))
        img.alpha_composite(ImageChops.offset(Sh.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(4)).resize((W, H)), 10, 22))
        Lr = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(Lr); sides = []
        for n, ps in segs:
            b = [P(x, y) for x, y in ps]; tt_ = [P(x, y, z) for x, y in ps]
            for i in range(len(ps)):
                j = (i + 1) % len(ps); ex, ey = ps[j][0] - ps[i][0], ps[j][1] - ps[i][1]; L2 = math.hypot(ex, ey) or 1
                lam = clamp(.5 + .5 * ((ey / L2) * .5 + (-ex / L2) * .85))
                sides.append(((b[i][1] + b[j][1]) / 2, [b[i], b[j], tt_[j], tt_[i]], mix(NAVY, STEEL, lam)))
        for _, poly, c in sorted(sides, key=lambda s: s[0]): d.polygon(poly, fill=c + (255,))
        for n, ps in segs: d.polygon([P(x, y, z) for x, y in ps], fill=tops[n] + (255,))
        for n, ps in segs:
            tt_ = [P(x, y, z) for x, y in ps]; d.line(tt_ + tt_[:1], fill=(255, 255, 255, 220), width=4); d.line(tt_ + tt_[:1], fill=NAVY + (255,), width=2)
        img.alpha_composite(Lr)
        cen = {n: P(np.mean([p[0] for p in ps]), np.mean([p[1] for p in ps]), z) for n, ps in segs}
        pa = clamp((lt - 5.4) / 1.0)
        if pa > 0:                                           # gold lines from Shivamogga to every segment
            A = Image.new("RGBA", (W, H)); da = ImageDraw.Draw(A); C = cen["shivamogga"]
            for n, _ in segs:
                if n == "shivamogga": continue
                X, Y = cen[n]; pts = [(C[0] + (X - C[0]) * q, C[1] + (Y - C[1]) * q - math.sin(q * math.pi) * 95) for q in np.linspace(0, pa, 40)]
                da.line(pts, fill=CGOLD + (255,), width=3)
            img.alpha_composite(A.filter(ImageFilter.GaussianBlur(5))); img.alpha_composite(A)
        d = ImageDraw.Draw(img)
        for n, _ in segs:                                    # a pin pops up on each segment as it fills
            e = ease((lit[n] - .3) / .7)
            if e <= 0: continue
            X, Y = cen[n]; h = (118 if n == "rural" else 62) * e; nm = L(SEG_NAMES[n]); f = font(nm, "sansb", 23)
            d.line((X, Y, X, Y - h), fill=NAVY + (230,), width=2); d.ellipse((X - 8, Y - 8, X + 8, Y + 8), fill=CGOLD, outline=(255, 255, 255), width=3)
            w_ = f.getlength(nm); bx = (X - w_ / 2 - 14, Y - h - 40, X + w_ / 2 + 14, Y - h - 4)
            B = Image.new("RGBA", (W, H)); db = ImageDraw.Draw(B)
            db.rounded_rectangle(bx, 14, fill=(255, 255, 255, int(240 * e)), outline=NAVY2 + (int(255 * e),), width=2)
            db.text((X, Y - h - 22), nm, font=f, fill=NAVY + (int(255 * e),), anchor="mm"); img.alpha_composite(B); d = ImageDraw.Draw(img)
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
        if lt > .6:
            u = ease((lt - .6) / 1.1); p = _namaste(); h = p.height; al = p.getchannel("A")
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
        z = 1 + .035 * eio(lt / self.dur)
        return push(img.convert("RGB"), z, .62, .45)


class Blessing(Shot):
    WORDS = "ಶ್ರೀ ಸಿಗಂದೂರು ಚೌಡೇಶ್ವರಿ ಅಮ್ಮನವರ ಆಶೀರ್ವಾದದೊಂದಿಗೆ".split()
    def render(self, t):
        lt = self.lt(t); z = 1.0 + .05 * ease(lt / self.dur)
        img = push(photo("n-blessing"), z, .5 + .06 * lt / self.dur, .5 - .04 * lt / self.dur).convert("RGBA")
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


@functools.lru_cache(None)
def dark_grad(side):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if side == "left": a = .14 + .82 * np.clip(1 - xx / (W * .74), 0, 1) ** 1.05
    elif side == "right": a = .14 + .82 * np.clip((xx - W * .26) / (W * .74), 0, 1) ** 1.05
    else: a = .1 + .86 * np.clip((yy - H * .38) / (H * .62), 0, 1) ** 1.0
    a = np.maximum(a, np.clip((140 - yy) / 140, 0, 1) * .45)       # a little shade under the chapter line at the top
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


PANELS = {"stems": panel_stems, "hbars": panel_hbars}


class Page(Shot):
    """One fact. it: dict(mode "light"/"dark", pic, print (small photo shown as a framed print), side, fx, fy,
    kick, big (prefix, value, suffix, decimals[, from]) or title, cap, lines, glyph; or panel (kind, spec): a graph
    ("stems") or bars on one scale ("hbars") drawn on the right instead of a photo, with pic as a blurred backdrop, and
    rows (figure, text) under the text)."""
    def __init__(self, t0, t1, it, chap, num, tr, xf=.85):
        super().__init__(t0, t1, xf, tr); self.it, self.chap, self.num = it, chap, num
        self.bright = it["mode"] == "light"
    def render(self, t):
        lt = self.lt(t); it = self.it; u = clamp(lt / max(self.dur, 1))
        light = self.bright; side = it.get("side", "left")
        if light:
            img = light_bg().copy()
            if it.get("panel"):
                if it.get("pic"):
                    bgp = cover(it["pic"], W - PX, H, it.get("fx", .5), it.get("fy", .5), blur=40)
                    bgp = Image.blend(bgp, Image.new("RGB", bgp.size, SNOW), .72)
                    img.paste(bgp, (PX, 0), fade_mask(W - PX, H))
            elif it.get("glyph"):
                g = glyph(it["glyph"], 520); e = ease((lt - .2) / 1.0)
                Lr = Image.new("RGBA", (W, H)); Lr.paste(NAVY2 + (int(255 * e * .9),), (1080, 260), g); img.alpha_composite(Lr)
            elif it.get("print"):
                bgp = cover(it["pic"], W - PX, H, .5, .5, blur=40)
                bgp = Image.blend(bgp, Image.new("RGB", bgp.size, SNOW), .55)
                img.paste(bgp, (PX, 0), fade_mask(W - PX, H))
                paste_print(img, it["pic"], 1350, 540, 880, 780, lt, .15, dur=self.dur)
            else:
                src = cover(it["pic"], round((W - PX) * 1.12), round(H * 1.12), it.get("fx", .5), it.get("fy", .5))
                ph = push(src, lerp(1.0, 1.07, eio(u)), .5, .5, (W - PX, H))
                img.paste(ph, (PX, 0), fade_mask(W - PX, H))
        else:
            if it.get("panel"):
                img = Image.blend(cover(it["pic"], W, H, it.get("fx", .5), it.get("fy", .5), blur=50), Image.new("RGB", (W, H), NAVY), .62).convert("RGBA")
                img.alpha_composite(dark_grad(side))
                img = add_glow(img, 1430, 520, 420, (60, 80, 140), .35)
            elif it.get("print"):
                img = Image.blend(cover(it["pic"], W, H, .5, .5, blur=50), Image.new("RGB", (W, H), NAVY), .55).convert("RGBA")
                img.alpha_composite(dark_grad(side))
                paste_print(img, it["pic"], 1330 if side == "left" else 590, 520, 900, 760, lt, .15, dur=self.dur)
            else:
                src = cover(it["pic"], round(W * 1.15), round(H * 1.15), it.get("fx", .5), it.get("fy", .5))
                z = lerp(1.0, 1.10, eio(u)); px = lerp(.4, .6, u) if it.get("pan", 1) else .5
                img = push(src, z, px, lerp(.55, .45, u)).convert("RGBA"); img.alpha_composite(dark_grad(side))
        if it.get("panel"): img = PANELS[it["panel"][0]](img, lt, it["panel"][1], light, self.dur)
        self.text(img, lt, light, side)
        return img.convert("RGB")

    def text(self, img, lt, light, side):
        it = self.it
        c_k, c_big, c_cap, c_ln = (STEEL, NAVY, NAVY, NAVY2) if light else (GOLD, WHITE, CREAM, (232, 226, 214))
        maxw = 780 if light else (700 if it.get("print") else 980)
        if it.get("panel"): maxw = 800
        x = 120 if side != "right" else W - 120 - maxw
        if side == "bottom": maxw = 1500
        # the chapter line at the top
        top = f"{self.num:02d}  ·  {L(self.chap)}"
        rise(img, top, "sansb", 30, STEEL if light else GOLD, 120, 92, lt, .1, .5, dist=10)
        if lt > .3: ImageDraw.Draw(img).rectangle((122, 144, 122 + int(90 * ease((lt - .3) / .6)), 147), fill=CGOLD if light else GOLD)
        # the block, built from the bottom for "bottom" pages
        blocks = []
        if it.get("kick"): blocks.append(("kick", L(it["kick"]), "sansb", fit(L(it["kick"]), "sansb", 36, maxw, 28) if it.get("panel") else 36))
        if it.get("big"):
            blocks.append(("big",))
        if it.get("title"):
            tt = L(it["title"])
            if "\n" in tt:                    # a chosen line break: the size is the largest that fits every line
                parts = tt.split("\n"); ts = min(fit(p, "serif", 84, maxw, 60) for p in parts)
                for ln in parts: blocks.append(("title", ln, "serif", ts))
            else:
                ts = fit(tt, "serif", 92 if side == "bottom" else 84, maxw, 66)
                for ln in wrap(tt, "serif", ts, maxw): blocks.append(("title", ln, "serif", ts))
        if it.get("cap"):
            cs = fit(L(it["cap"]), "sansb", 44, maxw, 34)
            for ln in wrap(L(it["cap"]), "sansb", cs, maxw): blocks.append(("cap", ln, "sansb", cs))
        lines = []
        for ln in it.get("lines", []):
            ls_ = fit(L(ln), "sans", 36, maxw, 30); lines += [(w_, ls_) for w_ in wrap(L(ln), "sans", ls_, maxw)]
        for w_, ls_ in lines: blocks.append(("line", w_, "sans", ls_))
        GAP = {"kick": 58, "big": 190, "title": None, "cap": None, "line": None}
        hs = []
        for b in blocks:
            if b[0] == "big": hs.append(190)
            elif b[0] == "kick": hs.append(62)
            elif b[0] == "title": hs.append(int(b[3] * 1.32))
            elif b[0] == "cap": hs.append(int(b[3] * 1.45))
            else: hs.append(int(b[3] * 1.5))
        rows = it.get("rows", []); RH = 74
        total = sum(hs) + (len(rows) * RH + 24 if rows else 0)
        y = (H - 90 - total) if side == "bottom" else max(230 if rows else 250, min(330, 560 - total // 2))
        tl = .35; ln_i = 0
        for b, h in zip(blocks, hs):
            if b[0] == "kick": rise(img, b[1], b[2], b[3], c_k, x, y, lt, tl, .5); tl += .2
            elif b[0] == "big": self.big(img, x, y, lt, tl, c_big, light); tl += .5
            elif b[0] == "title":
                rise(img, b[1], b[2], b[3], c_big if light else WHITE, x, y, lt, tl, .7, dist=34); tl += .25
            elif b[0] == "cap": rise(img, b[1], b[2], b[3], c_cap, x, y + 6, lt, tl + .35, .55); tl += .15
            else: rise(img, b[1], b[2], b[3], c_ln, x, y + 10, lt, tl + .6 + .22 * ln_i, .55); ln_i += 1
            y += h
        if rows: self.rows(img, rows, x, y + 24, lt, tl + .5, light, maxw)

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

    def big(self, img, x, y, lt, t0, col, light):
        b = self.it["big"]; pre, v, suf, dec = b[:4]; v0 = b[4] if len(b) > 4 else 0
        e = eio((lt - t0) / 1.4); val = lerp(v0, v, e) if e < 1 else v
        s = L(pre) + num(val, dec); a = clamp((lt - t0) / .3)
        if a <= 0: return
        suf = L(suf); lim = 760 if light else 960         # the number and its unit shrink together to stay clear of the photo
        us = 70 if not KN_RE.search(suf) else 62
        w0 = tw(L(pre) + num(v, dec), "serif", 150) + (10 + tw(suf, "serif2", us) if suf else 0)
        k = min(1.0, lim / w0); z = round(150 * k); us = round(us * k)
        put(img, s, "serif", z, col, x - 4, y + round((150 - z) * .55), a)
        sw = tw(L(pre) + num(v, dec), "serif", z)
        if suf:
            put(img, suf, "serif2", us, STEEL if light else GOLD, x - 4 + sw + 10, y + round((150 - z) * .55) + round((68 + (6 if KN_RE.search(suf) else 0)) * k), clamp((lt - t0 - .9) / .4))
