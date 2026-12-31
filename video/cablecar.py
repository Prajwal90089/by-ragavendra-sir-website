"""Our own 3D illustration of the proposed Kodachadri–Kollur ropeway, rendered in Blender (Cycles) for the cable-car
page of the temples chapter. Nothing here is a photo or a copy: green Western Ghats ridges with forest and grassy tops,
mist lying in the valleys, far blue ridges, a soft sky with clouds and a morning sun from behind the camera on the
right (never in the frame); a monocable
gondola ropeway with lattice towers, two sagging ropes and saffron cabins. A slow drone move follows the near cabin as
it climbs, with a gentle orbit, so the forest and the ridges move past at their own depths. Seeded: every run gives
the same frames.
   python3 cablecar.py [--samples 8] [--pct 50] [--threads 2] [--frames 1-180] [--step 2] [--still 1,90,180] [--out DIR]
By default renders every 2nd frame of the 180-frame move (30 fps) at 960x540 into render/cablecar/raw/, with meta.json
(where the sun and the cabins are on the screen in every frame). Then `python3 cablecar_fx.py --build` fills the frames
in between by optical flow and writes render/cablecar/0001.png ... 0180.png; cablecar_fx.frame() upscales to
1920x1080 and adds the VFX. (The film's frames were made as two 2-thread runs side by side: --frames 1-180 --step 4
and --frames 3-179 --step 4, about 14 s a frame each.)"""
import os, sys, math, json, time
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
import bpy, bmesh
from mathutils import Vector, Matrix

V = os.path.dirname(os.path.abspath(__file__)) + "/"
def arg(k, d): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SAMPLES = int(arg("--samples", 8)); PCT = int(arg("--pct", 50)); THREADS = int(arg("--threads", 2))
FRAMES = arg("--frames", "1-180"); STILL = arg("--still", "")
OUT = os.path.abspath(arg("--out", V + "render/cablecar/raw")) + "/"
NOTREES, NOMIST = "--no-trees" in sys.argv, "--no-mist" in sys.argv          # for timing tests only
os.makedirs(OUT, exist_ok=True)
NF, FPS, W, H = 180, 30, 1920, 1080
LENS, SENSOR = float(arg("--lens", 35)), 36.0; FPX = LENS / SENSOR * W

# ------------------------------------------------------------------ the ropeway, in plan (metres; X east, Y north)
A = np.array([350.0, -1100.0]); D = np.array([-0.16, 1.0]); D /= np.linalg.norm(D); P = np.array([D[1], -D[0]])   # P: right of the line
LH = math.atan2(D[0], D[1])                 # the line's heading (from +Y towards +X)
TOWERS = [(0, 180, 14), (900, 330, 36), (2150, 520, 42), (3100, 760, 40), (4000, 1080, 36), (4700, 1250, 14)]    # (s, ground, height)
SIDE = int(arg("--side", -1))     # the drone flies on this side of the line: -1 left (looking across it to the right)
OFF = (3.2 * SIDE, -3.2 * SIDE)   # the line going up runs on the drone's side, the line coming down beyond it
SAG = .022
HANG = 3.9                 # from the rope down to the cabin's centre
GAP = 120.0                # metres between cabins on a line
MIST_Z, HAZE_Z = (208, 230, 254, 282), ()         # heights of the mist sheets in the valley and among the far ranges


def zc(s):
    """Height of the ropes at distance s along the line: straight spans between the towers' sheaves, with sag."""
    s = np.atleast_1d(np.asarray(s, float)); z = np.full(s.shape, np.nan)
    for (s0, g0, h0), (s1, g1, h1) in zip(TOWERS, TOWERS[1:]):
        m = (s >= s0) & (s <= s1); u = (s[m] - s0) / (s1 - s0)
        z[m] = g0 + h0 + (g1 + h1 - g0 - h0) * u - 4 * SAG * (s1 - s0) * u * (1 - u)
    return z


def rope(s, line):
    xy = A + s * D + OFF[line] * P; return Vector((xy[0], xy[1], float(zc(s)[0])))


# the ground right under the line: a valley under the cabins in this shot, knolls under the towers, up to the summit
GP = [(-1500, 160), (-900, 165), (0, 180), (450, 255), (900, 330), (1150, 268), (1400, 222), (1700, 205), (1900, 252),
      (2050, 432), (2150, 520), (2320, 502), (2600, 470), (2900, 618), (3100, 760), (3500, 890), (4000, 1080),
      (4400, 1190), (4700, 1250), (5000, 1295), (5400, 1240), (6200, 980), (7000, 600), (8000, 300)]
gprof = PchipInterpolator(*zip(*GP), extrapolate=False)

# ------------------------------------------------------------------ the shot: the near cabin climbs, the drone follows
S0, VEL = 1680.0, 5.5                       # where the near cabin is at the first frame, and its speed (m/s)
TH0, TH1 = math.radians(float(arg("--th0", 56))), math.radians(float(arg("--th1", 42)))   # the drone, round from behind the cabin
RAD = float(arg("--rad", 24)); DZ0, DZ1 = float(arg("--dz0", 3.6)), float(arg("--dz1", 4.6))
SCREEN = (0.69 * W, float(arg("--sy", .6)) * H)        # where the cabin's centre sits on the screen


def ease(u): u = min(1.0, max(0.0, u)); return .5 - .5 * math.cos(math.pi * u)


def shot(f):
    """Camera position, heading, pitch and the near cabin's grip point at frame f (1-based)."""
    t = (f - 1) / FPS; u = ease(t / ((NF - 1) / FPS))
    sg = S0 + VEL * t; G = rope(sg, 0); K = G - Vector((0, 0, HANG))
    th = TH0 + (TH1 - TH0) * u
    d3, p3 = Vector((D[0], D[1], 0)), Vector((P[0], P[1], 0))
    C = K + RAD * (-math.cos(th) * d3 + SIDE * math.sin(th) * p3) + Vector((0, 0, DZ0 + (DZ1 - DZ0) * u))
    v = (K - C).normalized(); hk = math.atan2(v.x, v.y); pk = math.asin(v.z)
    hd = hk - math.atan((SCREEN[0] - W / 2) / FPX); pt = pk + math.atan((SCREEN[1] - H / 2) / FPX)
    return C, hd, pt, sg, G, K


