"""Original score for the film, synthesised from scratch (royalty-free): raga Mohana (S R G P D),
tanpura drone, bansuri-style flute, veena-style plucks, string pad, mridanga-style rhythm and temple bells.
Writes music.wav (44.1 kHz stereo, 300 s). Section times match compose.py."""
import os, math
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

V = os.path.dirname(os.path.abspath(__file__)) + "/"
SR = 44100; DUR = 320.0; N = int(SR * DUR)
INS_AT, INS = 65.0, 20.0     # RSS section inserted at 1:05; the score written below is in pre-insert time
SHIFT = [True]
rng = np.random.default_rng(7)
SA = 146.83                                   # Sa = D3
DEG = {"S": 0, "R": 2, "G": 4, "P": 7, "D": 9}
L = np.zeros(N); R = np.zeros(N)


def hz(tok):
    st = DEG[tok[0]] + 12 * tok.count("'") - 12 * tok.count(",")
    return SA * 2 ** (st / 12)


def add(buf, t, sig, pan=0.0, gain=1.0):
    if SHIFT[0] and t >= INS_AT: t += INS
    i = int(t * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * math.cos((pan + 1) * math.pi / 4)
    R[i:i + len(sig)] += sig * math.sin((pan + 1) * math.pi / 4)


def env_level(t, pts):
    """piecewise-linear level over time; pts = [(time, level)]"""
    xs, ys = zip(*pts); return np.interp(t, xs, ys)


# ---------------------------------------------------------------- tanpura (whole film)
def tanpura_note(f, dur=3.6):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    bright = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t)        # jawari shimmer
    for n in range(1, 24):
        a = (1 / n) * (bright if n > 4 else 1)
        s += a * np.sin(2 * np.pi * f * n * t * (1 + 0.0004 * n) + rng.uniform(0, 6.28))
    return s * np.exp(-t / 1.6) * np.minimum(1, t / 0.02)

TP = {k: [tanpura_note(f) for _ in range(3)] for k, f in (("P", SA * 2 ** (-5 / 12)), ("S", SA), ("S,", SA / 2))}
SHIFT[0] = False
lvl_tp = [(0, 0), (2, .9), (295, .9), (310, 1.1), (319, .6), (320, 0)]
t = 0.0; cyc = ["P", "S", "S", "S,"]; i = 0
while t < DUR:
    k = cyc[i % 4]; g = float(env_level(t, lvl_tp)) * 0.055
    add(None, t, TP[k][i % 3], pan=(-.4, .2, .4, -.1)[i % 4], gain=g)
    t += 1.15; i += 1
SHIFT[0] = True

# ---------------------------------------------------------------- flute
def flute(notes, t0, beat, gain=.16, pan=-.15, octave=1):
    """notes: 'G:2 P:1 -:1 ...' ; glides between notes, delayed vibrato, breath noise."""
    seq = [(tok.split(":")[0], float(tok.split(":")[1])) for tok in notes.split()]
    total = sum(d for _, d in seq) * beat
    n = int((total + 1.0) * SR); f = np.zeros(n); a = np.zeros(n); vib = np.zeros(n)
    pos = 0; prev = None
    for note, d in seq:
        m = int(d * beat * SR)
        if note == "-":
            prev = None; pos += m; continue
        fr = hz(note) * octave
        glide = np.linspace(prev, fr, min(m, int(.09 * SR))) if prev else np.array([])
        seg = np.full(m, fr); seg[:len(glide)] = glide
        f[pos:pos + m] = seg
        tt = np.arange(m) / SR
        e = np.minimum(1, tt / .08) * np.minimum(1, (m / SR - tt) / .12 + .15)
        a[pos:pos + m] = np.clip(e, 0, 1)
        vib[pos:pos + m] = np.clip((tt - .35) / .4, 0, 1)
        prev = fr; pos += m
    tt = np.arange(n) / SR
    f = np.where(f == 0, SA, f) * (1 + .006 * vib * np.sin(2 * np.pi * 5.2 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    sm = np.convolve(a, np.ones(441) / 441, "same")
    tone = np.sin(ph) + .22 * np.sin(2 * ph) + .08 * np.sin(3 * ph)
    breath = sosfilt(butter(2, [1500, 5000], "bandpass", fs=SR, output="sos"), rng.standard_normal(n)) * .18
    add(None, t0, (tone + breath) * sm, pan, gain)

# ---------------------------------------------------------------- veena-style pluck
_pl = {}
def pluck(note, dur=1.6):
    if note not in _pl:
        fr = hz(note); t = np.arange(int(dur * SR)) / SR; s = np.zeros_like(t)
        for k in range(1, 14):
            s += (1 / k ** 1.1) * np.sin(2 * np.pi * fr * k * t) * np.exp(-t * (1.6 + .55 * k))
        s *= np.minimum(1, t / .004)
        # small upward meend at the start, like a veena string being pulled
        _pl[note] = s
    return _pl[note]

def veena(notes, t0, beat, gain=.12, pan=.25):
    t = t0
    for tok in notes.split():
        nt, d = tok.split(":"); d = float(d)
        if nt != "-": add(None, t, pluck(nt), pan, gain)
        t += d * beat

# ---------------------------------------------------------------- string pad
def pad(chord, t0, dur, gain=.035, pan=0):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for nt in chord:
        fr = hz(nt)
        for det in (-.003, .003):
            ph = 2 * np.pi * fr * (1 + det) * t
            s += sum(np.sin(k * ph) / k for k in range(1, 9))
    s = sosfilt(butter(2, 1800, fs=SR, output="sos"), s)
    e = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 1.5)
    add(None, t0, s * e, pan, gain)

# ---------------------------------------------------------------- mridanga-style percussion
def drum(kind):
    d = .6; t = np.arange(int(d * SR)) / SR
    if kind == "tha":    # ringing tonal stroke on Sa
        f = SA * 2 * (1 + .04 * np.exp(-t * 30))
        s = (np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR)) * np.exp(-t * 9)
    elif kind == "dhim":  # bass stroke
        f = 70 + 50 * np.exp(-t * 18)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 6) * 1.3
    else:                 # "ki" dry click
        s = sosfilt(butter(2, [900, 4000], "bandpass", fs=SR, output="sos"), rng.standard_normal(len(t))) * np.exp(-t * 60) * .9
    return s * np.minimum(1, t / .002)
