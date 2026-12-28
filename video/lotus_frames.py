"""Print the film frame ranges that show the 3D lotus or a title writing on, merged (for partial re-renders):
    python3 lotus_frames.py"""
import compose as c
out = []
for lst, rss in ((c.overlays, False), (c.rss_parts[1], True)):
    for o in lst:
        if isinstance(o, c.Lotus3D): t0, t1 = o.t0, o.t1
        elif isinstance(o, c.Text) and o.anim == "wipe": t0, t1 = o.t0, o.t0 + 1.45
        else: continue
        if not rss and t0 >= c.INS_AT: t0, t1 = t0 + c.INS, t1 + c.INS
        out.append([int(t0 * c.FPS), min(c.TOTAL - 1, int(t1 * c.FPS) + 1)])
out.sort(); m = []
for a, b in out:
    if m and a <= m[-1][1] + 1: m[-1][1] = max(m[-1][1], b)
    else: m.append([a, b])
for a, b in m: print(a, b)
