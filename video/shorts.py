"""The chapter shorts: one short video per development chapter, in Kannada and English. Each short is
ನಮ್ಮ ‘ರಾಗಣ್ಣ’, the development intro, one chapter, the closing montage and the thanks, as in the film, with a richer
treatment of the chapter itself: the camera turns, cranes and arcs over each photo in 3D (the photo is a plane seen
from a moving camera; nothing in it is changed, nothing zooms on the beat), the text floats over the photo with a soft
shadow, a light passes through the figures once they have counted up, gold sparks settle round the number, and the
pages change with 3D transitions (a cube turn, slats that flip, an organic reveal with a gold edge) besides the film's
own (the lotus, the page turn, the iris, the slit of light). Light effects stay on the text side, off the people.

Every short has its own timeline, in timeline seconds (tau) like beats.py: the picture plays SLOW (1.25) times slower,
so frame f shows tau = f / 37.5. tau 0 is the film's 123.30: the flash into ನಮ್ಮ ‘ರಾಗಣ್ಣ’ lands on 0.50, the
development intro runs 4.70-19.70 and the chapter starts at 19.70 (TI); the closing montage follows the chapter's last
bar and the thanks end 25 s later. shorts_music.py writes each short's score on the same timeline.

  python3 shorts.py intro  [--lang en]            frames every short shares (up to the chapter's title)
  python3 shorts.py outro  [--lang en]            frames every short shares (the montage and the thanks, after the join)
  python3 shorts.py ch K   [--lang en]            chapter K (1-9) with its two joins
  python3 shorts.py still K TAU[,TAU...] [--lang en] [--out DIR]   preview frames
Frames go to render/shorts/<lang>/{intro,outro,chK}/ (render/ is not committed); shorts_edit.py joins them with the
score."""
import os, sys, math, functools
LANG = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else os.environ.get("FILM_LANG", "kn")
assert LANG in ("kn", "en"), LANG
os.environ["FILM_LANG"] = LANG
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
V = os.path.dirname(os.path.abspath(__file__)) + "/"
sys.path.insert(0, V)
import compose as C, devfilm as DF, beats as BT, facts

W, H, FPS, SLOW = C.W, C.H, C.FPS, BT.SLOW
FPT = FPS * SLOW                      # frames per timeline second (37.5)
RG0, DV0, TI = .25, 4.70, 19.70       # ನಮ್ಮ ‘ರಾಗಣ್ಣ’, the development intro and the chapter start (tau)
BAR = 4 * 60 / 128.0                  # a bar of the intro and the chapters (128 bpm)
OUT_REF = 300.0                       # the closing montage is built once, starting here, and shifted into each short
SHARED_IN = int(math.floor((TI - .425) * FPT))     # frames below this are the same in every short
SHARED_OUT = 49                       # and from this frame of the closing on (after the join and the dust's fade)
clamp, lerp, eio, smooth = C.clamp, C.lerp, C.eio, C.smooth
GOLD = C.GOLD


def chapter_end(k): return TI + BT.CH_BARS[k] * BAR                    # k 0-based
def closing_at(k): return round(chapter_end(k) * FPT) / FPT            # snapped to a frame, so the shared frames match
def end_at(k): return closing_at(k) + 25.0
def closing_frame(k): return int(round(closing_at(k) * FPT))


def nframes(k):
    """The short's length in frames: the same as its score (shorts_music.py)."""
    import json
    p = V + "render/shorts/score_%d.json" % (k + 1)
    if os.path.exists(p): return json.load(open(p))["frames"]
    return int(round((chapter_end(k) + 25.0) * FPT - 1e-9))


# ------------------------------------------------------------------ time-shifted copies (the closing, built once)
class Shift:
    """Shows a shot, overlay or light dt seconds later than it was built for."""
    def __init__(self, o, dt):
        self.o, self.dt = o, dt
        if hasattr(o, "t0"): self.t0, self.t1 = o.t0 - dt, o.t1 - dt
    def __getattr__(self, k): return getattr(self.o, k)
    def render(self, t): return self.o.render(t + self.dt)
    def draw(self, img, t): return self.o.draw(img, t + self.dt)
    def light(self, a, t): return self.o.light(a, t + self.dt)


