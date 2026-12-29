"""3D map of the Shivamogga Lok Sabha constituency, built from the website's own map (index.html, section #explore):
the same eight assembly-segment outlines, highways and rail line and the same colours, raised as solid blocks and lit in Cycles.
The website draws the map tilted (its y axis squashed); that tilt is undone here to get the flat plan.

Writes render/map/%04d.png (1920x1080, 12 s at 30 fps) and render/map/anchors.json: for every frame, where each
segment's label point lands on screen and how far the segment has risen / lit up (compose.py draws the Kannada or
English labels there, so the same render serves both films).
    python3 map3d.py [--samples 32] [--frames 1-360] [--still 1,120,300] [--pct 50]"""
import os, sys, re, math, json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

V = os.path.dirname(os.path.abspath(__file__)) + "/"
args = sys.argv[1:]
def arg(k, d): return args[args.index(k) + 1] if k in args else d
SAMPLES = int(arg("--samples", 6)); PCT = int(arg("--pct", 100))
N = 360                                  # 12 s
SQ = 0.64                                # the website's tilt: plan y = svg y / SQ
K = 0.01                                 # 1 px of the website map = 0.01 Blender units
HT = 0.36                                # block height
OUT = arg("--out", V + "render/map/").rstrip("/") + "/"   # --out: render somewhere else (a preview)

# ------------------------------------------------------------------ the website's map
html = open(V + "../index.html", encoding="utf-8").read()
svg = html[html.index('<svg class="lsm__svg"'): html.index("</svg>", html.index('<svg class="lsm__svg"'))]
NUM = r"(-?[\d.]+)[ ,](-?[\d.]+)"
segs = [(n, [(float(a), float(b)) for a, b in re.findall(NUM, d)])
        for n, d in re.findall(r'data-seg="(\w+)"[^>]*>\s*<g class="lsm__walls">.*?</g>\s*<path class="lsm__top" d="([^"]+)"', svg, re.S)]
assert len(segs) == 8, len(segs)
labels = {n: (float(x), float(y)) for n, x, y in re.findall(r'lsm__lab" data-seg="(\w+)" transform="translate\(([\d.]+) ([\d.]+)\)', svg)}
nh = [[(float(a), float(b)) for a, b in re.findall(NUM, d)] for d in re.findall(r'class="lsm__nh" d="([^"]+)"', svg)]
rail = [[(float(a), float(b)) for a, b in re.findall(NUM, d)] for d in re.findall(r'class="lsm__rail" d="([^"]+)"', svg)]
allp = [p for _, pts in segs for p in pts]
CX = (min(p[0] for p in allp) + max(p[0] for p in allp)) / 2
CY = (min(p[1] for p in allp) + max(p[1] for p in allp)) / 2 / SQ
def plan(x, y, z=0.0): return Vector(((x - CX) * K, -(y / SQ - CY) * K, z))

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.denoising_prefilter = "FAST"
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 0; sc.cycles.transparent_max_bounces = 3
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = 0.0


def lin(h):
    """website hex colour -> linear RGB"""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c) + (1,)


def node_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree


def hot_attr(nt):
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = "OBJECT"; a.attribute_name = "hot"; return a.outputs["Fac"]


def mix(nt, fac, c0, c1):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; nt.links.new(fac, m.inputs[0])
    m.inputs[6].default_value = c0; m.inputs[7].default_value = c1; return m.outputs[2]


