"""Scores for the nine chapter short videos: ನಮ್ಮ ‘ರಾಗಣ್ಣ’, the development intro, one chapter, the closing montage
and the final thanks card, as one continuous piece in the film's own sound.

It runs music.py's own code and leaves music.py and music.wav unchanged:
  - the instruments, harmony, themes and patterns (all of music.py before its first section);
  - its ನಮ್ಮ ‘ರಾಗಣ್ಣ’ block;
  - its DRIVE block for the development intro and for the chapter, with the chapter's own variations;
  - its MARCH closing and final card;
  - its master: sidechain, reverb, bus compression, end fade and saturation.
These run on the short's own timeline (a tempo map with the same tempos), and the master uses the film's own levels
(FILM_LEVELS, below), so each part of a short is as loud as the same part of the film.

Only three things are new:
  - a half-second lead-in from silence into the hit on the flash: a riser, a reversed cymbal and a snare pick-up;
  - a soft whoosh into each page cut of the chapter, for the shorts' transitions;
  - the timeline itself.

Timeline of short k, in timeline seconds τ. It plays 1.25 times slower, like the film: film second = 1.25 τ and
frame = 37.5 τ.
     0.00  lead-in
     0.25  ನಮ್ಮ ‘ರಾಗಣ್ಣ’ (the film's 123.55)
     0.50  the hit on the flash (the film's 123.8)
     4.70  development intro: 8 bars at 128 bpm
    19.70  chapter k: beats.CH_BARS[k-1] bars at 128 bpm, with a crash on every photo cut
     E     closing montage: 15 s at 120 bpm
     E+15  final card: 10 s
     E+25  end

Writes:
  - render/shorts/score_k.wav: 44.1 kHz stereo, 16 bit;
  - render/shorts/score_k.json: every section and cut, in τ, film seconds and frames.
Run:   python3 shorts_music.py [k ...]   (no k: all nine)"""
import os, sys, json, hashlib, time
import numpy as np

V = os.path.dirname(os.path.abspath(__file__)) + "/"
sys.path.insert(0, V)
import beats as BTF
import facts

MUSIC = V + "music.py"
SRC = open(MUSIC, encoding="utf-8").read()
OUT = V + "render/shorts/"


def part(a, b, src=SRC):
    """music.py's source from the line that starts with marker a up to the line that starts with marker b."""
    assert src.count("\n" + a) == 1 and src.count("\n" + b) == 1, (a, b)
    return src[src.index("\n" + a) + 1: src.index("\n" + b) + 1]


PULSE = "# ================================================================ PULSE\n"
DEFS = SRC[: SRC.index("\n" + PULSE) + 1]                                    # instruments, harmony, themes, patterns
RAGANNA = part("R0 = 123.8\n", "# ================================================================ DRIVE")
LOOP = part("for cb, NB, cuts, c in BLOCKS:\n", "# ================================================================ MARCH (closing)")
CLOSING = part("# ================================================================ MARCH (closing)",
               "# ---------------------------------------------------------------- sidechain, reverb and master")
MASTER = part("# ---------------------------------------------------------------- sidechain, reverb and master",
              "k = 1.6 / np.abs(mix).max()")

T0 = BTF.SECTIONS["raganna"][0] - .25           # the film's timeline second at τ = 0 (123.30)
R0S = 123.8 - T0                                 # the hit on the flash (0.50)
DEV0 = BTF.SECTIONS["devintro"][0] - T0          # the development intro (4.70)
CH0 = BTF.SECTIONS["chapters"][0] - T0           # the chapter (19.70)
assert BTF.SECTIONS["devintro"][0] == 128.0 and RAGANNA.count("128.0") == 4      # music.py writes the devintro's start as 128.0
RAGANNA = RAGANNA.replace("R0 = 123.8\n", "R0 = R0S\n").replace("128.0", "DEV0")
assert MASTER.count("np.percentile(env, 90)") == 1
MASTER = MASTER.replace("np.percentile(env, 90)", "FILM_LEVELS['p90']")     # the film's bus compression


class Tempo:
    """The short's tempo map, with what music.py asks of beats.py: the sections (each with the film's tempo), the
    chapter's bars and cuts, and no faster stretch (warp is the identity)."""
    SLOW = BTF.SLOW

    def __init__(self, k):
        c = k - 1
        self.E = CH0 + BTF.CH_BARS[c] * 4 * 60 / 128.0
        self.SECTIONS = {"raganna": (BTF.SECTIONS["raganna"][0] - T0, DEV0, BTF.SECTIONS["raganna"][2]),
                         "devintro": (DEV0, CH0, 128.0), "chapters": (CH0, self.E, 128.0),
                         "closing": (self.E, self.E + 15.0, 120.0), "final": (self.E + 15.0, self.E + 25.0, 120.0)}
        self.CH_HEAD, self.CH_ITEMS = (BTF.CH_HEAD[c],), (BTF.CH_ITEMS[c],)
        self.CH_BARS, self.CUTS = (BTF.CH_BARS[c],), (facts.page_cuts(c, BTF.CUTS[c]),)     # as the film: no cut where a page was taken out
        self.END = self.ENDF = self.E + 25.0

    def warp(self, t): return t
    def unwarp(self, t): return t
    def spb(self, sec): return 60.0 / self.SECTIONS[sec][2]
    def beat(self, sec, n): return self.SECTIONS[sec][0] + n * self.spb(sec)
    def bar(self, sec, n): return self.beat(sec, 4 * n)

    def chapter(self, c, n_bar, n_beat=0.0):
        assert c == 0
        return self.SECTIONS["chapters"][0] + (4 * n_bar + n_beat) * self.spb("chapters")