class Black(C.Shot):
    def render(self, t): return Image.new("RGB", (W, H))


# ------------------------------------------------------------------ the camera over a page's photo
CAM = {"ctx": None}
_PUSH = DF.push


def _rot(yaw, pitch, roll):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry


def _proj(pts, R, f, size):
    q = (R @ pts.T).T; z = f + q[:, 2]
    return np.stack([size[0] / 2 + f * q[:, 0] / z, size[1] / 2 + f * q[:, 1] / z], 1)


def cam_coeffs(src_size, z, px, py, size, yaw, pitch, roll, dx, dy, zk, f=2200.0):
    """Output pixel -> source pixel for a camera turned by yaw/pitch/roll (radians) over the plane that push() would
    show flat: the view of src zoomed by z about (px, py), enlarged by zk and moved by (dx, dy) output pixels."""
    sw, sh = src_size; vw, vh = sw / z, sh / z
    cx = (sw - vw) * px + vw / 2; cy = (sh - vh) * py + vh / 2; k = vw / size[0]
    src = np.array([(0, 0), (sw, 0), (sw, sh), (0, sh)], float)
    pl = np.stack([(src[:, 0] - cx) / k * zk + dx, (src[:, 1] - cy) / k * zk + dy, np.zeros(4)], 1)
    scr = _proj(pl, _rot(yaw, pitch, roll), f, size)
    return C.persp_coeffs([tuple(p) for p in scr], [tuple(p) for p in src])


def _covered(c, src_size, size):
    a, b, cc, d, e, ff, g, h = c
    for x, y in ((0, 0), (size[0], 0), (size[0], size[1]), (0, size[1])):
        den = g * x + h * y + 1; u = (a * x + b * y + cc) / den; v = (d * x + e * y + ff) / den
        if not (-.5 <= u <= src_size[0] + .5 and -.5 <= v <= src_size[1] + .5): return False
    return True


def cam_push(src, z, px=.5, py=.5, size=(W, H)):
    """push() seen through the page's camera (CAM["ctx"]): a gentle 3D turn instead of a flat crop."""
    ctx = CAM["ctx"]
    if ctx is None: return _PUSH(src, z, px, py, size)
    path, u, zk_cache = ctx
    yaw, pitch, roll, dx, dy = path(u)
    key = (src.size, size)
    zk = zk_cache.get(key)
    if zk is None:                    # one enlargement for the whole move, enough that no edge ever shows at any push or pan
        zk = 1.0
        combos = [(z_, px_, py_) for z_ in (1.0, 1.1) for px_ in (.4, .6) for py_ in (.45, .55)]
        for _ in range(80):
            if all(_covered(cam_coeffs(src.size, z_, px_, py_, size, *path(v), zk), src.size, size)
                   for v in np.linspace(0, 1, 9) for z_, px_, py_ in combos): break
            zk *= 1.008
        zk_cache[key] = zk
    c = cam_coeffs(src.size, z, px, py, size, yaw, pitch, roll, dx, dy, zk)
    return src.transform(size, Image.PERSPECTIVE, tuple(c), Image.BICUBIC)


D2R = math.pi / 180


def cam_path(style, calm=False):
    """Camera moves over a photo, u 0..1 over the page: (yaw, pitch, roll, dx, dy). calm: a photo framed on a detail
    (pan=0) turns less and does not travel."""
    m = .55 if calm else 1.0; tr = 0.0 if calm else 1.0
    def P(a0, a1, p0, p1, r0, r1, x0, x1, y0, y1):
        def f(u):
            e = eio(u) * .7 + u * .3
            return (lerp(a0, a1, e) * D2R * m, lerp(p0, p1, e) * D2R * m, lerp(r0, r1, e) * D2R * m,
                    lerp(x0, x1, e) * tr, lerp(y0, y1, e) * tr)
        return f
    return {"orbit":  P(5.0, -3.5, 1.2, -.4, 0, 0, 36, -30, 0, 0),
            "orbitR": P(-5.0, 3.5, -.8, .6, 0, 0, -36, 30, 0, 0),
            "crane":  P(1.0, -1.0, -4.2, 2.2, 0, 0, 0, 0, 34, -28),
            "arc":    P(3.6, -3.0, 2.4, -1.6, -.9, .7, 18, -18, -12, 12),
            "drift":  P(-1.6, 1.6, .6, -.6, 1.3, -1.1, 42, -42, 0, 0)}[style]


