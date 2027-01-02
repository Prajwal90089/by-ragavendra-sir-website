"""Original soundtrack for the film, synthesised from scratch (royalty-free): fast, modern and driving, in three
moods. Every section follows the tempo map in beats.py, so the cuts, titles and hits in compose.py land on its beats.
  PULSE  (0:00-1:18, 1:38-2:08)  hybrid cinematic, about 130 bpm: a ticking pulse and braams that drop on Jog Falls,
                                 spiccato strings, punchy drums, tabla and dhol, piano and bansuri hooks; over the
                                 3D map a 150 bpm pulse with a taiko hit as each assembly segment lights up
  MARCH  (1:18-1:38, 5:08-5:33)  120 bpm: snare cadence, bass drum, brass, choir and bansuri
  DRIVE  (2:08-5:08)             128 bpm dance-pop: four-on-the-floor, claps, pumping bass and chords, plucks, dhol
                                 and a bansuri or synth hook; each chapter is 12 bars: two bars of build under the
                                 title card, then the drop, with a crash on every photo cut
Everything is written in timeline time (beats.py) and played SLOW times slower: add() places each sound at
SLOW x its time, and the notes whose length follows the tempo (pads, chords, bass, brass, leads, choir, braams,
risers, swells, whooshes, the bansuri) are SLOW times longer; drums, piano and bells keep their own sound.
Writes music.wav (44.1 kHz stereo, ENDF x SLOW = 524.27 s: the 3D map plays faster, see beats.warp)."""
import os, math, functools, wave
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
import beats as BT
import facts                               # which cuts start a page (facts.page_cuts)

V = os.path.dirname(os.path.abspath(__file__)) + "/"
SLOW = BT.SLOW
SR = 44100; DUR = BT.ENDF * SLOW; N = int(SR * DUR)
rng = np.random.default_rng(11)
BUS = {k: np.zeros((N, 2)) for k in ("dry", "rev", "pump", "post")}   # post: not dipped under the poem
KICKS = []                     # the four-on-the-floor kicks that duck the "pump" bus


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def tt(d): return np.arange(int(d * SR)) / SR
def lp(x, fc, o=2): return sosfilt(butter(o, fc, fs=SR, output="sos"), x)
def hp(x, fc, o=2): return sosfilt(butter(o, fc, "highpass", fs=SR, output="sos"), x)
def bp(x, a, b): return sosfilt(butter(2, [a, b], "bandpass", fs=SR, output="sos"), x)


def add(t, sig, pan=0.0, gain=1.0, bus="dry", rev=0.0):
    i = int(round(BT.warp(t) * SLOW * SR))        # timeline time as written -> film time (the 3D map plays faster)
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
    """Detuned 'supersaw' chord, band-limited and softened (pads, strings, chords)."""
    d *= SLOW; t = tt(d); s = np.zeros_like(t); vb = 1 + vib * np.sin(2 * np.pi * 5.3 * t)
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
    d *= SLOW; t = tt(d); s = np.zeros_like(t)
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
    env = np.minimum(1, t / min(1.0, d / 4)) * np.minimum(1, (d - t) / min(1.4, d / 3))
    return s * np.clip(env, 0, 1) / (len(chord) * 3)


@functools.lru_cache(None)
def pluck(m, d=.45):
    f = hz(m); t = tt(d); s = np.zeros_like(t)
    for k in range(1, 16):
        if f * k > 14000: break
        s += np.sin(2 * np.pi * f * k * t) / k * np.exp(-t * (7 + 3.2 * k))
    return s * np.minimum(1, t / .002)


@functools.lru_cache(None)
def lead(m, d=.6):
    """Bright synth lead for the hooks: detuned saws through a filter that opens on each note."""
    d *= SLOW; f = hz(m); t = tt(d); s = np.zeros_like(t); cut = 1000 + 3800 * np.exp(-t * 8)
    for v in (-1, 0, 1):
        ph = 2 * np.pi * f * (1 + .006 * v) * t + rng.uniform(0, 6.28)
        for k in range(1, 26):
            if f * k > 12000: break
            s += np.sin(k * ph) / k / (1 + (f * k / cut) ** 2)
    return s / 3 * np.minimum(1, t / .004) * np.exp(-t * 2.2) * np.clip((d - t) / .05, 0, 1)


@functools.lru_cache(None)
def spic(m):
    """A short bowed string note, for the driving sixteenth-note ostinatos."""
    f = hz(m); t = tt(.22); s = np.zeros_like(t)
    for k in range(1, 20):
        if f * k > 8000: break
        s += np.sin(2 * np.pi * f * k * t + k * .7) / k
    s += bp(rng.standard_normal(len(t)), 2000, 6000) * .06
    return lp(s, 3500) * np.minimum(1, t / .008) * np.exp(-t * 15)


@functools.lru_cache(None)
def brass(chord, d=.5):
    """Brass section: bright on the attack, then mellower."""
    d *= SLOW; t = tt(d); s = np.zeros_like(t); cut = 650 + 2700 * np.exp(-t * 6)
    for m in chord:
        for v in (-1, 1):
            f = hz(m) * (1 + .004 * v); ph = 2 * np.pi * f * t + rng.uniform(0, 6.28)
            for k in range(1, 30):
                if f * k > 9000: break
                s += np.sin(k * ph) / k / (1 + (f * k / cut) ** 2)
    env = np.minimum(1, t / .025) * np.clip((d - t) / .08, 0, 1) * (.75 + .25 * np.exp(-t * 10))
    return np.tanh(2.0 * s * env / (len(chord) * 2))


@functools.lru_cache(None)
def braam(chord, d=3.0):
    """Low cinematic 'braam': a distorted brass-and-synth swell that opens at once and dies away."""
    d *= SLOW; t = tt(d); s = np.zeros_like(t); cut = 180 + 2000 * (1 - np.exp(-t * 6)) * np.exp(-t * .9)
    for m in chord:
        for v in (-1, 0, 1):
            f = hz(m) * (1 + .005 * v); ph = 2 * np.pi * f * t + rng.uniform(0, 6.28)
            for k in range(1, 48):
                if f * k > 7000: break
                s += np.sin(k * ph) / k / (1 + (f * k / cut) ** 2)
    env = np.minimum(1, t / .025) * np.exp(-t * .7) * np.clip((d - t) / .4, 0, 1)
    return np.tanh(6.0 * s * env / (len(chord) * 3)) * .8


@functools.lru_cache(None)
def bell(m, d=2.5):
    f = hz(m); t = tt(d); s = np.zeros_like(t)
    for r, a, dk in ((1, 1, 1.6), (2.0, .5, 2.4), (3.0, .3, 3.5), (4.16, .22, 5), (5.43, .16, 7), (6.8, .1, 9)):
        s += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dk)
    return s * np.minimum(1, t / .002) * .5


@functools.lru_cache(None)
def sub(m, d):
    d *= SLOW; f = hz(m); t = tt(d); s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.6 * s) * np.minimum(1, t / .006) * np.clip((d - t) / .05, 0, 1)


