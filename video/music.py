"""Original modern soundtrack for the film, synthesised from scratch (royalty-free). Three tracks:
  DAWN    (0:00-1:18 and 1:38-2:08)  cinematic: piano, wide synth pads, a soft beat that builds, risers and impacts;
                                     over the 3D map (0:45-0:57) a wide pad and choir, with a taiko hit as each
                                     assembly segment lights up
  RESOLVE (1:18-1:38 and 5:08-5:33)  anthem: taiko-style drums, string ostinato, choir and brass pads
  RISE    (2:08-5:08)                upbeat electronic: four-on-the-floor kick, pumping chords, pluck arpeggio,
                                     bansuri hook; each development chapter is exactly 10 bars (106.67 bpm)
Writes music.wav (44.1 kHz stereo, 333 s). Times are film times and match compose.py."""
import os, math, functools, wave
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

V = os.path.dirname(os.path.abspath(__file__)) + "/"
SR = 44100; DUR = 333.0; N = int(SR * DUR)
rng = np.random.default_rng(11)
BUS = {k: np.zeros((N, 2)) for k in ("dry", "rev", "pump")}


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(d): return np.arange(int(d * SR)) / SR
def lp(x, fc, o=2): return sosfilt(butter(o, fc, fs=SR, output="sos"), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, "highpass", fs=SR, output="sos"), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "bandpass", fs=SR, output="sos"), x)


def add(t, sig, pan=0.0, gain=1.0, bus="dry", rev=0.0):
    i = int(t * SR)
    if i >= N or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    sig = sig[: N - i] * gain
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    BUS[bus][i:i + len(sig), 0] += sig * l; BUS[bus][i:i + len(sig), 1] += sig * r
    if rev: BUS["rev"][i:i + len(sig), 0] += sig * l * rev; BUS["rev"][i:i + len(sig), 1] += sig * r * rev


# ---------------------------------------------------------------- instruments
@functools.lru_cache(None)
def piano(m, d=2.6):
    f = hz(m); t = tt(d); s = np.zeros_like(t)
    for n in range(1, 11):
        fn = f * n * math.sqrt(1 + .0003 * n * n)
        if fn > 12000: break
        s += np.sin(2 * np.pi * fn * t + rng.uniform(0, 6.28)) / n ** 1.4 * np.exp(-t * (1.1 + .5 * n + f / 900))
    s += lp(rng.standard_normal(len(t)), 2500) * np.exp(-t * 90) * .05
    return s * np.minimum(1, t / .002)


@functools.lru_cache(None)
def saw_stack(chord, d, cutoff=2600, att=1.0, rel=1.4, voices=5, det=.011, vib=0.0):
    """Detuned 'supersaw' chord, band-limited and softened (pads, strings, brass)."""
    t = tt(d); s = np.zeros_like(t); vb = 1 + vib * np.sin(2 * np.pi * 5.3 * t)
    for m in chord:
        f0 = hz(m)
        for v in range(voices):
            f = f0 * (1 + det * (v - (voices - 1) / 2) / ((voices - 1) / 2 or 1)); ph0 = rng.uniform(0, 6.28)
            ph = 2 * np.pi * f * np.cumsum(vb) / SR
            for k in range(1, 40):
                if f * k > min(cutoff * 2.2, 15000): break
                s += np.sin(k * ph + ph0 * k) / k / (1 + (f * k / cutoff) ** 2)
    env = np.minimum(1, t / att) * np.minimum(1, (d - t) / rel)
    return s * np.clip(env, 0, 1) / (len(chord) * voices)


@functools.lru_cache(None)
def choir(chord, d):
    t = tt(d); s = np.zeros_like(t)
    def G(f, c, w): return math.exp(-((f - c) / w) ** 2)
    for m in chord:
        f0 = hz(m)
        for v in (-1, 0, 1):
            f = f0 * (1 + .004 * v); ph = 2 * np.pi * f * np.cumsum(1 + .004 * np.sin(2 * np.pi * (4.8 + v * .3) * t)) / SR
            for k in range(1, 30):
                fk = f * k
                if fk > 4500: break
                a = (G(fk, 750, 160) + .7 * G(fk, 1150, 180) + .25 * G(fk, 2800, 300) + .02) / k ** .5
                s += a * np.sin(k * ph)
    env = np.minimum(1, t / 1.4) * np.minimum(1, (d - t) / 1.6)
    return s * np.clip(env, 0, 1) / (len(chord) * 3)