CAMS = ["orbit", "crane", "arc", "orbitR", "drift"]


# ------------------------------------------------------------------ light on the text side
@functools.lru_cache(None)
def _spot(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    return np.exp(-(x * x + y * y) / (2 * (r / 2.2) ** 2))


def add_spot(a, x, y, r, col, k):
    s = _spot(int(r)); r = int(r); x0, y0 = int(x) - r, int(y) - r
    xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + 2 * r + 1), min(H, y0 + 2 * r + 1)
    if xs < xe and ys < ye: a[ys:ye, xs:xe] += s[ys - y0:ye - y0, xs - x0:xe - x0, None] * np.array(col, np.float32) * k


_R = np.random.default_rng(404)
SPARKS = [(_R.uniform(0, 6.283), _R.uniform(50, 200), _R.uniform(1.0, 2.8), _R.uniform(.45, .9), _R.uniform(-.1, .1)) for _ in range(20)]
BOKEH = [(_R.uniform(0, 1), _R.uniform(.08, .92), _R.uniform(14, 46), _R.uniform(-.06, .06), _R.uniform(-.05, -.015), _R.uniform(0, 6.28)) for _ in range(14)]


class RichPage(DF.Page):
    """A chapter page with the shorts' camera, floating text, sheen, sparks and a lens streak."""
    def __init__(self, t0, t1, it, chap, num, tr, cam="orbit", xf=.85):
        super().__init__(t0, t1, it, chap, num, tr, xf)
        self.cam = cam_path(cam, calm=it.get("pan", 1) == 0 or it.get("side") == "bottom")
        self._zk = {}; self._txt = None; self._big = None; self._bbox = None

    def big(self, img, x, y, lt, t0, col, light, zb=150, lim=None):
        self._big = (x, y, t0, zb); return super().big(img, x, y, lt, t0, col, light, zb, lim)

    def text(self, img, lt, light, side):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); super().text(layer, lt, light, side); self._txt = layer

    def bbox(self, light, side):
        """The text's box, and the big number's right end (where the sparks fly from), from the finished text."""
        if self._bbox is None:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); big = self._big; DF.Page.text(self, layer, 99.0, light, side); self._big = big
            al = layer.getchannel("A").point(lambda v: 255 if v > 40 else 0)
            self._bbox = al.getbbox() or (120, 300, 1000, 700)
            self._numend = None
            if big:
                bx, by, _, zb = big; rb = al.crop((0, int(by), W, int(by + zb * .9))).getbbox()
                if rb: self._numend = (rb[2], by + (rb[1] + rb[3]) / 2)
        return self._bbox

    def render(self, t):
        lt = self.lt(t); u = clamp(lt / max(self.dur, 1)); it = self.it
        CAM["ctx"] = (self.cam, u, self._zk); DF.push = cam_push
        try: base = super().render(t)
        finally: DF.push = _PUSH; CAM["ctx"] = None
        txt, self._txt = self._txt, None
        if txt is None: return base                       # the runway page draws its own text band
        light, side = self.bright, it.get("side", "left")
        x0, y0, x1, y1 = self.bbox(light, side)
        out = base.convert("RGBA")
        dxt = round(lerp(7, -7, eio(u))) if not light else round(lerp(4, -4, eio(u)))
        if not light:                                    # a soft shadow lifts the text off the photo
            al = txt.getchannel("A").resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
            sh = Image.new("RGBA", (W, H), (4, 8, 20, 0)); sh.putalpha(al.point(lambda v: int(v * .62)))
            out.alpha_composite(sh, (dxt + 3, 8))
        t_land = (self._big[2] + 1.45) if self._big else 1.2     # when the number has counted up (or the title is in)
        k = clamp((lt - t_land) / .8)
        glow = None
        if 0 < k < 1:                                    # a warm gold light passes once through the figures and words
            a = np.asarray(txt, np.float32); al = a[..., 3:4] / 255
            xx = np.arange(W, dtype=np.float32)[None, :, None] + np.arange(H, dtype=np.float32)[:, None, None] * .35
            c = lerp(x0 - 260, x1 + 420, eio(k)); band = np.exp(-((xx - c) / 80) ** 2) * math.sin(math.pi * k)
            col = np.array((255, 196, 92) if not light else (226, 150, 40), np.float32)
            a[..., :3] = a[..., :3] + (col - a[..., :3]) * band * (.85 if not light else .7)
            txt = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
            if not light:                                # and a soft glow round the letters it lights
                g = Image.fromarray(np.clip(al[..., 0] * band[..., 0] * 255, 0, 255).astype(np.uint8), "L")
                glow = np.asarray(g.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR), np.float32) / 255
        out.alpha_composite(txt, (dxt, 0))
        arr = np.asarray(out.convert("RGB"), np.float32)
        if glow is not None:
            gl = np.roll(glow, dxt, axis=1) if dxt else glow
            arr += gl[..., None] * np.array((255, 178, 70), np.float32) * 1.1
        if not light: self.vfx(arr, lt, u, (x0 + dxt, y0, x1 + dxt, y1), t_land, dxt)
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    def vfx(self, a, lt, u, box, t_land, dxt=0):
        x0, y0, x1, y1 = box
        e = clamp((lt - .05) / .85)                       # an anamorphic streak crosses the text side as the page lands
        right = self.it.get("side") == "right"
        if 0 < e < 1:
            yy = max(40, y0 - 26); k = math.sin(math.pi * e) ** 1.2
            xc = lerp(x1 + 380, x0 - 260, eio(e)) if right else lerp(x0 - 380, x1 + 260, eio(e))
            ys = np.arange(H, dtype=np.float32)[:, None]; xs = np.arange(W, dtype=np.float32)[None, :]
            core = np.exp(-((ys - yy) / 2.2) ** 2) + .35 * np.exp(-((ys - yy) / 14) ** 2)
            keep = np.clip((xs - (x0 - 220)) / 200, 0, 1) if right else np.clip((x1 + 220 - xs) / 200, 0, 1)
            along = np.exp(-((xs - xc) / 520) ** 2) * keep
            a += (core * along)[..., None] * np.array((255, 214, 160), np.float32) * .85 * k
            if (x0 - 220 < xc < x1 + 220): add_spot(a, xc, yy, 46, (255, 226, 180), .55 * k)
        if self._big and getattr(self, "_numend", None):  # gold sparks fly off the last digit as the number lands
            ex, ey = self._numend; ex += dxt; s = lt - t_land + .1
            if 0 < s < 1.2:
                for ang, sp, r, br, curl in SPARKS:
                    th = -1.25 + (ang / 6.283) * 2.5 + curl * s * 3      # a fan to the right, up and down
                    for j, lag in enumerate((0, .035, .07)):             # the spark and its short trail
                        ss = max(0.0, s - lag); d = sp * 1.1 * (1 - math.exp(-ss * 3.2))
                        px, py = ex + 18 + math.cos(th) * d, ey + math.sin(th) * d * .75 + 70 * ss * ss
                        if not (box[0] - 40 < px < box[2] + 60): continue
                        add_spot(a, px, py, r * 4.0 * (1 - .25 * j), (255, 196, 100), br * .95 * (1 - .35 * j) * clamp(1 - s / 1.2) ** 1.4)
        f = clamp(lt / .8) * clamp((self.dur - lt) / .8)  # slow bokeh drifting up on the text side
        for bx_, by_, r, vx, vy, ph in BOKEH:
            px = (x0 - 120) + bx_ * (x1 - x0 + 240) + vx * lt * 60
            fr = (by_ - abs(vy) * lt * 1.4) % 1.0          # rises through the text's band, fading in and out at its ends
            py = (y0 - 140) + fr * (y1 - y0 + 280)
            add_spot(a, px, py, r, (255, 206, 140), .07 * f * math.sin(math.pi * fr) * (.6 + .4 * math.sin(lt * 1.7 + ph)))