def mathn(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    (nt.links.new(a, n.inputs[0]) if not isinstance(a, (int, float)) else n.inputs[0].__setattr__("default_value", a))
    if b is not None: (nt.links.new(b, n.inputs[1]) if not isinstance(b, (int, float)) else n.inputs[1].__setattr__("default_value", b))
    return n.outputs[0]


SAFF = lin("#e5731b"); HOT_TOP = lin("#f39a4f")
# top of a block: the website's dark brown, turning saffron (#f39a4f -> #d9620f) when lit
top_m, nt = node_mat("top"); b = nt.nodes["Principled BSDF"]; h = hot_attr(nt)
gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]; gsep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gen, gsep.inputs[0])
dark = mix(nt, gsep.outputs[1], lin("#2a221d"), lin("#3a2f28"))                       # website lsm-top: lighter to the north
diag = mathn(nt, "MULTIPLY", mathn(nt, "ADD", gsep.outputs[0], mathn(nt, "SUBTRACT", 1.0, gsep.outputs[1])), .5)
hotc = mix(nt, diag, HOT_TOP, lin("#d9620f"))                                          # website lsm-hot: #f39a4f to #d9620f
m3 = nt.nodes.new("ShaderNodeMix"); m3.data_type = "RGBA"; nt.links.new(h, m3.inputs[0]); nt.links.new(dark, m3.inputs[6]); nt.links.new(hotc, m3.inputs[7])
nt.links.new(m3.outputs[2], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = .48; b.inputs["Specular IOR Level"].default_value = .45
nt.links.new(hotc, b.inputs["Emission Color"])
nt.links.new(mathn(nt, "MULTIPLY", h, .5), b.inputs["Emission Strength"])
# sides: website wall colour hsl(25, 28%, 15%) -> hsl(24, 70%, 30%) when lit
wall_m, nt = node_mat("wall"); b = nt.nodes["Principled BSDF"]; h = hot_attr(nt)
nt.links.new(mix(nt, h, lin("#31251c"), lin("#82400f")), b.inputs["Base Color"])
b.inputs["Roughness"].default_value = .62
b.inputs["Emission Color"].default_value = lin("#b5500e"); nt.links.new(mathn(nt, "MULTIPLY", h, .35), b.inputs["Emission Strength"])
# outline along the top edge: website stroke rgba(255,214,180,.38) -> #ffd2a8 when lit
edge_m, nt = node_mat("edge"); nt.nodes.remove(nt.nodes["Principled BSDF"]); h = hot_attr(nt)
em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(mix(nt, h, lin("#8f7766"), lin("#ffd2a8")), em.inputs["Color"])
nt.links.new(mathn(nt, "ADD", mathn(nt, "MULTIPLY", h, 2.0), 1.4), em.inputs["Strength"])
nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])


