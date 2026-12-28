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
    "chapters": (128.0,  308.0, 128.0),     # eight chapters, 12 bars each (22.5 s)
    "closing":  (308.0,  323.0, 120.0),     # the montage: one photo every two beats
    "final":    (323.0,  333.0, 120.0),
}


# development chapters: how many photos each one shows, and the bar on which each photo comes in
PHOTOS = (3, 4, 3, 3, 3, 3, 2, 3)
CUTS = {2: (2, 7), 3: (2, 6, 9), 4: (2, 5, 8, 10)}


def spb(sec): return 60.0 / SECTIONS[sec][2]
def beat(sec, n): return SECTIONS[sec][0] + n * spb(sec)
def bar(sec, n): return beat(sec, 4 * n)


def chapter(c, n_bar, n_beat=0.0):
    """Film time of a bar (and beat) inside development chapter c (0-7)."""
    return 128.0 + 22.5 * c + (4 * n_bar + n_beat) * spb("chapters")


def accents():
    """(film time, strength) of the bar lines where the picture gives a small push in time with the music."""
    out = []
    for sec, b0, b1, k in (("nature", 2, 15, .7), ("intro", 1, 11, .7), ("rss", 0, 10, .55), ("journey", 1, 14, .7),
                           ("closing", 0, 7, .8)):
        out += [(bar(sec, b), k) for b in range(b0, b1)]
    for c in range(8):
        out += [(chapter(c, b), .8) for b in range(2, 12)]
    return sorted(out)
