"""Print the film frame ranges that show the 3D lotus or a title writing on, merged (for partial re-renders):
    python3 lotus_frames.py
The film has three parts (see compose.render): the main timeline, shown at film time t before MAP_AT and at
t - SH after the RSS section; the intro (MAP_AT to INS_AT) and the RSS section (INS_AT to INS_AT + INS), which
are both built in film time."""
import compose as c
out = []
def keep(t0, t1, lo, hi, shift=0.0):
    t0, t1 = max(t0, lo), min(t1, hi)
    if t1 > t0: out.append([int((t0 + shift) * c.FPS * c.SLOW), min(c.TOTAL - 1, int((t1 + shift) * c.FPS * c.SLOW) + 1)])
for lst, part in ((c.overlays, "main"), (c.intro_parts[1], "intro"), (c.rss_parts[1], "rss")):
    for o in lst:
        if isinstance(o, c.Lotus3D): t0, t1 = o.t0, o.t1
        elif isinstance(o, c.Text) and o.anim == "wipe": t0, t1 = o.t0, o.t0 + 1.45
        else: continue
        if part == "main":
            keep(t0, t1, 0, c.MAP_AT); keep(t0, t1, c.INS_AT + c.INS - c.SH, 1e9, c.SH)
        elif part == "intro": keep(t0, t1, c.MAP_AT, c.INS_AT)
        else: keep(t0, t1, c.INS_AT, c.INS_AT + c.INS)
out.sort(); m = []
for a, b in out:
    if m and a <= m[-1][1] + 1: m[-1][1] = max(m[-1][1], b)
    else: m.append([a, b])
for a, b in m: print(a, b)