DR = {k: drum(k) for k in ("tha", "dhim", "ki")}

def rhythm(t0, t1, beat, gain=.2, dense=False):
    pat = ["dhim", "ki", "tha", "ki", "dhim", "tha", "ki", "tha"] if not dense else \
          ["dhim", "ki", "tha", "ki", "dhim", "ki", "tha", "tha", "dhim", "ki", "tha", "ki", "dhim", "tha", "dhim", "tha"]
    step = beat / 2; t = t0; i = 0
    while t < t1:
        k = pat[i % len(pat)]
        g = gain * (1.0 if i % 4 == 0 else .7) * (.85 + .3 * rng.random())
        add(None, t + rng.normal(0, .004), DR[k], pan=(-.2 if k == "ki" else .1), gain=g)
        t += step; i += 1

# ---------------------------------------------------------------- bell and swell
def bell(t0, gain=.12):
    t = np.arange(int(5 * SR)) / SR; s = np.zeros_like(t)
    for r, a, dcy in ((1, 1, .9), (2.76, .5, 1.6), (5.4, .3, 3), (8.9, .15, 5)):
        s += a * np.sin(2 * np.pi * SA * 4 * r * t) * np.exp(-t * dcy)
    add(None, t0, s * np.minimum(1, t / .003), .3, gain)

def swell(tc, dur=2.0, gain=.06):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sosfilt(butter(2, 3000, fs=SR, output="sos"), rng.standard_normal(n)) * (t / dur) ** 3
    add(None, tc - dur, s, 0, gain)


# ================================================================ the score
B = 60 / 84          # one beat

# Opening 0-45: misty, free flute over the drone
OPEN = ["G:2 P:1 D:1 S':4 D:1 P:1 G:2 R:3 -:1",
        "S:1 R:1 G:2 P:2 D:1 P:1 G:4 -:2",
        "D,:1 S:1 R:2 G:2 R:1 S:1 D,:3 S:3 -:2",
        "P:1 D:1 S':2 R':2 S':1 D:1 P:3 G:1 R:2 S:4 -:2"]
t = 3.0
for ph in OPEN * 2:
    flute(ph, t, B * 1.15, gain=.15)
    t += sum(float(x.split(":")[1]) for x in ph.split()) * B * 1.15
    if t > 43: break
for t0, ch in ((0, ["S", "P", "S'"]), (12, ["S", "G", "P"]), (27, ["D,", "S", "G"]), (37, ["S", "P", "S'"])):
    pad(ch, t0, 11 if t0 < 37 else 9, gain=.02)
swell(18.0); swell(45.0)