CM, VH = shot(NF // 2)[0], shot(NF // 2)[1]          # the drone and its heading in the middle of the move
# the morning sun: SUN_REL degrees right of the middle view, SUN_EL above the horizon
SUN_AZ = VH + math.radians(float(arg("--sun-rel", 120))); SUN_EL = math.radians(float(arg("--sun-el", 34)))
SUN = Vector((math.sin(SUN_AZ) * math.cos(SUN_EL), math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))

# ------------------------------------------------------------------ terrain
X0, X1, Y0, Y1, STEP = -6000.0, 21500.0, -2500.0, 22000.0, 25.0
xs = np.arange(X0, X1 + 1, STEP); ys = np.arange(Y0, Y1 + 1, STEP); NX, NY = len(xs), len(ys)
XX, YY = np.meshgrid(xs, ys)


def field(sig_m, seed):
    g = np.random.default_rng(seed).standard_normal((NY, NX)); F = np.fft.rfft2(g)
    ky = np.fft.fftfreq(NY)[:, None]; kx = np.fft.rfftfreq(NX)[None, :]; s = sig_m / STEP
    F *= np.exp(-2 * (np.pi * s) ** 2 * (kx ** 2 + ky ** 2)); f = np.fft.irfft2(F, s=(NY, NX)); return f / f.std()


def streaks(su, sv, ang, seed):
    """Noise drawn out along one direction (for mist)."""
    g = np.random.default_rng(seed).standard_normal((NY, NX)); F = np.fft.rfft2(g)
    ky = np.fft.fftfreq(NY)[:, None]; kx = np.fft.rfftfreq(NX)[None, :]; c, s_ = math.cos(ang), math.sin(ang)
    ku, kv = c * kx + s_ * ky, -s_ * kx + c * ky
    F *= np.exp(-2 * np.pi ** 2 * ((su / STEP * ku) ** 2 + (sv / STEP * kv) ** 2)); f = np.fft.irfft2(F, s=(NY, NX)); return f / f.std()


def sstep(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


def heights():
    """The land, laid out for this shot: the spur the ropeway climbs, the summit, a long ridge that falls from the summit
    across the view, a misty valley below, and four ranges of far ridges fading into the haze."""
    n1, n2, n3, n4 = field(1800, 1), field(700, 2), field(260, 3), field(90, 4)
    r1, r2, r3 = 1 - np.abs(field(900, 5)), 1 - np.abs(field(380, 6)), 1 - np.abs(field(150, 7))
    rel = np.stack([XX - A[0], YY - A[1]], -1); s = rel @ D; q = rel @ P
    R = np.hypot(XX - CM.x, YY - CM.y); az = np.degrees(np.arctan2(XX - CM.x, YY - CM.y) - VH)   # round the drone
    az = (az + 180) % 360 - 180
    base = 165 + 22 * n1 + 12 * n2 + 6 * n3 + 100 * sstep(.3, 1, r2) * sstep(-.5, .7, n2) + 38 * sstep(.4, 1, r3)   # the valley floor, low hills
    parts = []                                                                                # each: height above the floor
    g = np.nan_to_num(gprof(np.clip(s, -1500, 8000)), nan=200.0); w = 300 + .5 * np.maximum(g - 160, 0)
    parts.append(np.maximum(g - base, 0) * np.exp(-(q / w) ** 2))                          # the spur under the line, the summit
    a_pk = math.degrees(LH - VH)                                                             # the long ridge from the summit
    ra = [a_pk + x for x in (-40, -25, -13, 0, 8, 16, 24, 32, 40, 48, 60)]
    Rs = np.interp(az, ra, [4200, 3700, 3400, 3300, 3400, 3650, 3950, 4300, 4700, 5100, 5600])
    hs = np.interp(az, ra, [700, 1000, 1200, 1290, 1080, 860, 650, 460, 300, 190, 160])
    Rs = Rs + 220 * np.sin(az / 9.0 + .7) + 110 * np.sin(az / 3.1)
    parts.append((hs - 160) * (.86 + .14 * r1) * np.exp(-(np.abs(R - Rs) / 950) ** 1.8))
    for a0, r0, h0, w0 in ((24, 1650, 215, 520), (40, 2500, 175, 700), (6, 2900, 150, 650), (31, 4600, 230, 900)):
        hx, hy = CM.x + r0 * math.sin(VH + math.radians(a0)), CM.y + r0 * math.cos(VH + math.radians(a0))
        rr = np.hypot(XX - hx, YY - hy) / w0 * (1 + .25 * n3)
        parts.append(h0 * (.55 + .45 * r2) * np.exp(-rr ** 1.6))                                # forested hills in the valley
    for k, (R0, H0, Wd, wig, ph) in enumerate(((7600, 640, 1300, 500, .3), (10900, 940, 1700, 700, 1.9),
                                               (14800, 1300, 2100, 800, 3.1), (19600, 1760, 2600, 900, 4.4))):
        Rk = R0 + wig * np.sin(az / (7 + 2 * k) + ph) + .4 * wig * np.sin(az / 2.6 + 2 * ph)
        hk = H0 * (1 + .15 * np.sin(az / (5.5 + k) + 2.3 * ph) + .05 * np.sin(az / 2.2 + ph)) * (.86 + .14 * r1)
        d = R - Rk
        if k == 3: d = np.minimum(d, 0)                                                      # the last range: a plateau behind
        parts.append((hk - 160) * np.exp(-(np.abs(d) / Wd) ** 2.1))
    Hm = base + sum(np.maximum(p, 0) ** 6 for p in parts) ** (1 / 6)                       # a soft maximum
    up = np.clip((Hm - 200) / 700, 0, 1)                                                       # rougher higher up
    Hn = Hm + up * (70 * n2 + 34 * n3 + 12 * n4 + 90 * (r2 - .4) + 36 * (r3 - .4)) + (1 - up) * (6 * n3 + 4 * n4)
    Hn = 120 + np.logaddexp(0, (Hn - 120) / 25) * 25                                            # a soft valley floor
    # keep the ropeway clear: under the ropes the ground stays well below them, and level at each tower
    rz = np.nan_to_num(zc(np.clip(s, 0, 4700)), nan=1e4); corr = np.exp(-(q / 70) ** 2) * (s > -50) * (s < 4750)
    clr = np.full(s.shape, 58.0)
    for st, gt, ht in TOWERS: clr -= (58 - (ht - 4)) * np.exp(-((s - st) / 120) ** 2)
    Hn = np.minimum(Hn, rz - np.maximum(clr, 8) + (1 - corr) * 1e4)
    for st, gt, ht in TOWERS:
        txy = A + st * D; wt = np.exp(-(np.hypot(XX - txy[0], YY - txy[1]) / 40) ** 2); Hn = (1 - wt) * Hn + wt * gt
    return Hn, s, q, R


def terrain_mesh(Hf):
    co = np.stack([XX, YY, Hf], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(NX * NY).reshape(NY, NX); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("terrain"); me.vertices.add(len(co)); me.vertices.foreach_set("co", co.ravel())
    me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32))
    me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", (np.arange(len(q)) * 4).astype(np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(q), bool)); me.update()
    return me


def in_view(px, py, pz, margin=1.15):
    """Which points the drone sees at some moment of the move (for where trees are needed)."""
    seen = np.zeros(px.shape, bool)
    for f in (1, 30, 60, 90, 120, 150, 180):
        C, hd, pt, *_ = shot(f)
        fw = np.array([math.sin(hd) * math.cos(pt), math.cos(hd) * math.cos(pt), math.sin(pt)])
        rt = np.array([math.cos(hd), -math.sin(hd), 0.0]); upv = np.cross(rt, fw)
        dx, dy, dz = px - C.x, py - C.y, pz - C.z
        z = dx * fw[0] + dy * fw[1] + dz * fw[2]; x = dx * rt[0] + dy * rt[1]; y = dx * upv[0] + dy * upv[1] + dz * upv[2]
        zz = np.maximum(z, 1e-3)
        seen |= (z > 1) & (np.abs(x / zz) < margin * W / 2 / FPX) & (np.abs(y / zz) < margin * H / 2 / FPX)
    return seen


# ------------------------------------------------------------------ shader helpers
def inp(n, name, kind=None):
    for s in n.inputs:
        if s.name == name and (kind is None or s.type == kind): return s
    raise KeyError(name)


def new(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if hasattr(n, k) and k not in n.inputs.keys(): setattr(n, k, v)
        else: inp(n, k).default_value = v
    return n


def link(nt, a, b): nt.links.new(a, b)


def math_(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: link(nt, x, n.inputs[i])
    return n.outputs[0]


def maprange(nt, x, a, b, c=0.0, d=1.0, smooth=False):
    n = nt.nodes.new("ShaderNodeMapRange"); n.clamp = True
    if smooth: n.interpolation_type = "SMOOTHSTEP"
    link(nt, x, n.inputs["Value"]); n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
    n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d; return n.outputs[0]


def mixcol(nt, fac, a, b, blend="MIX"):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = blend
    if isinstance(fac, (int, float)): n.inputs["Factor"].default_value = fac
    else: link(nt, fac, n.inputs["Factor"])
    for s, x in ((inp(n, "A", "RGBA"), a), (inp(n, "B", "RGBA"), b)):
        if isinstance(x, tuple): s.default_value = x + (1.0,) if len(x) == 3 else x
        else: link(nt, x, s)
    return [o for o in n.outputs if o.type == "RGBA"][0]


def sky_node(nt):
    s = nt.nodes.new("ShaderNodeTexSky"); s.sky_type = "MULTIPLE_SCATTERING"; s.sun_disc = False
    s.sun_elevation, s.sun_rotation = SUN_EL, SUN_AZ; s.altitude = 500.0
    s.air_density, s.aerosol_density, s.ozone_density = 1.0, float(arg("--aerosol", .7)), 1.0
    return s


SKY_K = float(arg("--sky", .13))          # the sky's strength (it lights the scene with the sun lamp)
HAZE_D = float(arg("--haze", 12000))      # metres at which the air hides 63% of a ridge


def haze_group():
    """Aerial perspective: with distance a surface fades into the colour of the sky behind it."""
    g = bpy.data.node_groups.new("Haze", "ShaderNodeTree")
    g.interface.new_socket(name="Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket(name="Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    geo = g.nodes.new("ShaderNodeNewGeometry"); cd = g.nodes.new("ShaderNodeCameraData")
    neg = g.nodes.new("ShaderNodeVectorMath"); neg.operation = "SCALE"; link(g, geo.outputs["Incoming"], neg.inputs[0]); neg.inputs["Scale"].default_value = -1
    sep = g.nodes.new("ShaderNodeSeparateXYZ"); link(g, neg.outputs[0], sep.inputs[0])
    cz = math_(g, "MAXIMUM", sep.outputs[2], float(arg("--haze-el", .1)))
    cmb = g.nodes.new("ShaderNodeCombineXYZ"); link(g, sep.outputs[0], cmb.inputs[0]); link(g, sep.outputs[1], cmb.inputs[1]); link(g, cz, cmb.inputs[2])
    nrm = g.nodes.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; link(g, cmb.outputs[0], nrm.inputs[0])
    em = g.nodes.new("ShaderNodeEmission")
    if "--flat-haze" in sys.argv: em.inputs["Color"].default_value = (2.5, 3.0, 3.8, 1)
    else: sk = sky_node(g); link(g, nrm.outputs[0], sk.inputs[0]); link(g, sk.outputs[0], em.inputs["Color"]); em.inputs["Strength"].default_value = SKY_K * float(arg("--haze-k", .92))
    ex = math_(g, "DIVIDE", cd.outputs["View Distance"], HAZE_D); ex = math_(g, "MULTIPLY", ex, -1.0); ex = math_(g, "EXPONENT", ex)
    fac = math_(g, "SUBTRACT", 1.0, ex, clamp=True)
    mx = g.nodes.new("ShaderNodeMixShader"); link(g, fac, mx.inputs[0]); link(g, gi.outputs[0], mx.inputs[1]); link(g, em.outputs[0], mx.inputs[2])
    link(g, mx.outputs[0], go.inputs[0]); return g


HAZE = None


def material(name, build, haze=True):
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear()
    m.cycles.emission_sampling = "NONE"          # the haze and the mist glow for the camera; they light nothing
    out = nt.nodes.new("ShaderNodeOutputMaterial"); sh = build(nt)
    if haze:
        hg = nt.nodes.new("ShaderNodeGroup"); hg.node_tree = HAZE; link(nt, sh, hg.inputs[0]); sh = hg.outputs[0]
    link(nt, sh, out.inputs["Surface"]); return m


def principled(nt, col, rough=.5, metal=0.0, **kw):
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if isinstance(col, tuple): p.inputs["Base Color"].default_value = col + (1.0,)
    else: link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough; p.inputs["Metallic"].default_value = metal
    for k, v in kw.items():
        s = p.inputs[k]
        if isinstance(v, (int, float, tuple)): s.default_value = v
        else: link(nt, v, s)
    return p


def float_image(name, arr):
    """A float RGBA image (height, width, 4) held in memory, for the shaders to look up."""
    h, w = arr.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"; im.pixels.foreach_set(arr.astype(np.float32).ravel())
    return im


def grid_uv(nt):
    """Texture coordinates of the terrain grid for a shading point (from its world position)."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    m = nt.nodes.new("ShaderNodeMapping"); m.vector_type = "POINT"; link(nt, geo.outputs["Position"], m.inputs["Vector"])
    sx, sy = 1 / (NX * STEP), 1 / (NY * STEP)
    m.inputs["Scale"].default_value = (sx, sy, 0)
    m.inputs["Location"].default_value = (-X0 * sx + .5 / NX, -Y0 * sy + .5 / NY, 0)
    return m.outputs[0]


# ------------------------------------------------------------------ geometry helpers (bmesh)
def strut(bm, p0, p1, r, segs=6):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    if L < 1e-6: return
    q = d.normalized().to_track_quat("Z", "Y")
    M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=L, matrix=M)


def box(bm, c, size, M=Matrix()):
    m = M @ Matrix.Translation(c) @ Matrix.Diagonal((size[0], size[1], size[2], 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def obj(name, bm, mats, coll=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o


def smooth(o):
    o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool)); o.data.update()


def tower_obj(i, st, gt, ht, mat):
    """A lattice steel tower: four tapered legs, rings and cross-bracing, a crossarm with the two sheave trains."""
    bm = bmesh.new(); top = ht - .55; b0, b1 = 3.0, .9
    def corner(z, sx, sy): b = b0 + (b1 - b0) * z / top; return (sx * b, sy * b, z)
    C4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for sx, sy in C4: strut(bm, corner(-2, sx, sy), corner(top, sx, sy), .16, 8)
    lv = np.linspace(0, top, max(5, int(top / 4.0)) + 1)
    for z0, z1 in zip(lv[:-1], lv[1:]):
        for k in range(4):
            a, b = C4[k], C4[(k + 1) % 4]
            strut(bm, corner(z1, *a), corner(z1, *b), .07)
            strut(bm, corner(z0, *a), corner(z1, *b), .05); strut(bm, corner(z0, *b), corner(z1, *a), .05)
    box(bm, (0, 0, top + .2), (9.0, .55, .5))                                  # the crossarm
    for x in (OFF[0], OFF[1]):                                                 # the sheave trains under each rope
        box(bm, (x, 0, ht - .42), (.36, 3.4, .26))
        for j in range(6):
            yy = -1.4 + j * .56
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=.19, radius2=.19, depth=.1,
                                  matrix=Matrix.Translation((x, yy, ht - .2)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    o = obj("tower%d" % i, bm, [mat]); xy = A + st * D
    o.location = (xy[0], xy[1], gt - .3); o.rotation_euler = (0, 0, -LH); return o


def station_obj(i, st, gt, mat, roofmat):
    bm = bmesh.new(); box(bm, (0, 0, 4), (16, 26, 8)); o = obj("station%d" % i, bm, [mat])
    bm = bmesh.new(); box(bm, (0, 0, 8.6), (18, 28, 1.2)); r = obj("station_roof%d" % i, bm, [roofmat])
    xy = A + st * D
    for x in (o, r): x.location = (xy[0], xy[1], gt - .5); x.rotation_euler = (0, 0, -LH)
    return o


def rope_obj(line, mat):
    cu = bpy.data.curves.new("rope%d" % line, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .027; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY"); ss = np.arange(0, 4700.1, 2.5); sp.points.add(len(ss) - 1)
    for p, s in zip(sp.points, ss):
        v = rope(s, line); p.co = (v.x, v.y, v.z, 1)
    o = bpy.data.objects.new("rope%d" % line, cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(mat); return o


def cabin_parts(paint, metal, coll):
    """One gondola, built at the grip (origin, on the rope; +Y along the line, +X away from the other line): a saffron
    cabin with a band of tinted windows all round, a grey roof unit, the C-shaped hanger arm and the grip."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 2.0; v.co.y *= 2.15; v.co.z *= 2.3
        if v.co.z < 0: v.co.x *= .9; v.co.y *= .93            # a little narrower at the floor
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.36, segments=7, profile=.55, affect="EDGES", clamp_overlap=True)
    for v in bm.verts: v.co.z -= HANG
    o = obj("cabin", bm, [paint], coll); smooth(o)
    bm = bmesh.new(); top = -HANG + 1.15
    box(bm, (0, 0, top + .14), (1.5, 1.7, .28))                                # the roof unit
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.09, segments=3, affect="EDGES", clamp_overlap=True)
    box(bm, (0, 0, top + .33), (.42, .7, .14))                                 # the hanger's foot
    z0, z1 = top + .3, -.42                                                    # the arm: a gentle bow out from the roof to the grip
    pts = [Vector((.36 * math.sin(math.pi * k / 16) ** 1.15, 0, z0 + (z1 - z0) * k / 16)) for k in range(17)]
    for a, b in zip(pts[:-1], pts[1:]):
        strut(bm, a, b, .075, 10); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=.075, matrix=Matrix.Translation(b))
    box(bm, (0, 0, -.27), (.3, .9, .3))                                        # the grip on the rope
    box(bm, (.12, 0, -.02), (.12, .5, .18))
    for yy in (-.36, 0, .36):                                                  # its rollers
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.1, radius2=.1, depth=.06,
                              matrix=Matrix.Translation((.2, yy, .02)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    o2 = obj("cabin_metal", bm, [metal], coll); smooth(o2)
    return o, o2


def cabin_paint_mat():
    def b(nt):
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); link(nt, tc.outputs["Object"], sep.inputs[0])
        z = math_(nt, "ADD", sep.outputs[2], HANG); ay = math_(nt, "ABSOLUTE", sep.outputs[1])
        geo = nt.nodes.new("ShaderNodeNewGeometry"); vt = nt.nodes.new("ShaderNodeVectorTransform")
        vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "OBJECT"; link(nt, geo.outputs["Normal"], vt.inputs[0])
        sn = nt.nodes.new("ShaderNodeSeparateXYZ"); link(nt, vt.outputs[0], sn.inputs[0])
        nx, ny = math_(nt, "ABSOLUTE", sn.outputs[0]), math_(nt, "ABSOLUTE", sn.outputs[1])
        corner = maprange(nt, math_(nt, "MINIMUM", nx, ny), .30, .40)                 # the rounded corners stay painted
        band = math_(nt, "MULTIPLY", maprange(nt, z, -.30, -.26), maprange(nt, z, .84, .88, 1, 0))
        glass = math_(nt, "MULTIPLY", band, math_(nt, "SUBTRACT", 1.0, corner))
        trim = math_(nt, "MAXIMUM", math_(nt, "MULTIPLY", maprange(nt, z, -.39, -.36), maprange(nt, z, -.26, -.23, 1, 0)),
                     math_(nt, "MULTIPLY", maprange(nt, z, .86, .89), maprange(nt, z, .95, .98, 1, 0)))
        seam = math_(nt, "MULTIPLY", maprange(nt, nx, .85, .95), maprange(nt, ay, .016, .028, 1, 0))   # the doors' meeting line
        stripe = math_(nt, "MULTIPLY", maprange(nt, z, -.66, -.64), maprange(nt, z, -.57, -.55, 1, 0))
        floor = maprange(nt, z, -1.02, -.98, 1, 0); roof = maprange(nt, z, 1.0, 1.04)
        col = mixcol(nt, stripe, (.92, .26, .02), (.85, .83, .79))
        col = mixcol(nt, math_(nt, "MAXIMUM", floor, roof), col, (.30, .31, .32))
        col = mixcol(nt, math_(nt, "MAXIMUM", trim, seam), col, (.02, .02, .022))
        paint = principled(nt, col, .3, 0.0, **{"Coat Weight": .8, "Coat Roughness": .05})
        gl = principled(nt, (.010, .015, .018), .03, 0.0, **{"Specular IOR Level": .8, "Coat Weight": .4})
        mx = nt.nodes.new("ShaderNodeMixShader"); link(nt, glass, mx.inputs[0]); link(nt, paint.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
        return mx.outputs[0]
    return material("cabin_paint", b)


def plane_obj(name, z, x0, x1, y0, y1, mat):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5)
    o = obj(name, bm, [mat]); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, z); o.scale = (x1 - x0, y1 - y0, 1)
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; o.visible_transmission = False
    return o