# music.py's instruments and patterns, run here (beats.py's place taken by the short's tempo map)
_BT0 = Tempo(1)
_DOC = __doc__
exec(compile(DEFS.replace("import beats as BT\n", "BT = _BT0\n", 1), MUSIC, "exec"), globals())
__doc__ = _DOC                                     # (music.py's code above starts with its own docstring)
FILM_LEVELS = None
CACHED = [f for f in list(globals().values()) if callable(f) and hasattr(f, "cache_clear")]
CRASHES = []
_crash = crash                                     # noqa: F821  (defined by music.py's code above)


def crash(t, g=.26, pan=.2):                       # the same crash, noted for score_k.json
    CRASHES.append(t); _crash(t, g, pan)


def film_levels():
    """The film's master levels: the bus compression's reference (the 90th percentile of its envelope) and the gain
    into the saturation (k), from music.py's own run up to its master. Kept in render/shorts/film_levels.json."""
    p = OUT + "film_levels.json"
    key = hashlib.md5((SRC + open(V + "beats.py", encoding="utf-8").read()).encode()).hexdigest()
    if os.path.exists(p):
        d = json.load(open(p))
        if d.get("md5") == key: return d
    src = SRC[: SRC.index("\nk = 1.6 / np.abs(mix).max()") + 1] + "k = 1.6 / np.abs(mix).max()\n"
    assert "wave.open(" not in src                 # music.wav is not written
    ns = {"__file__": MUSIC, "__name__": "music_levels"}
    t = time.time(); exec(compile(src, MUSIC, "exec"), ns)
    d = dict(md5=key, p90=float(np.percentile(ns["env"], 90)), k=float(ns["k"]), seconds=round(time.time() - t, 1))
    os.makedirs(OUT, exist_ok=True); json.dump(d, open(p, "w"), indent=1)
    return d


def score(k):
    """Short k (1-9) -> (stereo float mix, its tempo map)."""
    global BT, DUR, N, BUS, KICKS, rng, BLOCKS, csp, FILM_LEVELS
    if FILM_LEVELS is None: FILM_LEVELS = film_levels()
    BT = Tempo(k); DUR = BT.ENDF * SLOW; N = int(SR * DUR)
    BUS = {b: np.zeros((N, 2)) for b in ("dry", "rev", "pump", "post")}; KICKS = []; CRASHES.clear()
    rng = np.random.default_rng(11)                # each short the same whichever others are made with it
    for f in CACHED: f.cache_clear()
    # the lead-in: from silence, a riser, a reversed cymbal and a snare pick-up into the hit on the flash
    add(0.0, riser(R0S), 0, .4); swell_to(R0S, R0S, .32); roll(R0S, 1, BT.spb("raganna"), .05, .4)
    exec(compile(RAGANNA, MUSIC, "exec"), globals())             # ನಮ್ಮ ‘ರಾಗಣ್ಣ’ (sets csp) and the build into the intro
    BLOCKS = [(lambda n, b=0: BT.bar("devintro", n) + b * csp, 8, (3, 5), 0),
              (lambda n, b=0: BT.chapter(0, n, b), BT.CH_BARS[0], BT.CUTS[0], (k - 1) % 8)]
    exec(compile(LOOP, MUSIC, "exec"), globals())                # the development intro, then chapter k
    for j, bb in enumerate(BT.CUTS[0]):                          # a soft whoosh into each page cut (it peaks just before it)
        add(BT.chapter(0, bb) - .5, whoosh(.8), (-.25, .25)[j % 2], .1, rev=.25)
    exec(compile(CLOSING, MUSIC, "exec"), globals())             # the closing montage and the final card
    exec(compile(MASTER, MUSIC, "exec"), globals())              # sidechain, reverb, bus compression, end fade
    mix_ = globals()["mix"] + BUS["post"]
    return np.tanh(mix_ * FILM_LEVELS["k"]) / np.tanh(1.6) * .89, BT


def times(k, bt):
    tau = lambda x: round(x, 4)
    at = lambda x: dict(tau=tau(x), s=round(x * SLOW, 4), frame=round(x * 30 * SLOW))
    title = facts.CHAPTERS[k - 1][0]
    sec = dict(lead_in=at(0.0), raganna=at(bt.SECTIONS["raganna"][0]), hit=at(R0S), devintro=at(DEV0), chapter=at(CH0),
               closing=at(bt.E), final=at(bt.E + 15.0), end=at(bt.END))
    cuts = [dict(bar=b, **at(bt.chapter(0, b))) for b in bt.CUTS[0]]
    return dict(k=k, chapter=dict(kn=title[0], en=title[1]), duration_s=round(bt.END * SLOW, 4),
                frames=round(bt.END * 30 * SLOW), samples=int(SR * bt.END * SLOW), sr=SR,
                film_timeline_at_start=T0, sections=sec, chapter_bars=bt.CH_BARS[0], cuts=cuts,
                devintro_cuts=[at(bt.bar("devintro", b)) for b in (3, 5)],
                crashes=[at(t) for t in sorted(set(round(t, 6) for t in CRASHES))])


def main(ks):
    """Write score_k.wav and score_k.json for each short k (music.py's code above uses k and other names at module
    level, so the loop keeps its own)."""
    import wave
    os.makedirs(OUT, exist_ok=True)
    for kk in ks:
        t0 = time.time(); m, bt = score(kk)
        with wave.open(OUT + f"score_{kk}.wav", "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(m, -1, 1) * 32767).astype("<i2").tobytes())
        json.dump(times(kk, bt), open(OUT + f"score_{kk}.json", "w"), ensure_ascii=False, indent=1)
        print(f"score_{kk}.wav  {bt.END * SLOW:.3f} s  ({time.time() - t0:.0f} s to make)", flush=True)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or list(range(1, 10)))
