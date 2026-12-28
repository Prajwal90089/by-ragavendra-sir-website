"""3D lotus for the film as a pencil sketch, built and rendered with Blender (Cycles + Freestyle) through bpy.
The flower is real 3D geometry; Freestyle draws its outlines as sketchy, slightly wobbling pencil strokes and the
surfaces are shaded with coloured-pencil hatching (saffron petals, green leaves) that follows each petal.
Frames 1-45: the strokes draw themselves on while the flower blooms and the hatching fills in from the base of
each petal. Frames 46-165: the finished sketch turns 45 degrees (one petal step), so the loop is seamless.
Transparent background, 640x640 PNGs in render/lotus/.
    python3 lotus3d.py [--samples 12] [--still 20,45,100]"""
import math, os, sys
import bpy

V = os.path.dirname(os.path.abspath(__file__)) + "/"
args = sys.argv[1:]
SAMPLES = int(args[args.index("--samples") + 1]) if "--samples" in args else 12
BLOOM, LOOP = 45, 120
OUT = V + "render/lotus/"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = False
sc.render.resolution_x = sc.render.resolution_y = 640; sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, BLOOM + LOOP
sc.view_settings.view_transform = "Standard"
sc.cycles.max_bounces = 2


def petal_mesh(name, L, Wd, cup, bend, col0, col1, nu=26, nv=12):
    verts, faces, cols = [], [], []
    for i in range(nu + 1):
        u = i / nu; w = Wd * math.sin(math.pi * min(u, .999) ** .72) + .001
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            verts.append((v * w, u * L, cup * v * v * w + bend * u * u)); cols.append(tuple(a + (b - a) * u ** 1.3 for a, b in zip(col0, col1)) + (1,))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j; faces.append((a, a + 1, a + nv + 2, a + nv + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for k, c in enumerate(cols): ca.data[k].color = c
    uv = me.uv_layers.new(name="UVMap")          # u along the petal, v across it: the hatching follows the form
    for lp in me.loops:
        vi = lp.vertex_index; uv.data[lp.index].uv = ((vi // (nv + 1)) / nu, (vi % (nv + 1)) / nv)
    for p in me.polygons: p.use_smooth = True
    return me


# ------------------------------------------------------------------ coloured-pencil hatching shader
def M(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for k, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k].default_value = x
        else: nt.links.new(x, n.inputs[k])
    return n.outputs[0]


def hatch_material(name, lines_across, cross, color=None, bright=1.3, wash=.24):
    """Emission (pencil colour) mixed with Holdout (bare paper = transparent, but still hides what is behind)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVMap"; sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uvn.outputs[0], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dt = nt.nodes.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; nt.links.new(geo.outputs["Normal"], dt.inputs[0]); dt.inputs[1].default_value = (-.42, -.55, .72)
    tone = M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "ABSOLUTE", dt.outputs["Value"]), .75), .1)               # 0 dark .. ~.85 lit
    # strokes along the length of the petal, slightly irregular like a hand-held pencil
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nt.links.new(uvn.outputs[0], nz.inputs["Vector"])
    s1 = M(nt, "SINE", M(nt, "MULTIPLY", M(nt, "ADD", v, M(nt, "MULTIPLY", nz.outputs["Fac"], .05)), 2 * math.pi * lines_across))
    l1 = M(nt, "GREATER_THAN", s1, M(nt, "SUBTRACT", M(nt, "MULTIPLY", tone, 1.1), .05))                     # darker: wider strokes
    s2 = M(nt, "SINE", M(nt, "MULTIPLY", M(nt, "ADD", M(nt, "MULTIPLY", u, cross), v), 2 * math.pi * lines_across * .8))
    l2 = M(nt, "GREATER_THAN", s2, M(nt, "ADD", M(nt, "MULTIPLY", tone, 3.0), .12))                          # cross-hatching in the shade
    grain = nt.nodes.new("ShaderNodeTexNoise"); grain.inputs["Scale"].default_value = 140; grain.inputs["Detail"].default_value = 2
    nt.links.new(uvn.outputs[0], grain.inputs["Vector"])
    gr = M(nt, "ADD", M(nt, "MULTIPLY", grain.outputs["Fac"], .7), .45)                                       # paper tooth breaks the strokes
    ink = M(nt, "MINIMUM", M(nt, "MULTIPLY", M(nt, "MAXIMUM", l1, l2), gr), 1.0)
    rev = nt.nodes.new("ShaderNodeValue"); rev.name = "reveal"; rev.outputs[0].default_value = 1.0             # animated: base -> tip
    shown = M(nt, "LESS_THAN", u, M(nt, "SUBTRACT", M(nt, "MULTIPLY", rev.outputs[0], 1.25), .1))
    fac = M(nt, "MULTIPLY", M(nt, "MAXIMUM", M(nt, "MULTIPLY", ink, .92), wash), shown)
    em = nt.nodes.new("ShaderNodeEmission")
    if color is None:
        at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"; nt.links.new(at.outputs["Color"], em.inputs["Color"])
    else: em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = bright
    ho = nt.nodes.new("ShaderNodeHoldout"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs[0]); nt.links.new(ho.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


petal_mat = hatch_material("petal", 10, 1.6, bright=1.2); petal_mat.diffuse_color = (1.0, .45, .08, 1)
leaf_mat = hatch_material("leaf", 12, 2.2, bright=1.3, wash=.18); leaf_mat.diffuse_color = (.25, .75, .3, 1)
pod_mat = hatch_material("pod", 6, 1.0, color=(1.0, .72, .18, 1), wash=.3); pod_mat.diffuse_color = (1, .8, .3, 1)
pivot = bpy.data.objects.new("pivot", None); sc.collection.objects.link(pivot)

# three rings of eight petals: outer (wide, low), middle, inner (upright)
RINGS = [  # (length, width, open tilt deg, closed tilt deg, angle offset, colour base, colour tip)
    (1.00, .36, 22, 70, 0.0, (.60, .07, .004), (.95, .25, .02)),
    (.88, .32, 42, 78, 22.5, (.68, .09, .006), (.97, .29, .03)),
    (.70, .26, 64, 84, 0.0, (.76, .12, .008), (1.0, .34, .04)),
]
petals = []
for r, (L, Wd, open_t, closed_t, off, c0, c1) in enumerate(RINGS):
    me = petal_mesh(f"petal{r}", L, Wd, .55, .12, c0, c1); me.materials.append(petal_mat)
    for k in range(8):
        ob = bpy.data.objects.new(f"p{r}_{k}", me); sc.collection.objects.link(ob)
        hold = bpy.data.objects.new(f"h{r}_{k}", None); sc.collection.objects.link(hold)
        hold.parent = pivot; hold.rotation_euler = (0, 0, math.radians(off + 45 * k)); hold.location = (0, 0, .04 * r)
        ob.parent = hold
        ob.modifiers.new("solid", "SOLIDIFY").thickness = .012
        ob.modifiers.new("sub", "SUBSURF").levels = 1
        petals.append((ob, open_t, closed_t))

# seed pod
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.17, depth=.12, location=(0, 0, .16))
pod = bpy.context.active_object; pod.parent = pivot; pod.data.materials.append(pod_mat); pod.modifiers.new("b", "BEVEL").width = .03

# two still leaves
for k, ang in enumerate((-58, 58)):
    me = petal_mesh(f"leaf{k}", 1.05, .42, -.10, -.06, (.05, .42, .12), (.22, .70, .26), 20, 10); me.materials.append(leaf_mat)
    ob = bpy.data.objects.new(f"leaf{k}", me); sc.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(-6), 0, math.radians(ang)); ob.location = (0, 0, -.06)
    ob.modifiers.new("solid", "SOLIDIFY").thickness = .01; ob.modifiers.new("sub", "SUBSURF").levels = 1

# ------------------------------------------------------------------ pencil strokes (Freestyle)
sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"
vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings; fs.mode = "EDITOR"; fs.crease_angle = math.radians(140)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new("pencil")
ls.select_by_visibility = True; ls.visibility = "VISIBLE"; ls.select_by_edge_types = True
ls.select_silhouette = ls.select_border = ls.select_crease = True; ls.select_external_contour = True
st = bpy.data.linestyles.new("pencil"); ls.linestyle = st
st.color = (.98, .94, .86); st.alpha = .92; st.thickness = 2.4
st.chaining = "SKETCHY"; st.rounds = 3; st.caps = "ROUND"
th = st.thickness_modifiers.new("pressure", "ALONG_STROKE"); th.mapping = "CURVE"
c = th.curve.curves[0]; c.points[0].location = (0, .25); c.points[1].location = (1, .35); c.points.new(.4, 1.25); th.curve.update()
tint = st.color_modifiers.new("tint", "MATERIAL"); tint.material_attribute = "DIFF"; tint.blend = "MIX"; tint.influence = .42
wob = st.geometry_modifiers.new("wobble", "PERLIN_NOISE_1D"); wob.frequency = 9; wob.amplitude = 1.5; wob.octaves = 2
st.geometry_modifiers.new("overshoot", "BACKBONE_STRETCHER").backbone_length = 4
draw = st.alpha_modifiers.new("draw on", "ALONG_STROKE"); draw.mapping = "CURVE"; draw.blend = "MULTIPLY"


def set_draw(p):
    """Strokes visible from their start up to fraction p of their length (the pencil is still moving at p)."""
    cv = draw.curve.curves[0]
    while len(cv.points) > 2: cv.points.remove(cv.points[1])
    if p >= .999:
        cv.points[0].location = (0, 1); cv.points[1].location = (1, 1)
    else:
        cv.points[0].location = (0, 1 if p > .001 else 0); cv.points[1].location = (1, 0)
        if p > .001:
            cv.points.new(max(.001, p - .015), 1); cv.points.new(min(.999, p + .015), 0)
        for pt in cv.points: pt.handle_type = "VECTOR"
    draw.curve.update()


# ------------------------------------------------------------------ camera (no lights needed: emission only)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -3.1, 1.75); cam.data.lens = 40
tgt = bpy.data.objects.new("tgt", None); tgt.location = (0, .1, .28); sc.collection.objects.link(tgt)
tc = cam.constraints.new("TRACK_TO"); tc.target = tgt
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0


def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def apply(f):
    u = min(1.0, (f - 1) / (BLOOM - 1))
    for ob, op, cl in petals: ob.rotation_euler = (math.radians(cl + (op - cl) * ease(u)), 0, 0)
    turn = 0 if f <= BLOOM else 45 * (f - BLOOM) / LOOP
    pivot.rotation_euler = (0, 0, math.radians(-30 * (1 - ease(u)) + turn))
    s = .55 + .45 * ease(u); pivot.scale = (s, s, s)
    set_draw(ease((f - 1) / 28))                                             # outlines draw on in ~1 s
    rv = ease((f - 10) / 32)                                                 # hatching grows from the base of each petal
    for m in (petal_mat, leaf_mat, pod_mat): m.node_tree.nodes["reveal"].outputs[0].default_value = rv
    k = (f - 1) // 3 if f <= BLOOM else 1000 + ((f - BLOOM - 1) // 3) % 40     # hand-drawn wobble changes every 3 frames;
    wob.seed = int(k) % 997                                                  # the 40-step cycle closes the 120-frame loop
    sc.frame_set(f)


os.makedirs(OUT, exist_ok=True)
frames = [int(x) for x in args[args.index("--still") + 1].split(",")] if "--still" in args else range(1, BLOOM + LOOP + 1)
for f in frames:
    apply(f)
    sc.render.filepath = (V + f"render/lotus_still_{f}.png") if "--still" in args else OUT + f"{f:04d}.png"
    bpy.ops.render.render(write_still=True)