# ------------------------------------------------------------------ 3D transitions
def _bg_for(prev, new):
    """What is seen round the pieces of a 3D transition: the new picture, darkened and softened."""
    b = new.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2)).resize((W, H), Image.BILINEAR)
    return Image.blend(b, Image.new("RGB", (W, H), (6, 9, 22)), .55)


def _quad(img, pts, out_size=(W, H)):
    c = C.persp_coeffs([tuple(p) for p in pts], [(0, 0), (img.width, 0), (img.width, img.height), (0, img.height)])
    return img.transform(out_size, Image.PERSPECTIVE, tuple(c), Image.BICUBIC)


def _quad_mask(pts):
    m = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(m).polygon([(x * 2, y * 2) for x, y in pts], fill=255)
    return m.resize((W, H), Image.LANCZOS)


def _shade(img, k):
    return Image.blend(img, Image.new("RGB", img.size, (4, 6, 16)), clamp(k)) if k > .005 else img


def tr_cube(prev, new, a, f=3600.0):
    """The picture turns away as one face of a cube and the next face turns in (no zoom)."""
    e = eio(a); th = e * math.pi / 2; zc = W / 2
    def face(x0, x1, ang):                # a face of width W at the cube's front, turned by ang about the cube's centre
        pts = []
        for x, y in ((x0, -H / 2), (x1, -H / 2), (x1, H / 2), (x0, H / 2)):
            X = (x) * math.cos(ang) + (-zc) * math.sin(ang); Z = -(x) * math.sin(ang) + (-zc) * math.cos(ang)
            z = f + zc + Z; pts.append((W / 2 + f * X / z, H / 2 + f * y / z))
        return pts
    out = _bg_for(prev, new)
    pp = face(-W / 2, W / 2, th); pn = face(-W / 2, W / 2, th - math.pi / 2)
    for img, pts, k in ((prev, pp, .75 * e), (new, pn, .75 * (1 - e))):
        if pts[1][0] - pts[0][0] > 2:
            out.paste(_shade(_quad(img, pts), k), (0, 0), _quad_mask(pts))
    d = ImageDraw.Draw(out); xe = round(pp[1][0])
    if 0 < e < 1: d.line([(xe, round(pp[1][1])), (xe, round(pp[2][1]))], fill=GOLD, width=3)
    return out