def line_mat(name, col, strength, dash):
    m, nt = node_mat(name); nt.nodes.remove(nt.nodes["Principled BSDF"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = col; em.inputs["Strength"].default_value = strength
    out = em.outputs[0]
    if dash:   # dashed like the website's highways: bands along the curve length
        tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs[0])
        wv = mathn(nt, "SINE", mathn(nt, "MULTIPLY", sep.outputs[0], dash))
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(mathn(nt, "GREATER_THAN", wv, -.15), mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(out, mx.inputs[2])
        out = mx.outputs[0]
    nt.links.new(out, nt.nodes["Material Output"].inputs[0]); return m


nh_m = line_mat("nh", (1, 1, 1, 1), .9, 1.0); rail_m = line_mat("rail", lin("#78c4e6"), 1.6, 0)

# ground: the website section's radial background (#2b1d12 -> #15100c -> #0f0b08) with its faint dot grid and saffron glow
gr_m, nt = node_mat("ground"); b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .85
tc = nt.nodes.new("ShaderNodeTexCoord"); obc = tc.outputs["Object"]
vl = nt.nodes.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"; nt.links.new(obc, vl.inputs[0])
r = mathn(nt, "DIVIDE", vl.outputs["Value"], 9.0)
ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(r, ramp.inputs[0]); cr = ramp.color_ramp
cr.elements[0].position = 0; cr.elements[0].color = lin("#2f2014"); cr.elements[1].position = 1; cr.elements[1].color = (0, 0, 0, 1)
e = cr.elements.new(.55); e.color = lin("#15100c")
vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY"; nt.links.new(obc, vm.inputs[0]); vm.inputs[1].default_value = (3.85, 3.85, 0)
fr = nt.nodes.new("ShaderNodeVectorMath"); fr.operation = "FRACTION"; nt.links.new(vm.outputs[0], fr.inputs[0])
sb = nt.nodes.new("ShaderNodeVectorMath"); sb.operation = "SUBTRACT"; nt.links.new(fr.outputs[0], sb.inputs[0]); sb.inputs[1].default_value = (.5, .5, 0)
ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; nt.links.new(sb.outputs[0], ln.inputs[0])
dots = mathn(nt, "MULTIPLY", mathn(nt, "LESS_THAN", ln.outputs["Value"], .07), mathn(nt, "MAXIMUM", mathn(nt, "SUBTRACT", 1.0, mathn(nt, "MULTIPLY", r, 1.3)), 0.0))
col = nt.nodes.new("ShaderNodeMix"); col.data_type = "RGBA"; col.blend_type = "ADD"; nt.links.new(mathn(nt, "MULTIPLY", dots, .05), col.inputs[0])
nt.links.new(ramp.outputs[0], col.inputs[6]); col.inputs[7].default_value = (1, 1, 1, 1)
nt.links.new(col.outputs[2], b.inputs["Base Color"])
b.inputs["Emission Color"].default_value = SAFF
nt.links.new(mathn(nt, "MULTIPLY", mathn(nt, "POWER", mathn(nt, "MAXIMUM", mathn(nt, "SUBTRACT", 1.0, mathn(nt, "MULTIPLY", r, 1.6)), 0.0), 2.0), .055), b.inputs["Emission Strength"])
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0)); ground = bpy.context.active_object; ground.data.materials.append(gr_m)

# ------------------------------------------------------------------ the eight blocks
blocks, SEGP = {}, {}
for name, pts in segs:
    if pts[0] == pts[-1]: pts = pts[:-1]
    P = [plan(x, y) for x, y in pts]
    if sum((P[i].x * P[(i + 1) % len(P)].y - P[(i + 1) % len(P)].x * P[i].y) for i in range(len(P))) < 0: P = P[::-1]
    SEGP[name] = P[::3]
    n = len(P); verts = [(p.x, p.y, 0) for p in P] + [(p.x, p.y, HT) for p in P]
    faces = [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.materials.append(top_m); me.materials.append(wall_m)
    for k, poly in enumerate(me.polygons): poly.material_index = 0 if k == 0 else 1
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.modifiers.new("tri", "TRIANGULATE").quad_method = "BEAUTY"
    ob["hot"] = 0.0
    cu = bpy.data.curves.new(name + "_edge", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0055; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); sp.points.add(n - 1)
    for i, p in enumerate(P): sp.points[i].co = (p.x, p.y, HT + .002, 1)
    sp.use_cyclic_u = True
    eo = bpy.data.objects.new(name + "_edge", cu); eo.data.materials.append(edge_m); sc.collection.objects.link(eo); eo.parent = ob; eo["hot"] = 0.0
    blocks[name] = (ob, eo)


def curve_obj(name, pts, mat, radius, z):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius; cu.bevel_resolution = 1
    cu.use_fill_caps = True; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (x, y) in enumerate(pts): q = plan(x, y, z); sp.points[i].co = (q.x, q.y, q.z, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(mat); sc.collection.objects.link(o); return o


def dashed_uv(o):
    L = sum((Vector(o.data.splines[0].points[i + 1].co[:3]) - Vector(o.data.splines[0].points[i].co[:3])).length for i in range(len(o.data.splines[0].points) - 1))
    return L


roads = [curve_obj(f"nh{i}", p, nh_m, .0075, HT + .012) for i, p in enumerate(nh)]
rails = [curve_obj(f"rail{i}", p, rail_m, .0085, HT + .014) for i, p in enumerate(rail)]
for o in roads:   # dash length about 0.11 units whatever the road length
    o.material_slots[0].material = nh_m.copy(); nt = o.material_slots[0].material.node_tree
    L = dashed_uv(o)
    for n_ in nt.nodes:
        if n_.type == "MATH" and n_.operation == "MULTIPLY" and abs(n_.inputs[1].default_value - 1.0) < 1e-6: n_.inputs[1].default_value = 2 * math.pi * L / .11

# ------------------------------------------------------------------ light, world, camera
def sun(name, rot, strength, color, angle):
    l = bpy.data.lights.new(name, "SUN"); l.energy = strength; l.color = color; l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o); return o
sun("key", (48, 0, -38), 3.2, (1, .93, .84), 6)          # warm key from the front left: real cast shadows
sun("rim", (62, 0, 150), 1.6, (1, .62, .30), 4)          # saffron rim from behind, catches the top edges
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = lin("#1a120c"); w.node_tree.nodes["Background"].inputs[1].default_value = .35

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 35; cam.data.clip_end = 300

# ------------------------------------------------------------------ animation (all procedural, set frame by frame)
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x):
    x = clamp(x); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

