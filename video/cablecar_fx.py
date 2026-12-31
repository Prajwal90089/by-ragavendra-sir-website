"""The cable car page (Temples chapter, the proposed Kodachadri - Kollur ropeway) as a moving picture: our own Blender
render of a saffron gondola climbing over the forested Western Ghats (cablecar.py), with light VFX laid over it.

    frame(lt, dur) -> PIL RGB 1920x1080    lt, dur: film seconds on the page. Shows render frame lt*30 (neighbours
                                           blended) and holds the last frame once the move is over.

Reads only render/cablecar/, which is made in two steps:
    python3 cablecar.py               every 2nd frame of the 180-frame move, 960x540, into render/cablecar/raw/
                                      (two runs: --frames 1-177 and --frames 3-179, both --step 4)
    python3 cablecar_fx.py --build    fills the frames in between by optical flow (both ways, weighted against
                                      occlusion; the ropes are cross-faded, as flow drags thin lines with the land
                                      behind them) and writes render/cablecar/0001.png ... 0180.png and pan.json
frame() then upscales (Lanczos and a little unsharp mask) and adds an even, soft warm haze over the sky (no sun disc,
no rays, no bright spot: the film avoids rising-sun imagery), two thin layers of mist drifting low on the right, and
three distant birds in the sky on the right. The left of the frame, where devfilm puts its dark gradient and the page
text, is left as rendered.
"""
import os, sys, glob, json, math, shutil
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw

cv2.setNumThreads(1)
V = os.path.dirname(os.path.abspath(__file__)) + "/"
D = V + "render/cablecar/"
W, H = 1920, 1080
FPS = 30
N = 180


def sstep(a, b, x):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ build: fill the frames between the rendered ones
def _grid(h, w):
    return np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))


