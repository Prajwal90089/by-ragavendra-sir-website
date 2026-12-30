"""Pencil sketch of a photo, drawn on screen: contour lines grow along the photo's own edges, then hatching and blended
graphite tone fill in, on cream paper. Everything is taken from the photo's pixels (filters only: nothing in the face
is moved or redrawn). The line drawing follows Lu, Xu and Jia (2012), "Combining sketch and tone for pencil drawing
production": the edges are gathered along eight directions and drawn back as short pencil strokes."""
import math, functools, os
import numpy as np, cv2
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

V = os.path.dirname(os.path.abspath(__file__)) + "/"
IMG = os.environ.get("SKETCH_IMG", V + "img/")      # the photos (and their mattes, img/mattes/, made with rembg)
WORK = 1000                       # the drawing is made at this width, then shown at about half of it
PAPER = np.array((246, 240, 227), np.float32); GRAPHITE = np.array((56, 56, 62), np.float32)


def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def _line_kernels(L, n=8):
    ks = []
    for i in range(n):
        th = math.pi * i / n; S = L * 4; img = Image.new("L", (S, S), 0); d = ImageDraw.Draw(img)
        dx, dy = math.cos(th) * (S / 2 - 3), math.sin(th) * (S / 2 - 3)
        d.line((S / 2 - dx, S / 2 - dy, S / 2 + dx, S / 2 + dy), fill=255, width=4)
        k = np.asarray(img.resize((L, L), Image.LANCZOS), np.float32); ks.append(k / k.sum())
    return ks


def stroke_map(g, L):
    """Lu et al.: the gradient, sorted into eight directions, convolved back with line segments (stroke darkness)."""
    gs = cv2.GaussianBlur(g, (0, 0), 1.1)
    G = np.hypot(cv2.Sobel(gs, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gs, cv2.CV_32F, 0, 1, ksize=3))
    ks = _line_kernels(L); R = np.stack([cv2.filter2D(G, -1, k) for k in ks]); idx = R.argmax(0)
    S = np.zeros_like(G)
    for i, k in enumerate(ks): S += cv2.filter2D(np.where(idx == i, G, 0).astype(np.float32), -1, k)
    return S


def geodesic_time(on, seeds, v, c_off=6.0):
    """Time at which a line drawn from the seeds (x, y, start) at v px/s reaches each pixel: along the lines it runs
    at full speed, across bare paper c_off times slower (so the pencil 'jumps' only short gaps)."""
    h, w = on.shape; n = h * w; idx = np.arange(n).reshape(h, w); cost = np.where(on, 1.0, c_off)
    rows, cols, wts = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        x0, x1 = (0, w - dx) if dx >= 0 else (-dx, w)
        a = idx[0:h - dy, x0:x1]; b = idx[dy:h, x0 + dx:x1 + dx]
        c = (cost[0:h - dy, x0:x1] + cost[dy:h, x0 + dx:x1 + dx]) / 2 * math.hypot(dx, dy)
        rows += [a.ravel(), b.ravel()]; cols += [b.ravel(), a.ravel()]; wts += [c.ravel(), c.ravel()]
    ys, xs = np.nonzero(on)
    for x, y, t0 in seeds:
        j = np.argmin((xs - x) ** 2 + (ys - y) ** 2)
        rows.append(np.array([n])); cols.append(np.array([idx[ys[j], xs[j]]])); wts.append(np.array([t0 * v + 1e-3]))
    A = coo_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))), shape=(n + 1, n + 1)).tocsr()
    return (dijkstra(A, directed=True, indices=n)[:n] / v).reshape(h, w).astype(np.float32)