ORDER = ["bhadravati", "shivamogga", "rural", "tirthahalli", "shikaripura", "sagar", "sorab", "byndoor"]   # rise: east to west
RISE = {n: 4 + 5 * i for i, n in enumerate(ORDER)}
TOUR = ["byndoor", "sagar", "sorab", "shikaripura", "rural", "bhadravati", "tirthahalli", "shivamogga"]   # each in turn: coast first, Shivamogga last
T0, TS = 90, 26                                          # the tour: one segment every 26 frames from frame 90
FIN = T0 + TS * len(TOUR)                                # 298: then all eight are lit together
LB = {n: plan(*labels[n]) for n in labels}
LBM = sum((LB[n] for n in ORDER), Vector()) / 8
DIST7 = [n for n in ORDER if n != "byndoor"]
mid7 = sum((LB[n] for n in DIST7), Vector()) / 7


def state(f):
    """rise (0-1+), hot (0-1) and lift for every block at frame f: each segment in turn is lifted out of the map and lit,
    then settles back and stays warm; at the end all eight are lit as one constituency."""
    st = {}
    for n in ORDER:
        rise = back((f - RISE[n]) / 20.0)
        a = T0 + TOUR.index(n) * TS
        on = ease((f - a) / 5); off = ease((f - a - TS + 3) / 10)                    # featured from a, then hands over
        hot = on * (1 - .62 * off)                                                  # lit while featured, then stays warm
        lift = .26 * back((f - a) / 10) * (1 - eio((f - a - TS + 3) / 12)) if f > a else 0.0
        k = ORDER.index(n); fin = ease((f - FIN - 2 * k) / 10)                      # one constituency: all lit
        st[n] = (rise, max(hot, fin), max(lift, .06 * fin))
    return st


KEYS = [  # frame, target (x, y), distance, azimuth deg (0 = from the south), elevation deg
    (1, (LB["bhadravati"].x, LB["bhadravati"].y), 3.0, -14, 62),
    (40, ((LB["bhadravati"].x + LB["shivamogga"].x) / 2 - .4, LB["shivamogga"].y), 7.2, -4, 54),
    (84, (-1.9, .5), 13.8, -6, 42)]
for i_, n_ in enumerate(TOUR):   # the camera leans towards each segment in turn, keeping the whole map in view
    KEYS.append((T0 + TS * (i_ + .6), (-1.9 + .42 * (LB[n_].x - LBM.x), .5 + .42 * (LB[n_].y - LBM.y)), 12.8, -6 + 14 * i_ / 7, 42 - 4 * i_ / 7))
KEYS += [(FIN + 44, (-1.55, .5), 14.6, 9, 37), (360, (-1.5, .5), 14.9, 10, 37)]