@functools.lru_cache(None)
def drum(kind):
    if kind == "kick":      # a tight, punchy dance kick
        t = tt(.45); f = 48 + 180 * np.exp(-t * 40)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
        s += hp(rng.standard_normal(len(t)), 2500) * np.exp(-t * 400) * .4
        return np.tanh(2.4 * s) * .9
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
        t = tt(.3); f = 180 * (1 + .35 * np.exp(-t * 40))
        return (bp(rng.standard_normal(len(t)), 1500, 8000) * np.exp(-t * 20) * .7
                + np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22) * .45)
    if kind in ("taiko", "taiko_hi"):
        f0 = 62 if kind == "taiko" else 110; t = tt(1.4); f = f0 * (1 + .6 * np.exp(-t * 25))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4) + lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 14) * .5
        return np.tanh(1.5 * s)
    if kind == "crash":
        t = tt(2.6); s = hp(rng.standard_normal(len(t)), 4500) * np.exp(-t * 1.6) * .45
        for r in (3.1, 4.7, 6.9, 8.3): s += np.sin(2 * np.pi * 420 * r * t) * np.exp(-t * 3) * .03
        return s
    if kind == "tick":      # a clock-like tick for the opening pulse
        t = tt(.04); return (np.sin(2 * np.pi * 3100 * t) * .6 + hp(rng.standard_normal(len(t)), 5000) * .5) * np.exp(-t * 160)
    raise KeyError(kind)


@functools.lru_cache(None)
def tom(f0):
    t = tt(.7); f = f0 * (1 + .45 * np.exp(-t * 28))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6)
    s += bp(rng.standard_normal(len(t)), 150, 3000) * np.exp(-t * 35) * .35
    return np.tanh(1.6 * s)


@functools.lru_cache(None)
def dhol(side):
    if side == "dagga":     # the bass head, struck with the heavy stick: a deep thump that bends down
        t = tt(.6); f = 68 * (1 + .8 * np.exp(-t * 20))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) + lp(rng.standard_normal(len(t)), 700) * np.exp(-t * 35) * .45
        return np.tanh(2.0 * s)
    t = tt(.16)             # the treble head: a sharp slap with the cane
    s = bp(rng.standard_normal(len(t)), 1800, 7000) * np.exp(-t * 55) * .9
    return s + (np.sin(2 * np.pi * 480 * t) + .5 * np.sin(2 * np.pi * 1130 * t)) * np.exp(-t * 38) * .45


@functools.lru_cache(None)
def tabla(stroke):
    if stroke in ("te", "ka"):   # dry, damped strokes with no ring: "te" on the dayan, "ka" a flat slap on the bayan
        r2 = np.random.default_rng(23 if stroke == "te" else 29)          # their own noise, so rng keeps its sequence
        if stroke == "te":
            t = tt(.07); return bp(r2.standard_normal(len(t)), 700, 3200) * np.exp(-t * 85) * .55
        t = tt(.09); return (lp(r2.standard_normal(len(t)), 700) * .8 + np.sin(2 * np.pi * 150 * t) * .35) * np.exp(-t * 55) * .7
    if stroke == "ge":      # the bayan: a low stroke whose pitch rises
        t = tt(.5); f = 95 * (1 + .25 * (1 - np.exp(-t * 12)))
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) + lp(rng.standard_normal(len(t)), 500) * np.exp(-t * 60) * .3
        return np.tanh(1.5 * s)
    f0, d, k_ = (560, .35, 1) if stroke == "na" else (620, .12, 3)     # the dayan: ringing "na", short "tin"
    t = tt(d); s = np.zeros_like(t)
    for k, a in ((1, 1), (2, .5), (3, .32), (4, .18)):
        s += a * np.sin(2 * np.pi * f0 * k * t) * np.exp(-t * (9 + 6 * k) * k_)
    return (s + hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 200) * .3) * .6


@functools.lru_cache(None)
def impact(d=3.5):
    t = tt(d); f = 32 + 70 * np.exp(-t * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) * 1.2
    s += lp(rng.standard_normal(len(t)), 500) * np.exp(-t * 4) * .7
    return np.tanh(1.4 * s)


@functools.lru_cache(None)
def riser(d):
    d *= SLOW; t = tt(d); u = t / d
    lo, hi = lp(rng.standard_normal(len(t)), 900), hp(rng.standard_normal(len(t)), 3500)
    s = (lo * (1 - u) + hi * u * 1.2) * u ** 2.2
    s += np.sin(2 * np.pi * np.cumsum(250 + 1500 * u ** 2) / SR) * u ** 3 * .25
    return s


@functools.lru_cache(None)
def whoosh(d=1.2):
    d *= SLOW; t = tt(d); u = t / d; env = np.sin(np.pi * u) ** 2
    return bp(rng.standard_normal(len(t)), 600, 6000) * env * .6


@functools.lru_cache(None)
def swell(d=1.5):
    """A reversed cymbal that swells into a hit."""
    c = drum("crash")[: int(d * SLOW * SR)][::-1].copy()
    return c * np.linspace(0, 1, len(c)) ** 1.5