def mist_mat(name, img, chan, col=(.93, .93, .92), near=150.0):
    """A thin sheet of mist whose density was worked out on the terrain grid (deep over valleys, thinning out where the
    ground comes up to it, so it never shows a hard line on a slope), fading out near the camera."""
    def b(nt):
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Linear"; tx.extension = "EXTEND"
        link(nt, grid_uv(nt), tx.inputs["Vector"])
        sp = nt.nodes.new("ShaderNodeSeparateColor"); link(nt, tx.outputs["Color"], sp.inputs[0])
        d = sp.outputs[chan] if chan < 3 else tx.outputs["Alpha"]
        cd = nt.nodes.new("ShaderNodeCameraData"); d = math_(nt, "MULTIPLY", d, maprange(nt, cd.outputs["View Distance"], near, near * 2.5))
        c = mixcol(nt, maprange(nt, d, 0, .16), (.62, .68, .76), col)
        return glow(nt, c, d, MIST_K)
    return material(name, b)


MIST_K = float(arg("--mist-k", 1.5))


def glow(nt, col, alpha, k):
    """A self-lit sheet: white mist or cloud in sunlight, as bright as a lit white surface, seen through by 1 - alpha."""
    em = nt.nodes.new("ShaderNodeEmission"); link(nt, col, em.inputs["Color"]); em.inputs["Strength"].default_value = k
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader"); link(nt, alpha, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def cloud_mat(name, scale, lo, hi, dens, seed):
    def b(nt):
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nz = new(nt, "ShaderNodeTexNoise", Scale=scale, Detail=5.0, Roughness=.58, Distortion=.4)
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed * 17.0, seed * 31.0, 0)
        mp.inputs["Scale"].default_value = (1.0, 1.7, 1.0); link(nt, geo.outputs["Position"], mp.inputs["Vector"])
        link(nt, mp.outputs[0], nz.inputs["Vector"])
        d = maprange(nt, nz.outputs["Fac"], lo, hi, 0, dens, True)
        c = mixcol(nt, maprange(nt, nz.outputs["Fac"], lo, hi), (.6, .64, .72), (.98, .96, .93))
        return glow(nt, c, d, MIST_K * 1.1)
    return material(name, b, haze=False)


