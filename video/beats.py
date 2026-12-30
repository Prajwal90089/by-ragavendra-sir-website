"""Tempo map shared by music.py and compose.py. Each section of the film has its own tempo, chosen so that
a whole number of bars fits it: the cuts, titles and hits in compose.py are placed on these beats.
Times are timeline seconds: on screen the whole film plays SLOW times slower than this timeline (picture and music
alike), so a section that is 20 s here lasts 25 s in the film, and each tempo below is SLOW times slower in the score."""
SLOW = 1.25
SECTIONS = {
    #  name       start    end    bpm
    "open":     (0.0,    18.0,  131.25),    # the 3D opening; the drop lands on Jog at bar 7 (12.8 s)
    "nature":   (18.0,   45.5,  130.909),   # 15 bars: Malenadu, Kuvempu, Visvesvaraya, the steel works
    "map":      (45.3667, 57.6, 150.0),     # the 3D map: from 50.567 a segment lights up on every beat
    "intro":    (57.6,   78.0,  129.412),   # 11 bars: B. Y. Raghavendra
    "rss":      (78.0,   98.0,  120.0),     # 10 bars: a march
    "journey":  (98.0,   123.8, 130.233),   # 14 bars, ending on the flash into ನಮ್ಮ ‘ರಾಗಣ್ಣ’
    "raganna":  (123.55, 128.0, 133.333),   # ನಮ್ಮ and each akshara land on beats 1-4
    "devintro": (128.0,  143.0, 128.0),     # 8 bars: the constituency map, the title, the three medallions
    "chapters": (143.0,  None,  128.0),     # nine chapters: they end where their bars do (CH_BARS, below)
    "closing":  (None,   None,  120.0),     # 15 s after the chapters: the montage, one photo every two beats
    "final":    (None,   None,  120.0),     # 10 s: the portrait and thanks
}


# development chapters: the bars before the first fact (a 2-bar title card; the temple chapter opens with its own
# 8-bar introduction and blessing), then how many bars each fact (one photo each) stays on screen
CH_HEAD = (2, 2, 2, 8, 2, 2, 2, 2, 2)
CH_ITEMS = ((3, 3, 2, 2, 2, 2), (3, 3, 3, 2, 3), (3, 2, 3, 2), (3, 3, 2, 2, 2), (2, 2, 2, 2, 2, 4, 4),
            (3, 2, 3, 2, 2, 2), (3, 2, 2, 3), (3, 2, 2, 3), (3, 2, 3, 2))
CH_BARS = tuple(h + sum(i) for h, i in zip(CH_HEAD, CH_ITEMS))
CUTS = tuple(tuple(h + sum(i[:k]) for k in range(len(i))) for h, i in zip(CH_HEAD, CH_ITEMS))   # bar of each photo cut
_C1 = SECTIONS["chapters"][0] + sum(CH_BARS) * 4 * 60 / SECTIONS["chapters"][2]
SECTIONS["chapters"] = (SECTIONS["chapters"][0], _C1, 128.0)
SECTIONS["closing"] = (_C1, _C1 + 15.0, 120.0)
SECTIONS["final"] = (_C1 + 15.0, _C1 + 25.0, 120.0)
END = _C1 + 25.0                             # timeline length as written (136 chapter bars)

# The constituency on the 3D map plays MAP_K times faster than it was written from MAP_A to MAP_B (the title and the
# tour of the eight segments; the closing caption after it keeps its pace), so the film's own timeline skips the
# difference and everything after comes MAP_CUT seconds earlier. Picture and score both go through warp(): written
# time -> film timeline (unwarp() is its inverse). The film lasts ENDF x SLOW (8:44).
MAP_A, MAP_B, MAP_K = 45.5, 55.6, 1.55
MAP_CUT = (MAP_B - MAP_A) * (1 - 1 / MAP_K)
ENDF = END - MAP_CUT


def warp(t):
    return t if t <= MAP_A else MAP_A + (t - MAP_A) / MAP_K if t < MAP_B else t - MAP_CUT


def unwarp(t):
    return t if t <= MAP_A else MAP_A + (t - MAP_A) * MAP_K if t < MAP_B - MAP_CUT else t + MAP_CUT


def spb(sec): return 60.0 / SECTIONS[sec][2]
def beat(sec, n): return SECTIONS[sec][0] + n * spb(sec)
def bar(sec, n): return beat(sec, 4 * n)


def chapter(c, n_bar, n_beat=0.0):
    """Timeline time of a bar (and beat) inside development chapter c (0-8)."""
    return SECTIONS["chapters"][0] + (4 * (sum(CH_BARS[:c]) + n_bar) + n_beat) * spb("chapters")


def accents():
    """(film time, strength) of the bar lines where the picture gives a small push in time with the music."""
    out = []
    for sec, b0, b1, k in (("nature", 2, 15, .7), ("intro", 1, 11, .7), ("rss", 0, 10, .55), ("journey", 1, 14, .7),
                           ("closing", 0, 7, .8)):
        out += [(bar(sec, b), k) for b in range(b0, b1)]
    out += [(bar("devintro", b), .7) for b in range(2, 8)]
    for c in range(9):
        out += [(chapter(c, b), .8) for b in range(2, CH_BARS[c])]
    return sorted(out)