def mono(xs, ys, x):
    """Monotone cubic through (xs, ys) (Steffen): smooth, no overshoot, at rest at both ends."""
    n = len(xs)
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    i = max(j for j in range(n - 1) if xs[j] <= x)
    h = [xs[j + 1] - xs[j] for j in range(n - 1)]; s = [(ys[j + 1] - ys[j]) / h[j] for j in range(n - 1)]
    def m(j):
        if j == 0 or j == n - 1: return 0.0
        p = (s[j - 1] * h[j] + s[j] * h[j - 1]) / (h[j - 1] + h[j])
        return (math.copysign(1, s[j - 1]) + math.copysign(1, s[j])) * min(abs(s[j - 1]), abs(s[j]), .5 * abs(p))
    t = (x - xs[i]) / h[i]; t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m(i) + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m(i + 1))


def cam_at(f):
    fs = [k[0] for k in KEYS]
    tx, ty = mono(fs, [k[1][0] for k in KEYS], f), mono(fs, [k[1][1] for k in KEYS], f)
    d = math.exp(mono(fs, [math.log(k[2]) for k in KEYS], f))
    a, el = math.radians(mono(fs, [k[3] for k in KEYS], f)), math.radians(mono(fs, [k[4] for k in KEYS], f))
    T = Vector((tx, ty, HT * .6))
    return T, T + Vector((d * math.cos(el) * math.sin(a), -d * math.cos(el) * math.cos(a), d * math.sin(el)))


def apply(f):
    st = state(f)
    for n, (ob, eo) in blocks.items():
        rise, hot, lift = st[n]
        ob.scale = (1, 1, max(.002, rise)); ob.location = (0, 0, lift * (rise > .05)); ob["hot"] = hot; eo["hot"] = hot
        ob.hide_render = eo.hide_render = rise < .01
    grow = ease((f - 52) / 40)
    for o in roads + rails:
        o.data.bevel_factor_end = grow; o.hide_render = grow <= 0
    T, P = cam_at(f); cam.location = P
    cam.rotation_euler = (T - P).to_track_quat("-Z", "Y").to_euler()
    sc.frame_set(f)   # also refreshes the depsgraph


def anchors(f):
    st = state(f); out = {}
    for n in ORDER:
        rise, hot, lift = st[n]; p = LB[n].copy(); p.z = HT * max(rise, 0) + lift + .03
        v = world_to_camera_view(sc, cam, p); zz = HT * max(rise, 0) + lift
        top = min((1 - world_to_camera_view(sc, cam, Vector((q.x, q.y, zz))).y) * 1080 for q in SEGP[n])   # the top edge of its block on screen
        out[n] = [round(v.x * 1920, 1), round((1 - v.y) * 1080, 1), round(rise, 3), round(hot, 3), round(top, 1)]
    for key, p in (("dist7", mid7), ("udupi", LB["byndoor"] + Vector((-.15, -.55, 0)))):
        q = p.copy(); q.z = HT + .05; v = world_to_camera_view(sc, cam, q); out[key] = [round(v.x * 1920, 1), round((1 - v.y) * 1080, 1)]
    return out


os.makedirs(OUT, exist_ok=True)
if "--still" in args:
    for f in [int(x) for x in arg("--still", "1").split(",")]:
        apply(f); sc.render.filepath = OUT + f"still_{f:04d}.png"; bpy.ops.render.render(write_still=True)
else:
    a, b_ = [int(x) for x in arg("--frames", f"1-{N}").split("-")]
    for f in range(a, b_ + 1):
        p = OUT + f"{f:04d}.png"
        if os.path.exists(p) and "--force" not in args: continue
        apply(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
# label positions for every frame (cheap: no rendering)
data = {}
for f in range(1, N + 1):
    apply(f); data[f] = anchors(f)
data["tour"] = dict(order=TOUR, t0=T0, step=TS, fin=FIN)   # compose.py names each segment as it is lifted
json.dump(data, open(OUT + "anchors.json", "w"))
print("map done")