def hatch(h, w, need, ang, spacing, length, width, rng, order, t0, t1, thr):
    """One layer of pencil hatching: rows of strokes at angle ang, laid only where need > thr (with a soft edge).
    Returns the layer's transmission (1 = bare paper) and the time each pixel is drawn (strokes are drawn one after
    another along their length; order(x, y) in 0-1 sets which part of the drawing is hatched first)."""
    T = np.ones((h, w), np.float32); Tm = np.full((h, w), np.inf, np.float32)
    d = np.array((math.cos(ang), -math.sin(ang))); nv = np.array((math.sin(ang), math.cos(ang)))
    R = math.hypot(w, h); strokes = []
    for k in range(int(-R / spacing), int(R / spacing) + 1):
        s = -R + rng.uniform(0, length)
        while s < R:
            ln = length * rng.uniform(.65, 1.3); c = np.array((w / 2, h / 2)) + nv * (k * spacing + rng.normal(0, spacing * .18)) + d * (s + ln / 2)
            s += ln * rng.uniform(.78, 1.05)
            if not (-ln < c[0] < w + ln and -ln < c[1] < h + ln): continue
            cx, cy = int(np.clip(c[0], 0, w - 1)), int(np.clip(c[1], 0, h - 1))
            if need[cy, cx] < thr + rng.normal(0, .05): continue
            strokes.append((c, ln, order(cx, cy) + rng.uniform(-.05, .05)))
    strokes.sort(key=lambda q: q[2]); n = len(strokes)
    for i, (c, ln, _) in enumerate(strokes):
        a = ang + rng.normal(0, .045); dd = np.array((math.cos(a), -math.sin(a))); nn = np.array((math.sin(a), math.cos(a)))
        bow = rng.normal(0, ln * .025); p0 = c - dd * ln / 2
        x0, y0 = np.floor(np.minimum(p0, p0 + dd * ln) - width * 2 - abs(bow) - 2).astype(int)
        x1, y1 = np.ceil(np.maximum(p0, p0 + dd * ln) + width * 2 + abs(bow) + 2).astype(int)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        if x1 <= x0 or y1 <= y0: continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        rx, ry = xx - p0[0], yy - p0[1]; u = (rx * dd[0] + ry * dd[1]) / ln
        off = rx * nn[0] + ry * nn[1] - bow * 4 * u * (1 - u)
        uc = np.clip(u, 0, 1); dist = np.hypot(off, (u - uc) * ln)
        cov = np.clip(width / 2 + .7 - dist, 0, 1)
        pr = np.minimum(1, uc / .1) * np.minimum(1, (1 - uc) / .35) ** .8 * rng.uniform(.75, 1.0)
        al = cov * pr
        if al.max() <= 0: continue
        T[y0:y1, x0:x1] *= 1 - al * .5
        ts = t0 + (t1 - t0) * (i / max(1, n - 1)) * .93 + .07 * (t1 - t0) * uc
        Tm[y0:y1, x0:x1] = np.where(al > .05, np.minimum(Tm[y0:y1, x0:x1], ts), Tm[y0:y1, x0:x1])
    Tm[~np.isfinite(Tm)] = t1
    return T, Tm