# ------------------------------------------------------------------ the forest: instanced crowns on the terrain
def tree_protos(coll, mat):
    """Five broadleaf evergreen shapes: crowns built from many leafy lobes on a trunk."""
    r = np.random.default_rng(11); out = []
    specs = [(14, 6.0, .62, 14, 9), (23, 7.0, .48, 16, 17), (10, 4.6, .78, 10, 6), (6.5, 3.2, .85, 7, 3.5), (12, 3.8, 1.25, 10, 7)]
    for k, (hc, rc, fl, nl, trunk) in enumerate(specs):
        bm = bmesh.new()
        for j in range(nl):
            u = r.uniform(-1, 1, 3); u /= max(np.linalg.norm(u), 1e-6); u *= r.uniform(.45, 1.0) ** .5
            c = Vector((u[0] * rc * .72, u[1] * rc * .72, hc + u[2] * rc * fl * .7))
            rl = rc * r.uniform(.36, .55) * (1.15 if j == 0 else 1.0)
            if j == 0: c = Vector((0, 0, hc + rc * fl * .2))
            bmesh.ops.create_icosphere(bm, subdivisions=int(arg("--tree-sub", 1)), radius=rl, matrix=Matrix.Translation(c) @ Matrix.Diagonal((1, 1, .8, 1)))
        for v in bm.verts:                                          # lumpy, leafy surfaces
            n = math.sin(v.co.x * 1.7 + k) * math.cos(v.co.y * 1.5 + 2 * k) * math.sin(v.co.z * 1.3 + k)
            v.co += v.normal * .45 * n
        strut(bm, (0, 0, -1.5), (0, 0, trunk + 1), .35 + .02 * hc, 6)
        o = obj("tree%d" % k, bm, [mat], coll); smooth(o); out.append(o)
    return out


