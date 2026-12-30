"""The lotus transition, in 3D (Blender, Cycles): seen from above, the petals of a lotus close over the old scene, then
bloom open on the new one. 33 RGBA frames (one transition, 1.07 s at 30 fps) -> render/vfx/lotus/00.png ... 32.png.
Up to the middle frame the petals lie over the old scene, after it over the new one (compose.py, "lotus").

    python3 vfx_lotus.py [--samples 14] [--pct 100] [--still 4,10,16,22,28]"""
import os, sys, math, bpy
from mathutils import Matrix

V = os.path.dirname(os.path.abspath(__file__)) + "/"; OUT = V + "render/vfx/lotus/"; os.makedirs(OUT, exist_ok=True)
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
N = 33; SAMPLES = int(arg("--samples", 14)); PCT = int(arg("--pct", 100))
LEN, RAD, HW = 2.50, 2.55, .98          # petal length, distance of its hinge from the centre, half its width (half the frame's height = 1)
CAM = 6.0
RINGS = [dict(n=8, z=.00, turn=0.0, tone=0.0), dict(n=8, z=.34, turn=15.0, tone=.45), dict(n=8, z=.68, turn=30.0, tone=1.0)]   # bottom to top

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.denoising_prefilter = "FAST"
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 1; sc.cycles.transparent_max_bounces = 2
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT
sc.render.film_transparent = True; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .55
sc.view_settings.view_transform = "Standard"; sc.render.fps = 30; sc.frame_start, sc.frame_end = 0, N - 1