@functools.lru_cache(None)
def layers(name, seeds, face, out_w):
    """The drawing as layers (log-transmission, reveal time), at out_w wide. seeds: ((x, y, t), ...) in 0-1 of the
    photo, where (and when, 0-1 of the contour phase) the pencil starts each line; face: (x, y, rx, ry) in 0-1."""
    rng = np.random.default_rng(7)
    im = Image.open(IMG + name + ".jpg").convert("L"); w = WORK; h = round(im.height * w / im.width)
    g = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    try: m = np.asarray(Image.open(IMG + "mattes/" + name + ".png").convert("L").resize((w, h), Image.LANCZOS), np.float32) / 255
    except FileNotFoundError: m = np.ones((h, w), np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 3)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fx, fy, frx, fry = face[0] * w, face[1] * h, face[2] * w, face[3] * h
    r = np.sqrt(((xx - fx) / frx) ** 2 + ((yy - fy) / fry) ** 2)                 # 1 at the edge of the face
    # how far the drawing reaches: the person in full, the background as a loose halo round the head; both fade
    # out towards the edges of the sheet and, more slowly, down the shoulders
    edge = smooth(np.minimum.reduce([xx / 70, (w - 1 - xx) / 70, yy / 60, (h - 1 - yy) / 260]))
    lower = 1 - smooth((yy - h * .70) / (h * .30)) * .85
    reach = edge * lower * (m + (1 - m) * .34 * np.exp(-np.maximum(r - .8, 0) ** 2 / .45))
    face_w = m * smooth((1.3 - r) / .35)                 # the face and head: smooth graphite more than hatching
    # lines
    S = stroke_map(g, 15); S /= np.percentile(S[m > .5], 99.3)
    dS = np.clip((S - .09) / .91, 0, 1) ** 1.08 * (m * .95 + (1 - m) * .3) * reach
    dS = np.clip(dS * 1.1, 0, .93)
    # tone: the photo's own values, lifted towards paper (a drawing is lighter than a print), deepest darks kept
    # the shading is taken from a smoothed copy (edge-preserving), its lightest skin lifted to the paper
    gt = cv2.ximgproc.guidedFilter(g, g, 6, 2e-3) if hasattr(cv2, "ximgproc") else cv2.bilateralFilter(g, 9, .08, 6)
    hi = float(np.percentile(gt[face_w > .5], 88)); gt = np.clip(gt / hi, 0, 1) * face_w + gt * (1 - face_w)
    tone = 1 - (1 - np.clip(gt, 0, 1)) ** 1.55 * .8
    tone = 1 - (1 - tone) * reach
    dark = 1 - tone
    # contour order: lines grow from the seeds
    hs, ws_ = h // 2, w // 2
    on = cv2.resize(dS, (ws_, hs), interpolation=cv2.INTER_AREA) > .10
    TS = geodesic_time(on, [(x * ws_, y * hs, t) for x, y, t in seeds], v=1.0 / 1.1 * ws_ * .9)
    TS = cv2.resize(TS, (w, h), interpolation=cv2.INTER_LINEAR)
    TS = np.clip(TS / max(1e-6, np.percentile(TS[dS > .1], 99)), 0, 1.15)
    # hatching, in up to three directions as the tone darkens; hatched from the face outwards
    def order(cx, cy): return min(1.0, .62 * math.sqrt(((cx - fx) / frx) ** 2 + ((cy - fy) / fry) ** 2) / 1.6 + .38 * rng.uniform())
    need = cv2.GaussianBlur(dark, (0, 0), 4)
    H1, T1 = hatch(h, w, need, math.radians(54), 6.5, 62, 1.6, rng, order, 0.0, .78, .06)
    H2, T2 = hatch(h, w, need, math.radians(-40), 7.0, 54, 1.5, rng, order, .18, .92, .26)
    H3, T3 = hatch(h, w, need, math.radians(98), 7.5, 44, 1.5, rng, order, .36, 1.0, .45)
    # Lu et al.'s exponent: each layer darkened (pressure) so that the hatching, with the blended tone under it,
    # gives the photo's value. log-transmission shares: blended tone .45, hatching .55
    lt = np.log(np.clip(tone, .04, 1)); lt_s = cv2.GaussianBlur(lt, (0, 0), 2.2)
    share = .42 + .42 * face_w
    blend = lt_s * share
    lh = lt_s * (1 - share); L1, L2, L3 = (np.log(np.clip(H, 1e-3, 1)) for H in (H1, H2, H3))
    m1, m2, m3 = (min(-1e-3, float(np.mean(L[need > .15]))) for L in (L1, L2, L3))
    # split the hatching's share across the layers: the first takes up to .35 of darkness, the next two the rest
    b1 = np.clip(lh, math.log(.62), 0); rest = lh - b1
    b2 = np.clip(rest, math.log(.70), 0); b3 = rest - b2
    A1, A2, A3 = L1 * (b1 / m1), L2 * (b2 / m2), L3 * (b3 / m3)
    # accents: the deepest darks (eyes, nostrils, the line of the lips) pressed in at the end
    acc = np.log(1 - .35 * smooth((.22 - g) / .18) * m * (r < 1.25))
    AS = np.log(1 - dS)
    # the blended tone spreads from the face outwards, softly
    nz = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 30); nz /= np.abs(nz).max() + 1e-6
    TT = np.clip(.75 * np.minimum(r / 1.9, 1) + .25 * (nz * .5 + .5), 0, 1)
    def rs(a, interp=cv2.INTER_AREA): return cv2.resize(a, (out_w, round(h * out_w / w)), interpolation=interp)
    return dict(AS=rs(AS), TS=rs(TS, cv2.INTER_LINEAR), A1=rs(A1), T1=rs(T1, cv2.INTER_LINEAR), A2=rs(A2),
                T2=rs(T2, cv2.INTER_LINEAR), A3=rs(A3), T3=rs(T3, cv2.INTER_LINEAR), AB=rs(blend), TB=rs(TT, cv2.INTER_LINEAR),
                AC=rs(acc))