def _quad_box(img, pts):
    """img warped onto the quad pts (screen), only inside the quad's box: (piece, mask, (x0, y0))."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, y0 = max(0, int(math.floor(min(xs)))), max(0, int(math.floor(min(ys))))
    x1, y1 = min(W, int(math.ceil(max(xs))) + 1), min(H, int(math.ceil(max(ys))) + 1)
    if x1 - x0 < 2 or y1 - y0 < 2: return None
    loc = [(x - x0, y - y0) for x, y in pts]
    c = C.persp_coeffs(loc, [(0, 0), (img.width, 0), (img.width, img.height), (0, img.height)])
    piece = img.transform((x1 - x0, y1 - y0), Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    m = Image.new("L", ((x1 - x0) * 2, (y1 - y0) * 2), 0); ImageDraw.Draw(m).polygon([(x * 2, y * 2) for x, y in loc], fill=255)
    return piece, m.resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0)


def tr_slats(prev, new, a, n=9, f=2600.0):
    """Upright slats flip one after another, from the old picture on their fronts to the new on their backs, with a
    gold edge while they turn."""
    out = _bg_for(prev, new); d = ImageDraw.Draw(out); stg = .055
    for i in range(n):
        ai = clamp((a - i * stg) / (1 - (n - 1) * stg)); phi = math.pi * eio(ai)
        xa, xb = round(i * W / n), round((i + 1) * W / n); hw = (xb - xa) / 2; xc = (xa + xb) / 2
        c, s_ = math.cos(phi), math.sin(phi)
        if abs(c) < .03: continue
        back = c < 0; img = (new if back else prev).crop((xa, 0, xb, H))
        pts = []
        for x, y in ((-hw, -H / 2), (hw, -H / 2), (hw, H / 2), (-hw, H / 2)):
            X, Z = (-x * c, -x * s_) if back else (x * c, x * s_)
            pts.append((W / 2 + f * (xc - W / 2 + X) / (f + Z), H / 2 + f * y / (f + Z)))
        r = _quad_box(img, pts)
        if r is None: continue
        piece, m, xy = r; out.paste(_shade(piece, .55 * (1 - abs(c))), xy, m)
        if 0 < ai < 1:
            ex = round(max(p[0] for p in pts)); d.line([(ex, round(min(p[1] for p in pts))), (ex, round(max(p[1] for p in pts)))], fill=GOLD, width=2)
    return out


@functools.lru_cache(None)
def _organic_field():
    rng = np.random.default_rng(77); w, h = 240, 135
    n = rng.standard_normal((h, w)); F = np.fft.rfft2(n)
    ky = np.fft.fftfreq(h)[:, None]; kx = np.fft.rfftfreq(w)[None, :]
    nz = np.fft.irfft2(F * np.exp(-(kx ** 2 + ky ** 2) / (2 * .012 ** 2)), s=(h, w)); nz = (nz - nz.min()) / (nz.max() - nz.min())
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); r = np.sqrt(((x - w * .78) / w) ** 2 + ((y - h * .5) / h * .62) ** 2) / .9
    fld = .8 * r + .2 * nz
    big = Image.fromarray(np.clip(fld, 0, 1).astype(np.float32), "F").resize((W, H), Image.BICUBIC)
    return np.asarray(big, np.float32)


@functools.lru_cache(None)
def _organic_grad():
    gy, gx = np.gradient(_organic_field()); return np.maximum(np.hypot(gx, gy), 1e-5)


def tr_organic(prev, new, a):
    """The new picture spreads in from the right like ink, along a thin warm gold edge."""
    fld = _organic_field(); th = lerp(-.05, 1.08, eio(a))
    d = (fld - th) / _organic_grad()                      # distance from the edge, in pixels
    m = np.clip(.5 - d / 10, 0, 1)[..., None]
    o = np.asarray(prev, np.float32) * (1 - m) + np.asarray(new, np.float32) * m
    edge = (np.exp(-(d / 3.0) ** 2) + .35 * np.exp(-(d / 14) ** 2))[..., None]
    o += edge * np.array((255, 186, 84), np.float32) * .8 * (1 - .5 * a)
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))


RICH = {"cube": tr_cube, "slats": tr_slats, "organic": tr_organic}


def transition(prev, new, a, kind):
    return RICH[kind](prev, new, a) if kind in RICH else C.transition(prev, new, a, kind)


TR_SHORT = ["cube", "lotus", "slats", "door", "organic", "iris", "cube", "streak", "slats", "organic", "door", "lotus"]


# ------------------------------------------------------------------ the short's timeline
def intro_parts():
    S, O, L = [], [], []
    S.append(Black(0.0, RG0 + .7, xf=0))
    S.append(DF.Raaganna(RG0, DV0 + .5, xf=.6, tr="flash"))
    DB = lambda n: DV0 + n * BAR
    S.append(DF.MapCool(DB(0) - .425, DB(3) + .5, xf=.85, tr="wipe"))
    S.append(DF.DevTitle(DB(3) - .425, DB(5) + .5, xf=.85, tr="dissolve"))
    S.append(DF.Medallions(DB(5) - .425, DB(8) + .5, xf=.85, tr="dissolve"))
    L.append(C.Sweep(DB(0), 1.0)); L.append(C.Dust(-5.3, 5.0, n=40, seed=5, k=.5))
    C.settle(S)
    return S, O, L


def chapter_parts(k):
    S, O, L = [], [], []
    title, items = facts.CHAPTERS[k]
    assert len(items) == len(BT.CH_ITEMS[k]), k
    title = DF.L(title)
    CB = lambda n, b=0: TI + (4 * n + b) * BAR / 4
    T = CB(0); t_end = CB(BT.CH_BARS[k])
    if k == 3:
        S.append(DF.TempleIntro(T - .425, CB(4) + .5, k + 1, xf=.85, tr="lotus"))
        S.append(DF.Blessing(CB(4) - .425, CB(8) + .5, xf=.85, tr="glow"))
        L.append(C.Sweep(CB(4), 1.0))
    else:
        first = items[0]["pic"]
        S.append(C.Fill(first, T - .425, CB(2) + .5, (1.1, 1.16), (.5, .5), (.5, .5), blur=40, dim=.6, xf=.85, tr="lotus"))
        L.append(C.Sweep(T + .1, 1.0)); L.append(C.RaysL(T, CB(2) - .1, W // 2, 330, .3))
        O.append(C.Fn(C.big_number(f"{k + 1:02d}"), T - .2, CB(2) - .2))
        O.append(C.Lotus3D(T + .1, CB(2) - .2, W // 2, 310, 230))
        O.append(C.Text([(f"{k + 1:02d}  /  09", "sansb", 38, GOLD)], T + .2, CB(2) - .2, W // 2, 420, "center", "rise", "tc"))
        O.append(C.Kinetic(title, "serif", 104, C.WHITE, CB(0, 1), CB(2) - .2, W // 2, 540, "cc"))
        O.append(C.Fn(C.centre_lines(640, 520), T + .6, CB(2) - .2))
    cuts = BT.CUTS[k]
    for i, it in enumerate(items):
        if it.get("skip"): continue    # as in the film: a page taken out gives its bars to the page before it
        nx = next((j for j in range(i + 1, len(items)) if not items[j].get("skip")), None)
        a = CB(cuts[i]) - .425; b = (CB(cuts[nx]) - .425 + .9) if nx is not None else t_end + .9
        S.append(RichPage(a, b, it, title, k + 1, it.get("tr") or TR_SHORT[(3 * k + i) % len(TR_SHORT)],
                          CAMS[(2 * k + i) % len(CAMS)], xf=.85))
        if it["mode"] == "dark":       # as in the film: the sweep waits for a page turn, and none over the cable car's sky
            if it.get("seq") != "cablecar": L.append(C.Sweep(CB(cuts[i]) + .2 + (.75 if it.get("tr") == "door" else 0), 1.0))
            L.append(C.Dust(a, b, n=26, seed=k * 7 + i, k=.35))
    left = [s for s in S if isinstance(s, RichPage) and s.bright and s.it.get("side") == "right" and "pic" in s.it]
    L.append(C.Dust(0, t_end + 1.2, n=28, seed=21, k=.28, behind=(lambda t: C.photo_left_behind(t, left)) if left else None))
    C.settle(S)
    return S, O, L


CL_FILM = BT.SECTIONS["closing"][0] - C.SH          # where the closing starts in the film (main time)


@functools.lru_cache(None)
def outro_lists():
    """The film's own closing montage and thanks (shots, words, lights), moved to start at OUT_REF; the first photo
    comes in through a warm glow on the hit."""
    dtf = CL_FILM - OUT_REF
    S = [Shift(s, dtf) for s in C.shots if s.t0 >= CL_FILM - .2]
    O = [Shift(o, dtf) for o in C.overlays if getattr(o, "t0", -1e9) >= CL_FILM + 14.0]
    L = [Shift(l, dtf) for l in C.lights if getattr(l, "t0", -1e9) >= CL_FILM - .6]
    L.append(C.Dust(OUT_REF - 1.2, OUT_REF + 26.0, n=28, seed=21, k=.28, behind=lambda t: C.final_behind(t + dtf)))   # behind the final card
    S.sort(key=lambda x: x.t0); S[0].tr = "glow"
    return S, O, L


def parts_for(k):
    """Everything one short shows, on its own timeline."""
    Si, Oi, Li = intro_parts(); Sc, Oc, Lc = chapter_parts(k); So, Oo, Lo = outro_lists()
    dt = OUT_REF - closing_at(k)
    return (Si + Sc + [Shift(s, dt) for s in So], Oi + Oc + [Shift(o, dt) for o in Oo],
            Li + Lc + [Shift(l, dt) for l in Lo], end_at(k))


def render_t(t, shots, overlays, lights, END):
    """compose.render_t with the shorts' transitions and fade."""
    act = [s for s in shots if s.t0 <= t < s.t1]; act.sort(key=lambda s: s.t0)
    img = act[0].render(t) if act else Image.new("RGB", (W, H))
    for s in act[1:]:
        a = clamp((t - s.t0) / s.xf) if s.xf > 0 else 1
        img = transition(img, s.render(t), a, s.tr) if a < 1 else s.render(t)
    vk = 1.0
    if act and getattr(act[-1], "bright", False) or (len(act) > 1 and getattr(act[-2], "bright", False)):
        top = act[-1]; a_ = clamp((t - top.t0) / top.xf) if top.xf > 0 else 1
        kn_ = 0.0 if getattr(top, "bright", False) else 1.0; kp_ = 0.0 if len(act) > 1 and getattr(act[-2], "bright", False) else 1.0
        vk = kn_ if a_ >= 1 or len(act) < 2 else lerp(kp_, kn_, a_)
    arr = np.asarray(img, np.float32) * (1 - (1 - C.vignette()) * vk)
    for l in lights: l.light(arr, t)
    if t > END - 1.4: arr *= clamp((END - t) / 1.4)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    for o in overlays: o.draw(img, t)
    if t > END - 1.4: img = Image.blend(img.convert("RGB"), Image.new("RGB", (W, H)), 1 - clamp((END - t) / 1.4))
    return img.convert("RGB")