def forest_nodes(coll, seed=3):
    g = bpy.data.node_groups.new("Forest", "GeometryNodeTree")
    g.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    dist = g.nodes.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "POISSON"
    link(g, gi.outputs[0], dist.inputs["Mesh"]); dist.inputs["Distance Min"].default_value = float(arg("--tree-gap", 4.4))
    dist.inputs["Density Max"].default_value = .08; dist.inputs["Seed"].default_value = seed
    na = g.nodes.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"; na.inputs["Name"].default_value = "forest"
    link(g, na.outputs["Attribute"], dist.inputs["Density Factor"])
    ci = g.nodes.new("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    io = g.nodes.new("GeometryNodeInstanceOnPoints"); link(g, dist.outputs["Points"], io.inputs["Points"])
    link(g, ci.outputs[0], io.inputs["Instance"]); io.inputs["Pick Instance"].default_value = True
    ri = g.nodes.new("FunctionNodeRandomValue"); ri.data_type = "INT"; ri.inputs["Seed"].default_value = seed + 1
    [s for s in ri.inputs if s.name == "Max" and s.type == "INT"][0].default_value = 4
    link(g, [o for o in ri.outputs if o.type == "INT"][0], io.inputs["Instance Index"])
    rr = g.nodes.new("FunctionNodeRandomValue"); rr.data_type = "FLOAT_VECTOR"; rr.inputs["Seed"].default_value = seed + 2
    [s for s in rr.inputs if s.name == "Max" and s.type == "VECTOR"][0].default_value = (0, 0, 6.283)
    link(g, [o for o in rr.outputs if o.type == "VECTOR"][0], io.inputs["Rotation"])
    rs = g.nodes.new("FunctionNodeRandomValue"); rs.data_type = "FLOAT"; rs.inputs["Seed"].default_value = seed + 3
    [s for s in rs.inputs if s.name == "Min" and s.type == "VALUE"][0].default_value = .72
    [s for s in rs.inputs if s.name == "Max" and s.type == "VALUE"][0].default_value = 1.3
    link(g, [o for o in rs.outputs if o.type == "VALUE"][0], io.inputs["Scale"])
    j = g.nodes.new("GeometryNodeJoinGeometry"); link(g, gi.outputs[0], j.inputs[0]); link(g, io.outputs[0], j.inputs[0])
    link(g, j.outputs[0], go.inputs[0]); return g


# ------------------------------------------------------------------ build the scene
def build():
    global HAZE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    HAZE = haze_group()
    w = bpy.data.worlds.new("sky"); sc.world = w; nt = w.node_tree
    sk = sky_node(nt); link(nt, sk.outputs[0], nt.nodes["Background"].inputs["Color"]); nt.nodes["Background"].inputs["Strength"].default_value = SKY_K
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = float(arg("--sun", 4.8)); sun.data.angle = math.radians(.8); sun.data.color = (1.0, .9, .78)
    sun.rotation_euler = (-SUN).to_track_quat("-Z", "Y").to_euler()
    if "--no-sun-shadow" in sys.argv: sun.data.use_shadow = False
    if "--no-world-mis" in sys.argv: w.cycles.sampling_method = "NONE"

    t0 = time.time(); Hf, s_al, q_al, Rc = heights(); me = terrain_mesh(Hf)
    # land cover: closed evergreen forest, grassy tops on the high convex ground (the shola-grassland mosaic), rock on cliffs
    gy, gx = np.gradient(Hf, STEP); slope = np.hypot(gx, gy)
    lap = gaussian_filter(Hf, 4) - gaussian_filter(Hf, 12)                  # > 0 on crests and knolls, < 0 in folds
    v1, v2, v3 = field(300, 21), field(120, 22), field(1200, 23)
    grass = sstep(1020, 1180, Hf + 140 * np.clip(lap / 25, -1, 1) + 60 * v1) * sstep(-.2, .5, v1 + .6)
    grass = np.maximum(grass, sstep(.9, 1.3, slope) * sstep(600, 900, Hf) * .6)
    rock = sstep(.95, 1.4, slope) * sstep(-.1, .6, v2) * .7
    fc = np.array([[.014, .041, .010], [.026, .066, .015], [.046, .086, .019], [.072, .106, .024]])
    tt = np.clip(.5 + .28 * v1 + .18 * v2 + .2 * v3 + .25 * np.clip(lap / 20, -1, 1), 0, .999) * 3
    i0 = tt.astype(int); fr = (tt - i0)[..., None]; col = fc[i0] * (1 - fr) + fc[np.minimum(i0 + 1, 3)] * fr
    gcol = np.array([.13, .14, .045]) * (1 - .4 * sstep(-.5, 1, v2))[..., None] + np.array([.2, .16, .07]) * (.4 * sstep(-.5, 1, v2))[..., None]
    col = col * (1 - grass[..., None]) + gcol * grass[..., None]
    col = col * (1 - rock[..., None]) + np.array([.085, .08, .068]) * rock[..., None]
    seen = in_view(XX, YY, Hf).astype(float)
    seen = gaussian_filter(seen, 2) > .02
    TR = float(arg("--tree-r", 3600))
    dens = seen * sstep(TR, TR - 250, Rc) * (1 - .45 * sstep(2300, 3400, Rc)) * (1 - grass) * (1 - rock) * (Hf < 1250)
    forest = (1 - grass) * (1 - rock)
    col *= (1 - .42 * forest - .3 * gaussian_filter(dens.astype(float), 1.5))[..., None]   # canopy in shade, darker under trees
    ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.concatenate([col, np.ones(col.shape[:2] + (1,))], -1).astype(np.float32).ravel())
    # trees where the drone can see them, within 2.8 km
    for st, gt, ht in TOWERS:
        txy = A + st * D; dens *= 1 - np.exp(-(np.hypot(XX - txy[0], YY - txy[1]) / 20) ** 4)
        dens *= 1 - np.exp(-(q_al / 14) ** 4 - ((s_al - st) / 160) ** 4)
    if NOTREES: dens[:] = 0
    at = me.attributes.new("forest", "FLOAT", "POINT"); at.data.foreach_set("value", dens.ravel().astype(np.float32))
    print("terrain %dx%d in %.1fs; forest %.1f km2" % (NX, NY, time.time() - t0, dens.sum() * STEP * STEP / 1e6), flush=True)

    def terrain_shader(nt):
        av = nt.nodes.new("ShaderNodeAttribute"); av.attribute_name = "col"
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = new(nt, "ShaderNodeTexNoise", Scale=.05, Detail=2.0, Roughness=.6); link(nt, tc.outputs["Object"], nz.inputs["Vector"])
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.feature = "F1"
        vo.inputs["Scale"].default_value = .11; vo.inputs["Randomness"].default_value = .9; link(nt, tc.outputs["Object"], vo.inputs["Vector"])
        crown = maprange(nt, vo.outputs["Distance"], .15, .75, 1, 0, True)
        shade = math_(nt, "MULTIPLY", crown, maprange(nt, nz.outputs["Fac"], .3, .7, .75, 1.15))
        col = mixcol(nt, math_(nt, "ADD", math_(nt, "MULTIPLY", shade, .75), .25), (.0, .0, .0), av.outputs["Color"])
        bp = new(nt, "ShaderNodeBump", Strength=.6, Distance=4.0); link(nt, crown, bp.inputs["Height"])
        if "--simple" in sys.argv:
            d_ = nt.nodes.new("ShaderNodeBsdfDiffuse"); link(nt, av.outputs["Color"], d_.inputs["Color"]); return d_.outputs[0]
        return principled(nt, col, .85, 0.0, Normal=bp.outputs[0], **{"Specular IOR Level": .25}).outputs[0]
    me.materials.append(material("terrain", terrain_shader)); ter = bpy.data.objects.new("terrain", me); sc.collection.objects.link(ter)

    def tree_shader(nt):
        oi = nt.nodes.new("ShaderNodeObjectInfo"); tc = nt.nodes.new("ShaderNodeTexCoord")
        cr = nt.nodes.new("ShaderNodeValToRGB"); link(nt, oi.outputs["Random"], cr.inputs[0]); e = cr.color_ramp.elements
        e[0].position, e[0].color = .0, (.012, .036, .009, 1); e[1].position, e[1].color = 1.0, (.10, .115, .028, 1)
        for pos, c in ((.3, (.021, .054, .012)), (.62, (.036, .078, .016)), (.86, (.058, .095, .021)), (.95, (.085, .060, .028))):
            x = e.new(pos); x.color = c + (1,)
        nz = new(nt, "ShaderNodeTexNoise", Scale=.55, Detail=2.0, Roughness=.6); link(nt, tc.outputs["Object"], nz.inputs["Vector"])
        col = mixcol(nt, maprange(nt, nz.outputs["Fac"], .35, .7, .45, 0), cr.outputs[0], (.0, .0, .0), "MULTIPLY")
        col = mixcol(nt, .45, col, cr.outputs[0])
        bp = new(nt, "ShaderNodeBump", Strength=.85, Distance=.8); link(nt, nz.outputs["Fac"], bp.inputs["Height"])
        if "--simple" in sys.argv:
            d_ = nt.nodes.new("ShaderNodeBsdfDiffuse"); link(nt, cr.outputs[0], d_.inputs["Color"]); return d_.outputs[0]
        return principled(nt, col, .78, 0.0, Normal=bp.outputs[0], **{"Specular IOR Level": .35}).outputs[0]
    protos = bpy.data.collections.new("trees")          # not linked to the scene: only instanced
    tree_protos(protos, material("trees", tree_shader))
    mod = ter.modifiers.new("forest", "NODES"); mod.node_group = forest_nodes(protos)

    steel = material("steel", lambda nt: principled(nt, (.55, .57, .6), .42, .65).outputs[0])
    ropem = material("rope", lambda nt: principled(nt, (.07, .07, .075), .42, 1.0).outputs[0])
    conc = material("station", lambda nt: principled(nt, (.62, .6, .56), .7, 0.0).outputs[0])
    roofm = material("station_roof", lambda nt: principled(nt, (.45, .12, .05), .5, 0.0).outputs[0])
    for i, (st, gt, ht) in enumerate(TOWERS):
        if i in (0, len(TOWERS) - 1): station_obj(i, st, gt, conc, roofm)
        else: tower_obj(i, st, gt, ht, steel)
    for line in (0, 1): rope_obj(line, ropem)

    # the cabins: one built, every other an instance of it, all running at the ropeway's speed
    cab = bpy.data.collections.new("cabin")
    cabin_parts(cabin_paint_mat(), material("cabin_metal", lambda nt: principled(nt, (.32, .33, .35), .32, .85).outputs[0]), cab)
    PH1 = float(arg("--down", 88))                      # the first cabin coming down: this far ahead of ours at the start
    cabins = []
    for line, sgn, ph in ((0, 1, 0.0), (1, -1, PH1)):
        for k in range(-16, 30):
            s0 = S0 + ph + k * GAP
            if not (40 < s0 < 4660 and 40 < s0 + sgn * VEL * 6 < 4660): continue
            e = bpy.data.objects.new("gondola_%d_%d" % (line, k), None); e.instance_type = "COLLECTION"; e.instance_collection = cab
            sc.collection.objects.link(e); cabins.append((e, line, s0, sgn, k))

    # mist: sheets over the valleys, thicker where the valley is deeper below them; haze between the far ranges
    if not NOMIST:
        m1, m2, m3 = field(420, 31), field(160, 32), field(900, 33)
        lay = []
        for k, z in enumerate(MIST_Z):
            st = streaks(700, 180, .5 + .3 * k, 40 + k)
            nzk = .55 * st + .45 * m1 + .3 * m3 - .15 * k
            lay.append(sstep(.0, 1.5, nzk) * sstep(10, 85, z - Hf) * (.2 - .03 * k) * (.45 + .55 * sstep(700, 3000, Rc)))
        img1 = float_image("mist_valley", np.stack(lay, -1))
        far = []
        for k, z in enumerate(HAZE_Z):
            st = streaks(1400, 350, .4 + .5 * k, 50 + k)
            nzk = .6 * st + .5 * m3 + .2 * m1
            far.append(sstep(-.3, 1.0, nzk) * sstep(20, 120, z - Hf) * sstep(4500, 9000, Rc) * (.2 - .06 * k))
        far += [np.zeros_like(Hf)] * (4 - len(far))
        img2 = float_image("mist_far", np.stack(far, -1))
        for k, z in enumerate(MIST_Z):
            plane_obj("mist%d" % k, z, X0, X1, Y0, Y1, mist_mat("mist%d" % k, img1, k, near=160))
        for k, z in enumerate(HAZE_Z):
            plane_obj("haze%d" % k, z, X0, X1, Y0, Y1, mist_mat("haze%d" % k, img2, k, (.9, .92, .95), near=1500))
        plane_obj("clouds", 2700, -70000, 40000, -12000, 90000, cloud_mat("clouds", .00011, .5, .72, .92, 1.0))
        plane_obj("clouds_lo", 1950, -50000, 50000, -5000, 70000, cloud_mat("clouds_lo", .00026, .56, .7, .95, 3.0))
        plane_obj("clouds_hi", 6500, -120000, 70000, -20000, 160000, cloud_mat("clouds_hi", .00005, .56, .8, .5, 2.0))

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit = LENS, SENSOR, "HORIZONTAL"
    cam.data.clip_start, cam.data.clip_end = 1.0, 150000.0

    meta = {"fps": FPS, "frames": NF, "size": [W, H], "sun": [], "cabin": [], "grip": [], "cabin_px": [], "down": []}
    for f in range(1, NF + 1):
        C, hd, pt, sg, G, K = shot(f)
        cam.location = C; cam.rotation_euler = (math.pi / 2 + pt, 0, -hd)
        cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)
        t = (f - 1) / FPS
        for e, line, s0, sgn, k in cabins:
            ss = s0 + sgn * VEL * t
            e.location = rope(ss, line)
            sway = math.radians(1.2) * math.sin(2 * math.pi * t / 3.6 + k * 1.7 + line)
            pitch = math.radians(.6) * math.sin(2 * math.pi * t / 4.4 + k * .9)
            e.rotation_euler = (pitch, sway, -LH + (math.pi if OFF[line] < 0 else 0.0))
            e.keyframe_insert("location", frame=f); e.keyframe_insert("rotation_euler", frame=f)
        Rm = Matrix.Rotation(-hd, 3, "Z") @ Matrix.Rotation(math.pi / 2 + pt, 3, "X")
        def proj(v, point=True):
            d = Rm.transposed() @ ((v - C) if point else v)
            return None if d.z >= -1e-6 else [round(W / 2 + FPX * d.x / -d.z, 1), round(H / 2 - FPX * d.y / -d.z, 1)]
        meta["sun"].append(proj(SUN, False)); meta["cabin"].append(proj(K)); meta["grip"].append(proj(G))
        meta["cabin_px"].append(round(2.3 / (K - C).length * FPX, 1))
        dn = [proj(rope(s0 + sgn * VEL * t, line) - Vector((0, 0, HANG))) for e, line, s0, sgn, k in cabins if line == 1 and abs(s0 - S0 - VEL * t) < 400]
        meta["down"].append([p for p in dn if p and -50 < p[0] < W + 50 and -50 < p[1] < H + 50])
    for o in [cam] + [c[0] for c in cabins]:
        if o.animation_data and o.animation_data.action:
            for fc in getattr(o.animation_data.action, "fcurves", []):
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    sc.frame_start, sc.frame_end = 1, NF
    return sc, meta