@functools.lru_cache(None)
def paper(w, h, seed=3):
    rng = np.random.default_rng(seed)
    fine = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), .7)
    fib = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 2.5)
    lowf = cv2.GaussianBlur(rng.standard_normal((h // 8, w // 8)).astype(np.float32), (0, 0), 6)
    lowf = cv2.resize(lowf, (w, h)); lowf /= np.abs(lowf).max() + 1e-6
    tooth = np.clip(.5 + fine / (3 * fine.std()) + fib / (6 * fib.std()), 0, 1)
    col = PAPER[None, None, :] * (1 + .018 * lowf[..., None] + .012 * (tooth[..., None] - .5))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = 1 - .05 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    return np.clip(col * vig[..., None], 0, 255), tooth.astype(np.float32)


def phase(t, a, b): return np.float32((t - a) / (b - a))


def drawing(name, seeds, face, out_w, lt, tl):
    """The sheet at lt seconds into its drawing. tl: (contour start, end), (hatch start, end), (tone start, end),
    accents (start, end)."""
    L = layers(name, seeds, face, out_w); h, w = L["AS"].shape
    (c0, c1), (h0, h1), (b0, b1), (a0, a1) = tl
    def rev(T, t, soft): return np.clip((t - T) / soft, 0, 1)
    pc = (lt - c0) / (c1 - c0); ph = (lt - h0) / (h1 - h0); pb = (lt - b0) / (b1 - b0); pa = clamp01((lt - a0) / (a1 - a0))
    logD = L["AS"] * rev(L["TS"], pc, .035)
    logD += L["A1"] * rev(L["T1"], ph, .02) + L["A2"] * rev(L["T2"], ph, .02) + L["A3"] * rev(L["T3"], ph, .02)
    logD += L["AB"] * smooth(rev(L["TB"], pb * 1.25, .25)) + L["AC"] * pa
    pap, tooth = paper(w, h)
    dark = (1 - np.exp(logD)) * (.80 + .28 * tooth)
    dark = np.clip(dark, 0, 1)[..., None]
    return pap * (1 - dark) + GRAPHITE * dark


def clamp01(x): return max(0.0, min(1.0, x))


# ------------------------------------------------------------------ the sheet as a card for a collage
SKETCHES = {   # where the pencil starts each line (x, y in the photo, 0-1 of the contour phase) and the face (x, y, rx, ry)
    "u-kuvempu": dict(size=(1200, 1784), face=(560, 700, 330, 420), seeds=(
        (400, 545, 0), (680, 510, .03), (390, 470, .12), (650, 430, .15), (520, 690, .2), (550, 770, .28), (560, 815, .3),
        (330, 650, .36), (900, 700, .4), (560, 990, .45), (970, 690, .5), (600, 150, .5), (200, 330, .55), (930, 300, .6),
        (650, 1100, .62), (450, 1180, .7), (1100, 1150, .72), (100, 1450, .8))),
}
# when each part is drawn, in seconds (as written) after the card comes in: the border, the lines, the hatching,
# the blended tone, the last dark accents
TIMES = dict(border=(.15, .55), lines=(.35, 1.95), hatch=(1.25, 3.05), tone=(1.6, 3.4), accents=(3.0, 3.6))


def _spec(name):
    d = SKETCHES[name]; W0, H0 = d["size"]
    seeds = tuple((x / W0, y / H0, t) for x, y, t in d["seeds"])
    fx, fy, rx, ry = d["face"]; return seeds, (fx / W0, fy / H0, rx / W0, ry / H0)


@functools.lru_cache(None)
def _edges(w, h, seed=5):
    """The sheet's deckled edge (alpha) and a pencil border drawn round it (darkness, and its time 0-1 along the path)."""
    rng = np.random.default_rng(seed); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    def wob(n, s, a): v = cv2.GaussianBlur(rng.standard_normal(n).astype(np.float32)[None, :], (0, 0), s)[0]; return v / (np.abs(v).max() + 1e-6) * a
    d = np.minimum.reduce([xx + wob(h, 9, 1.4)[:, None] + wob(h, 1.5, .5)[:, None], w - 1 - xx + wob(h, 9, 1.4)[::-1, None],
                           yy + wob(w, 9, 1.4)[None, :] + wob(w, 1.5, .5)[None, :], h - 1 - yy + wob(w, 9, 1.4)[None, ::-1]])
    alpha = np.clip(d + .5, 0, 1); rim = np.exp(-np.maximum(d, 0) / 2.2) * .07
    # the border: one line inset 15 px, a finer one 4 px inside it; each side overshoots its corners a little
    B = np.zeros((h, w), np.float32); TB = np.full((h, w), 2.0, np.float32); ins = 15
    sides = [((ins - 6, ins), (w - ins + 6, ins)), ((w - ins, ins - 6), (w - ins, h - ins + 6)),
             ((w - ins + 6, h - ins), (ins - 6, h - ins)), ((ins, h - ins + 6), (ins, ins - 6))]
    for k, (p, q) in enumerate(sides):
        for off, a_, wd in ((0, .55, 1.05), (4, .28, .75)):
            p_ = np.array(p, np.float32); q_ = np.array(q, np.float32); dv = q_ - p_; L = np.linalg.norm(dv); dv /= L
            nv = np.array((-dv[1], dv[0])); c = np.array((w / 2, h / 2)); inward = nv if np.dot(c - p_, nv) > 0 else -nv
            p_ = p_ + inward * off; rx, ry = xx - p_[0], yy - p_[1]; u = (rx * dv[0] + ry * dv[1]) / L
            o = rx * inward[0] + ry * inward[1] - wob(1, 1, 0)[0]
            uc = np.clip(u, 0, 1); dist = np.hypot(o + .6 * np.sin(u * 7 + k), (u - uc) * L)
            cov = np.clip(wd - dist, 0, 1) * (.75 + .25 * np.sin(u * 23 + k * 2) ** 2) * a_
            B = 1 - (1 - B) * (1 - cov); TB = np.where(cov > .02, np.minimum(TB, (k + uc) / 4), TB)
    return alpha.astype(np.float32), rim.astype(np.float32), B, TB


def card(name, maxw, maxh, rot, lt):
    """The sketch on its sheet, lt seconds (as written) after it comes in, as an RGBA card with a soft shadow, the
    same size and style as a framed photo (compose.framed)."""
    seeds, face = _spec(name); W0, H0 = SKETCHES[name]["size"]
    s = min(maxw / W0, maxh / H0); w = round(W0 * s) + 20
    T = TIMES; tl = (T["lines"], T["hatch"], T["tone"], T["accents"])
    rgb = drawing(name, seeds, face, w, lt, tl); h = rgb.shape[0]
    alpha, rim, B, TB = _edges(w, h)
    b0, b1 = T["border"]; pb = (lt - b0) / (b1 - b0)
    dk = B * np.clip((pb - TB) / .04, 0, 1)
    rgb = rgb * (1 - rim[..., None]) * (1 - dk[..., None]) + GRAPHITE * dk[..., None]
    sheet = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")
    pad = 50; out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    out.alpha_composite(_shadow(w, h, pad)); out.alpha_composite(sheet, (pad, pad))
    if rot: out = out.rotate(rot, Image.BICUBIC, expand=True)
    return out


@functools.lru_cache(None)
def _shadow(w, h, pad):
    from PIL import ImageFilter
    sh = Image.new("L", (w + 2 * pad, h + 2 * pad), 0); ImageDraw.Draw(sh).rectangle((pad + 6, pad + 14, pad + w + 6, pad + h + 14), fill=150)
    out = Image.new("RGBA", sh.size, (0, 0, 0, 0)); out.putalpha(sh.filter(ImageFilter.GaussianBlur(18))); return out