def frame(k, f, P=None):
    P = P or parts_for(k); return render_t(f / FPT, *P)


def outro_frame(j):
    """Frame j of the closing (j >= SHARED_OUT), the same in every short."""
    S, O, L = outro_lists(); return render_t(OUT_REF + j / FPT, S, O, L, OUT_REF + 25.0)


# ------------------------------------------------------------------ rendering
def _job(args):
    kind, k, fs, out = args
    P = parts_for(k) if kind == "ch" else (parts_for(0) if kind == "intro" else None)
    for f in fs:
        p = out + "%05d.jpg" % f
        if os.path.exists(p): continue
        im = outro_frame(f) if kind == "outro" else render_t(f / FPT, *P)
        im.save(p, quality=92)
    return len(fs)


def run(kind, k=0, procs=2, frames=None):
    import multiprocessing as mp, time
    base = V + "render/shorts/%s/" % LANG
    out = base + ("intro/" if kind == "intro" else "outro/" if kind == "outro" else "ch%d/" % (k + 1))
    os.makedirs(out, exist_ok=True)
    if frames is None:
        if kind == "intro": frames = range(0, SHARED_IN)
        elif kind == "outro": frames = range(SHARED_OUT, int(round(25.0 * FPT)))
        else: frames = range(SHARED_IN, closing_frame(k) + SHARED_OUT)
    fs = list(frames); bl = [fs[i::procs * 6] for i in range(procs * 6)]
    t0 = time.time(); n = 0
    with mp.Pool(procs) as p:
        for c in p.imap_unordered(_job, [(kind, k, b, out) for b in bl if b]):
            n += c; print(f"{kind}{k + 1 if kind == 'ch' else ''} {LANG}: {n}/{len(fs)}  {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--lang" in sys.argv: a = [x for x in a if x != sys.argv[sys.argv.index("--lang") + 1]]
    procs = int(sys.argv[sys.argv.index("--procs") + 1]) if "--procs" in sys.argv else 2
    if a[0] == "intro": run("intro", procs=procs)
    elif a[0] == "outro": run("outro", procs=procs)
    elif a[0] == "ch": run("ch", int(a[1]) - 1, procs=procs)
    elif a[0] == "still":
        k = int(a[1]) - 1; P = parts_for(k)
        od = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else V + "render/shorts/stills/"
        os.makedirs(od, exist_ok=True)
        for tau in a[2].split(","):
            f = int(round(float(tau) * FPT)); render_t(f / FPT, *P).save(od + "%s_ch%d_%05d.jpg" % (LANG, k + 1, f), quality=92)
            print(od + "%s_ch%d_%05d.jpg" % (LANG, k + 1, f))