def petal_mesh(name):
    """A lotus petal lying along +Y from its hinge (0, 0) to its pointed tip (0, LEN), cupped and gently arched."""
    nu, nv = 20, 40; vs, fs, uv = [], [], []
    for j in range(nv + 1):
        v = 1 - (1 - j / nv) ** 1.5                                  # finer towards the tip
        w = HW * min(1, (v + .10) / .42) ** .5 * (1 - v ** 2.5) ** .92                     # broad from the hinge, then a pointed tip
        w = max(w, .002)
        for i in range(nu + 1):
            u = i / nu * 2 - 1
            z = .30 * u * u * w * (1 - v) ** .3 + .20 * math.sin(math.pi * v ** .8) - .07 * (1 - abs(u)) ** 2 * math.sin(math.pi * v)   # cupped, arched, a crease along the midrib
            vs.append((u * w, v * LEN, z)); uv.append(((u + 1) / 2, v))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; fs.append((a, a + 1, a + nu + 2, a + nu + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs)
    ul = me.uv_layers.new(name="uv")
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices: ul.data[li].uv = uv[me.loops[li].vertex_index]
    return me


def material(tone):
    """Saffron petals, paler towards the tip, with fine cream veins and a cream-gold edge (the drawing style of the film's lotus)."""
    m = bpy.data.materials.new("petal"); m.use_nodes = True; nt = m.node_tree; nd = nt.nodes; lk = nt.links; nd.clear()
    out = nd.new("ShaderNodeOutputMaterial"); bs = nd.new("ShaderNodeBsdfPrincipled"); lk.new(bs.outputs[0], out.inputs[0])
    tc = nd.new("ShaderNodeUVMap"); sp = nd.new("ShaderNodeSeparateXYZ"); lk.new(tc.outputs[0], sp.inputs[0])
    ramp = nd.new("ShaderNodeValToRGB"); lk.new(sp.outputs[1], ramp.inputs[0]); e = ramp.color_ramp.elements
    mixc = lambda a, b: tuple(x + (y - x) * tone for x, y in zip(a, b)) + (1,)
    e[0].position, e[0].color = 0.0, mixc((.30, .045, .004), (.50, .10, .006)); e[1].position, e[1].color = 1.0, mixc((.70, .20, .022), (.92, .40, .10))
    k = e.new(.55); k.color = mixc((.48, .095, .007), (.74, .20, .015))
    def math_(op, a, b=None, clampit=False):
        n = nd.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clampit
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: lk.new(x, n.inputs[i])
        return n.outputs[0]
    u = sp.outputs[0]; c = math_("ABSOLUTE", math_("SUBTRACT", u, .5))                                      # 0 at the midrib, .5 at the edge
    fr = math_("ABSOLUTE", math_("SUBTRACT", math_("FRACT", math_("MULTIPLY", u, 9.0)), .5))               # 0 on a vein
    vein = math_("MULTIPLY", math_("SUBTRACT", 1.0, math_("DIVIDE", fr, .045), True), .20)
    edge = math_("MULTIPLY", math_("SUBTRACT", c, .476), 90.0, True)
    line = math_("MAXIMUM", vein, edge)
    mx = nd.new("ShaderNodeMix"); mx.data_type = "RGBA"; lk.new(line, mx.inputs[0]); lk.new(ramp.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (1.0, .74, .42, 1)
    lk.new(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = .46
    bs.inputs["Specular IOR Level"].default_value = .35; bs.inputs["Sheen Weight"].default_value = .25
    lk.new(mx.outputs[2], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = .03
    return m


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
OPEN = math.radians(68)                  # at this angle a petal is just outside the frame (it swings up past the camera)
def swing(j, a):
    """How far ring j stands open at moment a (0-1): the bottom ring closes first and opens last."""
    c0 = .00 + .04 * j; o0 = .51 + .04 * (2 - j)
    return OPEN * (1 - ease((a - c0) / .40)) if a < .5 else OPEN * ease((a - o0) / .41)


me = petal_mesh("petal"); petals = []
for j, R in enumerate(RINGS):
    mat = material(R["tone"])
    for i in range(R["n"]):
        ob = bpy.data.objects.new(f"p{j}_{i}", me.copy()); ob.data.materials.clear(); ob.data.materials.append(mat); sc.collection.objects.link(ob)
        s = ob.modifiers.new("thick", "SOLIDIFY"); s.thickness = .012
        petals.append((ob, j, math.radians(R["turn"] + i * 360 / R["n"] + 7), R["z"]))
for f in range(-1, N + 1):
    a = f / (N - 1)
    for ob, j, ang, z in petals:
        spin = math.radians(-14) * (a - .5)                                                                 # the whole flower turns a little
        th = swing(j, max(0.0, min(1.0, a)))
        M = Matrix.Rotation(ang + spin, 4, "Z") @ Matrix.Translation((0, -RAD, z)) @ Matrix.Rotation(th, 4, "X") @ Matrix.Rotation(math.radians(6), 4, "Y")      # rolled a little: each petal lies over its neighbour
        ob.matrix_world = M; ob.rotation_mode = "QUATERNION"
        loc, rot, _ = M.decompose(); ob.location, ob.rotation_quaternion = loc, rot
        ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_quaternion", frame=f)

# the flower's heart: a small dark disc under the tips, there only while every ring is shut
bpy.ops.mesh.primitive_circle_add(vertices=32, radius=.16, fill_type="NGON", location=(0, 0, -.12)); heart = bpy.context.object
hm = bpy.data.materials.new("heart"); hm.use_nodes = True; hm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.16, .03, .004, 1); heart.data.materials.append(hm)
for f in range(N):
    heart.scale = (1, 1, 1) if swing(0, f / (N - 1)) < math.radians(5) else (0, 0, 0); heart.keyframe_insert("scale", frame=f)

cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, CAM); cam.sensor_fit = "HORIZONTAL"; cam.angle = 2 * math.atan((1920 / 1080) / CAM); cam.clip_start = .05
def sun(rx, ry, e, col, ang=8):
    l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.color = col; l.angle = math.radians(ang)
    o = bpy.data.objects.new("s", l); o.rotation_euler = (math.radians(rx), math.radians(ry), 0); sc.collection.objects.link(o)
sun(-46, -42, 3.6, (1, .95, .86), 5); sun(40, 30, .5, (1, .66, .38), 30)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (1, .86, .70, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .34

fr = [int(x) for x in arg("--still", "").split(",") if x] or [f for f in range(N) if not os.path.exists(OUT + "%02d.png" % f) or "--force" in sys.argv]
for f in fr:
    if "--pct" not in sys.argv: sc.render.resolution_percentage = 100 if 12 <= f <= 20 else 60      # full size while the flower is shut; its moving frames are blurred anyway
    sc.frame_set(f); sc.render.filepath = (OUT if "--still" not in sys.argv else arg("--out", OUT)) + "%02d.png" % f
    bpy.ops.render.render(write_still=True)
print("DONE", len(fr))