@functools.lru_cache(None)
def pluck(m, d=.45):
    f = hz(m); t = tt(d); s = np.zeros_like(t)
    for k in range(1, 16):
        if f * k > 14000: break
        s += np.sin(2 * np.pi * f * k * t) / k * np.exp(-t * (7 + 3.2 * k))
    return s * np.minimum(1, t / .002)


@functools.lru_cache(None)
def stab(m, d=.32):  # short staccato string note for ostinatos
    f = hz(m); t = tt(d); s = np.zeros_like(t)
    for k in range(1, 18):
        if f * k > 9000: break
        s += np.sin(2 * np.pi * f * k * t + k) / k
    return lp(s, 3000) * np.minimum(1, t / .012) * np.exp(-t * 7)


@functools.lru_cache(None)
def sub(m, d):
    f = hz(m); t = tt(d); s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.6 * s) * np.minimum(1, t / .006) * np.clip((d - t) / .05, 0, 1)


@functools.lru_cache(None)
def drum(kind):
    if kind == "kick":
        t = tt(.5); f = 46 + 120 * np.exp(-t * 32)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6.5)
        s += hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 300) * .3
        return np.tanh(1.8 * s)
    if kind == "clap":
        t = tt(.35); n = bp(rng.standard_normal(len(t)), 900, 5000); e = np.zeros_like(t)
        for o in (0, .011, .022): e += (t >= o) * np.exp(-np.maximum(t - o, 0) * (90 if o < .02 else 18))
        return n * e * .9 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .25
    if kind == "hat":
        t = tt(.08); return hp(rng.standard_normal(len(t)), 7500) * np.exp(-t * 70) * .5
    if kind == "ohat":
        t = tt(.4); return hp(rng.standard_normal(len(t)), 7000) * np.exp(-t * 9) * .35
    if kind == "shaker":
        t = tt(.1); return bp(rng.standard_normal(len(t)), 4000, 11000) * np.sin(np.pi * np.clip(t / .1, 0, 1)) ** 2 * .35
    if kind == "snare":
        t = tt(.3); return bp(rng.standard_normal(len(t)), 1500, 8000) * np.exp(-t * 22) * .7 + np.sin(2 * np.pi * 210 * t) * np.exp(-t * 25) * .4
    if kind in ("taiko", "taiko_hi"):
        f0 = 62 if kind == "taiko" else 110; t = tt(1.4); f = f0 * (1 + .6 * np.exp(-t * 25))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4) + lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 14) * .5
        return np.tanh(1.5 * s)
    if kind == "crash":
        t = tt(2.6); s = hp(rng.standard_normal(len(t)), 4500) * np.exp(-t * 1.6) * .45
        for r in (3.1, 4.7, 6.9, 8.3): s += np.sin(2 * np.pi * 420 * r * t) * np.exp(-t * 3) * .03
        return s
    raise KeyError(kind)


@functools.lru_cache(None)
def impact(d=3.5):
    t = tt(d); f = 32 + 70 * np.exp(-t * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) * 1.2
    s += lp(rng.standard_normal(len(t)), 500) * np.exp(-t * 4) * .7
    return np.tanh(1.4 * s)


@functools.lru_cache(None)
def riser(d):
    t = tt(d); u = t / d
    lo, hi = lp(rng.standard_normal(len(t)), 900), hp(rng.standard_normal(len(t)), 3500)
    s = (lo * (1 - u) + hi * u * 1.2) * u ** 2.2
    s += np.sin(2 * np.pi * np.cumsum(250 + 1500 * u ** 2) / SR) * u ** 3 * .25
    return s


@functools.lru_cache(None)
def whoosh(d=1.2):
    t = tt(d); u = t / d; env = np.sin(np.pi * u) ** 2
    return bp(rng.standard_normal(len(t)), 600, 6000) * env * .6