def flute(notes, t0, beat, gain=.12, pan=-.15, oct_=0):
    """Bansuri-style lead: glides, delayed vibrato, breath. notes: [(midi or None, beats)]"""
    beat *= SLOW; total = sum(b for _, b in notes) * beat; n = int((total + .8) * SR)
    f = np.zeros(n); a = np.zeros(n); vib = np.zeros(n); pos = 0; prev = None
    for m, b in notes:
        k = int(b * beat * SR)
        if m is None: prev = None; pos += k; continue
        fr = hz(m + 12 * oct_); seg = np.full(k, fr)
        if prev: g = np.linspace(prev, fr, min(k, int(.06 * SR))); seg[:len(g)] = g
        f[pos:pos + k] = seg; tl = np.arange(k) / SR
        a[pos:pos + k] = np.clip(np.minimum(1, tl / .04) * np.minimum(1, (k / SR - tl) / .08 + .25), 0, 1)
        vib[pos:pos + k] = np.clip((tl - .2) / .3, 0, 1); prev = fr; pos += k
    t = np.arange(n) / SR; f = np.where(f == 0, 440, f) * (1 + .007 * vib * np.sin(2 * np.pi * 5.4 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR; sm = np.convolve(a, np.ones(441) / 441, "same")
    tone = np.sin(ph) + .25 * np.sin(2 * ph) + .07 * np.sin(3 * ph) + bp(rng.standard_normal(n), 1800, 6000) * .12
    add(t0, tone * sm, pan, gain * 1.5, rev=.5)


# ---------------------------------------------------------------- harmony (D major / B minor) and themes
CH = {"Bm": (59, 62, 66), "G": (55, 59, 62), "D": (57, 62, 66), "A": (57, 61, 64), "Em": (55, 59, 64),
      "F#m": (57, 61, 66), "F#": (58, 61, 66)}
ROOT = {"Bm": 35, "G": 31, "D": 38, "A": 33, "Em": 40, "F#m": 30, "F#": 30}
P1 = ("Bm", "G", "D", "A"); P2 = ("G", "A", "F#m", "Bm"); P3 = ("D", "A", "Bm", "G")


def arp_notes(ch):
    c = CH[ch]; return [c[0], c[1], c[2], c[0] + 12, c[2], c[1], c[0] + 12, c[1] + 12]


# hooks: (midi or None, beats); they use the notes D E F# A B, which sit on every chord above
HERO = [(74, 1.5), (76, .5), (78, 1), (81, 1), (83, 1.5), (81, .5), (78, 2),
        (81, 1.5), (78, .5), (76, 1), (74, 1), (76, 3), (None, 1)]
DRIVE = [(83, .75), (81, .75), (78, .5), (81, 1), (83, .5), (86, .5), (83, .75), (81, .75), (78, .5), (76, 1), (74, 1),
         (83, .75), (81, .75), (78, .5), (81, 1), (83, .5), (86, .5), (88, .75), (86, .75), (83, .5), (81, 2)]
NATURE = [(78, 2), (81, 1), (83, 1), (86, 3), (83, 1), (81, 2), (78, 1), (76, 1), (78, 4)]
MARCH1 = [(74, 1), (78, 1), (81, 1.5), (78, .5), (83, 2), (81, 1), (78, 1), (76, 1), (78, 1), (81, 1), (83, 1), (81, 3), (None, 1)]
MARCH2 = [(86, 1), (83, 1), (81, 1.5), (78, .5), (79, 2), (78, 1), (76, 1), (74, 1), (76, 1), (78, 1), (81, 1), (74, 3), (None, 1)]


def play(notes, t0, sp, inst="piano", g=.3, oct_=0, pan=.1, rev=.45):
    t = t0
    for m, b in notes:
        if m is not None:
            m += oct_
            if inst == "piano": add(t, piano(m), pan, g, rev=rev); add(t, piano(m - 12), pan, g * .35, rev=rev)
            elif inst == "lead": add(t, lead(m, round(min(1.3, b * sp * 1.05), 3)), pan, g * 2.8, rev=rev)
            elif inst == "bell": add(t, bell(m), pan, g, rev=rev)
            elif inst == "brass": add(t, brass((m,), round(max(.2, b * sp * .95), 3)), pan, g, rev=rev)
        t += b * sp


# ---------------------------------------------------------------- patterns
HAT_V = (.24, .1, .16, .1, .22, .1, .16, .12, .24, .1, .16, .1, .22, .1, .18, .14)
OST = (0, 0, 12, 0, 7, 0, 12, 7, 0, 0, 12, 0, 7, 12, 7, 0)       # spiccato ostinato, sixteenths
OST_ACC = {0, 3, 6, 8, 11, 14}                                    # accents in 3-3-2
TABLA = {0: "ge", 2: "na", 3: "tin", 6: "na", 7: "ge", 8: "tin", 10: "na", 11: "tin", 13: "ge", 14: "na", 15: "tin"}
DAGGA = (0, 3, 6, 10, 12); TILLI = (2, 4, 7, 8, 11, 14, 15)       # a bhangra-style dhol bar, sixteenths


def kick(t, g=.8, pump=True):
    add(t, drum("kick"), 0, g)
    if pump: KICKS.append(t)


def four(t, sp, g=.8, clap=.6, n=4, pump=True):
    """Four-on-the-floor with claps on 2 and 4."""
    for q in range(n):
        kick(t + q * sp, g, pump)
        if q % 2: add(t + q * sp, drum("clap"), .05, clap, rev=.25); add(t + q * sp, drum("snare"), -.05, clap * .3, rev=.2)


def hats(t, sp, g=1.0, open_=True, n=16):
    for h in range(n): add(t + h * sp / 4, drum("hat"), .3, HAT_V[h % 16] * g * 1.25)
    if open_:
        for q in range(n // 4): add(t + (q + .5) * sp, drum("ohat"), -.2, .25 * g)


def bass_off(t, ch, sp, g=1.0, n=4):
    """Offbeat bass eighths with the sub an octave below (on the pumped bus)."""
    r = ROOT[ch]
    for q in range(n):
        add(t + (q + .5) * sp, sub(r + 12, round(sp / 2 * .92, 4)), 0, .3 * g, bus="pump")
        add(t + (q + .5) * sp, sub(r, round(sp / 2 * .92, 4)), 0, .14 * g, bus="pump")


def chord_bar(t, ch, sp, g=.5, bars=1.0, cut=3000, bus="pump", rev=.35):
    add(t, saw_stack(CH[ch], round(4 * sp * bars + .12, 3), cut, .015, .12, 5, .013), 0, g * 1.15, bus=bus, rev=rev)


def arp16(t, ch, sp, g=.08, oct_=12, n=16):
    nt = arp_notes(ch)
    for j in range(n): add(t + j * sp / 4, pluck(nt[j % 8] + oct_), (-.4, .4)[j % 2], g * 1.5 * (1 if j % 4 == 0 else .75), rev=.3)


def ostinato(t, ch, sp, g=.14, n=16):
    r = ROOT[ch] + 12
    for j in range(n): add(t + j * sp / 4, spic(r + OST[j % 16]), (-.3, .3)[j % 2], g * 1.25 * (1 if j % 16 in OST_ACC else .55), rev=.2)


def tabla_bar(t, sp, g=1.0):
    for j, k in TABLA.items():
        add(t + j * sp / 4, tabla(k), -.1 if k == "ge" else .25, {"ge": .34, "na": .3, "tin": .18}[k] * g * .63, rev=.15)


def dhol_bar(t, sp, g=1.0):
    for j in DAGGA: add(t + j * sp / 4, dhol("dagga"), -.15, .2 * g)
    for j in TILLI: add(t + j * sp / 4, dhol("tilli"), .2, (.15 if j % 4 else .2) * g)


def roll(t1, beats, sp, g0=.05, g1=.42, kind="snare"):
    """A snare build that ends just before t1: eighths, then sixteenths, then thirty-seconds, louder and louder."""
    n = int(round(beats * 8)); t0 = t1 - beats * sp
    for k in range(n):
        u = k / n; step = 4 if u < .45 else 2 if u < .8 else 1
        if k % step == 0: add(t0 + k * sp / 8, drum(kind), (k % 2 - .5) * .15, g0 + (g1 - g0) * u ** 1.7, rev=.22)


def toms(t1, sp, n=8, g=.45):
    """A sixteenth-note tom fill from high to low, ending just before t1."""
    for j in range(n):
        add(t1 - (n - j) * sp / 4, tom((196, 165, 131, 98)[min(3, j * 4 // n)]), (.35, -.35)[j % 2], g * .6 * (.75 + .35 * j / n), rev=.25)


def swell_to(t, d=1.5, g=.28): add(t - d, swell(d), 0, g, rev=.3)


def hit(t, g=.5, big=False):
    add(t, impact(4.0 if big else 3.0), 0, g, rev=.4); add(t, drum("crash"), .15, .3, rev=.35)


def crash(t, g=.26, pan=.2): add(t, drum("crash"), pan, g, rev=.3)


# ================================================================ PULSE
# 0:00-0:57  the Shivamogga and Malenadu opening is scored round Kuvempu's words on Malenadu (audio/kuvempu-malnad.mp3,
# mixed in by poem(), below). While he speaks: a held drone on E and B with open, suspended chords above it (no third,
# so nothing rubs against his voice), a soft heartbeat and shaker for the pulse, and short answers from the bansuri,
# tabla and piano in the pauses between his lines (no bells: they sounded like a phone's notification). The drop on Jog Falls (12.8) and the hit into Malenadu (18.0) land
# in pauses too. After his last line the groove, the chords in B minor and the bansuri theme come back (bar 8).
POEM_AT = -.1           # film seconds at which the clip starts (its first .48 s are silent)
POEM_LINES = ((.48, 1.49), (2.03, 4.24), (4.77, 5.05), (6.57, 8.68), (9.46, 11.39), (12.82, 13.98), (14.76, 15.80),
              (16.66, 18.19), (18.87, 20.81), (21.50, 22.05), (23.08, 27.07), (27.62, 28.96), (30.60, 32.29),
              (32.93, 34.20), (35.35, 37.89), (38.72, 40.19))          # his lines, clip seconds (from its loudness)
def pw(c): return (c + POEM_AT) / SLOW                                 # clip time -> timeline time (before the map)
THUMP = lp(drum("kick"), 170)                                         # a soft heartbeat: the kick without its click
def thump(t, g): add(t, THUMP, 0, g)
def bed(t, notes, d, g, cut=1500, pan=0.0): add(t, saw_stack(tuple(notes), round(d, 3), cut, min(1.2, d), min(1.6, d / 2), 5, .009), pan, g, rev=.75)
def air(t, notes, d, g): add(t, choir(tuple(notes), round(d, 3)), 0, g, rev=.85)
DRONE = (40, 47, 52)                                                  # E2 B2 E3: the drone under his voice
SUS = {"E": (64, 71, 78), "A": (64, 69, 76), "D": (62, 69, 74), "B": (66, 71, 76)}   # open voicings, all on D E F# A B

# 0:00-0:16  the 3D opening: the drone and the ticking pulse; a heartbeat from bar 4, a soft roll and riser into the drop
sp = BT.spb("open"); Ob = lambda n: BT.beat("open", n); DROP = Ob(28)
for j in range(56): add(j * sp / 2, drum("tick"), (.25, -.25)[j % 2], .03 + .06 * j / 56)
bed(0, DRONE, 7.0, .2, 700); bed(6.2, DRONE, 6.9, .22, 760)
for b0, b1, ch in ((0, 2, "E"), (2, 4, "A"), (4, 6, "D"), (6, 7, "B")):
    d = (b1 - b0) * 4 * sp + .5; bed(Ob(4 * b0), SUS[ch], d, .12 + .02 * b0, 1500 + 150 * b0, (-.2, .2)[b0 % 2])
    air(Ob(4 * b0), [m + 12 for m in SUS[ch][:2]], d, .05 + .01 * b0)
add(0, braam((28, 35, 40), 4.0), 0, .16, rev=.6); add(Ob(16), braam((26, 33, 38), 3.2), 0, .2, rev=.6)
for q in range(16, 28, 2): thump(Ob(q), .3 + .03 * (q - 16))
for q in range(24, 28): thump(Ob(q + .5), .18)
roll(DROP, 4, sp, .02, .2); add(Ob(20), riser(DROP - Ob(20)), 0, .2); swell_to(DROP, 1.4, .26)
# answers in his pauses
add(Ob(8), piano(52), -.1, .22, rev=.5); add(Ob(8), piano(40), -.1, .12, rev=.5)
flute([(78, 1), (81, .5), (83, 1.25)], Ob(9), sp, gain=.17)
flute([(83, .5), (81, .5), (78, 1)], Ob(20), sp, gain=.17)
add(Ob(25), piano(69), .1, .18, rev=.5)
# the drop on Jog Falls (12.8), in a pause: a big hit, the drone opens up, the first notes of the hero theme
hit(DROP, .5, big=True); add(DROP, braam((28, 35, 40), 3.5), 0, .3, rev=.5)
bed(DROP, DRONE, 5.6, .24, 900); bed(DROP, SUS["E"], 5.6, .17, 2200); air(DROP, (76, 83, 88), 5.2, .09)
play(HERO[:3], DROP, sp, "piano", .2)
for q in range(28, 37, 2): thump(Ob(q), .4)
for j in range(17): add(DROP + (j + .5) * sp / 2, drum("shaker"), (.3, -.3)[j % 2], .1 + .05 * (j % 2 == 0))
nt = (64, 71, 76, 78, 76, 71, 69, 71)
for j in range(17): add(DROP + j * sp / 2, pluck(nt[j % 8]), (-.35, .35)[j % 2], .045, rev=.4)
# 0:18.8-0:22.5  his last two lines over Jog Falls, played with: the bayan (the tabla's bass drum) on the stressed
# syllables of his line and a swell rising with it; in his pause the tabla answers his rhythm with dry strokes only
# (its ringing "na" and "tin" and a quick bansuri reply here sounded like a phone's notification, so they are gone);
# under his short next line the pulse drops out, toms take up its rhythm and carry it into the hit on Malenadu (18.0)
POEM_STRESS = (18.88, 19.20, 19.53, 20.03, 20.47)                     # syllable onsets, clip seconds (measured)
POEM_QUICK = (21.50, 21.57, 21.74, 21.82)
for i, c in enumerate(POEM_STRESS): add(pw(c), tabla("ge"), -.1, .45 + .07 * i, bus="post", rev=.2)
bed(pw(18.87), (59, 66, 71), pw(20.9) - pw(18.87), .12, 2600); air(pw(18.87), (71, 78), pw(20.9) - pw(18.87), .05)
for j, k in enumerate(("ge", "te", "te", "ka", "ge")): add(pw(20.86 + j * .12), tabla(k), (.2, -.1)[j % 2], (.5, .42, .34, .4, .6)[j], bus="post", rev=.12)
_ = tabla("na"), tabla("tin")                  # still made here (tabla_bar plays them later), and the old reply's breath
rng.standard_normal(int((sum((.25, .25, .75)) * (sp * SLOW) + .8) * SR))   # is still drawn: the rest of the score is unchanged
for c, f in zip(POEM_QUICK, (196, 165, 147, 131)): add(pw(c), tom(f), (-.25, .25)[f % 2], .32, bus="post", rev=.25)
# into the Malenadu montage: a swell, and a tom fill straight after his line, landing on 18.0
nsp = BT.spb("nature"); add(16.95, whoosh(1.1), 0, .16); swell_to(18.0, 1.0, .26); toms(18.0, nsp, 4, .55)

# 0:22.5-0:41  Malenadu and Kuvempu, under his lines: the drone with the open chords moving above it, a heartbeat and
# a shaker, a low pluck from bar 4; answers in his pauses; a crash as Kuvempu's name comes in (21.5)
Nb = lambda n: BT.beat("nature", n); sp = nsp
hit(18.0, .46, big=True); add(18.0, braam((28, 35, 40), 3.0), 0, .24, rev=.5); air(18.0, (76, 83, 88), 2.6, .06)
for k in range(4): bed(18.0 + k * 3.6, DRONE, 4.2, .21, 800)
for b in range(8):
    tb = Nb(4 * b); ch = "EDAB"[b % 4]; d = 4 * sp + .45
    bed(tb, SUS[ch], d, .13 + .01 * b, 1700 + 80 * b, (-.15, .15)[b % 2]); air(tb, [m + 12 for m in SUS[ch][1:]], d, .045)
    for q in (0, 2): thump(tb + q * sp, .32 + .02 * b)
    for j in range(8): add(tb + (j + .5) * sp / 2, drum("shaker"), (.3, -.3)[j % 2], .08 + .04 * (j % 2))
    if b >= 4:
        for j in range(8): add(tb + j * sp / 2, pluck(nt[j % 8] - 12 * (j % 4 == 0)), (-.35, .35)[j % 2], .04, rev=.4)
crash(Nb(8), .14)
flute([(81, .5), (83, .5), (86, 1)], Nb(12), sp, gain=.17)
crash(Nb(21), .15); add(Nb(21), impact(2.5), 0, .16, rev=.5); air(Nb(21), (71, 76, 83), 3.0, .06)
flute([(83, .5), (81, .5)], Nb(27), sp, gain=.16)
# after his last line: a swell into bar 8, where the groove, B minor and the bansuri theme come back
swell_to(Nb(32), .8, .2); crash(Nb(32), .2)
NPROG = ("Bm", "G", "D", "A") * 3 + ("Bm",)
for b in range(8, 13):
    tb = Nb(4 * b); ch = NPROG[b]; full = b >= 10
    chord_bar(tb, ch, sp, .42 if full else .34, cut=3000 if full else 2200)
    bass_off(tb, ch, sp, 1.0 if full else .85)
    if b >= 9: tabla_bar(tb, sp, .9)
    four(tb, sp, .78 if full else .62, .56 if full else 0)
    hats(tb, sp, 1.0 if full else .6, open_=full)
    if full: arp16(tb, ch, sp, .07)
    ostinato(tb, ch, sp, .12 if full else .08)
flute(NATURE, Nb(32), sp, gain=.14)                                       # bars 8-11
crash(Nb(42))                                                             # the cut to Visvesvaraya
# the steel works (bar 13): a heavy hit, then two bars of build into the map
VISL = Nb(52)
add(VISL, impact(3.0), 0, .5, rev=.4); crash(VISL, .3, 0); add(VISL, braam((31, 38, 43), 3.6), 0, .4, rev=.5)
chord_bar(VISL, "G", sp, .4, cut=1800); chord_bar(Nb(56), "F#", sp, .42, cut=2400)
ostinato(VISL, "G", sp, .14); ostinato(Nb(56), "F#", sp, .16)
bass_off(VISL, "G", sp); bass_off(Nb(56), "F#", sp)
for q in range(52, 56): kick(Nb(q), .75)
for q in range(8): kick(Nb(56 + q / 2), .55 + .03 * q)
roll(45.5, 8, sp); add(VISL + .1, riser(45.5 - VISL - .1), 0, .35); swell_to(45.5, 1.6, .3)

# 0:45.5-0:57.6  the constituency on the 3D map (150 bpm, and 1.55 times faster up to 55.6, see beats.warp): pads and
# choir over a sixteenth-note pulse; a rising pluck as the eight segments rise, a taiko and a piano note as each in turn
# is lifted out and named (the tour in map3d.py), the chord moving on with the last two, a big hit when all eight are
# lit, then a build into the flash. Held sounds are given their length on the sped-up map (wd).
Mb = lambda n: BT.beat("map", n); sp = BT.spb("map")
def mf(f): return 45.5 + (f - 1) / 30          # map frame -> film time (the map starts at MAP_AT, 30 fps)
def wd(t, d): return round(BT.warp(t + d) - BT.warp(t), 3)   # a sound held from t for d (as written), on the sped-up map
TOUR = dict(t0=90, step=26, fin=298)            # map3d.py's tour (render/map/anchors.json): segment i is lifted at t0 + step i
LIFT = [mf(TOUR["t0"] + TOUR["step"] * i + 1) for i in range(8)]; FIN = mf(TOUR["fin"] + 1)
hit(45.5, .55, big=True); add(45.5, braam((35, 42, 47), wd(45.5, 3.5)), 0, .38, rev=.6)
add(45.5, saw_stack(CH["Bm"], wd(45.5, 5.4), 1500, 1.0, 1.5), -.15, .42, rev=.8)
add(45.5, choir(CH["Bm"], wd(45.5, 5.2)), 0, .3, rev=.9); add(45.5, sub(47, wd(45.5, 5.0)), 0, .22)
for i in range(8): add(mf(6 + 6 * i), pluck((71, 74, 78, 81, 83, 86, 88, 90)[i]), -.5 + i / 7, .13, rev=.5)
add(46.1, whoosh(1.0), 0, .25); add(47.5, whoosh(1.2), -.2, .3)       # the title writes on, then glides to the corner
for j in range(int((FIN - Mb(2)) / (sp / 4))):                     # the pulse
    tj = Mb(2) + j * sp / 4; add(tj, drum("hat"), .3, (.11 if j % 4 == 0 else .055) + .00025 * j)
for j in range(int((FIN - Mb(2)) / (sp / 2))):                     # low strings in eighths
    tj = Mb(2) + j * sp / 2; r = 47 if tj < Mb(13) else 43 if tj < LIFT[6] else 50 if tj < LIFT[7] else 45
    add(tj, spic(r + (12 if j % 4 == 2 else 0)), (-.25, .25)[j % 2], .1 + .03 * (tj > Mb(13)), rev=.2)
for q in range(5, 13): kick(Mb(q), .36 + .025 * (q - 5), pump=False)
for q in range(13, 21):
    kick(Mb(q), .62, pump=False); add(Mb(q) + sp / 2, sub(43, wd(Mb(q) + sp / 2, sp / 2 * .9)), 0, .22)
add(Mb(13), saw_stack(CH["G"], wd(Mb(13), 3.4), 1900, .5, 1.2), .15, .45, rev=.8)
add(Mb(13), choir(CH["G"], wd(Mb(13), 3.3)), 0, .33, rev=.9); add(Mb(13), sub(43, wd(Mb(13), 3.2)), 0, .2)
for i, tf in enumerate(LIFT):      # each segment is lifted out and named
    add(tf, drum("taiko" if i % 2 == 0 else "taiko_hi"), (-.3, .3)[i % 2], .35 + .04 * i, rev=.35)
    add(tf, piano((74, 76, 78, 81, 83, 86, 88, 90)[i]), 0, .16 + .015 * i, rev=.5)
T7, T8 = LIFT[6], LIFT[7]                                              # the seventh and eighth segments
add(T7, impact(2.5), 0, .38, rev=.4); crash(T7, .22)
add(T7, saw_stack(CH["D"], wd(T7, 3.2), 2200, .2, 1.5), 0, .45, rev=.7)
add(T7, choir(CH["D"], wd(T7, 3.0)), 0, .35, rev=.9); add(T7, sub(50, wd(T7, 2.8)), 0, .25)
add(T8, drum("taiko"), .2, .45, rev=.3); add(T8, brass(CH["A"], .5), 0, .25, rev=.4)
add(T8, saw_stack(CH["A"], wd(T8, 1.4), 2200, .1, 1.0), .1, .35, rev=.7)
add(FIN, impact(4.0), 0, .55, rev=.5); crash(FIN, .3, 0)                # all eight lit
add(FIN, saw_stack(CH["D"] + (74,), wd(FIN, 2.4), 2600, .05, 1.4), 0, .5, rev=.8); add(FIN, brass(CH["D"], .7), 0, .3, rev=.5)
add(FIN, choir(CH["D"], wd(FIN, 2.3)), 0, .42, rev=.9)
roll(57.6, 5, sp, .05, .42); add(55.6, riser(2.0), 0, .36); swell_to(57.6, 1.2, .26)

# 0:57.6-1:18  B. Y. Raghavendra: the window opens on a hit; each akshara (letter) of the name drops in on a
# sixteenth-note tom; the groove and the hero theme come in with the light sweep, and grow with the bio
Ib = lambda n: BT.beat("intro", n); sp = BT.spb("intro")
hit(57.6, .6, big=True); add(57.6, braam((38, 45, 50), 3.0), 0, .4, rev=.6)
for k, m in enumerate((86, 90, 93)): add(57.6 + .08 * k, bell(m), 0, .07, rev=.7)     # the window's bright edges
add(57.6, saw_stack(CH["Bm"], round(8 * sp + .3, 3), 1300, .4, .5), 0, .32, rev=.7)
ostinato(Ib(0), "Bm", sp, .11); ostinato(Ib(4), "Bm", sp, .13)
for j in range(16): add(Ib(j / 2), drum("tick"), .25, .05 + .002 * j)
add(Ib(1) - .35, whoosh(.9), 0, .22)                                  # ಬಿ. ವೈ. tracks in
for k in range(11):       # Kannada aksharas fall on eighths, English letters on sixteenths: both land on these toms
    tk = Ib(4 + k / 4)
    add(tk, tom((98, 104, 110, 123, 131, 147, 156, 165, 185, 196, 220)[k]), -.3 + .06 * k, .65 * (.2 + .025 * k + (.07 if k % 2 == 0 else 0)), rev=.3)
    if k % 2 == 0: add(tk, bell((86, 88, 90, 93, 95, 98)[k // 2]), 0, .06, rev=.5)
add(Ib(4), riser(4 * sp), 0, .28); swell_to(Ib(8), 1.2, .28)
IPROG = {2: "D", 3: "A", 4: "Bm", 5: "G", 6: "D", 7: "A", 8: "Bm", 9: "G"}
for b in range(2, 10):    # the light sweep (bar 2) brings in the groove
    tb = Ib(4 * b); ch = IPROG[b]
    chord_bar(tb, ch, sp, .45); bass_off(tb, ch, sp); hats(tb, sp, open_=b >= 3); four(tb, sp)
    ostinato(tb, ch, sp, .1)
    if b >= 6: arp16(tb, ch, sp, .07)
    if b >= 7: dhol_bar(tb, sp, .8)
hit(Ib(8), .45); add(Ib(8), bell(98), 0, .07, rev=.6)
toms(Ib(12), sp, 4, .32); crash(Ib(12), .22); add(Ib(12) + .35 - .6, whoosh(1.2), 0, .35)   # the photo card turns
play(HERO, Ib(12), sp, "piano", .26); play(HERO, Ib(12), sp, "brass", .09, -12)              # bars 3-6
crash(Ib(28), .3); flute(NATURE, Ib(28), sp, gain=.13)                                        # the temple: bars 7-10
crash(Ib(38), .24)                                                                            # the party meeting
# bar 10: build into the march
chord_bar(Ib(40), "A", sp, .42, cut=2000); ostinato(Ib(40), "A", sp, .14, 14)
for q in range(7): kick(Ib(40 + q / 2), .55 + .04 * q)
roll(78.0, 4, sp); add(Ib(40), riser(78.0 - Ib(40)), 0, .36); swell_to(78.0, 1.4, .3)

# ================================================================ MARCH
# 1:18-1:38  the RSS: a march at 120 bpm
Rb = lambda n: BT.beat("rss", n); sp = BT.spb("rss")
hit(78.0, .55, big=True); add(78.0, drum("taiko"), 0, .5, rev=.35)
RPROG = ("D", "A", "Bm", "G", "D", "A", "Bm", "G", "Em", "A")
SN_A = (1, 0, .45, .45, .9, 0, .45, 0, 1, .45, .45, .45, .9, 0, .7, .7)
SN_B = (1, 0, .45, .45, .9, 0, .45, 0, 1, 0, .9, 0, .55, .6, .7, .8)
for b in range(10):
    tb = Rb(4 * b); ch = RPROG[b]
    for q in (0, 2): kick(Rb(4 * b + q), .7, pump=False)
    add(tb, drum("taiko"), -.1, .38, rev=.3); add(tb + 3 * sp, drum("taiko_hi"), .1, .2, rev=.3)
    if b < 9:
        for j, v in enumerate(SN_B if b % 4 == 3 or b == 8 else SN_A):
            if v: add(tb + j * sp / 4, drum("snare"), (.1, -.1)[j % 2], .3 * v, rev=.2)
    for q in range(4): add(tb + (q + .5) * sp, drum("hat"), .3, .1)
    add(tb, brass(CH[ch], .42), 0, .34, rev=.4); add(tb + 2.5 * sp, brass(CH[ch], .3), 0, .2, rev=.4)
    add(tb, saw_stack(tuple(m - 12 for m in CH[ch]) + CH[ch][:1], round(4 * sp + .4, 3), 2600, .08, .35, 4, .008, .004), 0, .32, rev=.5)
    if b >= 4: add(tb, choir(CH[ch], round(4 * sp + .5, 3)), 0, .34, rev=.8)
    add(tb, sub(ROOT[ch] + 12, .9), 0, .3); add(tb + 2 * sp, sub(ROOT[ch] + 19, .9), 0, .25)    # the root, then the fifth
for t_ in (Rb(10), Rb(20), Rb(30)): crash(t_, .28)                     # the cuts
flute(MARCH1, Rb(8), sp, gain=.14); flute(MARCH2, Rb(24), sp, gain=.14)
roll(98.0, 4, sp, .06, .45); add(Rb(32), riser(98.0 - Rb(32)), 0, .35); swell_to(98.0, 1.5, .3)

# ================================================================ PULSE
# 1:38-2:03.8  the journey: a driving hybrid groove, the hero theme, a crash on each cut, building to ನಮ್ಮ ‘ರಾಗಣ್ಣ’
Jb = lambda n: BT.beat("journey", n); sp = BT.spb("journey")
hit(98.0, .55, big=True); add(98.0, braam((35, 42, 47), 3.0), 0, .38, rev=.5)
JPROG = P1 * 3 + ("G", "A")
for b in range(14):
    tb = Jb(4 * b); ch = JPROG[b]; n16 = 12 if b == 13 else 16
    if b < 12:
        for q in (0, 1.5, 2): kick(Jb(4 * b + q), .75, pump=False)
        for q in (1, 3): add(Jb(4 * b + q), drum("snare"), .05, .44, rev=.3); add(Jb(4 * b + q), drum("clap"), -.05, .22, rev=.2)
        for h in range(8): add(tb + h * sp / 2, drum("ohat" if h % 2 else "hat"), .3, .1 if h % 2 else .16)
    elif b == 12:
        for q in range(4): kick(Jb(48 + q), .7, pump=False)
    else:
        for q in range(6): kick(Jb(52 + q / 2), .6 + .05 * q, pump=False)
    ostinato(tb, ch, sp, .13, n16)
    for e in range(n16 // 2): add(tb + e * sp / 2, sub(ROOT[ch] + 12 + (12 if e % 4 == 3 else 0), round(sp / 2 * .85, 4)), 0, .25)
    add(tb, saw_stack(CH[ch], round(4 * sp * n16 / 16 + .1, 3), 2400, .05, .15, 5, .011), 0, .34, rev=.5)
    if 2 <= b < 12 and b % 2 == 0: arp16(tb, ch, sp, .06, n=32)
play(HERO, Jb(8), sp, "piano", .26)                                    # bars 2-5
flute(HERO, Jb(24), sp, gain=.13)                                       # bars 6-9 (the hard times: Covid)
play(HERO, Jb(40), sp, "piano", .28); play(HERO, Jb(40), sp, "brass", .1, -12)    # bars 10-13
for t_ in (Jb(22), Jb(30), Jb(36), Jb(44)): crash(t_, .27)            # the cuts
roll(Jb(55), 7, sp, .05, .44); add(Jb(48), riser(123.8 - Jb(48)), 0, .4); swell_to(123.8, 1.5, .32)

# 2:03.8  ನಮ್ಮ ‘ರಾಗಣ್ಣ’: the hit on the flash; ನಮ್ಮ and each akshara of ‘ರಾಗಣ್ಣ’ land on a piano note and a taiko;
# the burst of light on a stab; then a build into the chapters
R0 = 123.8
hit(R0, .7, big=True); add(R0, braam((38, 45, 50), 4.0), 0, .5, rev=.6)
add(R0, saw_stack(CH["D"] + (74,), 4.8, 3000, .05, 2.5), 0, .55, rev=.8)
add(R0, choir(CH["D"], 4.6), 0, .5, rev=.8); add(R0, sub(38, 2.0), 0, .28)
for k, m in enumerate((74, 78, 81, 86)):
    tk = BT.beat("raganna", 1 + k)
    add(tk, piano(m), 0, .3, rev=.6); add(tk, bell(m + 12), 0, .08, rev=.6)
    add(tk, drum("taiko" if k % 2 == 0 else "taiko_hi"), (-.2, .2)[k % 2], .3 + .05 * k, rev=.3)
TB = BT.beat("raganna", 5)
crash(TB, .3, 0); kick(TB, .8, pump=False); add(TB, brass(CH["D"], .6), 0, .36, rev=.4); add(TB, drum("clap"), 0, .4, rev=.3)
csp = BT.spb("chapters")
for q in range(4): kick(128.0 - (4 - q) * csp, .6 + .05 * q, pump=False)
roll(128.0, 4, csp); add(TB, riser(128.0 - TB), 0, .38); swell_to(128.0, 1.4, .3)

# ================================================================ DRIVE
# 2:40-8:00  the development intro and nine chapters at 128 bpm: bars 0-1 build under the title card, then the drop
# the development intro (8 bars) and the nine chapters all use this same pattern; c picks each one's variations
BLOCKS = [(lambda n, b=0: BT.bar("devintro", n) + b * csp, 8, (3, 5), 0)]
BLOCKS += [(lambda n, b=0, k=k: BT.chapter(k, n, b), BT.CH_BARS[k], facts.page_cuts(k, BT.CUTS[k]), k % 8) for k in range(9)]   # no crash where a page was taken out
for cb, NB, cuts, c in BLOCKS:
    T = cb(0); prog = P1 if c % 2 == 0 else P2; sp = csp
    # bars 0-1: the title card
    hit(T, .48); add(T, braam(tuple(ROOT[prog[0]] + i for i in (0, 7, 12)), 3.0), 0, .3, rev=.5)
    add(T, saw_stack(CH[prog[0]], round(4 * sp + .1, 3), 1200, .05, .3), 0, .36, rev=.6)
    add(cb(1), saw_stack(CH[prog[1]], round(4 * sp + .1, 3), 1700, .05, .3), 0, .38, rev=.6)
    for b in (0, 1):
        arp16(cb(b), prog[b], sp, .05 + .02 * b)
        for q in (1, 3): add(cb(b, q), drum("clap"), .05, .3 + .06 * b, rev=.35)
    add(cb(0, 1) - .3, whoosh(.8), 0, .2); add(cb(0, 1), bell(86 if c % 2 == 0 else 88), 0, .07, rev=.6)   # the title builds
    for q in range(4): kick(cb(1, q), .5 + .06 * q)
    roll(cb(2), 4, sp, .04, .38); add(cb(1), riser(4 * sp), 0, .32); swell_to(cb(2), 1.2, .26)
    # bars 2-11: the drop
    for b in range(2, NB):
        tb = cb(b); ch = prog[(b - 2) % 4]; half = c == 4 and b < 6
        chord_bar(tb, ch, sp, .5); bass_off(tb, ch, sp)
        if half:     # chapter 5 opens in half time: kick on 1 and the and of 3, a big snare on 3
            kick(tb, .82); kick(cb(b, 2.5), .7)
            add(cb(b, 2), drum("snare"), 0, .5, rev=.5); add(cb(b, 2), drum("clap"), .05, .35, rev=.4)
        else:
            four(tb, sp, .82, n=2 if b == NB - 1 else 4)
        hats(tb, sp, open_=b != NB - 1)
        if c >= 1 or b >= 4: arp16(tb, ch, sp, .075)
        if c in (1, 2, 5, 6, 7) and b >= 4: dhol_bar(tb, sp, .8)
        if c in (2, 5) and b < 6:
            for q in range(4): add(cb(b, q + .5), brass(CH[ch], .2), 0, .16, rev=.3)
        if c in (3, 6, 7): add(tb, choir(CH[ch], round(4 * sp + .4, 3)), 0, .22, rev=.8)
    toms(cb(NB), sp, 8, .42); add(cb(NB - 1, 2), riser(2 * sp), 0, .28)    # into the next chapter
    # the hook
    if c == 2: flute(NATURE, cb(2), sp, gain=.12)
    if c == 6: play(HERO, cb(2), sp, "lead", .12, 12)
    for h0 in range(6, NB - 5, 8):      # the hook every 8 bars (DRIVE is 5 bars long)
        if c % 2 == 0: play(DRIVE, cb(h0), sp, "lead", .15)
        else: flute(DRIVE, cb(h0), sp, gain=.14)
    if c == 4 and NB > 10: play(DRIVE, cb(6), sp, "piano", .14)
    if c >= 6 and NB > 10: play(DRIVE, cb(6), sp, "lead" if c % 2 else "bell", .1 if c % 2 else .06, -12 if c % 2 else 12)
    # a crash on every photo cut
    for bb in cuts:
        crash(cb(bb), .27, (-.2, .2)[bb % 2])
        if bb > 2: swell_to(cb(bb), .8, .12)

# ================================================================ MARCH (closing)
# 8:00-8:17  the montage, one photo every two beats; then the final card
Cb = lambda n: BT.beat("closing", n); sp = BT.spb("closing")
hit(BT.SECTIONS['closing'][0], .6, big=True); add(BT.SECTIONS['closing'][0], braam((38, 45, 50), 3.0), 0, .4, rev=.5)
CPROG = ("D", "A", "Bm", "G", "D", "A", "G", "A")
for b in range(8):
    tb = Cb(4 * b); ch = CPROG[b]; nq = 4 if b < 7 else 2
    four(tb, sp, .8, n=nq); hats(tb, sp, n=4 * nq); bass_off(tb, ch, sp, n=nq)
    chord_bar(tb, ch, sp, .42, bars=nq / 4); ostinato(tb, ch, sp, .1, 4 * nq)
    add(tb, drum("taiko"), -.1, .34, rev=.3); add(tb, brass(CH[ch], .45), 0, .3, rev=.4)
    add(tb, choir(CH[ch], round(nq * sp + .5, 3)), 0, .34, rev=.8)
    if b >= 2: dhol_bar(tb, sp, .7)
_b = 0
for i, nb in enumerate(facts.thanks_beats()):       # each cut of the closing slideshow (facts.THANKS): a taiko hit
    add(BT.SECTIONS['closing'][0] + .5 * _b, drum("taiko_hi"), (-.25, .25)[i % 2], .18, rev=.3); _b += nb
for t_ in (4.0, 8.0, 12.0): crash(BT.SECTIONS['closing'][0] + t_, .26)
play(HERO, Cb(4), sp, "piano", .26); play(HERO, Cb(4), sp, "brass", .12, -12)
flute(MARCH1[:4], Cb(20), sp, gain=.12)
F0 = BT.SECTIONS['final'][0]
roll(F0, 4, sp, .06, .45); add(F0 - 2.0, riser(2.0), 0, .4); swell_to(F0, 1.5, .32)
# 5:23-5:33  the final card: one big chord and the theme on the piano
hit(F0, .7, big=True); add(F0, braam((38, 45, 50), 5.0), 0, .42, rev=.7)
add(F0, saw_stack(CH["D"] + (74, 78), 10.0, 2600, .05, 4.0), 0, .6, rev=.9)
add(F0, choir(CH["D"], 9.8), 0, .5, rev=.9); add(F0, sub(38, 6.0), 0, .26)
FIN = [(74, 1), (78, 1), (81, 2), (79, 1), (78, 1), (74, 2), (86, 4)]
tm = F0 + .5
for m, b in FIN: add(tm, piano(m), 0, .3, rev=.7); add(tm, bell(m + 12), 0, .05, rev=.7); tm += b * .5

# ---------------------------------------------------------------- sidechain, reverb and master
pump = np.ones(N)
for k in KICKS:
    i = int(round(BT.warp(k) * SLOW * SR)); m = min(N, i + int(.45 * SR)); u = np.arange(m - i) / SR
    pump[i:m] = np.minimum(pump[i:m], 1 - .65 * np.exp(-u / .09))
BUS["dry"] += BUS["pump"] * pump[:, None]; BUS["rev"] += BUS["pump"] * pump[:, None] * .3
ir_t = tt(2.6); irs = []
for _ in range(2):
    ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / .6); ir = lp(ir, 6000); ir[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))
    irs.append(ir / np.sqrt((ir ** 2).sum()) * .35)
wet = np.stack([fftconvolve(BUS["rev"][:, c], irs[c])[:N] for c in range(2)], 1)
mix = BUS["dry"] + wet
mix[:, 0] = hp(mix[:, 0], 28); mix[:, 1] = hp(mix[:, 1], 28)           # nothing below hearing
env = np.convolve(np.abs(mix).mean(1), np.ones(2205) / 2205, "same")    # gentle bus compression
g = 1 / (1 + np.maximum(env / (np.percentile(env, 90) + 1e-9) - 1, 0) * .5)
mix *= g[:, None]
t = np.arange(N) / SR
mix *= (np.clip(t / .05, 0, 1) * np.clip((DUR - t) / 2.0, 0, 1))[:, None]
k = 1.6 / np.abs(mix).max()                     # the master's level is set by the score alone


def poem(mix, k):
    """Kuvempu's words on Malenadu over the opening (POEM_AT, POEM_LINES above). The clip is kept as it is (only a
    rumble filter); between his lines its own faint background is lowered by 10 dB, and it fades out after his last
    word. Under each line the score dips (lows 3 dB, the voice's band 8 dB, highs 5 dB), coming back up in the pauses,
    and a touch of the score's reverb on his voice is heard in the pauses."""
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", V + "audio/kuvempu-malnad.mp3", "-f", "f32le", "-ac", "2",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    vc = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    c = np.arange(len(vc)) / SR                                        # clip time
    line = np.zeros(len(vc))
    for a_, b_ in POEM_LINES: line[(c >= a_ - .06) & (c <= b_ + .25)] = 1
    ramp = np.ones(int(.06 * SR)) / int(.06 * SR); line = np.convolve(line, ramp, "same")
    gate = 10 ** (-10 / 20) + (1 - 10 ** (-10 / 20)) * line
    gate *= np.clip((POEM_LINES[-1][1] + .75 - c) / .4, 0, 1)
    vc = np.stack([hp(vc[:, ch], 70) for ch in range(2)], 1) * gate[:, None]
    i0 = int(round(POEM_AT * SR)); vc, line = (vc[-i0:], line[-i0:]) if i0 < 0 else (vc, line); i0 = max(0, i0)
    n = min(len(vc), N - i0); voice = np.zeros((N, 2)); voice[i0:i0 + n] = vc[:n]
    # the duck: starts 40 ms before each line, lets go over 300 ms after it
    dk = np.zeros(N); dk[i0:i0 + n] = line[:n] > .5
    dk = np.maximum(dk, np.concatenate([dk[int(.04 * SR):], np.zeros(int(.04 * SR))]))
    rel = np.exp(-np.arange(int(1.2 * SR)) / (.3 * SR)); env = np.zeros(N); e = 0.0
    idx = np.flatnonzero(np.diff(np.concatenate([[0], dk])) == -1)       # where each line lets go
    env = dk.copy()
    for j in idx: m = min(N, j + len(rel)); env[j:m] = np.maximum(env[j:m], rel[:m - j])
    env = np.convolve(env, np.ones(int(.03 * SR)) / int(.03 * SR), "same")
    e1 = min(N, i0 + n + int(2 * SR))
    tf = np.arange(e1) / SR; t_end = POEM_AT + POEM_LINES[-1][1]          # the score under him: 2 dB up, back by 42 s
    mix[:e1] *= (1 + (10 ** (2 / 20) - 1) * np.clip((t_end + 1.9 - tf) / 1.9, 0, 1))[:, None]; seg = mix[:e1]
    lo = np.stack([lp(seg[:, ch], 250) for ch in range(2)], 1); rest = seg - lo
    mid = np.stack([lp(rest[:, ch], 5000) for ch in range(2)], 1); hi = rest - mid
    g = lambda db: (1 - (1 - 10 ** (-db / 20)) * env[:e1])[:, None]
    mix[:e1] = lo * g(3) + mid * g(8) + hi * g(5) + BUS["post"][:e1]
    # his voice at about -12.5 LUFS in the master (the clip is -14.1 LUFS)
    gv = 10 ** (1.6 / 20) / (k * .966)
    wet = np.stack([fftconvolve(voice[:e1, ch], irs[ch])[:e1] for ch in range(2)], 1) * .5
    mix[:e1] += wet * gv * (1 - .8 * env[:e1, None])
    return mix + voice * gv


mix = poem(mix, k)
mix = np.tanh(mix * k) / np.tanh(1.6) * .89
with wave.open(V + "music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("music.wav", DUR, "s")