# Journey 45-95: veena melody, warm strings
JV = ["S:1 R:1 G:1 P:1 G:2 R:2", "G:1 P:1 D:1 P:1 G:2 R:1 S:1", "R:1 G:1 P:1 D:1 S':2 D:1 P:1", "G:1 R:1 S:1 R:1 G:4"]
t = 45.0; i = 0
while t < 93:
    veena(JV[i % 4], t, B, gain=.13); t += 8 * B; i += 1
for t0, ch in ((45, ["S", "G", "P"]), (55, ["D,", "S", "G"]), (65, ["P,", "S", "R"]), (75, ["S", "G", "P"]), (85, ["G", "P", "S'"])):
    pad(ch, t0, 11, gain=.032)
flute("G:2 P:2 D:2 S':4 D:2 P:2 G:4", 86.0, B, gain=.12)   # rises into "Raganna"
bell(90.6, .14)
swell(95.0, 2.5, .08)


# RSS section 1:05-1:25 (film time): stately march rhythm, flute in Mohana, written in film time
SHIFT[0] = False
A = INS_AT
bell(A + .05, .12)
pad(["S", "P", "S'"], A, 10.5, gain=.03); pad(["S", "G", "P"], A + 10, 10.5, gain=.03)
t = A + 1.0; i = 0; mb = 60 / 96
while t < A + 19.5:
    k = ("dhim", "ki", "tha", "ki")[i % 4]
    add(None, t, DR[k], pan=-.1, gain=.2 if i % 4 == 0 else .13); t += mb; i += 1
flute("S:2 G:2 P:2 D:2 S':4 D:2 P:2 G:4 R:2 S:4", A + 2.0, mb, gain=.13)
flute("P:2 D:2 S':2 R':2 S':4 D:2 P:2 D:2 S':6", A + 11.0, mb, gain=.13)
swell(A + 20.0, 2.0, .07)
SHIFT[0] = True

# Development 95-275: rhythm and brighter flute, a bell at every chapter
for k in range(8):
    T = 95 + 22.5 * k
    bell(T + .1, .1)
    rhythm(T + 2.5, T + 22.3, B, gain=.16 + .01 * k, dense=k >= 4)
    pad(["S", "G", "P"] if k % 2 == 0 else ["D,", "S", "G"], T, 22.5, gain=.026)
    mel = ["S:1 R:1 G:1 P:1 D:1 P:1 G:1 R:1 S:2 R:2 G:4", "P:1 D:1 S':1 D:1 P:1 G:1 R:1 G:1 P:4 -:4",
           "G:1 P:1 D:1 S':1 R':2 S':2 D:1 P:1 G:2 R:4", "S':2 D:1 P:1 G:2 P:1 D:1 S':4 -:4"]
    t = T + 4.0
    for j in range(4):
        flute(mel[(j + k) % 4], t, B / 1.0, gain=.11, octave=2 if j % 2 else 1)
        t += 16 * B / 1.0 * .5 + 1.0
        if t > T + 20: break
    veena("S:2 G:2 P:2 D:2 S':4 P:4", T + 12.0, B / 2, gain=.08)

# Closing 275-300: full, rising, grand
swell(275.0, 2.5, .09)
rhythm(275.0, 290.0, B * .8, gain=.22, dense=True)
pad(["S", "G", "P", "S'"], 275, 16, gain=.04)
flute("S:1 R:1 G:1 P:1 D:1 S':1 R':1 G':2 R':1 S':1 D:1 P:1 S':4", 276.0, B * .8, gain=.13, octave=1)
pad(["S", "P", "S'", "G'"], 290, 10, gain=.045)
flute("G:2 P:2 D:2 S':6", 291.0, B * 1.2, gain=.13)
bell(290.1, .16); bell(296.5, .1)

# ---------------------------------------------------------------- reverb, master
ir_t = np.arange(int(2.4 * SR)) / SR
irL = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / .55); irR = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / .55)
irL[0] = irR[0] = 0
irL /= np.abs(irL).sum() / 6; irR /= np.abs(irR).sum() / 6
wetL = fftconvolve(L, irL)[:N]; wetR = fftconvolve(R, irR)[:N]
outL = L + .35 * wetL; outR = R + .35 * wetR
tt = np.arange(N) / SR
fade = np.clip(tt / 1.0, 0, 1) * np.clip((DUR - tt) / 2.5, 0, 1)
st = np.stack([outL, outR], 1) * fade[:, None]
st = np.tanh(st / np.abs(st).max() * 1.4) / np.tanh(1.4) * .89
import wave
with wave.open(V + "music.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype("<i2").tobytes())
print("music.wav", DUR, "s")