def _warp(img, flow, g):
    return cv2.remap(img, g[0] + flow[..., 0], g[1] + flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _ropes(img):
    """Mask of the long thin dark lines (the ropes) in a frame."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    _, th = cv2.threshold(bh, 14, 255, cv2.THRESH_BINARY)
    m = np.zeros_like(g)
    ls = cv2.HoughLinesP(th, 1, np.pi / 720, 60, minLineLength=110, maxLineGap=12)
    for x1, y1, x2, y2 in ([] if ls is None else ls[:, 0]):
        cv2.line(m, (int(x1), int(y1)), (int(x2), int(y2)), 255, 5)
    return m


def build():
    raw = sorted(glob.glob(D + "raw/[0-9][0-9][0-9][0-9].png"))
    keys = [int(os.path.basename(p)[:4]) for p in raw]
    assert keys, D + "raw/ is empty: run cablecar.py first"
    img = {k: cv2.imread(p, cv2.IMREAD_COLOR) for k, p in zip(keys, raw)}
    h, w = img[keys[0]].shape[:2]; g = _grid(h, w)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    gray = {k: cv2.cvtColor(v, cv2.COLOR_BGR2GRAY) for k, v in img.items()}
    rope = {k: _ropes(v) for k, v in img.items()}
    pan = {keys[0]: [0.0, 0.0]}
    vy, vx = slice(int(h * .58), h), slice(int(w * .62), w)          # the misty valley on the right
    for a, b in zip(keys, keys[1:]):
        A, B = img[a].astype(np.float32), img[b].astype(np.float32)
        F01 = dis.calc(gray[a], gray[b], None); F10 = dis.calc(gray[b], gray[a], None)
        e0 = np.linalg.norm(F01 + _warp(F10, F01, g), axis=2)          # flow there and back does not return:
        e1 = np.linalg.norm(F10 + _warp(F01, F10, g), axis=2)          # occluded in the other frame
        rm = cv2.dilate(np.maximum(rope[a], rope[b]), np.ones((3, 3), np.uint8)).astype(np.float32) / 255
        rm = np.clip(cv2.GaussianBlur(rm, (0, 0), 1.2) * 1.6, 0, 1)[..., None]
        mx, my = float(np.median(F01[vy, vx, 0])), float(np.median(F01[vy, vx, 1]))
        for f in range(a, b):
            t = (f - a) / (b - a)
            pan[f] = [pan[a][0] + 2 * mx * t, pan[a][1] + 2 * my * t]   # full-frame pixels
            if f == a:
                out = A
            else:
                Ft0 = -(1 - t) * t * F01 + t * t * F10
                Ft1 = (1 - t) ** 2 * F01 - t * (1 - t) * F10
                w0 = (1 - t) * (np.exp(-(_warp(e0, Ft0, g) / 1.2) ** 2) + 1e-3)
                w1 = t * (np.exp(-(_warp(e1, Ft1, g) / 1.2) ** 2) + 1e-3)
                fl = (_warp(A, Ft0, g) * w0[..., None] + _warp(B, Ft1, g) * w1[..., None]) / (w0 + w1)[..., None]
                out = fl * (1 - rm) + (A * (1 - t) + B * t) * rm
            cv2.imwrite(f"{D}{f:04d}.png", np.clip(out + .5, 0, 255).astype(np.uint8))
        pan[b] = [pan[a][0] + 2 * mx, pan[a][1] + 2 * my]
    last = keys[-1]
    cv2.imwrite(f"{D}{last:04d}.png", img[last])
    for f in range(last + 1, N + 1):                                    # hold the end of the move
        shutil.copyfile(f"{D}{last:04d}.png", f"{D}{f:04d}.png"); pan[f] = pan[last]
    json.dump({str(k): v for k, v in sorted(pan.items())}, open(D + "pan.json", "w"))
    if os.path.exists(D + "raw/meta.json"): shutil.copyfile(D + "raw/meta.json", D + "meta.json")
    gaps = sorted(set(b - a for a, b in zip(keys, keys[1:])))
    print(f"built {N} frames from {len(keys)} renders ({keys[0]}..{last}, gaps {gaps})")


# ------------------------------------------------------------------ the picture
@lru_cache(maxsize=1)
def _count():
    n = 0
    while n < N and os.path.exists(f"{D}{n + 1:04d}.png"): n += 1
    if not n: raise FileNotFoundError(D + "0001.png: run cablecar.py, then cablecar_fx.py --build")
    return n


@lru_cache(maxsize=1)
def _pan():
    try: p = json.load(open(D + "pan.json"))
    except (OSError, ValueError): p = {}
    return np.float32([p.get(str(i), [0, 0]) for i in range(1, N + 1)])


@lru_cache(maxsize=6)
def _src(i):
    return cv2.cvtColor(cv2.imread(f"{D}{i:04d}.png", cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB).astype(np.float32)


def _picture(f):
    n = _count(); f = min(max(f, 1.0), float(n)); i = int(f); a = f - i
    img = _src(i) if a < 1e-3 or i >= n else _src(i) * (1 - a) + _src(i + 1) * a
    up = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
    up += .6 * (up - cv2.GaussianBlur(up, (0, 0), 1.6))                # unsharp mask after the 2x upscale
    return np.clip(up * (1 / 255), 0, 1)


def _pan_at(f):
    p = _pan(); f = min(max(f, 1.0), float(N)); i = int(f); a = f - i
    return p[i - 1] * (1 - a) + p[min(i, N - 1)] * a


@lru_cache(maxsize=1)
def _warmth():
    """An even, soft warm haze over the sky: strongest at the top of the frame and even from side to side, so there
    is no bright spot, no sun and no rays anywhere (the sun is well behind the camera). Kept off the text on the left."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = .075 * (1 - sstep(0, 470, y)) * sstep(300, 760, x)
    return g[..., None] * np.float32([1.0, .86, .7])


MY0 = 560                                                                # the mist lives below this row


@lru_cache(maxsize=1)
def _mist():
    """Two periodic noise sheets (quarter size, wider than tall), and where on the frame mist may show."""
    rs = np.random.RandomState(20261231)
    hh, ww = (H - MY0) // 4, W // 2                                      # a sheet repeats every 2 frame widths
    ky = np.fft.fftfreq(hh)[:, None]; kx = np.fft.fftfreq(ww)[None, :]
    out = []
    for sc, an in ((26.0, 2.6), (15.0, 2.0)):
        k = np.hypot(kx, ky * an)
        F = np.fft.fft2(rs.standard_normal((hh, ww))) * np.exp(-(k * sc) ** 2) / np.maximum(k, 1.0 / ww) ** .9
        m = np.real(np.fft.ifft2(F)); m = (m - m.mean()) / m.std()
        out.append(sstep(-.35, 1.7, m).astype(np.float32))
    yy, xx = np.mgrid[MY0:H, 0:W].astype(np.float32)
    where = sstep(MY0 + 40, 930, yy) * (1 - .35 * sstep(990, H, yy)) * sstep(640, 1180, xx)
    return out, where


def _mist_layer(tex, dx, dy):
    """The sheet, shifted by (dx, dy) full-frame pixels (smooth, sub-pixel), at full size over rows MY0..H."""
    M = np.float32([[.25, 0, -dx / 4], [0, .25, -dy / 4]])
    return cv2.warpAffine(tex, M, (W, H - MY0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP)


BIRDS = (  # x0, y0 (px), vx, vy (px/s), wingspan (px), wingbeats per second, phase
    (1236, 128, 31, -2.4, 19, 2.5, 0.0),
    (1302, 156, 27, -1.6, 15, 2.8, 1.9),
    (1188, 171, 36, -3.0, 13, 3.1, 4.1),
)


def _bird(span, up):
    """A distant bird's alpha: two bent wings, `up` from -1 (down stroke) to 1 (wings raised). Drawn 4x, then reduced."""
    S = 4; w = int(span * 1.2) + 6; h = int(span * .8) + 6
    im = Image.new("L", (w * S, h * S), 0); dr = ImageDraw.Draw(im)
    cx, cy, hs = w * S / 2, h * S / 2 + span * S * .05, span * S / 2
    a1 = math.radians(8 + 30 * up); a2 = math.radians(-12 + 22 * up)
    pts = []
    for s in (-1, 1):
        ex, ey = cx + s * hs * .48 * math.cos(a1), cy - hs * .48 * math.sin(a1)
        tx, ty = ex + s * hs * .52 * math.cos(a2), ey - hs * .52 * math.sin(a2)
        pts.append([(tx, ty), (ex, ey), (cx, cy)])
    dr.line(pts[0] + pts[1][::-1], fill=255, width=int(1.5 * S), joint="curve")
    dr.ellipse((cx - 1.2 * S, cy - 1.0 * S, cx + 1.2 * S, cy + 1.4 * S), fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def _birds(img, lt, pan):
    for x0, y0, vx, vy, span, fq, ph in BIRDS:
        glide = float(sstep(.2, .8, .5 + .5 * math.sin(lt * 1.3 + ph)))  # flap, then glide a little
        up = math.sin(2 * math.pi * fq * lt + ph) * (1 - .75 * glide) + .25 * glide
        al = _bird(span, up)
        x = x0 + vx * lt + .6 * pan[0] + 2.0 * math.sin(lt * .9 + ph)
        y = y0 + vy * lt + .6 * pan[1] + 1.5 * math.sin(lt * 1.7 + ph * 2) - 1.2 * up
        h, w = al.shape; X, Y = int(round(x - w / 2)), int(round(y - h / 2))
        if X < 0 or Y < 0 or X + w > W or Y + h > H: continue
        reg = img[Y:Y + h, X:X + w]
        a = (al * .78)[..., None]
        reg[:] = reg * (1 - a) + np.float32([.24, .27, .31]) * a


def frame(lt, dur=5.8):
    f = 1 + max(lt, 0.0) * FPS
    img = _picture(f)
    pan = _pan_at(f)
    img = 1 - (1 - img) * (1 - _warmth())
    (t0, t1), where = _mist()
    m = (.15 * _mist_layer(t0, pan[0] * .9 - 9 * lt, pan[1] * .9) +
         .12 * _mist_layer(t1, pan[0] * 1.1 - 21 * lt, pan[1] * 1.1)) * where
    reg = img[MY0:]
    reg[:] = reg * (1 - m[..., None]) + np.float32([.87, .9, .93]) * m[..., None]
    _birds(img, lt, pan)
    return Image.fromarray((img * 255 + .5).astype(np.uint8), "RGB")


if __name__ == "__main__":
    if "--build" in sys.argv:
        build()
    else:  # a quick look: python3 cablecar_fx.py out.png lt
        frame(float(sys.argv[2]) if len(sys.argv) > 2 else 2.9).save(sys.argv[1] if len(sys.argv) > 1 else "/dev/null")