def flute(notes, t0, beat, gain=.12, pan=-.15, oct_=0):
    """Bansuri-style lead: glides, delayed vibrato, breath. notes: [(midi or None, beats)]"""
    total = sum(b for _, b in notes) * beat; n = int((total + .8) * SR)
    f = np.zeros(n); a = np.zeros(n); vib = np.zeros(n); pos = 0; prev = None
    for m, b in notes:
        k = int(b * beat * SR)
        if m is None: prev = None; pos += k; continue
        fr = hz(m + 12 * oct_); seg = np.full(k, fr)
        if prev: g = np.linspace(prev, fr, min(k, int(.07 * SR))); seg[:len(g)] = g
        f[pos:pos + k] = seg; tl = np.arange(k) / SR
        a[pos:pos + k] = np.clip(np.minimum(1, tl / .05) * np.minimum(1, (k / SR - tl) / .1 + .2), 0, 1)
        vib[pos:pos + k] = np.clip((tl - .25) / .3, 0, 1); prev = fr; pos += k
    t = np.arange(n) / SR; f = np.where(f == 0, 440, f) * (1 + .007 * vib * np.sin(2 * np.pi * 5.4 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR; sm = np.convolve(a, np.ones(441) / 441, "same")
    tone = np.sin(ph) + .25 * np.sin(2 * ph) + .07 * np.sin(3 * ph) + bp(rng.standard_normal(n), 1800, 6000) * .12
    add(t0, tone * sm, pan, gain, rev=.5)


# ---------------------------------------------------------------- harmony (D major)
CH = {"Bm": (59, 62, 66), "G": (55, 59, 62), "D": (57, 62, 66), "A": (57, 61, 64), "Em": (55, 59, 64)}
ROOT = {"Bm": 35, "G": 31, "D": 38, "A": 33, "Em": 40}


def arp_notes(ch):
    c = CH[ch]; return [c[0], c[1], c[2], c[0] + 12, c[2], c[1], c[0] + 12, c[1] + 12]


HOOK = [[(74, 1), (73, .5), (74, .5), (78, 2)], [(76, 1), (74, .5), (73, .5), (71, 2)],
        [(69, 1), (74, 1), (78, 1), (81, 1)], [(79, 1.5), (78, .5), (76, 2)]]

# ================================================================ DAWN
B1 = 60 / 84; BAR1 = 4 * B1
def dawn(t0, t1, level, prog=("Bm", "G", "D", "A"), groove=0, hook=False, arp=True):
    t = t0; i = 0
    while t < t1 - .01:
        ch = prog[i % 4]; d = min(BAR1, t1 - t)
        add(t, saw_stack(CH[ch], round(BAR1 + 1.2, 3), 2200, .9, 1.2), (-.3, .3)[i % 2], .55 * level, rev=.6)
        add(t, sub(ROOT[ch] + 12, round(BAR1 * .95, 3)), 0, .32 * level * (groove > 0))
        if arp:
            for j, m in enumerate(arp_notes(ch)):
                if t + j * B1 / 2 < t1: add(t + j * B1 / 2, piano(m + 12), (-.25, .25)[j % 2], .16 * level, rev=.45)
        if hook and t + BAR1 <= t1 + .01:
            tm = t
            for m, b in HOOK[i % 4]:
                add(tm, piano(m), .1, .3 * level, rev=.5); add(tm, piano(m - 12), .1, .12 * level, rev=.5); tm += b * B1
        if groove:
            for b in range(4):
                tb = t + b * B1
                if tb >= t1: break
                if b in (0, 2) or groove > 1: add(tb, drum("kick"), 0, .55 * level)
                if b in ((2,) if groove == 1 else (1, 3)): add(tb, drum("clap"), .05, .32 * level, rev=.3)
                for h in range(2): add(tb + h * B1 / 2, drum("hat" if h else "shaker"), .3, .2 * level)
        t += BAR1; i += 1

# 0:00-0:18  3D opening: wide pads and sparse piano, riser into the reveal of Jog
add(0, saw_stack(CH["Bm"], 9.5, 1600, 3.0, 2.5), -.2, .5, rev=.8)
add(8.5, saw_stack(CH["G"], 10.0, 1900, 2.5, 2.0), .2, .5, rev=.8)
for k, m in enumerate([78, 81, 83, 86, 85, 81, 78, 76]):
    add(2.0 + k * 1.45, piano(m), (-.4, .4)[k % 2], .18, rev=.7)
add(9.0, riser(3.8), 0, .3, rev=.3); add(12.8, impact(), 0, .5, rev=.4); add(12.8, drum("crash"), .2, .3, rev=.4)
add(12.8, saw_stack(CH["D"], 6.0, 2400, .3, 2.0), 0, .55, rev=.7)
# 0:18-0:45  nature and the great names: piano arpeggios, soft pulse
add(16.8, whoosh(1.4), 0, .5)
dawn(18.0, 27.0, .8, groove=0)
add(27.2, whoosh(), -.3, .4); add(27.2, impact(2.5), 0, .25)
dawn(27.0, 45.5, .9, groove=1)
add(41.3, whoosh(), .3, .4)
add(43.0, riser(2.5), 0, .3); add(45.5, impact(), 0, .5, rev=.3); add(45.5, drum("crash"), 0, .3, rev=.3)
# 0:45.5-0:57.6  the constituency on the 3D map: a wide pad and choir, a rising pluck as the eight segments rise,
# a taiko hit and a rising piano note as each segment lights up (every 0.4 s, in time with the map), one big hit
# when all eight are lit, and a riser into the flash that brings in B Y Raghavendra
def mf(f): return 45.5 + (f - 1) / 30          # map frame -> film time (render/map starts at MAP_AT, 30 fps)
add(45.5, saw_stack(CH["Bm"], 5.4, 1500, 1.2, 2.0), -.15, .5, rev=.8)
add(45.5, choir(CH["Bm"], 5.2), 0, .3, rev=.9); add(45.5, sub(ROOT["Bm"] + 12, 5.0), 0, .25)
for i in range(8):        # the segments rise one by one
    add(mf(6 + 6 * i), pluck((71, 74, 78, 81, 83, 86, 88, 90)[i]), -.5 + i / 7, .14, rev=.5)
add(46.1, whoosh(1.0), 0, .25); add(47.5, whoosh(1.2), -.2, .3)       # the title writes on, then glides to the corner
for k in range(10):       # a quiet shaker pulse builds towards the sweep
    add(46.9 + k * B1 / 2, drum("shaker"), .3, .06 + .012 * k)
add(50.4, saw_stack(CH["G"], 3.6, 1900, .8, 1.5), .15, .5, rev=.8)
add(50.4, choir(CH["G"], 3.5), 0, .35, rev=.9); add(50.4, sub(ROOT["G"] + 12, 3.4), 0, .3)
for i in range(8):        # each segment lights up
    tf = mf(150 + 12 * i + 3)
    add(tf, drum("taiko" if i % 2 == 0 else "taiko_hi"), (-.3, .3)[i % 2], .35 + .04 * i, rev=.35)
    add(tf, piano((74, 76, 78, 81, 83, 86, 88, 90)[i]), 0, .16 + .015 * i, rev=.5)
add(53.8, impact(2.5), 0, .35, rev=.4)          # seven segments in Shivamogga district
add(53.8, saw_stack(CH["D"], 3.2, 2200, .3, 1.5), 0, .45, rev=.7)
add(53.8, choir(CH["D"], 3.0), 0, .35, rev=.9); add(53.8, sub(ROOT["D"] + 12, 2.8), 0, .3)
add(54.65, drum("taiko"), .2, .4, rev=.3)        # and Byndoor in Udupi district
add(54.65, saw_stack(CH["A"], 1.4, 2200, .2, 1.0), .1, .35, rev=.7)
add(55.47, impact(4.0), 0, .55, rev=.5); add(55.47, drum("crash"), 0, .3, rev=.4)   # all eight lit
add(55.47, saw_stack(CH["D"] + (74,), 2.6, 2600, .05, 1.6), 0, .55, rev=.8)
add(55.47, choir(CH["D"], 2.4), 0, .45, rev=.9)
add(55.6, riser(2.0), 0, .35)
add(57.6, impact(), 0, .5, rev=.4); add(57.6, drum("crash"), 0, .3, rev=.3)
# 0:57.6-1:18  B Y Raghavendra: beat and hook
dawn(57.6, 78.0, 1.0, groove=1, hook=True)
add(74.6, riser(3.4), 0, .35)

# ================================================================ RESOLVE
B2 = 60 / 90; BAR2 = 4 * B2
def resolve(t0, t1, level, full=False):
    prog = ("D", "A", "Bm", "G"); t = t0; i = 0
    while t < t1 - .01:
        ch = prog[(i // 2) % 4]
        if i % 2 == 0:
            add(t, saw_stack(tuple(m - 12 for m in CH[ch]) + CH[ch][:1], round(2 * BAR2 + 1.4, 3), 3200, .5, 1.2, 4, .008, .004), 0, .5 * level, rev=.5)
            add(t, choir(CH[ch], round(2 * BAR2 + 1.4, 3)), 0, .5 * level, rev=.8)
            add(t, sub(ROOT[ch] + 12, round(2 * BAR2 * .97, 3)), 0, .3 * level)
        for j in range(8):  # string ostinato
            tj = t + j * B2 / 2
            if tj < t1: add(tj, stab(CH[ch][0] - 12 + (7 if j % 4 == 3 else 0)), (-.35, .35)[j % 2], .17 * level, rev=.3)
        for j, kind in [(0, "taiko"), (3, "taiko_hi"), (4, "taiko"), (6, "taiko_hi"), (7, "taiko_hi")]:
            tj = t + j * B2 / 2
            if tj < t1: add(tj, drum(kind), (-.2, .2)[j % 2], (.55 if kind == "taiko" else .35) * level, rev=.35)
        if full:
            for b in range(4):
                add(t + b * B2, drum("kick"), 0, .45 * level)
                if b in (1, 3): add(t + b * B2, drum("snare"), .05, .4 * level, rev=.4)
        t += BAR2; i += 1

# 1:18-1:38  RSS: resolve and devotion
add(78.0, impact(), 0, .55, rev=.4); add(78.0, drum("crash"), 0, .3, rev=.3)
resolve(78.0, 98.0, .95)
flute([(62, 2), (66, 2), (69, 2), (71, 2), (74, 4), (71, 2), (69, 2), (66, 4)], 80.7, B2, gain=.12)
flute([(69, 2), (71, 2), (74, 2), (76, 2), (74, 4), (71, 2), (69, 2), (74, 6)], 89.6, B2, gain=.12)
add(95.5, riser(2.5), 0, .3)

# 1:38-2:08  the journey continues, building to "Raganna"
add(98.0, impact(), 0, .45, rev=.4)
dawn(98.0, 118.0, 1.0, groove=1, hook=True)
dawn(118.0, 123.8, 1.05, groove=2, hook=False)
add(120.8, riser(3.0), 0, .4)
# 2:03.8  ನಮ್ಮ ‘ರಾಗಣ್ಣ’: the hit lands on the flash; ನಮ್ಮ and each akshara of ‘ರಾಗಣ್ಣ’ land on one piano note
add(123.8, impact(4.0), 0, .65, rev=.5); add(123.8, drum("crash"), 0, .35, rev=.4)
add(123.8, saw_stack(CH["D"] + (74,), 4.8, 3000, .05, 2.5), 0, .7, rev=.8)
add(123.8, choir(CH["D"], 4.6), 0, .5, rev=.8)
for k, m in enumerate([74, 78, 81, 86]): add(124.0 + k * .45, piano(m), 0, .28, rev=.6)
add(125.4, drum("taiko"), 0, .3, rev=.4)
add(125.2, riser(2.8), 0, .4)

# ================================================================ RISE
BEAT = 0.5625; BAR = 4 * BEAT        # 106.67 bpm: one chapter = 22.5 s = 10 bars
FHOOK = [[(78, .5), (81, .5), (83, 1), (81, .5), (78, .5), (76, 1)], [(74, .5), (76, .5), (78, 1), (76, 2)],
         [(78, .5), (81, .5), (83, .5), (86, .5), (83, 1), (81, 1)], [(78, 1), (76, .5), (74, .5), (76, 2)]]
kicks = []
for c in range(8):
    T = 128.0 + 22.5 * c
    add(T, impact(), 0, .55, rev=.35); add(T, drum("crash"), (-.2, .2)[c % 2], .32, rev=.3)
    # bars 0-1: title card, breathing space with filtered chords
    add(T, saw_stack(CH["Bm"], round(2 * BAR + .5, 3), 1200, .2, .4), 0, .45, rev=.6)
    for j in range(16):
        add(T + j * BEAT / 2, pluck(arp_notes("Bm")[j % 8] + 12), (-.3, .3)[j % 2], .09 + .05 * j / 16, rev=.4)
    add(T + BAR, riser(BAR), 0, .28)
    # bars 2-9: the drop
    for b in range(8):
        tb = T + (2 + b) * BAR; ch = ("Bm", "G", "D", "A")[b // 2]
        if b % 2 == 0:
            add(tb, saw_stack(CH[ch], round(2 * BAR, 3), 3000, .02, .1, 5, .013), 0, .55, bus="pump", rev=.35)
        for q in range(8):   # bass: offbeat eighths, octave pop
            add(tb + q * BEAT / 2, sub(ROOT[ch] + 12 + (12 if q % 4 == 3 else 0), round(BEAT / 2 * .9, 3)), 0, .3 if q % 2 else .18, bus="pump")
        for q in range(4):
            tq = tb + q * BEAT; kicks.append(tq)
            add(tq, drum("kick"), 0, .8)
            if q in (1, 3): add(tq, drum("clap"), .05, .45, rev=.25)
            add(tq + BEAT / 2, drum("ohat"), .25, .3)
            for h in range(4): add(tq + h * BEAT / 4, drum("hat"), .35, (.22 if h % 2 else .14))
        if c >= 2 or b >= 4:
            for j in range(16):   # sixteenth-note pluck arpeggio
                add(tb + j * BEAT / 4, pluck(arp_notes(ch)[j % 8] + 12), (-.4, .4)[j % 2], .1, rev=.3)
        if (c % 2 == 1 or c >= 4) and b >= 4:
            if b % 2 == 0:
                hk = FHOOK[(b - 4) // 2 * 2 % 4] + FHOOK[((b - 4) // 2 * 2 + 1) % 4]
                flute(hk, tb, BEAT, gain=.13)
    # last bar: snare build into the next chapter
    for j in range(8): add(T + 9 * BAR + 2 * BEAT + j * BEAT / 4, drum("snare"), 0, .12 + .04 * j)
    add(T + 9 * BAR, riser(BAR), 0, .25)

pump = np.ones(N)
for k in kicks:
    i = int(k * SR); m = min(N, i + int(BEAT * SR)); u = np.arange(m - i) / SR
    pump[i:m] = np.minimum(pump[i:m], 1 - .65 * np.exp(-u / .09))
BUS["dry"] += BUS["pump"] * pump[:, None]; BUS["rev"] += BUS["pump"] * pump[:, None] * .3

# ================================================================ RESOLVE (closing)
# 5:08-5:33  closing: the montage, then the final card
add(308.0, impact(), 0, .6, rev=.4); add(308.0, drum("crash"), 0, .35, rev=.3)
resolve(308.0, 323.0, 1.0, full=True)
tm = 313.4
for m, b in sum(HOOK, []):
    if tm > 322.5: break
    add(tm, piano(m), .1, .3, rev=.5); tm += b * B2
add(320.4, riser(2.6), 0, .4)
add(323.0, impact(5.0), 0, .7, rev=.6); add(323.0, drum("crash"), 0, .4, rev=.5)
add(323.0, saw_stack(CH["D"] + (74, 78), 10.0, 2600, .05, 4.0), 0, .7, rev=.9)
add(323.0, choir(CH["D"], 9.8), 0, .55, rev=.9)
add(323.0, sub(38, 6.0), 0, .3)
FIN = [(74, 1), (78, 1), (81, 2), (79, 1), (78, 1), (74, 2), (86, 4)]
for k, (m, b) in enumerate(FIN):
    add(323.6 + sum(x[1] for x in FIN[:k]) * .55, piano(m), 0, .3, rev=.7)

# ---------------------------------------------------------------- reverb and master
ir_t = tt(2.8); irs = []
for _ in range(2):
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / .7); ir = lp(ir, 6000); ir[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))
    irs.append(ir / np.sqrt((ir ** 2).sum()) * .35)
wet = np.stack([fftconvolve(BUS["rev"][:, c], irs[c])[:N] for c in range(2)], 1)
mix = BUS["dry"] + wet
# gentle bus compression and limiting
env = np.convolve(np.abs(mix).mean(1), np.ones(2205) / 2205, "same")
g = 1 / (1 + np.maximum(env / (np.percentile(env, 90) + 1e-9) - 1, 0) * .5)
mix *= g[:, None]
t = np.arange(N) / SR
mix *= (np.clip(t / .3, 0, 1) * np.clip((DUR - t) / 2.0, 0, 1))[:, None]
mix = np.tanh(mix / np.abs(mix).max() * 1.6) / np.tanh(1.6) * .89
with wave.open(V + "music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("music.wav", DUR, "s")