def setup_render(sc):
    sc.render.engine = "CYCLES"; c = sc.cycles; c.device = "CPU"; c.samples = SAMPLES
    for pat in ("BLUE_NOISE", "AUTOMATIC"):
        try: c.sampling_pattern = pat; break
        except Exception: pass
    c.use_adaptive_sampling = "--no-adaptive" not in sys.argv; c.adaptive_threshold = float(arg("--adaptive", .035)); c.adaptive_min_samples = int(arg("--min-samples", 0))
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    try: c.denoising_prefilter = arg("--prefilter", "FAST"); c.denoising_quality = arg("--dq", "HIGH")
    except Exception: pass
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 3, int(arg("--diffuse", 0)), 1, 0, 0
    c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 3.0
    sc.render.use_persistent_data = True
    sc.render.threads_mode = "FIXED"; sc.render.threads = THREADS
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, PCT
    sc.render.fps = FPS; sc.render.use_motion_blur = "--no-blur" not in sys.argv; sc.render.motion_blur_shutter = .5
    if "--no-denoise" in sys.argv: c.use_denoising = False
    if "--fast-denoise" in sys.argv: c.denoising_prefilter = "FAST"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    try: sc.view_settings.look = arg("--look", "AgX - Punchy")
    except Exception: pass
    sc.view_settings.exposure = float(arg("--exposure", 0.0))


if __name__ == "__main__":
    t0 = time.time(); sc, meta = build(); setup_render(sc)
    json.dump(meta, open(OUT + "meta.json", "w"))
    print("built in %.1fs" % (time.time() - t0), flush=True)
    if STILL:
        for f in [int(x) for x in STILL.split(",")]:
            sc.frame_set(f); sc.render.filepath = OUT + "still_%04d.png" % f; t1 = time.time()
            bpy.ops.render.render(write_still=True); print("still %d: %.1fs" % (f, time.time() - t1), flush=True)
    else:
        a, b = (int(x) for x in FRAMES.split("-"))
        sc.frame_start, sc.frame_end = a, b; sc.frame_step = int(arg("--step", 2)); sc.render.filepath = OUT + "####"
        bpy.ops.render.render(animation=True)
    print("done in %.1fs" % (time.time() - t0))
